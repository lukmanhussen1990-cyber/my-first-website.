"""Models of everything that is not a worm: debris, storm bodies, meteor, lightning, mound, gas mask, small block models."""
import math
import numpy as np
from model import Model
from noise import cells, fbm, hexc, mix, ramp, smooth, value
from rig import euler


def tone(colors, freq=0.5, seed=1, steps=9, contrast=1.0, low=0.5):
    return lambda p, c: ramp(low + contrast * (fbm(c["w"] * freq, 3, seed) - 0.5) * 1.6, colors, steps)


ROCK = ["#17130f", "#2c241e", "#453a31", "#5e5145", "#7b6c5c"]
LAVA = ["#7a1204", "#c83208", "#f56a10", "#ffb52e", "#ffe98a"]


def molten(seed, scale=0.35, crust=ROCK, heat=0.16):
    """Dark crust with glowing cracks. Low alpha = glows."""
    def paint(p, c):
        d, e, i = cells(c["w"] * scale, seed)
        n = fbm(c["w"] * scale * 2.2, 3, seed + 4)
        col = ramp(0.25 + 0.7 * n + 0.2 * (i - 0.5), crust, 9)
        g = smooth(heat + 0.08, heat * 0.35, e + 0.14 * (n - 0.5))
        hot = ramp(0.25 + 0.85 * g + 0.35 * (n - 0.5), LAVA, 9)
        return np.concatenate([mix(col, hot, g), (1 - 0.86 * g)[..., None]], -1)
    return paint


def lump(m, bone, r, n, paint, seed, y=0.0, squash=1.0, **k):
    """A rough ball of turned boxes."""
    rng = np.random.default_rng(seed)
    m.box(bone, (0, y, 0), (r * 1.5, r * 1.5 * squash, r * 1.5), paint, **k)
    for i in range(n):
        a = rng.uniform(0.8, 1.35, 3) * r * np.array([1, squash, 1])
        m.box(bone, np.array([0, y, 0]) + rng.normal(size=3) * r * 0.24, a, paint, rotation=tuple(rng.uniform(-45, 45, 3)), **k)


def debris():
    m = Model("debris", (64, 64), (3, 3, (0, 0.5, 0)), 1.0)
    m.bone("root", (0, 0, 0)); m.bone("tumble", (0, 8, 0), "root")
    m.bone("rightItem", (0, 16, 13.33), "tumble")
    rng = np.random.default_rng(4)
    for i in range(9):  # splinters and clods that fly along with the block
        v = rng.normal(size=3); v /= np.linalg.norm(v)
        s = rng.uniform(1.0, 2.6, 3)
        m.box("tumble", np.array([0, 8, 0]) + v * rng.uniform(9.5, 13), s, tone(["#3a2c20", "#5b4632", "#7d6549", "#a08a6a"], 0.8, i), rotation=tuple(rng.uniform(-60, 60, 3)))
    return m


def bomb():
    m = Model("lava_bomb", (128, 128), (4, 4, (0, 0.5, 0)), 1.6)
    m.bone("root", (0, 0, 0)); m.bone("tumble", (0, 8, 0), "root")
    lump(m, "tumble", 7, 4, molten(5, 0.26, heat=0.10), 3, 8)
    return m


def hail():
    m = Model("hailstone", (32, 32), (1, 1, (0, 0.2, 0)), 1.6)
    m.bone("root", (0, 0, 0)); m.bone("tumble", (0, 2, 0), "root")
    ice = lambda p, c: ramp(0.62 + 0.9 * (fbm(c["w"] * 0.9, 3, 3) - 0.5) + 0.12 * c["n"][1], ["#7fa3bd", "#a9c6d8", "#d2e4ee", "#f0f8fc", "#ffffff"], 8)
    lump(m, "tumble", 1.9, 2, ice, 8, 2)
    return m


