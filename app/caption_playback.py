class CaptionPlayback:
    def __init__(self, cues):
        self.cues = cues
        self.clear()

    def clear(self):
        self.track = None
        self.shown = None
        self.until = 0

    def accept(self, hit):
        seen, key, position, score = hit
        origin = seen - position
        if self.track is not None:
            old_origin, old_key, _, heard_until = self.track
            # Keep subtitle time moving through gaps in the matching audio.
            if key == old_key and abs(origin - old_origin) < .42:
                self.track = old_origin, key, score, max(heard_until, position)
                return
        self.track = origin, key, score, position

    def caption(self, now):
        if self.shown and now < self.until:
            return self.shown
        if self.track is None:
            return None
        origin, key, score, heard_until = self.track
        rows = self.cues[key]
        offset = now - origin
        scene = key == 'FURY_Intro' or key.startswith('n_nis_')
        for i, (start, end, text) in enumerate(rows):
            if start <= offset < end + .48:
                # A gameplay clip can share its opening with other voice variants.
                # Require a match inside each follow-up cue before showing its text.
                if i and not scene and heard_until < start + min(.12, (end - start) / 4):
                    continue
                identity = origin, key, i
                if self.shown and identity == self.shown[0]:
                    continue
                if self.shown and not scene and text == self.shown[4] and now < self.until + .6:
                    continue
                reading = min(1.35, max(.72, len(text) / 15)) if scene else min(3.1, max(1.35, .6 + len(text) / 11))
                self.until = max(origin + end, now + reading)
                self.shown = identity, key, offset, score, text
                return self.shown
        if offset >= rows[-1][1] + .48:
            self.track = None
        return None
