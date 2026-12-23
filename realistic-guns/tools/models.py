"""Gun models, described in real-world centimetres.

Axes (right-handed): +x = shooter's right, +y = up, -z = towards the muzzle.
The origin of every gun is the top of the pistol grip (where the hand sits).
"""
import math


class Part:
    __slots__ = ("bone", "a", "b", "mat", "rot", "piv", "tag")

    def __init__(self, bone, a, b, mat, rot=None, piv=None, tag=None):
        self.bone, self.mat, self.tag = bone, mat, tag
        self.a = [min(p, q) for p, q in zip(a, b)]
        self.b = [max(p, q) for p, q in zip(a, b)]
        self.rot, self.piv = rot, piv


class Gun:
    def __init__(self, gid, name, scale):
        self.id, self.name, self.scale = gid, name, scale
        self.parts = []
        self.pivots = {}
        self.muzzle = (0, 0, -20)
        self.sight_y = 5.0
        self.fore = (0, 0, -30)      # left-hand position
        self.mag_at = (0, -6, -12)   # where the left hand grabs the magazine
        self.bolt_at = (2, 4, -10)   # where the left hand grabs the charging handle

    # -- primitives ---------------------------------------------------------
    def box(self, x, y, z, mat, bone="body", rot=None, piv=None, tag=None):
        """x, y, z are (from, to) pairs. A single number for x means +-x."""
        if not isinstance(x, tuple):
            x = (-x, x)
        self.parts.append(Part(bone, (x[0], y[0], z[0]), (x[1], y[1], z[1]), mat, rot, piv, tag))

    def pair(self, x, y, z, mat, bone="body", **k):
        """Same box mirrored on both sides."""
        self.box(x, y, z, mat, bone, **k)
        self.box((-x[1], -x[0]), y, z, mat, bone, **k)

    def tube(self, cx, cy, r, z, mat, bone="body", hi=True):
        """Octagonal cylinder along z."""
        t = r * math.tan(math.radians(22.5))
        c = (cx, cy, (z[0] + z[1]) / 2)
        for ang in ((0, 45, 90, 135) if hi else (0, 90)):
            self.box((cx - r, cx + r), (cy - t, cy + t), z, mat, bone,
                     rot=(0, 0, ang) if ang else None, piv=c, tag="tube")


def glock17():
    g = Gun("glock17", "Glock 17", 1.55)
    P, S, D = "polymer", "slide", "steel_dark"
    # frame
    g.box(1.35, (-1.0, 0.6), (-11.6, 4.0), P)
    g.box(1.2, (-1.9, -1.0), (-11.2, -5.4), P, tag="rail")
    g.box(1.45, (-10.2, -0.4), (-1.9, 3.3), "polymer_grip", rot=(-17, 0, 0), piv=(0, 0, 0))
    g.box(1.1, (-0.4, 1.0), (3.4, 5.0), P)                       # beaver tail
    # trigger guard
    g.box(0.55, (-4.4, -3.8), (-7.2, -1.2), P)
    g.box(0.55, (-4.2, -1.0), (-7.8, -7.1), P)
    g.box(0.3, (-3.4, -0.9), (-4.6, -3.9), D, rot=(14, 0, 0), piv=(0, -1, -4.2))
    # slide (moves)
    g.box(1.35, (0.6, 3.3), (-12.8, 5.0), S, "slide", tag="serr")
    g.box(1.05, (3.3, 3.65), (-12.6, 4.9), S, "slide")
    g.box((0.75, 1.42), (2.1, 3.4), (-5.2, -1.6), "brass_dark", "slide")   # ejection port
    g.box((-0.95, -0.35), (3.65, 4.35), (3.6, 4.5), D, "slide")
    g.box((0.35, 0.95), (3.65, 4.35), (3.6, 4.5), D, "slide")
    g.box(0.95, (3.65, 3.85), (3.6, 4.5), D, "slide")
    g.pair((0.45, 0.8), (3.9, 4.2), (4.48, 4.56), "white", "slide")
    g.box(0.22, (3.65, 4.35), (-12.0, -11.3), D, "slide")
    g.box(0.14, (4.0, 4.3), (-11.32, -11.26), "white", "slide")
    # barrel
    g.tube(0, 2.0, 0.75, (-13.3, -6), "steel", hi=True)
    g.box(0.42, (1.6, 2.4), (-13.34, -13.28), "black")
    # magazine
    g.box(1.15, (-10.9, -0.8), (-1.3, 2.7), "steel_dark", "mag", rot=(-17, 0, 0), piv=(0, 0, 0))
    g.box(1.5, (-11.3, -10.2), (-2.1, 3.4), P, "mag", rot=(-17, 0, 0), piv=(0, 0, 0))
    g.pivots = {"slide": (0, 2, 0), "mag": (0, -6, 1)}
    g.muzzle, g.sight_y = (0, 2.0, -13.5), 4.35
    g.fore, g.mag_at, g.bolt_at = (-1.4, -4.6, 0.6), (0, -11, 3.2), (0, 3.4, 3)
    return g


