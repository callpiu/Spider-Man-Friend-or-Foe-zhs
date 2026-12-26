import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tkinter as tk
from tkinter import messagebox, ttk
import winreg


APP = Path(__file__).resolve().parent
WRAPPER = APP / "dgVoodoo2" / "D3D9.dll"
WRAPPER_HASH = "260d23935f995ba4fe876824c669cfa185374633336983368984cd33bfbcfc57"
SUBTITLES = APP / "start_portable.py"
REGISTRY = r"Software\Activision\Spider-Man FoF\Settings"
RESOLUTION = ("ResolutionX", "ResolutionY")
BACKUP = "FoF-graphics-backup.json"
PRESETS = {
    "1080p · 1920 × 1080": (1920, 1080),
    "2K / QHD · 2560 × 1440": (2560, 1440),
    "4K / UHD · 3840 × 2160": (3840, 2160),
    "720p · 1280 × 720": (1280, 720),
    "1024 × 768": (1024, 768),
    "800 × 600": (800, 600),
}
MODES = ("无边框窗口全屏", "窗口模式", "独占全屏")
HIGH, COMPAT, NATIVE = "高清增强（DX11）", "兼容模式（低负载）", "原生 DirectX 9"
PROFILES = (COMPAT, HIGH, NATIVE)
NATIVE_MODE = "游戏原生显示模式"
ORIGINAL = "恢复游戏原分辨率"
COMPAT_PRESETS = ("720p · 1280 × 720", "1024 × 768", "800 × 600", "1080p · 1920 × 1080")
NATIVE_PRESETS = ("1024 × 768", "800 × 600", ORIGINAL)


def default_selection(profile):
    if profile == NATIVE:
        return NATIVE_PRESETS[0], NATIVE_MODE, False, profile
    if profile == COMPAT:
        return COMPAT_PRESETS[0], MODES[1], False, profile
    return next(iter(PRESETS)), MODES[0], False, profile


def selection_from_state(state):
    if not state:
        return default_selection(COMPAT)
    selection = state["selection"]
    return (*selection, HIGH) if len(selection) == 3 else tuple(selection)


def read_resolution():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY) as key:
            values = {}
            for name in RESOLUTION:
                try:
                    values[name] = winreg.QueryValueEx(key, name)
                except FileNotFoundError:
                    pass
            return values
    except FileNotFoundError:
        return {}


def write_resolution(values):
    if not values and not read_resolution():
        return
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, REGISTRY, 0, winreg.KEY_SET_VALUE) as key:
        for name in RESOLUTION:
            if name in values:
                value, kind = values[name]
                winreg.SetValueEx(key, name, 0, kind, value)
            else:
                try:
                    winreg.DeleteValue(key, name)
                except FileNotFoundError:
                    pass


def config_bytes(size, mode, msaa, profile=HIGH):
    width, height = size
    fullscreen = str(mode != MODES[1]).lower()
    fullscreen_attributes = "fake" if mode == MODES[0] else ""
    aa = "8x" if msaa else "off"
    output_api = "bestavailable" if profile == COMPAT else "d3d11_fl11_0"
    return f"""Version = 0x282

[General]
OutputAPI = {output_api}
FullScreenMode = {fullscreen}
ScalingMode = stretched_ar
KeepWindowAspectRatio = true
CenterAppWindow = true

[GeneralExt]
FullscreenAttributes = {fullscreen_attributes}

[DirectX]
Resolution = {width}x{height}
Antialiasing = {aa}
ForceVerticalSync = false
AppControlledScreenMode = false
DisableAltEnterToToggleScreenMode = true
dgVoodooWatermark = false

[DirectXExt]
ExtraEnumeratedResolutions = 1280x720, 1920x1080, 2560x1440, 3840x2160
""".encode("ascii")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def put_file(path, data):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
            temporary = Path(file.name)
            file.write(data)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def saved_state(game):
    path = game / BACKUP
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def check_files(game, state):
    for name, allowed in (
        ("D3D9.dll", [WRAPPER_HASH] if state else []),
        ("dgVoodoo.conf", state["config_hashes"] if state else []),
    ):
        path = game / name
        if path.exists() and digest(path.read_bytes()) not in allowed:
            raise RuntimeError(f"游戏目录已有单独管理的 {name}，本工具保留该文件。")


