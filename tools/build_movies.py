"""Burn the seven ASS files onto local HD sources, then encode game-compatible Bink 1."""
import argparse
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SUBS = ROOT / "subtitles"
FRAMES = {"intro": 7299, "mb_plot": 9441, "mb_loc1": 8480, "mb_loc2": 17162,
          "mb_loc3": 10368, "mb_loc4": 8341, "mb_loc5": 8467}


def read_header(stream, name):
    data = stream.read(56)
    if len(data) != 56:
        raise ValueError(f"{name}: incomplete Bink header")
    fields = tuple(struct.unpack_from("<I", data, i)[0] for i in (8, 20, 24, 28, 32, 40))
    if data[:4] != b"BIKi" or fields != (FRAMES[name], 1280, 704, 60, 1, 1):
        raise ValueError(f"{name}: expected the HD Bink 1 source, got {data[:4]} {fields}")
    return data[44:56]


def process(args, name):
    filename = name + ".bik"
    ass = SUBS / f"{name}.zh.ass"
    if not ass.is_file():
        raise FileNotFoundError(ass)
    if name == "mb_plot" and not (args.english and args.english.is_file()):
        raise ValueError("Pass the English original mb_plot.bik as --english")
    if args.hd.is_dir():
        source = args.hd / filename
        with source.open("rb") as stream:
            audio_header = read_header(stream, name)
    else:
        with ZipFile(args.hd) as archive, archive.open("movies/" + filename) as stream:
            audio_header = read_header(stream, name)
    if args.check_only:
        print(f"{name}: HD header OK ({FRAMES[name]} frames), {ass.name}")
        return

    args.out.mkdir(parents=True, exist_ok=True)
    dest = args.out / filename
    if dest.exists():
        raise FileExistsError(f"Output already exists: {dest}. Choose a new --out directory.")
    with tempfile.TemporaryDirectory(dir=args.out) as folder:
        temp = Path(folder)
        if not args.hd.is_dir():
            source = temp / ("source_" + filename)
            with ZipFile(args.hd) as archive, archive.open("movies/" + filename) as stream:
                with source.open("wb") as file:
                    shutil.copyfileobj(stream, file)
        mp4 = temp / f"{name}_zh.mp4"
        target = temp / filename
        ffmpeg = [args.ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror"]
        inputs = ["-i", source]
        mapping = ["-map", "0:v:0", "-map", "0:a:0"]
        if name == "mb_plot":
            inputs += ["-i", args.english]
            mapping = ["-map", "0:v:0", "-map", "1:a:0", "-metadata:s:a:0", "language=eng"]
        subprocess.run([*ffmpeg, *inputs, *mapping, "-vf", "ass=" + ass.name, "-c:v", "libx264",
                        "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac",
                        "-b:a", "192k", "-movflags", "+faststart", mp4], cwd=SUBS, check=True)
        subprocess.run([args.rad, "binkc", mp4, target, f"/Include(1-{FRAMES[name]})",
                        "/Bink1Old", "/DataRate2040000", "/KeyRate650000", "/SoundCompress4",
                        "/CPUs6", "/Overwrite", "/AutoClose"], check=True)
        with target.open("rb") as stream:
            if read_header(stream, name) != audio_header:
                raise ValueError(f"{name}: audio metadata differs from HD source")
        subprocess.run([*ffmpeg, "-threads", "2", "-i", target, "-map", "0:v:0", "-map", "0:a:0",
                        "-f", "null", "-"], check=True)
        target.rename(dest)
        print(f"{name}: verified {dest}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hd", type=Path, required=True, help="HD movies directory or archive with movies/*.bik")
    parser.add_argument("--english", type=Path, help="Original English mb_plot.bik")
    parser.add_argument("--ffmpeg", default="ffmpeg.exe")
    parser.add_argument("--rad", default="radvideo64.exe")
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "movies")
    parser.add_argument("--only", choices=FRAMES)
    parser.add_argument("--check-only", action="store_true", help="Check inputs and headers without encoding")
    args = parser.parse_args()
    args.hd = args.hd.resolve()
    args.out = args.out.resolve()
    if args.english:
        args.english = args.english.resolve()
    if not args.check_only:
        for option in ("ffmpeg", "rad"):
            executable = shutil.which(getattr(args, option))
            if not executable:
                parser.error(f"Specify a valid --{option} path")
            setattr(args, option, str(Path(executable).resolve()))
    for name in ([args.only] if args.only else FRAMES):
        process(args, name)


if __name__ == "__main__":
    main()
