"""Ep. 4 (Factors of Production): Mr. Dime, janitor, lunch lady, school, schoolyard, cafeteria, bus, oven, computer, desks."""
import math, random
from sets_ep3 import *

R = math.radians


# ---------------------------------------------------------------- adult man (Mr. Dime / janitor)
def make_man(name="Dime", loc=(0, 0, 0), rot_z=0.0, outfit="teacher", ol=0.012):
    pre = name + "_"
    skin = mat("T_skin", "#E8B48A", 0.55, sss=0.15)
    if outfit == "teacher":
        top, legc, sleeve = mat("T_vest", "#3E7D5A", 0.7), mat("T_pants", "#6B4F3A", 0.7), mat("T_shirt", "#F7F7F2", 0.6)
    else:
        top, legc, sleeve = mat("T_overall", "#3A6EA5", 0.7), mat("T_overall", "#3A6EA5"), mat("T_grey", "#9AA3AD", 0.6)
    shoe = mat("T_shoe", "#3B2A1E", 0.4, coat=0.4)
    hair = mat("T_hair", "#B9B4AC", 0.6)
    stache = mat("T_stache", "#7A5A3A" if outfit == "teacher" else "#2E2420", 0.7)
    black = mat("J_black", "#0E0B12", 0.1, coat=0.8)
    white = mat("J_white", "#FFFFFF", 0.15, coat=0.6)
    root = empty(name, loc, rot=(0, 0, rot_z))
    body = empty(pre + "body", (0, 0, 0), root)
    legs = {}
    for sx, side in ((-1, "L"), (1, "R")):
        lp = empty(pre + f"legp_{side}", (0.15 * sx, 0, 0.66), body)
        cyl(pre + f"leg_{side}", 0.09, 0.62, material=legc, parent=lp, loc=(0, 0, -0.31), outline=ol)
        sphere(pre + f"shoe_{side}", 0.12, material=shoe, parent=lp, loc=(0, -0.06, -0.63), scale=(0.9, 1.5, 0.55), outline=ol)
        legs[side] = lp
    cyl(pre + "hips", 0.28, 0.3, r2=0.3, material=legc, parent=body, loc=(0, 0, 0.8), outline=ol)
    sphere(pre + "torso", 0.36, material=top, parent=body, loc=(0, 0, 1.22), scale=(1, 0.8, 1.15), outline=ol)
    if outfit == "teacher":
        box(pre + "collar", (0.26, 0.04, 0.12), material=sleeve, parent=body, loc=(0, -0.24, 1.55), bevel=0.02)
        bt = mat("T_bow", "#D7263D", 0.4)
        for sx in (-1, 1):
            sphere(pre + f"bow{sx}", 0.06, material=bt, parent=body, loc=(0.06 * sx, -0.29, 1.5), scale=(1.2, 0.5, 0.8), outline=0.006)
        sphere(pre + "bowC", 0.03, material=bt, parent=body, loc=(0, -0.31, 1.5), outline=0.006)
    else:
        for sx in (-1, 1):
            box(pre + f"strap{sx}", (0.07, 0.02, 0.45), material=top, parent=body, loc=(0.14 * sx, -0.28, 1.35), bevel=0.01)
            sphere(pre + f"btn{sx}", 0.025, material=mat("S_gold", "#E8B64C", 0.25, metal=1.0), parent=body, loc=(0.14 * sx, -0.3, 1.5))
    arms, hands = {}, {}
    for sx, side in ((-1, "L"), (1, "R")):
        piv = empty(pre + f"arm_{side}", (0.36 * sx, 0, 1.52), body, rot=(0, R(-12 * sx), 0))
        sphere(pre + f"sleeve_{side}", 0.12, material=sleeve, parent=piv, loc=(0, 0, -0.03), outline=ol)
        cyl(pre + f"upper_{side}", 0.068, 0.5, material=sleeve, parent=piv, loc=(0, 0, -0.28), outline=ol)
        hand = empty(pre + f"hand_{side}", (0, 0, -0.56), piv)
        sphere(pre + f"handM_{side}", 0.09, material=skin, parent=hand, outline=ol)
        arms[side], hands[side] = piv, hand
    neck = empty(pre + "neck", (0, 0, 1.66), body)
    head = empty(pre + "head", (0, 0, 0.44), neck)
    sphere(pre + "skull", 0.43, material=skin, parent=head, scale=(1, 0.95, 1.02), outline=ol, seg=48, rings=24)
    for sx in (-1, 1):
        sphere(pre + f"ear{sx}", 0.09, material=skin, parent=head, loc=(0.42 * sx, 0.02, -0.02), scale=(0.5, 0.8, 1), outline=ol)
        sphere(pre + f"hairS{sx}", 0.16, material=hair, parent=head, loc=(0.36 * sx, 0.12, 0.05), scale=(0.45, 0.9, 0.7), outline=ol)
    sphere(pre + "hairB", 0.3, material=hair, parent=head, loc=(0, 0.3, 0.02), scale=(1.1, 0.5, 0.7), outline=ol)
    eyes = {}
    for sx, side in ((-1, "L"), (1, "R")):
        e = empty(pre + f"eye_{side}", (0.15 * sx, -0.32, 0.06), head)
        sphere(pre + f"eyeW_{side}", 0.1, material=white, parent=e, scale=(0.95, 0.75, 1.1), outline=0.007)
        pup = empty(pre + f"pupil_{side}", (0, -0.055, 0), e)
        sphere(pre + f"pupilB_{side}", 0.05, material=black, parent=pup, loc=(0, -0.015, 0), scale=(1, 0.5, 1.1))
        sphere(pre + f"hl_{side}", 0.016, material=mat("J_hl", "#FFFFFF"), parent=pup, loc=(0.02, -0.042, 0.02))
        eyes[side] = (e, pup)
    brows = {}
    for sx, side in ((-1, "L"), (1, "R")):
        b = empty(pre + f"brow_{side}", (0.15 * sx, -0.37, 0.22), head)
        cyl(pre + f"browM_{side}", 0.03, 0.17, material=hair, parent=b, rot=(0, R(90), 0))
        brows[side] = b
    sphere(pre + "nose", 0.075, material=mat("T_nose", "#E39E78", 0.5), parent=head, loc=(0, -0.43, -0.06), outline=0.007)
    for sx in (-1, 1):
        sphere(pre + f"stache{sx}", 0.1, material=stache, parent=head, loc=(0.08 * sx, -0.4, -0.16), scale=(1.2, 0.6, 0.55),
               rot=(0, R(-15 * sx), 0), outline=0.008)
    mouths = {}
    pts = []
    for d in range(205, 336, 10):
        a = math.radians(d)
        x, z = 0.1 * math.cos(a), -0.24 + 0.05 * math.sin(a)
        y = -math.sqrt(max(0, 0.43 ** 2 - x * x - z * z)) * 0.95 - 0.006
        pts.append((x, y, z))
    mouths["smile"] = tube(pre + "smile", pts, 0.018, black, parent=head)
    grin = empty(pre + "mouth_grin", (0, -0.35, -0.27), head)
    hemisphere(pre + "grinM", 0.12, material=mat("J_mouth", "#5A1020", 0.4), parent=grin, rot=(R(180), 0, 0), scale=(1.2, 0.35, 0.9),
               outline=0.008)
    box(pre + "teeth", (0.2, 0.03, 0.03), material=white, parent=grin, loc=(0, -0.03, -0.012), bevel=0.01)
    mouths["grin"] = grin
    if outfit == "teacher":
        rim = mat("J_glassRim", "#1B1B1B", 0.3, coat=0.5)
        for sx in (-1, 1):
            p = [(0.15 * sx + 0.12 * math.cos(a / 16 * math.tau), -0.44, 0.06 + 0.12 * math.sin(a / 16 * math.tau)) for a in range(17)]
            tube(pre + f"gl{sx}", p, 0.014, rim, parent=head)
        tube(pre + "glBr", [(-0.03, -0.45, 0.08), (0.03, -0.45, 0.08)], 0.012, rim, parent=head)
    else:
        capm = mat("T_cap", "#3A6EA5", 0.5)
        hemisphere(pre + "cap", 0.45, material=capm, parent=head, loc=(0, 0.02, 0.12), scale=(1, 1, 0.75), outline=ol)
        cyl(pre + "capBrim", 0.26, 0.03, material=capm, parent=head, loc=(0, -0.42, 0.13), scale=(1.1, 1, 1), outline=ol)
    set_mouth(mouths, "smile")
    return dict(root=root, body=body, neck=neck, head=head, arms=arms, hands=hands, legs=legs, eyes=eyes, brows=brows, mouths=mouths)


