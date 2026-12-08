"""Mom, props and sets for Little Johnny Ep.1."""
import math
from lib import *


# ---------------------------------------------------------------- Mom
def make_mom(loc=(0, 0, 0), rot_z=0.0, ol=0.012, silhouette=False, slipper=False, dress_col="#E0607E", hairnet=False):
    SIL = mat("M_sil", "#140A10", 0.7)

    def m(name, *a, **k):
        return SIL if silhouette else mat(name, *a, **k)

    skin = m("M_skin", "#E5AD7C", 0.55, sss=0.15)
    dress = m(f"M_dress_{dress_col}", dress_col, 0.6)
    apron = m("M_apron", "#FFFFFF", 0.6)
    hair = m("M_hair", "#3B2416", 0.5)
    curler = m("M_curler", "#FF8FC7", 0.3, coat=0.5)
    shoe = m("M_shoe", "#7A1F3D", 0.4)
    lips = m("M_lips", "#C2185B", 0.35)
    white = m("J_white", "#FFFFFF", 0.15, coat=0.6)
    black = m("J_black", "#0E0B12", 0.1, coat=0.8)
    mouthm = m("J_mouth", "#5A1020", 0.4)
    tongue = m("J_tongue", "#FF6F7D", 0.4)
    brow = m("M_brow", "#2A170D", 0.6)
    red = mat("M_redeye", "#FF2020", 0.3, emit="#FF1A1A", strength=40)

    root = empty("Mom", loc, rot=(0, 0, rot_z))
    body = empty("M_body", (0, 0, 0), root)
    legs = {}
    for sx, side in ((-1, "L"), (1, "R")):
        lp = empty(f"M_legp_{side}", (0.14 * sx, 0, 0.5), body)
        cyl(f"M_leg_{side}", 0.07, 0.44, material=skin, parent=lp, loc=(0, 0, -0.22), outline=ol)
        sphere(f"M_shoe_{side}", 0.12, material=shoe, parent=lp, loc=(0, -0.05, -0.45), scale=(0.9, 1.5, 0.55), outline=ol)
        legs[side] = lp
    cyl("M_dress", 0.5, 0.88, r2=0.28, material=dress, parent=body, loc=(0, 0, 0.8), outline=ol)
    box("M_apron", (0.52, 0.03, 0.62), material=apron, parent=body, loc=(0, -0.4, 0.74), rot=(math.radians(-14), 0, 0), bevel=0.02)
    sphere("M_torso", 0.34, material=dress, parent=body, loc=(0, 0, 1.33), scale=(1, 0.8, 1.0), outline=ol)
    box("M_bib", (0.3, 0.03, 0.3), material=apron, parent=body, loc=(0, -0.27, 1.33), bevel=0.02)
    arms = {}
    for sx, side in ((-1, "L"), (1, "R")):
        piv = empty(f"M_arm_{side}", (0.33 * sx, 0, 1.5), body, rot=(0, math.radians(-12 * sx), 0))
        sphere(f"M_sleeve_{side}", 0.12, material=dress, parent=piv, loc=(0, 0, -0.03), outline=ol)
        cyl(f"M_upper_{side}", 0.062, 0.48, material=skin, parent=piv, loc=(0, 0, -0.27), outline=ol)
        hand = empty(f"M_hand_{side}", (0, 0, -0.54), piv)
        sphere(f"M_handM_{side}", 0.09, material=skin, parent=hand, outline=ol)
        arms[side] = piv
    neck = empty("M_neck", (0, 0, 1.6), body)
    head = empty("M_head", (0, 0, 0.42), neck)
    sphere("M_skull", 0.44, material=skin, parent=head, scale=(1, 0.95, 1.0), outline=ol, seg=48, rings=24)
    for sx in (-1, 1):
        sphere(f"M_ear{sx}", 0.09, material=skin, parent=head, loc=(0.43 * sx, 0.02, -0.02), scale=(0.5, 0.8, 1), outline=ol)
    eyes = {}
    for sx, side in ((-1, "L"), (1, "R")):
        e = empty(f"M_eye_{side}", (0.155 * sx, -0.315, 0.02), head)
        sphere(f"M_eyeW_{side}", 0.12, material=SIL if silhouette else white, parent=e, scale=(0.95, 0.75, 1.1), outline=0.008)
        pup = empty(f"M_pupil_{side}", (0, -0.065, 0), e)
        sphere(f"M_pupilB_{side}", 0.06 if not silhouette else 0.075, material=red if silhouette else black, parent=pup,
               loc=(0, -0.02, 0), scale=(1, 0.5, 1.1))
        if not silhouette:
            sphere(f"M_hl_{side}", 0.02, material=mat("J_hl", "#FFFFFF"), parent=pup, loc=(0.025, -0.05, 0.03))
        for i in range(3):
            a = math.radians(40 + i * 25)
            tube(f"M_lash{side}{i}", [(0.1 * math.cos(a) * sx, -0.06, 0.1 * math.sin(a)),
                                       (0.15 * math.cos(a) * sx, -0.06, 0.15 * math.sin(a))], 0.01, black, parent=e)
        eyes[side] = (e, pup)
    brows = {}
    for sx, side in ((-1, "L"), (1, "R")):
        b = empty(f"M_brow_{side}", (0.15 * sx, -0.38, 0.2), head)
        cyl(f"M_browM_{side}", 0.026, 0.16, material=brow, parent=b, rot=(0, math.radians(90), 0))
        brows[side] = b
    sphere("M_nose", 0.05, material=skin, parent=head, loc=(0, -0.43, -0.08), outline=0.006)
    mouths = {}
    pts = []
    for d in range(200, 341, 10):
        a = math.radians(d)
        x, z = 0.11 * math.cos(a), -0.2 + 0.07 * math.sin(a)
        y = -math.sqrt(max(0, 0.44 ** 2 - x * x - z * z)) * 0.95 - 0.006
        pts.append((x, y, z))
    mouths["smile"] = tube("M_mouth_smile", pts, 0.022, lips, parent=head)
    yell = empty("M_mouth_yell", (0, -0.36, -0.22), head)
    hemisphere("M_yellM", 0.16, material=mouthm, parent=yell, rot=(math.radians(180), 0, 0), scale=(1.1, 0.35, 1.2), outline=0.01)
    box("M_teethT", (0.26, 0.03, 0.04), material=white, parent=yell, loc=(0, -0.03, -0.015), bevel=0.01)
    box("M_teethB", (0.2, 0.03, 0.035), material=white, parent=yell, loc=(0, -0.03, -0.16), bevel=0.01)
    sphere("M_tongue", 0.07, material=tongue, parent=yell, loc=(0, -0.02, -0.12), scale=(1.2, 0.4, 0.5))
    mouths["yell"] = yell
    # hair, bun, curlers
    sphere("M_hairBack", 0.47, material=hair, parent=head, loc=(0, 0.07, 0.07), scale=(1.02, 1, 0.92), outline=ol)
    sphere("M_bun", 0.24, material=hair, parent=head, loc=(0, 0.12, 0.55), outline=ol)
    for i, (x, z) in enumerate([(-0.24, 0.36), (0, 0.42), (0.24, 0.36)]):
        cyl(f"M_curl{i}", 0.055, 0.16, material=curler, parent=head, loc=(x, -0.22, z), rot=(0, math.radians(90), 0), outline=0.008)
    if hairnet:
        net = sphere("M_hairnet", 0.5, material=mat("M_netM", "#F4F4F4", 0.5), parent=head, loc=(0, 0.07, 0.12), scale=(1.02, 1, 0.95),
                     seg=16, rings=10)
        net.modifiers.new("wire", "WIREFRAME").thickness = 0.01
    set_mouth(mouths, "smile")
    M = dict(root=root, body=body, neck=neck, head=head, arms=arms, legs=legs, eyes=eyes, brows=brows, mouths=mouths)
    if slipper:
        make_slipper(arms["R"].children[-1] if False else [c for c in arms["R"].children if c.name.startswith("M_hand_")][0])
    return M


