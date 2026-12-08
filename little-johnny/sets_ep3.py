"""Ep. 3 (Supply & Demand): lemonade stand, heatwave props, melted dogs, $-eyes, lemonade mountain, lemon bag."""
import math, random
from sets_ep2 import *
import sets as _s1
_mats_cache = _s1._mats_cache

R = math.radians
LEMON = "#FFE14D"


def glass_mat():
    if "GL_glass" in _mats_cache:
        return _mats_cache["GL_glass"]
    m = bpy.data.materials.new("GL_glass")
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*hexc("#EAF6FF"), 1)
    p.inputs["Roughness"].default_value = 0.05
    p.inputs["Coat Weight"].default_value = 1.0
    p.inputs["Alpha"].default_value = 0.28
    _mats_cache["GL_glass"] = m
    return m


def make_lemon(name, loc, s=1.0, parent=None, rot=(0, 0, 0)):
    return sphere(name, 0.07 * s, material=mat("LM_lemon", LEMON, 0.45), parent=parent, loc=loc, scale=(1.3, 1, 1), rot=rot,
                  outline=0.006, seg=20, rings=10)


def make_pitcher(loc, parent=None, full=True, s=1.0, name="Pitcher", rot=(0, 0, 0)):
    g = empty(name, loc, parent, rot=rot)
    g.scale = (s,) * 3
    cyl(name + "_body", 0.14, 0.36, r2=0.125, material=glass_mat(), parent=g, loc=(0, 0, 0.18), outline=0.008)
    tube(name + "_handle", [(0.13, 0, 0.3), (0.22, 0, 0.29), (0.23, 0, 0.12), (0.12, 0, 0.08)], 0.02, glass_mat(), parent=g)
    if full:
        cyl(name + "_juice", 0.13, 0.28, r2=0.12, material=mat("PT_juice", "#FFE45C", 0.2, emit="#FFE45C", strength=0.35),
            parent=g, loc=(0, 0, 0.15))
        for i, (x, y, z) in enumerate([(0.04, 0.02, 0.26), (-0.05, -0.03, 0.24), (0.0, 0.05, 0.2)]):
            box(name + f"_ice{i}", (0.06, 0.06, 0.06), material=mat("PT_ice", "#E8FBFF", 0.1, coat=1.0), parent=g, loc=(x, y, z),
                rot=(R(20 * i), R(30), R(15 * i)), bevel=0.01)
        cyl(name + "_slice", 0.06, 0.012, material=mat("LM_lemon", LEMON), parent=g, loc=(0.1, -0.06, 0.36), rot=(R(80), 0, R(30)),
            outline=0.004)
    return g


def make_cup(name, loc, parent=None, s=1.0):
    g = empty(name, loc, parent)
    g.scale = (s,) * 3
    cyl(name + "_c", 0.05, 0.13, r2=0.062, material=mat("CP_paper", "#FFFFFF", 0.6), parent=g, loc=(0, 0, 0.065), outline=0.005)
    cyl(name + "_band", 0.058, 0.03, r2=0.06, material=mat("SD_yellow", "#FFD84D", 0.6), parent=g, loc=(0, 0, 0.09))
    cyl(name + "_j", 0.058, 0.005, material=mat("PT_juice", "#FFE45C"), parent=g, loc=(0, 0, 0.125))
    return g


