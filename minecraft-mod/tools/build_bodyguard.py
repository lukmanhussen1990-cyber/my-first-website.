"""Bodyguard: tailored black suit, sunglasses, earpiece and a compact carbine held in both hands."""
import numpy as np

from modelkit import Model, blob, cut, euler, fbm, mix, noise, polygon, rot_matrix, smooth, unit

SKIN = (203, 153, 123)
SUIT = (47, 48, 56)
TROUSERS = (40, 41, 48)
SHIRT = (229, 230, 234)
TIE = (30, 31, 40)
HAIR = (52, 38, 29)


def place(f):
    """Texel positions in model space, so patterns run on across tilted panels."""
    return f.cube.to_model(f.p)


def line(d, width):
    """1 on the line, fading out over `width`."""
    return smooth(width, width * 0.25, np.abs(d))


def segment(x, y, a, b):
    """Distance from (x, y) to the segment a-b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = np.clip(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(x - a[0] - t * dx, y - a[1] - t * dy)


def rounded(f, amount=0.2):
    """Darkens towards the left and right edge, which makes a flat box side read as a curved surface."""
    if f.face in ('up', 'down'):
        return 1.0
    return 1 - amount * np.abs(2 * f.u - 1) ** 2.6


# --------------------------------------------------------------------------- cloth
def cloth(base, folds=0.20, seed=0, curve=0.20, rim=9):
    base = np.array(base, float)

    def paint(f):
        q = place(f)
        fold = fbm(q * (1.0, 0.42, 1.0), 0.62, 3, seed) - 0.5
        light = (1 + folds * 2.3 * fold + 0.05 * (noise(q, 2.6, seed + 3) - 0.5)) * rounded(f, curve)
        rgb = base * light[..., None]
        side = np.minimum(f.u, 1 - f.u) * f.fw
        return rgb + ((1 - smooth(0.0, 0.16, side)) * rim)[..., None]
    return paint


def cotton(f):
    q = place(f)
    fold = fbm(q * (1.4, 0.5, 1), 0.9, 3, 41) - 0.5
    return np.array(SHIRT) * (1 + 0.15 * fold)[..., None]


LAPEL = [(0.0, 17.35), (0.62, 19.2), (1.22, 23.4), (1.36, 25.4), (2.12, 25.4), (2.26, 23.5), (1.86, 23.18), (2.78, 22.98),
         (2.52, 21.3), (1.8, 19.2), (0.42, 17.35)]
NOTCH = ((1.86, 23.18), (1.16, 23.7))
COLLAR = [(0.12, 24.42), (0.80, 25.75), (1.58, 25.75), (1.36, 24.35), (0.92, 23.86)]


def opening(x, y):
    """Half width of the V where the shirt shows."""
    return np.interp(y, [17.4, 19.2, 23.4, 25.4], [0.0, 0.62, 1.24, 1.4])


def jacket(f):
    """Front, back and sides of the upper jacket; shirt inside the V."""
    q = place(f)
    x, y = f.x, f.y
    rgb = cloth(SUIT, seed=1, curve=0.12 if f.cube.name.startswith('side') else 0.03, rim=7 if f.cube.name.startswith('side') else 0)(f)
    front = f.face == 'north'
    if front:
        # creases pulling towards the closed button
        r = np.hypot(q[..., 0], (q[..., 1] - 17.2))
        ang = np.arctan2(q[..., 1] - 17.2, np.abs(q[..., 0]) + 0.05)
        pull = np.sin(ang * 13 + 2.5 * noise(q, 0.8, 7)) * np.exp(-((r - 1.4) / 1.5) ** 2)
        rgb = rgb * (1 + 0.13 * pull)[..., None]
        dart = line(np.abs(q[..., 0]) - 2.55 - 0.02 * (q[..., 1] - 18), 0.07) * smooth(21.0, 20.2, q[..., 1])
        rgb = rgb * (1 - 0.20 * dart)[..., None]
    if f.face == 'south':
        seam = line(q[..., 0], 0.11)
        rgb = rgb * (1 - 0.30 * seam)[..., None]
        blades = blob(np.abs(q[..., 0]) - 1.8, q[..., 1] - 21.6, 1.0, 1.5)
        rgb = rgb * (1 + 0.10 * blades)[..., None]
    if front and f.cube.name in ('chest', 'waist', 'clavicle'):
        half = opening(None, y)
        shirt = smooth(0.05, -0.05, np.abs(x) - half) * (y > 17.4)
        under = np.maximum(polygon(np.abs(x), y + 0.12, LAPEL), polygon(np.abs(x), y + 0.18, COLLAR))
        under = np.maximum(under, 0.5 - np.abs(x))
        fabric = cotton(f) * (1 - 0.34 * smooth(-0.42, 0.04, under))[..., None]
        rgb = mix(rgb, fabric, shirt)
    if front and f.cube.name == 'side_l':                                                     # breast pocket, his left
        welt = line(segment(q[..., 0], q[..., 1], (-3.75, 21.62), (-2.75, 21.42)), 0.16)
        rgb = rgb * (1 - 0.28 * welt)[..., None]
    return rgb


def skirt(f):
    """Lower jacket halves with flap pockets."""
    rgb = cloth(SUIT, seed=1, curve=0.10)(f)
    if f.face == 'north':
        for s in (-1, 1):
            d = polygon(f.x * s, f.y, [(1.35, 15.05), (3.1, 15.2), (3.1, 14.5), (1.35, 14.35)])
            rgb = rgb * (1 - 0.34 * line(d, 0.10))[..., None] + (line(d - 0.13, 0.08) * 9)[..., None]
        inner = np.abs(f.x)
        rgb = rgb + (line(inner - 0.10, 0.10) * 9)[..., None]
    hem = smooth(0.32, 0.12, f.y - f.cube.origin[1])
    return rgb * (1 - 0.12 * hem)[..., None]


def lapels(f):
    x, y = np.abs(f.x), f.y
    d = polygon(x, y, LAPEL)
    rgb = cloth((54, 55, 64), folds=0.10, seed=2, curve=0)(f)
    rgb = rgb + (smooth(0.18, 0.08, d) * smooth(0.0, 0.05, d))[..., None] * 15                # stitched edge
    rgb = rgb * (1 - 0.42 * line(segment(x, y, *NOTCH), 0.10))[..., None]
    rgb = rgb * (1 + 0.10 * smooth(0.9, 0.2, d) - 0.10 * smooth(0.3, 1.1, d))[..., None]      # soft roll
    pin = np.hypot(f.x + 1.95, f.y - 21.9)                                                   # lapel pin
    rgb = mix(rgb, (196, 160, 84), 0.95 * smooth(0.20, 0.12, pin))
    return cut(rgb, d > 0)


def collar(f):
    d = polygon(np.abs(f.x), f.y, COLLAR)
    rgb = cotton(f) * (1 - 0.18 * smooth(0.18, 0.03, d))[..., None]
    return cut(rgb, d > 0)


def tie(f):
    x, y = f.x, f.y
    if f.cube.name == 'tie':
        d = polygon(np.abs(x), y, [(0.0, 17.2), (0.60, 18.1), (0.30, 23.6), (0.0, 23.6)])
    else:
        d = np.ones(x.shape)
    stripe = smooth(0.62, 0.80, 0.5 + 0.5 * np.sin((x * 1.0 + y) * 5.2))
    rgb = np.array(TIE, float) * (1 + 0.55 * stripe)[..., None]
    sheen = blob(x + 0.10, 0, 0.20, 1) if f.face == 'north' else 0.0
    rgb = rgb + np.asarray(sheen * np.ones(x.shape))[..., None] * 17
    if f.cube.name == 'tie':
        return cut(rgb, (d > 0) | (np.abs(x) < 0.02))
    return rgb


def trousers(f):
    q = place(f)
    rgb = cloth(TROUSERS, folds=0.16, seed=5, curve=0.26, rim=5)(f)
    if f.face in ('north', 'south'):
        crease = line(np.abs(f.x) - 1.75, 0.11)
        rgb = rgb + (crease * 12)[..., None]
    y = q[..., 1]
    wrinkle = np.sin(y * 7.5 + 3.0 * noise(q * (1, 0.6, 1), 0.9, 71)) * (blob(y - 7.9, 0, 1.0, 1) + 0.9 * blob(y - 2.0, 0, 0.7, 1) + 0.5 * blob(y - 13.4, 0, 0.8, 1))
    return rgb * (1 + 0.10 * wrinkle)[..., None]


def sleeve(f):
    q = place(f)
    rgb = cloth(SUIT, folds=0.18, seed=3, curve=0.24, rim=7)(f)
    y = q[..., 1]
    wrinkle = np.sin(y * 6.5 + 1.2 * np.abs(q[..., 0]) + 3.0 * noise(q * (1, 0.6, 1), 0.9, 72)) * blob(y - 17.7, 0, 1.5, 1)
    rgb = rgb * (1 + 0.12 * wrinkle)[..., None]
    if f.face == 'south' and f.cube.name == 'forearm':                                        # cuff buttons
        for i in range(3):
            d = np.hypot(np.abs(f.x) - 5.3, y - 13.25 - 0.48 * i)
            rgb = mix(rgb, (86, 86, 94), 0.9 * smooth(0.20, 0.12, d))
    if f.cube.name == 'forearm':
        rgb = rgb * (1 - 0.18 * smooth(0.22, 0.05, y - f.cube.origin[1]))[..., None]
    return rgb


# --------------------------------------------------------------------------- shoes and small parts
def leather(shine=60):
    def paint(f):
        q = place(f)
        rgb = np.array((27, 25, 26), float) * (1 + 0.25 * (fbm(q, 1.2, 2, 21) - 0.5))[..., None]
        if f.face == 'up':
            gloss = 0.85 * blob(np.abs(q[..., 0]) - 1.45, q[..., 2] + 3.4, 0.38, 0.75) + 0.16
        else:
            gloss = smooth(0.45, 0.95, 1 - f.v) * (0.55 + 0.45 * np.cos((f.u - 0.35) * 5))
        return (rgb + np.asarray(gloss)[..., None] * shine) * np.asarray(rounded(f, 0.18) * np.ones(f.x.shape))[..., None]
    return paint


def coil(f):
    ring = 0.5 + 0.5 * np.sin(f.p[..., 1] * 22)
    return np.array((206, 192, 168), float) * (0.80 + 0.28 * ring)[..., None]


def plain(rgb, edge=10):
    rgb = np.array(rgb, float)

    def paint(f):
        out = rgb * (1 + 0.05 * (noise(f.p, 3, 31) - 0.5))[..., None]
        return out + (1 - smooth(0.0, 0.10, f.edge))[..., None] * edge
    return paint


# --------------------------------------------------------------------------- skin
def skin_at(q):
    tone = 1 + 0.07 * (fbm(q, 0.8, 2, 11) - 0.5) + 0.03 * (noise(q, 5, 12) - 0.5)
    rgb = np.array(SKIN) * tone[..., None]
    return mix(rgb, (194, 122, 100), smooth(0.5, 0.8, fbm(q, 0.7, 2, 13)) * 0.14)


def skin(f):
    return skin_at(place(f))


def hand_skin(f):
    rgb = skin_at(place(f)) * 0.98
    edge = 1 - smooth(0.0, 0.13, f.edge)
    return mix(rgb, (142, 92, 72), 0.42 * edge)


def nail(f):
    rgb = hand_skin(f)
    return rgb


def head(f):
    """One painter for every skin-coloured part of the head, in model space."""
    q = place(f)
    x, y, z = q[..., 0], q[..., 1], q[..., 2]
    ax = np.abs(x)
    rgb = skin_at(q)
    front = f.face == 'north'
    side = f.face in ('east', 'west')
    if front or side:
        round_face = smooth(1.15, 2.15, ax) * 0.20 if front else 0.0
        hollow = 0.26 * blob((ax - 1.75) + (y - 27.4) * 0.35, y - 27.55, 0.55, 0.62) if front else 0.22 * blob(z + 1.5, y - 27.5, 0.9, 0.55)
        bone = 0.10 * blob(ax - 1.45, y - 28.25, 0.55, 0.30) if front else 0.08 * blob(z + 1.6, y - 28.35, 0.8, 0.35)
        rgb = rgb * (1 - round_face - hollow + bone)[..., None]
    if front:
        rgb = mix(rgb, (208, 128, 104), 0.24 * blob(ax - 1.15, y - 28.0, 0.55, 0.45))
        rgb = rgb * (1 - 0.34 * blob(ax - 0.98, y - 28.9, 0.85, 0.45))[..., None]              # sockets
        rgb = rgb * (1 + 0.09 * blob(x, y - 30.05, 1.3, 0.45))[..., None]                      # forehead
        for w in (30.02, 30.34):
            rgb = rgb * (1 - 0.10 * line(y - w - 0.05 * np.cos(ax * 1.8), 0.09) * smooth(1.35, 0.8, ax))[..., None]
        fold = line(segment(ax, y, (0.55, 27.85), (1.05, 26.95)), 0.13)
        rgb = rgb * (1 - 0.20 * fold)[..., None]
        rgb = rgb * (1 - 0.16 * blob(x, y - 26.72, 0.65, 0.12))[..., None]                     # below the lip
        rgb = rgb * (1 - 0.10 * blob(x, y - 27.55, 0.16, 0.22))[..., None]                     # philtrum
        rgb = rgb * (1 - 0.14 * line(x, 0.10) * smooth(26.65, 26.4, y))[..., None]             # chin
        lips = smooth(0.23, 0.13, np.abs(y - 27.10)) * smooth(0.86, 0.60, ax)
    # beard shadow
    if front:
        beard = np.maximum(smooth(27.3, 26.7, y), smooth(1.05, 1.7, ax) * smooth(28.1, 27.1, y))
        beard = np.maximum(beard, 0.75 * smooth(0.24, 0.08, np.abs(y - 27.46)) * smooth(1.05, 0.75, ax))
    elif side:
        beard = smooth(28.0, 27.0, y - 0.35 * smooth(-1.6, 0.4, z)) * smooth(0.55, -0.1, z)
        beard = np.maximum(beard, smooth(0.55, 0.35, np.abs(z + 0.55)) * smooth(28.9, 28.0, y))
    else:
        beard = np.full(x.shape, 0.5 if f.face == 'down' else 0.0)
    grain = 0.75 + 0.5 * (noise(q, 6, 61) - 0.5)
    rgb = mix(rgb, (92, 72, 62), np.clip(0.46 * beard * grain, 0, 1))
    if front:
        rgb = mix(rgb, (178, 106, 94), 0.68 * lips)
        rgb = rgb * (1 + 0.09 * blob(ax, y - 26.98, 0.4, 0.07))[..., None]
        rgb = mix(rgb, (88, 47, 42), 0.85 * line(y - 27.12 + 0.05 * ax, 0.08) * smooth(0.90, 0.70, ax))
        rgb = rgb * (1 - 0.18 * blob(ax - 0.90, y - 27.08, 0.10, 0.10))[..., None]
    # hair: cut short at the sides and fading into the skin
    if side:
        edge = 29.25 + 1.5 * smooth(-1.25, -1.95, z) - 1.5 * smooth(0.45, 1.6, z)
        burn = smooth(0.46, 0.28, np.abs(z + 0.72)) * smooth(28.1, 28.7, y)
        cover = np.maximum(smooth(-0.70, 0.35, y - edge), 0.85 * burn)
        rgb = mix(rgb, np.array(HAIR) * 0.95, 0.93 * cover)
    if f.face == 'south':
        cover = smooth(27.2, 28.6, y + 0.12 * np.cos(x * 1.5))
        rgb = mix(rgb, np.array(HAIR) * 0.95, 0.93 * cover)
    if front:
        hairline = 30.62 - 0.07 * ax ** 2 + 0.10 * (noise(q * (3.0, 0.2, 1), 1.0, 53) - 0.5)
        temple = smooth(1.75, 2.02, ax) * smooth(29.3, 29.8, y)
        rgb = mix(rgb, HAIR, 0.92 * np.maximum(smooth(-0.10, 0.12, y - hairline), temple))
    if f.face == 'down':
        rgb = rgb * 0.74
    return rgb


def brow(f):
    """Brow ridge carrying the eyebrows."""
    q = place(f)
    rgb = head(f)
    if f.face in ('north', 'down', 'up'):
        ax = np.abs(q[..., 0])
        mid = 29.60 + 0.10 * smooth(0.3, 1.1, ax) - 0.16 * smooth(1.15, 1.8, ax)
        thick = 0.19 - 0.09 * smooth(0.9, 1.75, ax)
        d = np.abs(q[..., 1] - mid) - thick
        hairs = smooth(0.06, -0.05, d) * smooth(0.28, 0.42, ax) * smooth(1.85, 1.6, ax)
        rgb = mix(rgb, np.array(HAIR) * 0.8, (0.92 if f.face == 'north' else 0.5) * hairs)
    return rgb


def nose(f):
    q = place(f)
    rgb = skin_at(q)
    if f.face == 'north':
        rgb = rgb * (1.07 - 0.22 * smooth(0.10, 0.42, np.abs(q[..., 0])))[..., None]
        if f.cube.name == 'nose_tip':
            rgb = mix(rgb, (206, 126, 104), 0.25)
            rgb = rgb * (1 - 0.35 * blob(np.abs(q[..., 0]) - 0.27, q[..., 1] - 27.72, 0.12, 0.09))[..., None]
    if f.face == 'down':
        rgb = rgb * (0.72 - 0.42 * blob(np.abs(q[..., 0]) - 0.22, q[..., 2] + 2.72, 0.12, 0.16))[..., None]
    return rgb


def ear(f):
    rgb = skin_at(place(f))
    if f.face in ('east', 'west'):
        inner = blob(f.u - 0.5, f.v - 0.45, 0.20, 0.26)
        rgb = mix(rgb, (142, 88, 70), 0.55 * inner)
        rgb = rgb * (1 + 0.07 * (1 - smooth(0.0, 0.16, f.edge)))[..., None]
    return rgb


def hair(f):
    q = place(f)
    if f.face in ('up', 'north'):
        strand = noise(q * (4.2, 1.2, 0.55), 1.0, 51) * 0.65 + noise(q * (8.0, 2.0, 0.8), 1.0, 52) * 0.35
    else:
        strand = noise(q * (1.0, 1.1, 3.4), 1.0, 51) * 0.65 + noise(q * (2.0, 1.6, 6.5), 1.0, 52) * 0.35
    shine = blob(q[..., 2] + 0.9, 0, 0.9, 1) * 0.35 if f.face == 'up' else 0.18 * smooth(0.5, 0.0, f.v)
    return np.array(HAIR) * (0.70 + 0.62 * strand + shine)[..., None]


def lens(f):
    base = np.array((13, 13, 16), float) * np.ones(f.x.shape + (1,))
    if f.face != 'north':
        return base + 6
    s = np.sign(f.cube.origin[0] + f.cube.size[0] / 2)
    u = f.u if s > 0 else f.u                                     # light from the same side on both glasses
    glare = smooth(0.12, 0.02, np.abs((u - 0.20) - (f.v - 0.1) * 0.38)) * smooth(0.95, 0.35, f.v)
    second = smooth(0.05, 0.01, np.abs((u - 0.42) - (f.v - 0.1) * 0.38)) * smooth(0.8, 0.3, f.v) * 0.5
    sky = smooth(0.60, 0.0, f.v) * 0.30
    rgb = base + (glare * 0.75 + second + sky)[..., None] * np.array((98, 112, 132))
    return rgb + (1 - smooth(0.0, 0.09, f.edge))[..., None] * 20


# --------------------------------------------------------------------------- carbine
def metal(base=(74, 76, 82), wear=0.5, rim=20):
    base = np.array(base, float)

    def paint(f):
        rgb = base * (1 + 0.10 * (fbm(f.p, 1.4, 2, 81) - 0.5) * 2)[..., None]
        edge = 1 - smooth(0.0, 0.09, f.edge)
        scuffed = edge * smooth(0.45, 0.8, noise(f.p, 2.2, 82))
        rgb = rgb + edge[..., None] * rim + (scuffed * wear)[..., None] * 60
        if f.face == 'up': rgb = rgb * 1.10
        if f.face == 'down': rgb = rgb * 0.85
        return rgb
    return paint


def polymer(base=(40, 40, 44), rim=13):
    return metal(base, 0.12, rim)


def rail(f):
    rgb = metal((60, 62, 67), 0.3, 14)(f)
    slot = smooth(0.38, 0.62, 0.5 + 0.5 * np.sin(f.z * 2 * np.pi / 0.62))
    return rgb * (1 - 0.50 * slot)[..., None]


def handguard(f):
    rgb = metal((70, 72, 78), 0.35)(f)
    gz = f.z - GUN[2]
    if f.face in ('east', 'west', 'down') and f.cube.name == 'handguard':
        across = f.y - GUN[1] - 0.83 if f.face != 'down' else f.x - GUN[0]
        cell = np.abs(((gz + 100) % 1.5) - 0.75)
        slot = smooth(0.56, 0.47, cell) * smooth(0.20, 0.12, np.abs(across))
        rgb = mix(rgb, (17, 17, 19), 0.95 * slot)
    return rgb


def receiver(f):
    rgb = metal()(f)
    gz, gy = f.z - GUN[2], f.y - GUN[1]
    if f.cube.name == 'upper' and f.face == 'east':                       # ejection port with the bolt inside
        port = polygon(gz, gy, [(-1.55, 0.72), (0.05, 0.72), (0.05, 1.18), (-1.55, 1.18)])
        rgb = mix(rgb, (28, 28, 31), 0.95 * smooth(-0.03, 0.05, port))
        rgb = mix(rgb, (150, 150, 154), 0.85 * smooth(0.08, 0.14, port))
    if f.cube.name == 'lower' and f.face in ('east', 'west'):
        for z, y in ((-1.8, 0.22), (1.05, 0.22), (0.05, 0.02)):
            rgb = mix(rgb, (128, 128, 132), 0.8 * smooth(0.17, 0.09, np.hypot(gz - z, gy - y)))
        rgb = rgb * (1 - 0.40 * line(gy - 0.36, 0.06))[..., None]
        if f.face == 'west':
            rgb = mix(rgb, (170, 60, 50), 0.8 * smooth(0.12, 0.06, np.hypot(gz - 0.55, gy - 0.12)))
    return rgb


def magazine(f):
    rgb = polymer((46, 46, 50), 12)(f)
    if f.face in ('east', 'west'):
        rib = smooth(0.40, 0.70, 0.5 + 0.5 * np.sin(f.u * f.fw * 2 * np.pi / 0.40))
        rgb = rgb * (1 - 0.26 * rib)[..., None]
    return rgb


def grip(f):
    rgb = polymer((38, 38, 42), 10)(f)
    if f.face in ('east', 'west', 'south'):
        tex = np.sin(f.p[..., 1] * 9) * np.sin((f.p[..., 0] + f.p[..., 2]) * 9)
        rgb = rgb * (1 + 0.10 * tex)[..., None]
    return rgb


def optic(f):
    rgb = metal((44, 45, 49), 0.4, 14)(f)
    if f.cube.name == 'optic' and f.face in ('north', 'south'):
        r = np.hypot(f.u - 0.5, f.v - 0.5)
        glass = np.array((92, 34, 40), float) if f.face == 'north' else np.array((40, 58, 74), float)
        glare = smooth(0.12, 0.0, np.abs(f.u - 0.25 - f.v * 0.35))
        inside = glass * np.ones(f.x.shape + (1,)) + glare[..., None] * 70
        rgb = mix(rgb, inside, smooth(0.42, 0.34, r))
        rgb = rgb + (line(r - 0.42, 0.06) * 26)[..., None]
        if f.face == 'south':
            rgb = mix(rgb, (255, 52, 44), smooth(0.11, 0.05, r))
    return rgb


def muzzle(f):
    rgb = metal((52, 53, 57), 0.8, 18)(f)
    if f.face not in ('north', 'south'):
        cell = np.abs(((f.z - GUN[2] + 100) % 0.36) - 0.18)
        rgb = rgb * (1 - 0.55 * smooth(0.11, 0.05, cell) * smooth(0.12, 0.2, f.edge))[..., None]
    if f.face == 'north':
        rgb = mix(rgb, (6, 6, 7), smooth(0.20, 0.13, np.hypot(f.u - 0.5, f.v - 0.5)))
    return rgb


# --------------------------------------------------------------------------- how the hands sit on the rifle
GUN = np.array((1.6, 19.6, -5.2))       # rest position of the carbine's origin: top of the pistol grip, on the centre line
WRIST_Y = 12.4
ARM_X = 4.75


class Hold:
    """A hand modelled in the rifle's own space. `wrist` is where the forearm ends, `towards_elbow` how it leaves."""
    def __init__(self, side, wrist, towards_elbow, palm_side):
        self.wrist = np.array(wrist, float)
        y = unit(towards_elbow)
        x = unit(np.asarray(palm_side, float) - y * (np.asarray(palm_side, float) @ y))
        self.turn = np.stack([x, y, np.cross(x, y)], axis=1)        # hand rest axes -> rifle axes
        self.rest = np.array((ARM_X if side == 'r' else -ARM_X, WRIST_Y, 0.05))

    def to_rest(self, p):
        return self.rest + self.turn.T @ (np.asarray(p, float) - self.wrist)

    def cube(self, model, bone, name, centre, size, paint, rot=(0, 0, 0), group='hand', density=10):
        size = np.asarray(size, float)
        c = self.to_rest(centre)
        turn = euler(self.turn.T @ rot_matrix(*rot))
        return model.cube(bone, name, c - size / 2, size, paint, turn, c, density=density, group=group, ao=0.8)


