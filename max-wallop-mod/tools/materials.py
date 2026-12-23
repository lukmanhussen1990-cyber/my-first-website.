"""Painted surfaces used on the hero, the gloves and the suit."""
import numpy as np

from voxel import fbm, mix, noise3, rgb, smooth

# Max Wallop's own palette
NAVY, NAVY_D = rgb("#24344f"), rgb("#141e31")
TEAL, TEAL_L = rgb("#168a86"), rgb("#3fc4b8")
ORANGE, ORANGE_D = rgb("#d9701f"), rgb("#94420f")
STEEL, STEEL_D, STEEL_L = rgb("#6d7884"), rgb("#343c46"), rgb("#c9d3dc")
BRASS = rgb("#b98a3c")
CHARCOAL, SLATE = rgb("#2b2d33"), rgb("#4d535c")
LEATHER, LEATHER_D = rgb("#5b3a24"), rgb("#2e1c11")
RUBBER = rgb("#1b1c1f")
SKIN, SKIN_D, SKIN_R = rgb("#c58a64"), rgb("#8d5638"), rgb("#c26a50")
HAIR, HAIR_L = rgb("#2b1b14"), rgb("#6b4530")
CYAN, CYAN_L = rgb("#25d7ff"), rgb("#d8fbff")


def _light(f, amount=0.16):
    """Soft top-down light so flat faces do not look flat."""
    if f.side:
        return (1 + amount * (0.5 - f.t))[..., None]
    return np.full(f.s.shape + (1,), 1 + (amount * 0.7 if f.name == "up" else -amount * 1.6))


def skin(tone=1.0, muscle=None, stubble=0.0):
    def paint(f):
        n = fbm(f.P, 1.1, 4, 3)
        fine = noise3(f.P, 5.5, 9)
        col = mix(SKIN_D, SKIN, 0.55 + 0.6 * n)
        col = mix(col, SKIN_R, 0.22 * smooth(0.52, 0.8, fbm(f.P, 0.7, 2, 21)))
        col = col * (0.965 + 0.07 * fine)[..., None] * tone
        if muscle:
            col = col * muscle(f)[..., None]
        if stubble:
            dots = smooth(0.42, 0.8, noise3(f.P, 7.0, 31))
            col = mix(col, rgb("#4b3427"), stubble * (0.45 + 0.55 * dots))
        rim = smooth(0, 0.45, f.edge)
        return col * (0.86 + 0.14 * rim)[..., None] * _light(f)
    return paint


def cloth(base, dark=None, fold=1.0, weave=1.0, hem=None, hem_side="bottom", hem_w=0.55, seams=True,
          fold_dir=(1.0, 0.33, 1.0)):
    base = np.asarray(base)
    dark = base * 0.52 if dark is None else np.asarray(dark)

    def paint(f):
        warp = fbm(f.P, 0.45, 3, 41)
        q = f.P * np.array(fold_dir) + (warp[..., None] - 0.5) * 3.2
        ridge = 1 - np.abs(2 * fbm(q, 0.62, 3, 43) - 1)
        folds = smooth(0.35, 0.98, ridge)
        col = mix(dark, base, 0.30 + 0.78 * (folds * fold + (1 - fold) * 0.8))
        col = col * (0.93 + 0.14 * fbm(f.P, 2.2, 3, 47))[..., None]
        iy, ix = np.indices(f.s.shape)
        col = col * (1 + 0.035 * weave * (((ix + iy) % 2) * 2 - 1))[..., None]
        if seams:
            stitch = np.exp(-((f.edge - 0.33) / 0.10) ** 2)
            dash = ((ix + iy) % 4 < 2)
            col = mix(col, np.clip(base * 1.55 + 0.05, 0, 1), 0.33 * stitch * dash)
            col = col * (0.80 + 0.20 * smooth(0, 0.25, f.edge))[..., None]
        if hem is not None and f.side:
            d = getattr(f, hem_side)
            band = 1 - smooth(hem_w - 0.10, hem_w + 0.02, d)
            col = mix(col, np.asarray(hem) * (0.80 + 0.32 * fbm(f.P, 2.6, 3, 5))[..., None], band)
            line = np.exp(-((d - hem_w) / 0.09) ** 2)
            col = col * (1 - 0.45 * line)[..., None]
        return col * _light(f)
    return paint