def deagle():
    g = Gun("deagle", "Desert Eagle", 1.5)
    M, D = "steel", "steel_dark"
    g.box(1.6, (-1.4, 1.0), (-14.5, 4.2), M)
    g.box(1.5, (-10.4, -0.6), (-2.2, 3.4), "polymer_grip", rot=(-14, 0, 0), piv=(0, 0, 0))
    g.box(1.2, (0.2, 2.6), (4.0, 5.2), M)
    g.box(0.45, (2.4, 4.0), (4.6, 6.0), D, "slide", rot=(-25, 0, 0), piv=(0, 2.4, 5))  # hammer
    g.box(0.6, (-4.9, -4.2), (-8.2, -1.6), M)
    g.box(0.6, (-4.7, -1.2), (-8.9, -8.1), M)
    g.box(0.3, (-3.8, -1.2), (-5.4, -4.6), D, rot=(14, 0, 0), piv=(0, -1.2, -5))
    # barrel (fixed, triangular top with rib)
    g.box(1.6, (1.0, 3.6), (-19.4, -6.8), M)
    g.box(1.15, (3.6, 4.7), (-19.4, -6.8), M)
    g.box(0.7, (4.7, 5.1), (-19.2, -6.8), D, tag="rail")
    g.box(0.68, (2.0, 3.4), (-19.46, -19.38), "black")
    g.box(1.3, (-0.6, 1.0), (-18.6, -14.5), M)
    # slide
    g.box(1.68, (1.0, 4.0), (-6.7, 4.9), M, "slide", tag="serr")
    g.box(1.2, (4.0, 4.8), (-6.7, 4.7), M, "slide")
    g.pair((1.6, 1.8), (1.4, 2.6), (-13.5, -6.7), M, "slide")
    g.box((0.9, 1.75), (2.8, 4.3), (-6.0, -1.6), "brass_dark", "slide")
    g.box((-1.0, -0.38), (4.8, 5.7), (3.6, 4.5), D, "slide")
    g.box((0.38, 1.0), (4.8, 5.7), (3.6, 4.5), D, "slide")
    g.box(1.0, (4.8, 5.05), (3.6, 4.5), D, "slide")
    g.box(0.25, (5.1, 5.7), (-18.8, -17.8), D)
    g.box(0.16, (5.35, 5.65), (-17.82, -17.74), "red")
    g.box(1.2, (-10.8, -0.8), (-1.6, 2.8), D, "mag", rot=(-14, 0, 0), piv=(0, 0, 0))
    g.box(1.55, (-11.3, -10.3), (-2.3, 3.5), D, "mag", rot=(-14, 0, 0), piv=(0, 0, 0))
    g.pivots = {"slide": (0, 2, 0), "mag": (0, -6, 1)}
    g.muzzle, g.sight_y = (0, 2.7, -19.8), 5.7
    g.fore, g.mag_at, g.bolt_at = (-1.5, -4.9, 0.6), (0, -11, 3.2), (0, 4.2, 3)
    return g


