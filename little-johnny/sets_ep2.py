"""Ep. 2 (Scarcity): Bob the dog, dog breeds, the Stenley cup, and new sets."""
import math, random
from sets import *

R = math.radians

# ---------------------------------------------------------------- dogs
BREEDS = {
    "bob":       dict(fur="#F7F3EA", patch="#8B5A2B", snout="#FFFFFF", ears="floppy", ear_col="#8B5A2B", eye_patch=True),
    "chihuahua": dict(fur="#D9A066", patch="#C08040", snout="#F2D1A8", ears="pointy", s=0.62),
    "pug":       dict(fur="#D8B98A", patch="#2B2220", snout="#2B2220", ears="floppy", ear_col="#2B2220", shades=True, s=0.85),
    "fluffy":    dict(fur="#FFFFFF", patch="#FFFFFF", snout="#FFFFFF", ears="floppy", fluffy=True, bow="#FF5CA8", s=0.9),
    "husky":     dict(fur="#8E99A6", patch="#F2F2F2", snout="#F4F4F4", ears="pointy", s=1.05),
    "dalmatian": dict(fur="#FFFFFF", patch="#151515", snout="#FFFFFF", ears="floppy", ear_col="#151515", spots=True),
    "golden":    dict(fur="#E2A84B", patch="#C98A32", snout="#F1C77A", ears="floppy", ear_col="#C98A32", s=1.15),
    "black":     dict(fur="#2F2A2A", patch="#2F2A2A", snout="#4A4040", ears="pointy", s=0.95),
}


def dog_head(pre, parent, loc, fur, snout, patch, ears="floppy", ear_col=None, eye_patch=False, shades=False,
             bow=None, fluffy=False, ol=0.01):
    furm = mat(f"D_fur_{fur}", fur, 0.75)
    snm = mat(f"D_fur_{snout}", snout, 0.75)
    pm = mat(f"D_fur_{patch}", patch, 0.75)
    earm = mat(f"D_fur_{ear_col or fur}", ear_col or fur, 0.75)
    black = mat("J_black", "#0E0B12", 0.1, coat=0.8)
    white = mat("J_white", "#FFFFFF", 0.15, coat=0.6)
    head = empty(pre + "head", loc, parent)
    sphere(pre + "skull", 0.3, material=furm, parent=head, scale=(1, 0.95, 0.92), outline=ol, seg=48, rings=24)
    sphere(pre + "snout", 0.14, material=snm, parent=head, loc=(0, -0.25, -0.08), scale=(1.15, 0.9, 0.78), outline=ol)
    sphere(pre + "nose", 0.055, material=black, parent=head, loc=(0, -0.375, -0.03), scale=(1.25, 0.8, 0.9))
    mouths = {}
    pts = []
    for k in range(-4, 5):
        x = k * 0.02
        z = -0.135 + 0.025 * (abs(k) / 4) ** 2 - (0.012 if abs(k) < 2 else 0)
        rr = 1 - (x / 0.161) ** 2 - ((z + 0.08) / 0.109) ** 2
        y = -0.25 - 0.126 * math.sqrt(max(0.0, rr)) - 0.006
        pts.append((x, y, z))
    sm = tube(pre + "smile", pts, 0.011, black, parent=head)
    tongue = sphere(pre + "tongue", 0.06, material=mat("J_tongue", "#FF6F7D", 0.4), parent=sm, loc=(0.02, -0.355, -0.18),
                    scale=(0.75, 0.35, 1.0), outline=0.006)
    mouths["smile"] = sm
    oh = empty(pre + "mouth_oh", (0, -0.335, -0.16), head)
    sphere(pre + "ohM", 0.05, material=mat("J_mouth", "#5A1020", 0.4), parent=oh, scale=(0.9, 0.4, 1.2), outline=0.006)
    mouths["oh"] = oh
    eyes, lids, arcs = {}, [], []
    for sx, side in ((-1, "L"), (1, "R")):
        e = empty(pre + f"eye_{side}", (0.115 * sx, -0.235, 0.06), head)
        sphere(pre + f"eyeW_{side}", 0.095, material=white, parent=e, scale=(0.95, 0.7, 1.1), outline=0.007)
        pup = empty(pre + f"pupil_{side}", (0, -0.05, 0), e)
        sphere(pre + f"pupilB_{side}", 0.055, material=black, parent=pup, loc=(0, -0.012, 0), scale=(1, 0.5, 1.1))
        sphere(pre + f"hl_{side}", 0.018, material=mat("J_hl", "#FFFFFF", 0.1, emit="#FFFFFF", strength=2), parent=pup,
               loc=(0.02, -0.04, 0.025))
        lid = hemisphere(pre + f"lid_{side}", 0.1, material=furm, parent=e, scale=(0.97, 0.75, 1.12), rot=(R(-12), 0, 0))
        lids.append(lid)
        arc = tube(pre + f"arc_{side}", [(x / 50, -0.072, 0.045 * (1 - (x / 4) ** 2) - 0.015) for x in range(-4, 5)], 0.012,
                   black, parent=e)
        arcs.append(arc)
        eyes[side] = (e, pup)
        sphere(pre + f"brow_{side}", 0.035, material=pm if patch != fur else mat("D_browDark", "#5A3A1E", 0.7), parent=head,
               loc=(0.11 * sx, -0.255, 0.2), scale=(1.3, 0.5, 0.6))
    if eye_patch:
        d = Vector((0.115, -0.235, 0.06)).normalized()
        sphere(pre + "eyepatch", 0.13, material=pm, parent=head, loc=tuple(d * 0.205), scale=(1, 0.8, 1))
    if ears == "floppy":
        for sx in (-1, 1):
            ep = empty(pre + f"ear{sx}", (0.24 * sx, 0.02, 0.16), head, rot=(0, R(22 * sx), 0))
            sphere(pre + f"earM{sx}", 0.16, material=earm, parent=ep, loc=(0.03 * sx, 0, -0.14), scale=(0.35, 0.58, 1.0), outline=ol)
    else:
        for sx in (-1, 1):
            ep = empty(pre + f"ear{sx}", (0.16 * sx, 0.02, 0.22), head, rot=(0, R(-24 * sx), 0))
            cyl(pre + f"earM{sx}", 0.1, 0.26, r2=0.005, seg=16, material=earm, parent=ep, loc=(0, 0, 0.12), scale=(1, 0.45, 1), outline=ol)
            cyl(pre + f"earIn{sx}", 0.06, 0.17, r2=0.004, seg=12, material=mat("D_inner", "#F4A6B5", 0.6), parent=ep,
                loc=(0, -0.035, 0.1), scale=(1, 0.3, 1))
    if shades:
        sh = mat("D_shades", "#111111", 0.1, coat=1.0)
        for sx in (-1, 1):
            box(pre + f"shade{sx}", (0.17, 0.03, 0.11), material=sh, parent=head, loc=(0.115 * sx, -0.33, 0.07), bevel=0.02, outline=0.006)
        box(pre + "shadeBr", (0.08, 0.02, 0.02), material=sh, parent=head, loc=(0, -0.34, 0.09))
    if bow:
        bm = mat(f"D_bow_{bow}", bow, 0.4)
        for sx in (-1, 1):
            sphere(pre + f"bow{sx}", 0.07, material=bm, parent=head, loc=(0.08 * sx, 0.0, 0.3), scale=(1.2, 0.5, 0.8), outline=0.006)
        sphere(pre + "bowC", 0.035, material=bm, parent=head, loc=(0, 0, 0.3), outline=0.006)
    if fluffy:
        for i, (x, y, z) in enumerate([(0, 0.05, 0.27), (-0.15, 0.05, 0.24), (0.15, 0.05, 0.24)]):
            sphere(pre + f"poof{i}", 0.13, material=furm, parent=head, loc=(x, y, z), outline=ol, seg=24, rings=12)
    for o in lids + arcs:
        for t in [o] + list(o.children_recursive):
            t.hide_render = t.hide_viewport = True
    return dict(head=head, eyes=eyes, mouths=mouths, lids=lids, arcs=arcs, tongue=tongue)


