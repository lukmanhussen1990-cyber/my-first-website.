"""SCP-096: about 2.4 m tall, starved, chalk-white skin, arms far too long and a jaw that opens far too wide.

Based on SCP-096 "The Shy Guy" by Dr Dan (SCP Foundation wiki, CC BY-SA 3.0).
"""
import numpy as np

from modelkit import Model, blob, cut, fbm, mix, noise, smooth

PALE = (232, 223, 213)
BRUISE = (142, 122, 138)
VEIN = (122, 124, 152)
DIRT = (110, 92, 78)
DARK = (34, 22, 22)


# --------------------------------------------------------------------------- skin
def skin(f, round_=0.30, dirt=0.35):
    """Bloodless skin: mottled, veins underneath, darker towards the edges so that boxes read as round limbs."""
    q = f.p
    tone = 1 + 0.13 * (fbm(q, 0.55, 3, 1) - 0.5) + 0.05 * (noise(q, 6.0, 2) - 0.5)
    rgb = np.array(PALE, float) * tone[..., None]
    rgb = mix(rgb, BRUISE, 0.34 * smooth(0.52, 0.78, fbm(q, 0.34, 3, 3)))
    vein = smooth(0.030, 0.004, np.abs(fbm(q * (1, 0.55, 1), 0.62, 2, 4) - 0.5))
    rgb = mix(rgb, VEIN, 0.30 * vein * smooth(0.35, 0.6, noise(q, 0.5, 5)))
    rgb = mix(rgb, DIRT, dirt * smooth(0.55, 0.80, fbm(q, 0.8, 4, 6)))
    if round_ and f.face not in ('up', 'down'):
        rgb = rgb * (1 - round_ * np.abs(2 * f.u - 1) ** 2.4)[..., None]
    return rgb


def limb(f):
    return skin(f)


def tendons(strength=0.22, step=0.62):
    def paint(f):
        across = f.x if f.face in ('north', 'south') else f.z
        line = smooth(0.45, 0.95, 0.5 + 0.5 * np.cos(across * 2 * np.pi / step + 1.5 * (noise(f.p, 0.35, 9) - 0.5)))
        return skin(f) * (1 - strength * line)[..., None]
    return paint


def knob(f):
    """Knees and elbows: skin stretched over bone."""
    rgb = skin(f, 0.22)
    bright = blob(f.u - 0.5, f.v - 0.42, 0.26, 0.26)
    fold = smooth(0.10, 0.0, np.abs(f.v - 0.8)) + smooth(0.08, 0.0, np.abs(f.v - 0.16))
    rgb = rgb * (1 + 0.10 * bright - 0.20 * fold)[..., None]
    return mix(rgb, (186, 128, 120), 0.28 * bright)


def hands(f):
    """Hands get dirtier and darker towards the finger tips."""
    rgb = skin(f, 0.20, 0.45)
    low = smooth(9.5, 4.6, f.y)
    rgb = mix(rgb, (92, 58, 54), 0.62 * low * (0.55 + 0.45 * noise(f.p, 1.6, 12)))
    return rgb * (1 - 0.22 * (1 - smooth(0.0, 0.12, f.edge)))[..., None]


def feet(f):
    rgb = skin(f, 0.12, 0.6)
    return mix(rgb, DIRT, 0.55 * smooth(1.5, 0.0, f.y))