# ---------------------------------------------------------------- props
def make_bus(loc, rot_z=0.0, name="Bus"):
    g = empty(name, loc, rot=(0, 0, rot_z))
    yel = mat("BUS_yellow", "#F7B500", 0.45, coat=0.4)
    black = mat("BUS_black", "#1C1C1C", 0.5)
    glass = mat("BUS_glass", "#2A3B4C", 0.1, coat=1.0)
    box(name + "_body", (4.6, 1.7, 1.6), material=yel, parent=g, loc=(0, 0, 1.25), bevel=0.12, outline=0.014)
    box(name + "_hood", (0.9, 1.6, 0.9), material=yel, parent=g, loc=(2.65, 0, 0.9), bevel=0.1, outline=0.014)
    box(name + "_stripe", (4.62, 1.72, 0.08), material=black, parent=g, loc=(0, 0, 0.95))
    for i in range(6):
        box(name + f"_win{i}", (0.55, 1.74, 0.5), material=glass, parent=g, loc=(-1.8 + i * 0.72, 0, 1.55), bevel=0.04)
    box(name + "_wind", (0.05, 1.5, 0.55), material=glass, parent=g, loc=(2.31, 0, 1.6), bevel=0.03)
    for x in (-1.5, 1.9):
        for sy in (-1, 1):
            cyl(name + f"_wheel{x}{sy}", 0.38, 0.28, material=black, parent=g, loc=(x, 0.8 * sy, 0.38), rot=(R(90), 0, 0), outline=0.012)
            cyl(name + f"_hub{x}{sy}", 0.15, 0.3, material=mat("BUS_hub", "#C8CDD3", 0.3, metal=0.8), parent=g, loc=(x, 0.8 * sy, 0.38),
                rot=(R(90), 0, 0))
    text(name + "_txt", "SCHOOL BUS", 0.24, black, parent=g, loc=(-0.3, -0.87, 1.08), extrude=0.01, bevel=0)
    for sy in (-1, 1):
        sphere(name + f"_light{sy}", 0.09, material=mat("BUS_light", "#FFF4C2", 0.2, emit="#FFF0B0", strength=3), parent=g,
               loc=(3.1, 0.55 * sy, 0.95))
    sg = empty(name + "_stop", (1.6, -0.9, 1.25), g)
    cyl(name + "_stopS", 0.22, 0.03, seg=8, material=mat("BUS_red", "#D7263D", 0.4), parent=sg, rot=(R(90), 0, R(22.5)), outline=0.008)
    text(name + "_stopT", "STOP", 0.1, mat("J_white", "#FFFFFF"), parent=sg, loc=(0, -0.02, 0), extrude=0.003, bevel=0)
    return g


