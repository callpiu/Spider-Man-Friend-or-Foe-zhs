import argparse
import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import font as tkfont

import numpy as np
from caption_playback import CaptionPlayback
from matcher import Reference, QUERY_SAMPLES, ROSTER_KEYS, SHORT_EXTRA, GUARDED_LINE, to_mono
from movie_state import MovieState

DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DIR / '.vendor'))
import pyaudiowpatch as pyaudio

DEFAULT_GAME = Path("Game.exe")
user32 = ctypes.WinDLL('user32', use_last_error=True)
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)

def winfunc(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = result, args
    return fn

HWND = wintypes.HWND
GetForegroundWindow = winfunc(user32, 'GetForegroundWindow', HWND)
GetWindowThreadProcessId = winfunc(user32, 'GetWindowThreadProcessId', wintypes.DWORD, HWND, ctypes.POINTER(wintypes.DWORD))
GetClientRect = winfunc(user32, 'GetClientRect', wintypes.BOOL, HWND, ctypes.POINTER(wintypes.RECT))
ClientToScreen = winfunc(user32, 'ClientToScreen', wintypes.BOOL, HWND, ctypes.POINTER(wintypes.POINT))
GetParent = winfunc(user32, 'GetParent', HWND, HWND)
GetWindowLong = winfunc(user32, 'GetWindowLongW', wintypes.LONG, HWND, ctypes.c_int)
SetWindowLong = winfunc(user32, 'SetWindowLongW', wintypes.LONG, HWND, ctypes.c_int, wintypes.LONG)
ShowWindow = winfunc(user32, 'ShowWindow', wintypes.BOOL, HWND, ctypes.c_int)
SetWindowPos = winfunc(user32, 'SetWindowPos', wintypes.BOOL, HWND, HWND,
                      ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT)
OpenProcess = winfunc(kernel32, 'OpenProcess', wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
CloseHandle = winfunc(kernel32, 'CloseHandle', wintypes.BOOL, wintypes.HANDLE)
QueryImage = winfunc(kernel32, 'QueryFullProcessImageNameW', wintypes.BOOL, wintypes.HANDLE, wintypes.DWORD,
                    wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD))

class GameWindow:
    def __init__(self, executable):
        self.executable = str(executable.resolve()).casefold()
        self.pid = 0
        self.allowed = False

    def bounds(self):
        handle = GetForegroundWindow()
        if not handle:
            self.pid = 0
            return None
        pid = wintypes.DWORD()
        GetWindowThreadProcessId(handle, ctypes.byref(pid))
        if pid.value != self.pid:
            self.pid = pid.value
            self.allowed = False
            process = OpenProcess(0x1000, False, self.pid)
            if process:
                try:
                    buffer = ctypes.create_unicode_buffer(32768)
                    size = wintypes.DWORD(len(buffer))
                    self.allowed = bool(QueryImage(process, 0, buffer, ctypes.byref(size))
                                        and buffer.value.casefold() == self.executable)
                finally:
                    CloseHandle(process)
        if not self.allowed:
            return None
        rect, origin = wintypes.RECT(), wintypes.POINT()
        if not GetClientRect(handle, ctypes.byref(rect)) or not ClientToScreen(handle, ctypes.byref(origin)):
            return None
        return origin.x, origin.y, rect.right, rect.bottom

def listen(ref, messages, enabled, stopped):
    previous = None
    accepted_scene = None
    streak = 0
    tail = np.empty(0, dtype=np.float32)
    try:
        with pyaudio.PyAudio() as audio:
            device = audio.get_default_wasapi_loopback()
            sample_rate = int(device['defaultSampleRate'])
            channels = int(device['maxInputChannels'])
            chunk = round(sample_rate * .12)
            stream = audio.open(format=pyaudio.paFloat32, channels=channels, rate=sample_rate,
                                input=True, input_device_index=device['index'], frames_per_buffer=chunk)
            print('实机中文字幕已启动。切到游戏窗口后识别语音，关闭此窗口退出。', flush=True)
            try:
                while not stopped.is_set():
                    raw = stream.read(chunk, exception_on_overflow=False)
                    if not enabled.is_set():
                        previous = None
                        accepted_scene = None
                        streak = 0
                        tail = tail[:0]
                        continue
                    samples = np.frombuffer(raw, dtype=np.float32).reshape(-1, channels)
                    tail = np.concatenate((tail, to_mono(samples, sample_rate)))[-QUERY_SAMPLES:]
                    hit = ref.match(tail)
                    current = time.monotonic()
                    consecutive = (hit and previous and hit[0] == previous[0]
                                   and abs(hit[1] - previous[1] - chunk / sample_rate) < .085)
                    streak = streak + 1 if consecutive else int(hit is not None)
                    if hit:
                        key, offset, score = hit
                        scene = key.startswith('n_nis_')
                        late_scene = scene and offset >= 6 and (accepted_scene is None or key != accepted_scene[0]
                                     or abs(current - offset - accepted_scene[1]) >= .42)
                        threshold = 3 if key.startswith('m_') or late_scene else 2
                        if key in ROSTER_KEYS and score >= .90:
                            threshold = 1
                        if (key.startswith('shared_spider_') or key in SHORT_EXTRA) and score >= .84:
                            threshold = 1
                        if key in ref.recovered:
                            threshold = 1 if score >= .88 else 2
                        if key == GUARDED_LINE:
                            threshold = 3
                        if streak >= threshold and (not late_scene or score >= .70):
                            messages.put((current, key, offset, score))
                            accepted_scene = (key, current - offset) if scene else None
                    previous = hit
            finally:
                stream.close()
    except Exception as error:
        messages.put(error)

def format_lines(text, width=25):
    if len(text) <= width:
        return text
    breaks = [i + 1 for i, char in enumerate(text[:width]) if i > 11 and char in '，。？！、']
    middle = breaks[-1] if breaks else width
    return text[:middle] + '\n' + text[middle:]

def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--game', type=Path, default=DEFAULT_GAME)
    args = parser.parse_args(argv)
    if not args.game.is_file():
        parser.error(f'找不到游戏：{args.game}')

    try:
        user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except AttributeError:
        pass
    game = GameWindow(args.game)
    movies = MovieState(args.game.resolve().parent / 'art/fe/movies')
    cues = json.loads((DIR / 'cues.json').read_text(encoding='utf-8'))
    playback = CaptionPlayback(cues)
    recovery_file = DIR / 'recovered_lines.json'
    recovered = json.loads(recovery_file.read_text(encoding='utf-8')) if recovery_file.is_file() else ()
    groups_file = DIR / 'spider_dialogue_groups.json'
    spider_groups = json.loads(groups_file.read_text(encoding='utf-8')) if groups_file.is_file() else None
    ref = Reference(DIR / 'references.npz', cues=cues, recovered=recovered, spider_groups=spider_groups)
    messages = queue.SimpleQueue()
    enabled, stopped = threading.Event(), threading.Event()
    threading.Thread(target=listen, args=(ref, messages, enabled, stopped), daemon=True).start()

    root = tk.Tk()
    background = '#161616'
    root.configure(background=background)
    root.overrideredirect(True)
    root.attributes('-topmost', True)
    root.attributes('-alpha', .91)
    canvas = tk.Canvas(root, background=background, highlightthickness=0)
    canvas.pack(fill='both', expand=True)
    root.update_idletasks()
    hwnd = GetParent(root.winfo_id()) or root.winfo_id()
    SetWindowLong(hwnd, -20, GetWindowLong(hwnd, -20) | 0x080800a0)
    root.withdraw()

    previous_movie = None
    previous_movie_error = None
    previous_layout = None
    previous_text = None
    current_font = None

    def tick():
        nonlocal previous_movie, previous_movie_error, previous_layout, previous_text, current_font
        bounds = game.bounds()
        movie = None
        if bounds:
            try:
                movie = movies.active(game.pid)
                previous_movie_error = None
            except OSError as error:
                if str(error) != previous_movie_error:
                    print(error, file=sys.stderr, flush=True)
                    previous_movie_error = str(error)
                bounds = None
        if movie != previous_movie:
            if movie:
                print(f'播片已内嵌字幕，暂停外挂字幕：{movie}', flush=True)
            previous_movie = movie
        show = bounds and not movie
        if show:
            enabled.set()
        else:
            enabled.clear()
            playback.clear()
        while not messages.empty():
            message = messages.get()
            if isinstance(message, Exception):
                print(f'音频捕获失败：{message}', file=sys.stderr, flush=True)
                root.destroy()
                return
            if show:
                playback.accept(message)
        caption = playback.caption(time.monotonic()) if show else None
        text = caption[4] if caption else ''
        layout = (bounds, text)
        if layout != previous_layout:
            previous_layout = layout
            if text:
                x, y, width, height = bounds
                pixels = max(18, min(40, round(height * .036)))
                current_font = font = tkfont.Font(root=root, family='Microsoft YaHei UI', size=-pixels, weight='bold')
                label = format_lines(text)
                box_width = min(width, max(font.measure(row) for row in label.splitlines()) + 32)
                box_height = font.metrics('linespace') * len(label.splitlines()) + 14
                left = x + (width - box_width) // 2
                top = y + height - box_height - round(height * .07)
                root.geometry(f'{box_width}x{box_height}{left:+d}{top:+d}')
                canvas.delete('all')
                canvas.create_text(box_width // 2, box_height // 2, text=label, font=font,
                                   fill='white', justify='center')
                root.deiconify()
                root.update_idletasks()
                ShowWindow(hwnd, 4)
                SetWindowPos(hwnd, HWND(-1), left, top, box_width, box_height, 0x0010 | 0x0040)
            else:
                root.withdraw()
            if text and text != previous_text:
                _, key, offset, score, _ = caption
                print(f'{key} {offset:.2f}s score={score:.2f}  {text}', flush=True)
            previous_text = text
        root.after(40, tick)

    try:
        root.after(10, tick)
        root.mainloop()
    except KeyboardInterrupt:
        pass
    finally:
        stopped.set()

if __name__ == '__main__':
    main()