def meteor():
    m = Model("meteor", (256, 256), (12, 12, (0, 1, 0)), 1.7)
    m.bone("root", (0, 0, 0)); m.bone("rock", (0, 8, 0), "root")
    lump(m, "rock", 9, 7, molten(9, 0.22, ["#120d0c", "#241a17", "#3a2c27", "#57443b", "#75604f"], 0.11), 12, 8)
    m.bone("fire", (0, 8, 0), "root")

    def flame(p, c):
        u, v = c["u"], c["v"]
        n = fbm(np.stack([u * 5, v * 7, u * 0 + 3], -1), 3, 8, period=(5, 7, 0))
        a = np.clip((1 - v) * 1.25 - abs(u - 0.5) * 1.3 + (n - 0.5) * 1.1, 0, 1)
        col = ramp(a * 1.1, ["#8c1804", "#e24a0a", "#ff9a1e", "#ffe27a", "#fffbe0"], 8)
        return np.concatenate([col, (np.where(a > 0.12, 0.10 + 0.5 * (1 - a), 0))[..., None]], -1)
    for i in range(6):  # tail of flames, away from the direction of flight (upwards)
        m.box("fire", (0, 22, 0), (26 - (i % 2) * 6, 34 + (i % 3) * 6, 0), flame, rotation=(0, i * 30, 0), faces=("north", "south"), density=1.0, shade=False)
    return m


def bolt():
    """Four different flashes of lightning, 48 blocks high, made of thin glowing beams with side branches."""
    m = Model("bolt", (64, 64), (24, 60, (0, 24, 0)), 0.03)
    m.bone("root", (0, 0, 0))
    def core(p, c): return np.concatenate([np.ones(p.shape), np.full(p.shape[:-1] + (1,), 0.04)], -1)
    def glow(p, c): return np.concatenate([np.broadcast_to(hexc("#a9c2ff"), p.shape), np.full(p.shape[:-1] + (1,), 0.06)], -1)

    def turn_to(d):
        """Matrix that turns "up" into the direction d."""
        side = np.cross(d, [0, 0, 1.0]); side /= np.linalg.norm(side)
        return np.stack([side, d, np.cross(side, d)], 1)

    def beam(b, a, e, w, paint):
        a, e = np.array(a, float), np.array(e, float)
        d = e - a
        L = np.linalg.norm(d)
        yaw, pitch = math.degrees(math.atan2(d[0], d[2])), math.degrees(math.acos(d[1] / L))
        m.box(b, (a + e) / 2, (w, L + w * 0.6, w), paint, rotation=euler(turn_to(d / L)), shade=False, share=paint.__name__)
    for s in range(4):
        rng = np.random.default_rng(40 + s)
        b = m.bone(f"shape{s}", (0, 0, 0), "root")
        p = np.array([0.0, 0, 0])
        for i in range(12):
            q = np.array([p[0] + rng.normal() * 22, p[1] + 64, p[2] + rng.normal() * 22]) * np.array([0.93, 1, 0.93])
            beam(b, p, q, 5 - i * 0.12, core)
            beam(b, p, q, 9 - i * 0.2, glow) if i % 3 == 0 else None
            if i > 2 and rng.random() < 0.55:
                r, w = q, 3.0
                for _ in range(3):
                    t = r + np.array([rng.normal() * 46, -34 - rng.random() * 26, rng.normal() * 46])
                    beam(b, r, t, w, core)
                    r, w = t, w * 0.7
            p = q
    return m


def sheet_ring(m, bone, r, h, y, n, paint, lean=0.0, density=0.2, inside=False):
    """A ring of upright planes around the middle."""
    w = 2 * r * math.tan(math.pi / n) * 1.03
    for i in range(n):
        a = 360 / n * i
        t = math.radians(a)
        m.box(bone, (r * math.sin(t), y + h / 2, -r * math.cos(t)), (w, h, 0), paint(i, n), rotation=(lean, -a, 0), faces=("north",), density=density, shade=False)


