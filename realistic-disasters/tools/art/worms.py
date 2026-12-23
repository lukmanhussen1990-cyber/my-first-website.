"""The Hollow Worm: larva and adult. Models, skins (hungry and fed) and all animations."""
import math
import numpy as np
from model import Model
from noise import cells, fbm, hexc, mix, ramp, smooth, value
from rig import Spine, euler, film, frame

SKIN = ["#74404a", "#9f5f5e", "#c78877", "#e0a894", "#efc2ae", "#f8d7c5", "#fde7d8", "#fff7ee"]
CHITIN = ["#120807", "#2a1510", "#4a2a18", "#7a4e2a", "#b08548", "#d9b87c"]
FLESH = ["#16040a", "#3a0c14", "#651a22", "#8f3038", "#b5555a", "#d38a86"]
TOOTH = ["#3a2412", "#6e4a24", "#a8844e", "#d3b888", "#eee0bd", "#fbf6e4"]
GUT = ["#1a0810", "#30101c", "#4c1c2a", "#6e3040"]
GUT_FED = ["#4a0406", "#8c0d0d", "#c42018", "#f0502c"]


def spin(c, angle, center):
    """Turns a point around the long axis; angle 0 = top, growing towards +x."""
    a = math.radians(angle)
    x, y = c[0] - center[0], c[1] - center[1]
    return (center[0] + x * math.cos(a) + y * math.sin(a), center[1] - x * math.sin(a) + y * math.cos(a), c[2])