def make_fountain(loc, name="Fountain"):
    g = empty(name, loc)
    stone = mat("FT_stone", "#B8B3AA", 0.8)
    cyl(name + "_ped", 0.14, 0.85, r2=0.11, material=stone, parent=g, loc=(0, 0, 0.42), outline=0.01)
    cyl(name + "_basin", 0.32, 0.14, r2=0.36, material=stone, parent=g, loc=(0, 0, 0.92), outline=0.01)
    water = mat("FT_water", "#7FD0FF", 0.05, emit="#9FDCFF", strength=0.6, coat=1.0)
    cyl(name + "_pool", 0.3, 0.02, material=water, parent=g, loc=(0, 0, 0.99))
    tube(name + "_arc", [(0.0, 0, 1.0), (0.04, 0, 1.25), (0.12, 0, 1.38), (0.22, 0, 1.32), (0.28, 0, 1.08)], 0.028, water, parent=g)
    for i in range(4):
        sphere(name + f"_drop{i}", 0.02, material=water, parent=g, loc=(0.26 + 0.03 * i, 0.02 * (i % 2), 1.12 - 0.04 * i))
    return g


def make_oven(loc, rot_z=0.0, name="Oven"):
    g = empty(name, loc, rot=(0, 0, rot_z))
    steel = mat("OV_steel", "#C8CDD3", 0.25, metal=0.85)
    box(name + "_body", (1.2, 0.8, 1.1), material=steel, parent=g, loc=(0, 0, 0.55), bevel=0.04, outline=0.012)
    box(name + "_door", (1.0, 0.04, 0.7), material=mat("OV_dark", "#2B2B30", 0.3), parent=g, loc=(0, -0.41, 0.48), bevel=0.03)
    box(name + "_win", (0.75, 0.05, 0.38), material=mat("OV_glow", "#FF8A3D", 0.3, emit="#FF7A1A", strength=4), parent=g,
        loc=(0, -0.42, 0.5), bevel=0.02)
    box(name + "_handle", (0.8, 0.06, 0.05), material=steel, parent=g, loc=(0, -0.47, 0.88), bevel=0.02)
    for i in range(4):
        cyl(name + f"_knob{i}", 0.04, 0.05, material=mat("J_black", "#0E0B12"), parent=g, loc=(-0.36 + i * 0.24, -0.42, 1.0),
            rot=(R(90), 0, 0))
    return g


