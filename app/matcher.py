import numpy as np

RATE = 16000
HOP = 320
FRAME = 640
WINDOW = 34
QUERY_SAMPLES = FRAME + (WINDOW - 1) * HOP
SHORT_WINDOW = 20
SHORT_MIN = .56
SHORT_GAP = .085
ROSTER_KEYS = frozenset(f'char_gen_eng_dlg_{i:03d}' for i in range(9, 25))
SHORT_EXTRA = frozenset({'h_greengoblin_eng_dlg_103'})
GUARDED_LINE = 'shared_goblin_reassurance'
GUARDED_KEYS = frozenset({'h_greengoblin_eng_dlg_013', 'h_greengoblin_eng_dlg_014'})
SPIDER_BAGS = 'shared_spider_punching_bags'
SHARED_TIMING_VARIANTS = frozenset({'shared_spider_not_good', 'shared_spider_sense', SPIDER_BAGS})
SHARED_CAPTIONS = {
    '看来有麻烦了。': 'shared_spider_trouble',
    '准备好，有东西过来了。': 'shared_spider_incoming',
    '蜘蛛侠，两位？你点的坏蛋都到齐了。': 'shared_spider_party',
    '小小蜘蛛爬呀爬，蛛丝糊你满脸花～': 'shared_spider_song',
    '糟了，这下不妙。': 'shared_spider_not_good',
    '有东西触发了我的蜘蛛感应。': 'shared_spider_sense',
    '瞧，长了腿的沙袋！': SPIDER_BAGS,
    '别担心，我相信有一天你会赢。': GUARDED_LINE,
}
MIN_RMS = .0015
ANALYSIS_WINDOW = np.hanning(FRAME).astype(np.float32)
BINS = np.fft.rfftfreq(FRAME, 1 / RATE)
EDGES = np.geomspace(145, 5600, 29)
BANDS = np.array([(BINS >= low) & (BINS < high)
                  for low, high in zip(EDGES, EDGES[1:])], dtype=np.float32).T
BANDS /= BANDS.sum(axis=0)

def to_mono(samples, sample_rate):
    if samples.ndim == 2:
        samples = samples.mean(axis=1)
    if sample_rate == RATE:
        return samples
    positions = np.arange(round(len(samples) * RATE / sample_rate)) * (sample_rate / RATE)
    return np.interp(positions, np.arange(len(samples)), samples).astype(np.float32)

def features(samples):
    frames = np.lib.stride_tricks.sliding_window_view(samples, FRAME)[::HOP]
    power = np.abs(np.fft.rfft(frames * ANALYSIS_WINDOW, axis=1)).astype(np.float32) ** 2
    bands = power @ BANDS
    return np.log(np.maximum(bands, np.maximum(bands.max(axis=1, keepdims=True) * .002, 1e-8)))

def unit_rows(frames):
    spectral = frames - frames.mean(axis=2, keepdims=True)
    centered = spectral - spectral.mean(axis=1, keepdims=True)
    flat = centered.reshape((len(frames), -1))
    return flat / np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-6)


def coarse_rows(rows, window):
    blocks = np.add.reduceat(rows.reshape(-1, window, 14, 2).sum(axis=3),
                             np.arange(0, window, 4), axis=1)
    flat = blocks.reshape(len(rows), -1)
    return flat / np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-6)