def mp5():
    g = Gun("mp5", "MP5A3", 1.3)
    B, P, D = "steel_blued", "polymer", "steel_dark"
    g.box(1.7, (0.0, 3.0), (-19.5, 5.0), B, tag="panel")
    g.tube(0, 3.5, 1.55, (-37, 5.0), B)
    g.box(1.35, (-1.6, 0.2), (-7.5, 5.2), P)
    g.box(1.35, (-10.4, -1.0), (0.2, 4.0), "polymer_grip", rot=(-16, 0, 0), piv=(0, 0, 0))
    g.box(0.5, (-4.8, -4.2), (-6.4, 0.6), P)
    g.box(0.5, (-4.6, -1.0), (-7.1, -6.3), P)
    g.box(0.3, (-3.9, -1.2), (-3.2, -2.4), D, rot=(14, 0, 0), piv=(0, -1.2, -2.8))
    # magazine well + curved magazine
    g.box(1.75, (-2.6, 0.4), (-18.8, -12.6), B)
    for i, (y, z, r) in enumerate(((-7.5, 0.0, 0), (-12.8, -0.35, 5), (-18.0, -1.2, 10))):
        g.box(1.1, (y, y + 5.8), (-17.9 + z, -13.6 + z), D, "mag", rot=(r, 0, 0), piv=(0, y + 5, -15.7 + z), tag="ribs")
    g.box(1.3, (-18.9, -17.8), (-19.6, -14.7), D, "mag", rot=(10, 0, 0), piv=(0, -13, -16.9))
    # handguard
    g.box(2.1, (-0.6, 3.1), (-36, -20), P, tag="ribs")
    g.box(1.8, (-1.3, -0.6), (-35, -21), P)
    g.box(1.7, (3.1, 3.9), (-36, -20), P)
    # barrel
    g.tube(0, 1.7, 0.85, (-43.5, -36), D)
    g.tube(0, 1.7, 1.15, (-41.5, -39.5), D)
    g.box(0.45, (1.25, 2.15), (-43.56, -43.4), "black")
    # front hooded sight
    g.box(0.75, (4.8, 5.6), (-36.6, -34.4), B)
    g.pair((0.95, 1.3), (5.5, 8.3), (-36.4, -34.8), B)
    g.box(1.3, (8.2, 8.6), (-36.4, -34.8), B)
    g.box(0.18, (5.5, 7.1), (-35.8, -35.3), D)
    # rear drum
    g.box(1.0, (4.8, 5.8), (-1.6, 2.0), B)
    g.pair((0.55, 1.05), (5.8, 7.6), (-0.6, 1.0), D)
    g.box(0.6, (5.8, 6.15), (-0.6, 1.0), D)
    # charging handle (left, forward)
    g.box((-3.6, -1.2), (3.6, 4.5), (-32.2, -31.0), D, "slide")
    g.box((1.4, 1.75), (1.4, 2.9), (-13.5, -8.4), "brass_dark")
    # retractable stock
    g.pair((1.3, 1.75), (1.3, 2.5), (5.0, 25.5), D)
    g.box(1.75, (0.2, 4.9), (4.8, 6.6), P)
    g.box(1.6, (-7.5, 4.6), (25.0, 27.2), "rubber", rot=(4, 0, 0), piv=(0, 0, 25))
    g.pivots = {"slide": (0, 4, -31), "mag": (0, -3, -15.7)}
    g.muzzle, g.sight_y = (0, 1.7, -44), 7.1
    g.fore, g.mag_at, g.bolt_at = (0, -1.6, -28), (0, -10, -16.5), (-3.2, 4.0, -31.6)
    return g


def ak47():
    g = Gun("ak47", "AK-47", 1.18)
    R, W, D = "steel_blued", "wood", "steel_dark"
    g.box(1.65, (-0.4, 4.2), (-20, 6), R, tag="panel")
    g.box(1.5, (4.2, 5.7), (-17.6, 5.6), "steel_dark", tag="ribs")
    g.box(1.05, (5.7, 6.4), (-17.4, 5.2), "steel_dark", tag="ribs")
    g.box((1.4, 1.75), (3.6, 5.3), (-13.2, -7.0), "steel")                      # bolt carrier window
    g.box((1.5, 3.3), (4.0, 4.8), (-13.4, -12.2), D, "slide")                   # charging handle
    g.box((1.65, 1.85), (2.0, 3.0), (-7.5, 3.5), D, rot=(-7, 0, 0), piv=(1.7, 2.5, 3))   # selector
    # rear sight
    g.box(1.3, (4.2, 6.8), (-23.6, -17.8), R)
    g.box(0.85, (6.8, 7.4), (-23, -18.6), D)
    g.pair((0.42, 0.95), (7.4, 8.3), (-19.6, -18.6), D)
    # furniture
    g.box(1.55, (4.6, 7.0), (-36.5, -23.6), W, tag="grain")
    g.box(2.05, (-0.2, 3.9), (-37, -20.0), W, tag="grain")
    g.box(1.75, (3.9, 4.6), (-37, -20.6), W, tag="grain")
    g.box(1.75, (-0.9, -0.2), (-34, -22), W, tag="grain")
    g.box(1.9, (0.2, 6.6), (-38.4, -36.8), R)
    # barrel, gas system, front sight, brake
    g.tube(0, 2.4, 0.8, (-55, -36), D)
    g.tube(0, 5.6, 0.75, (-42, -37), D)
    g.box(1.0, (1.6, 6.4), (-44, -41), R)
    g.box(0.85, (1.4, 5.4), (-53.2, -49.8), R)
    g.box(0.5, (5.4, 6.9), (-52.4, -50.8), R)
    g.pair((0.75, 1.1), (6.2, 9.0), (-52.4, -50.8), R)
    g.box(1.1, (5.9, 6.4), (-52.4, -50.8), R)
    g.box(0.17, (6.9, 8.2), (-51.9, -51.3), D)
    g.tube(0, 2.4, 1.05, (-57.6, -54.4), D)
    g.box(0.5, (1.9, 2.9), (-57.66, -57.5), "black")
    g.box(0.25, (-0.2, 0.3), (-52, -38), "steel")                               # cleaning rod
    # grip, trigger
    g.box(1.3, (-10.4, 0.4), (-0.4, 3.6), "wood_dark", rot=(-20, 0, 0), piv=(0, 0, 0.5), tag="grain")
    g.box(0.45, (-4.6, -4.1), (-7.6, -0.4), D)
    g.box(0.45, (-4.4, -0.2), (-8.2, -7.5), D)
    g.box(0.3, (-3.6, -0.4), (-4.4, -3.6), D, rot=(16, 0, 0), piv=(0, -0.4, -4))
    # curved 30-round magazine
    segs = ((-5.6, 0.0, 6), (-10.6, -0.9, 14), (-15.2, -2.7, 24), (-19.4, -5.2, 33))
    for y, z, r in segs:
        g.box(1.2, (y, y + 5.9), (-15.6 + z, -9.0 + z), "steel_blued", "mag", rot=(r, 0, 0),
              piv=(0, y + 5.2, -12.3 + z), tag="ribs")
    g.box(1.35, (-20.1, -19.2), (-21.2, -13.9), D, "mag", rot=(33, 0, 0), piv=(0, -14.2, -17.5))
    # stock
    g.box(1.5, (-1.2, 3.8), (5.6, 13), W, rot=(5, 0, 0), piv=(0, 3.8, 5.6), tag="grain")
    g.box(1.6, (-3.4, 3.8), (12, 20), W, rot=(5, 0, 0), piv=(0, 3.8, 5.6), tag="grain")
    g.box(1.65, (-5.6, 3.8), (19, 31.4), W, rot=(5, 0, 0), piv=(0, 3.8, 5.6), tag="grain")
    g.box(1.6, (-5.7, 3.7), (31.2, 32.2), R, rot=(5, 0, 0), piv=(0, 3.8, 5.6))
    g.pivots = {"slide": (0, 4.4, -12), "mag": (0, 0, -9.5)}
    g.muzzle, g.sight_y = (0, 2.4, -58), 8.2
    g.fore, g.mag_at, g.bolt_at = (0, -1.4, -28), (0, -9, -14), (3.0, 4.4, -12.8)
    return g