def make_dog(name="Bob", loc=(0, 0, 0), rot_z=0.0, breed="bob", ol=0.01, collar="#E63946", tag="B", **over):
    b = dict(BREEDS[breed])
    b.update(over)
    s = b.pop("s", 1.0)
    fur, patch = b["fur"], b["patch"]
    pre = name + "_"
    furm = mat(f"D_fur_{fur}", fur, 0.75)
    pm = mat(f"D_fur_{patch}", patch, 0.75)
    root = empty(name, loc, rot=(0, 0, rot_z))
    root.scale = (s,) * 3
    body = empty(pre + "body", (0, 0, 0), root)
    sphere(pre + "torso", 0.3, material=furm, parent=body, loc=(0, 0.12, 0.42), scale=(0.82, 1.15, 0.78), outline=ol)
    if b.get("eye_patch"):
        sphere(pre + "backspot", 0.17, material=pm, parent=body, loc=(0.09, 0.22, 0.57), scale=(1, 1.2, 0.5))
    if b.get("spots"):
        rnd = random.Random(len(name))
        for i in range(9):
            a, h = rnd.uniform(0, math.tau), rnd.uniform(-0.6, 0.9)
            p = Vector((0.246 * math.cos(a) * math.sqrt(1 - h * h * 0.3), 0.12 + 0.3 * h, 0.42 + 0.2 * math.sin(a)))
            sphere(pre + f"spot{i}", 0.05, material=pm, parent=body, loc=tuple(p), scale=(1, 1, 0.5))
    if b.get("fluffy"):
        for i, (x, y, z) in enumerate([(0.2, 0.0, 0.5), (-0.2, 0.0, 0.5), (0.18, 0.3, 0.48), (-0.18, 0.3, 0.48), (0, 0.35, 0.6)]):
            sphere(pre + f"bfluff{i}", 0.14, material=furm, parent=body, loc=(x, y, z), outline=ol, seg=24, rings=12)
    legs = {}
    for key, (x, y) in {"FL": (-0.13, -0.1), "FR": (0.13, -0.1), "BL": (-0.13, 0.33), "BR": (0.13, 0.33)}.items():
        lp = empty(pre + "leg" + key, (x, y, 0.3), body)
        cyl(pre + "legm" + key, 0.065, 0.24, material=furm, parent=lp, loc=(0, 0, -0.12), outline=ol)
        sphere(pre + "paw" + key, 0.08, material=furm, parent=lp, loc=(0, -0.02, -0.25), scale=(1, 1.2, 0.7), outline=ol)
        legs[key] = lp
    tailp = empty(pre + "tailp", (0, 0.44, 0.5), body, rot=(R(-40), 0, 0))
    cyl(pre + "tail", 0.05, 0.3, r2=0.025, material=pm if b.get("eye_patch") else furm, parent=tailp, loc=(0, 0, 0.14), outline=ol)
    neck = empty(pre + "neck", (0, -0.2, 0.62), body)
    H = dog_head(pre, neck, (0, -0.05, 0.18), fur, b["snout"], patch, b["ears"], b.get("ear_col"), b.get("eye_patch", False),
                 b.get("shades", False), b.get("bow"), b.get("fluffy", False), ol)
    if collar:
        cm = mat(f"D_collar_{collar}", collar, 0.4)
        pts = [(0.19 * math.cos(a / 20 * math.tau), -0.19 + 0.1 * math.sin(a / 20 * math.tau), 0.6 + 0.11 * math.sin(a / 20 * math.tau))
               for a in range(21)]
        tube(pre + "collar", pts, 0.028, cm, parent=body)
        if tag:
            tg = empty(pre + "tagP", (0, -0.31, 0.46), body)
            cyl(pre + "tag", 0.055, 0.018, material=mat("S_gold", "#E8B64C", 0.25, metal=1.0), parent=tg, rot=(R(90), 0, 0), outline=0.005)
            text(pre + "tagT", tag, 0.06, mat("C_trim", "#5C3A21", 0.5), parent=tg, loc=(0, -0.012, -0.002), extrude=0.003, bevel=0)
    D = dict(root=root, body=body, neck=neck, legs=legs, tail=tailp, name=name, **H)
    return D