def angry_brows(F, deg=28, lower=0.03):
    F["brows"]["L"].rotation_euler.y = math.radians(deg)
    F["brows"]["R"].rotation_euler.y = math.radians(-deg)
    for b in F["brows"].values():
        b.location.z -= lower


def worried_brows(F, deg=20, raise_=0.03):
    F["brows"]["L"].rotation_euler.y = math.radians(-deg)
    F["brows"]["R"].rotation_euler.y = math.radians(deg)
    for b in F["brows"].values():
        b.location.z += raise_


def look(F, dx=0.0, dz=0.0, scale=1.0):
    for e, pup in F["eyes"].values():
        pup.location.x = dx
        pup.location.z = dz
        pup.scale = (scale,) * 3


def make_slipper(parent, loc=(0, 0, -0.05), rot=(math.radians(-90), 0, 0)):
    g = empty("Slipper", loc, parent, rot=rot)
    blue = mat("SL_blue", "#2F80ED", 0.4)
    box("SL_sole", (0.16, 0.38, 0.035), material=blue, parent=g, loc=(0, -0.12, 0), bevel=0.03, outline=0.01)
    tube("SL_strap", [(-0.07, 0.0, 0.02), (0, -0.12, 0.07), (0.07, 0.0, 0.02)], 0.018, mat("SL_strapM", "#FFFFFF", 0.4), parent=g)
    return g