def m4a1():
    g = Gun("m4a1", "M4A1", 1.2)
    A, P, D = "alloy", "polymer", "steel_dark"
    g.box(1.5, (-0.6, 2.4), (-17, 4.6), A, tag="panel")                         # lower
    g.box(1.65, (-3.6, 1.2), (-17, -10.2), A)                                   # mag well
    g.box(1.6, (2.4, 5.4), (-19.6, 4.6), A, tag="panel")                        # upper
    g.box((1.5, 1.8), (2.8, 4.4), (-13.4, -8.0), "steel")                       # ejection port
    g.tube((2.0), 3.4, 0.55, (1.0, 3.2), D, hi=False)                            # forward assist
    g.box(1.1, (5.4, 6.2), (-19.6, 4.0), D, tag="rail")
    g.box(1.6, (4.4, 5.3), (4.4, 5.8), D, "slide")                              # charging handle
    # quad-rail handguard
    g.box(1.75, (1.5, 5.4), (-38, -19.6), A, tag="holes")
    g.box(1.1, (5.4, 6.2), (-38, -19.6), D, tag="rail")
    g.box(1.1, (0.7, 1.5), (-38, -19.6), D, tag="rail")
    g.pair((1.75, 2.4), (2.6, 4.4), (-38, -19.6), D, tag="rail")
    # vertical foregrip
    g.box(1.0, (-7.4, 0.8), (-31.6, -28.6), "polymer_grip")
    g.box(1.15, (-0.2, 0.9), (-33, -27.4), P)
    # barrel
    g.tube(0, 3.4, 0.75, (-50, -37), D)
    g.box(0.9, (2.3, 6.0), (-42.6, -40), D)
    g.tube(0, 3.4, 1.05, (-54.2, -49.6), D)
    g.box(0.5, (2.9, 3.9), (-54.26, -54.1), "black")
    # grip, trigger
    g.box(1.25, (-10.2, -0.4), (-0.6, 3.4), "polymer_grip", rot=(-20, 0, 0), piv=(0, 0, 0.5))
    g.box(0.5, (-4.4, -3.8), (-9.6, -0.8), A)
    g.box(0.3, (-3.4, -0.6), (-4.8, -4.0), D, rot=(14, 0, 0), piv=(0, -0.6, -4.4))
    # STANAG magazine
    g.box(1.15, (-8.8, -1.0), (-16.4, -10.8), "alloy", "mag", tag="ribs")
    g.box(1.15, (-15.2, -8.0), (-16.6, -11.0), "alloy", "mag", rot=(9, 0, 0), piv=(0, -8.2, -13.7), tag="ribs")
    g.box(1.3, (-15.9, -15.0), (-16.9, -10.7), D, "mag", rot=(9, 0, 0), piv=(0, -8.2, -13.7))
    # buffer tube + stock
    g.tube(0, 3.6, 1.35, (4.6, 17), D)
    g.box(1.6, (1.6, 5.2), (11, 26.5), P, tag="ribs")
    g.box(1.45, (-2.4, 1.8), (17.0, 26.5), P)
    g.box(1.45, (-5.8, -2.2), (22.0, 26.5), P)
    g.box(1.65, (-6.4, 5.2), (26.2, 27.6), "rubber")
    # holographic sight
    g.box(1.35, (6.2, 7.4), (-9.5, 0.0), P)
    g.pair((1.55, 1.95), (7.0, 11.6), (-7.0, -3.0), P)
    g.box(1.95, (11.4, 11.9), (-7.0, -3.0), P)
    g.box(1.95, (6.9, 7.4), (-7.0, -3.0), P)
    g.box(0.62, (8.78, 10.02), (-75.1, -75.0), "dot", "glow")
    g.pivots = {"slide": (0, 4.8, 5), "mag": (0, -2, -13.6)}
    g.muzzle, g.sight_y = (0, 3.4, -54.6), 9.4
    g.fore, g.mag_at, g.bolt_at = (0, -3.4, -30), (0, -9, -13.8), (0, 5.0, 6)
    return g