def dog_eyes(D, mode="open"):
    """open | bored (half lids) | closed (happy arcs)"""
    for side, (e, pup) in D["eyes"].items():
        for c in e.children:
            n = c.name
            if "_arc_" in n:
                hide = mode != "closed"
            elif "_lid_" in n:
                hide = mode != "bored"
            else:
                hide = mode == "closed"
            for t in [c] + list(c.children_recursive):
                t.hide_render = t.hide_viewport = hide


def dog_walk(D, phase, amp=1.0):
    a = math.sin(phase * math.tau)
    D["legs"]["FL"].rotation_euler.x = R(25 * amp) * a
    D["legs"]["BR"].rotation_euler.x = R(25 * amp) * a
    D["legs"]["FR"].rotation_euler.x = -R(25 * amp) * a
    D["legs"]["BL"].rotation_euler.x = -R(25 * amp) * a
    D["body"].location.z = 0.035 * amp * abs(math.cos(phase * math.tau))
    D["head"].rotation_euler.x = R(4 * amp) * math.cos(phase * math.tau * 2)


def wag(D, t, speed=3.0, amp=35):
    D["tail"].rotation_euler.y = R(amp) * math.sin(t * math.tau * speed)


def dog_lie(D):
    D["body"].location.z = -0.2
    for k in ("FL", "FR"):
        D["legs"][k].rotation_euler.x = R(-80)
    for k in ("BL", "BR"):
        D["legs"][k].rotation_euler.x = R(80)


# ---------------------------------------------------------------- Stenley cup
CUP_COLS = ["#F7A8C4", "#9EE6CF", "#C9B6F2", "#9CCBFF", "#FFD38A", "#FF8A8A"]


def make_stenley(loc=(0, 0, 0), s=1.0, color="#F7A8C4", parent=None, rot_z=0.0, price=None, name="Stenley", ol=0.008):
    root = empty(name, loc, parent, rot=(0, 0, rot_z))
    root.scale = (s,) * 3
    body = mat(f"ST_{color}", color, 0.32, coat=0.6)
    dark = mat(f"ST_d_{color}", color, 0.5)
    lid = mat("ST_lid", "#F4EFE6", 0.3, coat=0.4)
    cyl(name + "_base", 0.108, 0.12, r2=0.112, material=dark, parent=root, loc=(0, 0, 0.06), outline=ol)
    cyl(name + "_body", 0.12, 0.42, r2=0.16, material=body, parent=root, loc=(0, 0, 0.33), outline=ol)
    cyl(name + "_lid", 0.168, 0.07, r2=0.15, material=lid, parent=root, loc=(0, 0, 0.575), outline=ol)
    tube(name + "_straw", [(0.035, 0.0, 0.58), (0.04, 0.0, 0.76), (0.09, 0.0, 0.86)], 0.022, dark, parent=root)
    tube(name + "_handle", [(0.14, 0, 0.5), (0.25, 0, 0.49), (0.27, 0, 0.36), (0.25, 0, 0.23), (0.125, 0, 0.21)], 0.026, body, parent=root)
    text(name + "_logo", "STENLEY", 0.052, mat("ST_logo", "#FFFFFF", 0.4), font=FONT_BLACK, parent=root, loc=(0, -0.142, 0.3),
         extrude=0.004, bevel=0)
    if price:
        tg = empty(name + "_tagP", (0.27, -0.05, 0.36), root, rot=(0, 0, R(-20)))
        box(name + "_tag", (0.16, 0.01, 0.1), material=mat("ST_tag", "#FFFFFF", 0.6), parent=tg, loc=(0.06, 0, -0.08), bevel=0.01, outline=0.004)
        text(name + "_tagT", price, 0.05, mat("ST_tagT", "#D7263D", 0.5), font=FONT_BLACK, parent=tg, loc=(0.06, -0.008, -0.08),
             extrude=0.002, bevel=0)
    return root