# ---------------------------------------------------------------- props
def make_bill(parent=None, loc=(0, 0, 0), rot=(0, 0, 0), s=1.0):
    g = empty("Bill", loc, parent, rot=rot)
    g.scale = (s,) * 3
    green = mat("B_green", "#8CC66D", 0.6)
    dark = mat("B_dark", "#1E5631", 0.5)
    box("B_paper", (0.5, 0.01, 0.24), material=green, parent=g, bevel=0.004)
    box("B_inner", (0.44, 0.012, 0.19), material=mat("B_light", "#B6E09A", 0.6), parent=g)
    sphere("B_seal", 0.06, material=dark, parent=g, loc=(0, -0.004, 0), scale=(1, 0.12, 1))
    text("B_t1", "$10", 0.07, mat("B_light2", "#E9FFD9", 0.5), parent=g, loc=(0, -0.012, -0.005), extrude=0.002, bevel=0)
    for sx, sz in ((-1, 1), (1, -1)):
        text(f"B_c{sx}", "10", 0.05, dark, parent=g, loc=(0.18 * sx, -0.009, 0.06 * sz), extrude=0.002, bevel=0)
    return g


def make_milk(loc=(0, 0, 0), s=1.0, parent=None, face="sad", rot_z=0.0):
    g = empty("Milk", loc, parent, rot=(0, 0, rot_z))
    g.scale = (s,) * 3
    white = mat("MK_white", "#F7F9FC", 0.4, coat=0.3)
    blue = mat("MK_blue", "#3A86FF", 0.4)
    box("MK_body", (0.32, 0.32, 0.5), material=white, parent=g, loc=(0, 0, 0.25), bevel=0.015, outline=0.008)
    box("MK_band", (0.325, 0.325, 0.12), material=blue, parent=g, loc=(0, 0, 0.1), bevel=0.01)
    roof = box("MK_roof", (0.32, 0.226, 0.226), material=white, parent=g, loc=(0, 0, 0.5), rot=(math.radians(45), 0, 0), bevel=0.01, outline=0.008)
    box("MK_fin", (0.33, 0.03, 0.1), material=white, parent=g, loc=(0, 0, 0.66), bevel=0.008, outline=0.008)
    text("MK_t", "MILK", 0.09, mat("MK_blueT", "#1E5BD6", 0.4), parent=g, loc=(0, -0.165, 0.1), extrude=0.004, bevel=0,
         )
    # face
    black = mat("J_black", "#0E0B12", 0.1, coat=0.8)
    whiteE = mat("J_white", "#FFFFFF", 0.15, coat=0.6)
    for sx in (-1, 1):
        e = empty(f"MK_eye{sx}", (0.07 * sx, -0.16, 0.33), g)
        sphere(f"MK_eyeW{sx}", 0.05, material=whiteE, parent=e, scale=(1, 0.4, 1.15), outline=0.004)
        sphere(f"MK_pup{sx}", 0.027, material=black, parent=e, loc=(0, -0.018, -0.012 if face == "sad" else 0), scale=(1, 0.4, 1))
        if face == "sad":
            tube(f"MK_brow{sx}", [(0.07 * sx - 0.04 * sx, -0.165, 0.41), (0.07 * sx + 0.035 * sx, -0.165, 0.395)], 0.008, black, parent=g)
    if face == "sad":
        pts = [(0.05 * math.cos(math.radians(d)), -0.163, 0.22 + 0.03 * math.sin(math.radians(d))) for d in range(20, 161, 20)]
        tube("MK_mouth", pts, 0.009, black, parent=g)
        sphere("MK_tear", 0.018, material=mat("J_sweat", "#8FD3FF", 0.05, coat=1.0), parent=g, loc=(0.08, -0.17, 0.27), scale=(0.8, 0.5, 1.4))
    else:
        pts = [(0.05 * math.cos(math.radians(d)), -0.163, 0.25 + 0.03 * math.sin(math.radians(d))) for d in range(200, 341, 20)]
        tube("MK_mouth", pts, 0.009, black, parent=g)
    return g