def commit_settings(game, state, config, wrapper_data, resolution):
    paths = [game / name for name in (BACKUP, "D3D9.dll", "dgVoodoo.conf")]
    previous = {path: path.read_bytes() if path.exists() else None for path in paths}
    previous_resolution = read_resolution()

    def write_or_remove(path, data):
        if data is None:
            path.unlink(missing_ok=True)
        else:
            put_file(path, data)

    try:
        if state is not None:
            put_file(paths[0], json.dumps(state, ensure_ascii=False, indent=2).encode("utf-8"))
        for path, data in zip(paths[1:], (wrapper_data, config)):
            if previous[path] != data:
                write_or_remove(path, data)
        write_resolution(resolution)
        if state is None:
            paths[0].unlink(missing_ok=True)
    except (OSError, ValueError) as error:
        failures = []
        for path, data in previous.items():
            try:
                current = path.read_bytes() if path.exists() else None
                if current != data:
                    write_or_remove(path, data)
            except OSError as rollback_error:
                failures.append(str(rollback_error))
        try:
            if read_resolution() != previous_resolution:
                write_resolution(previous_resolution)
        except OSError as rollback_error:
            failures.append(str(rollback_error))
        if failures:
            raise RuntimeError("画面设置未能完整恢复。\n" + "\n".join(failures)) from error
        raise


def apply_settings(game, preset, mode, msaa, profile=HIGH, subtitles=None):
    if not (game / "Game.exe").is_file():
        raise RuntimeError(f"找不到游戏程序\n{game / 'Game.exe'}")
    state = saved_state(game)
    check_files(game, state)
    if state is None:
        state = {"registry": read_resolution(), "config_hashes": []}
    if profile not in PROFILES:
        raise ValueError("未知的渲染模式。")
    if profile == NATIVE:
        if preset not in NATIVE_PRESETS or mode != NATIVE_MODE or msaa:
            raise ValueError("原生 DX9 请使用原生分辨率和显示模式。")
        config = wrapper_data = None
    else:
        if mode not in MODES or preset not in PRESETS:
            raise ValueError("请选择有效的分辨率和显示模式。")
        if profile == COMPAT and (preset not in COMPAT_PRESETS or msaa or mode == MODES[2]):
            raise ValueError("兼容模式仅支持低负载分辨率、窗口或无边框模式。")
        dll = game / "D3D9.dll"
        source = dll if dll.exists() else WRAPPER
        if not source.is_file():
            raise RuntimeError(f"找不到 dgVoodoo2\n{source}")
        wrapper_data = source.read_bytes()
        if digest(wrapper_data) != WRAPPER_HASH:
            raise RuntimeError("dgVoodoo2 文件校验失败。")
        config = config_bytes(PRESETS[preset], mode, msaa, profile)
        state["config_hashes"] = sorted(set(state["config_hashes"]) | {digest(config)})
    resolution = state["registry"] if preset == ORIGINAL else {
        name: (value, winreg.REG_DWORD) for name, value in zip(RESOLUTION, PRESETS[preset])
    }
    state["selection"] = [preset, mode, msaa, profile]
    if subtitles is not None:
        state["subtitles"] = bool(subtitles)
    commit_settings(game, state, config, wrapper_data, resolution)


def restore_settings(game):
    state = saved_state(game)
    if state is None:
        return False
    check_files(game, state)
    commit_settings(game, None, None, None, state["registry"])
    return True


