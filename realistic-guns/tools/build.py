#!/usr/bin/env python3
"""Generates every asset of the Realistic Guns add-on.

    python3 build.py assets    geometry, textures, animations, attachables, items, recipes
    python3 build.py pack      zips BP + RP into RealisticGuns.mcaddon

(sounds.py makes the audio and render_icons.mjs the inventory icons in between;
 build.sh runs the whole chain.)
"""
import json
import math
import os
import sys
import zipfile

import numpy as np
from PIL import Image

import models
from guns_data import GUNS, AMMO, NS, VERSION, UUIDS

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BP, RP = os.path.join(ROOT, "BP"), os.path.join(ROOT, "RP")
DENSITY = 3.0          # texture pixels per centimetre
CM = 1 / 6.25          # model units per centimetre (1 block = 16 units = 1 m)


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        if isinstance(data, str):
            f.write(data)
        else:
            json.dump(data, f, indent=1, ensure_ascii=False)
            f.write("\n")


def num(v):
    """Number for use inside a Molang expression (negatives are bracketed)."""
    v = r4(v)
    return f"({v})" if v < 0 else f"{v}"


def r4(v):
    v = round(float(v), 4)
    return 0 if v == 0 else v


# ---------------------------------------------------------------- textures
MATS = {
    "polymer": (56, 58, 62), "polymer_grip": (46, 48, 52), "polymer_green": (92, 100, 70),
    "slide": (68, 71, 77), "steel_dark": (60, 63, 68), "steel": (150, 154, 160),
    "steel_blued": (74, 80, 91), "steel_lacquer": (112, 108, 74), "alloy": (80, 83, 88),
    "wood": (138, 80, 44), "wood_dark": (106, 58, 33), "rubber": (38, 38, 40),
    "brass": (212, 166, 74), "brass_dark": (158, 118, 52), "copper": (196, 112, 70),
    "tip_green": (70, 134, 80), "shell_red": (186, 40, 34), "white": (238, 238, 230),
    "red": (224, 48, 36), "dot": (255, 40, 30), "black": (12, 12, 13), "glass": (78, 116, 176),
    "sleeve": (78, 84, 62), "glove": (44, 44, 47), "glove_pad": (70, 70, 74),
}
METAL = {"slide", "steel_dark", "steel", "steel_blued", "alloy", "steel_lacquer", "brass", "brass_dark", "copper"}
FLAT = {"white", "red", "dot", "black", "glass"}


