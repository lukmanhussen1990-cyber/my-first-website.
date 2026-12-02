"""Little Johnny – reusable Blender scene library (Blender 5.x, bpy module)."""
import bpy, bmesh, math
from mathutils import Vector

FONT_BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FONT_XBOLD = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"


# ---------------------------------------------------------------- basics
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def col():
    return bpy.context.scene.collection


def hexc(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


_mats = {}


def mat(name, color="#ffffff", rough=0.5, emit=None, strength=0.0, metal=0.0, coat=0.0, sss=0.0):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*hexc(color), 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = coat
    if sss:
        p.inputs["Subsurface Weight"].default_value = sss
        p.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
        p.inputs["Subsurface Scale"].default_value = 0.03
    if emit:
        p.inputs["Emission Color"].default_value = (*hexc(emit), 1)
        p.inputs["Emission Strength"].default_value = strength
    m.diffuse_color = (*hexc(color), 1)
    _mats[name] = m
    return m


def outline_mat():
    """Inverted-hull outline: black for camera rays on hull back faces, transparent otherwise."""
    if "OUTLINE" in _mats:
        return _mats["OUTLINE"]
    m = bpy.data.materials.new("OUTLINE")
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    lp = nt.nodes.new("ShaderNodeLightPath")
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.01, 0.008, 0.012, 1)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], inv.inputs[1])
    nt.links.new(geo.outputs["Backfacing"], mx.inputs[0])
    nt.links.new(inv.outputs[0], mx.inputs[1])
    nt.links.new(mx.outputs[0], mix.inputs[0])
    nt.links.new(em.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    _mats["OUTLINE"] = m
    return m


def add_outline(ob, t=0.012):
    if ob.type != "MESH":
        return
    ob.data.materials.append(outline_mat())
    sol = ob.modifiers.new("outline", "SOLIDIFY")
    sol.thickness = t
    sol.offset = 1.0
    sol.use_flip_normals = True
    sol.use_rim = False
    sol.material_offset = len(ob.data.materials) - 1


def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.2
    col().objects.link(e)
    e.parent = parent
    e.location = loc
    e.rotation_euler = rot
    return e


def mesh_obj(name, bm, material=None, smooth=True, parent=None, loc=(0, 0, 0), rot=(0, 0, 0),
             scale=(1, 1, 1), outline=None, subsurf=0, bevel=0.0):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    col().objects.link(ob)
    if material:
        me.materials.append(material)
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = scale
    if bevel:
        b = ob.modifiers.new("bevel", "BEVEL"); b.width = bevel; b.segments = 3
    if subsurf:
        s = ob.modifiers.new("subsurf", "SUBSURF"); s.levels = subsurf; s.render_levels = subsurf
    if outline:
        add_outline(ob, outline)
    return ob


def sphere(name, r, **kw):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=kw.pop("seg", 40), v_segments=kw.pop("rings", 20), radius=r)
    return mesh_obj(name, bm, **kw)


def hemisphere(name, r, **kw):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=r)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.001], context="VERTS")
    return mesh_obj(name, bm, **kw)


def cyl(name, r, depth, r2=None, seg=32, **kw):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    return mesh_obj(name, bm, **kw)


def box(name, size, **kw):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    kw.setdefault("smooth", False)
    return mesh_obj(name, bm, **kw)


def tube(name, pts, r, material, parent=None, loc=(0, 0, 0)):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    ob = bpy.data.objects.new(name, cu)
    col().objects.link(ob)
    cu.materials.append(material)
    ob.parent = parent
    ob.location = loc
    return ob


def text(name, body, size, material, font=FONT_BLACK, extrude=0.03, bevel=0.005, parent=None,
         loc=(0, 0, 0), rot=(math.radians(90), 0, 0), align="CENTER", spacing=1.0):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.space_line = spacing
    ob = bpy.data.objects.new(name, cu)
    col().objects.link(ob)
    cu.materials.append(material)
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = rot
    return ob