def r870():
    g = Gun("r870", "Remington 870", 1.15)
    B, W, D = "steel_blued", "wood", "steel_dark"
    g.box(1.6, (0.0, 5.0), (-16, 6), B, tag="panel")
    g.box(1.2, (5.0, 5.6), (-16, 4), B)
    g.box((1.4, 1.72), (2.6, 4.4), (-11, -4), "steel")
    g.box(0.9, (-0.6, 0.2), (-13, -4), D)                                        # loading gate
    g.tube(0, 4.2, 1.15, (-66, -16), B)
    g.box(0.75, (3.45, 4.95), (-66.08, -65.9), "black")
    g.tube(0, 1.5, 1.2, (-50, -16), B)
    g.tube(0, 1.5, 1.35, (-52.5, -49.5), D)
    g.box(1.35, (0.6, 5.6), (-49.6, -48.0), D)
    g.box(0.3, (5.3, 6.6), (-65, -63.6), D)
    g.box(0.2, (6.0, 6.5), (-63.65, -63.55), "red")
    g.pair((0.42, 0.95), (5.6, 6.7), (-6, -4.8), D)
    g.box(0.95, (5.6, 5.9), (-6, -4.8), D)
    # pump fore-end (moves)
    g.box(2.05, (-0.4, 3.1), (-38, -22), W, "pump", tag="ribs")
    g.box(1.6, (-1.0, -0.4), (-37, -23), W, "pump", tag="grain")
    g.pair((1.4, 1.62), (1.2, 2.2), (-22, -12), D, "pump")
    # trigger
    g.box(0.5, (-4.6, -4.0), (-7.4, 0.6), D)
    g.box(0.5, (-4.4, 0), (-8.0, -7.3), D)
    g.box(0.3, (-3.6, 0), (-4.2, -3.4), D, rot=(14, 0, 0), piv=(0, 0, -3.8))
    # stock with semi-pistol grip
    g.box(1.45, (-3.4, 3.4), (4.5, 9.5), W, rot=(-22, 0, 0), piv=(0, 2, 6), tag="grain")
    g.box(1.55, (-4.6, 3.2), (8, 19), W, rot=(7, 0, 0), piv=(0, 3.2, 8), tag="grain")
    g.box(1.7, (-7.4, 3.2), (17, 34), W, rot=(6, 0, 0), piv=(0, 3.2, 8), tag="grain")
    g.box(1.65, (-7.6, 3.1), (33.8, 35.6), "rubber", rot=(6, 0, 0), piv=(0, 3.2, 8))
    # shell carried by the left hand while reloading
    g.tube(0, -4.0, 0.95, (-13.6, -8.6), "shell_red", "mag")
    g.tube(0, -4.0, 1.0, (-8.6, -7.0), "brass", "mag")
    g.pivots = {"pump": (0, 1.5, -30), "slide": (0, 3, -8), "mag": (0, -4, -10)}
    g.muzzle, g.sight_y = (0, 4.2, -66.5), 6.6
    g.fore, g.mag_at, g.bolt_at = (0, -1.6, -30), (0, -5, -10), (0, -1.6, -30)
    return g