def cloudy(colors, seed, u0, un, soft=0.35, thick=0.62, freq=(6, 3), alpha=0.85, streak=1.0):
    """Seamless streaks around a ring; the edges at the top and bottom fade out."""
    def paint(p, c):
        u, v = (c["u"] + u0) / un, c["v"]
        q = np.stack([u * freq[0], v * freq[1] + u * streak, u * 0 + seed], -1)
        n = fbm(q, 4, seed, period=(freq[0], 0, 0) if streak == 0 else None) if streak == 0 else fbm(np.stack([np.cos(u * 2 * np.pi) * freq[0] / 6, np.sin(u * 2 * np.pi) * freq[0] / 6, v * freq[1] + np.sin(u * 2 * np.pi) * streak * 0.3], -1), 4, seed)
        a = smooth(1 - thick - 0.22, 1 - thick + 0.22, n) * alpha
        edge = smooth(0, soft, v) * smooth(1, 1 - soft, v)
        return np.concatenate([ramp(0.2 + 0.9 * n, colors, 0), (a * (0.35 + 0.65 * edge))[..., None]], -1)
    return paint


def tornado():
    """Nine rings, narrow at the ground, wide in the clouds; 48 blocks high at size 1."""
    m = Model("tornado", (256, 256), (60, 70, (0, 26, 0)), 0.2)
    m.bone("root", (0, 0, 0))
    grey = ["#6f6a64", "#8f8a84", "#b2aea9", "#d4d1cd", "#f2f0ee"]
    y = 0
    for i in range(9):
        r, h = 26 + 9 * i + 2.6 * i * i, 86 + i * 3
        b = m.bone(f"ring{i}", (0, y, 0), "root")
        n = 8 if i < 4 else 10 if i < 7 else 12
        sheet_ring(m, b, r, h, y, n, lambda k, n, i=i: cloudy(grey, 20 + i, k, n, 0.12, 0.70 - i * 0.012, (12, 4), 0.94, 2.0), lean=(9 + i * 1.6), density=0.19 if i < 4 else 0.14 if i < 7 else 0.11)
        y += h * 0.93
    for i, (r, h) in enumerate(((46, 34), (70, 26), (96, 18))):  # skirt of dust
        b = m.bone(f"dust{i}", (0, 0, 0), "root")
        sheet_ring(m, b, r, h, -2, 10, lambda k, n, i=i: cloudy(grey, 60 + i, k, n, 0.45, 0.60, (10, 2), 0.8, 1.0), lean=14, density=0.16)
    return m


def column():
    """Ash column: thick rolling rings, opening to an umbrella; 48 blocks high at size 1."""
    m = Model("ash_column", (256, 256), (70, 80, (0, 28, 0)), 0.14)
    m.bone("root", (0, 0, 0))
    ash = ["#1c1a1b", "#322f30", "#4d494a", "#6d6869", "#928c8b"]
    y = 0
    for i, (r, h) in enumerate(((40, 104), (54, 104), (66, 108), (82, 108), (112, 104), (168, 90), (236, 70))):
        b = m.bone(f"ring{i}", (0, y, 0), "root")
        n = 8 if i < 4 else 10
        sheet_ring(m, b, r, h, y, n, lambda k, n, i=i: cloudy(ash, 90 + i, k, n, 0.10, 0.86, (9, 4), 1.0, 0.6), lean=7 if i < 4 else 24, density=0.16 if i < 4 else 0.10 if i < 6 else 0.07)
        y += h * 0.86
    return m


def wall(name, colors, size, thick, alpha, rolls):
    """Wide wall of dust in several layers, one behind the other."""
    m = Model(name, (256, 256), (70, 40, (0, 12, 0)), 0.16)
    m.bone("root", (0, 0, 0))
    W, H = size
    for i in range(rolls):
        b = m.bone(f"layer{i}", (0, 0, i * 16), "root")
        h = H * (1 - 0.10 * abs(i - 1))
        for side in (-1, 0, 1):
            def paint(p, c, i=i, side=side, h=h):
                x, y = p[..., 0] / 60 + i * 3.1, p[..., 1] / 46
                d, e, idn = cells(np.stack([x * 1.2, y * 1.2, x * 0 + i], -1), 7 + i)
                n = fbm(np.stack([x * 1.8, y * 1.8, x * 0 + i * 5], -1), 4, 31 + i)
                puff = 1 - d * 0.75
                top = smooth(1.0, 0.62, p[..., 1] / h + (n - 0.5) * 0.45)
                ends = smooth(1.0, 0.80, np.abs(p[..., 0]) / (W / 2))
                col = ramp(0.18 + 0.55 * puff + 0.5 * (n - 0.5) + 0.12 * p[..., 1] / h, colors, 0)
                return np.concatenate([col, (np.clip(top * ends * (0.55 + n * 0.8) * alpha, 0, 1))[..., None]], -1)
            m.box(b, (side * W / 3 * 0.985, h / 2 - 4, i * 16 + abs(side) * 14), (W / 3 * 1.04, h, 0), paint, rotation=(0, side * 9, 0), faces=("north", "south"), density=0.155, shade=False)
    return m