# ---------------------------------------------------------------- Little Johnny
def make_johnny(loc=(0, 0, 0), rot_z=0.0, ol=0.012):
    """Chibi kid facing -Y. Returns dict of rig parts (empties) for animation."""
    skin = mat("J_skin", "#F5C08F", 0.55, sss=0.15)
    skin2 = mat("J_nose", "#F0A877", 0.5)
    shirt = mat("J_shirt", "#FFC93C", 0.6)
    shorts = mat("J_shorts", "#2B59C3", 0.6)
    cap = mat("J_cap", "#E63946", 0.4, coat=0.3)
    white = mat("J_white", "#FFFFFF", 0.15, coat=0.6)
    black = mat("J_black", "#0E0B12", 0.1, coat=0.8)
    brow = mat("J_brow", "#4A2C1A", 0.6)
    shoe = mat("J_shoe", "#F1F1F1", 0.3, coat=0.4)
    sole = mat("J_sole", "#E63946", 0.4)
    mouthm = mat("J_mouth", "#5A1020", 0.4)
    tongue = mat("J_tongue", "#FF6F7D", 0.4)
    hair = mat("J_hair", "#5B3A22", 0.6)

    root = empty("Johnny", loc, rot=(0, 0, rot_z))
    body = empty("J_body", (0, 0, 0), root)
    # legs + shoes
    legs = {}
    for sx, side in ((-1, "L"), (1, "R")):
        lp = empty(f"J_legp_{side}", (0.12 * sx, 0, 0.44), body)
        sphere(f"J_shoe_{side}", 0.13, material=shoe, parent=lp, loc=(0, -0.05, -0.36), scale=(0.9, 1.45, 0.6), outline=ol)
        cyl(f"J_sole_{side}", 0.115, 0.035, material=sole, parent=lp, loc=(0, -0.05, -0.42), scale=(1, 1.5, 1), outline=ol)
        cyl(f"J_leg_{side}", 0.065, 0.32, material=skin, parent=lp, loc=(0, 0, -0.16), outline=ol)
        legs[side] = lp
    cyl("J_shorts", 0.25, 0.26, r2=0.23, material=shorts, parent=body, loc=(0, 0, 0.48), outline=ol)
    sphere("J_torso", 0.3, material=shirt, parent=body, loc=(0, 0, 0.77), scale=(1.0, 0.85, 1.08), outline=ol)
    # arms: pivot at shoulder, arm hangs along -Z
    arms = {}
    for sx, side in ((-1, "L"), (1, "R")):
        piv = empty(f"J_arm_{side}", (0.27 * sx, 0, 0.93), body, rot=(0, math.radians(-18 * sx), 0))
        sphere(f"J_sleeve_{side}", 0.1, material=shirt, parent=piv, loc=(0, 0, -0.03), outline=ol)
        cyl(f"J_upper_{side}", 0.058, 0.34, material=skin, parent=piv, loc=(0, 0, -0.2), outline=ol)
        sphere(f"J_hand_{side}", 0.085, material=skin, parent=piv, loc=(0, 0, -0.39), outline=ol)
        arms[side] = piv
    # head
    neck = empty("J_neck", (0, 0, 1.0), body)
    head = empty("J_head", (0, 0, 0.47), neck)
    sphere("J_skull", 0.5, material=skin, parent=head, scale=(1.0, 0.95, 0.96), outline=ol, seg=48, rings=24)
    for sx, side in ((-1, "L"), (1, "R")):
        sphere(f"J_ear_{side}", 0.1, material=skin, parent=head, loc=(0.49 * sx, 0.02, -0.02), scale=(0.5, 0.8, 1), outline=ol)
    # eyes
    eyes = {}
    closed_eyes = []
    for sx, side in ((-1, "L"), (1, "R")):
        e = empty(f"J_eye_{side}", (0.175 * sx, -0.36, 0.0), head)
        sphere(f"J_eyeW_{side}", 0.14, material=white, parent=e, scale=(0.95, 0.75, 1.15), outline=0.008)
        pup = empty(f"J_pupil_{side}", (0, -0.075, 0), e)
        sphere(f"J_pupilB_{side}", 0.075, material=black, parent=pup, loc=(0, -0.02, 0), scale=(1, 0.5, 1.1))
        sphere(f"J_hl1_{side}", 0.026, material=mat("J_hl", "#FFFFFF", 0.1, emit="#FFFFFF", strength=2),
               parent=pup, loc=(0.03, -0.06, 0.035))
        sphere(f"J_hl2_{side}", 0.013, material=mat("J_hl", "#FFFFFF"), parent=pup, loc=(-0.025, -0.06, -0.03))
        eyes[side] = (e, pup)
        arc = tube(f"J_eyeArc_{side}", [(x / 40, -0.1, 0.06 * (1 - (x / 4) ** 2) - 0.02) for x in range(-4, 5)], 0.016, black, parent=e)
        closed_eyes.append(arc)
    brows = {}
    for sx, side in ((-1, "L"), (1, "R")):
        b = empty(f"J_brow_{side}", (0.17 * sx, -0.425, 0.205), head, rot=(0, math.radians(8 * sx), 0))
        cyl(f"J_browM_{side}", 0.022, 0.15, material=brow, parent=b, rot=(0, math.radians(90), 0))
        brows[side] = b
    sphere("J_noseM", 0.05, material=skin2, parent=head, loc=(0, -0.475, -0.11), outline=0.006)
    # mouths (swap via visibility)
    mouths = {}

    def surf_pt(x, z, push=0.006):
        y = -math.sqrt(max(0.0, 0.5 ** 2 - x ** 2 - z ** 2)) * 0.95 - push
        return (x, y, z)

    smile_pts = [surf_pt(0.13 * math.cos(a), -0.19 + 0.09 * math.sin(a)) for a in
                 [math.radians(d) for d in range(200, 341, 10)]]
    mouths["smile"] = tube("J_mouth_smile", smile_pts, 0.018, black, parent=head)
    grin = empty("J_mouth_grin", (0, -0.41, -0.25), head)
    hemisphere("J_grinM", 0.14, material=mouthm, parent=grin, rot=(math.radians(180), 0, 0), scale=(1.2, 0.35, 0.95), outline=0.008)
    sphere("J_tongueM", 0.07, material=tongue, parent=grin, loc=(0, -0.01, -0.08), scale=(1.2, 0.4, 0.6))
    box("J_teeth", (0.24, 0.03, 0.035), material=white, parent=grin, loc=(0, -0.035, -0.015), bevel=0.01)
    mouths["grin"] = grin
    oh = empty("J_mouth_oh", (0, -0.42, -0.25), head)
    sphere("J_ohM", 0.075, material=mouthm, parent=oh, scale=(0.9, 0.35, 1.25), outline=0.008)
    mouths["oh"] = oh
    # hair tufts + cap
    for i, (x, z) in enumerate([(-0.4, 0.12), (0.4, 0.12), (-0.3, 0.2), (0.32, 0.22)]):
        sphere(f"J_hair_{i}", 0.11, material=hair, parent=head, loc=(x, 0.12, z), outline=ol)
    capg = empty("J_capg", (0, 0.03, 0.17), head, rot=(math.radians(-14), 0, 0))
    hemisphere("J_capdome", 0.53, material=cap, parent=capg, scale=(1, 1, 0.92), outline=ol)
    cyl("J_brim", 0.32, 0.04, material=cap, parent=capg, loc=(0, -0.56, 0.03), scale=(1.1, 1.0, 1),
        rot=(math.radians(6), 0, 0), outline=ol)
    sphere("J_capbtn", 0.045, material=cap, parent=capg, loc=(0, 0, 0.49))
    text("J_capJ", "J", 0.24, mat("J_white", "#FFFFFF"), parent=capg, loc=(0, -0.455, 0.31),
         rot=(math.radians(55), 0, 0), extrude=0.02)
    set_mouth(mouths, "smile")
    J = dict(root=root, body=body, neck=neck, head=head, arms=arms, legs=legs, eyes=eyes, brows=brows,
             mouths=mouths, closed_eyes=closed_eyes)
    set_eyes(J, "open")
    return J