def awm():
    g = Gun("awm", "AWM Sniper", 1.12)
    G, D, B = "polymer_green", "steel_dark", "steel_blued"
    # chassis stock
    g.box(1.9, (-1.6, 2.4), (-42, 6), G, tag="panel")
    g.box(1.6, (-2.4, -1.6), (-40, -18), G)
    g.box(1.75, (-2.4, 4.6), (5.5, 32), G, tag="panel")
    g.box(1.6, (-7.8, -2.0), (20, 32), G)
    g.box(1.5, (4.6, 6.2), (12, 27), G)
    g.box(1.8, (-8.0, 5.0), (32, 34.2), "rubber")
    g.box(1.4, (-10.6, -1.0), (0, 4.2), "polymer_grip", rot=(-14, 0, 0), piv=(0, 0, 1))
    g.box(1.3, (-9.5, -1.5), (6.8, 9.6), G, rot=(-10, 0, 0), piv=(0, -1.5, 8))
    # action
    g.tube(0, 3.8, 1.55, (-19, 6), B)
    g.box((1.2, 1.6), (3.2, 4.9), (-12.5, -4.0), "steel")
    # barrel with muzzle brake
    g.tube(0, 3.8, 1.2, (-62, -19), B)
    g.tube(0, 3.8, 1.0, (-76, -62), B)
    g.box(1.6, (2.6, 5.0), (-83, -76), D, tag="holes")
    g.box(0.55, (3.25, 4.35), (-83.08, -82.9), "black")
    # bolt handle (moves)
    g.box((1.4, 4.6), (3.0, 3.9), (1.6, 2.6), "steel", "slide", rot=(0, 0, -28), piv=(1.4, 3.6, 2))
    g.box((4.2, 5.8), (0.8, 2.4), (1.2, 3.0), "steel", "slide")
    g.tube(0, 3.8, 1.0, (4, 8.2), "steel", "slide")
    # trigger + magazine
    g.box(0.5, (-5.0, -4.4), (-7.0, 0.4), D)
    g.box(0.5, (-4.8, -1.4), (-7.6, -6.9), D)
    g.box(0.3, (-4.0, -1.4), (-3.6, -2.8), D, rot=(14, 0, 0), piv=(0, -1.4, -3.2))
    g.box(1.3, (-7.2, -1.0), (-16.2, -8.4), D, "mag", tag="ribs")
    g.box(1.45, (-7.8, -7.0), (-16.5, -8.1), D, "mag")
    # bipod, folded forward
    g.box(2.2, (-3.2, -1.8), (-41, -38), D)
    g.pair((1.3, 2.2), (-3.4, -2.4), (-62, -40), D, rot=(2, 0, 0), piv=(0, -3, -40))
    # rail + scope
    g.box(1.0, (5.2, 6.0), (-18, 3.5), D, tag="rail")
    g.pair((0.5, 1.4), (6.0, 8.4), (-14.5, -12.0), D)
    g.pair((0.5, 1.4), (6.0, 8.4), (-2.5, 0.0), D)
    g.tube(0, 9.6, 1.5, (-21, 7), "alloy")
    g.tube(0, 9.6, 2.7, (-31, -21), "alloy")
    g.tube(0, 9.6, 2.15, (6.5, 13), "alloy")
    g.box(1.9, (7.9, 11.3), (-31.1, -31.0), "glass")
    g.box(1.5, (8.2, 11.0), (13.0, 13.1), "glass")
    g.box(0.95, (10.8, 13.0), (-8.6, -6.0), D, tag="serr")
    g.box((1.2, 3.3), (8.7, 10.5), (-8.6, -6.0), D, tag="serr")
    g.pivots = {"slide": (0, 3.8, 2), "mag": (0, -3, -12.3)}
    g.muzzle, g.sight_y = (0, 3.8, -83.4), 9.6
    g.fore, g.mag_at, g.bolt_at = (0, -3.0, -27), (0, -8, -12.3), (5.0, 1.6, 2)
    return g