# --------------------------------------------------------------------------- torso
def ribs(f):
    rgb = skin(f, 0.26)
    ax = np.abs(f.x)
    if f.face in ('north', 'south', 'east', 'west'):
        drop = {'north': 0.42 * ax, 'south': -0.18 * ax, 'east': 0.55 * (f.z + 1.7) * -0.35, 'west': 0.55 * (f.z + 1.7) * -0.35}[f.face]
        wave = 0.5 + 0.5 * np.cos((f.y + drop + 0.10 * (noise(f.p, 0.8, 21) - 0.5)) * 2 * np.pi / 1.08)
        gap = smooth(0.50, 0.0, wave) * (0.55 + 0.6 * noise(f.p, 0.7, 22))
        fade = smooth(31.0, 29.8, f.y)
        if f.face == 'north': fade = fade * smooth(0.25, 0.75, ax)
        if f.face == 'south': fade = fade * smooth(0.45, 0.9, ax) * 0.8
        rgb = rgb * (1 - 0.34 * gap * fade + 0.06 * smooth(0.7, 1, wave) * fade)[..., None]
        rgb = mix(rgb, (128, 96, 96), 0.22 * gap * fade)
    if f.face == 'north':
        rgb = rgb * (1 - 0.30 * smooth(0.22, 0.0, ax) * smooth(25.5, 27.0, f.y))[..., None]                 # breastbone
        arch = 26.6 - 0.75 * ax                                                                            # hollow below the ribs
        rgb = rgb * (1 - 0.38 * smooth(0.7, -0.4, f.y - arch) * smooth(24.4, 25.2, f.y))[..., None]
        collar = smooth(0.20, 0.0, np.abs(f.y - (30.55 + 0.10 * ax))) * smooth(0.35, 0.8, ax)
        rgb = rgb * (1 - 0.34 * collar)[..., None]
    if f.face == 'south':
        rgb = rgb * (1 - 0.32 * blob(ax - 0.75, 0, 0.35, 1))[..., None]                                     # beside the spine
    return rgb


def belly(f):
    rgb = skin(f, 0.36)
    if f.face == 'north':
        rgb = rgb * (1 - 0.26 * blob(f.x, f.y - 23.6, 1.5, 1.5))[..., None]
        rgb = rgb * (1 - 0.55 * blob(f.x, f.y - 22.6, 0.14, 0.17))[..., None]
        for y in (21.6, 24.4):
            rgb = rgb * (1 - 0.16 * smooth(0.12, 0.0, np.abs(f.y - y - 0.10 * np.sin(f.x * 2))))[..., None]
    if f.face in ('east', 'west'):
        rgb = rgb * (1 - 0.20 * smooth(0.35, 0.9, 0.5 + 0.5 * np.cos(f.y * 5.2)))[..., None]
    return rgb


def pelvis(f):
    rgb = skin(f, 0.24)
    if f.face == 'north':
        crest = smooth(0.32, 0.0, np.abs(f.y - (20.9 - 0.62 * (2.7 - np.abs(f.x)))))
        rgb = rgb * (1 + 0.08 * crest)[..., None]
        rgb = rgb * (1 - 0.30 * smooth(0.0, -0.9, f.y - (20.7 - 0.62 * (2.7 - np.abs(f.x)))) * smooth(17.6, 19.2, f.y))[..., None]
    return rgb


def vertebra(f):
    rgb = skin(f, 0.15, 0.2)
    return rgb * (1.04 - 0.25 * (1 - smooth(0.0, 0.14, f.edge)))[..., None]


# --------------------------------------------------------------------------- head
def head(f):
    rgb = skin(f, 0.16, 0.28)
    x, y, ax = f.x, f.y, np.abs(f.x)
    if f.face == 'north':
        socket = blob(ax - 0.86, y - 36.05, 0.66, 0.56)
        rgb = mix(rgb, (40, 25, 30), 0.96 * smooth(0.20, 0.72, socket))
        rgb = mix(rgb, (120, 84, 92), 0.55 * smooth(0.10, 0.35, socket) * (1 - smooth(0.35, 0.7, socket)))
        ball = np.hypot((ax - 0.86) / 0.36, (y - 36.02) / 0.25)
        white = mix(np.ones(f.x.shape + (3,)) * (232, 230, 222), (170, 150, 150), 0.7 * smooth(0.45, 1.0, ball))
        rgb = np.where((ball < 1)[..., None], white, rgb)
        rgb = rgb * (1 + 0.10 * blob(ax - 0.95, y - 36.85, 0.75, 0.22))[..., None]                 # brow
        rgb = rgb * (1 - 0.24 * blob(x, y - 36.7, 0.22, 0.45))[..., None]                          # frown
        for k in range(3):
            line = 37.35 + 0.38 * k + 0.10 * np.cos(x * 1.4)
            rgb = rgb * (1 - 0.13 * smooth(0.09, 0.0, np.abs(y - line)) * smooth(1.6, 0.9, ax))[..., None]
        rgb = rgb * (1 + 0.12 * blob(ax - 1.28, y - 34.95, 0.42, 0.26))[..., None]                 # cheek bones
        rgb = rgb * (1 - 0.46 * blob(ax - 1.18, y - 33.95, 0.42, 0.62))[..., None]                 # hollow cheeks
        tear = smooth(0.10, 0.02, np.abs(ax - 0.90 - 0.05 * np.sin(y * 4))) * smooth(35.75, 35.4, y) * smooth(33.4, 34.6, y)
        rgb = mix(rgb, (120, 88, 92), 0.45 * tear)
        rgb = mix(rgb, DARK, 0.85 * smooth(33.62, 33.44, y) * smooth(1.35, 1.05, ax))              # upper lip
    if f.face in ('east', 'west'):
        rgb = rgb * (1 - 0.32 * blob(f.z + 1.35, y - 36.3, 0.7, 0.75))[..., None]                  # temples
        rgb = rgb * (1 - 0.34 * blob(f.z + 1.15, y - 34.0, 0.85, 0.65))[..., None]
        vein = smooth(0.05, 0.0, np.abs(f.z + 0.9 - 0.35 * np.sin(y * 2.3)))
        rgb = mix(rgb, VEIN, 0.35 * vein * smooth(36.3, 37.2, y))
    if f.face == 'up':
        vein = smooth(0.035, 0.0, np.abs(fbm(f.p, 0.9, 2, 31) - 0.5))
        rgb = mix(rgb, VEIN, 0.30 * vein)
    return rgb