def make_computer(loc, rot_z=0.0, name="PC"):
    g = empty(name, loc, rot=(0, 0, rot_z))
    blk = mat("PC_black", "#222226", 0.4)
    box(name + "_mon", (0.62, 0.05, 0.42), material=blk, parent=g, loc=(0, 0, 0.42), bevel=0.02, outline=0.008)
    box(name + "_scr", (0.56, 0.01, 0.36), material=mat("PC_scr", "#1E90FF", 0.2, emit="#4FB3FF", strength=1.6), parent=g,
        loc=(0, -0.027, 0.42))
    for i, (h, c) in enumerate([(0.12, "#FFE135"), (0.2, "#FF5CA8"), (0.28, "#2ECC71")]):
        box(name + f"_bar{i}", (0.07, 0.008, h), material=mat(f"PC_bar{i}", c, 0.4, emit=c, strength=1.2), parent=g,
            loc=(-0.12 + i * 0.12, -0.035, 0.28 + h / 2))
    cyl(name + "_neck", 0.03, 0.18, material=blk, parent=g, loc=(0, 0.02, 0.12))
    box(name + "_foot", (0.25, 0.18, 0.02), material=blk, parent=g, loc=(0, 0.02, 0.02))
    box(name + "_kb", (0.5, 0.17, 0.025), material=blk, parent=g, loc=(0, -0.28, 0.015), bevel=0.008, outline=0.005)
    return g


def make_student_desk(loc, rot_z=0.0, name="SDesk"):
    g = empty(name, loc, rot=(0, 0, rot_z))
    wood = mat("D_wood", "#B07945", 0.6)
    metal = mat("lampPole", "#2E3440", 0.4, metal=0.6)
    box(name + "_top", (0.9, 0.6, 0.05), material=wood, parent=g, loc=(0, 0, 0.72), bevel=0.015, outline=0.008)
    for sx in (-0.4, 0.4):
        for sy in (-0.25, 0.25):
            cyl(name + f"_leg{sx}{sy}", 0.025, 0.7, material=metal, parent=g, loc=(sx, sy, 0.35))
    box(name + "_seat", (0.45, 0.42, 0.04), material=mat("SD_chair", "#3A86FF", 0.5), parent=g, loc=(0, 0.6, 0.45), bevel=0.015,
        outline=0.008)
    box(name + "_back", (0.45, 0.04, 0.4), material=mat("SD_chair", "#3A86FF"), parent=g, loc=(0, 0.82, 0.68), bevel=0.015, outline=0.008)
    for sx in (-0.18, 0.18):
        for sy in (0.42, 0.78):
            cyl(name + f"_cleg{sx}{sy}", 0.02, 0.44, material=metal, parent=g, loc=(sx, sy, 0.22))
    return g