def _vis(ob, hide):
    for t in [ob] + list(ob.children_recursive):
        t.hide_render = hide
        t.hide_viewport = hide


def set_eyes(J, mode):
    for side, (e, pup) in J["eyes"].items():
        for c in e.children:
            if c.name.startswith("J_eyeArc"):
                _vis(c, mode != "closed")
            else:
                _vis(c, mode == "closed")


def add_glasses(J):
    rim = mat("J_glassRim", "#1B1B1B", 0.3, coat=0.5)
    for sx in (-1, 1):
        pts = [(0.175 * sx + 0.15 * math.cos(a / 16 * math.tau), -0.5, 0.15 * math.sin(a / 16 * math.tau)) for a in range(17)]
        tube(f"J_glass{sx}", pts, 0.017, rim, parent=J["head"])
    tube("J_glassBridge", [(-0.03, -0.51, 0.04), (0, -0.52, 0.06), (0.03, -0.51, 0.04)], 0.015, rim, parent=J["head"])


def add_sweat(J, n=3):
    drop = mat("J_sweat", "#8FD3FF", 0.05, coat=1.0)
    spots = [(0.4, -0.25, 0.2, -20), (-0.43, -0.2, 0.12, 20), (0.3, -0.38, 0.32, -10)]
    for i, (x, y, z, r) in enumerate(spots[:n]):
        sphere(f"J_sweat{i}", 0.05, material=drop, parent=J["head"], loc=(x, y, z), scale=(0.8, 0.8, 1.5),
               rot=(0, math.radians(r), 0), outline=0.006)