def paint(mat, w, h, face, tag, rng):
    base = np.array(MATS[mat], float)
    shade = np.ones((h, w))
    img = np.repeat(np.repeat(base[None, None], h, 0), w, 1)
    if mat not in FLAT:
        shade *= 1 + rng.normal(0, 0.028, (h, w))
        if h > 2 and face == "side":
            shade *= np.linspace(1.07, 0.88, h)[:, None]
    if mat in ("polymer_grip", "rubber", "glove"):
        yy, xx = np.mgrid[:h, :w]
        shade *= np.where((xx + yy) % 2 == 0, 1.10, 0.90)
    if mat == "sleeve":
        blotch = rng.random((h // 4 + 2, w // 4 + 2))
        big = np.kron(blotch, np.ones((4, 4)))[:h, :w]
        img = np.where((big > 0.62)[..., None], np.array((64, 71, 51.0)), img)
        img = np.where((big < 0.22)[..., None], np.array((92, 92, 70.0)), img)
    if mat in ("wood", "wood_dark"):
        lines = 1 + 0.10 * np.sin(np.arange(h) * 1.9 + rng.random() * 6)[:, None]
        streak = np.repeat(rng.normal(1, 0.07, (h, max(1, w // 6 + 1))), 6, 1)[:, :w]
        shade *= lines * streak
        if w > 16 and h > 4:
            for _ in range(w // 18):
                kx, ky = rng.integers(2, w - 2), rng.integers(1, h - 1)
                shade[ky, kx - 1:kx + 2] *= 0.72
    if tag == "ribs" and w > 5:
        shade[:, (np.arange(w) % 4) == 1] *= 0.70
        shade[:, (np.arange(w) % 4) == 2] *= 1.12
    if tag == "rail" and w > 5:
        shade[:, (np.arange(w) % 4) < 2] *= 0.62
        shade[:, (np.arange(w) % 4) == 2] *= 1.18
    if tag == "serr" and w > 8 and face == "side":
        for x0 in (range(w - 9, w - 1, 2)):
            shade[1:-1 or None, x0] *= 0.58
    if tag == "holes" and w > 8 and h > 4 and face == "side":
        for x0 in range(3, w - 4, 8):
            shade[h // 2 - 1:h // 2 + 1, x0:x0 + 4] *= 0.35
    if tag == "panel" and w > 12 and h > 5 and face == "side":
        shade[h - 3, 2:w - 2] *= 0.78
        for x0 in (3, w // 3, w - 4):
            shade[2:4, x0:x0 + 1] *= 1.32
            shade[4:5, x0:x0 + 1] *= 0.62
        for x0 in range(w // 2, w // 2 + 9, 2):                 # roll-mark
            if x0 < w - 3:
                shade[3, x0] *= 1.28
    # edge lighting + wear
    if mat not in FLAT:
        if h >= 3:
            shade[0] *= 1.22 if mat in METAL else 1.12
            shade[-1] *= 0.74
        if w >= 4:
            shade[:, 0] *= 1.08
            shade[:, -1] *= 0.90
        if mat in METAL and w >= 6:
            for _ in range((w + h) // 7):
                x, y = rng.integers(0, w), (0 if rng.random() < 0.7 else h - 1)
                shade[y, x:x + rng.integers(1, 4)] *= 1.25
    shade *= {"side": 1.0, "top": 1.10, "bottom": 0.78, "end": 0.92}[face]
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = np.clip(img * shade[..., None], 0, 255)
    out[..., 3] = 8 if mat == "dot" else 255        # low alpha = glow in the emissive material
    return out


def flash_texture(n, rng, spikes):
    """Star-shaped muzzle flash. Alpha 0 = cut out, low alpha = full-bright."""
    yy, xx = np.mgrid[:n, :n]
    cx = (n - 1) / 2
    dx, dy = (xx - cx) / (n / 2), (yy - cx) / (n / 2)
    r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
    edge = 0.40 + 0.52 * np.abs(np.cos(a * spikes / 2)) ** 5 + rng.normal(0, 0.03, (n, n))
    out = np.zeros((n, n, 4), np.uint8)
    t = np.clip(r / np.maximum(edge, 1e-3), 0, 2)
    for lim, col in ((1.0, (255, 140, 34)), (0.78, (255, 200, 72)), (0.5, (255, 246, 190))):
        out[t < lim] = (*col, 8)
    return out


def flame_texture(w, h, rng):
    """Side view of the muzzle flash, gun on the right-hand end."""
    out = np.zeros((h, w, 4), np.uint8)
    for x in range(w):
        t = (w - 1 - x) / (w - 1)
        wid = (0.30 + 1.25 * t) if t < 0.35 else (0.74 * (1 - (t - 0.35) / 0.65) ** 0.8)
        for y in range(h):
            d = abs((y - (h - 1) / 2) / (h / 2)) + rng.normal(0, 0.05)
            for lim, col in ((1.0, (255, 134, 32)), (0.7, (255, 196, 70)), (0.38, (255, 244, 186))):
                if d < wid * lim:
                    out[y, x] = (*col, 8)
    return out


class Atlas:
    def __init__(self):
        self.items, self.pad = [], {}

    def add(self, arr, pad=0):
        """pad keeps a transparent border around cut-out textures so neighbours never bleed in."""
        self.items.append(np.pad(arr, ((pad, pad), (pad, pad), (0, 0))) if pad else arr)
        self.pad[len(self.items) - 1] = pad
        return len(self.items) - 1

    def bake(self):
        order = sorted(range(len(self.items)), key=lambda i: (-self.items[i].shape[0], -self.items[i].shape[1]))
        for size in (128, 256, 512, 1024):
            pos, x, y, row = {}, 0, 0, 0
            ok = True
            for i in order:
                h, w = self.items[i].shape[:2]
                if x + w > size:
                    x, y, row = 0, y + row, 0
                if y + h > size or w > size:
                    ok = False
                    break
                pos[i] = (x, y)
                x += w
                row = max(row, h)
            if ok:
                img = np.zeros((size, size, 4), np.uint8)
                for i, (px, py) in pos.items():
                    h, w = self.items[i].shape[:2]
                    img[py:py + h, px:px + w] = self.items[i]
                return img, {i: (x + self.pad[i], y + self.pad[i]) for i, (x, y) in pos.items()}, size
        raise RuntimeError("atlas overflow")


# ---------------------------------------------------------------- geometry
def look_rot(d):
    """Cube rotation that turns +z into direction d."""
    n = math.sqrt(sum(c * c for c in d))
    d = [c / n for c in d]
    return (math.degrees(math.asin(-d[1])), math.degrees(math.atan2(d[0], d[2])), 0)


def add_arms(g):
    """First-person gloved hands + sleeves. Right hand on the grip, left on the fore-end."""
    P = models.Part

    def arm(bone, hand, elbow_dir, length, side):
        hx, hy, hz = hand
        rot = look_rot(elbow_dir)
        # forearm
        s = 4.6
        g.parts.append(P(bone, (hx - s, hy - s, hz + 6), (hx + s, hy + s, hz + length), "sleeve", rot, hand))
        g.parts.append(P(bone, (hx - 4.1, hy - 4.1, hz + 1.5), (hx + 4.1, hy + 4.1, hz + 6.5), "glove_pad", rot, hand))

    grip = (0, -5.2, 2.2)
    gx = max(p.b[0] for p in g.parts if p.mat in ("polymer_grip", "wood_dark") or p.bone == "body") * 0.6 + 0.8
    b = "arm_r"
    g.parts.append(P(b, (gx, -8.6, -2.0), (gx + 2.6, -0.8, 5.8), "glove", (-15, 0, 0), (0, 0, 0)))      # palm (right)
    g.parts.append(P(b, (-gx - 1.7, -8.4, -3.2), (gx + 0.6, -2.6, -1.0), "glove", (-15, 0, 0), (0, 0, 0)))  # fingers (front)
    g.parts.append(P(b, (-gx - 1.9, -8.0, -2.4), (-gx, -2.8, 2.2), "glove", (-15, 0, 0), (0, 0, 0)))    # finger tips
    g.parts.append(P(b, (gx - 0.2, -2.6, -7.0), (gx + 1.5, -0.9, 1.0), "glove", None, None))            # trigger finger
    g.parts.append(P(b, (-gx - 1.5, -2.2, 0.6), (gx, -0.4, 5.6), "glove", (-15, 0, 0), (0, 0, 0)))      # thumb web
    arm(b, (gx * 0.5 + 0.6, -5.4, 4.6), (0.42, -0.50, 0.80), 62, 1)

    fx, fy, fz = g.fore
    hw = max([p.b[0] for p in g.parts if p.bone in ("body", "pump") and p.a[2] < fz < p.b[2]
              and abs((p.a[1] + p.b[1]) / 2 - fy) < 6 and abs(p.a[0] + p.b[0]) < 0.1] or [1.5])
    hw = min(hw, 2.3)
    b = "arm_l"
    if g.id in ("glock17", "deagle"):        # support hand wraps the firing hand
        g.parts.append(P(b, (-gx - 4.4, -8.6, -4.2), (-gx - 1.8, -1.6, 4.0), "glove", (-15, 0, 0), (0, 0, 0)))
        g.parts.append(P(b, (-gx - 2.4, -8.2, -5.4), (gx + 1.6, -3.2, -3.1), "glove", (-15, 0, 0), (0, 0, 0)))
        g.parts.append(P(b, (-gx - 2.9, -2.0, -5.0), (-gx - 1.2, -0.3, 3.0), "glove", None, None))
        arm(b, (-gx - 3.0, -5.8, 2.0), (-0.50, -0.46, 0.80), 62, -1)
    else:
        t = fy
        g.parts.append(P(b, (-hw - 0.8, t - 2.6, fz - 4.4), (hw + 0.8, t, fz + 4.4), "glove"))          # palm under
        g.parts.append(P(b, (hw, t - 1.4, fz - 4.4), (hw + 1.7, t + 3.4, fz + 3.6), "glove"))            # finger tips
        g.parts.append(P(b, (-hw - 2.0, t - 1.8, fz - 3.2), (-hw, t + 3.0, fz + 2.6), "glove"))          # thumb side
        arm(b, (-0.6, t - 2.4, fz + 3.0), (-0.40, -0.52, 0.80), 66, -1)
    g.pivots["arm_r"], g.pivots["arm_l"] = grip, tuple(g.fore)


def build_geometry(g, arms=True):
    rng = np.random.default_rng(abs(hash_id(g.id)))
    k = g.scale * CM
    if arms:
        add_arms(g)
    atlas, cubes = Atlas(), {}

    def conv(p):
        return (-p[0] * k, p[1] * k + 24, p[2] * k)

    def cube(part, faces):
        a, b = part.a, part.b
        o = (-b[0] * k, a[1] * k + 24, a[2] * k)
        c = {"origin": [r4(v) for v in o], "size": [r4((q - p) * k) for p, q in zip(a, b)]}
        if part.rot:
            rx, ry, rz = part.rot
            c["pivot"] = [r4(v) for v in conv(part.piv or (0, 0, 0))]
            c["rotation"] = [r4(-rx), r4(-ry), r4(rz)]
        c["uv"] = faces
        cubes.setdefault(part.bone, []).append(c)

    def tex(w_cm, h_cm, mat, face, tag):
        d = DENSITY * (0.5 if mat == "sleeve" else 1)
        w = max(1, min(200, int(round(w_cm * d))))
        h = max(1, min(90, int(round(h_cm * d))))
        return atlas.add(paint(mat, w, h, face, tag, rng)), w, h

    for p in g.parts:
        dx, dy, dz = (q - r for r, q in zip(p.a, p.b))
        side = tex(dz, dy, p.mat, "side", p.tag)
        top = tex(dx, dz, p.mat, "top", p.tag if p.tag == "x" else None)
        bot = top if p.tag == "tube" else tex(dx, dz, p.mat, "bottom", None)
        if p.tag in ("ribs", "rail") and dx * DENSITY >= 1:         # carry the ribs over the top face
            arr = np.rot90(paint(p.mat, side[1], max(1, int(round(dx * DENSITY))), "top", p.tag, rng))
            top = (atlas.add(arr), arr.shape[1], arr.shape[0])
        end = tex(dx, dy, p.mat, "end", None)
        cube(p, {"north": end, "south": end, "east": side, "west": side, "up": top, "down": bot})

    if arms:                                                        # muzzle flash planes
        mx, my, mz = g.muzzle
        big = {"glock17": 7, "deagle": 11, "mp5": 8, "r870": 15, "awm": 15, "m249": 13, "rpg7": 17}.get(g.id, 11)
        star = (atlas.add(flash_texture(32, rng, 6), 2), 32, 32)
        flame = (atlas.add(flame_texture(32, 16, rng), 2), 32, 16)
        L = big * 2.2
        P = models.Part
        z = mz - 1.0
        cube(P("flash", (mx - big * .7, my - big * .7, z), (mx + big * .7, my + big * .7, z), "x"),
             {"north": star, "south": star})
        cube(P("flash", (mx, my - big * .45, z - L), (mx, my + big * .45, z + 1), "x"), {"east": flame, "west": flame})
        cube(P("flash", (mx, my - big * .45, z - L), (mx, my + big * .45, z + 1), "x", (0, 0, 90), (mx, my, z)),
             {"east": flame, "west": flame})
        g.pivots["flash"] = (mx, my, z)

    img, pos, size = atlas.bake()
    for lst in cubes.values():
        for c in lst:
            c["uv"] = {f: {"uv": list(pos[i]), "uv_size": [w, h]} for f, (i, w, h) in c["uv"].items()}

    origin = [0, 24, 0]
    bones = [{"name": "g_root", "binding": "q.item_slot_to_bone_name(c.item_slot)", "pivot": origin},
             {"name": "g_pose", "parent": "g_root", "pivot": origin},
             {"name": "g_kick", "parent": "g_pose", "pivot": [0, r4(24 - 2 * k), r4(6 * k)]}]
    for name in ("body", "slide", "pump", "mag", "glow", "flash", "arm_r", "arm_l"):
        if name in cubes:
            pv = conv(g.pivots.get(name, (0, 0, 0)))
            bones.append({"name": "g_" + name, "parent": "g_kick", "pivot": [r4(v) for v in pv], "cubes": cubes[name]})
    geo = {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.{NS}.{g.id}", "texture_width": size, "texture_height": size,
                        "visible_bounds_width": 8, "visible_bounds_height": 6, "visible_bounds_offset": [0, 1, 0]},
        "bones": bones}]}
    return geo, img


def hash_id(s):
    h = 7
    for ch in s:
        h = (h * 31 + ord(ch)) % 2 ** 31
    return h


# ---------------------------------------------------------------- matrices
def T(x, y, z):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def R(ax, deg):
    a = math.radians(deg)
    c, s, m = math.cos(a), math.sin(a), np.eye(4)
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[ax]
    m[i, i] = m[j, j] = c
    m[i, j], m[j, i] = -s, s
    return m


def bone_rot(j):
    """Bedrock animation rotation -> right-handed matrix."""
    return R("z", j[2]) @ R("y", -j[1]) @ R("x", -j[0])


def solve(item, target):
    """Animation position/rotation putting a bound bone (pivot 0,24,0) at `target`."""
    m = np.linalg.inv(item) @ target
    ry = math.asin(max(-1, min(1, -m[2, 0])))
    rx = math.atan2(m[2, 1], m[2, 2])
    rz = math.atan2(m[1, 0], m[0, 0])
    pos = [-m[0, 3], m[1, 3], m[2, 3]]
    return [r4(v) for v in pos], [r4(-math.degrees(rx)), r4(-math.degrees(ry)), r4(math.degrees(rz))]


EYE = 27.45                      # first-person camera height in player-model units
# vanilla animation.player.first_person.empty_hand
FP_ITEM = T(5, 22, 0) @ T(-13.5, -10, 12) @ bone_rot((95, -45, 115)) @ T(1, -7, 0)
FP_ROOT = solve(FP_ITEM, T(0, EYE, 0) @ R("y", 180))      # gun origin on the eye, barrel along the view

ARM_R = (-86, -7, 0)
TP_ARM = T(5, 22, 0) @ bone_rot(ARM_R)
TP_GRIP = (TP_ARM @ np.array([0.6, -10.6, -1.6, 1]))[:3]
TP_ROOT = solve(TP_ARM @ T(1, -7, 1), T(*TP_GRIP))


def left_arm(g):
    k = g.scale * CM
    f = np.array(g.fore) * k + TP_GRIP + np.array([0, -1.0, 1.0])
    d = f - np.array([-5, 22, 0])
    d /= np.linalg.norm(d)
    th = math.degrees(math.acos(-d[1]))
    ph = math.degrees(math.atan2(-d[0], -d[2]))
    return r4(-th), r4(-ph)


# ---------------------------------------------------------------- animations
def ramp(a, b):
    return f"math.clamp((v.rp-{a})/{round(b - a, 3)},0,1)"


def attachable_scripts(g, d):
    auto = d["auto"]
    init = ["v.last=0;", "v.ads=0;", "v.spr=0;", "v.kick=0;", "v.use_start=0;", "v.shot=-20;", "v.was=0;",
            "v.rl_start=0;", "v.rl_len=0;", "v.rl=0;", "v.rp=0;", "v.using=0;", "v.is_rl=0;"]
    pre = [
        "v.now=q.life_time;",
        "v.dt=math.clamp(v.now-v.last,0,0.1);",
        "v.last=v.now;",
        # the script starts an item cooldown while reloading - that is how the client knows
        "v.cd=q.cooldown_time_remaining('slot.weapon.mainhand');",
        "v.is_rl=v.cd>0;",
        "v.rl_start=v.is_rl?v.rl_start:v.now;",
        "v.rl_len=v.is_rl?math.max(v.rl_len,v.cd):0;",
        "v.rl=v.now-v.rl_start;",
        "v.rp=v.rl_len>0.6?math.clamp(v.rl/v.rl_len,0,1):0;",
        "v.using=q.is_using_item&&!v.is_rl;",
        "v.ads=v.ads+((q.is_sneaking&&!v.is_rl?1:0)-v.ads)*math.clamp(v.dt*13,0,1);",
        "v.spr=v.spr+((q.is_sprinting&&!v.using&&!v.is_rl&&!q.is_sneaking?1:0)-v.spr)*math.clamp(v.dt*9,0,1);",
        f"v.shot=(v.using&&!v.was&&(v.now-v.shot)>{d['interval'] / 20 * 0.9:.2f})?v.now:v.shot;",
        "v.was=v.using;",
        "v.since=v.now-v.shot;",
    ]
    if auto:
        per = d["interval"] / 20
        pre += ["v.use_start=v.using?v.use_start:v.now;",
                f"v.ph=math.mod(v.now-v.use_start,{per})/{per};",
                "v.kick=v.using?(1-v.ph)*(1-v.ph)*0.75+0.25:math.max(0,v.kick-v.dt*7);",
                "v.fl=v.using&&v.ph<0.5;"]
    else:
        pre += [f"v.kick=math.clamp(1-v.since/{d['kick_time']},0,1);", "v.kick=v.kick*v.kick;",
                "v.fl=v.since<0.06;"]
    # reload choreography, everything 0..1 over the reload
    smooth = "v.rt=v.rt*v.rt*(3-2*v.rt);"
    if g.id == "r870":
        pre += [f"v.rt=v.rp>0?math.clamp(v.rl/0.2,0,1)*math.clamp((v.rl_len-v.rl)/0.25,0,1):0;", smooth,
                "v.cy=math.mod(math.max(0,v.rl-0.2),0.5)*2;",
                "v.load=v.rp>0&&(v.rl_len-v.rl)>0.55;",
                "v.m=v.load?1-math.clamp(v.cy/0.75,0,1):0;",
                "v.h=v.load?v.rt:0;", "v.hb=0;",
                "v.b=v.rp>0?math.sin(math.clamp((v.rl-v.rl_len+0.5)/0.4,0,1)*180):0;",
                "v.pmp=math.max(v.b,math.sin(math.clamp((v.since-0.22)/0.42,0,1)*180));"]
    else:
        pre += [f"v.rt={ramp(0, .1)}*(1-{ramp(.88, 1)});", smooth,
                f"v.m={ramp(.16, .32)}-{ramp(.44, .62)};",
                f"v.h={ramp(.05, .15)}-{ramp(.64, .72)};",
                f"v.hb={ramp(.70, .77)}-{ramp(.88, .96)};",
                f"v.b={ramp(.78, .83)}-{ramp(.85, .88)};"]
        if g.id == "awm":      # cycle the bolt after each shot
            pre += ["v.bs=v.since>0.30&&v.since<1.35;",
                    "v.lift=v.bs?math.clamp((v.since-0.30)/0.15,0,1)-math.clamp((v.since-1.15)/0.15,0,1):0;",
                    "v.pull=v.bs?math.clamp((v.since-0.48)/0.2,0,1)-math.clamp((v.since-0.88)/0.22,0,1):0;",
                    "v.lift=math.max(v.lift,v.hb);", "v.pull=math.max(v.pull,v.b);"]
    return {"initialize": init, "pre_animation": pre,
            "animate": [{"first": "c.is_first_person"}, {"third": "!c.is_first_person"}, "action"]}


def animations(g, d):
    k = g.scale * CM
    pistol = d["class"] == "pistol"
    hr, hu, hf = d["hip"]
    ar, au, af = 0, -g.sight_y * k, d["ads_fwd"]
    A, H = "v.ads", "(1-v.ads)"
    bob = "math.sin(v.now*70)*0.05*(1-v.ads*0.85)"
    # camera space (right, up, forward) -> json (x = -right, y = up, z = -forward)
    px = f"-({hr}*{H}+{ar}*{A})+v.spr*{1.6 if pistol else 2.4}+v.rt*1.2"
    py = f"{num(hu)}*{H}+{num(au)}*{A}-v.spr*1.0+v.rt*{0.9 if pistol else 0.6}+{bob}"
    pz = f"-({hf}*{H}+{af}*{A})+v.rt*{0.6 if pistol else 1.0}"
    rx = f"-2.0*{H}+v.spr*14-v.rt*{16 if pistol else 13}"
    ry = f"-{d['toe_in']}*{H}-v.spr*{26 if pistol else 34}-v.rt*7"
    rz = f"-v.rt*{18 if pistol else 22}+v.spr*4"
    pose = {"position": [px, py, pz], "rotation": [rx, ry, rz]}
    if d.get("scoped"):
        pose["scale"] = "v.ads>0.6?0:1"
    kb, kr = d["kick_back"], d["kick_rot"]
    kick = {"position": [0, f"v.kick*{num(kb * 0.12)}", f"v.kick*{kb}*(1-v.ads*0.45)"],
            "rotation": [f"-v.kick*{kr}*(1-v.ads*0.7)", f"math.sin(v.now*1931)*v.kick*{num(kr * .22)}*(1-v.ads*0.6)",
                         f"math.sin(v.now*1303)*v.kick*{num(kr * .35)}*(1-v.ads*0.6)"]}
    tr = d["slide_cm"] * k
    if g.id == "awm":
        slide = {"position": [0, 0, f"v.pull*{num(tr)}"], "rotation": [0, 0, "v.lift*48"]}
    elif g.id in ("mp5", "ak47", "m249") or pistol:
        slide = {"position": [0, 0, f"math.max(v.kick*{0.9 if pistol else 0.8},v.b)*{num(tr)}"]}
    else:
        slide = {"position": [0, 0, f"v.b*{num(tr)}"]}
    drop = 30 * k
    if g.id == "rpg7":
        drop = 9 * k
    mag = {"position": [f"v.m*{num(-1.5 * k)}", f"-v.m*{num(drop)}", f"v.m*{num(3 * k)}"],
           "rotation": [f"v.m*{10 if not pistol else 0}", 0, "v.m*12"]}
    if g.id == "rpg7":         # rocket leaves with the shot, then is pushed back into the muzzle
        mag = {"position": [f"v.m*{num(3 * k)}", f"-v.m*{num(drop)}", f"-v.m*{num(26 * k)}"],
               "rotation": ["v.m*9", 0, 0], "scale": "((v.is_rl&&v.rp<0.40)||v.since<0.5)?0:1"}
    dm = [(b - a) * k for a, b in zip(g.fore, g.mag_at)]
    db = [(b - a) * k for a, b in zip(g.fore, g.bolt_at)]
    arm = {"position": [f"-(v.h*{num(dm[0] - 1.0 * k)}+v.hb*{num(db[0] - 2 * k)})",
                        f"v.h*{num(dm[1])}+v.hb*{num(db[1] - 1.5 * k)}-v.m*{num(drop)}",
                        f"v.h*{num(dm[2])}+v.hb*{num(db[2])}+v.b*{num(tr)}" + (f"-v.m*{num(26 * k)}" if g.id == "rpg7" else "")],
           "rotation": ["-v.h*10", "-v.h*8", 0]}
    act = {"g_kick": kick, "g_slide": slide, "g_mag": mag,
           "g_flash": {"scale": "v.fl?0.8+math.abs(math.sin(v.now*3331))*0.45:0", "rotation": [0, 0, "v.now*4001"]}}
    if not any(p.bone == "slide" for p in g.parts):
        act.pop("g_slide")
    first = {"g_root": {"position": FP_ROOT[0], "rotation": FP_ROOT[1]}, "g_pose": pose, "g_arm_l": arm}
    if g.id == "m4a1":       # the red dot floats far down the barrel axis, so it stays on target
        first["g_glow"] = {"scale": "v.ads>0.7?1:0"}
    if g.id == "r870":
        t = r4(9.5 * k)
        act["g_pump"] = {"position": [0, 0, f"v.pmp*{t}"]}
        act["g_mag"] = {"position": [f"v.m*{num(2 * k)}", f"-v.m*{num(12 * k)}", f"v.m*{num(4 * k)}"],
                        "rotation": ["v.m*20", 0, 0], "scale": "v.load&&v.cy<0.75?1:0"}
        act.pop("g_slide", None)
        first["g_arm_l"] = {"position": [f"v.h*{num(-dm[0])}+v.m*{num(2 * k)}",
                                         f"v.h*{num(dm[1] - 1.5 * k)}-v.m*{num(12 * k)}",
                                         f"v.h*{num(dm[2] + 3 * k)}+v.m*{num(4 * k)}+v.pmp*{t}"]}
    third = {"g_root": {"position": TP_ROOT[0], "rotation": TP_ROOT[1]},
             "g_arm_r": {"scale": 0}, "g_arm_l": {"scale": 0}, "g_glow": {"scale": 0}}
    if g.id != "m4a1":
        del third["g_glow"]
    third["g_pose"] = {"position": [0, 0.3, 0] if pistol else [-0.6, 1.9, -0.5], "scale": 1.0 if pistol else 1.12,
                       "rotation": ["-v.rt*12", "-v.rt*10", "-v.rt*18"]}
    n = f"animation.{NS}.{g.id}"
    return {f"{n}.first": {"loop": True, "bones": first}, f"{n}.third": {"loop": True, "bones": third},
            f"{n}.action": {"loop": True, "bones": act}}


def player_animations(guns):
    """Third-person arm poses; started from the script with Player.playAnimation()."""
    fp = "variable.is_first_person"
    out = {}
    for g, d in guns:
        lx, ly = left_arm(g)
        px, py = "q.target_x_rotation", "math.clamp(q.target_y_rotation,-50,50)"
        out[f"animation.{NS}.player.hold_{g.id}"] = {"loop": True, "bones": {
            "rightarm": {"rotation": [f"{fp}?0:({ARM_R[0]}+{px}-q.is_sneaking*20-this)",
                                      f"{fp}?0:({ARM_R[1]}+{py}-this)", f"{fp}?0:(-this)"]},
            "leftarm": {"rotation": [f"{fp}?0:({lx}+{px}-q.is_sneaking*20-this)",
                                     f"{fp}?0:({ly}+{py}-this)", f"{fp}?0:(-this)"]}}}
        w = "math.sin(q.anim_time*360*0.9)"
        out[f"animation.{NS}.player.reload_{g.id}"] = {"loop": True, "bones": {
            "rightarm": {"rotation": [f"{fp}?0:(-62+{px}*0.5-this)", f"{fp}?0:(-14-this)", f"{fp}?0:(-this)"]},
            "leftarm": {"rotation": [f"{fp}?0:(-52+{px}*0.5+{w}*16-this)", f"{fp}?0:(44+{w}*7-this)", f"{fp}?0:(-this)"]}}}
    return out


# ---------------------------------------------------------------- packs
def write_assets():
    guns = [(g, GUNS[g.id]) for g in models.all_guns()]
    item_tex, tpf = {}, []
    for g, d in guns:
        geo, img = build_geometry(g)
        save(f"{RP}/models/entity/{NS}/{g.id}.geo.json", geo)
        os.makedirs(f"{RP}/textures/{NS}/entity", exist_ok=True)
        Image.fromarray(img).save(f"{RP}/textures/{NS}/entity/{g.id}.png", optimize=True)
        anims = animations(g, d)
        save(f"{RP}/animations/{NS}/{g.id}.animation.json", {"format_version": "1.10.0", "animations": anims})
        n = f"animation.{NS}.{g.id}"
        save(f"{RP}/attachables/{NS}/{g.id}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
            "identifier": f"{NS}:{g.id}",
            "materials": {"default": "entity_alphatest", "flash": "entity_emissive_alpha"},
            "textures": {"default": f"textures/{NS}/entity/{g.id}"},
            "geometry": {"default": f"geometry.{NS}.{g.id}"},
            "animations": {"first": f"{n}.first", "third": f"{n}.third", "action": f"{n}.action"},
            "scripts": attachable_scripts(g, d),
            "render_controllers": [f"controller.render.{NS}"]}}})
        item_tex[f"{NS}_{g.id}"] = {"textures": f"textures/{NS}/items/{g.id}"}
        save(f"{BP}/items/{g.id}.json", {"format_version": "1.21.70", "minecraft:item": {
            "description": {"identifier": f"{NS}:{g.id}", "menu_category": {"category": "equipment"}},
            "components": {
                "minecraft:icon": f"{NS}_{g.id}",
                "minecraft:display_name": {"value": f"item.{NS}:{g.id}.name"},
                "minecraft:max_stack_size": 1,
                "minecraft:hand_equipped": True,
                "minecraft:can_destroy_in_creative": False,
                "minecraft:tags": {"tags": [f"{NS}:gun"]},
                # hold-to-fire: "food" is what makes Bedrock treat an item as chargeable on touch;
                # the one-hour duration means it is never actually eaten
                "minecraft:food": {"can_always_eat": True, "nutrition": 0, "saturation_modifier": 0},
                "minecraft:use_modifiers": {"use_duration": 3600, "movement_modifier": 1.0},
                "minecraft:use_animation": "none",
                "minecraft:interact_button": "FIRE",
                "minecraft:cooldown": {"category": f"{NS}_{g.id}", "duration": 0.05}}}})
        save(f"{BP}/recipes/{g.id}.json", recipe(g.id, d["recipe"], 1))

    for m in models.ammo_models():
        a = AMMO[m.id]
        geo, img = build_geometry(m, arms=False)
        save(f"{ROOT}/tools/.cache/{m.id}.geo.json", geo)
        Image.fromarray(img).save(f"{ROOT}/tools/.cache/{m.id}.png")
        item_tex[f"{NS}_{m.id}"] = {"textures": f"textures/{NS}/items/{m.id}"}
        save(f"{BP}/items/{m.id}.json", {"format_version": "1.21.70", "minecraft:item": {
            "description": {"identifier": f"{NS}:{m.id}", "menu_category": {"category": "equipment"}},
            "components": {"minecraft:icon": f"{NS}_{m.id}",
                           "minecraft:display_name": {"value": f"item.{NS}:{m.id}.name"},
                           "minecraft:max_stack_size": 64}}})
        save(f"{BP}/recipes/{m.id}.json", recipe(m.id, a["recipe"], a["yield"]))

    save(f"{RP}/animations/{NS}/player.animation.json",
         {"format_version": "1.10.0", "animations": player_animations(guns)})
    save(f"{RP}/render_controllers/{NS}.render_controllers.json", {"format_version": "1.10.0", "render_controllers": {
        f"controller.render.{NS}": {"geometry": "Geometry.default",
                                    "materials": [{"*": "Material.default"}, {"g_flash": "Material.flash"},
                                                  {"g_glow": "Material.flash"}],
                                    "textures": ["Texture.default"]}}})
    save(f"{RP}/textures/item_texture.json", {"resource_pack_name": NS, "texture_name": "atlas.items",
                                              "texture_data": item_tex})
    lang = [f"item.{NS}:{g.id}.name={g.name}" for g, _ in guns] + \
           [f"item.{NS}:{m.id}.name={m.name}" for m in models.ammo_models()]
    write_lang(lang)
    write_particles()
    write_rocket_particles()
    write_scope()
    write_sound_defs()
    write_manifests()
    write_function(guns)
    write_script_data(guns)


def recipe(rid, rec, count):
    pattern, key = rec
    return {"format_version": "1.20.10", "minecraft:recipe_shaped": {
        "description": {"identifier": f"{NS}:{rid}"}, "tags": ["crafting_table"], "pattern": pattern,
        "key": {k: ({"tag": v[4:]} if v.startswith("tag:") else {"item": v}) for k, v in key.items()},
        "unlock": [{"item": "minecraft:gunpowder"}],
        "result": {"item": f"{NS}:{rid}", "count": count}}}


def write_lang(lines):
    for pack, what in ((RP, "3D models, sounds, animations"), (BP, "Items, recipes, shooting script")):
        body = [f"pack.name=Realistic Guns", f"pack.description=Realistic Guns v{'.'.join(map(str, VERSION))} - {what}"]
        save(f"{pack}/texts/en_US.lang", "\n".join(body + (lines if pack == RP else [])) + "\n")
        save(f"{pack}/texts/languages.json", ["en_US"])


def write_manifests():
    v = VERSION
    save(f"{RP}/manifest.json", {"format_version": 2, "header": {
        "name": "pack.name", "description": "pack.description", "uuid": UUIDS["rp"], "version": v,
        "min_engine_version": [1, 21, 90]},
        "modules": [{"type": "resources", "uuid": UUIDS["rp_mod"], "version": v}]})
    save(f"{BP}/manifest.json", {"format_version": 2, "header": {
        "name": "pack.name", "description": "pack.description", "uuid": UUIDS["bp"], "version": v,
        "min_engine_version": [1, 21, 90]},
        "modules": [{"type": "data", "uuid": UUIDS["bp_mod"], "version": v},
                    {"type": "script", "language": "javascript", "uuid": UUIDS["bp_script"], "version": v,
                     "entry": "scripts/main.js"}],
        "dependencies": [{"uuid": UUIDS["rp"], "version": v},
                         {"module_name": "@minecraft/server", "version": "2.0.0"}]})


def write_function(guns):
    lines = [f"give @s {NS}:{g.id}" for g, _ in guns] + [f"give @s {NS}:{a} 64" for a in AMMO]
    save(f"{BP}/functions/{NS}/all.mcfunction", "\n".join(lines) + "\n")


def write_script_data(guns):
    out = {}
    for g, d in guns:
        k = g.scale / 100
        out[f"{NS}:{g.id}"] = {
            **{x: d[x] for x in ("auto", "interval", "mag", "damage", "head", "pellets", "range", "falloff", "spread",
                                 "ads_spread", "shake", "reload", "zoom", "sound", "volume", "pierce", "knock", "breach")},
            "blast": d.get("blast", 0),
            "id": g.id, "name": g.name, "ammo": f"{NS}:{d['ammo']}", "scoped": bool(d.get("scoped")),
            "shells": g.id == "r870", "kind": d["class"],
            "muzzle": round(-g.muzzle[2] * k, 3)}
    save(f"{BP}/scripts/guns.js", "// generated by tools/build.py from tools/guns_data.py\n"
         f"export const GUNS = {json.dumps(out, indent=1)};\n")


def write_scope():
    n = 1024
    yy, xx = np.mgrid[:n, :n]
    c = (n - 1) / 2
    r = np.hypot(xx - c, yy - c) / (n / 2)
    a = np.clip((r - 0.93) / 0.045, 0, 1) ** 1.5
    img = np.zeros((n, n, 4), np.uint8)
    img[..., 3] = (a * 255).astype(np.uint8)
    dx, dy = np.abs(xx - c), np.abs(yy - c)
    inside = r < 0.95
    R_ = n / 2
    thick = inside & (((dx < 5) & (dy > R_ * 0.42)) | ((dy < 5) & (dx > R_ * 0.42)))
    thin = inside & (((dx < 1.6) & (dy > 9)) | ((dy < 1.6) & (dx > 9)))
    mil = np.zeros_like(inside)
    for i in range(1, 9):
        p = i * R_ * 0.05
        ln = 9 if i % 2 else 15
        mil |= (np.abs(dx - p) < 1.6) & (dy < ln)
        mil |= (np.abs(dy - p) < 1.6) & (dx < ln)
    for m in (thick, thin, mil & inside):
        img[m] = (8, 8, 8, 235)
    img[(dx < 2.6) & (dy < 2.6)] = (235, 30, 24, 255)
    os.makedirs(f"{RP}/textures/ui/{NS}", exist_ok=True)
    Image.fromarray(img).save(f"{RP}/textures/ui/{NS}/scope.png", optimize=True)
    Image.new("RGBA", (4, 4), (0, 0, 0, 255)).save(f"{RP}/textures/ui/{NS}/black.png")
    key = "\u00a71\u00a72\u00a73\u00a7r"          # invisible title text the script sends while scoped
    bind = [{"binding_name": "#hud_title_text_string", "binding_type": "global"},
            {"binding_type": "view", "source_property_name": f"(#hud_title_text_string = '{key}')",
             "target_property_name": "#visible"}]
    bar = {"type": "image", "size": ["fill", "100%"], "texture": f"textures/ui/{NS}/black"}
    save(f"{RP}/ui/hud_screen.json", {
        "namespace": "hud",
        f"{NS}_scope": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%", "100%"], "layer": 0,
                        "controls": [{"left": bar},
                                     {"glass": {"type": "image", "size": ["100%y", "100%"],
                                                "texture": f"textures/ui/{NS}/scope"}},
                                     {"right": bar}],
                        "bindings": bind},
        "root_panel": {"modifications": [{"array_name": "controls", "operation": "insert_front",
                                          "value": [{f"{NS}_scope@hud.{NS}_scope": {}}]}]}})


def write_particles():
    # 64x64 sheet: [0,0,32,32] star flash, [32,0,16,16] smoke, [48,0,8,8] casing, [56,0,8,8] shell,
    #              [32,16,8,8] bullet hole, [40,16,8,8] spark, [0,32,32,8] tracer
    rng = np.random.default_rng(5)
    s = np.zeros((64, 64, 4), np.uint8)
    f = flash_texture(32, rng, 6)
    f[..., 3] = np.where(f[..., 3] > 0, 255, 0)
    s[:32, :32] = f
    yy, xx = np.mgrid[:16, :16]
    d = np.hypot(xx - 7.5, yy - 7.5) / 8 + rng.normal(0, 0.08, (16, 16))
    s[:16, 32:48, :3] = 214
    s[:16, 32:48, 3] = (np.clip(1 - d, 0, 1) ** 0.8 * 190).astype(np.uint8)
    s[2:6, 48:56] = (212, 166, 74, 255)
    s[2, 48:56] = (246, 214, 130, 255)
    s[5, 48:56] = (150, 108, 44, 255)
    s[2:6, 55] = (120, 84, 34, 255)
    s[1:7, 56:62] = (186, 40, 34, 255)
    s[1, 56:62] = (226, 84, 70, 255)
    s[1:7, 62:64] = (212, 166, 74, 255)
    yy, xx = np.mgrid[:8, :8]
    d = np.hypot(xx - 3.5, yy - 3.5)
    s[16:24, 32:40, :3] = 14
    s[16:24, 32:40, 3] = np.where(d < 1.6, 255, np.where(d < 3.4, 120, 0))
    s[16:24, 40:48] = np.where((d < 1.6)[..., None], (255, 240, 180, 255),
                               np.where((d < 3)[..., None], (255, 170, 50, 255), 0)).astype(np.uint8)
    t = np.linspace(0, 1, 32)
    for y in range(8):
        w = max(0, 1 - abs(y - 3.5) / 3.2)
        s[32 + y, :32, 0], s[32 + y, :32, 1] = 255, 226
        s[32 + y, :32, 2] = 150
        s[32 + y, :32, 3] = (t ** 1.5 * w * 255).astype(np.uint8)
    os.makedirs(f"{RP}/textures/{NS}/particle", exist_ok=True)
    Image.fromarray(s).save(f"{RP}/textures/{NS}/particle/fx.png")

    def uv(x, y, w, h):
        return {"texture_width": 64, "texture_height": 64, "uv": [x, y], "uv_size": [w, h]}

    def effect(name, material, comps, curves=None):
        e = {"description": {"identifier": f"{NS}:{name}", "basic_render_parameters": {
            "material": material, "texture": f"textures/{NS}/particle/fx"}}, "components": comps}
        if curves:
            e["curves"] = curves
        save(f"{RP}/particles/{NS}/{name}.json", {"format_version": "1.10.0", "particle_effect": e})

    def once(n):
        return {"minecraft:emitter_rate_instant": {"num_particles": n},
                "minecraft:emitter_lifetime_once": {"active_time": 0.05}}

    effect("muzzle_flash", "particles_blend", {
        **once(1), "minecraft:emitter_shape_point": {},
        "minecraft:particle_initial_speed": 0, "minecraft:particle_initial_spin": {"rotation": "math.random(0,360)"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.06},
        "minecraft:particle_appearance_billboard": {"size": ["math.random(0.22,0.32)", "math.random(0.22,0.32)"],
                                                    "facing_camera_mode": "lookat_xyz", "uv": uv(0, 0, 32, 32)}})
    fade = "1-v.particle_age/v.particle_lifetime"
    effect("muzzle_smoke", "particles_blend", {
        **once(2), "minecraft:emitter_shape_point": {"direction": ["v.dir.x", "v.dir.y", "v.dir.z"]},
        "minecraft:particle_initial_speed": "math.random(0.5,1.6)",
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.35,0.75)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.5, 0], "linear_drag_coefficient": 2.5},
        "minecraft:particle_appearance_billboard": {
            "size": ["0.05+v.particle_age*0.22", "0.05+v.particle_age*0.22"],
            "facing_camera_mode": "lookat_xyz", "uv": uv(32, 0, 16, 16)},
        "minecraft:particle_appearance_tinting": {"color": [0.8, 0.8, 0.8, f"({fade})*0.35"]},
        "minecraft:particle_appearance_lighting": {}})
    effect("tracer", "particles_add", {
        **once(1), "minecraft:emitter_shape_point": {"direction": ["v.dir.x", "v.dir.y", "v.dir.z"]},
        "minecraft:particle_initial_speed": 160,
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.clamp(v.dist/160,0.01,1)"},
        "minecraft:particle_motion_dynamic": {},
        "minecraft:particle_appearance_billboard": {
            "size": [0.9, 0.018], "facing_camera_mode": "lookat_direction",
            "direction": {"mode": "derive_from_velocity", "min_speed_threshold": 0.01}, "uv": uv(0, 32, 32, 8)}})
    effect("impact", "particles_blend", {
        **once(4), "minecraft:emitter_shape_sphere": {"radius": 0.04, "direction": ["v.dir.x+math.random(-0.6,0.6)",
                                                                                  "v.dir.y+math.random(-0.3,0.8)",
                                                                                  "v.dir.z+math.random(-0.6,0.6)"]},
        "minecraft:particle_initial_speed": "math.random(0.8,2.4)",
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.25,0.6)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.4, 0], "linear_drag_coefficient": 3.5},
        "minecraft:particle_appearance_billboard": {
            "size": ["0.06+v.particle_age*0.3", "0.06+v.particle_age*0.3"],
            "facing_camera_mode": "lookat_xyz", "uv": uv(32, 0, 16, 16)},
        "minecraft:particle_appearance_tinting": {"color": [0.72, 0.69, 0.64, f"({fade})*0.8"]},
        "minecraft:particle_appearance_lighting": {}})
    effect("spark", "particles_alpha", {
        **once(5), "minecraft:emitter_shape_sphere": {"radius": 0.03, "direction": ["v.dir.x+math.random(-0.7,0.7)",
                                                                                 "v.dir.y+math.random(-0.4,0.9)",
                                                                                 "v.dir.z+math.random(-0.7,0.7)"]},
        "minecraft:particle_initial_speed": "math.random(2,5)",
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.1,0.35)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -11, 0]},
        "minecraft:particle_motion_collision": {"collision_radius": 0.02, "coefficient_of_restitution": 0.4,
                                                "collision_drag": 4},
        "minecraft:particle_appearance_billboard": {"size": [0.02, 0.02], "facing_camera_mode": "lookat_xyz",
                                                    "uv": uv(40, 16, 8, 8)}})
    effect("bullet_hole", "particles_blend", {
        **once(1), "minecraft:emitter_shape_point": {},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_lifetime_expression": {"max_lifetime": "v.dist"},
        "minecraft:particle_appearance_billboard": {
            "size": [0.055, 0.055], "facing_camera_mode": "direction_z",
            "direction": {"mode": "custom", "custom_direction": ["v.dir.x", "v.dir.y", "v.dir.z"]},
            "uv": uv(32, 16, 8, 8)},
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, "math.clamp((v.dist-v.particle_age)*3,0,1)"]},
        "minecraft:particle_appearance_lighting": {}})
    for name, u in (("casing", uv(48, 0, 8, 8)), ("casing_shell", uv(56, 0, 8, 8))):
        sz = 0.045 if name == "casing" else 0.07
        effect(name, "particles_alpha", {
            **once(1), "minecraft:emitter_shape_point": {"direction": ["v.dir.x", "v.dir.y", "v.dir.z"]},
            "minecraft:particle_initial_speed": "math.random(1.8,2.8)",
            "minecraft:particle_initial_spin": {"rotation": "math.random(0,360)",
                                                "rotation_rate": "math.random(-900,900)"},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(1.6,2.6)"},
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -10, 0]},
            "minecraft:particle_motion_collision": {"collision_radius": 0.03, "coefficient_of_restitution": 0.35,
                                                    "collision_drag": 6},
            "minecraft:particle_appearance_billboard": {"size": [sz, sz], "facing_camera_mode": "lookat_xyz", "uv": u},
            "minecraft:particle_appearance_lighting": {}})


