"""Item icons, 64 x 64: every icon is built from its own shapes with light from the upper left, texture and outline."""
import math
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter
from noise import fbm, hexc, ramp

N = 192
K = N / 64


class Icon:
    def __init__(self, seed=1):
        self.rgb, self.a, self.seed = np.zeros((N, N, 3)), np.zeros((N, N)), seed
        y, x = np.mgrid[0:N, 0:N] / K
        self.p = np.stack([x, y, x * 0], -1)

    def _mask(self, f):
        im = Image.new("L", (N, N)); f(ImageDraw.Draw(im)); return np.asarray(im) > 127

    def poly(self, pts, c, **k): return self.put(self._mask(lambda d: d.polygon([(x * K, y * K) for x, y in pts], 255)), c, **k)
    def ell(self, x, y, rx, ry, c, **k): return self.put(self._mask(lambda d: d.ellipse([(x - rx) * K, (y - ry) * K, (x + rx) * K, (y + ry) * K], 255)), c, **k)
    def box(self, x, y, x2, y2, c, r=2, **k): return self.put(self._mask(lambda d: d.rounded_rectangle([x * K, y * K, x2 * K, y2 * K], r * K, 255)), c, **k)

    def line(self, pts, w, c, **k):
        def f(d):
            q = [(x * K, y * K) for x, y in pts]
            d.line(q, 255, int(w * K), joint="curve")
            for x, y in q: d.ellipse([x - w * K / 2, y - w * K / 2, x + w * K / 2, y + w * K / 2], 255)
        return self.put(self._mask(f), c, **k)

    def put(self, m, colors, round_=5.0, rough=0.35, freq=0.35, glow=False, alpha=1.0, edge=True, low=0.5):
        h = np.sqrt(np.clip(distance_transform_edt(m) / K / round_, 0, 1))
        h = gaussian_filter(h, 1.2)
        gy, gx = np.gradient(h * round_ * K * 0.55)
        light = np.clip(low + (-gx * 0.5 - gy * 0.75) * 0.8, 0, 1)
        t = light + rough * (fbm(self.p * freq, 3, self.seed) - 0.5) * 1.5 if not glow else 0.25 + 0.75 * h + rough * (fbm(self.p * freq, 3, self.seed) - 0.5)
        col = ramp(t, colors, 11)
        if edge and not glow:
            col = np.where((distance_transform_edt(m) < 0.9 * K)[..., None], col * 0.45, col)
        self.rgb = np.where(m[..., None], self.rgb * (1 - alpha) + col * alpha, self.rgb)
        self.a = np.where(m, np.maximum(self.a, alpha), self.a)
        self.seed += 1
        return self

    def done(self):
        a = np.concatenate([self.rgb * self.a[..., None], self.a[..., None]], -1).reshape(64, int(K), 64, int(K), 4).mean((1, 3))
        a[..., :3] /= np.maximum(a[..., 3:], 1e-6)
        a[..., 3] = np.where(a[..., 3] > 0.45, 1, 0)
        return a


GREY, STONE, EARTH, GRASS = ["#2b2d31", "#565a61", "#8b9098", "#c5cad0", "#f3f5f7"], ["#26241f", "#4b473f", "#777167", "#a69f92", "#d3ccbe"], ["#2a1a0f", "#4b3019", "#74502d", "#9c7343", "#c39a63"], ["#1c3a12", "#31641c", "#4f9130", "#7fc04c", "#b5e27a"]
WATER, FIRE, SAND, SNOW = ["#08222f", "#0f4a63", "#1f7f9f", "#59b9cf", "#c6eef4"], ["#7a1203", "#d23c08", "#ff8a16", "#ffcf47", "#fff6c4"], ["#6e4f26", "#a07a3f", "#cda968", "#e9d096", "#fbefc8"], ["#7892ab", "#a9bfd2", "#d2e0ea", "#f0f6fa", "#ffffff"]
RED, FLESH, IVORY, METAL, BLUE = ["#3b0508", "#7d1014", "#b9252a", "#e55a52", "#ffb0a0"], ["#5d2a30", "#975054", "#cb8780", "#eebfae", "#fff0e4"], ["#4b3015", "#8a6433", "#c9a566", "#ecd9a8", "#fffbe8"], ["#23272b", "#4e565d", "#87919a", "#c4ccd3", "#ffffff"], ["#0c1c4a", "#1c418f", "#3f7fd6", "#8cc4ff", "#eaf7ff"]
DARK, GREEN, WOOD = ["#0d0f13", "#1f242b", "#3a424d", "#5f6a78", "#939fae"], ["#0c3a1c", "#17753a", "#3dbb5f", "#97ee9e", "#eaffea"], ["#2b190c", "#54341b", "#80552f", "#ab7b49", "#d3a56f"]
wave = lambda y, a=2.2, n=3, x0=2, x1=62, ph=0: [(x, y + a * math.sin((x / 60) * n * 2 * math.pi + ph)) for x in np.linspace(x0, x1, 40)]
bolt = lambda x, y, s: [(x + a * s, y + b * s) for a, b in ((4, 0), (-6, 13), (0, 13), (-5, 26), (9, 9), (2, 9), (9, 0))]
flame = lambda x, y, s, lean=0: [(x + a * s + lean * -b * s * 0.02, y + b * s) for a, b in ((0, -26), (4, -17), (8, -20), (10, -9), (9, -1), (4, 4), (-4, 4), (-9, -1), (-10, -9), (-6, -15), (-4, -10))]