def walk_pose(J, phase, amp=1.0):
    """phase in cycles (1.0 = full stride cycle)."""
    a = math.sin(phase * math.tau)
    J["legs"]["L"].rotation_euler.x = math.radians(28 * amp) * a
    J["legs"]["R"].rotation_euler.x = -math.radians(28 * amp) * a
    J["arms"]["L"].rotation_euler.x = -math.radians(32 * amp) * a
    J["arms"]["R"].rotation_euler.x = math.radians(32 * amp) * a
    J["body"].location.z = 0.045 * amp * abs(math.cos(phase * math.tau))
    J["head"].rotation_euler.y = math.radians(4 * amp) * a


def set_mouth(mouths, which, frame=None):
    for k, ob in mouths.items():
        hide = (k != which)
        targets = [ob] + list(ob.children_recursive)
        for t in targets:
            t.hide_render = hide
            t.hide_viewport = hide
            if frame is not None:
                t.keyframe_insert("hide_render", frame=frame)
                t.keyframe_insert("hide_viewport", frame=frame)


# ---------------------------------------------------------------- props
def make_milkshake(loc=(0, 0, 0), scale=1.0, parent=None, ol=0.01):
    root = empty("Shake", loc, parent)
    root.scale = (scale,) * 3
    cup = mat("S_cup", "#FFFFFF", 0.05, coat=1.0)
    choc = mat("S_choc", "#5C3317", 0.35, coat=0.5)
    pist = mat("S_pist", "#9BCB5A", 0.45)
    cream = mat("S_cream", "#FFF8EC", 0.5, sss=0.1)
    straw = mat("S_straw", "#FF3E7F", 0.3, coat=0.5)
    gold = mat("S_gold", "#E8B64C", 0.25, metal=1.0)
    cyl("S_glass", 0.28, 0.75, r2=0.36, material=cup, parent=root, loc=(0, 0, 0.375), outline=ol, subsurf=1)
    cyl("S_fill", 0.265, 0.62, r2=0.335, material=choc, parent=root, loc=(0, 0, 0.36), seg=32)
    cyl("S_band", 0.33, 0.12, r2=0.345, material=pist, parent=root, loc=(0, 0, 0.6), outline=ol)
    # drips of pistachio
    for i in range(7):
        a = i / 7 * math.tau
        sphere(f"S_drip{i}", 0.06, material=pist, parent=root,
               loc=(math.cos(a) * 0.33, math.sin(a) * 0.33, 0.52 - 0.05 * (i % 3)), scale=(1, 1, 1.8))
    # whipped cream swirl
    for i, (r, z) in enumerate([(0.34, 0.8), (0.27, 0.93), (0.19, 1.04), (0.1, 1.13)]):
        sphere(f"S_cream{i}", r, material=cream, parent=root, loc=(0, 0, z), scale=(1, 1, 0.55), outline=ol)
    # Dubai chocolate bar wedge
    bar = empty("S_bar", (0.08, 0.02, 1.13), root, rot=(math.radians(15), math.radians(-25), math.radians(20)))
    box("S_barTop", (0.34, 0.2, 0.05), material=choc, parent=bar, loc=(0, 0, 0.035), bevel=0.012, outline=ol)
    box("S_barMid", (0.33, 0.19, 0.04), material=pist, parent=bar, loc=(0, 0, 0), bevel=0.008)
    box("S_barBot", (0.34, 0.2, 0.05), material=choc, parent=bar, loc=(0, 0, -0.035), bevel=0.012, outline=ol)
    sphere("S_cherry", 0.07, material=mat("S_cherryM", "#D7263D", 0.15, coat=1.0), parent=root, loc=(-0.1, -0.05, 1.22), outline=ol)
    tube("S_strawT", [(0.12, 0.05, 0.9), (0.2, 0.08, 1.35), (0.3, 0.1, 1.45)], 0.035, straw, parent=root)
    for i in range(10):
        a = i / 10 * math.tau
        sphere(f"S_spr{i}", 0.018, material=gold, parent=root,
               loc=(math.cos(a) * 0.2, math.sin(a) * 0.2, 1.0 + 0.04 * (i % 2)))
    return root