def dog_with_cup(name, breed, loc, rot_z=0.0, cup=None, cup_scale=None, eyes="closed", **over):
    D = make_dog(name, loc, rot_z, breed, tag=None, **over)
    s = D["root"].scale[0]
    cs = cup_scale if cup_scale else 0.78 * s
    if cup:
        make_stenley((-0.07 * cs / s, -0.6 - 0.02 * cs / s, 0.0), s=cs / s, color=cup, parent=D["root"], name=name + "_cup")
    dog_eyes(D, eyes)
    return D


# ---------------------------------------------------------------- props
def make_toys(loc=(0, 0, 0)):
    g = empty("Toys", loc)
    white = mat("TY_bone", "#F5F0E6", 0.6)
    for i, (x, y, z, rz) in enumerate([(-0.5, -0.2, 0.08, 20), (0.45, 0.1, 0.22, -40)]):
        b = empty(f"Bone{i}", (x, y, z), g, rot=(0, R(90), R(rz)))
        cyl(f"BoneShaft{i}", 0.05, 0.4, material=white, parent=b, outline=0.008)
        for sz in (-0.2, 0.2):
            for sx in (-0.05, 0.05):
                sphere(f"BoneKnob{i}{sz}{sx}", 0.065, material=white, parent=b, loc=(sx, 0, sz), outline=0.008)
    sphere("Ball", 0.13, material=mat("TY_ball", "#D4E84A", 0.8), parent=g, loc=(0.6, -0.45, 0.13), outline=0.008)
    ch = empty("Chicken", (-0.15, -0.55, 0.12), g, rot=(0, 0, R(30)))
    sphere("ChBody", 0.14, material=mat("TY_chick", "#FFD93D", 0.4), parent=ch, scale=(1, 1.3, 0.8), outline=0.008)
    sphere("ChHead", 0.08, material=mat("TY_chick", "#FFD93D"), parent=ch, loc=(0, -0.17, 0.1), outline=0.008)
    sphere("ChComb", 0.04, material=mat("S_cherryM", "#D7263D", 0.15, coat=1.0), parent=ch, loc=(0, -0.17, 0.19), scale=(0.5, 1.2, 1))
    cyl("ChBeak", 0.03, 0.07, r2=0.0, material=mat("TY_beak", "#FF8C1A", 0.4), parent=ch, loc=(0, -0.26, 0.1), rot=(R(90), 0, 0))
    cyl("Frisbee", 0.24, 0.03, material=mat("TY_fris", "#3A86FF", 0.4), parent=g, loc=(0.1, 0.35, 0.05), rot=(R(8), 0, 0), outline=0.008)
    tube("Rope", [(-0.6, 0.3, 0.06), (-0.4, 0.45, 0.08), (-0.2, 0.35, 0.06), (0.0, 0.5, 0.08)], 0.04, mat("TY_rope", "#E05A5A", 0.8), parent=g)
    for i, (x, y) in enumerate([(-0.2, 0.0), (0.2, -0.1), (0.0, 0.2)]):
        sphere(f"Pile{i}", 0.3, material=mat("TY_pillow", "#8E7CC3", 0.9), parent=g, loc=(x, y + 0.1, -0.12), scale=(1.4, 1.2, 0.5))
    return g


def thought_bubble(loc, s=1.0, inner=None):
    g = empty("Thought", loc)
    g.scale = (s,) * 3
    cl = mat("TB_cloud", "#FFFFFF", 0.6, emit="#FFFFFF", strength=0.4)
    for i, (x, z, r) in enumerate([(-0.55, -0.85, 0.06), (-0.4, -0.65, 0.09), (-0.22, -0.45, 0.12)]):
        sphere(f"TBs{i}", r, material=cl, parent=g, loc=(x, 0, z), outline=0.008)
    for i, (x, z, r) in enumerate([(0, 0, 0.42), (-0.38, -0.05, 0.3), (0.38, -0.05, 0.3), (-0.2, 0.25, 0.3), (0.22, 0.27, 0.32),
                                   (0, -0.22, 0.3)]):
        sphere(f"TBc{i}", r, material=cl, parent=g, loc=(x, 0.1, z), scale=(1, 0.35, 1), outline=0.012)
    return g