def sparkle(name, loc, s=0.1, color="#FFF6C8", parent=None, strength=8):
    g = empty(name, loc, parent)
    g.scale = (s,) * 3
    m = mat(f"SP_{color}", color, 0.3, emit=color, strength=strength)
    sphere(f"{name}_a", 1.0, material=m, parent=g, scale=(1, 0.08, 0.08), seg=12, rings=6)
    sphere(f"{name}_b", 1.0, material=m, parent=g, scale=(0.08, 0.08, 1), seg=12, rings=6)
    sphere(f"{name}_c", 0.18, material=m, parent=g, seg=12, rings=6)
    return g


def ray_mat(color, strength=1.5, alpha=0.35):
    key = f"RAY_{color}"
    if key in _mats_cache:
        return _mats_cache[key]
    m = bpy.data.materials.new(key)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*hexc(color), 1)
    em.inputs["Strength"].default_value = strength
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = alpha
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    _mats_cache[key] = m
    return m


_mats_cache = {}


def god_rays(center=(0, 1.5, 1.0), n=14, length=7, color="#FFE7A0", strength=2.0):
    g = empty("Rays", center)
    for i in range(n):
        a = i / n * math.tau
        piv = empty(f"RayP{i}", (0, 0, 0), g, rot=(0, a, 0))
        cyl(f"Ray{i}", 0.02, length, r2=0.55 if i % 2 else 0.35, seg=4, material=ray_mat(color, strength, 0.45 if i % 2 else 0.3),
            parent=piv, loc=(0, 0, length / 2), smooth=False)
    return g


def make_table_chairs(loc=(0, 0, 0)):
    g = empty("Dining", loc)
    wood = mat("D_wood", "#B07945", 0.6)
    wood2 = mat("D_wood2", "#8C5A32", 0.6)
    cloth = mat("D_cloth", "#F4F1E8", 0.8)
    box("D_top", (1.8, 1.0, 0.07), material=wood, parent=g, loc=(0, 0.55, 0.78), bevel=0.02, outline=0.01)
    box("D_cloth", (1.85, 0.6, 0.02), material=cloth, parent=g, loc=(0, 0.55, 0.825))
    for x in (-0.8, 0.8):
        for y in (0.15, 0.95):
            cyl(f"D_leg{x}{y}", 0.04, 0.76, material=wood2, parent=g, loc=(x, y, 0.38))
    chairs = []
    for i, x in enumerate([-0.75, 0.0, 0.75]):
        c = empty(f"Chair{i}", (x, -0.15, 0), g)
        box(f"C_seat{i}", (0.5, 0.48, 0.06), material=wood, parent=c, loc=(0, 0, 0.48), bevel=0.02, outline=0.01)
        box(f"C_back{i}", (0.5, 0.06, 0.6), material=wood, parent=c, loc=(0, -0.22, 0.8), bevel=0.02, outline=0.01)
        for dx in (-0.2, 0.2):
            for dy in (-0.2, 0.2):
                cyl(f"C_leg{i}{dx}{dy}", 0.03, 0.46, material=wood2, parent=c, loc=(dx, dy, 0.23))
        chairs.append(c)
    return g, chairs


def make_note(loc, body, rot=(0, 0, 0), parent=None, s=1.0):
    g = empty("Note", loc, parent, rot=rot)
    g.scale = (s,) * 3
    box("N_paper", (0.42, 0.3, 0.004), material=mat("N_paperM", "#FFF7C2", 0.8), parent=g)
    text("N_text", body, 0.06, mat("N_ink", "#1A237E", 0.6), font=FONT_XBOLD, parent=g, loc=(0, 0, 0.003), rot=(0, 0, 0),
         extrude=0.001, bevel=0, spacing=1.0)
    return g