def wave():
    """A wall of water that bends forward, with foam on the crest and spray lines on its back. 16 x 16 x 1 blocks at size 1."""
    m = Model("wave", (256, 256), (70, 24, (0, 6, 0)), 0.5)
    m.bone("root", (0, 0, 0)); m.bone("body", (0, 0, 0), "root")
    W, H = 256.0, 16.0
    sea = ["#0c2c3c", "#12475a", "#1c667a", "#2f8b9c", "#58b0ba"]

    def water(p, c):
        h = c["w"][..., 1] / H
        q = np.stack([p[..., 0] / 14, c["w"][..., 1] / 7, p[..., 2] / 9], -1)
        n = fbm(q, 4, 71)
        line = np.abs(fbm(np.stack([p[..., 0] / 22, c["w"][..., 1] / 3.2, p[..., 2] / 9], -1), 3, 73) - 0.5)
        col = ramp(0.10 + 0.55 * h + 0.75 * (n - 0.5), sea, 0)
        foam = np.clip(smooth(0.72, 1.02, h + 0.5 * (n - 0.5)) + 0.7 * smooth(0.035, 0.008, line) * smooth(0.2, 0.8, h) + smooth(0.16, 0.0, h) * (n > 0.52), 0, 1)
        return np.concatenate([mix(col, hexc("#eef7f8"), foam), (0.80 + 0.2 * foam)[..., None]], -1)
    # Slices from the foot to the crest: depth and forward bend grow.
    prof = [(0, 0, 22), (2.6, -0.4, 17), (5.2, -1.3, 13), (7.8, -2.9, 9.5), (10.4, -5.2, 7), (13.0, -8.2, 5.4)]
    for i, (y, z, d) in enumerate(prof):
        m.cube("body", (-W / 2, y, z), (W, 2.75, d), water, density=0.5, shade=False, faces=("north", "south", "up", "east", "west", "down") if i == len(prof) - 1 else ("north", "south", "up", "east", "west"), coarse={f: (0.42, 1.6) for f in ("north", "south", "up", "down")})
    foam = lambda p, c: (lambda n: np.concatenate([ramp(0.4 + n * 0.7, ["#a9cdd6", "#d5e8ec", "#f4fafb", "#ffffff"], 0), (np.where(n > 0.46, 0.92, 0))[..., None]], -1))(fbm(p / 5, 3, 77))
    m.bone("foam", (0, 14, -8), "body")
    m.cube("foam", (-W / 2, 14.4, -10.4), (W, 2.6, 5.2), foam, density=0.5, shade=False, coarse={f: (0.42, 2.0) for f in ("north", "south", "up", "down")})
    m.cube("foam", (-W / 2, 11.2, -10.2), (W, 3.2, 2.4), foam, density=0.5, shade=False, coarse={f: (0.42, 2.0) for f in ("north", "south", "up", "down")})
    return m


