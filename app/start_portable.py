import argparse
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox

APP = Path(__file__).resolve().parent
SETTINGS = APP / 'game_path.txt'


def valid_game(path):
    return (path.name.casefold() == 'game.exe' and path.is_file()
            and (path.parent / 'binkw32.dll').is_file()
            and (path.parent / 'art' / 'fe' / 'movies').is_dir())


def remember(path):
    temporary = SETTINGS.with_suffix('.tmp')
    try:
        temporary.write_text(str(path.resolve()) + '\n', encoding='utf-8')
        temporary.replace(SETTINGS)
    except OSError as error:
        print(f'游戏路径未能保存，本次仍可使用。{error}', flush=True)


def choose_game():
    window = tk.Tk()
    window.withdraw()
    window.attributes('-topmost', True)
    try:
        while True:
            selected = filedialog.askopenfilename(
                parent=window, title='选择《蜘蛛侠：敌友难辨》PC 版的 Game.exe',
                filetypes=[('游戏程序 Game.exe', 'Game.exe'), ('程序文件', '*.exe')],
            )
            if not selected:
                return None
            candidate = Path(selected)
            if valid_game(candidate):
                remember(candidate)
                return candidate
            messagebox.showwarning('找不到游戏目录', '请选择游戏安装目录里的 Game.exe。', parent=window)
    finally:
        window.destroy()


def main():
    parser = argparse.ArgumentParser(description='《蜘蛛侠：敌友难辨》实机中文字幕')
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--game', type=Path, help='指定 Game.exe')
    options.add_argument('--choose-game', action='store_true', help='重新选择游戏路径')
    args = parser.parse_args()
    path = args.game
    if path is not None and not valid_game(path):
        parser.error(f'请选择游戏安装目录里的 Game.exe。收到的路径为 {path}')
    if path is None and not args.choose_game:
        try:
            saved = Path(SETTINGS.read_text(encoding='utf-8-sig').strip())
            path = saved if valid_game(saved) else None
        except (OSError, ValueError):
            pass
    if path is None:
        path = choose_game()
    if path is not None:
        import live_subtitles
        live_subtitles.main(['--game', str(path)])


if __name__ == '__main__':
    main()