def make_receipt(parent, loc, rot=(0, 0, 0), length=1.3, glow=False):
    g = empty("Receipt", loc, parent, rot=rot)
    m = mat("RC_paper", "#FFFFFF", 0.7, emit="#FFFFFF" if glow else None, strength=1.6 if glow else 0)
    box("RC_strip", (0.24, 0.006, length), material=m, parent=g, loc=(0, 0, -length / 2))
    ink = mat("RC_ink", "#222222", 0.6)
    lines = ["STENLEY", "DOG ED.", "", "$500.00", "", "THANK", "YOU!"]
    for i, l in enumerate(lines):
        if l:
            text(f"RC_t{i}", l, 0.045 if "$" not in l else 0.06, ink if "$" not in l else mat("RC_red", "#D7263D", 0.5),
                 font=FONT_BLACK, parent=g, loc=(0, -0.006, -0.12 - i * 0.12), extrude=0.001, bevel=0)
    return g


def make_card(parent, loc, rot=(0, 0, 0)):
    g = empty("Card", loc, parent, rot=rot)
    box("Card_body", (0.34, 0.012, 0.21), material=mat("S_gold", "#E8B64C", 0.25, metal=1.0), parent=g, bevel=0.012, outline=0.006)
    box("Card_chip", (0.06, 0.004, 0.045), material=mat("Card_chipM", "#B0B7C3", 0.2, metal=1.0), parent=g, loc=(-0.1, -0.008, 0.02))
    text("Card_t", "MOM", 0.06, mat("C_trim", "#5C3A21"), font=FONT_BLACK, parent=g, loc=(0.06, -0.008, -0.06), extrude=0.002, bevel=0)
    return g


# ---------------------------------------------------------------- sets
def build_town(store=False, dawn=False):
    make_street(extent=70)
    make_town_bg(((-9.0, 4.4, 5.5, 1.0), (-4.6, 4.0, 6.5, 1.0), (-0.2, 4.4, 5.0, 1.0), (4.4, 4.0, 6.0, 1.0),
                  (14.8, 4.4, 5.2, 1.0), (19.2, 4.0, 6.4, 1.0), (-13.4, 4.2, 6.0, 1.0)))
    if store:
        cafe, sign = make_cafe((STREET_CAFE_X, 1.0, 0), sign_text="STENLEY", wall_col="#BFD7FF", neon_col="#5CE1FF",
                               aframe_text="RESTOCK\nTODAY!!\n\nLIMIT 1\nPER DOG", sign_size=0.78)
        sign.location.x = -0.4
        make_stenley((STREET_CAFE_X + 2.3, 1.3, 3.95), s=3.2, color="#F7A8C4")
    else:
        cafe, sign = make_cafe((STREET_CAFE_X, 1.0, 0))
        sign.location.x = -0.4
        make_milkshake((STREET_CAFE_X + 2.35, 1.25, 3.95), scale=1.5)
    for i, x in enumerate([-6.8, -10.5, 17.0]):
        make_tree(f"Tree{i}", (x, -2.2, 0), 1.0)
    if not store:
        for i, x in enumerate([-2.6, 6.2, 13.0]):
            make_lamp(f"Lamp{i}", (x, -2.6, 0))
    if dawn:
        setup_world(top="#4F6BD8", bottom="#FFB088", light="#FFD9C2", light_strength=0.6)
        sun(2.6, rot=(78, 0, -60), color="#FFC48A")
    else:
        setup_world()
        sun(3.2, rot=(55, 0, -30))


def build_park():
    box("P_grass", (60, 60, 0.1), material=mat("F_grass", "#79C267", 0.9), loc=(0, 20, -0.05))
    wood = mat("SG_wood", "#8B5A2B", 0.7)
    for i in range(-12, 13):
        cyl(f"P_post{i}", 0.06, 1.1, material=wood, loc=(i * 0.9, 5.0, 0.55), outline=0.01)
    for z in (0.45, 0.9):
        box(f"P_rail{z}", (22, 0.06, 0.08), material=wood, loc=(0, 5.0, z), outline=0.01)
    for i, (x, y, s) in enumerate([(-6, 8, 1.3), (-2.5, 9.5, 1.5), (2, 8.5, 1.2), (6, 9, 1.4), (9, 11, 1.6), (-9, 11, 1.5)]):
        make_tree(f"PTree{i}", (x, y, 0), s)
    bush = mat("F_bush", "#5DAA4F", 0.8)
    for i, (x, y) in enumerate([(-4.5, 4.4), (3.5, 4.5), (5.5, 4.2)]):
        sphere(f"P_bush{i}", 0.55, material=bush, loc=(x, y, 0.25), scale=(1.4, 1, 0.8), outline=0.012, seg=24, rings=12)
    sg = empty("P_sign", (-2.2, 4.6, 0))
    cyl("P_signPostL", 0.05, 1.6, material=wood, parent=sg, loc=(-0.6, 0, 0.8))
    cyl("P_signPostR", 0.05, 1.6, material=wood, parent=sg, loc=(0.6, 0, 0.8))
    box("P_signB", (1.6, 0.08, 0.5), material=mat("P_signM", "#FFD166", 0.5), parent=sg, loc=(0, 0, 1.45), bevel=0.03, outline=0.01)
    text("P_signT", "DOG PARK", 0.22, mat("C_trim", "#5C3A21"), parent=sg, loc=(0, -0.05, 1.44), extrude=0.01, bevel=0)
    setup_world(top="#3DA5FF", bottom="#FFE2C4")
    sun(3.0, rot=(50, 0, -25))