def leather(base=LEATHER, dark=LEATHER_D, worn=0.5, stitched=True):
    base, dark = np.asarray(base), np.asarray(dark)

    def paint(f):
        n = fbm(f.P, 1.3, 4, 61)
        grain = noise3(f.P, 7.5, 63)
        crease = 1 - np.abs(2 * fbm(f.P, (0.8, 2.1, 0.8), 3, 65) - 1)
        col = mix(dark, base, 0.35 + 0.75 * n)
        col = col * (0.90 + 0.16 * grain)[..., None]
        col = col * (1 - 0.30 * smooth(0.86, 1.0, crease))[..., None]
        wear = np.exp(-f.edge / 0.22) * smooth(0.4, 0.75, noise3(f.P, 2.4, 67))
        col = mix(col, np.clip(base * 1.75 + 0.06, 0, 1), worn * wear)
        if stitched:
            iy, ix = np.indices(f.s.shape)
            st = np.exp(-((f.edge - 0.45) / 0.09) ** 2) * ((ix + iy) % 3 < 2)
            col = mix(col, rgb("#c9a877"), 0.5 * st)
        return col * _light(f)
    return paint


def metal(base=STEEL, dark=STEEL_D, light=STEEL_L, wear=0.75, rivets=False, brushed=(0.5, 6.0, 0.5),
          paint_coat=None, seam=False, chip=0.60):
    base, dark, light = np.asarray(base), np.asarray(dark), np.asarray(light)

    def paint(f):
        streak = fbm(f.P, brushed, 3, 71)
        blot = fbm(f.P, 0.8, 4, 73)
        # broad bright and dark bands stand in for reflections of sky and ground
        k = f.t if f.side else 0.35 + 0.3 * f.s
        band = 0.5 + 0.5 * np.cos((k * 1.25 + 0.16 * (blot - 0.5) + 0.05) * 2 * np.pi)
        col = mix(dark, base, 0.40 + 0.62 * band)
        col = mix(col, light, 0.30 * band ** 3)
        if paint_coat is not None:
            coat = np.asarray(paint_coat)
            chips = smooth(chip, chip + 0.08, fbm(f.P, 1.9, 4, 79) + 0.30 * np.exp(-f.edge / 0.25))
            painted = coat * (0.72 + 0.42 * band)[..., None] * (0.92 + 0.14 * blot)[..., None]
            col = mix(painted, col, chips)
        col = col * (0.90 + 0.18 * streak)[..., None]
        scratch = smooth(0.80, 0.86, noise3(f.P * np.array([1.0, 0.35, 1.0]) + f.P[..., [1, 2, 0]] * 0.8,
                                            (5.0, 1.0, 5.0), 83))
        col = mix(col, light, 0.34 * scratch * smooth(0.45, 0.7, blot))
        e = np.exp(-f.edge / 0.17) * smooth(0.28, 0.6, noise3(f.P, 1.9, 89))
        col = mix(col, light, wear * e)
        grime = (1 - f.ao) * smooth(0.35, 0.75, fbm(f.P, 1.6, 3, 97))
        col = mix(col, rgb("#17130f"), 0.55 * grime)
        if seam and f.side:
            line = np.exp(-(((f.t - 0.5) * f.H) / 0.10) ** 2)
            col = col * (1 - 0.55 * line)[..., None]
        if rivets:
            for cx, cy in ((0.6, 0.6), (f.W - 0.6, 0.6), (0.6, f.H - 0.6), (f.W - 0.6, f.H - 0.6)):
                if f.W < 2.2 or f.H < 2.2:
                    break
                d = np.hypot(f.left - cx, f.top - cy)
                col = mix(col, dark * 0.6, 0.75 * (1 - smooth(0.24, 0.36, d)))
                dl = np.hypot(f.left - cx + 0.05, f.top - cy + 0.06)
                col = mix(col, light, 0.95 * (1 - smooth(0.12, 0.24, dl)))
        return col * _light(f, 0.12)
    return paint


