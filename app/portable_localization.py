import json
from pathlib import Path

from graphics_settings import digest, put_file

PAYLOAD = Path(__file__).resolve().parent / "localization"
BACKUP = "FoF-118-originals"
ARCHIVE_HASH = "5ce0098faa86eb4897af48e766c7b7e70cd50dd9713fd2db8ef5eac1c7441b7e"


def change_localization(game, restore=False):
    archive = game / "Beenox" / "bxdata.dat"
    if not archive.is_file() or digest(archive.read_bytes()) != ARCHIVE_HASH:
        raise RuntimeError("此汉化适用于已验证的 1.0.0.118 底包，当前游戏的 bxdata.dat 校验不符。")

    backup = game / BACKUP
    entries = json.loads((PAYLOAD / "manifest.json").read_text(encoding="utf-8"))
    edits = json.loads((PAYLOAD / "exe-edits.json").read_text(encoding="utf-8"))
    originals = {}
    changes = {}
    for entry in entries:
        relative = Path(entry["Relative"])
        original_hash = entry["OriginalSha256"].lower()
        chinese_hash = entry["Sha256"].lower()
        path = game / relative
        before = path.read_bytes()
        before_hash = digest(before)
        saved = backup / relative
        if before_hash not in (original_hash, chinese_hash):
            raise RuntimeError(f"文件版本校验不符：{relative}")
        if saved.is_file():
            original = saved.read_bytes()
        elif before_hash == original_hash:
            original = before
        elif restore:
            raise RuntimeError("找不到这份合包保存的英文备份。此前用旧安装器装的汉化可用旧安装器恢复。")
        else:
            continue
        if digest(original) != original_hash:
            raise RuntimeError(f"英文备份校验不符：{relative}")
        originals[saved] = original
        if restore:
            after = original
        elif relative == Path("Game.exe"):
            after = bytearray(original)
            for offset, before_byte, after_byte in edits:
                if after[offset] != before_byte:
                    raise RuntimeError("Game.exe 字体补丁校验失败。")
                after[offset] = after_byte
            after = bytes(after)
        else:
            after = (PAYLOAD / relative).read_bytes()
        if digest(after) != (original_hash if restore else chinese_hash):
            raise RuntimeError(f"补丁数据校验不符：{relative}")
        if after != before:
            changes[path] = (before, after)

    if not restore and changes and len(originals) != len(entries):
        raise RuntimeError("检测到部分文件已经汉化且缺少对应英文备份。请先恢复原始文件。")
    if changes and not restore:
        for saved, original in originals.items():
            if not saved.exists():
                saved.parent.mkdir(parents=True, exist_ok=True)
                put_file(saved, original)
    completed = []
    try:
        for path, (before, after) in changes.items():
            put_file(path, after)
            completed.append((path, before))
            if digest(path.read_bytes()) != digest(after):
                raise RuntimeError(f"写入后校验失败：{path.name}")
    except (OSError, RuntimeError):
        for path, before in reversed(completed):
            put_file(path, before)
        raise
    return bool(changes)