def make_mop(parent, loc, rot=(0, 0, 0)):
    g = empty("Mop", loc, parent, rot=rot)
    cyl("Mop_stick", 0.025, 1.5, material=mat("SG_wood", "#8B5A2B", 0.7), parent=g, loc=(0, 0, -0.55), outline=0.006)
    for i in range(10):
        a = i / 10 * math.tau
        sphere(f"Mop_f{i}", 0.06, material=mat("Mop_white", "#EDEDE6", 0.9), parent=g,
               loc=(0.08 * math.cos(a), 0.08 * math.sin(a), -1.32), scale=(0.6, 0.6, 1.6), outline=0.005)
    return g


def make_pot(loc, parent=None, name="Pot"):
    g = empty(name, loc, parent)
    steel = mat("OV_steel", "#C8CDD3", 0.25, metal=0.85)
    cyl(name + "_body", 0.3, 0.4, material=steel, parent=g, loc=(0, 0, 0.2), outline=0.01)
    cyl(name + "_soup", 0.28, 0.02, material=mat("Pot_soup", "#E8A33D", 0.3), parent=g, loc=(0, 0, 0.38))
    for i, (x, z, r) in enumerate([(0.0, 0.6, 0.1), (0.08, 0.78, 0.08), (-0.05, 0.92, 0.06)]):
        sphere(name + f"_steam{i}", r, material=mat("Pot_steam", "#FFFFFF", 0.6, emit="#FFFFFF", strength=0.4), parent=g, loc=(x, 0, z),
               seg=16, rings=8)
    return g


# ---------------------------------------------------------------- sets
def build_school_exterior(path=True):
    box("SC_grass", (60, 60, 0.1), material=mat("F_grass", "#79C267", 0.9), loc=(0, 20, -0.05))
    if path:
        box("SC_path", (2.2, 12, 0.02), material=mat("G_side", "#D8D4CC", 0.85), loc=(0, 0, 0.01))
    box("SC_road", (60, 4, 0.03), material=mat("G_roadM", "#4A4E57", 0.9), loc=(0, -4.6, 0.015))
    brick = mat("FA_brick", "#B5533C", 0.85)
    box("SC_bld", (13, 3.2, 5.6), material=brick, loc=(0, 7.1, 2.8), bevel=0.05)
    box("SC_roof", (13.4, 3.5, 0.3), material=mat("C_trim", "#5C3A21", 0.5), loc=(0, 7.1, 5.75), bevel=0.04)
    box("SC_door", (1.8, 0.12, 2.4), material=mat("C_trim", "#5C3A21"), loc=(0, 5.45, 1.2), bevel=0.03)
    box("SC_doorWin", (1.2, 0.05, 0.6), material=mat("C_window", "#FFE6A8", 0.3, emit="#FFD98A", strength=2.2), loc=(0, 5.38, 1.8))
    win = mat("B_win", "#FFF1C1", 0.3, emit="#FFE29A", strength=1.2)
    for r in range(2):
        for c in range(8):
            x = -5.6 + c * 1.6
            if abs(x) < 1.3:
                continue
            box(f"SC_w{r}_{c}", (1.0, 0.06, 1.1), material=win, loc=(x, 5.47, 1.6 + r * 2.1))
    box("SC_signB", (5.0, 0.12, 0.7), material=mat("SC_signM", "#FFFFFF", 0.5), loc=(0, 5.4, 3.0), bevel=0.04, outline=0.012)
    text("SC_signT", "LITTLE TOWN SCHOOL", 0.38, mat("C_trim", "#5C3A21"), loc=(0, 5.32, 2.98), extrude=0.01, bevel=0)
    for i in range(3):
        box(f"SC_step{i}", (3.0, 0.4, 0.15), material=mat("G_curbM", "#BDB7AD", 0.8), loc=(0, 5.2 - i * 0.4, 0.075 + (2 - i) * 0.15),
            bevel=0.02)
    cyl("SC_pole", 0.05, 6.5, material=mat("lampPole", "#2E3440", 0.4, metal=0.6), loc=(-4.5, 4.2, 3.25))
    box("SC_flag", (1.2, 0.03, 0.75), material=mat("SC_flagM", "#E63946", 0.6), loc=(-3.88, 4.2, 6.0))
    setup_world()
    sun(3.2, rot=(55, 0, -30))


