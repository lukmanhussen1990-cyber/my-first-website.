#!/usr/bin/env python3
"""Writes the resource pack: models, animations, textures, icons, particles, fog, sounds."""
import json, math, os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/art"]
import numpy as np
from PIL import Image
import content as C, effects as E, icons, worms
from model import Model, save_json, save_png
from noise import cells, fbm, hexc, mix, ramp, smooth
from rig import pack
RP, BP = os.path.dirname(HERE) + "/RP", os.path.dirname(HERE) + "/BP"
CACHE = os.environ.get("RDP_CACHE", "/tmp")
P = lambda n: f"query.property('rdp:{n}')"
anims, ctl, rcs = {}, {}, {}


def rc(name, tex="Texture.default", arrays=None, **more):
    d = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": [tex], **more}
    if arrays: d["arrays"] = {"textures": {"Array.skins": arrays}}
    rcs[f"controller.render.rdp.{name}"] = d


def client(name, material, textures, geo=None, moves=None, animate=None, render="simple", egg=None, scripts=None):
    d = {"identifier": f"rdp:{name}", "materials": {"default": material}, "textures": {k: f"textures/entity/rdp/{v}" for k, v in textures.items()}, "geometry": {"default": f"geometry.rdp.{geo or name}"}, "render_controllers": [f"controller.render.rdp.{render}"]}
    s = dict(scripts or {})
    if moves: d["animations"] = moves; s["animate"] = animate or list(moves)
    if s: d["scripts"] = s
    if egg: d["spawn_egg"] = {"texture": egg}
    save_json(f"{RP}/entity/{name}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": d}})