class Worm:
    def __init__(self, name, tex, length, z0, segs, start, width, flat, density, bounds, seed, detail, claw=None, fang=None, feeler=None):
        self.L, self.z0, self.n, self.start, self.flat, self.seed, self.k = length, z0, segs, start, flat, seed, detail
        self.ws = np.array(width, float)
        self.m = Model(name, tex, bounds, density)
        self.d = (length - start) / segs
        self.parts = {}
        self.fed = False
        # (length, thickness, tone) of the pieces of claws, teeth and feelers.
        self.claw = claw or ((0.9, 0.8, 0.16), (1.0, 0.55, 0.42), (0.8, 0.32, 0.8))
        self.fang = fang or ((0.95, 0.72, 0.18), (0.95, 0.52, 0.52), (0.85, 0.30, 0.92))
        self.feeler = feeler or ((0.42, 0.30), (0.38, 0.22), (0.34, 0.14))

    # ------------------------------------------------------------ shape
    def W(self, s): return np.interp(s, self.ws[:, 0], self.ws[:, 1])
    def H(self, s): return self.W(s) * self.flat
    def Y(self, s): return self.H(s) / 2 + 0.02 * self.L / 8
    def center(self, s): return np.array([0.0, float(self.Y(s)), self.z0 + s])

    # ------------------------------------------------------------ skin
    def skin(self, p, ctx):
        k, w3 = self.k, ctx["w"]
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        s = z - self.z0
        w, h, yc = self.W(s), self.H(s), self.Y(s)
        dx, dy = x / (w / 2), (y - yc) / (h / 2)
        ang = np.abs(np.arctan2(dx, dy))  # 0 = back, pi = belly
        q = p / k
        n1, n2 = fbm(q * 0.16, 4, self.seed), fbm(q * 0.55, 3, self.seed + 5)
        f = ((s - self.start) % self.d) / self.d
        tone = 0.60 + 0.06 * np.cos(ang) + 0.09 * abs(ctx["n"][0]) + 0.60 * (n1 - 0.5) + 0.36 * (n2 - 0.5)
        # Fine rings in every segment, dark in the fold and light on the crest.
        for at in (0.42, 0.72):
            tone = tone - 0.17 * np.exp(-((f - at) / 0.055) ** 2) + 0.09 * np.exp(-((f - at - 0.12) / 0.07) ** 2)
        tone = tone - 0.16 * np.exp(-(np.minimum(f - 0.18, 9) / 0.08) ** 2)
        # Old scars and pale patches.
        d1, edge, idn = cells(q * 0.12, self.seed + 30)
        tone = tone + 0.10 * (idn - 0.5)
        col = ramp(tone, SKIN, 15)
        col = mix(col, hexc("#a8987e"), 0.20 * smooth(0.52, 0.72, fbm(q * 0.1, 3, self.seed + 60)))  # greyish, slimy patches
        # Veins.
        v = np.abs(fbm(q * 0.13, 4, self.seed + 80) - 0.5)
        col = mix(col, hexc("#93434f"), 0.42 * smooth(0.022, 0.006, v))
        # The gut winds through the body and shines through the skin.
        gx, gy = 0.17 * w * np.sin(s / k * 0.75 + self.seed), yc + h * (0.09 * np.cos(s / k * 0.62) - 0.07)
        up = np.abs(ctx["n"][1]) > 0.7
        side = np.abs(x - gx) if up else np.abs(y - gy)
        r = 0.30 * w if up else 0.24 * h
        g = smooth(1.15, 0.35, side / r + 0.9 * (n2 - 0.5)) * (0.86 if up else 0.92)
        g = g * (0.72 + 0.28 * np.cos(f * 2 * np.pi)) * smooth(0, self.start + self.d, s) * smooth(self.L, self.L * 0.86, s)
        gut = ramp(0.25 + 0.9 * fbm(q * 0.6, 3, self.seed + 90), GUT_FED if self.fed else GUT)
        col = mix(col, gut, g * (0.88 if self.fed else 0.78))
        # Breathing holes on both sides.
        if abs(ctx["n"][0]) > 0.7:
            e = np.hypot((f - 0.60) * self.d, (y - yc - 0.17 * h)) / (0.036 * w + 0.12 * k)
            col = mix(col, hexc("#f3dcc6"), 0.75 * smooth(1.75, 1.25, e))
            col = mix(col, hexc("#1c0b0e"), smooth(1.1, 0.85, e))
        # Wet shine: short bright strokes on the shoulders.
        sh = fbm(np.stack([x / k * 0.9, y / k * 0.9, s / k * 0.28], -1), 3, self.seed + 120)
        shine = np.exp(-((ang - 0.75) / 0.55) ** 2) * smooth(0.50, 0.60, sh)
        col = mix(col, hexc("#fffdf8"), 0.60 * (shine > 0.5) + 0.22 * (shine > 0.2))
        a = 1 - g * (0.62 if self.fed else 0.24)
        return np.concatenate([col, a[..., None]], -1)

    def inner(self, p, ctx):
        """Faces between two segments, seen only when the body bends."""
        q = p / self.k
        r = np.hypot(p[..., 0] / (self.W(p[..., 2] - self.z0) / 2), (p[..., 1] - self.Y(p[..., 2] - self.z0)) / (self.H(p[..., 2] - self.z0) / 2))
        rim = ramp(0.22 + 0.45 * fbm(q * 0.5, 3, self.seed + 7), SKIN, 11)
        return mix(ramp(0.35 + 0.5 * fbm(q * 0.5, 3, self.seed + 7), FLESH, 9), rim, smooth(0.45, 0.7, r))

    def body(self, p, ctx):
        if ctx["cube"].bone == f"seg{self.n - 1}" and ctx["face"] == "south":
            return self.skin(p, ctx)
        return self.inner(p, ctx) if ctx["face"] in ("north", "south") else self.skin(p, ctx)

    def crest(self, p, ctx):
        """The raised rings: lighter, worn at the top."""
        c = self.inner(p, ctx) if ctx["face"] in ("north", "south") else self.skin(p, ctx)
        if c.shape[-1] == 4:
            q = p / self.k
            c[..., :3] = mix(c[..., :3], hexc("#f7e6d4"), 0.20 + 0.25 * smooth(0.5, 0.7, fbm(q * 0.8, 2, self.seed + 44)))
        else:
            c = mix(c, hexc("#d9b3a3"), 0.4)
        return c

    def chitin(self, p, ctx, tip=0.5, base=(0, 0, 0)):
        c, u, v = ctx["cube"], ctx["u"], ctx["v"]
        t = np.clip(tip + 0.35 * (value(p / self.k * 1.7, self.seed + 3) - 0.5) + 0.22 * (0.5 - v), 0, 1)
        return ramp(t, CHITIN, 8)

    def tooth(self, p, ctx, t0=0.4):
        v = ctx["v"]
        t = np.clip(t0 + 0.25 * (value(p / self.k * 1.9, self.seed + 21) - 0.5) + 0.2 * (0.5 - np.abs(ctx["u"] - 0.4)), 0, 1)
        return ramp(t, TOOTH, 9)

    def gum(self, p, ctx, depth=0.5):
        q = ctx["w"] / self.k
        t = depth + 0.5 * (fbm(q * 0.7, 3, self.seed + 13) - 0.5) + 0.12 * ctx["n"][1]
        col = ramp(t, FLESH, 11)
        wet = fbm(q * 1.4, 2, self.seed + 17)
        col = mix(col, hexc("#ffd9cf"), 0.5 * (wet > 0.70))
        return np.concatenate([col, np.full(col.shape[:-1] + (1,), 0.86)], -1)

    def throat(self, p, ctx):
        c = self.center(0)
        r = np.hypot(p[..., 0] - c[0], p[..., 1] - c[1]) / (0.2 * self.W(0))
        q = p / self.k
        t = 0.06 + 0.42 * r + 0.25 * (fbm(q * 0.8, 3, 5) - 0.5)
        col = ramp(t, ["#050102", "#1c0407", "#4a0b10", "#7c1c1e", "#a53a34"], 9)
        return np.concatenate([col, np.full(col.shape[:-1] + (1,), 0.6)], -1)

    def lip(self, p, ctx):
        """Outside like the skin, inside wet and red."""
        c = self.center(0)
        w3, n = ctx["w"], ctx["n"]
        rad = w3 - np.array([c[0], c[1], 0])
        rad[..., 2] = 0
        out = (rad @ np.array([n[0], n[1], 0])) / (np.linalg.norm(rad, axis=-1) + 1e-6)
        q = w3 / self.k
        n1 = fbm(q * 0.5, 3, self.seed + 31)
        pale = ramp(0.60 + 0.6 * (n1 - 0.5) + 0.12 * n[1], SKIN, 13)
        red = ramp(0.66 + 0.6 * (n1 - 0.5), FLESH, 11)
        k = np.clip(0.5 - out * 0.9, 0, 1)
        if ctx["face"] == "north":
            k = np.clip((0.62 * self.W(0) - np.linalg.norm(rad, axis=-1)) / (0.16 * self.W(0)) + 0.1, 0, 1)
        col = mix(pale, red, k)
        # Radial folds.
        a = np.degrees(np.arctan2(w3[..., 0] - c[0], w3[..., 1] - c[1]))
        col = col * (1 - 0.20 * (np.cos(np.radians(a * 24)) > 0.55))[..., None]
        col = mix(col, hexc("#fff4ea"), 0.55 * (fbm(q * np.array([1.3, 1.3, 0.6]), 2, self.seed + 33) > 0.70))
        return np.concatenate([col, np.ones(col.shape[:-1] + (1,))], -1)

    # ------------------------------------------------------------ parts
    def segment(self, i, parent, hooks):
        m, d, s = self.m, self.d, self.start + (i + 0.5) * self.d
        b = m.bone(f"seg{i}", self.center(s), parent)
        self.parts[b] = s
        w, h, c = float(self.W(s)), float(self.H(s)), self.center(s)
        low, rim = {"north": (0.13, 0.13), "south": (0.13, 0.13)}, {"north": (0.24, 0.24), "south": (0.24, 0.24)}
        k = self.k
        A, C, B = {**low, "up": (0.4, 1), "down": (0.4, 1)}, {**low, "up": (0.55, 1), "down": (0.45, 1), "east": (1, 0.6), "west": (1, 0.6)}, {**low, "east": (1, 0.35), "west": (1, 0.35)}
        over = 0.16 * k
        m.box(b, c, (w, h * 0.56, d + over), self.body, coarse=A)
        m.box(b, c, (w * 0.86, h * 0.83, d + over * 0.8), self.body, coarse=C)
        m.box(b, c, (w * 0.64, h, d + over * 0.6), self.body, coarse=B)
        A, C, B = ({**q, **rim} for q in (A, C, B))
        # The ring over the joint to the segment in front.
        e, t, z = 0.27 * k, 0.40 * d, c[2] - d / 2
        cz = (0, c[1], z)
        m.box(b, cz, (w + 2 * e, h * 0.56 + e, t), self.crest, coarse=A)
        m.box(b, cz, (w * 0.86 + 2 * e, h * 0.83 + e, t + 0.05 * k), self.crest, coarse=C)
        m.box(b, cz, (w * 0.64 + 1.6 * e, h + 2 * e, t + 0.1 * k), self.crest, coarse=B)
        for a, size in hooks:
            for sgn in (1, -1):
                self.hook(b, s, a * sgn, size * k)
        return b

    def hook(self, bone, s, angle, size):
        """A small claw that points backwards."""
        c, a = self.center(s), math.radians(angle)
        w, h = float(self.W(s)), float(self.H(s))
        # Where the stepped body ends in this direction.
        dx, dy = math.sin(a), math.cos(a)
        r = min((v for v in (min(w / 2 / (abs(dx) + 1e-6), h * 0.28 / (abs(dy) + 1e-6)), min(w * 0.43 / (abs(dx) + 1e-6), h * 0.415 / (abs(dy) + 1e-6)), min(w * 0.32 / (abs(dx) + 1e-6), h / 2 / (abs(dy) + 1e-6)))), key=lambda v: -v)
        at, tilt, z = r - 0.15 * size, 25, c[2] - self.d * 0.08
        for part, (l, t, tone) in enumerate(self.claw):
            l, t = l * size, t * size
            y0, z0 = at + l / 2 * math.cos(math.radians(tilt)), z + l / 2 * math.sin(math.radians(tilt))
            p = spin((c[0], c[1] + y0, z0), angle, c)
            self.m.box(bone, p, (t, l, t), (lambda tone: lambda q, ctx: self.chitin(q, ctx, tone))(tone), rotation=self.tilt(tilt, angle), density=self.m.density * 0.9, coarse={"down": (0.5, 0.5)} if part else None, share=("hook", part, round(size, 2), int(s / self.d) % 3))
            at += l * math.cos(math.radians(tilt)) * 0.88
            z += l * math.sin(math.radians(tilt)) * 0.88
            tilt += 28

    @staticmethod
    def tilt(t, angle):
        """Leans a part (that points upwards) back by t degrees and turns it around the long axis."""
        return (t, 0, angle)

    def mouth(self, bone, rings, lips, palps):
        m, k, c = self.m, self.k, self.center(0)
        w0 = float(self.W(0))
        z = self.z0
        m.bone("lips", (0, c[1], z + 0.05 * w0), bone)
        n, r, wide, thick, deep = lips
        for i in range(n):
            a = 360 / n * i
            odd = (i % 2) * 0.035 * w0
            p = spin((0, c[1] + r, z + deep / 2 + odd), a, c)
            m.box("lips", p, (wide, thick, deep), self.lip, rotation=(-14, 0, a), coarse={"south": (0.4, 0.4)})
        for j, (cnt, r, wide, thick, deep, zz, tooth, lean, tone) in enumerate(rings):
            b = m.bone(f"ring{j + 1}", (0, c[1], z + zz), bone)
            for i in range(cnt):
                a = 360 / cnt * i + j * 11
                odd = (i % 2) * 0.018 * w0
                p = spin((0, c[1] + r, z + zz + deep / 2 + odd), a, c)
                m.box(b, p, (wide, thick, deep), (lambda t: lambda q, ctx: self.gum(q, ctx, t))(tone), rotation=(0, 0, a), coarse={"south": (0.35, 0.35), "up": (0.35, 0.35)})
                # The tooth: three pieces that bend inwards.
                at, dz, tl = r - thick / 2 + 0.1 * tooth, z + zz + 0.12 * tooth, lean
                for l, t, tn in self.fang:
                    l, t = l * tooth, t * tooth
                    y0 = at - l / 2 * math.cos(math.radians(tl))
                    z0 = dz - l / 2 * math.sin(math.radians(tl))
                    p = spin((0, c[1] + y0, z0), a, c)
                    m.box(b, p, (t, l, t), (lambda tn: lambda q, ctx: self.tooth(q, ctx, tn))(tn), rotation=(tl, 0, a), coarse={"up": (0.5, 0.5)}, share=("tooth", j, tn, i % 3))
                    at -= l * math.cos(math.radians(tl)) * 0.86
                    dz -= l * math.sin(math.radians(tl)) * 0.86
                    tl -= 24
        # Throat.
        zz = rings[-1][5] + rings[-1][4] * 0.8
        s = 2 * (rings[-1][1] + rings[-1][3])
        m.box(bone, (0, c[1], z + zz + 0.03 * w0), (s, s, 0.06 * w0), self.throat, faces=("north", "south", "up", "down", "east", "west"), coarse={"south": (0.2, 0.2)})
        # Neck behind the lips, so that no gap opens when the head turns.
        for w, h, e in ((0.93, 0.52, 0), (0.80, 0.77, 0.1), (0.59, 0.93, 0.2)):
            s0, s1 = lips[4] * 0.7, self.start + self.d * 0.55
            w1, h1 = float(self.W(self.start)), float(self.H(self.start))
            m.box(bone, (0, float(self.Y(self.start)), z + (s0 + s1) / 2), (w1 * w, h1 * h, s1 - s0 - e), self.body, coarse={"north": (0.13, 0.13), "south": (0.13, 0.13)})
        # Feelers around the mouth.
        for i, (a, l) in enumerate(palps):
            b = m.bone(f"palp{i}", spin((0, c[1] + lips[1] + lips[3] * 0.3, z + lips[4] * 0.45), a, c), bone)
            at, dz, tl = lips[1] + lips[3] * 0.25, z + lips[4] * 0.45, -38
            for q, (f, t) in enumerate(self.feeler):
                ll, t = f * l, t * l * 0.72
                y0, z0 = at + ll / 2 * math.cos(math.radians(tl)), dz + ll / 2 * math.sin(math.radians(tl))
                p = spin((0, c[1] + y0, z0), a, c)
                m.box(b, p, (t, ll, t), (lambda q: lambda pp, ctx: self.palp(pp, ctx, q))(q), rotation=(tl, 0, a))
                at += ll * math.cos(math.radians(tl)) * 0.9
                dz += ll * math.sin(math.radians(tl)) * 0.9
                tl -= 22

    def palp(self, p, ctx, part):
        t = 0.62 - 0.16 * part + 0.5 * (value(p / self.k * 1.3, self.seed + 71) - 0.5) + 0.15 * (0.5 - ctx["v"])
        col = ramp(t, SKIN, 11)
        return mix(col, hexc("#a8424a"), 0.25 + 0.25 * part)


