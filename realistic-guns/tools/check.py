#!/usr/bin/env python3
"""Checks that every file parses and that everything one file refers to really exists."""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RP, BP = os.path.join(ROOT, "RP"), os.path.join(ROOT, "BP")
bad, docs = [], {}
for base, _, files in os.walk(ROOT):
    if "/tools" in base: continue
    for f in files:
        p = os.path.join(base, f)
        if f.endswith(".json"):
            try: docs[os.path.relpath(p, ROOT)] = json.load(open(p, encoding="utf-8"))
            except Exception as e: bad.append(f"{p}: {e}")
def need(ok, msg):
    if not ok: bad.append(msg)
rp = lambda r: os.path.join(RP, r)
geos, anims, rcs, parts, controllers, items = {}, {}, set(), set(), set(), {}
for p, d in ((p, d) for p, d in docs.items() if isinstance(d, dict)):
    for g in d.get("minecraft:geometry", []): geos[g["description"]["identifier"]] = {b["name"] for b in g["bones"]}
    for k, a in d.get("animations", {}).items(): anims[k] = a
    rcs |= set(d.get("render_controllers", {})); controllers |= set(d.get("animation_controllers", {}))
    if "particle_effect" in d:
        desc = d["particle_effect"]["description"]; parts.add(desc["identifier"])
        tex = desc["basic_render_parameters"]["texture"]
        need(os.path.exists(rp(tex + ".png")) or tex.startswith("textures/particle/"), f"{p}: no texture {tex}")
    if "minecraft:item" in d: items[d["minecraft:item"]["description"]["identifier"]] = d["minecraft:item"]
icons = docs["RP/textures/item_texture.json"]["texture_data"]
for k, v in icons.items(): need(os.path.exists(rp(v["textures"] + ".png")), f"icon {k}: no {v['textures']}")
for i, it in items.items():
    ic = it["components"]["minecraft:icon"]; ic = ic if isinstance(ic, str) else ic.get("texture") or ic["textures"]["default"]
    need(ic in icons, f"item {i}: icon {ic} is not in item_texture.json")
lang = open(rp("texts/en_US.lang"), encoding="utf-8").read()
for i, it in items.items():
    n = it["components"].get("minecraft:display_name", {}).get("value", f"item.{i}")
    need(f"{n}=" in lang, f"item {i}: no name {n}")
for p, d in ((p, d) for p, d in docs.items() if isinstance(d, dict)):
    if "minecraft:attachable" in d:
        a = d["minecraft:attachable"]["description"]
        need(a["identifier"] in items, f"{p}: no item {a['identifier']}")
        for g in a["geometry"].values(): need(g in geos, f"{p}: no geometry {g}")
        for x in a["textures"].values(): need(os.path.exists(rp(x + ".png")) or x.startswith("textures/misc"), f"{p}: no texture {x}")
        for r in a["render_controllers"]: need((r if isinstance(r, str) else list(r)[0]) in rcs, f"{p}: no render controller {r}")
        for k, x in a["animations"].items():
            need(x in anims or x in controllers, f"{p}: no animation {x}")
            for b in anims.get(x, {}).get("bones", {}): need(b in geos[a["geometry"]["default"]], f"{x}: bone {b} missing in model")
        for s in a["scripts"].get("animate", []): need((s if isinstance(s, str) else list(s)[0]) in a["animations"], f"{p}: animate {s}")
    if "minecraft:recipe_shaped" in d:
        r = d["minecraft:recipe_shaped"]
        need(r["result"]["item"] in items, f"{p}: result {r['result']}")
        used = set("".join(r["pattern"])) - {" "}
        need(used == set(r["key"]), f"{p}: pattern {used} key {set(r['key'])}")
        need(len({len(x) for x in r["pattern"]}) == 1, f"{p}: uneven pattern")
defs = docs["RP/sounds/sound_definitions.json"]["sound_definitions"]
for k, v in defs.items():
    for s in v["sounds"]: need(os.path.exists(rp(s["name"] + ".ogg")), f"sound {k}: no {s['name']}")
js = "".join(open(os.path.join(BP, "scripts", f), encoding="utf-8").read() for f in os.listdir(os.path.join(BP, "scripts")))
for x in re.findall(r'spawnParticle\((?:[^"()]*\? )?"(guns:\w+)"', js) + re.findall(r'"(guns:(?:casing\w*|spark|impact))"', js): need(x in parts, f"script: no particle {x}")
for x in set(re.findall(r'"(guns\.\w+)"', js)): need(x in defs, f"script: no sound {x}")
for g in re.findall(r'"?guns:(\w+)"?: ?{', js):
    for a in ("hold", "reload"): need(f"animation.guns.player.{a}_{g}" in anims, f"script: no player animation {a}_{g}")
    need(f"guns.shot.{g}" in defs, f"no shot sound for {g}")
for l in open(os.path.join(BP, "functions/guns/all.mcfunction")): need(l.split()[2] in items, f"function: {l}")
m = [docs[f"{k}/manifest.json"] for k in ("RP", "BP")]
ids = [x for d in m for x in [d["header"]["uuid"]] + [y["uuid"] for y in d["modules"]]]
need(len(set(ids)) == len(ids), "duplicate uuid")
need(m[1]["dependencies"][0]["uuid"] == m[0]["header"]["uuid"], "BP does not depend on RP")
for k in ("RP", "BP"): need(os.path.exists(os.path.join(ROOT, k, "pack_icon.png")), f"{k}: no pack icon")
print(f"{len(docs)} json files, {len(items)} items, {len(geos)} models, {len(anims)} animations, {len(parts)} particles, {len(defs)} sounds")
print("\n".join(bad) or "all references resolve"); sys.exit(bool(bad))