def make_tree(name, loc, s=1.0):
    root = empty(name, loc)
    root.scale = (s,) * 3
    cyl(f"{name}_trunk", 0.12, 1.4, r2=0.09, material=mat("trunk", "#7A4E2D", 0.8), parent=root, loc=(0, 0, 0.7), outline=0.015)
    leaf = mat("leaf", "#4CAF50", 0.7)
    for i, (x, y, z, r) in enumerate([(0, 0, 1.9, 0.75), (0.45, 0.1, 1.6, 0.5), (-0.45, 0, 1.65, 0.5), (0.1, 0.2, 2.4, 0.5)]):
        sphere(f"{name}_leaf{i}", r, material=leaf, parent=root, loc=(x, y, z), outline=0.015, seg=24, rings=12)
    return root


def make_lamp(name, loc):
    root = empty(name, loc)
    dark = mat("lampPole", "#2E3440", 0.4, metal=0.6)
    cyl(f"{name}_pole", 0.06, 3.2, material=dark, parent=root, loc=(0, 0, 1.6), outline=0.012)
    sphere(f"{name}_bulb", 0.22, material=mat("lampBulb", "#FFF4D6", 0.2, emit="#FFE7A8", strength=6), parent=root, loc=(0, 0, 3.35))
    cyl(f"{name}_hat", 0.28, 0.12, r2=0.05, material=dark, parent=root, loc=(0, 0, 3.55), outline=0.012)
    return root