def jaw(f):
    rgb = skin(f, 0.18, 0.35)
    if f.face == 'north':
        rgb = mix(rgb, DARK, 0.85 * smooth(33.10, 33.28, f.y) * smooth(1.35, 1.05, np.abs(f.x)))   # lower lip
        rgb = rgb * (1 - 0.22 * blob(f.x, f.y - 32.75, 0.8, 0.14))[..., None]
    if f.face == 'up' and f.cube.name == 'jaw':
        rgb = mix(rgb, (92, 34, 36), 0.9)
    return mix(rgb, (110, 44, 42), 0.22 * smooth(0.5, 0.8, fbm(f.p, 1.2, 3, 41)))


def maw(f):
    """Inside of the mouth, seen when the jaw drops: throat in front, torn cheeks at the sides."""
    depth = smooth(33.6, 31.2, f.y)
    if f.face in ('north', 'south'):
        rgb = mix(np.ones(f.x.shape + (3,)) * (84, 20, 22), (9, 3, 4), np.clip(1.15 * blob(f.x, f.y - 32.75, 0.95, 0.85), 0, 1))
        rgb = mix(rgb, (120, 46, 48), 0.75 * smooth(0.62, 0.40, np.hypot(f.x / 0.75, (f.y - 31.35) / 0.65)))
        return rgb * (0.85 + 0.35 * noise(f.p, 2.2, 51))[..., None]
    strand = smooth(0.42, 0.60, noise(f.p * (1, 0.35, 2.6), 1.0, 52))
    cheek = mix(np.ones(f.x.shape + (3,)) * (58, 14, 16), (176, 132, 122), strand * (1 - 0.4 * depth))
    return cheek


def teeth(up):
    def paint(f):
        width = 0.37
        cell = np.abs(((f.x + 10) % width) / width - 0.5) * 2
        k = np.floor((f.x + 10) / width)
        size = 0.62 + 0.38 * np.abs(np.sin(k * 12.9898) * 43758.5453 % 1)
        reach = f.v if up else 1 - f.v
        keep = (cell < 0.86 - 0.30 * reach ** 2) & (reach < size)
        rgb = np.ones(f.x.shape + (3,)) * (205, 192, 160) * (1 - 0.35 * (1 - reach))[..., None]
        rgb = mix(rgb, (112, 52, 44), 0.55 * smooth(0.35, 0.0, reach))
        return cut(rgb, keep)
    return paint