def make_signpost(loc=(0, 0, 0)):
    g = empty("Signpost", loc)
    wood = mat("SG_wood", "#8B5A2B", 0.7)
    cyl("SG_pole", 0.07, 3.3, material=wood, parent=g, loc=(0, 0, 1.65), outline=0.012)
    signs = {}
    for name, label, color, z, ang in (("shake", "MILKSHAKE", "#FF5CA8", 2.95, 180 - 18), ("milk", "MILK", "#3A86FF", 2.45, 18)):
        p = empty(f"SG_{name}", (0, 0, z), g, rot=(0, 0, math.radians(ang)))
        box(f"SG_board_{name}", (1.25, 0.08, 0.36), material=mat(f"SG_{name}M", color, 0.5), parent=p, loc=(0.7, 0, 0), bevel=0.02, outline=0.012)
        cyl(f"SG_tip_{name}", 0.26, 0.08, r2=0.26, seg=3, material=mat(f"SG_{name}M", color), parent=p, loc=(1.38, 0, 0),
            rot=(math.radians(90), 0, math.radians(0)), smooth=False, outline=0.012)
        # text on both faces so it reads from the front whatever the arrow direction
        text(f"SG_t_{name}", label, 0.2, mat("SG_textM", "#FFFFFF", 0.4), parent=p, loc=(0.68, -0.045, -0.005), extrude=0.005, bevel=0)
        text(f"SG_t2_{name}", label, 0.2, mat("SG_textM", "#FFFFFF"), parent=p, loc=(0.68, 0.045, -0.005),
             rot=(math.radians(90), 0, math.radians(180)), extrude=0.005, bevel=0)
        signs[name] = p
    return g, signs


def make_chalkboard(loc=(0, 0, 0), lines=(), parent=None):
    g = empty("Board", loc, parent)
    box("BD_frame", (4.4, 0.08, 2.3), material=mat("BD_wood", "#9C6B3C", 0.6), parent=g, loc=(0, 0.02, 0), bevel=0.03)
    box("BD_board", (4.2, 0.06, 2.1), material=mat("BD_green", "#2E5E46", 0.9), parent=g, loc=(0, -0.01, 0))
    box("BD_tray", (4.2, 0.18, 0.05), material=mat("BD_wood", "#9C6B3C"), parent=g, loc=(0, -0.1, -1.1), bevel=0.01)
    chalk = mat("BD_chalk", "#F5F5F0", 0.9, emit="#FFFFFF", strength=0.35)
    yellow = mat("BD_chalkY", "#FFE066", 0.9, emit="#FFE066", strength=0.35)
    for i, (body, size, z, col) in enumerate(lines):
        text(f"BD_line{i}", body, size, yellow if col == "y" else chalk, font=FONT_BLACK, parent=g, loc=(0, -0.045, z),
             extrude=0.002, bevel=0, spacing=0.9)
    return g


def fireball(name, loc, r, parent=None, color="#FF8A00", strength=12):
    return sphere(name, r, material=mat(f"FB_{color}", color, 0.5, emit=color, strength=strength), parent=parent, loc=loc,
                  seg=24, rings=12)


# ---------------------------------------------------------------- sets
STREET_CAFE_X = 9.4


def build_street(night=False):
    make_street(extent=70)
    make_town_bg(((-9.0, 4.4, 5.5, 1.0), (-4.6, 4.0, 6.5, 1.0), (-0.2, 4.4, 5.0, 1.0), (4.4, 4.0, 6.0, 1.0),
                  (14.8, 4.4, 5.2, 1.0), (19.2, 4.0, 6.4, 1.0), (-13.4, 4.2, 6.0, 1.0)))
    cafe, sign = make_cafe((STREET_CAFE_X, 1.0, 0))
    sign.location.x = -0.4
    shake = make_milkshake((STREET_CAFE_X + 2.35, 1.25, 3.95), scale=1.5)
    for i, x in enumerate([-6.8, -10.5, 17.0]):
        make_tree(f"Tree{i}", (x, -2.2, 0), 1.0)
    lamps = [make_lamp(f"Lamp{i}", (x, -2.6, 0)) for i, x in enumerate([-2.6, 6.2, 13.0])]
    if night:
        setup_world(top="#0B1636", bottom="#2A2350", light="#26305C", light_strength=0.25)
    else:
        setup_world()
        sun(3.2, rot=(55, 0, -30))
    return cafe, sign, shake, lamps


def build_void(top="#FF4FA8", bottom="#5B1A9E", light="#FFD6F0"):
    setup_world(top=top, bottom=bottom, light=light, light_strength=0.6)


