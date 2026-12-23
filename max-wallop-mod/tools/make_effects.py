"""Paints the effect sprites and writes the particle files."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

from voxel import fbm, noise3, smooth

RP = Path(__file__).resolve().parent.parent / "resource_pack"
SHEET = (512, 256)
rng = np.random.default_rng(7)


# ------------------------------------------------------------------ sprites
def grid(n, m=None):
    """Centred coordinates in -1..1 for an n x m sprite."""
    m = m or n
    y, x = np.mgrid[0:m, 0:n]
    return (x + 0.5) / n * 2 - 1, (y + 0.5) / m * 2 - 1


def pts(x, y, z=0.0):
    return np.stack([x, y, np.full_like(x, z)], axis=-1)


def rgba(lum, a):
    lum = np.clip(np.asarray(lum, float), 0, 1)
    if lum.ndim == 2:
        lum = np.repeat(lum[..., None], 3, axis=2)
    return np.concatenate([lum, np.clip(a, 0, 1)[..., None]], axis=2)


def puff(seed, n=64):
    """Billowing dust: warped noise, lit from above by its own bumps."""
    x, y = grid(n)
    w1, w2 = fbm(pts(x, y, seed), 1.5, 4, seed) - 0.5, fbm(pts(x, y, seed + 9), 1.5, 4, seed + 1) - 0.5
    px, py = x + w1 * 1.1, y + w2 * 1.1
    body = fbm(pts(px, py, seed + 4), 2.1, 5, seed + 2)
    billow = 1 - np.abs(fbm(pts(px, py, seed + 7), 2.7, 4, seed + 3) - 0.5) * 3.2
    edge = 1 - smooth(0.30, 0.98, np.hypot(x * 1.02, y * 1.08) + (body - 0.5) * 0.75)
    height = edge * (0.55 + 0.30 * body + 0.32 * billow)
    for _ in range(2):                                        # soften, so it reads as dust and not as rock
        height = (height + np.roll(height, 1, 0) + np.roll(height, -1, 0) + np.roll(height, 1, 1) + np.roll(height, -1, 1)) / 5
    gy, gx = np.gradient(height * n / 9.0)
    light = np.clip(0.70 + gy * 0.42 + gx * 0.14, 0.38, 1.0) * (0.90 + 0.10 * billow)
    a = smooth(0.06, 0.52, edge * (0.45 + 0.95 * body))
    return rgba(light, a * 0.95 * smooth(1.0, 0.86, np.hypot(x, y)))


def wisp(seed, n=64):
    """Thin torn smoke."""
    x, y = grid(n)
    w = fbm(pts(x, y, seed), 1.6, 3, seed) - 0.5
    f = fbm(pts(x + w * 1.4, y * 1.5 + w, seed + 3), 2.6, 5, seed + 5)
    a = smooth(0.46, 0.74, f) * smooth(0.98, 0.25, np.hypot(x, y))
    return rgba(0.70 + 0.30 * f, a)


def ring(n=128, radius=0.80, width=0.10, rough=0.05, seed=3):
    """Pressure ring: crisp outer edge, soft torn inside."""
    x, y = grid(n)
    ang = np.arctan2(y, x)
    c = pts(np.cos(ang) * 2.2, np.sin(ang) * 2.2, seed)
    d = np.hypot(x, y) + (fbm(c, 1.7, 4, seed) - 0.5) * rough * 2
    streak = fbm(pts(np.cos(ang) * 9, np.sin(ang) * 9, seed + 1), 1.0, 3, seed + 2)
    outer = smooth(radius + width * 0.42, radius + width * 0.05, d)
    inner = smooth(radius - width * (1.0 + 2.4 * streak), radius, d)
    rim = np.exp(-((d - radius) / (width * 0.32)) ** 2)
    a = outer * inner * (0.35 + 0.65 * streak) + rim * 0.75
    return rgba(0.82 + 0.18 * rim, a * smooth(1.0, 0.94, np.hypot(x, y)))


def flash(n=128, seed=11):
    """White-hot impact with uneven spikes."""
    x, y = grid(n)
    d, ang = np.hypot(x, y) + 1e-6, np.arctan2(y, x)
    r = np.random.default_rng(seed)
    spikes = np.zeros_like(x)
    for _ in range(15):
        a0, wid, ln = r.uniform(-np.pi, np.pi), r.uniform(0.035, 0.11), r.uniform(0.45, 0.98)
        da = np.abs((ang - a0 + np.pi) % (2 * np.pi) - np.pi)
        taper = np.clip(1 - d / ln, 0, 1)
        spikes = np.maximum(spikes, smooth(wid * 1.6 * taper + 1e-3, 0, da * (0.35 + d)) * taper ** 0.6)
    core = np.exp(-(d / 0.24) ** 2) * 1.3
    halo = np.exp(-(d / 0.46) ** 2) * 0.42
    a = np.clip(core + spikes * 0.95 + halo, 0, 1) * smooth(1.0, 0.86, d)
    return rgba(np.clip(0.75 + core * 0.4 + spikes * 0.2, 0, 1), a)


def glow(n=32, power=2.0):
    x, y = grid(n)
    d = np.hypot(x, y)
    return rgba(np.ones_like(d), np.clip(1 - d, 0, 1) ** power)


def streak(n=64, m=16, head=0.55):
    """Tapered light streak; the bright end points along +x."""
    x, y = grid(n, m)
    t = (x + 1) / 2
    prof = smooth(0, head, t) * smooth(1.0, 0.90, t)
    w = 0.16 + 0.55 * prof
    a = prof * np.exp(-(y / w) ** 2 * 1.6) * smooth(1.0, 0.7, np.abs(y))
    return rgba(0.7 + 0.3 * np.exp(-(y / 0.25) ** 2), a)


def rock(seed, n=32):
    """Broken chunk with lit facets."""
    x, y = grid(n)
    r = np.random.default_rng(seed)
    k = r.integers(6, 9)
    angs = np.sort(r.uniform(0, 2 * np.pi, k))
    rad = r.uniform(0.62, 0.95, k)
    inside, best, facet = np.full_like(x, True, dtype=bool), np.full_like(x, 9.0), np.zeros_like(x)
    for a, d in zip(angs, rad):
        s = d - (x * np.cos(a) + y * np.sin(a))
        inside &= s > 0
        facet = np.where(s < best, np.clip(0.60 - np.sin(a) * 0.30 - np.cos(a) * 0.12, 0.2, 1), facet)
        best = np.minimum(best, s)
    grain = noise3(pts(x, y, seed), 9, seed)
    lum = facet * (0.82 + 0.36 * grain)
    lum = np.where(best < 0.05, lum * 0.6, lum)
    return rgba(lum, inside.astype(float))


def fist(n=64):
    """Motion image of a flying fist: the real glove model seen from the front, with a glow."""
    art = Image.open(Path(__file__).resolve().parent / "art/fist.png").convert("RGBA").resize((46, 46), Image.LANCZOS)
    img = Image.new("RGBA", (n, n))
    img.paste(art, ((n - 46) // 2, (n - 46) // 2))
    px = np.asarray(img, float) / 255
    lum, a = px[..., :3] @ [0.3, 0.59, 0.11], px[..., 3]
    x, y = grid(n)
    halo = np.exp(-(np.maximum(np.hypot(x, y) - 0.45, 0) / 0.22) ** 2) * 0.40
    lum = np.where(a > 0.3, np.clip(lum * 1.7 + 0.12, 0, 1), 0.85)
    return rgba(lum, np.maximum(a * 0.95, halo) * smooth(1.0, 0.80, np.maximum(np.abs(x), np.abs(y))))


def crack(n=128, seed=8):
    """Shattered ground: long jagged splits with broken plates around the middle."""
    r = np.random.default_rng(seed)
    x, y = grid(n)
    warp = (fbm(pts(x, y, 1), 5, 3, seed) - 0.5) * 0.16
    d, ang = np.hypot(x, y), np.arctan2(y, x)
    lines = np.zeros_like(x)
    # radial splits: angle wanders in straight, broken steps
    for i in range(10):
        a0, reach = i / 10 * 2 * np.pi + r.uniform(-0.24, 0.24), r.uniform(0.62, 0.98)
        knots = np.cumsum(r.normal(0, 0.10, 12))
        path = a0 + np.interp(d, np.linspace(0, 1, 12), knots)
        off = np.abs((ang - path + np.pi) % (2 * np.pi) - np.pi) * d
        width = 0.026 * np.clip(1 - d / reach, 0, 1) + 0.002
        lines = np.maximum(lines, smooth(width + 0.013, width, off) * smooth(reach, reach - 0.12, d))
    # plates: borders between random cells
    cells = r.uniform(-0.75, 0.75, (46, 2))
    dist = np.sort(np.hypot((x + warp)[..., None] - cells[:, 0], (y - warp)[..., None] - cells[:, 1]), axis=2)
    gap = dist[..., 1] - dist[..., 0]
    reach = 0.60 + 0.24 * fbm(pts(np.cos(ang), np.sin(ang)), 2, 2, seed)
    lines = np.maximum(lines, smooth(0.030, 0.008, gap) * smooth(reach, reach - 0.26, d) * 0.92)
    dust = np.exp(-(d / 0.42) ** 2) * 0.34 + np.exp(-(d / 0.12) ** 2) * 0.35
    return rgba(0.06 * np.ones_like(d), np.clip(np.maximum(lines, dust) * smooth(1.0, 0.80, d), 0, 1) * 0.92)


SPRITES = {}


def paint_sheet():
    W, H = SHEET
    sheet = np.zeros((H, W, 4))

    def put(name, img, x, y):
        h, w = img.shape[:2]
        sheet[y:y + h, x:x + w] = img
        SPRITES.setdefault(name, []).append((x, y, w, h))
    for i in range(4):
        put("puff", puff(21 + i), i * 64, 0)
        put("wisp", wisp(41 + i), i * 64, 192)
        put("rock", rock(61 + i), 384 + i * 32, 64)
    put("ring", ring(), 0, 64)
    put("flash", flash(), 128, 64)
    put("shock", ring(radius=0.74, width=0.20, rough=0.09, seed=9), 256, 0)
    put("crack", crack(), 256, 128)
    put("fist", fist(), 384, 0)
    put("glow", glow(), 384, 96)
    put("spark", glow(power=3.4), 416, 96)
    put("streak", streak(), 448, 96)
    # colour hidden under transparent pixels stops dark fringes when the game filters the sheet
    rgb, a = sheet[..., :3], sheet[..., 3:]
    rgb[np.repeat(a < 0.004, 3, axis=2)] = 0.75
    out = RP / "textures/particle/wallop_fx.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.clip(sheet, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(out, optimize=True)


# ------------------------------------------------------------------ particle files
AGE = "(v.particle_age / v.particle_lifetime)"
DIR = ["v.dx", "v.dy", "v.dz"]


def uv(name):
    cells = SPRITES[name]
    x, y, w, h = cells[0]
    u = x if len(cells) == 1 else f"{x} + math.floor(v.particle_random_3 * {len(cells) - 0.01}) * {w}"
    return {"texture_width": SHEET[0], "texture_height": SHEET[1], "uv": [u, y], "uv_size": [w, h]}


def fade(*stops):
    """[(time 0..1, r, g, b, a), ...]; numbers or Molang."""
    return {"interpolant": f"v.particle_age / v.particle_lifetime", "gradient": {str(float(t)): "#%02X%02X%02X%02X" % tuple(
        int(round(255 * c)) for c in (a, r, g, b)) for t, r, g, b, a in stops}}


def particle(name, sprite, material, count, life, size, facing="lookat_xyz", direction=None, shape=None, speed=None,
             accel=None, drag=None, tint=None, lit=False, spin=None, collide=None, defaults=None, motion=None):
    d = {"size": 1.0, "dx": 0.0, "dy": 1.0, "dz": 0.0, "r": 1.0, "g": 1.0, "b": 1.0, "count": 1.0}
    d.update(defaults or {})
    text = json.dumps([count, life, size, direction, shape, speed, accel, drag, tint, spin, motion])
    used = [k for k in d if f"v.{k}" in text]
    comp = {}
    if used:
        comp["minecraft:emitter_initialization"] = {
            "creation_expression": "".join(f"v.{k} = v.{k} ?? {d[k]};" for k in used)}
    comp["minecraft:emitter_rate_instant"] = {"num_particles": count}
    comp["minecraft:emitter_lifetime_once"] = {"active_time": 0.05}
    comp.update(shape or {"minecraft:emitter_shape_point": {}})
    comp["minecraft:particle_lifetime_expression"] = {"max_lifetime": life}
    if speed is not None:
        comp["minecraft:particle_initial_speed"] = speed
    if spin:
        comp["minecraft:particle_initial_spin"] = {"rotation": spin[0], "rotation_rate": spin[1]}
    if motion:
        comp["minecraft:particle_motion_parametric"] = motion
    elif speed is not None or accel is not None:
        comp["minecraft:particle_motion_dynamic"] = {"linear_acceleration": accel or [0, 0, 0],
                                                    "linear_drag_coefficient": drag or 0}
    if collide:
        comp["minecraft:particle_motion_collision"] = collide
    bill = {"size": size if isinstance(size, list) else [size, size], "facing_camera_mode": facing}
    if direction:
        bill["direction"] = {"mode": "custom", "custom_direction": direction}
    bill["uv"] = uv(sprite)
    comp["minecraft:particle_appearance_billboard"] = bill
    if tint:
        comp["minecraft:particle_appearance_tinting"] = {"color": tint}
    if lit:
        comp["minecraft:particle_appearance_lighting"] = {}
    data = {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": f"wallop:{name}", "basic_render_parameters": {
            "material": f"particles_{material}", "texture": "textures/particle/wallop_fx"}}, "components": comp}}
    path = RP / f"particles/wallop/{name}.particle.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1))


def disc(radius, normal=None, edge=True, direction="outwards", offset=None):
    d = {"radius": radius, "surface_only": edge, "direction": direction}
    d["plane_normal"] = normal or [0, 1, 0]
    if offset:
        d["offset"] = offset
    return {"minecraft:emitter_shape_disc": d}


def sphere(radius, edge=False, direction="outwards"):
    return {"minecraft:emitter_shape_sphere": {"radius": radius, "surface_only": edge, "direction": direction}}


def point(direction, offset=None):
    d = {"direction": direction}
    if offset:
        d["offset"] = offset
    return {"minecraft:emitter_shape_point": d}


def write_particles():
    out = f"(1.0 - math.pow(1.0 - {AGE}, 3.0))"            # fast start, slow finish
    ground = ["v.r * (0.80 + 0.35 * v.particle_random_1)", "v.g * (0.80 + 0.35 * v.particle_random_1)",
              "v.b * (0.80 + 0.35 * v.particle_random_1)"]
    # dust in the air is paler than the ground it came from
    dust = [f"(v.{c} * 0.62 + 0.36) * (0.88 + 0.24 * v.particle_random_1)" for c in "rgb"]
    soft = f"math.clamp(1.15 - {AGE} * 1.15, 0.0, 1.0)"
    bounce = {"collision_drag": 6.0, "coefficient_of_restitution": 0.28, "collision_radius": 0.06}

    # hit
    particle("flash", "flash", "add", 1, 0.20, f"v.size * (0.55 + 0.75 * {out})", spin=("math.random(0, 360)", 0),
             tint=fade((0, 1, 1, 1, 1), (0.35, 0.75, 0.97, 1, 0.95), (1, 0.15, 0.55, 0.85, 0)))
    particle("glow", "glow", "add", 1, 0.30, f"v.size * (1.0 - 0.45 * {AGE})",
             tint=["v.r", "v.g", "v.b", f"0.85 * (1.0 - {AGE})"], defaults={"r": 0.35, "g": 0.85, "b": 1.0})
    particle("ring", "ring", "add", 1, "v.life", f"v.size * (0.18 + 0.92 * {out})", facing="direction_z", direction=DIR,
             tint=["v.r", "v.g", "v.b", f"1.0 - {AGE} * {AGE}"], defaults={"life": 0.32, "r": 0.75, "g": 0.95, "b": 1.0})
    particle("sparks", "streak", "add", "v.count", "math.random(0.16, 0.42)",
             [f"(0.16 + 0.24 * v.particle_random_1) * v.size * (1.1 - {AGE})", 0.035], facing="lookat_direction",
             shape=point(["v.dx * 1.1 + math.random(-1, 1)", "v.dy * 1.1 + math.random(-0.8, 1)", "v.dz * 1.1 + math.random(-1, 1)"]),
             speed="math.random(6, 17) * v.size", accel=[0, -9, 0], drag=3.2, defaults={"count": 14},
             tint=fade((0, 1, 0.98, 0.85, 1), (0.4, 1, 0.72, 0.28, 1), (1, 0.85, 0.22, 0.04, 0)))
    particle("puffs", "puff", "blend", "v.count", "math.random(0.45, 0.95)",
             f"v.size * (0.22 + 0.16 * v.particle_random_2) * (0.6 + 1.1 * {out})", shape=sphere(0.25),
             speed="math.random(1.2, 4.2) * v.size", accel=[0, 0.5, 0], drag=3.6, lit=True, defaults={"count": 8},
             spin=("math.random(0, 360)", "math.random(-50, 50)"), tint=[*ground, f"0.72 * {soft}"])

    # ground
    particle("ground_ring", "shock", "blend", 1, "v.life", f"v.size * (0.10 + 0.98 * {out})", facing="emitter_transform_xz",
             tint=["v.r", "v.g", "v.b", f"0.85 * (1.0 - {AGE} * {AGE})"], lit=True, defaults={"life": 0.45})
    particle("dust_ring", "puff", "blend", "v.count", "math.random(0.55, 1.15)",
             f"(0.36 + 0.34 * v.particle_random_2) * (0.6 + 1.25 * {out}) * (0.65 + 0.15 * v.size)",
             shape=disc("0.3 + 0.12 * v.size"), speed="v.size * math.random(1.7, 2.6)", accel=[0, 1.0, 0], drag=2.5,
             lit=True, spin=("math.random(0, 360)", "math.random(-40, 40)"), tint=[*dust, f"0.80 * {soft}"],
             defaults={"count": 24, "size": 3})
    particle("debris", "rock", "alpha", "v.count", "math.random(0.8, 1.7)",
             "(0.06 + 0.17 * v.particle_random_2 * v.particle_random_2) * (0.85 + 0.09 * v.size)",
             shape=point(["v.dx * 1.2 + math.random(-1, 1)", "v.dy + math.random(0.25, 1.5)", "v.dz * 1.2 + math.random(-1, 1)"],
                         ["math.random(-0.4, 0.4) * v.size", 0.1, "math.random(-0.4, 0.4) * v.size"]),
             speed="math.random(2.5, 8.5) * (0.6 + 0.2 * v.size)", accel=[0, -17, 0], drag=0.4, lit=True, collide=bounce,
             spin=("math.random(0, 360)", "math.random(-520, 520)"), tint=[*ground, 1.0], defaults={"count": 12})
    particle("crack", "crack", "blend", 1, "v.life", "v.size", facing="emitter_transform_xz",
             tint=[1, 1, 1, f"math.clamp(3.0 - {AGE} * 3.0, 0.0, 0.9)"], lit=True, defaults={"life": 3.0})

    # moving and winding up
    particle("trail", "wisp", "blend", 2, "math.random(0.35, 0.8)", f"v.size * (0.25 + 0.5 * {out})", shape=sphere(0.22),
             speed=0.4, accel=[0, 0.5, 0], drag=1, lit=True, spin=("math.random(0, 360)", "math.random(-60, 60)"),
             tint=[0.95, 0.97, 1.0, f"0.70 * {soft}"])
    particle("storm_fist", "fist", "add", 1, 0.17, f"v.size * (0.24 + 0.20 * {out})", shape=point(DIR), speed=17,
             accel=[0, 0, 0], drag=1.5, tint=fade((0, 0.75, 0.95, 1, 0.85), (0.6, 0.40, 0.80, 1, 0.55), (1, 0.1, 0.4, 0.8, 0)))
    particle("speed_line", "streak", "add", 1, 0.20, ["v.size * 0.9", 0.05], facing="lookat_direction", direction=DIR,
             shape=point(DIR), speed=2, accel=[0, 0, 0], tint=["v.r", "v.g", "v.b", f"0.55 * (1.0 - {AGE})"],
             defaults={"r": 0.75, "g": 0.95, "b": 1.0})
    particle("charge", "streak", "add", 5, 0.30, [f"0.08 + 0.30 * {AGE}", 0.045], facing="lookat_direction",
             shape=sphere("1.5 * v.size", True, "inwards"), speed="4.4 * v.size", accel=[0, 0, 0],
             tint=fade((0, 0.15, 0.75, 1, 0), (0.5, 0.35, 0.9, 1, 0.9), (1, 1, 1, 1, 1)))
    particle("aura", "streak", "add", 5, "math.random(0.30, 0.65)", [0.34, 0.045], facing="lookat_direction",
             direction=[0, 1, 0], shape=disc("0.75 * v.size", edge=False, direction=[0, 1, 0]),
             speed="math.random(2.0, 5.2)", accel=[0, 2, 0],
             tint=["v.r", "v.g", "v.b", f"0.75 * math.sin({AGE} * 180.0)"], defaults={"r": 0.3, "g": 0.85, "b": 1.0})
    particle("lift", "rock", "alpha", 4, "math.random(0.6, 1.2)", "0.035 + 0.07 * v.particle_random_2",
             shape=disc("2.1 * v.size", edge=False, direction=[0, 1, 0]), speed="math.random(0.8, 2.8)", accel=[0, 0.8, 0],
             lit=True, spin=("math.random(0, 360)", "math.random(-140, 140)"), tint=[*ground, 1.0])

    # the travelling shock wave
    particle("wave_ring", "shock", "add", 1, 0.42, f"v.size * (0.55 + 0.60 * {out})", facing="direction_z", direction=DIR,
             tint=fade((0, 0.90, 1, 1, 0.95), (0.4, 0.45, 0.85, 1, 0.60), (1, 0.10, 0.35, 0.6, 0)), spin=("math.random(0, 360)", 0))
    particle("wave_dust", "puff", "blend", "v.count", "math.random(0.6, 1.35)",
             f"(0.42 + 0.15 * v.size) * (0.6 + 0.8 * v.particle_random_2) * (0.6 + 1.1 * {out})",
             shape=disc("v.size * 0.85", DIR), speed="math.random(1.5, 5.0)", accel=[0, 0.8, 0], drag=2.2, lit=True,
             spin=("math.random(0, 360)", "math.random(-45, 45)"), tint=[*dust, f"(0.45 + 0.25 * v.particle_random_1) * {soft}"], defaults={"count": 9})
    particle("wave_line", "streak", "add", "v.count", 0.24, ["1.1 + 1.2 * v.particle_random_1", 0.06], facing="lookat_direction",
             direction=DIR, shape=disc("v.size * 0.9", DIR, edge=False, direction=DIR), speed=16, accel=[0, 0, 0],
             tint=fade((0, 0.6, 0.95, 1, 0), (0.3, 0.8, 1, 1, 0.8), (1, 0.2, 0.6, 1, 0)), defaults={"count": 5})


if __name__ == "__main__":
    paint_sheet()
    write_particles()
    print(len(SPRITES), "sprites,", len(list((RP / "particles/wallop").glob("*.json"))), "particles")