class Reference:
    def __init__(self, filename, short=True, cues=None, recovered=(), spider_groups=None):
        self.names = []
        self.waves = []
        with np.load(filename, allow_pickle=False) as data:
            for key in data.files:
                self.names.append(key)
                self.waves.append(data[key].astype(np.float32))
        self.recovered = frozenset(recovered)
        spider_groups = spider_groups or {}
        self.shared_timings = SHARED_TIMING_VARIANTS | {entry[0] for entry in spider_groups.values()}
        self.shared = {}
        if cues is not None:
            for index, name in enumerate(self.names):
                for start, end, text in cues.get(name, []):
                    group = SHARED_CAPTIONS.get(text)
                    custom = spider_groups.get(name)
                    if custom and custom[1:] == [start, end]:
                        group = custom[0]
                    if group and name.startswith('h_'):
                        self.shared.setdefault(index, []).append((group, start, end))
                        duration = max(end - start, cues.get(group, [[0, 0, '']])[0][1])
                        cues[group] = [[0, duration, text]]
        self.long = self.build_index(WINDOW)
        self.short = self.build_index(SHORT_WINDOW) if short else None

    def build_index(self, window):
        indices, positions, index = [], [], []
        offsets = np.arange(window)
        for key, frames in enumerate(self.waves):
            starts = np.arange(0, len(frames)-window+1, 3, dtype=np.int32)
            if starts.size:
                snippets = frames[starts[:, None] + offsets]
                indices.append(np.full(len(starts), key, dtype=np.int32))
                positions.append(starts)
                index.append(coarse_rows(unit_rows(snippets), window))
        return np.concatenate(indices), np.concatenate(positions), np.concatenate(index)

    def match(self, samples):
        match = self.match_window(samples, WINDOW, self.long)
        if match or self.short is None:
            return match
        return self.match_window(samples, SHORT_WINDOW, self.short)

    def shared_position(self, key, pos, size):
        start = pos * HOP / RATE
        end = start + size / RATE
        for group, begin, finish in self.shared.get(key, ()):
            if start >= begin - .07 and end <= finish + .06:
                return group, end - begin
        return None

    def match_window(self, samples, window, lookup):
        size = FRAME + (window - 1) * HOP
        if len(samples) < size:
            return None
        segment = samples[-size:]
        if np.sqrt(np.mean(segment ** 2)) < MIN_RMS:
            return None
        query = unit_rows(features(segment)[None])
        indices, positions, index = lookup
        coarse = np.einsum('ij,j->i', index, coarse_rows(query, window)[0])
        shortlist = min(64, len(coarse))
        selected = np.argpartition(coarse, len(coarse)-shortlist)[-shortlist:]
        candidates = set()
        for i in selected:
            key = int(indices[i])
            center = int(positions[i])
            limit = len(self.waves[key])-window+1
            candidates.update((key, pos) for pos in range(max(0, center-2), min(limit, center+3)))
        pairs = list(candidates)
        snippets = np.stack([self.waves[key][pos:pos+window] for key, pos in pairs])
        scores = np.einsum('ij,j->i', unit_rows(snippets), query[0])
        best = int(scores.argmax())
        key, pos = pairs[best]
        shared = self.shared_position(key, pos, size)
        rivals = []
        for i, (other, other_pos) in enumerate(pairs):
            if other == key:
                continue
            if shared:
                overlap = self.shared_position(other, other_pos, size)
                if overlap and shared[0] == overlap[0] and (
                        shared[0] in self.shared_timings or abs(shared[1] - overlap[1]) < .32):
                    continue
            rivals.append(float(scores[i]))
        runner_up = max(rivals, default=-1)
        name = self.names[key]
        if shared and shared[0] == 'shared_spider_not_good' and shared[1] < .98:
            # The opening "uh-oh" also occurs alone elsewhere. Require the
            # beginning of the words that follow before showing the sentence.
            return None
        if shared and shared[0] == SPIDER_BAGS and shared[1] < 1.42:
            return None
        if name in GUARDED_KEYS:
            position = (pos * HOP + size) / RATE
            # Require the middle of the spoken sentence, excluding the generic
            # opening and the laugh after the line.
            if (shared is None or shared[0] != GUARDED_LINE or not 1.56 <= position <= 2.58
                    or scores[best] < .68 or scores[best] - runner_up < .08):
                return None
            return *shared, float(scores[best])
        if window == SHORT_WINDOW:
            if not (shared or name.startswith('h_spiderman') or name in ROSTER_KEYS
                    or name in SHORT_EXTRA or name in self.recovered):
                return None
            if scores[best] < SHORT_MIN or scores[best] - runner_up < SHORT_GAP:
                return None
            if shared:
                return *shared, float(scores[best])
            return name, (pos * HOP + size) / RATE, float(scores[best])
        minimum = .62 if name.startswith('m_') else .56
        if scores[best] < minimum or (scores[best] - runner_up < .055 and scores[best] < .89):
            return None
        if shared:
            return *shared, float(scores[best])
        return name, (pos * HOP + size) / RATE, float(scores[best])