def build_kitchen():
    wall = mat("K_wall", "#FFE9B5", 0.85)
    box("K_back", (12, 0.2, 6), material=wall, loc=(0, 2.2, 3))
    box("K_side", (0.2, 8, 6), material=wall, loc=(-4.2, -1, 3))
    floor = mat("K_floor", "#FFFFFF", 0.5)
    nt = floor.node_tree
    p = nt.nodes.get("Principled BSDF")
    ch = nt.nodes.new("ShaderNodeTexChecker")
    ch.inputs["Color1"].default_value = (*hexc("#F2F2F2"), 1)
    ch.inputs["Color2"].default_value = (*hexc("#E05A5A"), 1)
    ch.inputs["Scale"].default_value = 6.0
    nt.links.new(ch.outputs["Color"], p.inputs["Base Color"])
    box("K_floor", (12, 10, 0.1), material=floor, loc=(0, -1, -0.05))
    box("K_window", (1.8, 0.05, 1.3), material=mat("K_win", "#CFEFFF", 0.3, emit="#D9F3FF", strength=2.5), loc=(1.8, 2.09, 2.1))
    for (x, z, sx, sz) in [(1.8, 2.8, 2.0, 0.1), (1.8, 1.4, 2.0, 0.1), (0.85, 2.1, 0.1, 1.5), (2.75, 2.1, 0.1, 1.5), (1.8, 2.1, 0.06, 1.3)]:
        box("K_wframe", (sx, 0.1, sz), material=mat("K_trim", "#FFFFFF", 0.4), loc=(x, 2.05, z), bevel=0.01)
    box("K_counter", (3.0, 0.8, 1.0), material=mat("K_cab", "#5FB7A8", 0.5), loc=(1.8, 1.7, 0.5), bevel=0.03, outline=0.01)
    box("K_ctop", (3.1, 0.9, 0.08), material=mat("K_ctopM", "#F4F4F4", 0.3), loc=(1.8, 1.7, 1.04), bevel=0.02)
    box("K_fridge", (1.0, 0.9, 2.3), material=mat("K_fridgeM", "#F7F7F7", 0.25, coat=0.5), loc=(-2.6, 1.6, 1.15), bevel=0.08, outline=0.012)
    box("K_fhandle", (0.06, 0.06, 0.5), material=mat("lampPole", "#2E3440", 0.4, metal=0.6), loc=(-2.2, 1.12, 1.5), bevel=0.02)
    setup_world(top="#FFE9C9", bottom="#FFD9A8", light="#FFF1DE", light_strength=0.8)


def build_fork():
    grass = mat("F_grass", "#79C267", 0.9)
    box("F_ground", (60, 60, 0.1), material=grass, loc=(0, 20, -0.05))
    dirt = mat("F_dirt", "#D9A86C", 0.9)
    box("F_pathMain", (1.6, 6, 0.02), material=dirt, loc=(0, -3.2, 0.01))
    for sx in (-1, 1):
        box(f"F_path{sx}", (1.5, 30, 0.02), material=dirt, loc=(sx * 7.5, 13.5, 0.012), rot=(0, 0, math.radians(-28 * sx)))
    for i, (x, y, s) in enumerate([(-5, 7, 1.2), (5.5, 8, 1.0), (-9, 14, 1.4), (10, 15, 1.3), (0, 18, 1.5), (-3, 25, 1.6), (6, 24, 1.4)]):
        make_tree(f"FTree{i}", (x, y, 0), s)
    bush = mat("F_bush", "#5DAA4F", 0.8)
    for i, (x, y) in enumerate([(-2.4, 1.5), (2.6, 1.8), (-1.6, 4), (3.5, 3.5)]):
        sphere(f"F_bush{i}", 0.45, material=bush, loc=(x, y, 0.2), scale=(1.3, 1, 0.8), outline=0.012, seg=24, rings=12)
    setup_world(top="#3DA5FF", bottom="#FFE2C4")
    sun(3.0, rot=(50, 0, -25))


def build_classroom(lines):
    box("CL_wall", (14, 0.2, 7), material=mat("CL_wallM", "#F3E3C3", 0.85), loc=(0, 1.2, 3.5))
    floor = mat("CL_floor", "#C8925A", 0.6)
    box("CL_floor", (14, 10, 0.1), material=floor, loc=(0, -2, -0.05))
    board = make_chalkboard((0.6, 1.05, 2.3), lines)
    box("CL_desk", (1.6, 0.8, 0.08), material=mat("D_wood", "#B07945"), loc=(2.3, -0.9, 0.85), bevel=0.02, outline=0.01)
    box("CL_deskBase", (1.5, 0.7, 0.8), material=mat("D_wood2", "#8C5A32"), loc=(2.3, -0.9, 0.42), bevel=0.02, outline=0.01)
    sphere("CL_apple", 0.12, material=mat("S_cherryM", "#D7263D", 0.15, coat=1.0), loc=(2.0, -0.9, 1.0), outline=0.008)
    setup_world(top="#FFF0D6", bottom="#FFE1B0", light="#FFF4E0", light_strength=0.9)
    return board
