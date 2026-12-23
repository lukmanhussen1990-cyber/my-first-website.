#!/usr/bin/env python3
"""Checks that everything the pack names exists, then writes RealisticDisasters.mcaddon."""
import json, os, re, sys, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RP, BP = ROOT + "/RP", ROOT + "/BP"
J = lambda p: json.load(open(p, encoding="utf-8")); bad = []
files = lambda d, e: [os.path.join(a, f) for a, _, fs in os.walk(d) for f in fs if f.endswith(e)]
js = "\n".join(open(f, encoding="utf-8").read() for f in files(BP + "/scripts", ".js"))
lang = open(RP + "/texts/en_US.lang", encoding="utf-8").read()
sounds = J(RP + "/sounds/sound_definitions.json")["sound_definitions"]; parts = {J(f)["particle_effect"]["description"]["identifier"] for f in files(RP + "/particles", ".json")}
geos = {g["description"]["identifier"] for f in files(RP + "/models", ".json") for g in J(f)["minecraft:geometry"]}; an = J(RP + "/animations/rdp.animation.json")["animations"]; ac = J(RP + "/animation_controllers/rdp.animation_controllers.json")["animation_controllers"]; rc = J(RP + "/render_controllers/rdp.render_controllers.json")["render_controllers"]
for s in set(re.findall(r'"(rdp\.[a-z_]+\.[a-z0-9_]+)"', js)):
    if s not in sounds and s + "=" not in lang: bad.append("sound or text " + s)
for p in set(re.findall(r'spark\([^"]*"(rdp:[a-z_]+)"', js)): bad += [] if p in parts else ["particle " + p]
for n in set(re.findall(r'wantFog\([^,]+, "([a-z]+)"', js)): bad += [] if os.path.exists(f"{RP}/fogs/{n}_10.json") else ["fog " + n]
for a in set(re.findall(r'"(animation\.rdp\.[a-z._]+)"', js)): bad += [] if a in an else ["animation " + a]
for s in sounds.values():
    for f in s["sounds"]: bad += [] if os.path.exists(f"{RP}/{f['name']}.ogg") else ["file " + f["name"]]
for f in files(RP + "/entity", ".json") + files(RP + "/attachables", ".json"):
    d = list(J(f).values())[1]["description"]
    bad += [f"{f}: {g}" for g in d["geometry"].values() if g not in geos] + [f"{f}: {t}" for t in d["textures"].values() if not os.path.exists(f"{RP}/{t}.png")] + [f"{f}: {a}" for a in d.get("animations", {}).values() if a not in an and a not in ac] + [f"{f}: {r}" for r in d["render_controllers"] if r not in rc]
terrain = J(RP + "/textures/terrain_texture.json")["texture_data"]; item = J(RP + "/textures/item_texture.json")["texture_data"]
for t in list(terrain.values()) + list(item.values()): bad += [] if os.path.exists(f"{RP}/{t['textures']}.png") else ["texture " + t["textures"]]
for f in files(BP + "/blocks", ".json"):
    s = open(f).read(); bad += [f"{f}: {t}" for t in re.findall(r'"texture": "(rdp_\w+)"', s) if t not in terrain] + [f"{f}: {g}" for g in re.findall(r'"(geometry\.rdp\.\w+)"', s) if g not in geos]
for f in files(BP + "/items", ".json"): bad += [f"{f}: {t}" for t in re.findall(r'"minecraft:icon": "(\w+)"', open(f).read()) if t not in item]
for f in files(BP + "/entities", ".json"):
    n = J(f)["minecraft:entity"]["description"]["identifier"].split(":")[1]; bad += [] if os.path.exists(f"{RP}/entity/{n}.entity.json") else ["no look for " + n]
print("missing:", bad or "nothing")
out = ROOT + "/RealisticDisasters.mcaddon"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for d in ("BP", "RP"):
        for f in sorted(files(f"{ROOT}/{d}", "")):
            if f.endswith((".json", ".js", ".lang", ".png", ".ogg", ".mcfunction")): z.write(f, f"RealisticDisasters_{d}/" + os.path.relpath(f, f"{ROOT}/{d}"))
print(out, round(os.path.getsize(out) / 1e6, 2), "MB")
sys.exit(1 if bad else 0)