def hair(base=HAIR, light=HAIR_L, flow=(5.0, 0.7, 1.3)):
    def paint(f):
        q = f.P + (fbm(f.P, 0.8, 2, 101)[..., None] - 0.5) * 0.9
        strand = fbm(q, flow, 3, 103)
        clump = fbm(q, np.array(flow) * 0.33, 2, 107)
        k = np.clip(smooth(0.32, 0.78, strand) * 0.75 + 0.35 * (clump - 0.35), 0, 1)
        col = mix(np.asarray(base) * 0.62, light, k * 0.82)
        sheen = np.exp(-((f.t - 0.28) / 0.16) ** 2) if f.side else 0.55 * np.ones_like(f.s)
        col = col * (0.88 + 0.42 * sheen * strand)[..., None]
        return col * (0.80 + 0.20 * smooth(0, 0.35, f.edge))[..., None] * _light(f, 0.2)
    return paint


def rubber(base=RUBBER, tread=False):
    def paint(f):
        col = np.asarray(base) * (0.75 + 0.55 * fbm(f.P, 1.4, 4, 111))[..., None]
        dust = smooth(0.45, 0.85, fbm(f.P, 1.1, 3, 113)) * np.clip(f.t if f.side else 0.3, 0, 1)
        col = mix(col, rgb("#6b6256"), 0.42 * dust)
        if tread and f.side:
            col = col * (0.72 + 0.28 * ((f.left % 0.9) < 0.55))[..., None]
        return col * _light(f)
    return paint


def glow(core=CYAN_L, rim=CYAN, strength=0.16, shape="rect"):
    """Light-emitting surface. Low alpha means 'glows in the dark' for the emissive material."""
    def paint(f):
        if shape == "round":
            d = np.hypot((f.s - 0.5) * 2, (f.t - 0.5) * 2)
        else:
            d = 1 - np.clip(f.edge / (0.5 * min(f.W, f.H)), 0, 1)
        col = mix(core, rim, smooth(0.15, 0.95, d))
        pulse = 0.86 + 0.22 * fbm(f.P, 2.4, 3, 121)
        return np.clip(col * pulse[..., None], 0, 1), np.full(f.s.shape, strength)
    return paint


def lens(tint=TEAL, bright=TEAL_L):
    """Goggle glass with a slanted sky reflection."""
    def paint(f):
        g = np.clip(0.25 + 0.8 * (1 - f.t), 0, 1)
        col = mix(np.asarray(tint) * 0.35, tint, g)
        slash = np.exp(-(((f.s - 0.62) + (f.t - 0.5) * 0.55) / 0.10) ** 2)
        thin = np.exp(-(((f.s - 0.36) + (f.t - 0.5) * 0.55) / 0.045) ** 2)
        col = mix(col, rgb("#f2ffff"), np.clip(0.75 * slash + 0.45 * thin, 0, 1))
        frame = 1 - smooth(0.10, 0.26, f.edge)
        return mix(col, rgb("#2a2420"), frame)
    return paint


def wraps(base=rgb("#b9ac93")):
    """Cloth hand-wraps wound around the arm."""
    base = np.asarray(base)

    def paint(f):
        slope = (f.P[..., 1] + 0.32 * (f.P[..., 0] + f.P[..., 2])) * 1.05
        k = slope % 1.0
        edge = smooth(0.0, 0.16, k) * (1 - 0.45 * smooth(0.72, 1.0, k))
        col = base * (0.50 + 0.55 * edge)[..., None] * (0.84 + 0.28 * fbm(f.P, 3.2, 3, 131))[..., None]
        return col * _light(f)
    return paint