def make_cafe(loc=(0, 0, 0), sign_text="NEW CAFÉ", wall_col="#B9DE9A", neon_col="#FF5CB0",
              aframe_text="DUBAI\nCHOCOLATE\nBAR 67\nSHAKE", sign_size=0.7):
    """Pistachio-and-chocolate café, front faces -Y. Returns root and sign group."""
    root = empty("Cafe", loc)
    wall = mat(f"C_wall_{wall_col}", wall_col, 0.8)
    trim = mat("C_trim", "#5C3A21", 0.5)
    cream = mat("C_cream", "#FFF3E0", 0.6)
    glow = mat("C_window", "#FFE6A8", 0.3, emit="#FFD98A", strength=2.2)
    W, D, H = 5.2, 3.0, 3.8
    box("C_body", (W, D, H), material=wall, parent=root, loc=(0, D / 2, H / 2), bevel=0.04)
    box("C_base", (W + 0.1, D + 0.1, 0.35), material=trim, parent=root, loc=(0, D / 2, 0.175), bevel=0.03)
    box("C_roof", (W + 0.3, D + 0.3, 0.25), material=trim, parent=root, loc=(0, D / 2, H + 0.12), bevel=0.04)
    # window
    box("C_win", (2.6, 0.05, 1.6), material=glow, parent=root, loc=(-0.9, -0.01, 1.45))
    for (x, z, sx, sz) in [(-0.9, 2.28, 2.8, 0.12), (-0.9, 0.62, 2.8, 0.12), (-2.24, 1.45, 0.12, 1.75), (0.44, 1.45, 0.12, 1.75), (-0.9, 1.45, 0.08, 1.6)]:
        box("C_frame", (sx, 0.12, sz), material=trim, parent=root, loc=(x, -0.04, z), bevel=0.02)
    # silhouettes inside window (customers!)
    for i, x in enumerate([-1.6, -0.3]):
        sphere(f"C_cust{i}", 0.22, material=mat("C_sil", "#8A5A36", 0.9), parent=root, loc=(x, -0.05, 1.25), scale=(1, 0.2, 1))
        sphere(f"C_custb{i}", 0.3, material=mat("C_sil", "#8A5A36"), parent=root, loc=(x, -0.05, 0.85), scale=(1, 0.2, 0.8))
    # door
    box("C_door", (1.1, 0.12, 2.3), material=trim, parent=root, loc=(1.55, -0.03, 1.3), bevel=0.03)
    box("C_doorwin", (0.7, 0.05, 0.9), material=glow, parent=root, loc=(1.55, -0.1, 1.75))
    sphere("C_knob", 0.06, material=mat("S_gold", "#E8B64C", 0.25, metal=1.0), parent=root, loc=(1.95, -0.14, 1.25))
    # striped awning
    aw = empty("C_awning", (0, -0.05, 2.75), root, rot=(math.radians(-28), 0, 0))
    n = 13
    for i in range(n):
        x = -W / 2 + 0.05 + (i + 0.5) * (W - 0.1) / n
        box(f"C_aw{i}", ((W - 0.1) / n, 1.1, 0.06), material=trim if i % 2 == 0 else cream, parent=aw, loc=(x, -0.55, 0))
        sphere(f"C_awS{i}", (W - 0.1) / n / 2, material=trim if i % 2 == 0 else cream, parent=aw,
               loc=(x, -1.1, 0), scale=(1, 0.25, 1), seg=16, rings=8)
    # neon sign
    sign = empty("C_sign", (0, -0.1, H + 0.95), root)
    box("C_board", (3.7, 0.15, 1.2), material=mat("C_boardM", "#2A1B12", 0.6), parent=sign, bevel=0.06)
    box("C_boardRim", (3.85, 0.1, 1.35), material=mat("C_rim", "#FFD166", 0.3, emit="#FFC94A", strength=3), parent=sign, loc=(0, 0.04, 0))
    text("C_neon", sign_text, sign_size, mat(f"C_neonM_{neon_col}", neon_col, 0.3, emit=neon_col, strength=9),
         parent=sign, loc=(0, -0.1, -0.03), extrude=0.04, bevel=0.012)
    for sx in (-1, 1):
        cyl(f"C_post{sx}", 0.05, 0.6, material=trim, parent=root, loc=(1.4 * sx, 0.3, H + 0.3))
    # A-frame chalkboard
    af = empty("C_aframe", (-0.6, -1.2, 0), root, rot=(0, 0, math.radians(-12)))
    board = box("C_afBoard", (0.9, 0.06, 1.2), material=mat("C_chalk", "#1F3A2E", 0.9), parent=af, loc=(0, 0, 0.7), rot=(math.radians(10), 0, 0), bevel=0.01)
    box("C_afFrame", (1.0, 0.04, 1.32), material=mat("C_wood", "#A0703F", 0.7), parent=af, loc=(0, 0.035, 0.7), rot=(math.radians(10), 0, 0), bevel=0.01)
    box("C_afBack", (1.0, 0.04, 1.32), material=mat("C_wood", "#A0703F"), parent=af, loc=(0, 0.25, 0.7), rot=(math.radians(-10), 0, 0))
    chalk = mat("C_chalkT", "#FFFFFF", 0.9, emit="#FFFFFF", strength=0.3)
    text("C_afT1", "LIMITED!!", 0.13, mat("C_chalkY", "#FFD166", 0.9, emit="#FFD166", strength=0.4), font=FONT_XBOLD,
         parent=board, loc=(0, -0.031, 0.42), extrude=0.002, bevel=0)
    text("C_afT2", aframe_text, 0.12, chalk, font=FONT_XBOLD,
         parent=board, loc=(0, -0.031, -0.04), extrude=0.002, bevel=0, spacing=0.95)
    return root, sign


def make_street(extent=40):
    side = mat("G_side", "#D8D4CC", 0.85)
    # sidewalk with procedural tiles
    nt = side.node_tree
    p = nt.nodes.get("Principled BSDF")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Color1"].default_value = (*hexc("#DCD7CE"), 1)
    brick.inputs["Color2"].default_value = (*hexc("#CFC9BF"), 1)
    brick.inputs["Mortar"].default_value = (*hexc("#A9A398"), 1)
    brick.inputs["Scale"].default_value = 0.6
    brick.inputs["Mortar Size"].default_value = 0.012
    brick.offset = 0.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], p.inputs["Base Color"])
    box("G_sidewalk", (extent, 8, 0.2), material=side, loc=(0, 1.0, -0.1))
    box("G_curb", (extent, 0.3, 0.25), material=mat("G_curbM", "#BDB7AD", 0.8), loc=(0, -3.1, -0.075), bevel=0.03)
    box("G_road", (extent, 20, 0.2), material=mat("G_roadM", "#4A4E57", 0.9), loc=(0, -13.2, -0.25))
    for i in range(-6, 7):
        box(f"G_dash{i}", (1.6, 0.18, 0.02), material=mat("G_dashM", "#F4D35E", 0.6), loc=(i * 3.2, -7.5, -0.14))