def require_game_closed():
    result = subprocess.check_output(
        ["tasklist.exe", "/FI", "IMAGENAME eq Game.exe", "/FO", "CSV", "/NH"],
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if any(row and row[0].lower() == "game.exe" for row in csv.reader(result.decode("ascii", errors="replace").splitlines())):
        raise RuntimeError("请退出游戏后再更改画面设置。")


def main():
    from start_portable import SETTINGS, choose_game, valid_game
    from portable_localization import change_localization

    game_exe = None
    if "--choose-game" not in sys.argv:
        try:
            saved_path = Path(SETTINGS.read_text(encoding="utf-8-sig").strip())
            if valid_game(saved_path):
                game_exe = saved_path
        except (OSError, ValueError):
            pass
    if game_exe is None:
        game_exe = choose_game()
    if game_exe is None:
        return
    game_dir = game_exe.resolve().parent
    root = tk.Tk()
    root.title("蜘蛛侠：敌友难辨 · 中文补丁与画面设置")
    root.resizable(False, False)
    try:
        saved = saved_state(game_dir)
    except (OSError, ValueError) as error:
        root.withdraw()
        messagebox.showerror("读取画面设置", str(error), parent=root)
        root.destroy()
        return
    preset, mode, msaa, profile = selection_from_state(saved)
    profile_var = tk.StringVar(value=profile)
    resolution_var = tk.StringVar(value=preset)
    mode_var = tk.StringVar(value=mode)
    msaa_var = tk.BooleanVar(value=msaa)
    subtitles_var = tk.BooleanVar(value=saved.get("subtitles", True) if saved else True)
    description = tk.StringVar()
    status = tk.StringVar()
    game_process = None
    subtitle_process = None

    def check_game():
        nonlocal game_process, subtitle_process
        if game_process.poll() is None:
            root.after(700, check_game)
            return
        exit_code = game_process.returncode
        if subtitle_process is not None and subtitle_process.poll() is None:
            subtitle_process.terminate()
        subtitle_process = None
        game_process = None
        status.set("游戏已退出。" if exit_code == 0 else f"游戏已退出（代码 {exit_code}）。若黑屏，请尝试原生 DX9。")

    def save(launch=False):
        nonlocal game_process, subtitle_process
        try:
            if game_process is not None:
                raise RuntimeError("请退出游戏后再更改画面设置。")
            require_game_closed()
            apply_settings(game_dir, resolution_var.get(), mode_var.get(), msaa_var.get(),
                           profile_var.get(), subtitles_var.get())
            status.set("设置已保存，下次启动游戏时生效。")
            if launch:
                game_process = subprocess.Popen([str(game_dir / "Game.exe")], cwd=game_dir)
                root.after(700, check_game)
                if subtitles_var.get() and profile_var.get() != NATIVE and mode_var.get() != MODES[2]:
                    subtitle_process = subprocess.Popen(
                        [str(APP.parent / "runtime/python.exe"), "-E", "-s", "-B", "-X", "utf8", str(SUBTITLES), "--game", str(game_dir / "Game.exe")],
                        cwd=SUBTITLES.parent, creationflags=subprocess.CREATE_NO_WINDOW,
                    )
                status.set("游戏已启动。")
        except (OSError, RuntimeError, ValueError) as error:
            messagebox.showerror("画面设置", str(error), parent=root)

    def restore():
        try:
            require_game_closed()
            if restore_settings(game_dir):
                profile_var.set(NATIVE)
                resolution_var.set(ORIGINAL)
                mode_var.set(NATIVE_MODE)
                msaa_var.set(False)
                update_controls()
                status.set("已恢复首次应用前的分辨率和显示方式。")
            else:
                status.set("没有通过本工具应用的设置。")
        except (OSError, RuntimeError, ValueError) as error:
            messagebox.showerror("恢复画面设置", str(error), parent=root)

    def localize(restore=False):
        try:
            require_game_closed()
            changed = change_localization(game_dir, restore)
            if restore:
                status.set("已恢复英文原版。" if changed else "当前已是英文原版。")
            else:
                status.set("已安装 1.0.0.118 汉化。" if changed else "当前已安装这版汉化。")
        except (OSError, RuntimeError, ValueError) as error:
            messagebox.showerror("游戏汉化", str(error), parent=root)

    def select_game():
        try:
            require_game_closed()
            subprocess.Popen([sys.executable, "-B", str(APP / "graphics_settings.py"), "--choose-game"])
            root.destroy()
        except (OSError, RuntimeError) as error:
            messagebox.showerror("选择游戏", str(error), parent=root)

    def close():
        if subtitle_process is not None and subtitle_process.poll() is None:
            root.withdraw()
            root.after(700, finish_when_game_closes)
        else:
            root.destroy()

    def finish_when_game_closes():
        if game_process is None:
            root.destroy()
        else:
            root.after(700, finish_when_game_closes)

    panel = ttk.Frame(root, padding=20)
    panel.grid(sticky="nsew")
    selectors = []
    for row, (label, variable, values) in enumerate((
        ("渲染模式", profile_var, PROFILES),
        ("渲染分辨率", resolution_var, tuple(PRESETS)),
        ("显示模式", mode_var, MODES),
    )):
        ttk.Label(panel, text=label).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=5)
        combo = ttk.Combobox(panel, textvariable=variable, values=values, state="readonly", width=30)
        combo.grid(
            row=row, column=1, sticky="ew", pady=5,
        )
        selectors.append(combo)
    profile_combo, resolution_combo, mode_combo = selectors
    aa_option = ttk.Checkbutton(panel, text="8 倍多重采样抗锯齿（MSAA）", variable=msaa_var)
    aa_option.grid(
        row=3, columnspan=2, sticky="w", pady=(10, 4),
    )
    subtitle_option = ttk.Checkbutton(panel, text="启动游戏时同时启动外挂中文字幕", variable=subtitles_var)
    subtitle_option.grid(row=4, columnspan=2, sticky="w")

    def update_controls(event=None):
        profile = profile_var.get()
        native = profile == NATIVE
        compat = profile == COMPAT
        resolutions = NATIVE_PRESETS if native else COMPAT_PRESETS if compat else tuple(PRESETS)
        displays = (NATIVE_MODE,) if native else MODES[:2] if compat else MODES
        resolution_combo.configure(values=resolutions)
        mode_combo.configure(values=displays, state="disabled" if native else "readonly")
        if native or compat:
            msaa_var.set(False)
            aa_option.state(["disabled"])
        else:
            aa_option.state(["!disabled"])
        overlay_allowed = not native and mode_var.get() != MODES[2] and SUBTITLES.is_file()
        if overlay_allowed:
            subtitle_option.state(["!disabled"])
        else:
            subtitles_var.set(False)
            subtitle_option.state(["disabled"])
        if native:
            description.set("绕过 dgVoodoo2，使用系统 DirectX 9。可尝试 1024×768 或 800×600；显示方式、抗锯齿等由游戏控制。外挂字幕自动关闭。")
        elif compat:
            description.set("适用于黑屏、掉帧或操作延迟。默认 720p 窗口，关闭强制抗锯齿，自动选择兼容的 Direct3D 功能级别。")
        else:
            description.set("支持最高 4K 和 8 倍抗锯齿。发生延迟时先关抗锯齿；外挂字幕需窗口或无边框模式。")

    def change_profile(event=None):
        preset, mode, msaa, _ = default_selection(profile_var.get())
        resolution_var.set(preset)
        mode_var.set(mode)
        msaa_var.set(msaa)
        update_controls()

    profile_combo.bind("<<ComboboxSelected>>", change_profile)
    mode_combo.bind("<<ComboboxSelected>>", update_controls)
    update_controls()
    ttk.Label(panel, textvariable=description, wraplength=415).grid(
        row=5, columnspan=2, sticky="w", pady=(10, 0),
    )
    buttons = ttk.Frame(panel)
    buttons.grid(row=6, columnspan=2, sticky="w", pady=(14, 6))
    ttk.Button(buttons, text="保存并启动", command=lambda: save(True)).pack(side="left")
    ttk.Button(buttons, text="仅保存", command=save).pack(side="left", padx=6)
    ttk.Button(buttons, text="恢复原设置", command=restore).pack(side="left")
    ttk.Label(panel, textvariable=status, wraplength=415).grid(row=7, columnspan=2, sticky="w")
    ttk.Separator(panel).grid(row=8, columnspan=2, sticky="ew", pady=(10, 10))
    text = ttk.Label(panel, text=str(game_dir), wraplength=415)
    text.grid(row=9, columnspan=2, sticky="w")
    install = ttk.Frame(panel)
    install.grid(row=10, columnspan=2, sticky="w", pady=(8, 0))
    ttk.Button(install, text="安装汉化", command=localize).pack(side="left")
    ttk.Button(install, text="恢复英文", command=lambda: localize(True)).pack(side="left", padx=6)
    ttk.Button(install, text="重新选择游戏", command=select_game).pack(side="left")
    root.protocol("WM_DELETE_WINDOW", close)
    root.mainloop()


if __name__ == "__main__":
    main()