def build_cafeteria():
    tile = mat("CF_tile", "#F3EBD8", 0.5)
    nt = tile.node_tree
    ch = nt.nodes.new("ShaderNodeTexChecker")
    ch.inputs["Color1"].default_value = (*hexc("#F7F0DE"), 1)
    ch.inputs["Color2"].default_value = (*hexc("#E9DFC6"), 1)
    ch.inputs["Scale"].default_value = 10
    nt.links.new(ch.outputs["Color"], nt.nodes.get("Principled BSDF").inputs["Base Color"])
    box("CF_wall", (14, 0.2, 6), material=tile, loc=(0, 2.4, 3))
    fl = mat("K_floor", "#FFFFFF", 0.5)
    nt = fl.node_tree
    ch = nt.nodes.new("ShaderNodeTexChecker")
    ch.inputs["Color1"].default_value = (*hexc("#F2F2F2"), 1)
    ch.inputs["Color2"].default_value = (*hexc("#3A86FF"), 1)
    ch.inputs["Scale"].default_value = 6.0
    nt.links.new(ch.outputs["Color"], nt.nodes.get("Principled BSDF").inputs["Base Color"])
    box("CF_floor", (14, 10, 0.1), material=fl, loc=(0, -1, -0.05))
    steel = mat("OV_steel", "#C8CDD3", 0.25, metal=0.85)
    box("CF_counter", (4.2, 0.8, 0.95), material=steel, loc=(-0.6, 0.45, 0.475), bevel=0.03, outline=0.012)
    box("CF_glass", (4.0, 0.04, 0.35), material=glass_mat(), loc=(-0.6, 0.05, 1.18))
    for i, c in enumerate(["#E8A33D", "#7BC96F", "#F2E6C9", "#D7263D"]):
        box(f"CF_pan{i}", (0.7, 0.45, 0.06), material=mat(f"CF_food{i}", c, 0.5), loc=(-2.0 + i * 0.85, 0.45, 0.97), bevel=0.01)
    box("CF_sign", (2.4, 0.08, 0.6), material=mat("C_chalk", "#1F3A2E", 0.9), loc=(-0.6, 2.28, 2.9), bevel=0.03, outline=0.01)
    text("CF_signT", "TODAY: PIZZA!", 0.26, mat("BD_chalk", "#F5F5F0", 0.9, emit="#FFFFFF", strength=0.35), loc=(-0.6, 2.22, 2.88),
         extrude=0.003, bevel=0)
    make_oven((2.6, 1.85, 0), name="CafOven")
    setup_world(top="#FFF0D6", bottom="#FFE1B0", light="#FFF4E0", light_strength=0.9)
    area("CF_ceil", (0, -0.5, 4.5), (0, 0.5, 0.8), energy=700, size=5, color="#FFF6E8")


def build_classroom4(title="FACTORS OF PRODUCTION"):
    board = build_classroom([(title, 0.3, 0.82, "y")])
    board.location = (0, 1.05, 3.0)
    box("CL_backwall", (14, 0.2, 7), material=mat("CL_wallM", "#F3E3C3", 0.85), loc=(0, -6.5, 3.5))
    return board