def write_rocket_particles():
    s = np.zeros((32, 64, 4), np.uint8)
    # rocket, side view, nose to the right (x axis = flight direction)
    prof = [0] * 4 + [3] * 6 + [1] * 16 + [2] * 6 + [3, 4, 5] + [5] * 12 + [4] * 4 + [3] * 4 + [2] * 4 + [1] * 3
    for x, w in enumerate(prof[:64]):
        for y in range(-w, w + 1 if w else 0):
            c = (74, 78, 84) if 4 <= x < 10 else (118, 122, 128) if x < 26 else (92, 100, 70)
            if 40 <= x < 42:
                c = (158, 118, 52)
            k = 1.15 - 0.5 * (y + w) / (2 * w + 1)
            s[8 + y, x] = (*[int(min(255, v * k)) for v in c], 255)
    rng = np.random.default_rng(9)
    s[16:32, :32] = np.array(Image.fromarray(flame_texture(32, 16, rng)).transpose(Image.FLIP_LEFT_RIGHT))
    s[16:32, :32, 3] = np.where(s[16:32, :32, 3] > 0, 255, 0)
    Image.fromarray(s).save(f"{RP}/textures/{NS}/particle/rocket.png")

    def effect(name, material, tex, comps):
        save(f"{RP}/particles/{NS}/{name}.json", {"format_version": "1.10.0", "particle_effect": {
            "description": {"identifier": f"{NS}:{name}", "basic_render_parameters": {
                "material": material, "texture": f"textures/{NS}/particle/{tex}"}}, "components": comps}})

    fly = {"minecraft:emitter_rate_instant": {"num_particles": 1},
           "minecraft:emitter_lifetime_once": {"active_time": 0.05},
           "minecraft:emitter_shape_point": {"direction": ["v.dir.x", "v.dir.y", "v.dir.z"]},
           "minecraft:particle_initial_speed": 50, "minecraft:particle_motion_dynamic": {},
           "minecraft:particle_lifetime_expression": {"max_lifetime": 0.07}}

    def bill(size, uv):
        return {"minecraft:particle_appearance_billboard": {
            "size": size, "facing_camera_mode": "lookat_direction",
            "direction": {"mode": "derive_from_velocity", "min_speed_threshold": 0.01},
            "uv": {"texture_width": 64, "texture_height": 32, "uv": uv[:2], "uv_size": uv[2:]}}}
    effect("rocket", "particles_alpha", "rocket", {**fly, **bill([0.5, 0.125], [0, 0, 64, 16])})
    effect("rocket_flame", "particles_alpha", "rocket", {**fly, **bill([0.35, 0.16], [0, 16, 32, 16])})
    fade = "1-v.particle_age/v.particle_lifetime"
    effect("rocket_trail", "particles_blend", "fx", {
        "minecraft:emitter_rate_instant": {"num_particles": 7},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        # spread the puffs along the stretch flown this tick
        "minecraft:emitter_shape_custom": {"offset": ["v.dir.x*math.random(0,2.5)", "v.dir.y*math.random(0,2.5)",
                                                      "v.dir.z*math.random(0,2.5)"],
                                           "direction": ["math.random(-1,1)", "math.random(-0.5,1)", "math.random(-1,1)"]},
        "minecraft:particle_initial_speed": "math.random(0.1,0.5)",
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.8,1.8)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.3, 0], "linear_drag_coefficient": 1.2},
        "minecraft:particle_appearance_billboard": {
            "size": ["0.12+v.particle_age*0.28", "0.12+v.particle_age*0.28"], "facing_camera_mode": "lookat_xyz",
            "uv": {"texture_width": 64, "texture_height": 64, "uv": [32, 0], "uv_size": [16, 16]}},
        "minecraft:particle_appearance_tinting": {"color": [0.86, 0.86, 0.86, f"({fade})*0.55"]},
        "minecraft:particle_appearance_lighting": {}})