def m249():
    g = Gun("m249", "M249 SAW", 1.12)
    B, P, D = "steel_blued", "polymer", "steel_dark"
    g.box(2.1, (-0.6, 4.4), (-26, 8), B, tag="panel")
    g.box(1.9, (4.4, 6.6), (-20, 4), D, tag="ribs")                              # feed cover
    g.box(1.1, (6.6, 7.4), (-18, 2), D, tag="rail")
    g.box((-3.4, -1.9), (1.8, 5.0), (-17, -9), D)                               # feed tray
    g.box((2.0, 2.3), (1.0, 2.8), (-14, -8), "steel")
    g.box((2.0, 4.2), (2.6, 3.5), (-3.0, -1.4), D, "slide")
    # belt of cartridges running into the tray
    for i in range(5):
        y = 3.9 - i * 1.45
        x = -3.6 - math.sin(i / 4 * math.pi) * 0.9
        g.tube(x, y, 0.55, (-15.5, -10.5), "brass", "mag", hi=False)
        g.box((x - 0.28, x + 0.28), (y - 0.28, y + 0.28), (-17.3, -15.5), "copper", "mag")
    # ammo box
    g.box(3.4, (-12.4, -1.0), (-19.6, -7.4), "polymer_green", "mag", tag="panel")
    g.box(3.6, (-2.0, -0.8), (-19.8, -7.2), "polymer_green", "mag")
    # handguard, barrel, gas tube
    g.box(2.1, (-0.8, 3.6), (-44, -26), P, tag="ribs")
    g.box(1.5, (3.6, 5.4), (-42, -26), D, tag="holes")
    g.tube(0, 3.0, 1.05, (-70, -42), D)
    g.tube(0, 0.6, 0.9, (-52, -44), D)
    g.box(1.2, (-0.4, 4.2), (-54, -51), B)
    g.tube(0, 3.0, 1.3, (-74.5, -69.5), D)
    g.box(0.55, (2.45, 3.55), (-74.56, -74.4), "black")
    # carry handle
    g.box((1.4, 2.2), (5.0, 8.4), (-30.5, -28.5), D)
    g.box((1.2, 2.6), (8.0, 9.6), (-36.5, -26.5), P)
    # sights
    g.box(0.5, (4.2, 7.8), (-54, -52.2), B)
    g.pair((0.75, 1.1), (7.6, 10.6), (-54, -52.2), B)
    g.box(1.1, (7.4, 7.9), (-54, -52.2), B)
    g.box(0.17, (7.9, 9.7), (-53.4, -52.8), D)
    g.pair((0.5, 1.15), (7.4, 9.9), (-1.0, 0.4), D)
    g.box(0.6, (7.4, 7.9), (-1.0, 0.4), D)
    # grip and trigger
    g.box(1.35, (-10.8, -0.4), (0.4, 4.4), "polymer_grip", rot=(-16, 0, 0), piv=(0, 0, 1))
    g.box(0.5, (-5.0, -4.4), (-6.4, 0.6), D)
    g.box(0.5, (-4.8, -0.4), (-7.0, -6.3), D)
    g.box(0.3, (-4.0, -0.6), (-3.2, -2.4), D, rot=(14, 0, 0), piv=(0, -0.6, -2.8))
    # stock
    g.box(1.7, (0.2, 4.4), (8, 31), P, tag="panel")
    g.box(1.55, (-3.0, 0.6), (19, 31), P)
    g.box(1.55, (-6.8, -2.8), (25, 31), P)
    g.box(1.8, (-7.6, 4.8), (30.6, 32.6), "rubber")
    # bipod folded
    g.pair((1.5, 2.3), (-2.2, -1.4), (-66, -46), D)
    g.box(2.3, (-2.2, 0.2), (-47.5, -45), D)
    g.pivots = {"slide": (0, 3, -2), "mag": (0, -4, -13)}
    g.muzzle, g.sight_y = (0, 3.0, -75), 9.7
    g.fore, g.mag_at, g.bolt_at = (0, -1.8, -35), (0, -12, -13.5), (3.6, 3.0, -2.2)
    return g