def make_town_bg(specs=((-5.0, 4.4, 5.5, 2.6), (-9.6, 3.6, 7.0, 3.0), (5.4, 3.8, 6.2, 2.6), (9.6, 4.2, 4.6, 3.0))):
    """specs: (x center, width, height, front y)."""
    cols = ["#F7B2BD", "#9AD1F5", "#FFD6A5", "#CDB4DB", "#A0E7E5"]
    win = mat("B_win", "#FFF1C1", 0.3, emit="#FFE29A", strength=1.2)
    for i, (x, w, h, fy) in enumerate(specs):
        box(f"B_bld{i}", (w, 3, h), material=mat(f"B_wall{i}", cols[i % 5], 0.8), loc=(x, fy + 1.5, h / 2), bevel=0.05)
        box(f"B_roof{i}", (w + 0.2, 3.2, 0.2), material=mat("C_trim", "#5C3A21"), loc=(x, fy + 1.5, h + 0.1), bevel=0.03)
        for r in range(int((h - 0.6) // 1.4)):
            for c in range(int((w - 0.3) // 1.2)):
                box(f"B_w{i}_{r}_{c}", (0.55, 0.05, 0.7), material=win,
                    loc=(x - w / 2 + 0.75 + c * 1.2, fy - 0.02, 1.2 + r * 1.4))


# ---------------------------------------------------------------- world / render
def setup_world(top="#3DA5FF", bottom="#FFD9B8", light="#CFE6FF", light_strength=0.7):
    w = bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*hexc(bottom), 1)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (*hexc(top), 1)
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_light = nt.nodes.new("ShaderNodeBackground")
    bg_light.inputs["Color"].default_value = (*hexc(light), 1)
    bg_light.inputs["Strength"].default_value = light_strength
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tc.outputs["Window"], sep.inputs[0])
    nt.links.new(sep.outputs["Y"], ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(bg_light.outputs[0], mix.inputs[1])
    nt.links.new(bg_cam.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return ramp


def sun(energy=3.5, rot=(50, 0, -35), color="#FFF1DC", angle=4):
    l = bpy.data.lights.new("Sun", "SUN")
    l.energy = energy
    l.color = hexc(color)
    l.angle = math.radians(angle)
    ob = bpy.data.objects.new("Sun", l)
    col().objects.link(ob)
    ob.rotation_euler = tuple(math.radians(a) for a in rot)
    return ob


def area(name, loc, target, energy=300, size=4, color="#FFFFFF"):
    l = bpy.data.lights.new(name, "AREA")
    l.energy = energy
    l.size = size
    l.color = hexc(color)
    ob = bpy.data.objects.new(name, l)
    col().objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    return ob


def look_at(ob, target):
    d = Vector(target) - Vector(ob.location)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def camera(loc, target, lens=35):
    c = bpy.data.cameras.new("Cam")
    c.lens = lens
    ob = bpy.data.objects.new("Cam", c)
    col().objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    bpy.context.scene.camera = ob
    return ob


def render_setup(res=(1080, 1920), samples=96, fps=30, glare=True):
    s = bpy.context.scene
    import os
    s.render.engine = os.environ.get("ENGINE", "CYCLES")
    if s.render.engine == "BLENDER_EEVEE":
        s.eevee.taa_render_samples = samples
    s.cycles.device = "CPU"
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.02
    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.max_bounces = 6
    s.cycles.diffuse_bounces = 3
    s.cycles.glossy_bounces = 2
    s.cycles.transmission_bounces = 2
    s.cycles.transparent_max_bounces = 12
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = 100
    s.render.fps = fps
    s.render.film_transparent = False
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Punchy"
    s.render.image_settings.file_format = "PNG"
    if glare:
        ng = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")
        g = ng.nodes.new("CompositorNodeGlare")
        g.inputs["Type"].default_value = "Bloom"
        g.inputs["Quality"].default_value = "High"
        g.inputs["Threshold"].default_value = 1.2
        g.inputs["Strength"].default_value = 0.6
        g.inputs["Size"].default_value = 0.6
        hs = ng.nodes.new("CompositorNodeHueSat")
        hs.inputs["Saturation"].default_value = 1.22
        out = ng.nodes.new("NodeGroupOutput")
        ng.links.new(rl.outputs["Image"], g.inputs["Image"])
        ng.links.new(g.outputs["Image"], hs.inputs["Image"])
        ng.links.new(hs.outputs["Image"], out.inputs[0])
        s.compositing_node_group = ng
    return s
