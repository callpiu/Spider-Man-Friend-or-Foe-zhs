import ctypes as c
from ctypes import wintypes as w
import ntpath
import time

SUBTITLED_MOVIES = frozenset(('intro.bik', 'mb_plot.bik', *(f'mb_loc{i}.bik' for i in range(1, 6))))
k = c.WinDLL('kernel32', use_last_error=True)
n = c.WinDLL('ntdll')


def _api(lib, name, result, *args):
    function = getattr(lib, name)
    function.argtypes = args
    function.restype = result
    return function


_open_process = _api(k, 'OpenProcess', w.HANDLE, w.DWORD, w.BOOL, w.DWORD)
_close_handle = _api(k, 'CloseHandle', w.BOOL, w.HANDLE)
_current_process = _api(k, 'GetCurrentProcess', w.HANDLE)
_duplicate = _api(k, 'DuplicateHandle', w.BOOL, w.HANDLE, w.HANDLE, w.HANDLE,
                  c.POINTER(w.HANDLE), w.DWORD, w.BOOL, w.DWORD)
_file_type = _api(k, 'GetFileType', w.DWORD, w.HANDLE)
_file_path = _api(k, 'GetFinalPathNameByHandleW', w.DWORD, w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD)
_snapshot = _api(n, 'NtQueryInformationProcess', w.LONG, w.HANDLE, w.ULONG,
                 c.c_void_p, w.ULONG, c.POINTER(w.ULONG))


class _Entry(c.Structure):
    _fields_ = [('handle', w.HANDLE), ('handles', c.c_size_t), ('pointers', c.c_size_t),
                ('access', w.ULONG), ('type', w.ULONG), ('attrs', w.ULONG), ('reserved', w.ULONG)]


class MovieState:
    def __init__(self, movie_folder):
        self.folder = ntpath.normcase(str(movie_folder))
        self.pid = 0
        self.movie = None
        self.next_scan = 0
        self.buffer = c.create_string_buffer(65536)

    def active(self, pid):
        now = time.monotonic()
        if pid != self.pid or now >= self.next_scan:
            self.movie = self.scan(pid)
            self.pid = pid
            self.next_scan = now + .10
        return self.movie

    def scan(self, pid):
        process = _open_process(0x0440, False, pid)
        if not process:
            raise OSError('无法读取游戏的播片状态。请使用同一权限级别运行游戏和字幕程序。')
        try:
            needed = w.ULONG()
            status = _snapshot(process, 51, self.buffer, len(self.buffer), c.byref(needed))
            if status < 0 and needed.value > len(self.buffer):
                self.buffer = c.create_string_buffer(needed.value + 16384)
                status = _snapshot(process, 51, self.buffer, len(self.buffer), c.byref(needed))
            if status < 0:
                raise OSError(f'无法读取游戏的播片状态（{status & 0xffffffff:08x}）。')
            count = c.c_size_t.from_buffer(self.buffer).value
            entries = (_Entry * count).from_buffer(self.buffer, 2 * c.sizeof(c.c_size_t))
            local = _current_process()
            path = c.create_unicode_buffer(1024)
            for entry in entries:
                if not entry.access & 1:
                    continue
                handle = w.HANDLE()
                if not _duplicate(process, entry.handle, local, c.byref(handle), 0, False, 2):
                    continue
                try:
                    if _file_type(handle) != 1 or not 0 < _file_path(handle, path, len(path), 8) < len(path):
                        continue
                    folder, name = ntpath.split(ntpath.normcase(path.value.removeprefix('\\\\?\\')))
                    if folder == self.folder and name in SUBTITLED_MOVIES:
                        return name
                finally:
                    _close_handle(handle)
        finally:
            _close_handle(process)
        return None