def draw(name):
    i = Icon(sum(map(ord, name)))
    if name == "tornado_item":
        for x, y, rx, ry in ((32, 10, 28, 8), (33, 19, 22, 6.5), (30, 27, 17, 5.5), (33, 35, 12, 4.8), (30, 42, 8.5, 4), (32, 49, 6, 3.4), (31, 55, 4.2, 3)): i.ell(x, y, rx, ry, GREY, round_=6)
        i.ell(20, 58, 8, 3.6, EARTH); i.ell(43, 58, 9, 3.4, EARTH); i.ell(31, 59.5, 11, 3.4, EARTH); i.box(48, 26, 53, 31, WOOD, 1); i.box(9, 36, 13, 40, STONE, 1)
    elif name == "earthquake_item":
        i.poly([(2, 24), (27, 20), (22, 32), (29, 40), (22, 60), (2, 56)], EARTH); i.poly([(34, 14), (62, 18), (62, 50), (33, 56), (39, 40), (31, 30)], EARTH)
        i.poly([(2, 18), (28, 14), (27, 21), (2, 26)], GRASS); i.poly([(35, 8), (62, 12), (62, 20), (33, 16)], GRASS)
        i.line([(30, 20), (26, 32), (33, 40), (26, 58)], 3.4, FIRE, glow=True); i.box(44, 32, 51, 38, STONE, 1); i.box(8, 38, 14, 44, STONE, 1)
    elif name == "tsunami_item":
        i.poly([(2, 62), (2, 40), (10, 24), (24, 9), (42, 5), (55, 13), (58, 25), (50, 21), (42, 23), (38, 32), (42, 44), (62, 52), (62, 62)], WATER, round_=9)
        for p in ([(6, 44), (14, 28), (27, 15), (42, 11)], [(12, 52), (20, 36), (31, 24)], [(22, 57), (28, 44), (33, 36)]): i.line(p, 1.6, ["#8fd8e6", "#c6eef4", "#ffffff"], edge=False)
        for x, y, r in ((55, 14, 5), (49, 9, 5), (59, 23, 4), (52, 23, 4), (41, 5.5, 4), (45, 25, 3.2)): i.ell(x, y, r, r, SNOW)
    elif name == "flash_flood_item":
        i.box(17, 24, 47, 48, WOOD, 1); i.poly([(10, 27), (32, 7), (54, 27)], RED); i.box(27, 30, 37, 40, ["#132733", "#29546b", "#7fc0d4"], 1)
        i.poly(wave(40) + [(62, 62), (2, 62)], WATER); i.poly(wave(49, 2, 3, ph=2) + [(62, 62), (2, 62)], ["#0b3040", "#17627c", "#36a0b8", "#8fd8e6"]); i.line(wave(40), 1.8, SNOW, edge=False); i.line(wave(49, 2, 3, ph=2), 1.5, SNOW, edge=False); i.box(6, 33, 20, 38, WOOD, 1)
    elif name == "volcano_item":
        for x, y, r in ((24, 12, 9), (38, 10, 10), (31, 6, 7), (47, 15, 6)): i.ell(x, y, r, r * .8, DARK)
        i.poly([(3, 61), (17, 38), (24, 21), (40, 21), (47, 38), (61, 61)], STONE); i.ell(32, 21.5, 8.5, 3.2, FIRE, glow=True)
        i.line([(30, 22), (28, 34), (33, 44), (29, 60)], 4.6, FIRE, glow=True); i.line([(36, 22), (40, 36), (47, 50)], 3.2, FIRE, glow=True); i.line([(27, 23), (20, 40), (15, 52)], 2.6, FIRE, glow=True)
        for x, y in ((18, 22), (48, 26), (52, 34)): i.ell(x, y, 2, 2, FIRE, glow=True)
    elif name == "meteor_item":
        i.poly([(62, 2), (44, 8), (26, 24), (14, 40), (24, 50), (40, 38), (56, 20)], FIRE, glow=True); i.poly([(50, 2), (30, 14), (12, 34), (18, 40), (36, 24)], ["#b83206", "#ff7a14", "#ffc23c"], glow=True)
        i.poly([(6, 40), (12, 31), (24, 30), (33, 38), (34, 50), (25, 60), (13, 60), (5, 52)], ["#17100e", "#3a2a24", "#63493c", "#94735e"]); i.line([(12, 38), (19, 45), (15, 53)], 2, FIRE, glow=True); i.line([(24, 36), (28, 46), (22, 55)], 2, FIRE, glow=True)
    elif name == "thunderstorm_item":
        i.poly(bolt(33, 32, 1.15), FIRE[2:], glow=True); i.poly(bolt(15, 34, .7), FIRE[2:], glow=True)
        for x, y, r in ((17, 24, 13), (45, 23, 14), (31, 15, 15), (31, 28, 14)): i.ell(x, y, r, r * .8, DARK, round_=9)
        for x in (24, 46, 53): i.line([(x, 42), (x - 3, 51)], 1.6, BLUE[2:], edge=False)
    elif name == "hurricane_item":
        i.ell(32, 32, 29, 29, BLUE)
        for a0 in (0, 120, 240):
            i.line([(32 + (6 + a * .072) * math.cos(math.radians(a + a0)), 32 + (6 + a * .072) * math.sin(math.radians(a + a0))) for a in range(0, 300, 12)], 7.5, SNOW, round_=4)
        i.ell(32, 32, 5.4, 5.4, ["#061a38", "#0f3a75", "#2f74bd"])
    elif name == "wildfire_item":
        i.box(27, 26, 36, 60, ["#0c0908", "#231a15", "#43322a"], 1); i.line([(31, 34), (18, 22)], 3, ["#0c0908", "#231a15", "#43322a"]); i.line([(33, 30), (46, 18)], 3, ["#0c0908", "#231a15", "#43322a"])
        for x, y, s in ((14, 56, .95), (49, 56, 1.0), (32, 57, 1.35)): i.poly(flame(x, y, s), FIRE[:4], glow=True); i.poly(flame(x, y + 1, s * .55), FIRE[2:], glow=True, edge=False)
        for x, y in ((8, 16), (24, 8), (54, 10), (42, 5)): i.ell(x, y, 1.4, 1.4, FIRE, glow=True)
    elif name == "blizzard_item":
        for a in range(0, 180, 60):
            c, s = math.cos(math.radians(a + 90)), math.sin(math.radians(a + 90)); i.line([(32 - 24 * c, 27 - 24 * s), (32 + 24 * c, 27 + 24 * s)], 3.6, SNOW)
        for a in range(0, 360, 60):
            for d, l in ((11, 6), (18, 5)):
                c, s = math.cos(math.radians(a + 90)), math.sin(math.radians(a + 90))
                for t in (50, -50): i.line([(32 + d * c, 27 + d * s), (32 + d * c + l * math.cos(math.radians(a + 90 + t)), 27 + d * s + l * math.sin(math.radians(a + 90 + t)))], 2.4, SNOW)
        i.poly(wave(54, 2.4, 1.5) + [(62, 63), (2, 63)], SNOW)
    elif name == "sandstorm_item":
        for x, y, r in ((12, 34, 11), (24, 21, 13), (41, 17, 14), (54, 31, 10), (33, 35, 14), (47, 40, 11), (18, 45, 10)): i.ell(x, y, r, r * .92, SAND, round_=8)
        i.poly([(2, 62), (2, 53), (20, 47), (38, 54), (62, 49), (62, 62)], ["#8a6128", "#c08d42", "#e3b86a", "#f8dfa0"]); i.line([(4, 13), (20, 8)], 1.8, SAND); i.line([(46, 6), (60, 11)], 1.8, SAND); i.box(28, 41, 32, 54, GRASS, 1.5); i.box(24, 44, 29, 47, GRASS, 1)
    elif name == "sinkhole_item":
        i.poly([(2, 30), (14, 13), (50, 13), (62, 30), (62, 40), (50, 58), (14, 58), (2, 40)], GRASS); i.ell(32, 35, 24, 17, EARTH); i.ell(32, 37, 20, 13.5, ["#3b2413", "#6b4626", "#916539"]); i.ell(32, 39, 16, 10, STONE); i.ell(32, 41, 12, 7, ["#020202", "#0c0a09", "#1f1a17"])
        for a in (20, 100, 170, 250, 320): i.line([(32 + 24 * math.cos(math.radians(a)), 35 + 17 * math.sin(math.radians(a))), (32 + 30 * math.cos(math.radians(a + 6)), 35 + 22 * math.sin(math.radians(a + 6)))], 1.6, EARTH[:2], edge=False)
    elif name == "control_book":
        i.box(10, 6, 54, 58, ["#1a0c10", "#48161e", "#7c2530", "#ad404a"], 3); i.box(14, 52, 53, 57, IVORY, 1); i.box(10, 6, 17, 58, ["#14080b", "#360f16", "#5d1b25"], 2)
        for x, y in ((49, 10), (49, 48), (21, 10), (21, 48)): i.ell(x, y, 2.4, 2.4, IVORY)
        for y, r in ((18, 11), (24, 8.5), (30, 6), (36, 4), (42, 2.4)): i.ell(35 + (y % 4) * .6 - 1, y, r, 2.8, IVORY)
    elif name == "calm_stone":
        i.ell(32, 36, 27, 21, GREY, round_=14); i.line([(22, 36), (26, 30), (32, 28), (39, 31), (41, 38), (36, 44), (30, 42), (30, 37), (34, 36)], 3.4, ["#1b88b8", "#4fe0ff", "#e8fdff"], glow=True)
        for a in (200, 250, 300, 340): i.line([(32 + 30 * math.cos(math.radians(a)), 33 + 24 * math.sin(math.radians(a))), (32 + 35 * math.cos(math.radians(a)), 33 + 29 * math.sin(math.radians(a)))], 1.8, ["#4fe0ff", "#e8fdff"], glow=True)
    elif name == "restore_land":
        i.poly([(32, 20), (54, 31), (32, 42), (10, 31)], GRASS); i.poly([(10, 31), (32, 42), (32, 61), (10, 49)], EARTH); i.poly([(54, 31), (32, 42), (32, 61), (54, 49)], EARTH[:4])
        i.line([(32 + 20 * math.cos(math.radians(a)), 19 + 14 * math.sin(math.radians(a))) for a in range(160, 385, 12)], 4, GREEN); i.poly([(45, 21), (61, 20), (54, 32)], GREEN); i.line([(32, 30), (32, 18)], 2.2, WOOD); i.ell(32, 14, 7, 6, GRASS)
    elif name == "weather_radio":
        i.line([(46, 20), (56, 2)], 2, METAL); i.box(8, 18, 56, 58, ["#3a1207", "#8a3512", "#cc5f22", "#f29a4e"], 4); i.ell(23, 40, 11, 11, DARK)
        for r in (8, 5.4, 2.8): i.ell(23, 40, r, r, METAL[:4], round_=2)
        i.box(38, 24, 52, 32, ["#08351f", "#1c8a4c", "#7bf0a0"], 1, glow=True)
        for x, y in ((41, 40), (49, 40), (41, 49), (49, 49)): i.ell(x, y, 3, 3, IVORY)
    elif name == "gas_mask":
        i.poly([(12, 10), (32, 4), (52, 10), (57, 28), (50, 44), (40, 52), (24, 52), (14, 44), (7, 28)], DARK, round_=9)
        for x in (21, 43): i.ell(x, 24, 9.4, 9.4, METAL).ell(x, 24, 7, 7, ["#0c3336", "#1f7378", "#69c7c6", "#e0fffb"])
        i.ell(32, 46, 11, 11, METAL); i.ell(32, 46, 8, 8, DARK); [i.line([(26 + 3 * k, 41), (26 + 3 * k, 51)], 1.2, METAL, edge=False) for k in range(5)]
        i.ell(15, 47, 6, 6, METAL); i.ell(49, 47, 6, 6, METAL)
    elif name == "disaster_core":
        i.ell(32, 32, 26, 26, ["#160a2c", "#3a1a63", "#6a31a0", "#b06ae0"], round_=16); i.ell(32, 32, 15, 15, ["#c63b0a", "#ff9a20", "#ffe77a", "#ffffff"], glow=True)
        for a in range(0, 360, 60): i.line([(32 + 13 * math.cos(math.radians(a)), 32 + 13 * math.sin(math.radians(a))), (32 + 20 * math.cos(math.radians(a + 16)), 32 + 20 * math.sin(math.radians(a + 16))), (32 + 26 * math.cos(math.radians(a + 6)), 32 + 26 * math.sin(math.radians(a + 6)))], 2.2, FIRE, glow=True)
        for a in range(45, 405, 90): i.poly([(32 + 31 * math.cos(math.radians(a)), 32 + 31 * math.sin(math.radians(a))), (32 + 22 * math.cos(math.radians(a + 14)), 32 + 22 * math.sin(math.radians(a + 14))), (32 + 22 * math.cos(math.radians(a - 14)), 32 + 22 * math.sin(math.radians(a - 14)))], METAL)
    elif name == "tweezers":
        i.poly([(50, 4), (60, 12), (38, 34), (10, 58), (6, 58), (30, 30)], METAL); i.poly([(56, 6), (60, 14), (46, 38), (16, 60), (11, 60), (40, 34)], METAL[1:]); [i.line([(38 + 2 * k, 24 - 2 * k), (43 + 2 * k, 29 - 2 * k)], 1, DARK, edge=False) for k in range(4)]
        i.line([(8, 56), (4, 50), (8, 46), (5, 41)], 3, FLESH)
    elif name == "bitter_tea":
        for x in (24, 34, 44): i.line([(x, 20), (x + 3, 14), (x - 2, 9), (x + 1, 3)], 2.2, GREY[2:], alpha=.8)
        i.line([(50, 32), (59, 33), (59, 44), (47, 47)], 4, IVORY); i.poly([(10, 26), (52, 26), (48, 50), (41, 57), (21, 57), (14, 50)], ["#5f6f74", "#9db0b4", "#d5e2e2", "#f7fdfc"]); i.ell(31, 26, 21, 6, ["#7f9397", "#cddadb", "#ffffff"]); i.ell(31, 26.6, 17.5, 4.4, ["#1b2a08", "#3d5a12", "#6f8f24", "#a8bf4c"]); i.poly([(26, 25), (36, 22), (40, 26), (32, 28)], GRASS)
    elif name == "worm_pills":
        i.box(16, 18, 48, 60, ["#7a3a06", "#c86a12", "#f2a038", "#ffd58a"], 4); i.box(14, 6, 50, 19, SNOW, 2); [i.line([(18 + 4 * k, 8), (18 + 4 * k, 17)], 1, GREY, edge=False) for k in range(8)]
        i.box(17, 30, 47, 50, IVORY[2:], 1); i.line([(23, 44), (27, 36), (33, 43), (38, 35), (42, 40)], 2.6, FLESH); i.line([(22, 34), (43, 47)], 2.4, RED)
        i.ell(10, 57, 6, 4.4, RED); i.ell(54, 57, 6, 4.4, BLUE)
    elif name == "surgery_kit":
        i.line([(22, 16), (22, 8), (42, 8), (42, 16)], 4, METAL); i.box(4, 15, 60, 57, RED, 4); i.box(4, 33, 60, 37, RED[:3], 0); i.box(27, 22, 37, 50, SNOW, 1); i.box(18, 31, 46, 41, SNOW, 1); i.box(27.6, 31, 36.4, 41, SNOW, 0, edge=False)
        i.poly([(44, 60), (62, 40), (63, 46), (50, 61)], METAL); i.box(8, 18, 13, 22, METAL, 1); i.box(51, 18, 56, 22, METAL, 1)
    elif name == "serum":
        i.line([(4, 60), (17, 47)], 2, METAL); i.poly([(14, 44), (20, 50), (47, 23), (41, 17)], ["#8fb4bd", "#cfe6ea", "#ffffff"]); i.poly([(16.5, 44), (20, 47.5), (38, 29.5), (34.5, 26)], GREEN, glow=True); i.line([(44, 20), (54, 10)], 3, METAL); i.line([(49, 5), (59, 15)], 4, METAL); i.line([(38, 14), (50, 26)], 3.6, METAL)
        [i.line([(22 + 5 * k, 38 - 5 * k), (25 + 5 * k, 41 - 5 * k)], 1, DARK, edge=False) for k in range(4)]; i.ell(5, 61, 1.8, 1.8, GREEN, glow=True)
    elif name == "blood_test":
        i.box(30, 14, 58, 60, IVORY[2:], 1); [i.line([(34, y), (54, y)], 1.4, GREY[1:3], edge=False) for y in (22, 28, 34)]; i.line([(35, 48), (41, 42), (46, 50), (53, 40)], 2, RED)
        i.box(8, 6, 26, 58, ["#8fb4bd", "#cfe6ea", "#ffffff"], 8); i.box(11, 28, 23, 55, RED, 5); i.box(6, 3, 28, 11, BLUE, 2); i.line([(13, 14), (13, 50)], 1.6, SNOW, edge=False)
    elif name in ("infected_meat", "seared_meat"):
        c = RED if name[0] == "i" else ["#1f0d06", "#4a2210", "#7d3f1e", "#ab6636"]
        i.poly([(6, 34), (12, 18), (28, 9), (46, 12), (58, 26), (56, 44), (42, 55), (22, 54), (9, 46)], IVORY[1:] if name[0] == "i" else WOOD); i.poly([(11, 34), (16, 21), (29, 14), (44, 17), (53, 28), (51, 42), (40, 50), (24, 49), (13, 43)], c); i.ell(38, 26, 6, 5, IVORY[1:])
        if name[0] == "i":
            i.line([(20, 40), (25, 33), (31, 38), (37, 33), (43, 38), (47, 32)], 4.4, FLESH); i.line([(17, 28), (22, 24), (26, 28)], 3, FLESH); i.ell(47, 32, 2.6, 2.6, ["#1a0408", "#5a1018"]); [i.ell(x, y, 1.8, 1.8, ["#4a5a12", "#8fa028"]) for x, y in ((18, 46), (30, 22), (50, 40))]
        else: [i.line([(14 + 9 * k, 44 - 2 * k), (24 + 9 * k, 20 + k)], 2.6, ["#0c0503", "#221009"], edge=False) for k in range(4)]
    elif name == "worm_gland":
        i.line([(30, 14), (24, 6), (30, 2)], 5, FLESH); i.line([(38, 14), (46, 7)], 4, FLESH); i.poly([(20, 16), (34, 11), (50, 18), (57, 34), (50, 52), (34, 60), (17, 54), (8, 38)], ["#3a0c2c", "#7a2358", "#b8488a", "#eb8fc0", "#ffd9ee"], round_=14)
        [i.line(p, 1.6, RED, edge=False) for p in ([(18, 24), (28, 32), (24, 46)], [(44, 20), (38, 32), (46, 46)], [(28, 32), (38, 32)])]; i.ell(30, 41, 7, 7, GREEN, glow=True)
    elif name == "worm_teeth":
        for x, s, l in ((14, 1.0, 0), (32, 1.25, 4), (50, .95, 1)): i.poly([(x - 7 * s, 14 - l), (x + 7 * s, 14 - l), (x + 8 * s, 28), (x + 3 * s, 44 * s + 4), (x - 8 * s, 58 * min(1, s) + 1), (x - 3 * s, 42), (x - 7 * s, 28)], IVORY, round_=6); i.ell(x, 13 - l, 8 * s, 4.6, RED)
    elif name == "larva_egg":
        i.poly([(20, 60), (10, 46), (12, 26), (22, 10), (32, 4), (42, 10), (52, 26), (54, 46), (44, 60)], FLESH, round_=15); i.line([(20, 46), (24, 36), (34, 34), (42, 40), (40, 49), (31, 50)], 7, IVORY[1:]); [i.line([(x, y), (x + 1, y + 5)], 1.4, RED[:3], edge=False) for x, y in ((24, 35), (30, 32), (37, 34), (41, 41))]; i.ell(20, 46, 3.4, 3.4, ["#1a0408", "#7d1014"])
    else:  # adult_worm_egg: the open mouth
        i.poly([(20, 61), (8, 46), (10, 26), (20, 10), (32, 3), (44, 10), (54, 26), (56, 46), (44, 61)], ["#4a2f33", "#8a5a54", "#c18f80", "#edc9b4"], round_=15); i.ell(32, 35, 18, 18, RED); i.ell(32, 35, 13, 13, ["#120204", "#3a0a0e", "#66161a"])
        for r, l, n in ((17, 8, 12), (11, 6, 9)):
            for k in range(n):
                a = 2 * math.pi * k / n; d = 0.16; i.poly([(32 + r * math.cos(a - d), 35 + r * math.sin(a - d)), (32 + r * math.cos(a + d), 35 + r * math.sin(a + d)), (32 + (r - l) * math.cos(a), 35 + (r - l) * math.sin(a))], IVORY, round_=2)
    return i.done()