def geo(m): save_json(f"{RP}/models/entity/rdp/{m.name}.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [m.geometry()]})
def skin(name, img): save_png(f"{RP}/textures/entity/rdp/{name}.png", img)
def molang(name, bones): anims[f"animation.rdp.{name}"] = {"loop": True, "bones": bones}


# ------------------------------------------------------------------ worms
def worm(kind, make, moves, name, prop):
    o = make(); o.m.pack(); geo(o.m)
    for fed in (False, True):
        f = f"{CACHE}/{kind}{'_fed' if fed else ''}.pkl"
        if os.path.exists(f): img = pickle.load(open(f, "rb"))
        else: o.fed = fed; img = o.m.bake(rays=16, reach=6 if kind == "adult" else 2, strength=0.55)
        skin(name + ("_fed" if fed else ""), img)
    mv = moves(o)
    for k, a in mv.items(): anims[f"animation.rdp.{kind}.{k}"] = pack(a)
    rc(name, f"Array.skins[{P(prop)}]", ["Texture.default", "Texture.fed"])
    return {k: f"animation.rdp.{kind}.{k}" for k in mv}


def states(name, table, blend):
    """table: {state: (condition, [animations])}; the first one is the normal state."""
    st, first = {}, next(iter(table))
    for s, (cond, play) in table.items():
        st[s] = {"animations": play, "transitions": [{o: c} for o, (c, _) in table.items() if o != s and c], "blend_transition": blend.get(s, 0.2)}
        if s != first: st[s]["transitions"].append({first: f"!({cond})"})
    ctl[f"controller.animation.rdp.{name}"] = {"initial_state": first, "states": st}


def worms_():
    walk = "query.is_in_water ? 0.0 : math.clamp(query.modified_move_speed * 2.5, 0.0, 1.0)"
    hurt = "query.hurt_time > 0 ? 0.8 : 0.0"
    mv = worm("adult", worms.adult, worms.adult_moves, "adult_worm", "fed")
    is_ = lambda s: f"query.is_alive && {P('state')} == '{s}'"
    states("adult", {"idle": ("", ["rest", {"look": "1.0"}, {"crawl": walk}, {"swim": "query.is_in_water ? 0.7 : 0.0"}]), "dead": ("!query.is_alive", ["die"]), "under": (is_("burrow"), ["burrow"]), "burst": (is_("ambush"), ["burst"]), "dive": (is_("dive"), ["dive"]), "bite": (is_("bite"), ["bite"]), "swallow": (is_("swallow"), ["swallow", "chew"])}, {"under": 0.0, "dive": 0.05, "burst": 0.3})
    client("adult_worm", "entity_emissive_alpha", {"default": "adult_worm", "fed": "adult_worm_fed"}, moves={**mv, "ctl": "controller.animation.rdp.adult"}, animate=["alive", "ctl", {"hurt": hurt}], render="adult_worm", egg="rdp_adult_worm_egg", scripts={"should_update_bones_and_effects_offscreen": "1.0"})
    mv = worm("larva", worms.larva, worms.larva_moves, "larva", "clinging")
    cl = P("clinging")
    states("larva", {"free": ("", ["rest", {"crawl": walk}, {"swim": "query.is_in_water ? 1.0 : 0.0"}]), "dead": ("!query.is_alive", ["die"]), "cling": (f"query.is_alive && {cl}", ["cling", "chew"]), "climb": (f"query.is_alive && !{cl} && query.is_wall_climbing", ["climb"]), "jump": (f"query.is_alive && !{cl} && !query.is_wall_climbing && !query.is_on_ground && !query.is_in_water && !query.is_riding", ["jump"])}, {})
    client("larva", "entity_emissive_alpha", {"default": "larva", "fed": "larva_fed"}, moves={**mv, "ctl": "controller.animation.rdp.larva"}, animate=["alive", "ctl", {"hurt": hurt}], render="larva", egg="rdp_larva_egg")


# ------------------------------------------------------------------ storms and other bodies
def bodies():
    T = "query.life_time"
    built = {}
    for f in (E.debris, E.bomb, E.hail, E.meteor, E.bolt, E.tornado, E.column, lambda: E.wall("dust_wall", ["#7d6140", "#a3835a", "#c4a679", "#dfc79c", "#f2e2c0"], (760, 360), 0.8, 1.15, 3), E.wave, E.fire_cloud, E.mound, E.mask):
        m = f(); m.bake(rays=16, reach=6, strength=0.5); geo(m); built[m.name] = m
        if m.name not in ("tornado", "fire_cloud"): skin(m.name, m.image)
    rc("simple"); rc("glow", ignore_lighting=True)
    see = {"uv_anim": {"offset": ["0.0", "0.0"], "scale": ["1.0", "1.0"]}, "light_color_multiplier": 1.5}
    rc("mist", **see)
    s = P("size")
    molang("debris", {"tumble": {"rotation": [f"{T} * 230 * {P('spin')}", f"{T} * 90", f"{T} * 150 * {P('spin')}"]}, "rightItem": {"scale": 2.667}})
    client("debris", "entity_alphatest", {"default": "debris"}, moves={"move": "animation.rdp.debris"})
    for n, geo_, mat in (("lava_bomb", "lava_bomb", "entity_emissive_alpha"), ("hailstone", "hailstone", "entity_alphatest")):
        molang(n, {"root": {"scale": s}, "tumble": {"rotation": [f"{T} * 310", f"{T} * 170", f"{T} * 90"]}})
        client(n, mat, {"default": n}, moves={"move": f"animation.rdp.{n}"})
    molang("meteor", {"root": {"scale": s}, "rock": {"rotation": [f"{T} * 120", f"{T} * 75", 0.0]}, "fire": {"rotation": [0.0, f"{T} * 400", 0.0], "scale": [f"0.01 + {P('glow')} * (1.0 + 0.08 * math.sin({T} * 1500))", f"0.01 + {P('glow')} * (1.15 + 0.22 * math.sin({T} * 1130))", f"0.01 + {P('glow')} * (1.0 + 0.08 * math.sin({T} * 1500))"]}})
    client("meteor", "entity_emissive_alpha", {"default": "meteor"}, moves={"move": "animation.rdp.meteor"}, scripts={"should_update_bones_and_effects_offscreen": "1.0"})
    molang("bolt", {"root": {"scale": [1.0, P("tall"), 1.0]}, **{f"shape{i}": {"scale": f"{P('shape')} == {i} ? 1.0 : 0.0"} for i in range(4)}})
    client("bolt", "entity_emissive_alpha", {"default": "bolt"}, moves={"move": "animation.rdp.bolt"}, render="glow")
    # Tornado: the rings turn at different speeds, come down one after the other and sway.
    p, d, b = P("power"), P("down"), {}
    b["root"] = {"scale": [f"0.42 + 0.17 * {p}", f"0.94 + 0.04 * {p}", f"0.42 + 0.17 * {p}"]}
    for i in range(9):
        k = f"math.clamp({d} * 10 - {8 - i}, 0.001, 1.0)"
        b[f"ring{i}"] = {"rotation": [0.0, f"{T} * {-(520 - 42 * i)}", 0.0], "scale": [k, k, k], "position": [f"math.sin({T} * 42 + {i * 26}) * {4 + 5 * abs(i - 3):.0f}", 0.0, f"math.cos({T} * 35 + {i * 23}) * {4 + 5 * abs(i - 3):.0f}"]}
    for i in range(3):
        k = f"math.clamp({d} * 6 - 5, 0.001, 1.0) * (1.0 + 0.07 * math.sin({T} * {200 + 60 * i}))"
        b[f"dust{i}"] = {"rotation": [0.0, f"{T} * {-(380 - 90 * i)}", 0.0], "scale": [k, k, k]}
    molang("tornado", b)
    tints = {"earth": "#a08260", "sand": "#e8d09c", "stone": "#a5a5a5", "water": "#f2f8fb", "red": "#c87a4e", "dark": "#56545a"}
    for k, c in tints.items():
        img = built["tornado"].image.copy(); img[..., :3] *= hexc(c) * 1.12; skin(f"tornado_{k}", img)
    rc("tornado", f"Array.skins[{P('tint')}]", [f"Texture.{k}" for k in tints], **see)
    client("tornado", "breeze_wind", {k: f"tornado_{k}" for k in tints}, moves={"move": "animation.rdp.tornado"}, render="tornado", scripts={"should_update_bones_and_effects_offscreen": "1.0"})
    b = {"root": {"scale": [f"0.45 + 0.16 * {p}", f"0.42 + 0.13 * {p}", f"0.45 + 0.16 * {p}"]}}
    for i in range(7):
        k = f"math.clamp({P('rise')} * 8 - {i}, 0.001, 1.0) * (1.0 + 0.05 * math.sin({T} * 60 + {i * 50}))"
        b[f"ring{i}"] = {"rotation": [0.0, f"{T} * {(24 - 2 * i) * (1 if i % 2 else -1)}", 0.0], "scale": [k, k, k]}
    molang("ash_column", b)
    client("ash_column", "breeze_wind", {"default": "ash_column"}, moves={"move": "animation.rdp.ash_column"}, render="mist", scripts={"should_update_bones_and_effects_offscreen": "1.0"})
    molang("dust_wall", {"root": {"scale": [f"0.7 + 0.12 * {p}", f"(0.35 + 0.13 * {p}) * (0.02 + 0.98 * {P('rise')})", 1.0]}, **{f"layer{i}": {"position": [f"math.sin({T} * {24 + 9 * i} + {i * 90}) * 26", f"math.sin({T} * {40 + 7 * i} + {i * 60}) * 6", 0.0]} for i in range(3)}})
    client("dust_wall", "breeze_wind", {"default": "dust_wall"}, moves={"move": "animation.rdp.dust_wall"}, render="mist", scripts={"should_update_bones_and_effects_offscreen": "1.0"})
    h, r = P("height"), P("rise")
    molang("wave", {"body": {"scale": [f"{P('wide')} / 16", f"{h} * (0.02 + 0.98 * {r})", f"{h} * (0.2 + 0.4 * {r})"]}, "foam": {"position": [0.0, f"math.sin({T} * 210) * 0.4", f"math.sin({T} * 150) * 0.5"]}})
    client("wave", "breeze_wind", {"default": "wave"}, moves={"move": "animation.rdp.wave"}, render="mist", scripts={"should_update_bones_and_effects_offscreen": "1.0"})
    molang("fire_cloud", {"root": {"scale": s}, **{f"puff{i}": {"rotation": [0.0, f"{T} * {40 + 17 * i}", f"math.sin({T} * {70 + 11 * i}) * 14"], "position": [0.0, f"math.sin({T} * {120 + 20 * i} + {i * 50}) * 2.5", 0.0], "scale": f"1.0 + 0.16 * math.sin({T} * {160 + 25 * i} + {i * 70})"} for i in range(7)}})
    for i in range(4):
        img = built["fire_cloud"].image.copy(); img[..., 3] *= 1 - i * 0.25; img[..., :3] = mix(img[..., :3], hexc("#4a4340"), i * 0.22); skin(f"fire_cloud{i}", img)
    rc("fire_cloud", f"Array.skins[math.floor({P('fade')} * 3.9)]", [f"Texture.t{i}" for i in range(4)], ignore_lighting=True, uv_anim=see["uv_anim"])
    client("fire_cloud", "breeze_wind", {f"t{i}": f"fire_cloud{i}" for i in range(4)}, moves={"move": "animation.rdp.fire_cloud"}, render="fire_cloud")
    molang("mound", {"root": {"scale": s}, "clods": {"rotation": [0.0, f"{T} * 70", 0.0], "position": [0.0, f"math.sin({T} * 700) * 0.7", 0.0]}, **{f"heap{i}": {"rotation": [f"math.sin({T} * {500 + 90 * i}) * 5", 0.0, f"math.cos({T} * {430 + 70 * i}) * 5"]} for i in range(3)}})
    client("mound", "entity_alphatest", {"default": "mound"}, moves={"move": "animation.rdp.mound"})
    client("biome_probe", "entity_alphatest", {"default": "hailstone"}, geo="hailstone", scripts={"scale": "0.0"})
    save_json(f"{RP}/attachables/gas_mask.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {"identifier": "rdp:gas_mask", "materials": {"default": "entity_alphatest"}, "textures": {"default": "textures/entity/rdp/gas_mask"}, "geometry": {"default": "geometry.rdp.gas_mask"}, "render_controllers": ["controller.render.rdp.simple"]}}})
    thin = {b: {"scale": [0.8, 1.0, 0.8]} for b in ("body", "rightArm", "leftArm", "rightLeg", "leftLeg")}
    molang("player.thin", thin)
    anims["animation.rdp.player.normal"] = {"loop": False, "animation_length": 0.1, "bones": {b: {"scale": 1.0} for b in thin}}


# ------------------------------------------------------------------ blocks
def tile(n, fn, name, frames=1):
    y, x = np.mgrid[0:n, 0:n] / n
    out = [np.clip(fn(x, y, f / frames), 0, 1) for f in range(frames)]
    out = [np.concatenate([o, np.ones(o.shape[:2] + (1,))], -1) if o.shape[-1] == 3 else o for o in out]
    save_png(f"{RP}/textures/blocks/rdp/{name}.png", np.concatenate(out, 0))


def seam(x, y, f, seed, o=3, z=0.0): return fbm(np.stack([x * f, y * f, x * 0 + z], -1), o, seed, period=(f, f, 0))
def cell(x, y, f, seed, z=0.0): return cells(np.stack([x * f, y * f, x * 0 + z], -1), seed, period=(f, f, 0))


def blocks():
    grain = lambda cols, seed, f=4, c=1.5, low=0.5: lambda x, y, t: ramp(low + c * (seam(x, y, f, seed) - 0.5) + 0.35 * (seam(x, y, 16, seed + 9, 1) - 0.5), cols, 9)
    dirt = ["#5a3f2b", "#6f4e36", "#866043", "#9a7050", "#b08a63"]

    def cracked(cols, seed, f, crack, w=0.10, low=0.55):
        def fn(x, y, t):
            d, e, i = cell(x, y, f, seed)
            return mix(ramp(low + 0.9 * (seam(x, y, 8, seed + 3) - 0.5) + 0.35 * (i - 0.5), cols, 8), hexc(crack), smooth(w, w * 0.3, e))
        return fn

    def hot(cols, seed, f, heat):
        def fn(x, y, t):
            z = 1.2 * math.sin(2 * math.pi * t) * 0.35
            d, e, i = cell(x, y, f, seed, z + 0.5)
            g = np.clip(smooth(heat, heat * 0.2, e) * (0.75 + 0.35 * math.sin(2 * math.pi * t + 1)) + 0.25 * smooth(0.6, 0.8, seam(x, y, 4, seed + 1, 3, z)), 0, 1)
            return mix(ramp(0.4 + 1.1 * (seam(x, y, 8, seed + 5) - 0.5) + 0.4 * (i - 0.5), cols, 8), ramp(g * 0.9 + 0.1, ["#7a1204", "#d8420a", "#ff8c1a", "#ffd95a"], 7), g)
        return fn

    def flesh(x, y, t):
        d, e, i = cell(x, y, 4, 5); n = seam(x, y, 8, 8)
        c = ramp(0.55 + 1.0 * (n - 0.5) + 0.3 * (0.5 - d), ["#3a0e16", "#6b2129", "#9a3f43", "#c26d68", "#e2a296"], 9)
        c = mix(c, hexc("#4d0f1a"), smooth(0.10, 0.03, e)); c = mix(c, hexc("#ffd8cc"), 0.6 * (seam(x, y, 16, 12, 2) > 0.72)); return mix(c, hexc("#7a1830"), smooth(0.03, 0.01, np.abs(seam(x, y, 4, 30) - 0.5)))
    tile(32, flesh, "nest_flesh")
    tile(16, grain(["#2e2c2e", "#434144", "#5a585b", "#727073", "#8f8d90"], 3), "ash"); tile(16, grain(["#cdb77d", "#d9c68f", "#e3d3a1", "#ede0b5", "#f6eecb"], 4), "drift")
    bark = lambda x, y, t: mix(ramp(0.45 + 1.3 * (fbm(np.stack([x * 8, y * 2, x * 0], -1), 3, 6, period=(8, 2, 0)) - 0.5), ["#080707", "#161312", "#282321", "#3c3532", "#5b524d"], 8), hexc("#e2560f"), 0.8 * smooth(0.055, 0.02, cell(x, y, 3, 41)[1]) * (seam(x, y, 2, 77) > 0.56))
    tile(16, bark, "charred_side")
    tile(16, lambda x, y, t: ramp(0.45 + 0.35 * np.sin(np.hypot(x - 0.5, y - 0.5) * 42) + 0.8 * (seam(x, y, 8, 6) - 0.5), ["#0b0909", "#1c1816", "#332c28", "#4f4640"], 7), "charred_top")
    top = grain(["#171210", "#28201b", "#3b3029", "#52453b", "#6e6256"], 14); tile(16, top, "scorched_top")
    tile(16, lambda x, y, t: mix(grain(dirt, 21)(x, y, t), top(x, y, t), (y < 0.22 + 0.16 * seam(x, y * 0, 8, 4)) * 1.0), "scorched_side")
    tile(16, cracked(["#6b4a32", "#86603f", "#a07850", "#b89067"], 9, 3, "#2c1a0f", 0.12), "cracked_top"); tile(16, grain(["#8a7448", "#9d8556", "#ae9665", "#bfa877", "#cfba8c"], 15), "wet_sand")
    tile(32, hot(["#141014", "#241d22", "#3a3036", "#57494d"], 17, 3, 0.22), "hot_meteorite", 8); tile(32, cracked(["#1b181c", "#2b272c", "#423c42", "#5e565c", "#7e757a"], 17, 3, "#0b090b", 0.10), "meteorite"); tile(32, hot(["#120c0a", "#271a14", "#40291d", "#5e3b28"], 27, 3, 0.42), "lava_crust", 12)

    def fire(x, y, t):
        a = 0
        for k, (c, w, h) in enumerate(((0.2, 0.17, 0.72), (0.5, 0.22, 0.98), (0.8, 0.17, 0.78))):
            yy = 1 - y; sway = 0.09 * np.sin(2 * math.pi * (t + k * 0.31) + yy * 7)
            tall = h * (0.86 + 0.14 * math.sin(2 * math.pi * (t * 2 + k * 0.4)))
            a = np.maximum(a, np.clip(1 - np.abs(x - c - sway * yy) / (w * np.clip(1 - yy / tall, 0, 1) ** 0.7 + 1e-6), 0, 1) * (yy < tall))
        n = fbm(np.stack([x * 6, y * 5 + t * 5, x * 0], -1), 2, 5, period=(0, 5, 0)); a = a + (n - 0.5) * 0.5 * (a > 0)
        return np.concatenate([ramp(a * 1.15 + 0.12, ["#b32a05", "#f0650c", "#ffa526", "#ffdd66", "#fff8cf"], 6), ((a > 0.16) * 1.0)[..., None]], -1)
    tile(16, fire, "wildfire", 16)

    def threads(x, y, t):
        a = 0 * x
        for k in range(9):
            c = (k + 0.5) / 9 + 0.03 * math.sin(k * 7); s = c + 0.05 * np.sin(y * 6 + k); a = np.maximum(a, smooth(0.035, 0.012, np.abs(x - s)) * (y < 0.45 + 0.55 * ((k * 37) % 11) / 10))
        a = np.maximum(a, 0.7 * smooth(0.03, 0.01, np.abs(y - 0.3 - 0.12 * np.sin(x * 9)))); a = np.maximum(a, 0.55 * smooth(0.03, 0.01, np.abs(y - 0.62 - 0.1 * np.sin(x * 7 + 2))))
        return np.concatenate([ramp(0.4 + 0.6 * seam(x, y, 8, 6), ["#b9a58a", "#e2d3bb", "#fbf5e6"], 6), (a * 0.85)[..., None]], -1)
    tile(32, threads, "slime_threads")

    def weed(x, y, t):
        a = 0 * x
        for k in range(7):
            c = (k + 0.5) / 7; a = np.maximum(a, (np.abs(x - c - 0.07 * np.sin(y * 8 + k * 2)) < 0.045 + 0.02 * (k % 2)) * (y > 0.12 + 0.1 * (k * 3 % 5)))
        return np.concatenate([ramp(0.5 + 1.1 * (seam(x, y, 8, 3) - 0.5), ["#16301a", "#26502a", "#3d7434", "#6a9a45"], 7), (a * 1.0)[..., None]], -1)
    tile(16, weed, "seaweed")

    # Egg cluster: glassy eggs on a slimy foot, with curled larvae inside.
    m = Model("egg_cluster", (64, 64), (1, 1, (0, 0.5, 0)), 1.08); m.bone("root", (0, 0, 0)); rng = np.random.default_rng(3)
    base = lambda p, c: ramp(0.45 + 1.2 * (fbm(c["w"] * 0.5, 3, 4) - 0.5), ["#5b2329", "#8c4a48", "#bd7e72", "#e0b39e"], 8)

    def egg(p, c):
        u, v = c["u"], c["v"]; n = fbm(c["w"] * 0.5, 3, 9); r = np.hypot(u - 0.5, (v - 0.5))
        col = ramp(0.72 + 0.6 * (n - 0.5) - 0.25 * v, ["#a8542c", "#d88a4c", "#f0b878", "#fbdcae", "#fff4dc"], 9)
        return mix(mix(col, hexc("#7a1c14"), 0.75 * (np.abs(r - 0.22) < 0.09) * (u > 0.3)), hexc("#ffffff"), 0.8 * (np.hypot(u - 0.24, v - 0.2) < 0.1))
    m.box("root", (0, 0.6, 0), (12.5, 1.2, 12.5), base, faces=("north", "south", "east", "west", "up", "down")); m.box("root", (0.4, 1.3, -0.2), (9, 1.6, 10), base, rotation=(0, 22, 0))
    for (x, z, s, h) in ((-3.4, -3.2, 3.9, 5.2), (1.4, -3.8, 4.4, 6.2), (4.1, 0.6, 3.7, 4.8), (-0.6, 0.6, 4.8, 8.2), (-4.2, 1.8, 3.6, 4.4), (1.8, 4.2, 4.0, 5.4), (-2.0, 4.6, 3.2, 3.8)):
        t = (rng.uniform(-9, 9), rng.uniform(0, 80), rng.uniform(-9, 9)); m.box("root", (x, h / 2 + 0.7, z), (s, h * 0.72, s), egg, rotation=t); m.box("root", (x, h / 2 + 0.7, z), (s * 0.72, h, s * 0.72), egg, rotation=t)
    m.bake(rays=16, reach=5, strength=0.55); save_png(f"{RP}/textures/blocks/rdp/egg_cluster.png", m.image)
    g = m.geometry(); geos = [g]
    face = lambda u, v, w, h: {"uv": [u, v], "uv_size": [w, h]}
    simple = lambda name, cubes: geos.append({"description": {"identifier": f"geometry.rdp.{name}", "texture_width": 16, "texture_height": 16, "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0]}, "bones": [{"name": "root", "pivot": [0, 0, 0], "cubes": cubes}]})
    for i in range(1, 8):
        side = face(0, 16 - 2 * i, 16, 2 * i); simple(f"layer_{i}", [{"origin": [-8, 0, -8], "size": [16, 2 * i, 16], "uv": {"north": side, "south": side, "east": side, "west": side, "up": face(0, 0, 16, 16), "down": face(0, 0, 16, 16)}}])
    plane = lambda ry, w=16, h=16, z=0.0, rx=0: {"origin": [-w / 2, 0, z], "size": [w, h, 0], "pivot": [0, 0, 0], "rotation": [rx, ry, 0], "uv": {"north": face(0, 0, 16, 16), "south": face(0, 0, 16, 16)}}
    simple("slime_threads", [plane(45), plane(-45), plane(12, 15.6, 15.8, 3), plane(98, 15.4, 15.6, -4)]); simple("seaweed", [plane(a, 14, 5, 0, r) for a, r in ((20, 14), (80, -12), (140, 10), (200, 16))]); simple("wildfire", [plane(0, 16, 17, -7.2, -8), plane(180, 16, 17, -7.2, -8), plane(90, 16, 17, -7.2, -8), plane(270, 16, 17, -7.2, -8), plane(45, 17, 14), plane(-45, 17, 14)])
    save_json(f"{RP}/models/blocks/rdp_blocks.geo.json", {"format_version": "1.16.0", "minecraft:geometry": geos})
    names = {"nest_flesh": "nest_flesh", "egg_cluster": "egg_cluster", "slime_threads": "slime_threads", "ash": "ash", "drift": "drift", "charred_side": "charred_side", "charred_top": "charred_top", "scorched_side": "scorched_side", "scorched_top": "scorched_top", "cracked_top": "cracked_top", "wet_sand": "wet_sand", "seaweed": "seaweed", "hot_meteorite": "hot_meteorite", "meteorite": "meteorite", "lava_crust": "lava_crust", "wildfire": "wildfire"}
    save_json(f"{RP}/textures/terrain_texture.json", {"resource_pack_name": "rdp", "texture_name": "atlas.terrain", "padding": 8, "num_mip_levels": 4, "texture_data": {f"rdp_{k}": {"textures": f"textures/blocks/rdp/{v}"} for k, v in names.items()}})
    save_json(f"{RP}/textures/flipbook_textures.json", [{"flipbook_texture": f"textures/blocks/rdp/{n}", "atlas_tile": f"rdp_{n}", "ticks_per_frame": t} for n, t in (("wildfire", 2), ("lava_crust", 7), ("hot_meteorite", 9))])
    snd = {"nest_flesh": "slime", "egg_cluster": "slime", "slime_threads": "web", "ash_layer": "sand", "sand_layer": "sand", "charred_log": "wood", "scorched_earth": "gravel", "cracked_ground": "gravel", "wet_sand": "sand", "seaweed": "grass", "hot_meteorite": "deepslate", "meteorite": "deepslate", "lava_crust": "stone", "wildfire": "cloth"}
    save_json(f"{RP}/blocks.json", {"format_version": [1, 1, 0], **{f"rdp:{k}": {"sound": v} for k, v in snd.items()}})


# ------------------------------------------------------------------ icons
def items():
    data = {}
    for n in C.ITEMS:
        save_png(f"{RP}/textures/items/rdp/{n}.png", icons.draw(n)); data[f"rdp_{n}"] = {"textures": f"textures/items/rdp/{n}"}
    for n in ("larva_egg", "adult_worm_egg"):
        save_png(f"{RP}/textures/items/rdp/{n}.png", icons.draw(n)); data[f"rdp_{n}"] = {"textures": f"textures/items/rdp/{n}"}
    save_json(f"{RP}/textures/item_texture.json", {"resource_pack_name": "rdp", "texture_name": "atlas.items", "texture_data": data})
    y, x = np.mgrid[0:256, 0:256] / 256
    sky = ramp(1 - y + 0.25 * (fbm(np.stack([x * 5, y * 9, x * 0], -1), 4, 3) - 0.5), ["#5a2412", "#a5502a", "#5a4a4a", "#2c2f3a", "#15171f"])
    a, b = (np.asarray(Image.fromarray((icons.draw(n) * 255).astype(np.uint8), "RGBA").resize((s, s), Image.NEAREST), float) / 255 for n, s in (("tornado_item", 192), ("adult_worm_egg", 128)))
    for im, ox, oy in ((a, 6, 20), (b, 124, 122)):
        h, w = im.shape[:2]; k = im[..., 3:]; sky[oy:oy + h, ox:ox + w] = sky[oy:oy + h, ox:ox + w] * (1 - k) + im[..., :3] * k
    for d in (RP, BP): save_png(f"{d}/pack_icon.png", sky)


# ------------------------------------------------------------------ particles
def particles():
    n = 32; y, x = (np.mgrid[0:n, 0:n] + 0.5) / n; r = np.hypot(x - .5, y - .5) * 2
    tex = lambda name, a, c=None: save_png(f"{RP}/textures/particle/rdp/{name}.png", np.concatenate([np.ones((n, n, 3)) if c is None else c, np.clip(a, 0, 1)[..., None]], -1))
    f = lambda s, k=4: fbm(np.stack([x * k, y * k, x * 0 + s], -1), 4, s)
    g3 = lambda v: np.repeat(np.clip(v, 0, 1)[..., None], 3, -1)
    for name, s, soft in (("smoke", 3, .5), ("dust", 8, .62)): tex(name, smooth(1.0, 0.25, r + 1.1 * (f(s) - .5)) * soft * 1.5, g3(.72 + .55 * (f(s + 1) - .4) - .2 * y))
    tex("foam", (smooth(.95, .6, r + 1.2 * (f(5, 6) - .5)) > .3) * 1.0, ramp(.6 + f(6, 8) * .6, ["#9fc8d4", "#dbeef2", "#ffffff"], 5)); tex("chip", (np.maximum(abs(x - .5) + .25 * abs(y - .5), abs(y - .48)) < .34 + .1 * f(9, 3)) * 1.0, g3(.65 + .5 * (f(4, 5) - .3) + .25 * (.5 - y)))
    tex("glow", smooth(1, 0, r) ** 1.6); tex("ember", smooth(.7, .2, r), ramp(1 - r, ["#e0400a", "#ff9a2a", "#fff2b0"])); tex("streak", smooth(.5, .1, abs(x - .5) * 8) * np.sin(np.pi * y) * .75, ramp(y * 0 + .5, ["#a9c4dc", "#dcebf5"])); tex("flake", (smooth(.22, .1, np.minimum(np.minimum(abs(x - .5), abs((x - .5) * .5 + (y - .5) * .866)), abs((x - .5) * .5 - (y - .5) * .866)) * 4) * (r < .85)))
    tex("drop", (r + .35 * (f(2) - .5) < .72) * 1.0, g3(.75 + .5 * (.6 - r) + .8 * (np.hypot(x - .36, y - .33) < .1))); tex("leaf", ((abs(x - .5) * 2.6 + abs(y - .5) * 1.7) < .85) * 1.0, ramp(.5 + 1.0 * (f(7, 5) - .5) - .3 * (abs(x - .5) < .04), ["#2f4a18", "#54772a", "#86a545"], 5))
    tex("ring", smooth(.16, .04, abs(r - .8)) * (.55 + .6 * f(11, 6))); tex("flame", smooth(.95, .35, np.hypot((x - .5) * 2.6 * (.55 + .8 * (1 - y)) ** -1 * .55, (y - .6) * 1.7) + .8 * (f(12, 4) - .5)), ramp(1.1 - r + .4 * (f(13) - .5), ["#a82405", "#f4680c", "#ffb52e", "#fff1a6"], 7))
    tex("larva", ((abs(y - .5 - .12 * np.sin(x * 12)) < .15 * np.sin(np.pi * np.clip(x, .04, .96)) ** .5) * 1.0), ramp(.6 + .35 * np.cos(x * 60) - .8 * abs(y - .45), ["#5d2a30", "#b5796e", "#f0d3c2"], 6))
    AGE = "(variable.particle_age / variable.particle_lifetime)"; V = lambda k: f"variable.{k}"; R = lambda a, b: f"math.random({a}, {b})"
    pt, sph, disc = {"minecraft:emitter_shape_point": {}}, lambda r, d="outwards": {"minecraft:emitter_shape_sphere": {"radius": r, "direction": d}}, lambda r, d="outwards": {"minecraft:emitter_shape_disc": {"radius": r, "plane_normal": "y", "direction": d}}
    box = lambda x, y, z, d: {"minecraft:emitter_shape_box": {"half_dimensions": [x, y, z], "direction": d}}
    rgb = ["variable.r", "variable.g", "variable.b"]; W = [1.0, 1.0, 1.0]

    def part(name, texture, count, shape, life, speed, acc=(0, 0, 0), drag=0, size=("0.1", "0.1"), color=W, alpha=None, lit=True, mat="blend", spin=None, face="rotate_xyz", hits=False):
        c = {"minecraft:emitter_rate_instant": {"num_particles": count}, "minecraft:emitter_lifetime_once": {"active_time": 0.2}, **shape, "minecraft:particle_lifetime_expression": {"max_lifetime": life}, "minecraft:particle_initial_speed": speed,
             "minecraft:particle_motion_dynamic": {"linear_acceleration": list(acc), "linear_drag_coefficient": drag}, "minecraft:particle_appearance_billboard": {"size": list(size), "facing_camera_mode": face, "uv": {"texture_width": 1, "texture_height": 1, "uv": [0, 0], "uv_size": [1, 1]}},
             "minecraft:particle_appearance_tinting": {"color": list(color) + [alpha or 1.0]}}
        if spin: c["minecraft:particle_initial_spin"] = {"rotation": R(0, 360), "rotation_rate": spin}
        if lit: c["minecraft:particle_appearance_lighting"] = {}
        if hits: c["minecraft:particle_motion_collision"] = {"collision_radius": 0.05, "coefficient_of_restitution": 0.15, "collision_drag": 6, "expire_on_contact": hits == 2}
        save_json(f"{RP}/particles/rdp/{name}.particle.json", {"format_version": "1.10.0", "particle_effect": {"description": {"identifier": f"rdp:{name}", "basic_render_parameters": {"material": f"particles_{mat}", "texture": f"textures/particle/rdp/{texture}"}}, "components": c}})
    fade = lambda a=1.0, up=0.15: f"{a} * math.clamp({AGE} / {up}, 0, 1) * (1 - {AGE})"
    grow = lambda s, a=.5, b=1.3: (f"{s} * ({a} + {b - a} * {AGE}) * (0.7 + 0.6 * variable.particle_random_1)",) * 2
    S = V("size")
    part("chips", "chip", "variable.n", sph(.35), R(.6, 1.3), R(2.5, 6), (0, -11, 0), .4, ("0.05 + 0.07 * variable.particle_random_1",) * 2, rgb, mat="alpha", spin=R(-400, 400), hits=1)
    part("puff", "dust", 7, sph(f"0.35 * {S}"), R(1.0, 2.0), f"{R(.4, 1.3)} * {S}", (0, .5, 0), 1.6, grow(f"0.5 * {S}"), rgb, fade(.75), spin=R(-30, 30)); part("crack_dust", "dust", 6, box(.5, .1, .5, [0, 1, 0]), R(.8, 1.8), f"{R(1.5, 4)} * {S}", (0, -1, 0), 2.2, grow(f"0.45 * {S}"), rgb, fade(.7), spin=R(-40, 40))
    part("dust_ring", "dust", 26, disc(f"0.5 * {S}"), R(.9, 1.7), f"{R(1.2, 2.2)} * {S}", (0, .8, 0), 2.0, grow(f"0.28 * {S} + 0.3"), rgb, fade(.7), spin=R(-30, 30))
    part("foam", "foam", 10, sph(f"0.5 * {S}"), R(.6, 1.3), f"{R(1.5, 4)} * variable.power", (0, -7, 0), .6, (f"{S} * (0.10 + 0.14 * variable.particle_random_1)",) * 2, W, mat="alpha", spin=R(-90, 90)); part("spray", "dust", 8, box(2, .4, 2, [0, 1, 0]), R(.9, 1.7), f"{R(1, 3)} * {S}", (0, -4, 0), 1.0, grow(f"0.5 * {S}"), [.92, .97, 1.0], fade(.6))
    wind = lambda k, y: {"minecraft:emitter_shape_box": {"half_dimensions": [5, y, 5], "direction": ["variable.dx + 0.0001", -.02, "variable.dz"]}}
    part("leaves", "leaf", "4 + 10 * variable.k", wind(1, 2.5), R(1.2, 2.2), f"{R(9, 15)} * variable.k", (0, -.8, 0), 0, ("0.08 + 0.06 * variable.particle_random_1",) * 2, W, mat="alpha", spin=R(-500, 500)); part("sand", "dust", "5 + 12 * variable.k", wind(1, 2), R(.8, 1.5), f"{R(10, 17)} * (0.4 + variable.k)", (0, 0, 0), 0, ("0.6 + 1.1 * variable.particle_random_1",) * 2, rgb, fade(.55), spin=R(-30, 30))
    part("snow", "flake", "8 + 20 * variable.k", wind(1, 3), R(1.0, 1.9), f"{R(6, 13)} * (0.4 + variable.k)", (0, -1.6, 0), 0, ("0.03 + 0.05 * variable.particle_random_1",) * 2, W, .95, spin=R(-100, 100)); part("rain", "streak", "10 + 22 * variable.k", {"minecraft:emitter_shape_box": {"half_dimensions": [7, 2, 7], "direction": ["variable.dx", -1, "variable.dz"]}}, R(.5, .8), R(17, 23), (0, -4, 0), 0, ("0.018", "0.32"), W, .7, face="lookat_y", hits=2)
    part("hail", "drop", "5 + 14 * variable.k", box(7, 1, 7, [.05, -1, .03]), R(.7, 1.1), R(12, 17), (0, -9, 0), 0, ("0.04 + 0.05 * variable.particle_random_1",) * 2, [.9, .96, 1.0], mat="alpha", hits=1)
    part("ash", "dust", "6 + 14 * variable.k", box(8, 3, 8, [.1, -1, .1]), R(2.5, 4), R(1, 2.2), (0, -.2, 0), .2, ("0.03 + 0.05 * variable.particle_random_1",) * 2, [.36, .35, .35], .9, spin=R(-60, 60)); part("smoke", "smoke", 5, sph(f"0.4 * {S}"), R(2, 3.6), f"{R(.3, .8)} * {S}", (.25, 1.1, .1), .7, grow(f"0.65 * {S}", .5, 1.8), [.22, .21, .21], fade(.8), spin=R(-20, 20))
    part("steam", "smoke", 5, sph(f"0.3 * {S}"), R(1.0, 2.2), f"{R(.5, 1.2)} * {S}", (0, 1.4, 0), 1.0, grow(f"0.5 * {S}", .4, 1.4), [.94, .96, .98], fade(.55), spin=R(-20, 20)); part("spores", "ember", 14, sph(S), R(2, 3.6), R(.1, .4), (0, .05, 0), .3, ("0.03 + 0.03 * variable.particle_random_1",) * 2, [.75, .95, .35], fade(.9, .3), lit=False)
    part("slime", "drop", "variable.n", sph(.4), R(.6, 1.2), R(1.5, 4), (0, -10, 0), .3, ("0.04 + 0.07 * variable.particle_random_1",) * 2, [.80, .86, .55], .9, hits=1); part("blood", "drop", "variable.n", sph(.25), R(.6, 1.3), R(1, 3.4), (0, -11, 0), .2, ("0.025 + 0.045 * variable.particle_random_1",) * 2, [.55, .03, .03], mat="alpha", hits=1)
    part("ghost_larva", "larva", 1, {"minecraft:emitter_shape_box": {"half_dimensions": [.1, .02, .1], "direction": ["variable.dx + 0.0001", 0, "variable.dz"]}}, R(1.4, 2.6), R(.8, 1.7), (0, 0, 0), 0, ("0.34", "0.34"), W, fade(1, .2), face="emitter_transform_xz")
    part("ripple", "ring", 1, pt, "1.1", 0, size=(f"{S} * (0.25 + {AGE})",) * 2, color=[.85, .95, 1.0], alpha=fade(.7), face="emitter_transform_xz"); part("shock", "ring", 1, pt, "0.9", 0, size=(f"{S} * (0.1 + 0.9 * math.sqrt({AGE}))",) * 2, color=[1.0, .93, .82], alpha=fade(.75, .05), lit=False, face="emitter_transform_xz")
    part("flash", "glow", 3, pt, ".35", 0, size=(f"{S} * (1.6 - 0.7 * {AGE})",) * 2, color=[1.0, .85, .55], alpha=f"1 - {AGE}", lit=False, mat="add"); part("meteor_trail", "flame", 7, sph(f"0.6 * {S}"), R(.5, 1.4), R(.3, 1.2), (0, .6, 0), .8, (f"{S} * (1.0 - 0.6 * {AGE}) * (0.6 + 0.8 * variable.particle_random_1)",) * 2, [1.0, f"1 - 0.65 * {AGE}", f"1 - 0.8 * {AGE}"], f"1 - {AGE}", lit=False, spin=R(-60, 60))
    part("sparks", "ember", "variable.n", sph(.2), R(.4, 1.0), R(3, 8), (0, -9, 0), .4, ("0.03 + 0.03 * variable.particle_random_1",) * 2, W, f"1 - {AGE}", lit=False, mat="add", hits=1); part("embers", "ember", 7, {"minecraft:emitter_shape_box": {"half_dimensions": [.6, .3, .6], "direction": ["variable.dx", 1, "variable.dz"]}}, R(1.4, 3.2), R(1, 2.6), (.3, .8, .2), .5, ("0.02 + 0.03 * variable.particle_random_1",) * 2, W, f"1 - {AGE}", lit=False, mat="add")
    part("lava_drops", "ember", 16, disc(f"0.7 * {S}", [0, 1, 0]), R(1.2, 2.4), f"{R(7, 16)} * variable.power * {S}", (0, -11, 0), .1, (f"{S} * (0.10 + 0.14 * variable.particle_random_1)",) * 2, [1.0, f"0.95 - 0.5 * {AGE}", f"0.8 - 0.6 * {AGE}"], f"1 - 0.6 * {AGE}", lit=False, hits=1); part("fire", "flame", 6, box(f"0.35 * {S}", .1, f"0.35 * {S}", [0, 1, 0]), R(.5, 1.1), f"{R(.8, 2)} * {S}", (0, 1.5, 0), .4, (f"{S} * (0.5 - 0.35 * {AGE})",) * 2, W, f"1 - {AGE}", lit=False)


# ------------------------------------------------------------------ fog
def fogs():
    look = {"tornado": ("#6f7a5c", 110, 34), "blood": ("#5a0508", 60, 9), "gut": ("#3c0407", 14, 3), "quake": ("#9c8766", 110, 30), "meteor": ("#b0643a", 130, 30), "storm": ("#3d4652", 120, 36), "flood": ("#5d6a72", 110, 34), "sinkhole": ("#8d7657", 110, 26), "wildfire": ("#7a4a2c", 90, 16), "hurricane": ("#6c7780", 100, 18), "tsunami": ("#74868e", 110, 28), "volcano": ("#4a4142", 90, 12)}
    steps = {n: (c, [a * (b / a) ** (i / 9) for i in range(10)]) for n, (c, a, b) in look.items()}
    dense = [90, 64, 46, 34, 24, 16, 12, 10, 7, 5]; steps["sandstorm"], steps["blizzard"] = ("#cfa468", dense), ("#e4ecf2", dense)
    out = lambda n, c, a, b: save_json(f"{RP}/fogs/{n}.json", {"format_version": "1.16.100", "minecraft:fog_settings": {"description": {"identifier": f"rdp:fog_{n}"}, "distance": {k: {"fog_start": round(a, 1), "fog_end": round(b, 1), "fog_color": c, "render_distance_type": "fixed"} for k in ("air", "weather")}}})
    for n, (c, d) in steps.items():
        for i, e in enumerate(d): out(f"{n}_{i + 1}", c, e * (0.45 - 0.045 * i), e)
    out("flash", "#f4f7ff", 0, 60)


if __name__ == "__main__":
    worms_(); bodies(); blocks(); items(); particles(); fogs()
    save_json(f"{RP}/animations/rdp.animation.json", {"format_version": "1.8.0", "animations": anims})
    save_json(f"{RP}/animation_controllers/rdp.animation_controllers.json", {"format_version": "1.10.0", "animation_controllers": ctl})
    save_json(f"{RP}/render_controllers/rdp.render_controllers.json", {"format_version": "1.10.0", "render_controllers": rcs})
    if "sounds" in sys.argv:
        import sounds; sounds.build(RP)
    print(sum(len(f) for _, _, f in os.walk(RP)), "files in the resource pack")