def skeleton():
    m = Model('geometry.scpguard.scp_096', 512, bounds=(4, 4, (0, 1.4, 0)))
    b, c, mir = m.bone, m.cube, m.mirror

    b('root', (0, 0, 0))
    b('hips', (0, 19.6, 0), 'root')
    b('spine', (0, 21.2, 0.2), 'hips')
    b('chest', (0, 25.2, 0.3), 'spine')
    b('neck', (0, 31.2, 0.2), 'chest')
    b('head', (0, 33.9, 0.0), 'neck')
    b('jaw', (0, 34.1, -0.35), 'head')
    b('maw', (0, 33.75, -1.2), 'head')
    for side, s in (('r', 1), ('l', -1)):
        b(f'arm_{side}', (3.75 * s, 30.5, 0.1), 'chest')
        b(f'forearm_{side}', (3.75 * s, 20.4, 0.1), f'arm_{side}')
        b(f'hand_{side}', (3.75 * s, 10.9, 0.05), f'forearm_{side}')
        b(f'fingers_{side}', (3.75 * s, 8.6, 0.05), f'hand_{side}')
        b(f'leg_{side}', (1.65 * s, 19.4, 0.1), 'hips')
        b(f'shin_{side}', (1.65 * s, 10.1, 0.1), f'leg_{side}')
        b(f'foot_{side}', (1.65 * s, 1.3, 0.2), f'shin_{side}')

    # ---- torso
    c('hips', 'pelvis', (-2.65, 18.0, -1.35), (5.3, 3.2, 2.8), pelvis)
    c('spine', 'belly', (-1.75, 20.6, -0.95), (3.5, 5.2, 2.15), belly)
    c('chest', 'ribs_low', (-2.35, 24.5, -1.55), (4.7, 2.8, 3.2), ribs)
    c('chest', 'ribs', (-2.8, 26.9, -1.75), (5.6, 3.9, 3.6), ribs)
    c('chest', 'collar', (-3.3, 30.3, -1.15), (6.6, 0.9, 2.3), skin)
    c('chest', 'nape', (-1.4, 30.9, -0.75), (2.8, 0.75, 1.9), skin)
    for put in (c, mir):
        put('chest', 'trapezius', (0.5, 30.7, -0.8), (2.6, 0.75, 1.8), skin, rot=(0, 0, -16), pivot=(0.5, 31.4, 0))
        put('chest', 'shoulder_blade', (0.75, 27.0, 1.7), (1.75, 3.0, 0.45), skin, rot=(7, 0, 8), pivot=(1.6, 30.0, 1.8))
    for i in range(4):
        c('chest', f'vertebra{i}', (-0.33, 25.4 + 1.35 * i, 1.75), (0.66, 0.72, 0.42), vertebra, density=9)
    for i in range(3):
        c('spine', f'vertebra_low{i}', (-0.31, 21.3 + 1.25 * i, 1.05), (0.62, 0.68, 0.40), vertebra, density=9)

    # ---- neck and head
    c('neck', 'neck', (-0.85, 30.9, -0.75), (1.7, 3.7, 1.75), tendons(0.26, 0.58))
    c('head', 'skull', (-1.95, 35.0, -2.55), (3.9, 3.35, 4.75), head, density=15)
    c('head', 'crown', (-1.6, 38.3, -2.1), (3.2, 0.5, 3.9), head, density=9)
    c('head', 'occiput', (-1.6, 35.4, 2.15), (3.2, 2.5, 0.5), head, density=9)
    c('head', 'face', (-1.68, 33.4, -2.5), (3.36, 1.75, 3.1), head, density=15)
    c('head', 'nose', (-0.27, 34.35, -2.86), (0.54, 1.05, 0.42), skin, density=12)
    c('head', 'nostrils', (-0.4, 34.15, -2.82), (0.8, 0.36, 0.4), lambda f: skin(f) * (1 - 0.6 * blob(np.abs(f.x) - 0.2, f.v - 0.8, 0.10, 0.35))[..., None], density=12)
    for put in (c, mir):
        put('head', 'cheek_bone', (1.28, 34.75, -2.2), (0.5, 0.55, 2.0), skin, rot=(0, 9, 0), density=10)
        put('head', 'ear', (1.9, 34.75, -0.55), (0.28, 1.15, 0.8), lambda f: skin(f) * (1 - 0.4 * blob(f.u - 0.5, f.v - 0.5, 0.2, 0.25))[..., None], density=10)
    c('head', 'upper_teeth', (-1.3, 32.95, -2.42), (2.6, 0.55, 0.0), teeth(True), density=18, ao=0, faces=('north', 'south'))
    c('jaw', 'jaw', (-1.52, 31.85, -2.5), (3.04, 1.55, 2.7), jaw, density=13)
    c('jaw', 'chin', (-0.8, 31.65, -2.72), (1.6, 0.75, 0.5), jaw, density=11)
    c('jaw', 'lower_teeth', (-1.25, 33.3, -2.36), (2.5, 0.5, 0.0), teeth(False), density=18, ao=0, faces=('north', 'south'))
    c('maw', 'maw', (-1.36, 31.2, -2.25), (2.72, 2.55, 2.3), maw, density=10, ao=0, group='loose', faces=('north', 'east', 'west', 'south'))

    for side, put in (('r', c), ('l', mir)):
        # ---- arms
        grp = dict(group=f'arm_{side}')
        put(f'arm_{side}', 'shoulder', (3.0, 28.6, -0.85), (1.5, 2.3, 1.8), knob, **grp)
        put(f'arm_{side}', 'shoulder_top', (2.85, 30.35, -0.65), (1.35, 0.65, 1.45), skin, rot=(0, 0, -20), **grp)
        put(f'arm_{side}', 'upper_arm', (3.12, 24.4, -0.68), (1.3, 4.6, 1.5), limb, **grp)
        put(f'arm_{side}', 'upper_arm_low', (3.2, 20.2, -0.55), (1.12, 4.5, 1.3), limb, **grp)
        put(f'forearm_{side}', 'elbow', (3.05, 19.5, -0.72), (1.42, 1.6, 1.62), knob, **grp)
        put(f'forearm_{side}', 'forearm', (3.12, 14.8, -0.72), (1.26, 5.0, 1.55), tendons(), **grp)
        put(f'forearm_{side}', 'wrist', (3.25, 10.7, -0.55), (1.0, 4.4, 1.2), tendons(), **grp)
        put(f'hand_{side}', 'palm', (3.42, 8.3, -0.95), (0.72, 2.7, 1.95), hands, density=9, **grp)
        put(f'hand_{side}', 'thumb', (3.35, 7.1, -1.5), (0.5, 2.5, 0.52), hands, rot=(-16, 0, 0), pivot=(3.6, 9.4, -1.0), density=9, **grp)
        for i in range(4):
            z, long = -0.93 + 0.5 * i, (2.35, 2.6, 2.5, 2.1)[i]
            put(f'fingers_{side}', f'finger{i}', (3.5, 8.5 - long, z), (0.46, long + 0.1, 0.42), hands, density=9, **grp)
            put(f'fingers_{side}', f'fingertip{i}', (3.44, 8.5 - long - 1.7, z + 0.03), (0.38, 1.8, 0.36), hands, rot=(0, 0, 14), pivot=(3.7, 8.5 - long, z), density=9, **grp)
        # ---- legs
        grp = dict(group=f'leg_{side}')
        put(f'leg_{side}', 'thigh', (0.62, 14.6, -1.1), (2.0, 5.4, 2.35), limb, **grp)
        put(f'leg_{side}', 'thigh_low', (0.82, 9.9, -0.88), (1.62, 5.0, 1.95), limb, **grp)
        put(f'shin_{side}', 'knee', (0.72, 9.0, -1.12), (1.82, 1.9, 2.15), knob, **grp)
        put(f'shin_{side}', 'calf', (0.88, 4.9, -0.72), (1.52, 4.6, 1.95), limb, **grp)
        put(f'shin_{side}', 'ankle', (1.04, 0.9, -0.48), (1.2, 4.3, 1.35), tendons(), **grp)
        put(f'foot_{side}', 'foot', (0.85, 0.0, -2.7), (1.62, 0.95, 4.0), feet, **grp)
        put(f'foot_{side}', 'instep', (0.95, 0.6, -1.7), (1.4, 0.85, 2.5), feet, **grp)
        for i in range(4):
            put(f'foot_{side}', f'toe{i}', (0.86 + 0.42 * i, 0.0, -3.75 + 0.12 * i), (0.36, 0.55, 1.2), feet, density=9, **grp)
    return m


def build(rays=40):
    m = skeleton()
    m.render(rays=rays)
    return m


if __name__ == '__main__':
    import sys
    model = build(int(sys.argv[3]) if len(sys.argv) > 3 else 40)
    model.save(sys.argv[1], sys.argv[2])
    print(f'{len(model.cubes)} boxes, {sum(len(c.faces) for c in model.cubes)} faces, atlas {model.used:.0%} full, texel scale {model.scale:.2f}')