def rpg7():
    g = Gun("rpg7", "RPG-7", 1.12)
    B, W, D, G = "steel_blued", "wood", "steel_dark", "polymer_green"
    Y = 6.2                                                                      # tube axis above the grip
    g.tube(0, Y, 2.1, (-34, 38), B)
    g.tube(0, Y, 2.5, (-35.5, -33), D)
    g.tube(0, Y, 2.9, (-2, 22), W)                                               # wooden heat guard
    g.tube(0, Y, 3.0, (-3, -1.6), D)
    g.tube(0, Y, 3.0, (21.6, 23), D)
    g.tube(0, Y, 2.9, (38, 41), D)                                               # flared exhaust
    g.tube(0, Y, 3.8, (41, 44), D)
    g.tube(0, Y, 4.6, (44, 47.5), D)
    g.box(2.4, (Y - 2.4, Y + 2.4), (47.4, 47.6), "black")
    g.box(1.2, (0.0, 4.4), (-7, 4), D)                                           # trigger housing
    g.box(1.25, (-10.2, 0.4), (-0.6, 3.4), "wood_dark", rot=(-16, 0, 0), piv=(0, 0, 0), tag="grain")
    g.box(0.45, (-4.4, -3.9), (-7.0, -0.6), D)
    g.box(0.45, (-4.2, 0.2), (-7.6, -6.9), D)
    g.box(0.3, (-3.4, 0), (-4.2, -3.4), D, rot=(14, 0, 0), piv=(0, 0, -3.8))
    g.box(1.2, (-7.0, 4.4), (15.5, 19.2), "wood_dark", rot=(-10, 0, 0), piv=(0, 4, 17), tag="grain")   # rear grip
    g.box(0.5, (8.2, 13.0), (-22.6, -21.6), D)                                   # iron sights
    g.pair((0.7, 1.1), (11.0, 13.8), (-22.6, -21.6), D)
    g.box(1.1, (10.6, 11.2), (-22.6, -21.6), D)
    g.box(0.8, (8.2, 11.4), (-6.0, -4.8), D)
    g.pair((0.45, 1.1), (11.0, 13.6), (-6.0, -4.8), D)
    g.box((-3.4, -1.8), (6.4, 9.6), (-14, -7), D, tag="panel")                   # optic bracket
    # PG-7 warhead (the "magazine": gone after firing, slides back in on reload)
    for r, z in ((1.2, (-36.5, -34)), (2.1, (-39.5, -36.5)), (3.3, (-43, -39.5)), (4.3, (-53, -43)),
                 (3.6, (-57.5, -53)), (2.7, (-61.5, -57.5)), (1.8, (-65, -61.5)), (1.1, (-67.5, -65))):
        g.tube(0, Y, r, z, G, "mag")
    g.tube(0, Y, 4.36, (-48.6, -47.2), "brass_dark", "mag")
    g.tube(0, Y, 0.8, (-69.5, -67.5), "steel", "mag")
    g.pivots = {"mag": (0, Y, -50), "slide": (0, Y, 0)}
    g.muzzle, g.sight_y = (0, Y, -36), 12.9
    g.fore, g.mag_at, g.bolt_at = (0, 2.4, -20), (0, 1.6, -46), (0, 2.0, -30)
    return g


def all_guns():
    return [glock17(), deagle(), mp5(), ak47(), m4a1(), r870(), awm(), m249(), rpg7()]


# --------------------------------------------------------------------------
# Ammunition (icons only) - rendered from little 3D cartridges
def ammo_models():
    out = []

    def rifle(gid, name, length, r, neck, tip, case="brass", bullet="copper"):
        g = Gun(gid, name, 1.0)
        for k, ox in enumerate((-r * 2.5, 0, r * 2.5)):
            oz = (0.0, -0.6, 0.0)[k] * r
            L = length
            g.tube(ox, 0, r, (-L * 0.55 + oz, L * 0.42 + oz), case)
            g.tube(ox, 0, r * 1.06, (L * 0.42 + oz, L * 0.5 + oz), "brass_dark")
            g.tube(ox, 0, r * neck, (-L * 0.68 + oz, -L * 0.55 + oz), case)
            g.tube(ox, 0, r * neck * 0.92, (-L * 0.9 + oz, -L * 0.68 + oz), bullet)
            g.tube(ox, 0, r * neck * 0.5, (-L * tip + oz, -L * 0.9 + oz), bullet)
        out.append(g)

    rifle("ammo_9mm", "9mm Rounds", 3.6, 0.62, 0.98, 1.06)
    rifle("ammo_50ae", ".50 AE Rounds", 4.4, 0.85, 0.98, 1.05)
    rifle("ammo_556", "5.56mm Rounds", 6.6, 0.58, 0.66, 1.1, bullet="tip_green")
    rifle("ammo_762", "7.62mm Rounds", 6.0, 0.72, 0.72, 1.12, case="steel_lacquer")
    rifle("ammo_338", ".338 Lapua Rounds", 9.2, 0.9, 0.66, 1.08)
    g = Gun("ammo_12g", "12 Gauge Shells", 1.0)
    for ox, oz in ((-2.4, 0.0), (0, -0.7), (2.4, 0.0)):
        g.tube(ox, 0, 0.98, (-3.4 + oz, 2.0 + oz), "shell_red")
        g.tube(ox, 0, 1.05, (2.0 + oz, 3.6 + oz), "brass")
        g.tube(ox, 0, 0.8, (-3.7 + oz, -3.4 + oz), "shell_red")
    out.append(g)
    g = Gun("ammo_rpg", "PG-7 Rocket", 1.0)
    for r, z in ((0.9, (6, 13)), (1.5, (1, 6)), (2.3, (-1.5, 1)), (3.0, (-8.5, -1.5)), (2.5, (-11.5, -8.5)),
                 (1.8, (-14, -11.5)), (1.1, (-16, -14))):
        g.tube(0, 0, r, z, "polymer_green")
    g.tube(0, 0, 3.06, (-5.4, -4.4), "brass_dark")
    g.tube(0, 0, 0.6, (-17.4, -16), "steel")
    for a in (0, 90):
        g.box(2.6, (-0.12, 0.12), (10, 13), "steel_dark", rot=(0, 0, a) if a else None, piv=(0, 0, 11))
    out.append(g)
    return out