# right hand: web of the hand high on the pistol grip, wrist behind it
RIGHT = Hold('r', (0.62, -1.55, 3.05), (0.42, -0.30, 0.86), (1, 0, 0))
# left hand: palm under the handguard, fingers up its right side, thumb along the left
LEFT = Hold('l', (-0.95, -0.95, -3.45), (-0.55, -0.52, 0.65), (1, 0, 0))
KNUCKLE = np.array((0.62, -0.52, 0.62))   # where the trigger finger hinges


def skeleton():
    """All bones and boxes, not painted yet."""
    m = Model('geometry.scpguard.bodyguard', 512, bounds=(3, 3, (0, 1.1, 0)))
    m.soft_joins = True                        # where boxes run into each other the cloth and skin simply go on
    b, c, mir = m.bone, m.cube, m.mirror

    b('root', (0, 0, 0))
    b('hips', (0, 14.6, 0), 'root')
    b('torso', (0, 16.0, 0), 'hips')
    b('neck', (0, 25.0, 0.3), 'torso')
    b('head', (0, 25.6, 0.3), 'neck')
    b('pad_r', (ARM_X, 23.05, 0.05), 'torso')  # shoulders of the jacket: rise with the arms
    b('pad_l', (-ARM_X, 23.05, 0.05), 'torso')
    b('mount', (0, 23.2, 0), 'torso')          # carries the static turn of the shooting stance
    b('rig', (0, 23.2, 0), 'mount')            # arms and rifle together: follows the target up, down and sideways
    for side, s in (('r', 1), ('l', -1)):
        b(f'arm_{side}', (ARM_X * s, 23.05, 0.05), 'rig')
        b(f'forearm_{side}', (ARM_X * s, 17.7, 0.05), f'arm_{side}')
        b(f'hand_{side}', (ARM_X * s, WRIST_Y, 0.05), f'forearm_{side}')
        b(f'coat_{side}', (1.8 * s, 16.4, 0), 'hips')
        b(f'leg_{side}', (1.72 * s, 14.3, 0), 'hips')
        b(f'shin_{side}', (1.72 * s, 7.9, 0.05), f'leg_{side}')
        b(f'foot_{side}', (1.72 * s, 1.5, 0.2), f'shin_{side}')
    b('finger_r', RIGHT.to_rest(KNUCKLE), 'hand_r')
    b('gun', GUN, 'rig')
    b('mag', GUN + (0, -0.6, -1.3), 'gun')

    # ---- hips and legs
    c('hips', 'pelvis', (-2.85, 14.0, -1.25), (5.7, 2.5, 2.3), trousers, group='leg_r')
    for side, put, s in (('r', c, 1), ('l', mir, -1)):
        grp = dict(group=f'leg_{side}')
        put(f'leg_{side}', 'thigh', (0.18, 7.7, -1.6), (3.05, 6.55, 3.08), trousers, **grp)
        put(f'shin_{side}', 'knee', (0.36, 6.85, -1.0), (2.72, 2.1, 2.1), trousers, rot=(45, 0, 0), pivot=(1.72, 7.9, 0.05), **grp)
        put(f'shin_{side}', 'shin', (0.29, 1.25, -1.42), (2.85, 6.7, 2.95), trousers, **grp)
        put(f'foot_{side}', 'shoe', (0.52, 0.3, -1.7), (2.4, 1.45, 3.4), leather(40), **grp)
        put(f'foot_{side}', 'vamp', (0.57, 0.80, -3.75), (2.3, 0.95, 2.45), leather(46), rot=(-20, 0, 0), pivot=(1.7, 1.75, -1.3), **grp)
        put(f'foot_{side}', 'toe', (0.72, 0.1, -4.22), (2.0, 0.78, 1.35), leather(52), **grp)
        put(f'foot_{side}', 'sole', (0.46, 0.0, -3.5), (2.52, 0.34, 5.3), plain((17, 16, 16)), density=5, **grp)

    # ---- jacket: shoulders wide, waist narrow, skirt flaring again
    for side, put, s in (('r', c, 1), ('l', mir, -1)):
        z = -2.16 if side == 'r' else -2.24                                    # the left half laps over the right
        put(f'coat_{side}', 'skirt', (-0.12, 12.2, z), (3.4, 4.75, 4.48 - (z + 2.16)), skirt, rot=(0, 0, 7.5), pivot=(3.28, 16.9, 0))
    c('torso', 'waist', (-2.75, 15.9, -2.3), (5.5, 3.6, 4.45), jacket)
    c('torso', 'chest', (-2.95, 19.2, -2.45), (5.9, 4.0, 4.61), jacket, density=10)
    c('torso', 'clavicle', (-2.9, 23.2, -2.45), (5.8, 2.0, 1.5), jacket, rot=(30, 0, 0), pivot=(0, 23.2, -2.45), density=10)
    c('torso', 'upper_back', (-3.3, 23.1, -0.4), (6.6, 1.62, 2.55), jacket, rot=(-16, 0, 0), pivot=(0, 23.1, 2.15))
    for side, put in (('r', c), ('l', mir)):
        put('torso', f'side_{side}', (0.95, 15.95, -2.18), (2.25, 7.85, 4.3), jacket, rot=(0, 0, -7.5), pivot=(3.2, 15.95, 0))
        put('torso', 'trapezius', (1.15, 23.80, -1.45), (3.6, 1.55, 3.1), cloth(SUIT, seed=1), rot=(0, 0, -18), pivot=(1.15, 25.35, 0))
        put(f'pad_{side}', 'shoulder_pad', (2.9, 22.75, -1.4), (2.86, 2.08, 2.9), cloth(SUIT, seed=1, curve=0.08), rot=(0, 0, -13), pivot=(2.9, 24.83, 0))
        put('torso', 'jacket_collar', (1.42, 24.45, -1.15), (0.6, 1.1, 2.6), cloth((54, 55, 64), 0.1, 2), rot=(0, 0, -8), pivot=(1.7, 24.5, 0))
    c('torso', 'jacket_collar_back', (-1.75, 24.5, 1.1), (3.5, 1.15, 0.75), cloth((54, 55, 64), 0.1, 2), rot=(-8, 0, 0))
    c('torso', 'lapels', (-2.9, 17.3, -2.6), (5.8, 5.9, 0.0), lapels, density=13, faces=('north',))
    c('torso', 'lapels_top', (-2.9, 23.2, -2.6), (5.8, 2.25, 0.0), lapels, rot=(30, 0, 0), pivot=(0, 23.2, -2.6), density=13, faces=('north',))
    c('torso', 'tie', (-0.65, 17.2, -2.52), (1.3, 6.4, 0.0), tie, density=13, faces=('north',))
    c('torso', 'tie_knot', (-0.40, 23.25, -2.82), (0.80, 0.85, 0.40), tie, rot=(26, 0, 0), pivot=(0, 23.2, -2.5), density=12)
    c('torso', 'collar_points', (-1.7, 23.35, -2.74), (3.4, 2.45, 0.0), collar, rot=(30, 0, 0), pivot=(0, 23.2, -2.6), density=14, faces=('north',))
    c('torso', 'button', (-0.17, 16.95, -2.46), (0.34, 0.34, 0.25), plain((78, 78, 86)), density=12)
    c('torso', 'pocket_square', (-3.60, 21.52, -2.30), (0.82, 0.40, 0.3), cotton, rot=(0, 0, 9), density=12)
    c('torso', 'shirt_collar', (-1.5, 24.4, -1.55), (3.0, 1.45, 3.0), cotton)
    c('neck', 'throat', (-1.28, 24.3, -1.2), (2.56, 2.75, 2.45), skin, group='head')

    # ---- head
    h = dict(group='head')
    c('head', 'skull', (-2.06, 29.2, -2.38), (4.12, 1.85, 4.7), head, density=14, **h)
    c('head', 'nape', (-2.02, 28.2, 0.1), (4.04, 1.2, 2.16), head, density=12, **h)
    c('head', 'face', (-1.62, 26.1, -2.42), (3.24, 4.75, 1.6), head, density=18, **h)
    c('head', 'jaw', (-1.68, 26.85, -1.2), (3.36, 1.7, 2.7), head, density=14, **h)
    for side, put in (('r', c), ('l', mir)):
        put('head', 'cheek', (0.95, 26.02, -2.38), (1.15, 3.38, 2.76), head, rot=(0, 0, -7.5), pivot=(2.1, 29.3, 0), density=16, **h)
        put('head', 'ear', (1.98, 27.75, -0.3), (0.42, 1.3, 0.8), ear, rot=(0, 14, 0), density=12, **h)
        put('head', 'hair_side', (1.86, 29.75, -1.95), (0.34, 1.45, 4.25), hair, density=10, **h)
        put('head', 'lens', (0.20, 28.45, -2.80), (1.72, 0.98, 0.34), lens, rot=(0, -5, 0), pivot=(0.2, 29, -2.8), density=16, ao=0.3, **h)
        put('head', 'temple', (2.02, 29.0, -2.55), (0.16, 0.26, 2.75), plain((20, 20, 23)), density=8, ao=0.3, **h)
    c('head', 'chin', (-0.85, 25.96, -2.42), (1.70, 0.80, 0.6), head, rot=(-10, 0, 0), pivot=(0, 26.76, -2.42), density=18, ao=0.4, **h)
    c('head', 'brow', (-1.86, 29.36, -2.60), (3.72, 0.46, 0.4), brow, density=18, ao=0.5, **h)
    c('head', 'nose', (-0.23, 28.0, -2.74), (0.46, 1.45, 0.6), nose, rot=(-8, 0, 0), pivot=(0, 28.0, -2.72), density=14, ao=0.6, **h)
    c('head', 'nose_tip', (-0.42, 27.66, -2.96), (0.84, 0.58, 0.66), nose, density=14, ao=0.6, **h)
    c('head', 'bridge', (-0.30, 29.02, -2.96), (0.60, 0.27, 0.34), plain((24, 24, 27)), density=10, ao=0.3, **h)
    c('head', 'hair_top', (-1.96, 30.85, -2.22), (3.92, 0.78, 4.45), hair, density=10, **h)
    c('head', 'hair_crown', (-1.62, 31.4, -1.9), (3.24, 0.42, 3.4), hair, density=10, **h)
    c('head', 'hair_front', (-1.86, 30.78, -2.56), (3.72, 0.98, 1.5), hair, rot=(-7, 0, 0), density=12, **h)
    c('head', 'hair_back', (-1.94, 28.9, 2.02), (3.88, 2.3, 0.44), hair, density=10, **h)
    c('head', 'earpiece', (2.30, 28.05, -0.10), (0.26, 0.5, 0.46), plain((222, 208, 184)), density=10, **h)
    c('head', 'earpiece_wire', (2.02, 25.3, 0.75), (0.15, 2.75, 0.15), coil, rot=(-10, 0, -15), pivot=(2.2, 28.0, 0.4), density=12, **h)

    for part in m.cubes:                       # little parts that lie flat on the skin: no dark outline around them
        if part.name in ('face', 'chin', 'cheek', 'nose', 'nose_tip', 'temple', 'bridge', 'earpiece', 'earpiece_wire', 'button', 'pocket_square', 'tie_knot'):
            part.casts = False
        if part.name == 'skirt':               # the coat swings: shadow on the trousers, none on the jacket above
            part.casts = {'leg_r', 'leg_l'}

    for part in m.cubes:                       # the side turned to the middle of the body is never seen
        if part.name in ('cheek', 'side_r', 'side_l', 'trapezius', 'shoulder_pad', 'hair_side'):
            inner = 'west' if part.origin[0] + part.size[0] / 2 > 0 else 'east'
            part.faces = tuple(f for f in part.faces if f != inner)
        if part.name == 'face':
            part.faces = tuple(f for f in part.faces if f not in ('east', 'west', 'south', 'up'))

    # ---- arms (hanging straight down; the animations bend them around the rifle)
    for side, put in (('r', c), ('l', mir)):
        grp = dict(group=f'arm_{side}')
        put(f'arm_{side}', 'upper_arm', (3.74, 17.45, -1.18), (2.04, 5.75, 2.46), sleeve, **grp)
        put(f'forearm_{side}', 'elbow', (3.80, 16.75, -0.90), (1.92, 1.9, 1.9), sleeve, rot=(45, 0, 0), pivot=(ARM_X, 17.7, 0.05), **grp)
        put(f'forearm_{side}', 'forearm', (3.80, 12.85, -1.12), (1.90, 5.1, 2.34), sleeve, **grp)
        put(f'forearm_{side}', 'cuff', (3.98, 12.2, -0.88), (1.54, 0.75, 1.86), cotton, **grp)

    # right hand, modelled on the pistol grip (rifle space, grip leans back 18 degrees)
    lean = (-18, 0, 0)
    R = lambda bone, name, at, size, rot=lean: RIGHT.cube(m, bone, name, at, size, hand_skin, rot, 'hand_r')
    R('hand_r', 'palm', (0.55, -1.28, 1.62), (0.62, 1.95, 1.55))
    R('hand_r', 'heel', (0.58, -1.50, 2.45), (0.80, 1.55, 1.45), (-8, 14, 0))
    for i, y in enumerate((-1.32, -1.80, -2.26)):
        z = 0.62 - (y + 1.3) * 0.30
        R('hand_r', f'finger{i}', (0.10, y, z - 0.42), (1.42, 0.45, 0.50))
        R('hand_r', f'fingertip{i}', (-0.56, y, z + 0.10), (0.38, 0.43, 1.05))
    R('hand_r', 'thumb', (-0.54, -0.42, 1.15), (0.42, 0.46, 1.55), (-8, 8, 0))
    R('hand_r', 'web', (0.02, -0.42, 1.95), (1.25, 0.55, 0.70), (-14, 0, 0))
    R('finger_r', 'index', (0.62, -0.52, -0.02), (0.44, 0.46, 1.35), (0, 0, 0))
    R('finger_r', 'index_tip', (0.60, -0.54, -0.95), (0.38, 0.40, 0.70), (0, 6, 0))

    # left hand, wrapped around the handguard
    L = lambda name, at, size, rot=(0, 0, 0): LEFT.cube(m, 'hand_l', name, at, size, hand_skin, rot, 'hand_l')
    L('palm', (-0.12, -0.12, -5.0), (1.40, 0.66, 1.95), (0, 0, -14))
    L('heel', (-0.62, -0.56, -4.05), (1.35, 0.80, 1.75), (-24, 24, -16))
    for i in range(4):
        z = -5.74 + i * 0.49
        L(f'finger{i}', (0.70, 0.42, z), (0.44, 1.16, 0.455), (0, 0, 5))
        L(f'fingertip{i}', (0.46, 1.13, z), (0.80, 0.42, 0.43), (0, 0, -24))
    L('thumb', (-0.76, 0.42, -5.05), (0.46, 0.50, 1.35), (14, 6, 0))
    L('thumb_tip', (-0.70, 0.66, -5.85), (0.40, 0.44, 0.85), (6, 0, 0))

    # ---- carbine (muzzle towards -Z)
    def g(bone, name, origin, size, paint, rot=None, pivot=None, density=12):
        return c(bone, name, GUN + origin, size, paint, rot, None if pivot is None else GUN + pivot, density=density, group='gun')
    g('gun', 'lower', (-0.42, -0.55, -2.15), (0.84, 1.05, 3.55), receiver)
    g('gun', 'upper', (-0.45, 0.45, -2.62), (0.90, 0.92, 4.15), receiver)
    g('gun', 'charging_handle', (-0.34, 1.16, 1.35), (0.68, 0.20, 0.42), metal((58, 59, 64)))
    g('gun', 'forward_assist', (0.40, 0.72, 0.62), (0.26, 0.34, 0.52), metal((58, 59, 64)), rot=(0, 20, 0))
    g('gun', 'rail', (-0.25, 1.34, -7.05), (0.50, 0.21, 8.5), rail, density=10)
    g('gun', 'handguard', (-0.52, 0.45, -7.1), (1.04, 0.78, 4.6), handguard)
    g('gun', 'handguard_core', (-0.35, 0.24, -7.1), (0.70, 1.16, 4.6), handguard)
    g('gun', 'barrel', (-0.19, 0.66, -8.6), (0.38, 0.38, 1.6), metal((56, 57, 61)))
    g('gun', 'muzzle', (-0.29, 0.56, -9.45), (0.58, 0.58, 1.05), muzzle)
    g('gun', 'front_sight', (-0.10, 1.50, -6.75), (0.20, 0.62, 0.30), metal((52, 53, 57)))
    g('gun', 'mag_well', (-0.46, -1.02, -2.18), (0.92, 0.62, 1.66), metal((66, 68, 74)), rot=(4, 0, 0))
    g('gun', 'trigger_guard', (-0.13, -1.02, -0.62), (0.26, 0.12, 1.32), metal((58, 59, 64)))
    g('gun', 'trigger', (-0.09, -0.95, -0.08), (0.18, 0.48, 0.15), metal((120, 120, 124)), rot=(14, 0, 0))
    g('gun', 'grip', (-0.36, -2.55, 0.48), (0.72, 2.25, 1.02), grip, rot=(-18, 0, 0), pivot=(0, -0.5, 0.95))
    g('gun', 'stock_tube', (-0.25, 0.48, 1.45), (0.50, 0.52, 2.2), metal((56, 57, 61)))
    g('gun', 'stock', (-0.36, 0.18, 2.75), (0.72, 0.98, 2.25), polymer())
    g('gun', 'stock_toe', (-0.32, -0.92, 3.95), (0.64, 1.25, 1.02), polymer())
    g('gun', 'stock_strut', (-0.24, -0.32, 2.55), (0.48, 0.34, 1.85), polymer(), rot=(-24, 0, 0))
    g('gun', 'butt_pad', (-0.38, -1.02, 4.92), (0.76, 2.24, 0.30), plain((24, 24, 26), 6))
    g('gun', 'optic_mount', (-0.28, 1.50, -1.62), (0.56, 0.75, 1.05), metal((52, 53, 57)))
    g('gun', 'optic', (-0.46, 2.16, -1.85), (0.92, 0.92, 1.50), optic, density=16)
    g('gun', 'optic_knob', (0.42, 2.44, -1.30), (0.22, 0.36, 0.38), metal((52, 53, 57)))
    g('gun', 'light', (0.48, 0.64, -7.25), (0.38, 0.38, 1.05), metal((50, 51, 55)))
    g('gun', 'hand_stop', (-0.24, -0.22, -6.62), (0.48, 0.56, 0.42), polymer(), rot=(-18, 0, 0))
    g('mag', 'mag_top', (-0.32, -2.15, -1.95), (0.64, 1.55, 1.22), magazine, rot=(4, 0, 0), pivot=(0, -0.6, -1.3))
    g('mag', 'mag_middle', (-0.32, -3.05, -2.03), (0.64, 1.10, 1.22), magazine, rot=(11, 0, 0), pivot=(0, -2.0, -1.4))
    g('mag', 'mag_bottom', (-0.32, -3.95, -2.20), (0.64, 1.10, 1.22), magazine, rot=(18, 0, 0), pivot=(0, -2.9, -1.6))
    g('mag', 'mag_base', (-0.37, -4.12, -2.26), (0.74, 0.24, 1.34), polymer((58, 58, 62)), rot=(18, 0, 0), pivot=(0, -2.9, -1.6))

    m.locators['gun'] = {'muzzle': GUN + (0, 0.85, -9.6), 'eject': GUN + (0.6, 0.95, -0.8)}
    return m


def build(rays=40):
    m = skeleton()
    m.render(rays=rays, floor=0.42)
    return m


if __name__ == '__main__':
    import sys
    model = build(int(sys.argv[3]) if len(sys.argv) > 3 else 40)
    model.save(sys.argv[1], sys.argv[2])
    print(f'{len(model.cubes)} boxes, {sum(len(c.faces) for c in model.cubes)} faces, atlas {model.used:.0%} full, texel scale {model.scale:.2f}')
