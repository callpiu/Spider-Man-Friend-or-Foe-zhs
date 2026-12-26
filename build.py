"""Build a Windows x64 portable release from the checked-in patch and pinned wheels."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
NAME = "SpiderMan_FoF_118_Chinese_Bundle_v1.0.7.zip"
DATA = ("cues.json", "references.npz", "recovered_lines.json", "spider_dialogue_groups.json")
MODULES = ("graphics_settings", "portable_localization", "start_portable", "live_subtitles",
           "movie_state", "matcher", "caption_playback")
ENTRY_FILES = ("打开中文与画面设置.cmd", "仅启动外挂字幕.cmd", "使用说明.txt", "外挂字幕说明.txt")
EXCLUDE = shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", "tests", "test",
                                 "site-packages", "ensurepip", "idlelib", "lib2to3", "turtledemo",
                                 "_test*", "_ctypes_test*", "*.pem", "*.pth", "sitecustomize.py",
                                 "usercustomize.py")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def add_patch(stage):
    app = stage / "app"
    app.mkdir()
    for name in ENTRY_FILES:
        shutil.copyfile(ROOT / "bundle" / name, stage / name)
    shutil.copyfile(ROOT / "LICENSE", stage / "LICENSE")
    files = [f"{module}.py" for module in MODULES] + list(DATA)
    files += ["localization/manifest.json", "localization/exe-edits.json", "dgVoodoo2/D3D9.dll"]
    source = ROOT / "app"
    manifest = json.loads((source / "localization/manifest.json").read_text(encoding="utf-8"))
    for item in manifest:
        rel = Path(item["Relative"])
        if rel == Path("Game.exe"):
            continue
        if rel not in (Path("art/fe/english.loc"), Path("art/fe/fonts/arial60.res"),
                       Path("art/fe/fonts/foldmedium18.res")):
            raise ValueError(f"Unexpected localization file: {rel}")
        path = Path("localization") / rel
        if sha256(source / path) != item["Sha256"].lower():
            raise ValueError(f"Invalid patch checksum: {rel}")
        files.append(path)
    for name in files:
        (app / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, app / name)


def add_runtime(stage):
    base = Path(sys.base_prefix)
    runtime = stage / "runtime"
    runtime.mkdir()
    for file in ("python.exe", "pythonw.exe", "python3.dll", "python312.dll",
                 "vcruntime140.dll", "vcruntime140_1.dll", "LICENSE.txt"):
        shutil.copyfile(base / file, runtime / file)
    for folder in ("Lib", "DLLs", "tcl/tcl8", "tcl/tcl8.6", "tcl/tk8.6"):
        shutil.copytree(base / folder, runtime / folder, ignore=EXCLUDE)
    wheels = ROOT / "build" / "wheels"
    subprocess.run([sys.executable, "-m", "pip", "download", "--disable-pip-version-check",
                    "--only-binary=:all:", "--no-deps", "--require-hashes", "-d", str(wheels),
                    "-r", str(ROOT / "requirements.txt")], check=True)
    for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        spec, checksum = line.split()
        name, version = spec.lower().split("==")
        wheel = wheels / f"{name}-{version}-cp312-cp312-win_amd64.whl"
        if sha256(wheel) != checksum.removeprefix("--hash=sha256:"):
            raise ValueError(f"Invalid wheel checksum: {wheel.name}")
        target = runtime / "Lib/site-packages" if name == "numpy" else stage / "app/.vendor"
        with ZipFile(wheel) as archive:
            for member in archive.infolist():
                if "tests" not in Path(member.filename).parts:
                    archive.extract(member, target)


def check_runtime(stage):
    # Run the bundled interpreter with user-site packages and bytecode writing disabled.
    script = """
import sys, json
from pathlib import Path
base = Path.cwd()
sys.path.insert(0, str(base / 'app'))
import tkinter, numpy, ssl, live_subtitles, start_portable, portable_localization
import graphics_settings as settings
assert Path(sys.prefix).resolve() == (base / 'runtime').resolve()
assert settings.digest(settings.WRAPPER.read_bytes()) == settings.WRAPPER_HASH
assert numpy.__version__ == '2.3.5'
assert tkinter.Tcl().eval('info patchlevel').startswith('8.6.')
text = json.loads((base / 'app/cues.json').read_text(encoding='utf-8'))
with numpy.load(base / 'app/references.npz', allow_pickle=False) as db:
    assert set(db.files) == set(text) and len(text) > 0
print('Portable runtime OK, reference count:', len(text))
"""
    subprocess.run([str(stage / "runtime/python.exe"), "-I", "-B", "-c", script],
                   cwd=stage, check=True, timeout=60)


def main():
    if sys.platform != "win32" or sys.version_info[:2] != (3, 12) or sys.maxsize <= 2**32:
        raise SystemExit("Use a full Windows x64 installation of CPython 3.12 with Tcl/Tk.")
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as work:
        stage = Path(work) / "stage"
        stage.mkdir()
        add_patch(stage)
        add_runtime(stage)
        check_runtime(stage)
        temp_zip = Path(work) / NAME
        with ZipFile(temp_zip, "w", ZIP_DEFLATED, compresslevel=6) as archive:
            for file in sorted(stage.rglob("*")):
                if file.is_file():
                    archive.write(file, file.relative_to(stage).as_posix())
        with ZipFile(temp_zip) as archive:
            if archive.testzip() is not None:
                raise ValueError("Release CRC verification failed.")
            for name in archive.namelist():
                if (Path(name).name.lower() in {"game.exe", "bxdata.dat", "game_path.txt"}
                        or Path(name).suffix.lower() in {".bik", ".mp4", ".xwb", ".wav", ".sfofsavegame"}):
                    raise ValueError(f"Unexpected release file: {name}")
        temp_zip.replace(out / NAME)
    print(sha256(out / NAME), out / NAME)


if __name__ == "__main__":
    main()
