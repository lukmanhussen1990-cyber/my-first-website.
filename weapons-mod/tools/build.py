#!/usr/bin/env python3
"""Checks both packs and zips them into dist/Arsenal_Weapons.mcaddon."""
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BP = ROOT / "behavior_packs" / "arsenal_bp"
RP = ROOT / "resource_packs" / "arsenal_rp"
OUT = ROOT / "dist" / "Arsenal_Weapons.mcaddon"
problems = []


def need(ok, message):
    if not ok:
        problems.append(message)


def load(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        problems.append(f"{path.relative_to(ROOT)}: {error}")
        return {}


def png_size(path):
    data = path.read_bytes()[:24] if path.exists() else b""
    return struct.unpack(">II", data[16:24]) if data[:8] == b"\x89PNG\r\n\x1a\n" else None


everything = {path: load(path) for pack in (BP, RP) for path in pack.rglob("*.json")}
bp, rp = everything[BP / "manifest.json"], everything[RP / "manifest.json"]

uuids = [m["uuid"] for man in (bp, rp) for m in [man["header"], *man["modules"]]]
need(len(uuids) == len(set(uuids)), "manifest UUIDs are not unique")
link = [d for d in bp["dependencies"] if d.get("uuid") == rp["header"]["uuid"]]
need(link and link[0]["version"] == rp["header"]["version"], "behaviour pack does not point at the resource pack")

atlas = everything[RP / "textures" / "item_texture.json"]["texture_data"]
lang = (RP / "texts" / "en_US.lang").read_text(encoding="utf-8")
items = {}
for path in (BP / "items").glob("*.json"):
    item = everything[path]["minecraft:item"]
    name, parts = item["description"]["identifier"], item["components"]
    items[name] = parts
    icon = parts["minecraft:icon"]["textures"]["default"]
    need(icon in atlas, f"{name}: icon {icon} is not in item_texture.json")
    if icon in atlas:
        need(png_size(RP / f"{atlas[icon]['textures']}.png") == (16, 16), f"{name}: icon PNG missing or not 16x16")
    need(f"{parts['minecraft:display_name']['value']}=" in lang, f"{name}: no name in en_US.lang")

for path in (BP / "recipes").glob("*.json"):
    recipe = everything[path]["minecraft:recipe_shaped"]
    used = set("".join(recipe["pattern"])) - {" "}
    need(used == set(recipe["key"]), f"{path.name}: pattern and key do not match")
    need(len({len(row) for row in recipe["pattern"]}) == 1, f"{path.name}: uneven pattern rows")
    need(recipe["result"]["item"] in items, f"{path.name}: unknown result")

scripts = "\n".join(p.read_text(encoding="utf-8") for p in (BP / "scripts").glob("*.js"))
particles = {}
for path in (RP / "particles").glob("*.json"):
    info = everything[path]["particle_effect"]["description"]
    particles[info["identifier"]] = path
    need(png_size(RP / f"{info['basic_render_parameters']['texture']}.png"), f"{path.name}: texture missing")
for name in set(re.findall(r'"(arsenal:[a-z_]+)"', scripts)):
    need(name in items or name in particles, f"scripts use unknown id {name}")
for name, seconds in re.findall(r'"(arsenal:[a-z_]+)": \{ ability: \w+, cooldown: (\d+)', scripts):
    need(items[name]["minecraft:cooldown"]["duration"] * 20 == int(seconds), f"{name}: cooldown differs from script")
need((BP / "pack_icon.png").exists() and (RP / "pack_icon.png").exists(), "pack_icon.png missing")

if problems:
    sys.exit("NOT BUILT\n- " + "\n- ".join(problems))

OUT.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as addon:
    for pack in (BP, RP):
        for path in sorted(p for p in pack.rglob("*") if p.is_file()):
            entry = zipfile.ZipInfo(f"{pack.name}/{path.relative_to(pack).as_posix()}", (2025, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            addon.writestr(entry, path.read_bytes())
print(f"Built {OUT.relative_to(ROOT)}: {len(items)} items, {len(particles)} particles, {OUT.stat().st_size} bytes")