def build_store_interior():
    box("SI_wall", (14, 0.2, 6), material=mat("SI_wallM", "#DDF3EC", 0.85), loc=(0, 2.3, 3))
    fl = mat("SI_floor", "#FFFFFF", 0.4)
    nt = fl.node_tree
    ch = nt.nodes.new("ShaderNodeTexChecker")
    ch.inputs["Color1"].default_value = (*hexc("#F2F2F2"), 1)
    ch.inputs["Color2"].default_value = (*hexc("#C9D6DF"), 1)
    ch.inputs["Scale"].default_value = 8
    nt.links.new(ch.outputs["Color"], nt.nodes.get("Principled BSDF").inputs["Base Color"])
    box("SI_floor", (14, 10, 0.1), material=fl, loc=(0, -1, -0.05))
    shelf = mat("SI_shelf", "#FFFFFF", 0.4)
    rnd = random.Random(4)
    for z in (0.45, 1.1, 1.75, 2.4):
        box(f"SI_board{z}", (6.0, 0.6, 0.05), material=shelf, loc=(0, 1.9, z), bevel=0.01, outline=0.008)
    for x in (-3.0, -1.0, 1.0, 3.0):
        box(f"SI_side{x}", (0.06, 0.6, 2.4), material=shelf, loc=(x, 1.9, 1.2), outline=0.008)
    cols = ["#FF6B6B", "#4ECDC4", "#FFD93D", "#6C5CE7", "#FF9F43", "#54A0FF", "#1DD1A1"]
    for z in (0.47, 1.12, 1.77):
        for sec in (-2.0, 2.0):
            x = sec - 0.85
            while x < sec + 0.8:
                w = rnd.uniform(0.18, 0.32)
                h = rnd.uniform(0.25, 0.5)
                box(f"SI_prod{z}{x:.2f}", (w, 0.35, h), material=mat(f"SI_p{cols[int(x*7) % 7]}", cols[int(x * 7) % 7], 0.5),
                    loc=(x + w / 2, 1.85, z + h / 2 + 0.025), bevel=0.01, outline=0.006)
                x += w + 0.04
        # price label strip on the empty middle section
        box(f"SI_label{z}", (0.5, 0.01, 0.08), material=mat("ST_tag", "#FFFFFF", 0.6), loc=(0, 1.59, z - 0.02))
        text(f"SI_labelT{z}", "STENLEY $45", 0.04, mat("ST_tagT", "#D7263D", 0.5), font=FONT_BLACK, loc=(0, 1.584, z - 0.025),
             extrude=0.001, bevel=0)
    sg = empty("SI_sign", (0, 1.7, 3.0))
    box("SI_signB", (2.6, 0.08, 0.8), material=mat("SI_red", "#E63946", 0.4, emit="#E63946", strength=0.6), parent=sg, bevel=0.04, outline=0.012)
    text("SI_signT", "SOLD OUT", 0.42, mat("J_white", "#FFFFFF"), parent=sg, loc=(0, -0.06, -0.01), extrude=0.02, bevel=0.004)
    for sx in (-1, 1):
        cyl(f"SI_wire{sx}", 0.008, 1.2, material=mat("lampPole", "#2E3440", 0.4, metal=0.6), parent=sg, loc=(1.1 * sx, 0, 1.0))
    tw = sphere("Tumbleweed", 0.32, material=mat("TW_m", "#B08850", 0.9), loc=(0.15, 0.3, 0.32), seg=14, rings=8)
    wf = tw.modifiers.new("wire", "WIREFRAME")
    wf.thickness = 0.03
    setup_world(top="#F2FBFF", bottom="#E6F4F1", light="#FFFFFF", light_strength=0.9)
    for x in (-2, 2):
        area(f"SI_ceil{x}", (x, 0, 4.5), (x, 0.5, 0), energy=500, size=3, color="#F4FBFF")
    return tw