def make_stand(loc=(0, 0, 0), price="50¢", full=True, n_cups=5, name="Stand"):
    g = empty(name, loc)
    wood = mat("SD_wood", "#E9C38B", 0.7)
    paint = mat("SD_yellow", "#FFD84D", 0.6)
    box(name + "_body", (1.7, 0.55, 0.75), material=wood, parent=g, loc=(0, 0, 0.375), bevel=0.02, outline=0.012)
    box(name + "_front", (1.72, 0.04, 0.45), material=paint, parent=g, loc=(0, -0.285, 0.45), bevel=0.01)
    text(name + "_lemT", "LEMONADE", 0.21, mat("SD_red", "#D7263D", 0.5), parent=g, loc=(0, -0.31, 0.46), extrude=0.01, bevel=0.002)
    box(name + "_top", (1.8, 0.65, 0.06), material=wood, parent=g, loc=(0, 0, 0.78), bevel=0.01, outline=0.012)
    for sx in (-1, 1):
        cyl(name + f"_post{sx}", 0.04, 1.3, material=wood, parent=g, loc=(0.82 * sx, 0.25, 1.43), outline=0.01)
    aw = empty(name + "_aw", (0, 0.0, 2.06), g, rot=(R(-16), 0, 0))
    for i in range(8):
        x = -0.95 + (i + 0.5) * 1.9 / 8
        box(name + f"_aw{i}", (1.9 / 8, 0.8, 0.04), material=paint if i % 2 == 0 else mat("C_cream", "#FFF3E0", 0.6), parent=aw,
            loc=(x, -0.15, 0))
    sg = empty(name + "_sign", (0.55, -0.16, 1.03), g, rot=(R(-8), 0, R(-8)))
    box(name + "_signB", (0.56, 0.04, 0.42), material=mat("C_chalk", "#1F3A2E", 0.9), parent=sg, bevel=0.015, outline=0.008)
    box(name + "_signF", (0.62, 0.03, 0.48), material=mat("C_wood", "#A0703F", 0.7), parent=sg, loc=(0, 0.02, 0), bevel=0.015)
    text(name + "_price", price, 0.2 if len(price) < 4 else 0.17, mat("BD_chalk", "#F5F5F0", 0.9, emit="#FFFFFF", strength=0.35),
         font=FONT_BLACK, parent=sg, loc=(0, -0.025, -0.005), extrude=0.003, bevel=0)
    pitcher = make_pitcher((-0.42, -0.05, 0.81), parent=g, full=full, name=name + "_pitcher")
    for i in range(n_cups):
        make_cup(name + f"_cup{i}", (-0.1 + 0.14 * (i % 3), -0.15 + 0.13 * (i // 3), 0.81), parent=g)
    bowl = empty(name + "_bowl", (-0.72, 0.08, 0.81), g)
    hemisphere(name + "_bowlM", 0.16, material=mat("SD_bowl", "#3A86FF", 0.4), parent=bowl, rot=(R(180), 0, 0), loc=(0, 0, 0.12),
               outline=0.008)
    for i in range(5):
        a = i / 5 * math.tau
        make_lemon(name + f"_lem{i}", (0.07 * math.cos(a), 0.07 * math.sin(a), 0.1 + 0.04 * (i % 2)), parent=bowl, rot=(0, 0, a))
    return dict(root=g, pitcher=pitcher, sign=sg)


def make_sun_char(loc, s=1.0):
    g = empty("SunChar", loc)
    g.scale = (s,) * 3
    sphere("Sun_body", 1.0, material=mat("SUN_body", "#FFC53D", 0.4, emit="#FFB020", strength=2.2), parent=g, outline=0.03)
    for i in range(14):
        a = i / 14 * math.tau
        p = empty(f"Sun_rayP{i}", (0, 0, 0), g, rot=(0, a, 0))
        cyl(f"Sun_ray{i}", 0.22, 0.6, r2=0.0, seg=12, material=mat("SUN_ray", "#FF9A1F", 0.4, emit="#FF8A00", strength=2.5),
            parent=p, loc=(0, 0.1, 1.35), outline=0.02)
    sh = mat("D_shades", "#111111", 0.1, coat=1.0)
    for sx in (-1, 1):
        box(f"Sun_shade{sx}", (0.55, 0.08, 0.32), material=sh, parent=g, loc=(0.32 * sx, -0.92, 0.18), bevel=0.06, outline=0.02)
    box("Sun_bridge", (0.2, 0.06, 0.06), material=sh, parent=g, loc=(0, -0.95, 0.24))
    pts = [(0.36 * math.cos(math.radians(d)), -0.93, -0.25 + 0.2 * math.sin(math.radians(d))) for d in range(200, 341, 10)]
    tube("Sun_smile", pts, 0.05, mat("J_black", "#0E0B12", 0.1, coat=0.8), parent=g)
    for i, (x, z) in enumerate([(0.75, 0.5), (-0.8, 0.35)]):
        sphere(f"Sun_sweat{i}", 0.1, material=mat("J_sweat", "#8FD3FF", 0.05, coat=1.0), parent=g, loc=(x, -0.6, z),
               scale=(0.8, 0.6, 1.4), outline=0.01)
    return g


def make_thermometer(loc, parent=None, burst=True, rot=(0, 0, 0)):
    g = empty("Thermo", loc, parent, rot=rot)
    box("TH_board", (0.34, 0.04, 1.45), material=mat("TH_boardM", "#FFFFFF", 0.4), parent=g, bevel=0.05, outline=0.01)
    cyl("TH_tube", 0.055, 1.1, material=mat("TH_glass", "#F2F7FA", 0.1, coat=1.0), parent=g, loc=(0, -0.04, 0.08), outline=0.006)
    red = mat("TH_red", "#E8231C", 0.3, emit="#FF2A1A", strength=0.8)
    cyl("TH_fill", 0.035, 1.12, material=red, parent=g, loc=(0, -0.07, 0.08))
    sphere("TH_bulb", 0.11, material=red, parent=g, loc=(0, -0.06, -0.55), outline=0.008)
    for i in range(7):
        box(f"TH_tick{i}", (0.08, 0.01, 0.012), material=mat("J_black", "#0E0B12"), parent=g, loc=(0.1, -0.025, -0.35 + i * 0.12))
    if burst:
        cyl("TH_cap", 0.06, 0.06, material=mat("TH_glass", "#F2F7FA"), parent=g, loc=(0.15, -0.1, 0.92), rot=(R(30), R(50), 0), outline=0.006)
        rnd = random.Random(3)
        for i in range(9):
            a = rnd.uniform(-1.2, 1.2)
            sphere(f"TH_drop{i}", 0.03 + 0.015 * rnd.random(), material=red, parent=g,
                   loc=(0.32 * math.sin(a) * rnd.uniform(0.5, 1), -0.12, 0.72 + 0.3 * math.cos(a) * rnd.uniform(0.5, 1)))
    return g


def make_melted_dog(name, loc, breed="golden", rot_z=0.0, s=1.0):
    b = BREEDS[breed]
    g = empty(name, loc, rot=(0, 0, rot_z))
    g.scale = (s * b.get("s", 1.0),) * 3
    furm = mat(f"D_fur_{b['fur']}", b["fur"], 0.75)
    sphere(name + "_puddle", 0.55, material=furm, parent=g, loc=(0, 0.05, 0.03), scale=(1.25, 1.0, 0.07), outline=0.012)
    for i, (x, y) in enumerate([(-0.45, -0.3), (0.45, -0.3), (-0.5, 0.35), (0.5, 0.35)]):
        sphere(name + f"_paw{i}", 0.08, material=furm, parent=g, loc=(x, y, 0.05), scale=(1, 1.2, 0.5), outline=0.008)
    H = dog_head(name + "_", g, (0, -0.15, 0.2), b["fur"], b["snout"], b["patch"], b["ears"], b.get("ear_col"),
                 b.get("eye_patch", False), b.get("shades", False), b.get("bow"), b.get("fluffy", False))
    H["head"].scale = (1.0, 1.0, 0.75)
    H["head"].rotation_euler.x = R(-10)
    D = dict(H, root=g, name=name)
    dog_eyes(D, "bored")
    return D


def dog_sweat(D, n=2):
    drop = mat("J_sweat", "#8FD3FF", 0.05, coat=1.0)
    for i, (x, y, z) in enumerate([(0.27, -0.12, 0.15), (-0.28, -0.1, 0.1), (0.2, -0.2, 0.25)][:n]):
        sphere(f"{D['name']}_sweat{i}", 0.04, material=drop, parent=D["head"], loc=(x, y, z), scale=(0.8, 0.8, 1.5), outline=0.005)


def angry_dog_brows(D, deg=25):
    for side, sx in (("L", -1), ("R", 1)):
        b = bpy.data.objects[f"{D['name']}_brow_{side}"]
        b.rotation_euler.y = R(-deg * sx)
        b.location.z -= 0.02


def dollar_eyes(J):
    green = mat("DL_green", "#2ECC71", 0.3, emit="#2ECC71", strength=1.2)
    for side, (e, pup) in J["eyes"].items():
        for t in [pup] + list(pup.children_recursive):
            t.hide_render = t.hide_viewport = True
        text(f"J_dollar_{side}", "$", 0.2, green, font=FONT_BLACK, parent=e, loc=(0, -0.105, -0.02), extrude=0.012, bevel=0.003)


def make_lemon_bag(parent, loc, rot=(0, 0, 0), glow=False):
    g = empty("LemonBag", loc, parent, rot=rot)
    net = sphere("LB_net", 0.22, material=mat("LB_netM", "#FF8C1A", 0.4, emit="#FF8C1A" if glow else None, strength=3 if glow else 0),
                 parent=g, loc=(0, 0, -0.25), scale=(0.75, 0.6, 1.1), seg=14, rings=10)
    wf = net.modifiers.new("wire", "WIREFRAME")
    wf.thickness = 0.014
    box("LB_tag", (0.18, 0.01, 0.1), material=mat("ST_tag", "#FFFFFF", 0.6, emit="#FFFFFF" if glow else None,
                                                   strength=1.5 if glow else 0), parent=g, loc=(0, -0.14, -0.05))
    text("LB_tagT", "LEMONS", 0.035, mat("SD_red", "#D7263D", 0.5), font=FONT_BLACK, parent=g, loc=(0, -0.147, -0.055),
         extrude=0.001, bevel=0)
    return g


def make_cup_mountain(loc, rows=6, s=1.0, name="Mtn"):
    g = empty(name, loc)
    g.scale = (s,) * 3
    k = 0
    for r in range(rows):
        n = rows - r
        for i in range(n):
            for j in range(max(1, n - 1)):
                make_cup(f"{name}{k}", ((i - (n - 1) / 2) * 0.13, (j - (n - 2) / 2) * 0.13, r * 0.13), parent=g)
                k += 1
    return g