# ------------------------------------------------------------------ the adult
def adult():
    k = 2.0
    o = Worm("adult_worm", (256, 256), 80, -34, 18, 7,
             ((-6, 18.6), (0, 18.6), (6, 17.4), (12, 16.6), (20, 18.6), (30, 21.8), (38, 22.6), (48, 20.6), (58, 16.4), (66, 12), (73, 7.6), (80, 4.2), (90, 3)),
             0.90, 1.66, (9, 7, (0, 2, 0)), 11, k)
    m = o.m
    m.bone("root", (0, 0, 0))
    # Three joints for turning the raised head towards somebody (their places belong to the resting pose).
    m.bone("neck1", (0, 0, -2), "root")
    m.bone("neck2", (0, 0, -8), "neck1")
    m.bone("neck3", (0, 0, -13), "neck2")
    m.bone("head", o.center(3.5), "neck3")
    o.parts["head"] = 3.5
    o.mouth("head",
            rings=((10, 7.5, 5.2, 2.8, 3.0, 1.2, 3.0, 52, 0.62), (8, 5.3, 4.6, 2.4, 2.8, 2.9, 2.2, 46, 0.50), (6, 3.3, 3.9, 2.0, 2.6, 4.4, 1.6, 40, 0.38)),
            lips=(12, 8.6, 5.3, 3.2, 5.6), palps=((20, 7), (75, 6), (130, 5), (-20, 7), (-75, 6), (-130, 5)))
    for i in range(o.n):
        parent = "neck3" if i < 2 else "neck2" if i < 4 else "neck1" if i < 6 else "root"
        big = 1.0 if i < 14 else 0.7
        o.segment(i, parent, ((112, 0.95 * big), (148, 0.7 * big)) + (((38, 0.62),) if 1 <= i < 15 and i % 2 else ()))
    # The tail ends in two hooks.
    o.hook("seg17", 79, 90, 1.5 * k)
    o.hook("seg17", 79, -90, 1.5 * k)
    o.spine = Spine(o.L, o.parts, o.center)
    return o