def build_factory():
    box("FA_ground", (60, 60, 0.1), material=mat("FA_concrete", "#B7B2AA", 0.9), loc=(0, 20, -0.05))
    brick = mat("FA_brick", "#B5533C", 0.85)
    box("FA_bld", (6, 4, 4.5), material=brick, loc=(0, 9, 2.25), bevel=0.05)
    for i in range(3):
        b = box(f"FA_saw{i}", (2.0, 4.0, 1.2), material=mat("FA_roof", "#5B5F66", 0.6), loc=(-2 + i * 2, 9, 4.9),
                rot=(0, R(30), 0), bevel=0.03)
    cyl("FA_chim", 0.4, 3.5, r2=0.35, material=brick, loc=(2.2, 9.5, 6.0), outline=0.012)
    smoke = mat("Smoke", "#5E5A5C", 0.9)
    for i, (x, z, r) in enumerate([(2.3, 8.0, 0.6), (2.8, 8.9, 0.8), (3.5, 9.8, 1.0)]):
        sphere(f"FA_smoke{i}", r, material=mat("FA_smokeL", "#D9D9D9", 0.9), loc=(x, 9.5, z), outline=0.015, seg=20, rings=10)
    box("FA_signB", (4.4, 0.1, 0.8), material=mat("FA_signM", "#2A2F38", 0.5), loc=(0, 6.9, 3.6), bevel=0.04)
    text("FA_signT", "STENLEY FACTORY", 0.36, mat("C_neonM_#5CE1FF", "#5CE1FF", 0.3, emit="#5CE1FF", strength=6),
         loc=(0, 6.82, 3.58), extrude=0.02, bevel=0.005)
    box("FA_door", (2.0, 0.1, 1.6), material=mat("FA_doorM", "#1A1A1A", 0.9), loc=(0, 6.95, 0.8))
    belt = mat("FA_belt", "#2E3138", 0.5)
    box("FA_belt", (1.3, 9.0, 0.12), material=belt, loc=(0, 2.4, 0.62), outline=0.01)
    for sx in (-1, 1):
        box(f"FA_rail{sx}", (0.08, 9.0, 0.16), material=mat("FA_railM", "#F2C94C", 0.4), loc=(0.69 * sx, 2.4, 0.66))
        for j in range(10):
            cyl(f"FA_leg{sx}{j}", 0.04, 0.6, material=mat("lampPole", "#2E3440"), loc=(0.6 * sx, -2 + j * 1.0, 0.3))
    setup_world(top="#9AD1FF", bottom="#FFE9D2")
    sun(3.0, rot=(55, 0, -35))


def build_alley():
    brick = mat("AL_brick", "#7A3E3A", 0.9)
    nt = brick.node_tree
    bt = nt.nodes.new("ShaderNodeTexBrick")
    bt.inputs["Color1"].default_value = (*hexc("#7A3E3A"), 1)
    bt.inputs["Color2"].default_value = (*hexc("#6A3431"), 1)
    bt.inputs["Mortar"].default_value = (*hexc("#3A2A2A"), 1)
    bt.inputs["Scale"].default_value = 3.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], bt.inputs["Vector"])
    nt.links.new(bt.outputs["Color"], nt.nodes.get("Principled BSDF").inputs["Base Color"])
    box("AL_wallL", (0.3, 14, 6), material=brick, loc=(-2.2, 4, 3))
    box("AL_wallR", (0.3, 14, 6), material=brick, loc=(2.2, 4, 3))
    box("AL_back", (5, 0.3, 6), material=brick, loc=(0, 8, 3))
    box("AL_ground", (6, 16, 0.1), material=mat("AL_asph", "#2B2B30", 0.8), loc=(0, 4, -0.05))
    box("AL_puddle", (1.2, 0.8, 0.005), material=mat("AL_puddleM", "#1A2030", 0.02, coat=1.0), loc=(0.7, -0.2, 0.003))
    box("AL_dump", (1.4, 0.9, 1.0), material=mat("AL_dumpM", "#2F6B4F", 0.5), loc=(-1.4, 3.0, 0.5), bevel=0.03, outline=0.012)
    box("AL_dumpLid", (1.45, 0.95, 0.08), material=mat("AL_dumpLidM", "#1F4A36", 0.5), loc=(-1.4, 3.0, 1.04), rot=(R(-12), 0, 0))
    for i, (x, y) in enumerate([(1.5, 2.6), (1.7, 3.3), (1.2, 3.1)]):
        sphere(f"AL_bag{i}", 0.35, material=mat("AL_bagM", "#1B1B1F", 0.3, coat=0.6), loc=(x, y, 0.3), scale=(1, 1, 0.85), outline=0.01)
    cyl("AL_lampArm", 0.03, 0.8, material=mat("lampPole", "#2E3440"), loc=(1.75, 1.0, 3.3), rot=(0, R(90), 0))
    sphere("AL_bulb", 0.14, material=mat("AL_bulbM", "#FFE7A8", 0.2, emit="#FFD27A", strength=12), loc=(1.4, 1.0, 3.2))
    setup_world(top="#1B1033", bottom="#2B1A40", light="#5A4A8A", light_strength=0.9)


