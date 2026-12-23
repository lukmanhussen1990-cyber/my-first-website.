"""Packs BP + RP into one SCP096_Bodyguard.mcaddon. Usage: python tools/package.py"""
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'SCP096_Bodyguard.mcaddon'
FOLDERS = {'BP': 'SCP096_Bodyguard_BP', 'RP': 'SCP096_Bodyguard_RP'}

with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
    for source, name in FOLDERS.items():
        for path in sorted((ROOT / source).rglob('*')):
            if not path.is_file():
                continue
            data = path.read_bytes()
            if path.suffix == '.json':          # smaller download, same content
                data = json.dumps(json.loads(data), ensure_ascii=False, separators=(',', ':')).encode()
            entry = zipfile.ZipInfo(f'{name}/{path.relative_to(ROOT / source).as_posix()}', (2025, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o644 << 16
            archive.writestr(entry, data)
print(f'{OUT.name}: {OUT.stat().st_size / 1024:.0f} KB')