def write_sound_defs():
    defs = {}

    def add(name, files, cat="player", near=6.0, far=64.0, vol=1.0):
        defs[f"{NS}.{name}"] = {"category": cat, "min_distance": near, "max_distance": far, "sounds": [
            {"name": f"sounds/{NS}/{f}", "volume": vol, "load_on_low_memory": True} for f in files]}
    for gid, d in GUNS.items():
        add(f"shot.{gid}", [f"shot_{gid}_1", f"shot_{gid}_2"], near=12.0, far=d["loud"])
    for n in ("dry", "rocket_load", "mag_out", "mag_in", "charge", "pump", "shell", "bolt", "belt"):
        add(n, [n], near=3.0, far=18.0)
    add("ricochet", ["ricochet_1", "ricochet_2"], near=4.0, far=32.0, vol=0.8)
    add("hit", ["hit"], near=4.0, far=16.0)
    add("headshot", ["headshot"], near=4.0, far=16.0)
    add("explosion", ["explosion_1", "explosion_2"], near=16.0, far=128.0)
    add("rocket", ["rocket"], near=6.0, far=48.0)
    add("casing", ["casing"], near=2.0, far=10.0, vol=0.7)
    save(f"{RP}/sounds/sound_definitions.json", {"format_version": "1.20.20", "sound_definitions": defs})


def pack():
    out = os.path.join(ROOT, "RealisticGuns.mcaddon")
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for src, name in ((BP, "RealisticGuns_BP"), (RP, "RealisticGuns_RP")):
            for base, dirs, files in os.walk(src):
                dirs.sort()
                for f in sorted(files):
                    p = os.path.join(base, f)
                    data = open(p, "rb").read()
                    if f.endswith(".json"):            # ship compact JSON
                        data = json.dumps(json.loads(data), separators=(",", ":"), ensure_ascii=False).encode()
                    z.writestr(f"{name}/{os.path.relpath(p, src)}".replace(os.sep, "/"), data)
    print(out, f"{os.path.getsize(out) / 1024:.0f} KB")


if __name__ == "__main__":
    {"assets": write_assets, "pack": pack}[sys.argv[1]]()