# ------------------------------------------------------------------ the larva
def larva():
    k = 0.42
    o = Worm("larva", (128, 128), 15, -7, 12, 1.7,
             ((-2, 3.7), (0, 3.7), (1.2, 3.3), (2.4, 3.7), (4, 4.7), (6.5, 5.7), (9, 5.6), (11.5, 4.5), (13.4, 3.0), (15, 1.7), (17, 1.4)),
             0.84, 3.6, (2.5, 2, (0, 0.5, 0)), 23, k,
             claw=((1.0, 0.8, 0.10), (1.1, 0.42, 0.5)), fang=((1.0, 0.72, 0.25), (1.1, 0.40, 0.85)), feeler=((0.55, 0.30), (0.5, 0.18)))
    m = o.m
    m.bone("root", (0, 0, 0))
    m.bone("neck1", (0, 0, -2.6), "root")
    m.bone("neck2", (0, 0, -4.4), "neck1")
    m.bone("head", o.center(0.9), "neck2")
    o.parts["head"] = 0.9
    o.mouth("head",
            rings=((8, 1.42, 1.25, 0.6, 0.62, 0.22, 0.72, 52, 0.62), (6, 0.98, 1.15, 0.5, 0.58, 0.55, 0.52, 46, 0.50), (5, 0.58, 1.0, 0.42, 0.5, 0.9, 0.36, 40, 0.38)),
            lips=(8, 1.66, 1.5, 0.66, 1.2), palps=((40, 1.3), (-40, 1.3), (130, 1.1), (-130, 1.1)))
    for i in range(o.n):
        o.segment(i, "neck2" if i < 2 else "neck1" if i < 4 else "root", ((98, 1.25),) if i % 2 else ((128, 1.25), (52, 1.0)))
    o.spine = Spine(o.L, o.parts, o.center)
    return o


