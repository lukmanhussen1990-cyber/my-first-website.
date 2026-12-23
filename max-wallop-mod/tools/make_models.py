"""Builds the three models of the add-on: Max Wallop, the Power Gloves and the wearable suit."""
from pathlib import Path

import numpy as np

import materials as M
from voxel import Model, fbm, mix, noise3, rgb, smooth

RP = Path(__file__).resolve().parent.parent / "resource_pack"


# ------------------------------------------------------------------ drawing helpers
def segment(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    k = np.clip(((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy), 0, 1)
    return np.hypot(px - ax - k * vx, py - ay - k * vy)


def hexagon(px, py, r):
    """Signed distance to a hexagon (flat top), negative inside."""
    x, y = np.abs(px), np.abs(py)
    return np.maximum(x * 0.8660254 + y * 0.5, y) - r


def emblem(px, py, r):
    """Max's badge: a W inside a hex nut. Returns (ring mask, letter mask)."""
    aa = 0.10 * max(1.0, r / 2)
    d = hexagon(px, py, r)
    ring = (1 - smooth(-aa * 0.2, aa, d)) * smooth(-0.34 * r, -0.34 * r + aa, d + 0.10 * r)
    k = 0.56 * r
    pts = [(-1.0, 0.72), (-0.52, -0.72), (0.0, 0.28), (0.52, -0.72), (1.0, 0.72)]
    w = np.full_like(px, 9.0)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        w = np.minimum(w, segment(px, py, ax * k, ay * k, bx * k, by * k))
    return ring, 1 - smooth(0.10 * r, 0.10 * r + aa, w)


def jacket(front_open=(1.05, 2.5), y0=18.2, y1=25.0, badge=(-3.35, 22.6, 1.12), back=(0.0, 21.7, 2.35), hem=True):
    """Navy combat jacket: open front with orange piping, badge on the chest and on the back."""
    base = M.cloth(M.NAVY, M.NAVY_D, hem=M.ORANGE if hem else None, hem_w=0.6)
    shirt = M.cloth(M.CHARCOAL, M.CHARCOAL * 0.55, seams=False, fold=0.7)

    def paint(f):
        col = base(f)
        x, y = f.P[..., 0], f.P[..., 1]
        if f.name == "north":
            w = front_open[0] + (front_open[1] - front_open[0]) * np.clip((y - y0) / (y1 - y0), 0, 1) ** 1.4
            inside = 1 - smooth(-0.05, 0.08, np.abs(x) - w)
            piping = np.exp(-(((np.abs(x) - w) - 0.24) / 0.20) ** 4)
            zip_teeth = np.exp(-(((np.abs(x) - w) + 0.02) / 0.10) ** 2) * ((y * 5).astype(int) % 2)
            col = mix(col, M.ORANGE * (0.85 + 0.25 * noise3(f.P, 3, 7))[..., None], piping)
            col = mix(col, shirt(f), inside)
            col = mix(col, M.STEEL_L, 0.8 * zip_teeth)
            ring, letter = emblem(-(x - badge[0]), y - badge[1], badge[2])
            col = mix(col, M.ORANGE, ring)
            col = mix(col, rgb("#f3ead8"), letter)
        elif f.name == "south":
            yoke = np.exp(-((y - (y1 - 1.15)) / 0.16) ** 4)
            col = mix(col, M.ORANGE, 0.95 * yoke)
            ring, letter = emblem(x - back[0], y - back[1], back[2])
            worn = 0.80 + 0.30 * fbm(f.P, 2.4, 3, 15)
            col = mix(col, M.ORANGE * worn[..., None], ring)
            col = mix(col, rgb("#f3ead8") * worn[..., None], letter)
        elif f.side:
            stripe = np.exp(-(f.P[..., 2] / 0.42) ** 6)
            col = mix(col, M.ORANGE * (0.82 + 0.3 * noise3(f.P, 3, 8))[..., None], 0.95 * stripe)
        return col
    return paint


def pants(y_knee=6.6):
    base = M.cloth(M.SLATE, M.SLATE * 0.50, fold=1.0, seams=False, fold_dir=(0.8, 0.75, 0.8))

    def paint(f):
        col = base(f)
        if f.side:
            wear = np.exp(-((f.P[..., 1] - y_knee) / 1.4) ** 2) * smooth(0.45, 0.8, fbm(f.P, 1.7, 3, 19))
            col = mix(col, M.SLATE * 1.45, 0.5 * wear)
            side = np.exp(-(f.P[..., 2] / 0.09) ** 2) if f.name in ("east", "west") else 0 * f.s
            col = col * (1 - 0.35 * side)[..., None]
        return col
    return paint


def scarf(fringe=False):
    base = M.cloth(M.TEAL, M.TEAL * 0.40, fold=1.0, seams=False, fold_dir=(1.3, 0.28, 1.3))

    def paint(f):
        col = base(f)
        alpha = np.ones_like(f.s)
        if fringe:
            stripe = np.exp(-((f.bottom - 1.5) / 0.30) ** 4)
            col = mix(col, M.TEAL_L, 0.75 * stripe)
            strands = (np.floor(f.left * 2.6).astype(int) % 2 == 0)
            depth = 0.55 + 0.35 * noise3(np.stack([np.floor(f.left * 2.6), f.t * 0, f.t * 0], -1), 1.0, 5)
            alpha = np.where((f.bottom < depth) & ~strands, 0.0, 1.0)
        return col, alpha
    return paint


def panel(paint_coat=M.ORANGE, badge=None):
    """Gauntlet plate with a chipped painted panel in the middle."""
    steel = M.metal(rivets=True)
    coat = M.metal(paint_coat=paint_coat, wear=0.5)

    def paint(f):
        col = steel(f)
        if f.side and min(f.W, f.H) > 2.4:
            d = np.minimum(np.minimum(f.left, f.right) - 0.95, np.minimum(f.top, f.bottom) - 0.75)
            inside = smooth(-0.04, 0.10, d)
            groove = np.exp(-(d / 0.13) ** 2)
            col = mix(col, coat(f), inside)
            col = col * (1 - 0.55 * groove)[..., None]
        return col
    return paint


def core_plate(radius=1.15, badge=True):
    """Steel plate with a glowing hex core."""
    steel = M.metal(rivets=False)

    def paint(f):
        col = steel(f)
        alpha = np.ones_like(f.s)
        px, py = (f.s - 0.5) * f.W, (0.5 - f.t) * f.H
        d = hexagon(px, py, radius)
        socket = 1 - smooth(0.05, 0.42, np.abs(d - 0.12))
        col = mix(col, rgb("#14181d"), 0.85 * socket)
        lit = d < -0.05
        heart = np.clip(1 + d / radius, 0, 1)
        spokes = np.abs(np.sin(3 * np.arctan2(py, px + 1e-6))) ** 8
        glow = mix(M.CYAN_L, M.CYAN, smooth(0.0, 0.9, heart)) * (1 - 0.35 * spokes * (heart > 0.35))[..., None]
        halo = np.exp(-np.clip(d, 0, 9) / 0.5) * (~lit)
        col = np.clip(col + M.CYAN * (0.42 * halo)[..., None], 0, 1)
        col = np.where(lit[..., None], glow, col)
        alpha = np.where(lit, 0.16, 1.0)
        return col, alpha
    return paint


def vents(rows=3):
    dark = M.metal(M.STEEL_D, rgb("#15181d"), M.STEEL)

    def paint(f):
        col, alpha = dark(f), np.ones_like(f.s)
        if f.side:
            k = (f.t * rows) % 1.0
            slot = (np.abs(k - 0.5) < 0.20) & (np.minimum(f.left, f.right) > 0.45)
            col = np.where(slot[..., None], mix(M.CYAN, M.CYAN_L, 0.35 * np.ones_like(f.s)), col)
            alpha = np.where(slot, 0.22, 1.0)
        return col, alpha
    return paint


def boot_leather():
    base = M.leather(rgb("#3a2a20"), rgb("#1b120d"), worn=0.4)

    def paint(f):
        col = base(f)
        mud = smooth(0.35, 0.9, fbm(f.P, 1.5, 3, 33)) * np.clip(1.4 - f.P[..., 1] * 0.5, 0, 1)
        return mix(col, rgb("#6d5a42"), 0.5 * mud)
    return paint


def laces():
    base = boot_leather()

    def paint(f):
        col = base(f)
        if f.name == "north":
            x, y = (f.s - 0.5) * f.W, f.P[..., 1]
            k = (y * 1.15) % 1.0
            zig = np.minimum(np.abs(x - (k - 0.5) * 1.9), np.abs(x + (k - 0.5) * 1.9))
            lace = (1 - smooth(0.10, 0.22, zig)) * (np.abs(x) < 1.0)
            col = mix(col * (1 - 0.35 * (np.abs(x) < 1.05))[..., None], M.ORANGE, 0.9 * lace)
        return col
    return paint


# ------------------------------------------------------------------ Max's face
def face(f):
    """Front of the head: eyes, lids and shading, drawn with soft edges."""
    col = M.skin()(f)
    x, y = (f.s - 0.5) * f.W, f.P[..., 1]
    for side in (-1, 1):
        ex = (x - side * 1.72) * side                      # + is towards the ear
        ey = y - 30.18
        socket = np.exp(-((ex / 1.35) ** 2 + ((ey - 0.10) / 0.95) ** 2) ** 1.4)
        col = mix(col, M.SKIN_D * 0.80, 0.55 * socket)
        upper = 0.47 - 0.42 * (ex + 0.08) ** 2 + 0.06 * ex
        lower = -0.36 + 0.36 * (ex - 0.05) ** 2
        opening = smooth(-0.03, 0.05, np.minimum(upper - ey, ey - lower)) * (np.abs(ex) < 1.05)
        white = rgb("#ece6dc") * (0.72 + 0.30 * smooth(-0.40, 0.40, upper - ey))[..., None]
        eye = white
        r = np.hypot(ex + 0.10, (ey - 0.03))
        iris = mix(rgb("#4fc0b0"), rgb("#14514e"), smooth(0.12, 0.46, r))
        eye = mix(eye, iris, 1 - smooth(0.42, 0.50, r))
        eye = mix(eye, rgb("#0b1212"), 1 - smooth(0.17, 0.24, r))
        glint = np.hypot(x - side * 1.72 + 0.16, ey - 0.20)
        eye = mix(eye, np.ones(3), 1 - smooth(0.08, 0.15, glint))
        col = mix(col, eye, opening)
        lash = np.exp(-((ey - upper) / 0.10) ** 2) * (np.abs(ex) < 1.12)
        col = mix(col, rgb("#22140e"), 0.95 * lash)
        lid = np.exp(-((ey - lower + 0.10) / 0.09) ** 2) * (np.abs(ex) < 0.95)
        col = mix(col, M.SKIN_D * 0.75, 0.45 * lid)
        bag = np.exp(-((ey + 0.72 - 0.15 * ex) / 0.12) ** 2) * np.exp(-(ex / 0.8) ** 4)
        col = mix(col, M.SKIN_D, 0.28 * bag)
        cheek = np.exp(-(((x - side * 2.35) / 0.95) ** 2 + ((y - 28.9) / 0.65) ** 2))
        col = mix(col, M.SKIN_R, 0.22 * cheek)
    frown = np.exp(-((np.abs(x) - 0.42 + 0.10 * (y - 31.0)) / 0.09) ** 2) * np.exp(-((y - 31.0) / 0.5) ** 4)
    col = mix(col, M.SKIN_D * 0.8, 0.40 * frown)
    side_shadow = smooth(2.7, 3.7, np.abs(x))
    return col * (1 - 0.22 * side_shadow)[..., None]


def jaw(f):
    """Chin with stubble and a crooked, confident grin."""
    col = M.skin(stubble=0.34)(f)
    if f.name != "north":
        return col
    x, y = (f.s - 0.5) * f.W, f.P[..., 1]
    curve = 27.52 + 0.055 * x + 0.075 * x ** 2
    d = y - curve
    inside = np.abs(x + 0.05) < 1.42
    lip = np.exp(-((d + 0.24) / 0.17) ** 2) * np.exp(-(x / 1.1) ** 4)
    col = mix(col, rgb("#b4705c"), 0.55 * lip)
    line = np.exp(-(d / 0.085) ** 2) * inside
    col = mix(col, rgb("#4a1f1a"), 0.95 * line)
    corner = np.exp(-(((x - 1.55) / 0.16) ** 2 + ((y - 27.80) / 0.26) ** 2))
    col = mix(col, M.SKIN_D * 0.7, 0.60 * corner)
    under = np.exp(-((d + 0.62) / 0.13) ** 2) * np.exp(-(x / 0.85) ** 4)
    col = mix(col, M.SKIN_D * 0.8, 0.45 * under)
    cleft = np.exp(-(x / 0.12) ** 2) * smooth(27.0, 26.5, y)
    return mix(col, M.SKIN_D * 0.8, 0.35 * cleft)


def undercut(front=None):
    """Sides and back of the head: cropped hair that fades into skin."""
    base, crop = M.skin(), M.hair(M.HAIR * 1.25, M.HAIR_L * 0.8, flow=(4.5, 2.5, 4.5))

    def paint(f):
        y, z = f.P[..., 1], f.P[..., 2]
        line = 29.0 + (0.9 * smooth(0.5, -2.6, z) if f.name in ("east", "west") else -0.9)
        k = smooth(-0.5, 1.7, y - line + (noise3(f.P, 5.0, 77) - 0.5) * 0.9)
        if f.name in ("east", "west"):
            k = k * smooth(-3.3, -2.7, z)
        return mix(base(f), crop(f), 0.93 * k)
    return paint


def biceps(f):
    y = f.P[..., 1]
    k = np.exp(-((y - 20.2) / 1.35) ** 2)
    cut = np.exp(-((y - 21.7) / 0.28) ** 2) + 0.7 * np.exp(-((y - 18.9) / 0.30) ** 2)
    if f.side:
        k = k * (1 - np.abs(f.s - 0.5) * 1.1)
    return 0.90 + 0.17 * k - 0.16 * cut


# ------------------------------------------------------------------ Max Wallop
def build_max():
    m = Model("geometry.wallop.max", density=7, bounds=(5, 4, (0, 1.5, 0)))
    B, C = m.bone, m.cube
    steel, brass = M.metal(rivets=True), M.metal(M.BRASS, M.BRASS * 0.45, rgb("#f0d79a"))
    glove = M.leather(M.CHARCOAL * 1.15, M.CHARCOAL * 0.5, worn=0.35)
    B("root")
    B("hips", "root", (0, 12.8, 0))
    B("spine", "hips", (0, 14.4, 0))
    B("chest", "spine", (0, 18.4, 0))
    B("neck", "chest", (0, 25.2, 0))
    B("head", "neck", (0, 26.4, 0))

    # belt line
    C("hips", (-4.35, 11.5, -2.45), (8.7, 2.5, 4.9), pants(), skip=("up",))
    C("hips", (-4.6, 13.3, -2.72), (9.2, 1.5, 5.44), M.leather(), skip=("down",))
    C("hips", (-1.35, 13.0, -3.35), (2.7, 2.1, 0.75), brass, decal={"north": _buckle}, skip=("south",))
    C("hips", (-5.75, 11.0, -1.7), (1.35, 2.9, 3.2), M.leather(rgb("#6b4629"), M.LEATHER_D), skip=("west",))
    C("hips", (-5.9, 12.9, -1.85), (1.6, 1.2, 3.5), M.leather(rgb("#7a5230"), M.LEATHER_D), skip=("west",))
    C("hips", (4.45, 11.2, -0.4), (1.3, 2.6, 2.6), M.leather(rgb("#6b4629"), M.LEATHER_D), skip=("east",))
    C("hips", (4.55, 8.9, -1.75), (0.55, 4.6, 0.95), M.metal(wear=0.4))
    C("hips", (4.50, 8.1, -2.15), (0.65, 1.3, 1.75), M.metal(wear=0.9))

    # torso
    C("spine", (-3.85, 14.6, -2.2), (7.7, 4.2, 4.4),
      M.cloth(M.CHARCOAL, M.CHARCOAL * 0.5, fold=0.9, seams=False), skip=("up", "down"))
    C("chest", (-5.05, 18.2, -2.75), (10.1, 7.0, 5.5), jacket())
    C("chest", (-4.55, 20.5, -3.25), (9.1, 3.9, 0.8), jacket(hem=False), skip=("south",))
    C("chest", (-3.7, 24.9, -1.75), (7.4, 1.0, 3.5), jacket(hem=False), skip=("down",))
    C("chest", (-3.35, 24.5, -3.2), (6.7, 1.7, 6.4), scarf())
    C("chest", (-3.75, 25.3, -2.75), (7.5, 1.25, 5.8), scarf())
    C("chest", (0.9, 24.0, -3.9), (2.3, 2.3, 1.2), scarf(), rotation=(0, 0, 14), pivot=(2, 25, -3.4))
    C("neck", (-1.75, 25.3, -1.7), (3.5, 1.8, 3.4), M.skin(), skip=("up", "down"))

    # scarf tails, each made of two hinged pieces
    for n, x, w, y, l1, l2 in (("scarfA", 0.7, 2.8, 25.7, 5.6, 5.4), ("scarfB", -2.5, 2.6, 25.5, 4.2, 4.0)):
        cx = x + w / 2
        B(n + "1", "chest", (cx, y, 3.1))
        C(n + "1", (x, y - l1, 3.1), (w, l1, 0.36), scarf(), skip=("down",))
        B(n + "2", n + "1", (cx, y - l1, 3.28))
        C(n + "2", (x, y - l1 - l2, 3.12), (w, l2 + 0.1, 0.32), scarf(True), skip=("up",))

    # head
    cut = undercut()
    H = dict(density=9)
    C("head", (-3.6, 26.9, -3.6), (7.2, 7.4, 7.2), M.skin(),
      mats={"north": face, "east": cut, "west": cut, "south": cut}, **H)
    C("head", (-2.95, 26.25, -3.9), (5.9, 2.5, 4.6), jaw, skip=("south",), **H)
    C("head", (-0.58, 28.75, -4.35), (1.16, 1.75, 0.9), _nose, skip=("south",), **H)
    C("head", (-4.02, 28.7, -0.9), (0.55, 1.95, 1.45), M.skin(0.94), skip=("west",), **H)
    C("head", (3.47, 28.7, -0.9), (0.55, 1.95, 1.45), M.skin(0.94), skip=("east",), **H)
    for sx in (-1, 1):
        C("head", (sx * 1.75 - 1.1, 30.92, -3.98), (2.2, 0.62, 0.6), M.hair(M.HAIR * 0.8, M.HAIR),
          rotation=(0, 0, -9 * sx), pivot=(sx * 1.75, 31.2, -3.7), skip=("south",), **H)
    hr = M.hair()
    C("head", (-3.9, 33.2, -3.55), (7.8, 1.7, 7.5), hr, skip=("down",), **H)
    C("head", (-3.72, 29.0, 2.95), (7.44, 5.2, 1.25), hr, **H)
    C("head", (-3.35, 33.5, -4.75), (6.7, 1.9, 3.6), hr, rotation=(-17, 0, 0), pivot=(0, 34, -2.4), **H)
    for x, w, z, l, rx, rz, y in ((-3.6, 2.3, -3.1, 5.4, 15, 9, 34.2), (-1.35, 2.7, -3.4, 6.3, 19, 0, 34.5),
                                  (1.3, 2.3, -3.1, 5.4, 15, -9, 34.2), (-2.6, 2.2, 0.2, 4.6, 27, 6, 33.6),
                                  (0.4, 2.2, 0.2, 4.6, 27, -6, 33.6)):
        C("head", (x, y, z), (w, 1.35, l), hr, rotation=(rx, 0, rz), pivot=(x + w / 2, y, z), **H)
    C("head", (-3.86, 31.85, -3.86), (7.72, 1.35, 7.72),
      M.leather(M.ORANGE * 0.92, M.ORANGE_D, worn=0.4), skip=("up", "down"), **H)
    for sx in (-1, 1):
        C("head", (sx * 1.72 - 1.4, 31.45, -4.85), (2.8, 2.15, 1.1), M.leather(M.CHARCOAL * 1.1, M.CHARCOAL * 0.5),
          mats={"north": M.lens()}, skip=("south",), **H)
    C("head", (-0.45, 32.15, -4.6), (0.9, 0.7, 0.7), brass, skip=("south",), **H)

    # right arm (the left one is mirrored)
    B("rightArm", "chest", (-6.1, 24.0, 0))
    C("rightArm", (-8.45, 18.5, -1.95), (3.7, 6.2, 3.9), M.skin(muscle=biceps), skip=("up",))
    C("rightArm", (-9.15, 22.5, -2.65), (4.4, 2.9, 5.3), M.metal(paint_coat=M.NAVY * 1.3, rivets=True, wear=0.9, chip=0.72),
      decal={"east": _shoulder_stripe})
    C("rightArm", (-8.75, 21.7, -2.25), (4.1, 0.9, 4.5), M.leather(), skip=("up",))
    B("rightForearm", "rightArm", (-6.6, 18.4, 0.2))
    C("rightForearm", (-8.3, 14.6, -1.8), (3.4, 4.4, 3.6), M.wraps(), skip=("down",))
    C("rightForearm", (-8.95, 15.5, -2.5), (4.7, 1.5, 5.0), M.leather(M.NAVY * 1.3, M.NAVY_D), skip=("down",))
    C("rightForearm", (-9.1, 11.3, -2.7), (5.0, 4.4, 5.4), steel, mats={"east": panel(), "north": panel(),
                                                                       "south": panel()}, density=7)
    for z in (-1.75, 0.65):
        C("rightForearm", (-9.95, 11.8, z), (0.95, 4.6, 1.1), brass, skip=("west",))
    C("rightForearm", (-9.4, 12.5, -0.45), (0.45, 2.5, 0.9), M.glow(), skip=("west",))
    C("rightForearm", (-8.35, 12.4, 2.6), (3.5, 2.3, 0.65), vents(), skip=("north",))
    B("rightHand", "rightForearm", (-6.6, 11.6, 0))
    C("rightHand", (-9.0, 7.5, -2.55), (4.8, 4.0, 5.1), glove, skip=("up",))
    C("rightHand", (-9.2, 6.9, -2.9), (5.2, 1.5, 3.5), steel)
    for i in range(4):
        C("rightHand", (-9.12 + i * 1.29, 6.35, -2.7), (1.12, 0.8, 2.9), M.metal(M.STEEL_L * 0.75, M.STEEL_D, wear=1.0),
          skip=("up",))
    C("rightHand", (-9.5, 8.0, -1.75), (0.65, 3.2, 3.5), M.metal(), mats={"east": core_plate(1.02)}, skip=("west",),
      density=8)
    C("rightHand", (-8.0, 7.5, -3.3), (2.9, 1.5, 0.95), glove, skip=("south",))

    # right leg
    cargo = pants()
    B("rightLeg", "hips", (-2.25, 12.2, 0))
    C("rightLeg", (-4.5, 6.5, -2.3), (4.4, 5.9, 4.6), cargo, skip=("down",))
    C("rightLeg", (-5.1, 7.5, -1.45), (0.75, 2.9, 2.9), M.cloth(M.SLATE * 1.08, M.SLATE * 0.5), skip=("west",))
    B("rightShin", "rightLeg", (-2.25, 7.0, 0))
    C("rightShin", (-4.32, 2.6, -2.12), (4.1, 4.8, 4.3), cargo, skip=("down",))
    C("rightShin", (-4.15, 5.55, -3.0), (3.75, 3.0, 1.2), M.metal(paint_coat=M.ORANGE, wear=0.95, rivets=True),
      skip=("south",))
    C("rightShin", (-4.6, 1.4, -2.45), (4.55, 3.1, 4.95), laces())
    C("rightShin", (-4.75, 3.35, -2.62), (4.75, 0.75, 5.28), M.leather(M.LEATHER * 1.2, M.LEATHER_D), skip=("down",))
    B("rightFoot", "rightShin", (-2.25, 1.7, 0.4))
    C("rightFoot", (-4.6, 0.55, -4.3), (4.55, 1.9, 6.9), boot_leather())
    C("rightFoot", (-4.75, 0.0, -4.5), (4.75, 0.72, 7.25), M.rubber(tread=True))
    C("rightFoot", (-4.7, 0.6, -4.68), (4.7, 1.55, 1.75), M.metal(wear=1.0), skip=("south", "down"))
    m.mirror(["rightArm", "rightForearm", "rightHand", "rightLeg", "rightShin", "rightFoot"])
    m.paint(512, 512)
    m.save(RP / "models/entity/wallop_max.geo.json", RP / "textures/entity/wallop/max.png")
    return m


def _nose(f):
    col = M.skin(1.04 if f.name == "north" else 0.93)(f)
    if f.side:                                                 # a strip of tape across the bridge
        y = f.P[..., 1]
        tape = np.exp(-((y - 29.95) / 0.34) ** 6)
        col = mix(col, rgb("#e8dcc4") * (0.90 + 0.14 * noise3(f.P, 6, 3))[..., None], 0.95 * tape)
    if f.name == "down":
        x = (f.s - 0.5) * f.W
        col = mix(col, rgb("#4a2519"), 0.8 * np.exp(-((np.abs(x) - 0.27) / 0.13) ** 2))
    return col


def _buckle(f, col, alpha):
    px, py = (f.s - 0.5) * f.W, (0.5 - f.t) * f.H
    d = hexagon(px, py, 0.74)
    col = mix(col, rgb("#1c1712"), 0.75 * np.exp(-((d) / 0.10) ** 2))
    col = mix(col, rgb("#120f0c"), 0.9 * (1 - smooth(-0.06, 0.05, hexagon(px, py, 0.36))))
    return col, alpha


def _shoulder_stripe(f, col, alpha):
    y = f.top
    for c in (1.25, 1.95):
        k = np.exp(-((y - c) / 0.20) ** 6) * smooth(0.25, 0.45, noise3(f.P, 2.2, 57))
        col = mix(col, M.ORANGE, 0.92 * k)
    return col, alpha


# ------------------------------------------------------------------ player gear
def player_skeleton(m):
    """Bones named like the player's own, so worn parts follow every player movement."""
    B = m.bone
    B("root")
    B("waist", "root", (0, 12, 0))
    B("body", "waist", (0, 24, 0))
    B("head", "body", (0, 24, 0))
    B("rightArm", "body", (-5, 22, 0))
    B("rightItem", "rightArm", (-6, 15, 1))
    B("leftArm", "body", (5, 22, 0))
    B("leftItem", "leftArm", (6, 15, 1))
    B("rightLeg", "root", (-1.9, 12, 0))
    B("leftLeg", "root", (1.9, 12, 0))


def ghosts(m, *parts):
    """Invisible stand-ins for the player's body, only there to cast soft shadows."""
    box = {"head": ((-4, 24, -4), (8, 8, 8)), "body": ((-4, 12, -2), (8, 12, 4)),
           "rightArm": ((-8, 12, -2), (4, 12, 4)), "leftArm": ((4, 12, -2), (4, 12, 4)),
           "rightLeg": ((-3.9, 0, -2), (4, 12, 4)), "leftLeg": ((-0.1, 0, -2), (4, 12, 4))}
    for p in parts:
        m.cube(p, *box[p], None, ghost=True)


def build_gloves():
    m = Model("geometry.wallop.power_gloves", density=9, bounds=(4, 3, (0, 1.5, 0)))
    player_skeleton(m)
    ghosts(m, "rightArm")
    B, C = m.bone, m.cube
    steel = M.metal(rivets=True)
    brass = M.metal(M.BRASS, M.BRASS * 0.45, rgb("#f0d79a"))
    glove = M.leather(M.CHARCOAL * 1.2, M.CHARCOAL * 0.5, worn=0.4)
    B("rightGlove", "rightArm", (-6, 12, 0))
    C("rightGlove", (-8.65, 11.1, -2.65), (5.3, 4.4, 5.3), glove, skip=("up",))
    C("rightGlove", (-8.85, 10.4, -2.95), (5.7, 1.6, 3.9), steel)
    for i in range(4):
        C("rightGlove", (-8.76 + i * 1.42, 9.8, -2.72), (1.24, 0.9, 3.3),
          M.metal(M.STEEL_L * 0.75, M.STEEL_D, wear=1.0), skip=("up",))
    C("rightGlove", (-9.2, 11.6, -1.95), (0.75, 3.5, 3.9), M.metal(), mats={"east": core_plate(1.15)}, skip=("west",))
    C("rightGlove", (-7.6, 11.0, -3.45), (3.1, 1.65, 1.0), glove, skip=("south",))
    C("rightGlove", (-8.8, 15.2, -2.8), (5.6, 4.0, 5.6), steel,
      mats={k: panel() for k in ("north", "south", "east", "west")})
    C("rightGlove", (-9.05, 19.0, -3.05), (6.1, 1.35, 6.1), M.leather(M.NAVY * 1.35, M.NAVY_D))
    for z in (-1.95, 0.75):
        C("rightGlove", (-9.85, 14.5, z), (1.1, 4.8, 1.2), brass, skip=("west",))
    C("rightGlove", (-9.3, 15.7, -0.55), (0.55, 2.7, 1.1), M.glow(), skip=("west",))
    C("rightGlove", (-7.35, 16.0, -3.35), (2.7, 2.5, 0.65), M.metal(), mats={"north": core_plate(0.86)},
      skip=("south",))
    C("rightGlove", (-7.95, 15.9, 2.75), (3.9, 2.5, 0.7), vents(), skip=("north",))
    B("rightSleeve", "rightArm", (-6, 20, 0))
    C("rightSleeve", (-8.32, 19.6, -2.32), (4.64, 4.7, 4.64), M.cloth(M.NAVY, M.NAVY_D, seams=False))
    m.mirror(["rightGlove", "rightSleeve"])
    m.paint(512, 256)
    m.save(RP / "models/entity/wallop_gloves.geo.json", RP / "textures/entity/wallop/power_gloves.png")
    return m


def build_suit():
    m = Model("geometry.wallop.suit", density=5, bounds=(4, 3, (0, 1.5, 0)))
    player_skeleton(m)
    ghosts(m, "head", "body", "rightArm", "leftArm", "rightLeg", "leftLeg")
    B, C = m.bone, m.cube
    hr = M.hair()
    head = dict(tag="head", density=6)
    C("head", (-4.7, 31.1, -4.6), (9.4, 2.0, 9.3), hr, **head)
    C("head", (-4.62, 26.7, 3.6), (9.24, 5.2, 1.35), hr, **head)
    for x in (-4.85, 4.3):
        C("head", (x, 28.0, -1.2), (0.55, 3.4, 5.2), hr, skip=("west" if x < 0 else "east",), **head)
    C("head", (-3.9, 32.0, -5.75), (7.8, 2.1, 4.0), hr, rotation=(-15, 0, 0), pivot=(0, 32.6, -3), **head)
    for x, w, z, l, rx, rz, y in ((-4.2, 2.8, -3.8, 6.4, 15, 9, 32.7), (-1.6, 3.2, -4.2, 7.4, 19, 0, 33.0),
                                  (1.4, 2.8, -3.8, 6.4, 15, -9, 32.7), (-3.1, 2.6, 0.2, 5.4, 27, 6, 32.0),
                                  (0.5, 2.6, 0.2, 5.4, 27, -6, 32.0)):
        C("head", (x, y, z), (w, 1.55, l), hr, rotation=(rx, 0, rz), pivot=(x + w / 2, y, z), **head)
    C("head", (-4.76, 29.5, -4.76), (9.52, 1.6, 9.52), M.leather(M.ORANGE * 0.92, M.ORANGE_D, worn=0.4),
      skip=("up", "down"), **head)
    for sx in (-1, 1):
        C("head", (sx * 2.05 - 1.7, 29.15, -5.85), (3.4, 2.5, 1.25),
          M.leather(M.CHARCOAL * 1.1, M.CHARCOAL * 0.5), mats={"north": M.lens()}, skip=("south",), **head)
    C("head", (-0.45, 30.0, -5.55), (0.9, 0.8, 0.9), M.metal(M.BRASS, M.BRASS * 0.45, rgb("#f0d79a")),
      skip=("south",), **head)

    chest = dict(tag="chest")
    fit = ((0.95, 2.3), 12.0, 24.0, (-2.75, 20.5, 1.1), (0.0, 18.9, 2.4))
    coat, plain = jacket(*fit), jacket(*fit, hem=False)
    C("body", (-4, 12.3, -2), (8, 11.8, 4), coat, inflate=0.62, **chest)
    C("body", (-4.2, 18.2, -3.15), (8.4, 4.4, 0.6), plain, skip=("south",), **chest)
    C("body", (-4.3, 22.7, -3.25), (8.6, 1.5, 6.5), scarf(), **chest)
    C("body", (-4.75, 23.2, -2.9), (9.5, 1.25, 6.0), scarf(), **chest)
    C("body", (1.2, 21.7, -4.0), (2.4, 2.4, 1.2), scarf(), rotation=(0, 0, 14), pivot=(2.4, 22.9, -3.4), **chest)
    for n, x, w, y, l1, l2 in (("scarfA", 0.8, 3.0, 24.0, 6.0, 5.6), ("scarfB", -2.9, 2.8, 23.8, 4.4, 4.2)):
        cx = x + w / 2
        B(n + "1", "body", (cx, y, 3.2))
        C(n + "1", (x, y - l1, 3.2), (w, l1, 0.4), scarf(), skip=("down",), **chest)
        B(n + "2", n + "1", (cx, y - l1, 3.4))
        C(n + "2", (x, y - l1 - l2, 3.22), (w, l2 + 0.1, 0.36), scarf(True), skip=("up",), **chest)
    B("rightPad", "rightArm", (-5, 22, 0))
    C("rightPad", (-8.85, 21.5, -2.85), (5.1, 3.1, 5.7), M.metal(paint_coat=M.NAVY * 1.3, rivets=True, wear=0.9, chip=0.72),
      decal={"east": _shoulder_stripe}, **chest)
    C("rightPad", (-8.5, 20.6, -2.5), (4.7, 1.0, 5.0), M.leather(), skip=("up",), **chest)

    legs = dict(tag="legs")
    B("rightPants", "rightLeg", (-1.9, 12, 0))
    C("rightPants", (-3.9, 1.4, -2), (4, 10.6, 4), pants(), inflate=0.40, skip=("up",), **legs)
    C("rightPants", (-3.85, 5.0, -3.15), (3.7, 3.1, 1.0), M.metal(paint_coat=M.ORANGE, wear=0.95, rivets=True),
      skip=("south",), **legs)
    C("rightPants", (-4.95, 6.6, -1.5), (0.8, 3.0, 3.0), M.cloth(M.SLATE * 1.08, M.SLATE * 0.5), skip=("west",), **legs)
    C("body", (-4.72, 11.6, -2.72), (9.44, 1.6, 5.44), M.leather(), **legs)
    C("body", (-1.35, 11.3, -3.35), (2.7, 2.2, 0.8), M.metal(M.BRASS, M.BRASS * 0.45, rgb("#f0d79a")),
      decal={"north": _buckle}, skip=("south",), **legs)
    C("body", (-5.8, 9.9, -1.6), (1.35, 3.0, 3.2), M.leather(rgb("#6b4629"), M.LEATHER_D), skip=("west",), **legs)

    boots = dict(tag="boots")
    B("rightShoe", "rightLeg", (-1.9, 0, 0))
    C("rightShoe", (-4.55, 0.9, -2.65), (4.45, 4.6, 5.3), laces(), **boots)
    C("rightShoe", (-4.7, 4.3, -2.8), (4.62, 0.9, 5.6), M.leather(M.LEATHER * 1.2, M.LEATHER_D), **boots)
    C("rightShoe", (-4.55, 0.5, -4.2), (4.45, 2.0, 6.8), boot_leather(), **boots)
    C("rightShoe", (-4.7, -0.02, -4.4), (4.62, 0.72, 7.15), M.rubber(tread=True), **boots)
    C("rightShoe", (-4.65, 0.6, -4.6), (4.57, 1.6, 1.8), M.metal(wear=1.0), skip=("south", "down"), **boots)
    m.mirror(["rightPad", "rightPants", "rightShoe"])
    m.paint(512, 256)
    m.save(RP / "models/entity/wallop_suit.geo.json", RP / "textures/entity/wallop/suit.png",
           parts={t: "geometry.wallop.suit_" + t for t in ("head", "chest", "legs", "boots")})
    return m


def run(name):
    m = globals()[name]()
    n = sum(len([c for c in b.cubes if not c.ghost]) for b in m.bones.values())
    return f"{m.identifier}: {n} cubes, texture {m.size[0]}x{m.size[1]}, rows used {m.used}"


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(3) as pool:
        print("\n".join(pool.map(run, ("build_max", "build_gloves", "build_suit"))))