def fire_cloud():
    m = Model("fire_cloud", (128, 128), (10, 8, (0, 1.5, 0)), 0.6)
    m.bone("root", (0, 0, 0))

    def puff(seed):
        def paint(p, c):
            r = np.hypot(c["u"] - 0.5, c["v"] - 0.5) * 2
            n = fbm(np.stack([c["u"] * 4, c["v"] * 4, c["u"] * 0 + seed], -1), 4, seed)
            a = smooth(1.0, 0.45, r + 0.7 * (n - 0.5))
            heat = np.clip(1.15 - r * 0.9 + (0.5 - c["v"]) * -0.5 + (n - 0.5) * 1.3, 0, 1)
            return np.concatenate([ramp(heat, ["#1a1412", "#3b2a24", "#6e3018", "#c8500e", "#ff9d2e", "#ffe28a"], 0), (a * 0.94)[..., None]], -1)
        return paint
    rng = np.random.default_rng(2)
    for i in range(7):
        a = i * 2 * math.pi / 7
        b = m.bone(f"puff{i}", (math.cos(a) * 9 if i else 0, 12 + (i % 3) * 5, math.sin(a) * 9 if i else 0), "root")
        q = m.bones[b]["pivot"]
        for r in (0, 60, 120):
            m.box(b, q, (34 - i, 30, 0), puff(i * 3 + r // 60), rotation=(0, r + i * 13, 0), faces=("north", "south"), density=0.6 if i < 2 else 0.42, shade=False, share=("puff", i % 3, r) if i > 2 else None)
    return m


def mound():
    m = Model("mound", (64, 64), (4, 3, (0, 0.5, 0)), 1.0)
    m.bone("root", (0, 0, 0))
    soil = tone(["#2e2015", "#473220", "#61472e", "#7b5d3e", "#957350"], 0.45, 6, 9, 1.2)
    rng = np.random.default_rng(6)
    for i, (r, h) in enumerate(((22, 3), (16, 6), (10, 8.5))):
        b = m.bone(f"heap{i}", (0, 0, 0), "root")
        m.box(b, (0, h / 2 - 1, 0), (r, h, r * 0.9), soil, rotation=(0, i * 23, 0), density=0.8)
    b = m.bone("clods", (0, 0, 0), "root")
    for i in range(9):
        a, d = rng.uniform(0, 6.28), rng.uniform(6, 13)
        s = rng.uniform(1.8, 4.2)
        m.box(b, (math.cos(a) * d, max(1, 7 - d * 0.45), math.sin(a) * d), (s, s * 0.8, s), soil, rotation=tuple(rng.uniform(-50, 50, 3)))
    return m


def mask():
    """Gas mask on the head: rubber face, two round glasses, filter in front, straps."""
    m = Model("gas_mask", (64, 64), (2, 3, (0, 1.5, 0)), 1.6)
    m.bone("head", (0, 24, 0))
    rubber = tone(["#161a18", "#252b28", "#353d39", "#4a544f", "#66726c"], 0.6, 2, 8, 0.8, 0.45)
    metal = tone(["#3d3f3c", "#63665f", "#8d9087", "#b9bcb0"], 0.8, 3, 7, 0.9)
    glass = lambda p, c: ramp(0.25 + 0.8 * (1 - c["v"]) * (1 - abs(c["u"] - 0.35)), ["#0d2a2c", "#1b5357", "#3d9094", "#a8e4dc"], 6)
    m.box("head", (0, 26.6, -4.35), (8.4, 5.6, 1.1), rubber)
    m.box("head", (0, 25.0, -4.9), (5.0, 4.4, 1.6), rubber)
    m.box("head", (0, 24.6, -6.4), (3.0, 3.0, 2.2), metal)
    m.box("head", (0, 24.6, -7.7), (3.7, 3.7, 0.9), rubber)
    m.box("head", (0, 24.6, -8.25), (2.7, 2.7, 0.3), metal)
    for s in (1, -1):
        m.box("head", (s * 2.1, 28.4, -5.0), (3.0, 3.0, 0.9), metal)
        m.box("head", (s * 2.1, 28.4, -5.5), (2.2, 2.2, 0.3), glass)
        m.box("head", (s * 4.25, 28.2, 0), (0.35, 1.1, 8.2), rubber)
        m.box("head", (s * 4.2, 25.6, 0), (0.3, 0.9, 8.2), rubber)
        m.box("head", (s * 3.0, 24.4, -5.4), (1.7, 1.7, 1.2), metal, rotation=(0, s * 24, 0))
    m.box("head", (0, 28.2, 4.25), (8.6, 1.1, 0.35), rubber)
    m.box("head", (0, 32.2, 0), (1.1, 0.35, 8.6), rubber)
    return m