def make_scalper(loc=(0, 0, 0), rot_z=0.0):
    root = empty("Scalper", loc, rot=(0, 0, rot_z))
    coat = mat("SC_coat", "#B08A5A", 0.7)
    lining = mat("SC_lining", "#7A1E2C", 0.6)
    for sx in (-1, 1):
        cyl(f"SC_leg{sx}", 0.08, 0.4, material=mat("D_fur_#8E99A6", "#8E99A6", 0.75), loc=(0.15 * sx, 0, 0.2), parent=root, outline=0.01)
    cyl("SC_coatBody", 0.42, 1.25, r2=0.32, material=coat, parent=root, loc=(0, 0.05, 0.95), outline=0.012)
    box("SC_inner", (0.6, 0.02, 1.15), material=lining, parent=root, loc=(0, -0.33, 0.95))
    for sx in (-1, 1):
        flap = empty(f"SC_flap{sx}", (0.3 * sx, -0.36, 0.95), root, rot=(0, 0, R(-62 * sx)))
        box(f"SC_flapOut{sx}", (0.55, 0.03, 1.25), material=coat, parent=flap, loc=(0.27 * sx, 0.0, 0), bevel=0.01, outline=0.01)
        box(f"SC_flapIn{sx}", (0.5, 0.01, 1.15), material=lining, parent=flap, loc=(0.27 * sx, -0.02, 0))
        for j, z in enumerate((0.3, -0.25)):
            make_stenley((0.27 * sx, -0.18, z - 0.28), s=0.85, color=CUP_COLS[(j * 2 + (sx > 0)) % 6], parent=flap,
                         price="$500", name=f"SC_cup{sx}{j}")
        arm = empty(f"SC_arm{sx}", (0.36 * sx, -0.05, 1.5), root, rot=(R(-35), R(-60 * sx), 0))
        cyl(f"SC_sleeve{sx}", 0.09, 0.5, material=coat, parent=arm, loc=(0, 0, -0.25), outline=0.01)
        sphere(f"SC_paw{sx}", 0.085, material=mat("D_fur_#8E99A6", "#8E99A6"), parent=arm, loc=(0, 0, -0.52), outline=0.01)
    box("SC_collarL", (0.5, 0.15, 0.25), material=coat, parent=root, loc=(0, -0.05, 1.62), bevel=0.04, outline=0.01)
    H = dog_head("SC_", root, (0, -0.05, 1.98), "#8E99A6", "#F4F4F4", "#F2F2F2", ears="pointy", shades=True)
    H["head"].scale = (1.15,) * 3
    hat = mat("SC_hat", "#1E1E22", 0.5)
    cyl("SC_brim", 0.42, 0.03, material=hat, parent=H["head"], loc=(0, 0, 0.24), rot=(R(-8), 0, 0), outline=0.008)
    cyl("SC_crown", 0.24, 0.24, r2=0.21, material=hat, parent=H["head"], loc=(0, 0.01, 0.36), rot=(R(-8), 0, 0), outline=0.008)
    cyl("SC_band", 0.245, 0.05, material=mat("SC_bandM", "#7A1E2C", 0.5), parent=H["head"], loc=(0, 0.01, 0.27), rot=(R(-8), 0, 0))
    set_mouth(H["mouths"], "smile")
    for t in [H["tongue"]] + list(H["tongue"].children_recursive):
        t.hide_render = t.hide_viewport = True
    return root, H


def build_bathroom():
    tile = mat("BA_tile", "#BDE6F5", 0.3)
    nt = tile.node_tree
    ch = nt.nodes.new("ShaderNodeTexChecker")
    ch.inputs["Color1"].default_value = (*hexc("#CDEFFB"), 1)
    ch.inputs["Color2"].default_value = (*hexc("#B5E2F2"), 1)
    ch.inputs["Scale"].default_value = 14
    nt.links.new(ch.outputs["Color"], nt.nodes.get("Principled BSDF").inputs["Base Color"])
    box("BA_wall", (10, 0.2, 6), material=tile, loc=(0, 1.6, 3))
    box("BA_wallL", (0.2, 8, 6), material=tile, loc=(-2.6, -1, 3))
    box("BA_floor", (10, 10, 0.1), material=mat("BA_floorM", "#F4F4F4", 0.4), loc=(0, -1, -0.05))
    por = mat("BA_porc", "#FFFFFF", 0.12, coat=0.8)
    t = empty("Toilet", (0.4, 1.05, 0))
    cyl("BA_base", 0.2, 0.4, r2=0.24, material=por, parent=t, loc=(0, -0.1, 0.2), outline=0.01)
    cyl("BA_bowl", 0.24, 0.12, r2=0.3, material=por, parent=t, loc=(0, -0.2, 0.46), scale=(1, 1.25, 1), outline=0.01)
    cyl("BA_water", 0.22, 0.01, material=mat("BA_waterM", "#9FD8FF", 0.02, coat=1.0), parent=t, loc=(0, -0.2, 0.5), scale=(1, 1.25, 1))
    pts = [(0.27 * math.cos(a / 24 * math.tau), -0.2 + 0.34 * math.sin(a / 24 * math.tau), 0.53) for a in range(25)]
    tube("BA_seat", pts, 0.035, por, parent=t)
    box("BA_tank", (0.55, 0.22, 0.5), material=por, parent=t, loc=(0, 0.25, 0.8), bevel=0.04, outline=0.01)
    box("BA_lid", (0.5, 0.05, 0.62), material=por, parent=t, loc=(0, 0.1, 0.86), rot=(R(-8), 0, 0), bevel=0.03, outline=0.01)
    box("BA_mat", (1.2, 0.8, 0.02), material=mat("BA_matM", "#FF9EBB", 0.9), loc=(0.4, 0.2, 0.01), bevel=0.05)
    setup_world(top="#F0FAFF", bottom="#E6F6FF", light="#FFFFFF", light_strength=0.45)
    area("BA_ceil", (0, -0.5, 4.2), (0.3, 0.6, 0), energy=350, size=3, color="#F7FCFF")
    return t
