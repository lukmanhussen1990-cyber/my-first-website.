"""Pack both folders into MaxWallop.mcaddon. Run: python3 tools/build.py"""
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "MaxWallop.mcaddon"
PACKS = {"behavior_pack": "MaxWallop_BP", "resource_pack": "MaxWallop_RP"}

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for folder, name in PACKS.items():
        for f in sorted((ROOT / folder).rglob("*")):
            if not f.is_file() or f.name.startswith("."):
                continue
            if f.suffix == ".json":
                json.loads(f.read_text(encoding="utf-8"))          # stop here if a file is broken
            z.write(f, f"{name}/{f.relative_to(ROOT / folder).as_posix()}")
print(OUT.name, OUT.stat().st_size // 1024, "KB,", len(zipfile.ZipFile(OUT).namelist()), "files")