def ease(t, a, b):
    t = max(0.0, min(1.0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


def line(*pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return lambda s: float(np.interp(s, xs, ys))


def blend(f, g, k):
    return lambda s: f(s) * (1 - k) + g(s) * k


def molang_wave(o, amp, wave, phase, lift=0.0, bones=None):
    """A wave that runs along the body: amp(s) in pixels, wavelength in pixels, phase as Molang text in degrees."""
    out, k = {}, 360 / wave
    turn = euler(frame(0, 10)[0])[1] / 10  # sign of "towards +x"
    for b, s in o.parts.items():
        a = amp(s)
        if abs(a) < 0.02:
            continue
        ph = f"{phase} - {k * s:.1f}"
        yaw = math.degrees(math.atan(a * math.radians(k))) * turn
        out[b] = {"position": [f"math.sin({ph}) * {a:.2f}", f"math.abs(math.sin(({ph}) * 0.5)) * {lift * a:.2f}" if lift else 0.0, 0.0], "rotation": [0.0, f"math.cos({ph}) * {yaw:.2f}", 0.0]}
    return {"length": 0, "loop": True, "bones": out}


def alive(o, speed, amount, turn):
    """Breathing, turning rings of teeth, moving feelers. Always on."""
    bones = {}
    for b, s in o.parts.items():
        if b != "head":
            e = f"1 + {amount} * math.sin(query.life_time * {speed} - {s * 300 / o.L:.0f})"
            bones[b] = {"scale": [e, e, 1.0]}
    bones["lips"] = {"scale": [f"1 + {amount * 0.8:.3f} * math.sin(query.life_time * {speed * 1.4:.0f})"] * 2 + [1.0]}
    for i, (v, a) in enumerate(((0.6, 0.05), (-0.9, 0.07), (1.5, 0.09))):
        e = f"1 + {a} * math.sin(query.life_time * {speed * 1.4:.0f} + {i * 70})"
        bones[f"ring{i + 1}"] = {"rotation": [0.0, 0.0, f"query.life_time * {turn * v:.0f}"], "scale": [e, e, 1.0]}
    for i in range(sum(1 for b in o.m.bones if b.startswith("palp"))):
        bones[f"palp{i}"] = {"rotation": [f"math.sin(query.life_time * {150 + i * 23} + {i * 77}) * 13", f"math.cos(query.life_time * {110 + i * 31} + {i * 40}) * 13", 0.0]}
    return {"length": 0, "loop": True, "bones": bones}


def chew(o, speed):
    """The mouth works: the rings turn fast against each other and close one after the other."""
    b = {"lips": {"scale": [f"1.04 + 0.09 * math.sin(query.life_time * {speed})"] * 2 + [1.0]}}
    for i, v in enumerate((1.0, -1.4, 2.0)):
        e = f"0.88 + 0.20 * math.sin(query.life_time * {speed} - {i * 60})"
        b[f"ring{i + 1}"] = {"rotation": [0.0, 0.0, f"query.life_time * {speed * 0.7 * v:.0f}"], "scale": [e, e, 1.0]}
    return {"length": 0, "loop": True, "bones": b}


def gape(keys):
    """Opening of the mouth over time: [(second, 0 = shut, 1 = wide open)]."""
    lips, rings = [], [[], [], []]
    for t, k in keys:
        lips.append((t, np.array([0.92 + 0.28 * k, 0.92 + 0.28 * k, 1.0])))
        for i in range(3):
            v = 0.62 + (0.66 - 0.05 * i) * k
            rings[i].append((t, np.array([v, v, 1.0])))
    return {"lips": {"scale": lips}, **{f"ring{i + 1}": {"scale": r} for i, r in enumerate(rings)}}


def with_bones(anim, more):
    for b, c in more.items():
        anim["bones"].setdefault(b, {}).update(c)
    return anim


def twitch(o, strength):
    """Hurt: the whole body jerks together."""
    out = {}
    for b, s in o.parts.items():
        a = s * 420 / o.L
        out[b] = {"rotation": [f"math.sin(query.life_time * 2100 + {a:.0f}) * {strength}", f"math.cos(query.life_time * 1700 + {a:.0f}) * {strength}", 0.0], "scale": [1.05, 1.05, 0.94]}
    return {"length": 0, "loop": True, "bones": out}


def slide(o, rest, ahead, way, length, fps):
    """The body glides along a path: first its own resting line, then the way ahead of it. ahead: [(px in front of the head, pitch)]."""
    get, n = rest, 0.5
    sig = np.arange(-o.L - 8, way + 12, n)
    P, Y, pos = np.zeros(len(sig)), np.zeros(len(sig)), np.zeros((len(sig), 3))
    i0 = int(np.searchsorted(sig, 0))
    for i in range(i0 + 1):
        p, m = get(-sig[i])
        f = -m[:, 2]
        pos[i], P[i], Y[i] = p, math.degrees(math.asin(max(-1, min(1, f[1])))), math.degrees(math.atan2(f[0], -f[2]))
    for i in range(i0 + 1, len(sig)):
        P[i] = np.interp(sig[i], [0] + [a for a, _ in ahead], [P[i0]] + [b for _, b in ahead])
        Y[i] = Y[i0] * max(0, 1 - sig[i] / 20)
        pos[i] = pos[i - 1] + frame(P[i], Y[i])[1] * n

    def shape(t):
        h = way * (t / length) ** 1.35
        def at(s):
            x = h - s
            return np.array([np.interp(x, sig, pos[:, q]) for q in range(3)]), frame(np.interp(x, sig, P), np.interp(x, sig, Y))[0]
        return at
    return film(o.spine, length, shape, fps)


def larva_moves(o):
    """All animations of the larva."""
    sp, out = o.spine, {}
    up = line((0, -12), (1.5, 8), (3, 32), (4.6, 26), (6.5, 0))
    bend = lambda s: 16 * math.sin(math.radians((s - 6) * 36)) * min(1, max(0, (s - 5) / 3))

    def rest(t):
        w = 2 * math.pi * t / 3
        yaw = lambda s: bend(s) + 22 * math.sin(w - s * 0.3) * max(0, min(1, (7 - s) / 6))
        pit = lambda s: up(s) + 9 * math.sin(2 * w + 0.6 - s * 0.3) * max(0, min(1, (6 - s) / 4))
        return sp.curve(pit, yaw, 7, (0, o.Y(7), 0), step=0.1)
    out["rest"] = film(sp, 3, rest, 8, loop=True)
    out["alive"] = alive(o, 170, 0.045, 60)
    out["crawl"] = molang_wave(o, line((0, 0.2), (4, 0.6), (9, 1.0), (15, 1.5)), 11, "query.modified_distance_moved * 520", lift=0.55)
    out["swim"] = molang_wave(o, line((0, 0.5), (6, 1.0), (15, 2.4)), 13, "query.life_time * 640")

    def climb(t):
        w = 2 * math.pi * t / 0.8
        return sp.curve(lambda s: 90 + 20 * math.sin(w - s * 0.9), lambda s: 0.0, 7.5, (0, 7.5, -0.9), step=0.1)
    out["climb"] = film(sp, 0.8, climb, 10, loop=True)
    flat = line((0, 12), (4, 6), (15, -4))
    out["jump"] = with_bones(film(sp, 0.5, lambda t: sp.curve(lambda s: flat(s) + 26 * math.sin(math.pi * min(1, t / 0.5)) * (0.5 - s / 15), lambda s: 0.0, 7, (0, o.Y(7) + 1.0, 0), step=0.1), 10), gape([(0, 0.4), (0.15, 1.0), (0.5, 1.0)]))
    # Over the shoulder: the mouth in front in the flesh, the tail down the back.
    hang = line((0, -86), (3.2, -80), (5.0, -38), (6.6, 0), (8.4, 34), (10.2, 78), (15, 86))

    def cling(t):
        w = 2 * math.pi * t / 1.2
        yaw = lambda s: 24 * math.sin(w - s * 0.6) * max(0, (s - 8) / 7) + 5 * math.sin(2 * w) * max(0, (5 - s) / 5)
        pit = lambda s: hang(s) + 9 * math.sin(2 * w - s * 0.8) * max(0, (s - 9) / 6) + 5 * math.sin(3 * w) * max(0, (4 - s) / 4)
        return sp.curve(pit, yaw, 6.8, (0, 2.6 + 0.25 * math.sin(2 * w), 0), step=0.1)
    out["cling"] = film(sp, 1.2, cling, 12, loop=True)
    out["chew"] = chew(o, 900)

    def burrow(t):
        k = ease(t, 0, 0.35)
        w = t * 2 * math.pi * 3
        straight = lambda s: -88 + 14 * math.sin(w - s * 0.9) * (1 - ease(t, 0.8, 1.2))
        return sp.curve(blend(hang, straight, k), lambda s: 16 * math.sin(w * 1.3 - s * 0.7) * (s / 15), 0, (0, (1 - k) * -2.2 + k * -1.5 - 15.5 * ease(t, 0.25, 1.2), -2.4 * (1 - k) - 0.5 * k), step=0.1)
    out["burrow"] = {**film(sp, 1.2, burrow, 12), "hold": True}
    out["hurt"] = twitch(o, 11)
    curl = lambda s: (7.5 - s) * 26

    def die(t):
        k = ease(t, 0, 0.45)
        return sp.curve(blend(up, lambda s: 0.0, k), blend(bend, lambda s: curl(s) + 8 * math.sin(t * 40) * (1 - k), k), 7.5, (0, o.Y(7.5), 0), step=0.1)
    out["die"] = with_bones({**film(sp, 0.7, die, 12), "hold": True}, gape([(0, 0.5), (0.2, 1.0), (0.7, 0.8)]))
    return out


def adult_moves(o):
    """All animations of the adult."""
    sp, out = o.spine, {}
    # Resting: the front third stands up, the tail lies in a soft curve.
    up = line((0, -16), (6, -10), (10, 16), (15, 50), (22, 56), (28, 38), (34, 10), (40, 0))
    bend = lambda s: 17 * math.sin(math.radians((s - 36) * 7.2)) * min(1, max(0, (s - 30) / 14))

    def rest(t, sway=1.0):
        w = 2 * math.pi * t / 8
        yaw = lambda s: bend(s) + sway * 9 * math.sin(w - s * 0.05) * max(0, min(1, (36 - s) / 30))
        pit = lambda s: up(s) + sway * 4 * math.sin(2 * w + 0.6 - s * 0.06) * max(0, min(1, (34 - s) / 24))
        return sp.curve(pit, yaw, 38, (0, o.Y(38), 4))
    out["rest"] = film(sp, 8, rest, 5, loop=True)
    out["alive"] = alive(o, 95, 0.035, 26)
    out["crawl"] = molang_wave(o, line((0, 0), (22, 0), (36, 2.2), (60, 4.4), (80, 5.5)), 46, "query.modified_distance_moved * 125 / query.model_scale", lift=0.12)
    out["swim"] = molang_wave(o, line((0, 1.0), (30, 3.0), (80, 8.0)), 52, "query.life_time * 260")
    out["look"] = {"length": 0, "loop": True, "bones": {f"neck{i}": {"rotation": [0.0, "math.clamp(query.target_y_rotation, -70, 70) * 0.33", 0.0]} for i in (1, 2, 3)}}
    dig = lambda t: sp.curve(lambda s: 7 * math.sin(2 * math.pi * t - s * 0.16), lambda s: 13 * math.sin(2 * math.pi * t - s * 0.13), 38, (0, 12, 4))
    out["burrow"] = film(sp, 1, dig, 10, loop=True)

    # Out of the ground: straight up, a snap from above, then it heaves the rest of its body out.
    def burst(t):
        high = 50 * ease(t, -0.12, 0.22) - 7 * ease(t, 0.22, 0.5) + 2 * math.sin(t * 9)
        snap, down = ease(t, 0.55, 0.78), ease(t, 0.95, 1.6)
        tall = lambda s: 90 + 7 * math.sin(t * 11 - s * 0.09) * min(1, t * 4) - snap * 95 * max(0, 1 - s / 24) + 16 * (1 - snap) * ease(t, 0.25, 0.5) * max(0, 1 - s / 26)
        yaw = lambda s: 10 * math.sin(t * 7 - s * 0.08) * max(0, 1 - s / 40) * min(1, t * 3)
        low, side = up, (lambda s: bend(s) + 9 * math.sin(-s * 0.05) * max(0, min(1, (36 - s) / 30)))
        a, p = high * (1 - down) + 38 * down, np.array([0, 0, 0]) * (1 - down) + np.array([0, o.Y(38), 4]) * down
        return sp.curve(blend(tall, low, down), blend(yaw, side, down), a, p)
    out["burst"] = with_bones({**film(sp, 1.7, burst, 15), "hold": True}, gape([(0, 0.2), (0.12, 1.0), (0.62, 1.15), (0.78, 0.0), (0.95, 0.5), (1.2, 0.2), (1.7, 0.55)]))

    out["dive"] = with_bones({**slide(o, rest(0), [(7, -46), (17, -92), (30, -90), (200, -90)], 124, 1.1, 14), "hold": True}, gape([(0, 0.5), (0.3, 0.1), (1.1, 0.0)]))

    strike = line((0, -20), (8, -14), (16, 8), (24, 20), (32, 12), (40, 0))
    rear = line((0, 10), (8, 26), (15, 62), (22, 70), (30, 44), (36, 12), (42, 0))

    def bite(t):
        a, b, c = ease(t, 0, 0.16), ease(t, 0.16, 0.28), ease(t, 0.36, 0.6)
        pit = blend(blend(blend(up, rear, a), strike, b), up, c)
        yaw = lambda s: bend(s) + 9 * math.sin(-s * 0.05) * max(0, min(1, (36 - s) / 30)) * (1 - a + a * c)
        return sp.curve(pit, yaw, 38, (0, o.Y(38), 4 + 3 * a * (1 - b) - 9 * b * (1 - c)))
    out["bite"] = with_bones({**film(sp, 0.6, bite, 20), "hold": True}, gape([(0, 0.55), (0.16, 1.2), (0.27, 1.25), (0.34, 0.0), (0.45, 0.3), (0.6, 0.55)]))

    full = line((0, 14), (10, 24), (20, 28), (30, 14), (40, 0))

    def swallow(t):
        w = 2 * math.pi * t / 2.4
        return sp.curve(lambda s: full(s) + 6 * math.sin(2 * w - s * 0.12) * max(0, 1 - s / 40), lambda s: bend(s) + 11 * math.sin(w - s * 0.07) * max(0, 1 - s / 44), 38, (0, o.Y(38), 5))
    out["swallow"] = film(sp, 2.4, swallow, 10, loop=True)
    # The bulge travels from the mouth to the tail, the front stays wide around its prey.
    for b, s in o.parts.items():
        if b == "head":
            continue
        i = (s - o.start) / o.d
        wide = 0.26 * math.exp(-((i - 2.5) / 2.6) ** 2)
        e = f"{1 + wide:.3f} + 0.36 * math.exp(-math.pow((query.anim_time * 8.4 - {i + 1.5:.1f}) / 1.6, 2))"
        out["swallow"]["bones"].setdefault(b, {})["scale"] = [e, e, 1.0]
    out["chew"] = chew(o, 620)
    out["hurt"] = twitch(o, 5)

    def die(t):
        k = ease(t, 0, 0.6)
        yaw = blend(bend, lambda s: 58 * math.sin(math.radians(s * 5.2)), k)
        return sp.curve(blend(up, lambda s: 0.0, k), lambda s: yaw(s) + 9 * math.sin(t * 30 - s * 0.2) * (1 - k), 38, (0, o.Y(38), 4))
    out["die"] = with_bones({**film(sp, 1.0, die, 15), "hold": True}, gape([(0, 0.6), (0.25, 1.2), (1.0, 0.9)]))
    return out


if __name__ == "__main__":
    # worms.py bake adult|larva rays        worms.py show adult|larva yaw,pitch,dist,x,y,z  move:time move:time ...
    import pickle, sys, time
    from PIL import Image
    from render import Scene, look, sheet
    from rig import add, sample
    T = "/tmp/claude-0/s/717415679178/scratchpad/"
    kind, t = sys.argv[2], time.time()
    o = {"adult": adult, "larva": larva}[kind]()
    if sys.argv[1] == "bake":
        o.fed = "fed" in sys.argv
        img = o.m.bake(rays=int(sys.argv[3]), reach=6 if kind == "adult" else 2, strength=0.55)
        pickle.dump(img, open(T + f"{kind}{'_fed' if o.fed else ''}.pkl", "wb"))
        print("cubes", len(o.m.cubes), "texture used", round(o.m.used, 3), "in", round(time.time() - t, 1), "s")
    else:
        o.m.pack()
        img = pickle.load(open(T + f"{kind}{'_fed' if 'fed' in sys.argv else ''}.pkl", "rb"))
        moves = {"adult": adult_moves, "larva": larva_moves}[kind](o)
        shots, cam = [], None
        dark = 0.12 if "dark" in sys.argv else 1.0
        ground = np.tile(np.array([[[0.42, 0.55, 0.27, 1.0], [0.38, 0.50, 0.24, 1.0]], [[0.36, 0.49, 0.23, 1.0], [0.41, 0.54, 0.27, 1.0]]]), (8, 8, 1))
        for a in sys.argv[3:]:
            if a in ("fed", "dark"): continue
            if "," in a and ":" not in a:
                q = [float(v) for v in a.split(",")]
                cam = look(q[0], q[1], q[2], q[3:6])
                continue
            layers = []
            for part in a.split("+"):
                name, at = part.split(":")[:2]
                env = {"q.modified_distance_moved": float(at) * 2.2, "q.modified_move_speed": 1.0, "q.hurt_time": 6.0, "v.walk": 1.0, "q.model_scale": 1.0, "q.target_y_rotation": 40.0}
                layers.append(sample(moves[name], float(at), env))
            s = Scene((480, 360), cam, ss=2, light=dark, sky=("#0a0c14", "#151822") if dark < 1 else ("#7f9cc0", "#c9d6e2"))
            s.ground(ground, 5, 0)
            s.model(o.m, img, pose=add(*layers), glow="low")
            shots.append(s.finish())
        sheet(shots, 3 if len(shots) > 4 else 2, T + f"shots/{kind}.png")
    print("in", round(time.time() - t, 1), "s")
