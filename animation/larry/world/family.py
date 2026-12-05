"""Family sets (episode 27, December 2026), in the soft clean look of the new world (rooms.py, living.py):
nursery()       - your baby's room: mint walls, a white crib against the back wall (crib()), a changing dresser, a
                  star mobile, the window in the right wall and the door in the front wall (rooms.py's layout)
clinic()        - a doctor's exam room: pale teal walls, an exam table with a paper strip, an ultrasound cart whose
                  monitor shows an image (screen=path), a cabinet with a sink, a stool
front_door()    - your new house's front door from both sides: the hallway inside, the porch, lawn and street outside
daycare()       - a bright playroom: yellow walls with an ABC banner, a foam puzzle-mat floor, cribs, toy blocks,
                  shelves, a little table; the entrance in the front wall
courtroom()     - wood-panelled court: the judge's raised bench with a high-backed chair (it can spin), the jury box
                  (two tiers of four), two counsel tables, the bar rail and the gallery benches
Props: diaper_bag(), sold_sign(), gavel(). Axes as in rooms.py: rooms centred on the origin, back wall at +Y, the
camera usually looking +Y. Every set returns a dict of the spots the shots need."""
import bpy, math, os, random
from mathutils import Vector
import lib
from lib import empty, mat_flat, mat_tex, box, plane, cylinder, area, point, decal
import neighborhood as nb
import rooms, living

T = 0.12          # wall thickness


def _m(key, rgb, rough=0.6, metal=0.0, emit=None, emit_strength=1.0):
    return nb._mat(key, lambda: mat_flat(f"fam_{key}", rgb, rough=rough, metal=metal, emit=emit, emit_strength=emit_strength))


def soft_box(name, size, loc, mat, rot=(0, 0, 0), lv=2, bevel=0.0):
    """A box rounded by subdivision (cushions, bags)."""
    o = box(name, size, loc, mat, rot=rot, bevel=bevel)
    sm = o.modifiers.new("soft", "SUBSURF"); sm.levels = lv; sm.render_levels = lv
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def _room(prefix, w, d, h, wall, floor, ceil_rgb=(0.94, 0.94, 0.93), door=None, uv=1.0):
    """Floor, ceiling, back/left/right walls and a front wall with an optional doorway door=(x, width, height).
    Returns the doorway's centre on the floor (or None)."""
    plane(f"{prefix}_floor", (w, d), (0, 0, 0), floor, uv_scale=uv)
    plane(f"{prefix}_ceil", (w, d), (0, 0, h), _m(f"{prefix}ceil", ceil_rgb, rough=0.9), rot=(180, 0, 0))
    box(f"{prefix}_back", (w + 2 * T, T, h), (0, d / 2 + T / 2, h / 2), wall)
    box(f"{prefix}_left", (T, d, h), (-w / 2 - T / 2, 0, h / 2), wall)
    box(f"{prefix}_right", (T, d, h), (w / 2 + T / 2, 0, h / 2), wall)
    fy = -d / 2 - T / 2
    if door is None:
        box(f"{prefix}_front", (w + 2 * T, T, h), (0, fy, h / 2), wall)
        return None
    dx, dw, dh = door
    x0, x1 = dx - dw / 2, dx + dw / 2
    box(f"{prefix}_fl", (x0 + w / 2 + T, T, h), ((-w / 2 - T + x0) / 2, fy, h / 2), wall)
    box(f"{prefix}_fr", (w / 2 + T - x1, T, h), ((x1 + w / 2 + T) / 2, fy, h / 2), wall)
    box(f"{prefix}_ft", (dw, T, h - dh), (dx, fy, (dh + h) / 2), wall)
    t = nb.trim_mat()
    for nm, sz, lc in (("dt", (dw + 0.18, 0.04, 0.09), (dx, -d / 2 + 0.02, dh + 0.045)),
                       ("dl", (0.09, 0.04, dh), (x0 - 0.045, -d / 2 + 0.02, dh / 2)),
                       ("dr", (0.09, 0.04, dh), (x1 + 0.045, -d / 2 + 0.02, dh / 2))):
        box(f"{prefix}_{nm}", sz, lc, t)
    return Vector((dx, -d / 2, 0))


# ============================================================================ crib
CRIB_L, CRIB_W, CRIB_H = 1.36, 0.76, 1.0      # outside length (x), width (y), post height
CRIB_MAT_Z = 0.45                             # mattress top
CRIB_RAIL_Z = 0.975                           # top rail's top surface


def crib(name, center, rot_z=0.0, sheet=(0.72, 0.84, 0.96)):
    """A white wooden crib (long side along local x): corner posts, top and bottom rails, round slats on all four
    sides (arrays), a mattress with a pale sheet. Returns its root."""
    root = empty(name, (center[0], center[1], 0.0)); root.rotation_euler = (0, 0, math.radians(rot_z))
    wood = _m("cribwood", (0.95, 0.95, 0.93), rough=0.45)
    L, Wd = CRIB_L, CRIB_W
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(f"{name}_post{sx}{sy}", (0.055, 0.055, CRIB_H), (sx * (L / 2 - 0.0275), sy * (Wd / 2 - 0.0275), CRIB_H / 2),
                wood, bevel=0.008).parent = root
    for sy in (-1, 1):
        for z, hh in ((CRIB_RAIL_Z - 0.025, 0.05), (0.27, 0.06)):
            box(f"{name}_lrail{sy}{z:.2f}", (L - 0.05, 0.045, hh), (0, sy * (Wd / 2 - 0.0275), z), wood, bevel=0.006).parent = root
    for sx in (-1, 1):
        for z, hh in ((CRIB_RAIL_Z - 0.025, 0.05), (0.27, 0.06)):
            box(f"{name}_srail{sx}{z:.2f}", (0.045, Wd - 0.05, hh), (sx * (L / 2 - 0.0275), 0, z), wood, bevel=0.006).parent = root
    z0, z1 = 0.3, CRIB_RAIL_Z - 0.05
    sp = 0.075
    for sy in (-1, 1):                                               # long sides
        n = int((L - 0.12) / sp)
        x0 = -(n - 1) * sp / 2
        s = cylinder(f"{name}_slatL{sy}", 0.011, z1 - z0, (x0, sy * (Wd / 2 - 0.0275), (z0 + z1) / 2), wood, verts=8)
        a = s.modifiers.new("arr", "ARRAY"); a.count = n; a.use_relative_offset = False; a.use_constant_offset = True
        a.constant_offset_displace = (sp, 0, 0)
        s.parent = root; s.visible_shadow = False                    # (thin slat shadows read as noise on the wall)
    for sx in (-1, 1):                                               # short sides
        n = int((Wd - 0.12) / sp)
        y0 = -(n - 1) * sp / 2
        s = cylinder(f"{name}_slatS{sx}", 0.011, z1 - z0, (sx * (L / 2 - 0.0275), y0, (z0 + z1) / 2), wood, verts=8)
        a = s.modifiers.new("arr", "ARRAY"); a.count = n; a.use_relative_offset = False; a.use_constant_offset = True
        a.constant_offset_displace = (0, sp, 0)
        s.parent = root; s.visible_shadow = False
    soft_box(f"{name}_mattress", (L - 0.1, Wd - 0.1, 0.13), (0, 0, CRIB_MAT_Z - 0.065), _m(f"cribsheet{sheet}", sheet, rough=0.85),
             lv=1, bevel=0.025).parent = root
    return root


# ============================================================================ nursery
NURSERY_CRIB = Vector((0.55, rooms.BACK - 0.5, 0.0))      # crib centre (long side along x, against the back wall)
NURSERY_DRESSER = Vector((-1.35, rooms.BACK - 0.33, 0.0))


def nursery(decals_dir=None):
    """Your baby's room (see the module doc). Returns a dict: crib centre, rail height, mattress height, door hinge."""
    lib.world_color((0.6, 0.65, 0.75), 0.15)
    rooms._floor((0.92, 0.8, 0.66))
    plane("ns_ceil", (rooms.W, rooms.D), (0, 0, rooms.H), _m("nsceil", (0.95, 0.95, 0.94), rough=0.9), rot=(180, 0, 0))
    hinge = rooms._walls((0.74, 0.88, 0.8))
    base = nb.trim_mat()
    for nm, sz, lc in (("bb_back", (rooms.W, 0.02, 0.1), (0, rooms.BACK - 0.01, 0.05)),
                       ("bb_left", (0.02, rooms.D, 0.1), (-rooms.W / 2 + 0.01, 0, 0.05))):
        box(f"ns_{nm}", sz, lc, base)
    cylinder("ns_ceillamp", 0.22, 0.07, (0, 0, rooms.H - 0.035), _m("nslamp", (1, 1, 0.97), emit=(1, 0.96, 0.88), emit_strength=3.0), verts=32)
    crib("ns_crib", NURSERY_CRIB)
    # changing dresser: white, three drawers with round knobs, a pad on top
    dr = _m("nsdresser", (0.96, 0.95, 0.93), rough=0.5)
    box("ns_dresser", (1.0, 0.5, 0.95), (NURSERY_DRESSER.x, NURSERY_DRESSER.y, 0.475), dr, bevel=0.01)
    knob = _m("nsknob", (0.95, 0.75, 0.35), metal=0.6, rough=0.3)
    for k, z in enumerate((0.2, 0.47, 0.74)):
        box(f"ns_drawerline{k}", (0.96, 0.005, 0.006), (NURSERY_DRESSER.x, NURSERY_DRESSER.y - 0.252, z + 0.13), _m("nsline", (0.75, 0.75, 0.73)))
        for sx in (-0.22, 0.22):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.022, location=(NURSERY_DRESSER.x + sx, NURSERY_DRESSER.y - 0.26, z))
            kb = bpy.context.object; kb.name = f"ns_knob{k}{sx}"; kb.data.materials.append(knob)
    soft_box("ns_pad", (0.9, 0.45, 0.08), (NURSERY_DRESSER.x, NURSERY_DRESSER.y, 0.99), _m("nspad", (0.98, 0.82, 0.86), rough=0.8), lv=1, bevel=0.02)
    # a teddy and a stack of nappies on the dresser
    bear = _m("nsbear", (0.62, 0.42, 0.25), rough=0.95)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(NURSERY_DRESSER.x - 0.32, NURSERY_DRESSER.y + 0.05, 1.12))
    o = bpy.context.object; o.name = "ns_bearbody"; o.scale = (1, 0.85, 1.1); o.data.materials.append(bear); bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.065, location=(NURSERY_DRESSER.x - 0.32, NURSERY_DRESSER.y + 0.04, 1.26))
    o = bpy.context.object; o.name = "ns_bearhead"; o.data.materials.append(bear); bpy.ops.object.shade_smooth()
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.025, location=(NURSERY_DRESSER.x - 0.32 + sx * 0.05, NURSERY_DRESSER.y + 0.04, 1.32))
        o = bpy.context.object; o.name = f"ns_bearear{sx}"; o.data.materials.append(bear)
    # star mobile above the crib
    mob = empty("ns_mobile", (NURSERY_CRIB.x, NURSERY_CRIB.y - 0.05, 1.75))
    cylinder("ns_mobilerod", 0.008, rooms.H - 1.75, (0, 0, (rooms.H - 1.75) / 2), _m("nsrod", (0.9, 0.9, 0.9)), verts=8).parent = mob
    ring = cylinder("ns_mobilering", 0.2, 0.012, (0, 0, 0), _m("nsring", (0.95, 0.95, 0.95)), verts=24)
    ring.parent = mob
    cols = ((1.0, 0.82, 0.3), (0.55, 0.75, 1.0), (1.0, 0.6, 0.7), (0.6, 0.9, 0.65))
    for k in range(4):
        a = k * math.pi / 2
        cylinder(f"ns_mobstring{k}", 0.002, 0.22, (0.19 * math.cos(a), 0.19 * math.sin(a), -0.11), _m("nsstring", (0.9, 0.9, 0.9)), verts=4).parent = mob
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(0.19 * math.cos(a), 0.19 * math.sin(a), -0.25))
        st = bpy.context.object; st.name = f"ns_mobstar{k}"; st.scale = (1, 0.35, 1)
        st.data.materials.append(_m(f"nsstar{k}", cols[k], rough=0.6)); st.parent = mob
    # rug, wall stars, curtains, window
    cylinder("ns_rug", 0.8, 0.008, (0.1, 0.1, 0.004), _m("nsrug", (0.5, 0.42, 0.6), rough=1.0), verts=48)
    if decals_dir and os.path.exists(os.path.join(decals_dir, "nursery_wall.png")):
        decal("ns_wallart", os.path.join(decals_dir, "nursery_wall.png"), 1.6, (NURSERY_CRIB.x, rooms.BACK - 0.005, 1.95),
              rot=(90, 0, 0), alpha=True)
    rooms._window(False)
    cur = _m("nscurtain", (1.0, 0.93, 0.7), rough=0.9)
    y0, y1, z0, z1 = rooms.WIN
    for s, yy in ((-1, y0 - 0.3), (1, y1 + 0.3)):
        box(f"ns_curtain{s}", (0.06, 0.4, 2.25), (rooms.W / 2 - 0.14, yy, 1.24), cur, bevel=0.02)
    area("ns_sun", (rooms.W / 2 - 0.3, -0.3, 1.6), (-0.5, 0.6, 0.6), energy=110, size=0.25, color=(1.0, 0.95, 0.88), shadow=True)
    area("ns_fill", (0, -rooms.D / 2 + 0.4, 2.4), (0, 0.5, 0.8), energy=60, size=2.5, color=(1.0, 0.97, 0.92))
    point("ns_ceilglow", (0, 0, rooms.H - 0.2), energy=20, color=(1.0, 0.95, 0.88), radius=0.25)
    return {"crib": NURSERY_CRIB.copy(), "rail_z": CRIB_RAIL_Z, "mattress_z": CRIB_MAT_Z, "door": hinge,
            "front_rail_y": NURSERY_CRIB.y - CRIB_W / 2 + 0.0275}


# ============================================================================ clinic
CL_W, CL_D, CL_H = 4.2, 4.4, 2.7
EXAM = Vector((0.15, 1.0, 0.0))          # exam table centre (long axis along x, head end at +x)
EXAM_TOP = 0.74                          # cushion top
MONITOR = Vector((1.45, 1.35, 1.42))     # ultrasound monitor centre (screen faces MON_FACE)
MON_ROT = -28.0                          # monitor turned this many degrees from facing -Y (toward the room's left)
MON_W, MON_H = 0.62, 0.42


def clinic(screen=None, decals_dir=None):
    """The doctor's exam room (see the module doc). screen: image on the ultrasound monitor (None: dark).
    Returns a dict: table centre and top height, monitor centre, its screen object and the way it faces."""
    lib.world_color((0.62, 0.68, 0.72), 0.2)
    wall = _m("clwall", (0.72, 0.86, 0.85), rough=0.85)
    floor = nb._mat("clfloor", lambda: mat_flat("fam_clfloor", (0.8, 0.82, 0.84), rough=0.35))
    _room("cl", CL_W, CL_D, CL_H, wall, floor, door=(-1.3, 0.95, 2.1))
    box("cl_skirt", (CL_W, 0.02, 0.12), (0, CL_D / 2 - 0.01, 0.06), _m("clskirt", (0.45, 0.62, 0.62)))
    # ceiling light panel
    plane("cl_panel", (1.2, 0.6), (0.2, 0.6, CL_H - 0.01), _m("clpanel", (1, 1, 1), emit=(1.0, 0.98, 0.95), emit_strength=4.0), rot=(180, 0, 0))
    area("cl_key", (0.2, 0.6, CL_H - 0.05), (0.2, 0.6, 0.0), energy=150, size=0.3, color=(1.0, 0.98, 0.95), shadow=True)
    area("cl_soft", (0.2, 0.6, CL_H - 0.06), (0.2, 0.6, 0.0), energy=120, size=1.2, color=(1.0, 0.98, 0.95), size_y=0.6)
    area("cl_fill", (0, -CL_D / 2 + 0.5, 2.2), (0, 0.8, 0.9), energy=90, size=2.5, color=(0.95, 0.98, 1.0))
    # exam table: grey base, teal vinyl cushion, white paper strip, a raised head section
    grey = _m("clgrey", (0.62, 0.64, 0.67), rough=0.4, metal=0.3)
    vinyl = _m("clvinyl", (0.2, 0.42, 0.5), rough=0.35)
    paper = _m("clpaper", (0.97, 0.97, 0.96), rough=0.9)
    box("cl_tablebase", (1.5, 0.55, 0.5), (EXAM.x, EXAM.y, 0.25), grey, bevel=0.02)
    soft_box("cl_cushion", (1.75, 0.68, 0.14), (EXAM.x - 0.1, EXAM.y, EXAM_TOP - 0.07), vinyl, lv=1, bevel=0.02)
    head = soft_box("cl_headrest", (0.5, 0.68, 0.12), (EXAM.x + 0.95, EXAM.y, EXAM_TOP + 0.12), vinyl, rot=(0, -28, 0), lv=1, bevel=0.02)
    box("cl_paper", (1.7, 0.5, 0.004), (EXAM.x - 0.12, EXAM.y, EXAM_TOP + 0.002), paper)
    cylinder("cl_paperroll", 0.05, 0.52, (EXAM.x - 1.02, EXAM.y, EXAM_TOP - 0.02), paper, rot=(90, 0, 0), verts=16)
    # ultrasound cart
    white = _m("clwhite", (0.93, 0.94, 0.95), rough=0.4)
    dark = _m("cldark", (0.05, 0.055, 0.06), rough=0.3)
    cx, cy = MONITOR.x, MONITOR.y
    box("cl_cart", (0.55, 0.5, 0.82), (cx, cy + 0.05, 0.41), white, bevel=0.03)
    box("cl_cartdesk", (0.62, 0.55, 0.05), (cx, cy - 0.02, 0.86), white, bevel=0.01)
    box("cl_keys", (0.42, 0.22, 0.02), (cx, cy - 0.1, 0.895), dark, bevel=0.005)
    cylinder("cl_monpole", 0.025, 0.42, (cx, cy + 0.15, 1.08), grey, verts=12)
    a = math.radians(MON_ROT)
    nrm = Vector((math.sin(a), -math.cos(a), 0.0))                            # (screen normal: -Y turned by MON_ROT)
    box("cl_monitor", (MON_W + 0.05, 0.05, MON_H + 0.05), tuple(MONITOR), dark, rot=(0, 0, MON_ROT), bevel=0.01)
    sp = MONITOR + nrm * 0.027
    if screen:
        scr = decal("cl_screen", screen, MON_W, tuple(sp), rot=(90, 0, MON_ROT), emit=1.4, rough=0.3)
    else:
        scr = box("cl_screen", (MON_W, 0.002, MON_H), tuple(sp), _m("clscreenoff", (0.01, 0.01, 0.012), rough=0.15), rot=(0, 0, MON_ROT))
    # probe in its holder
    cylinder("cl_probe", 0.02, 0.12, (cx + 0.24, cy - 0.2, 0.95), white, rot=(15, 0, 0), verts=12)
    # cabinet and sink along the back wall, a stool, a poster
    wood = _m("clcab", (0.86, 0.84, 0.8), rough=0.5)
    box("cl_cabinet", (1.4, 0.55, 0.9), (-1.2, CL_D / 2 - 0.3, 0.45), wood, bevel=0.01)
    box("cl_counter", (1.45, 0.6, 0.04), (-1.2, CL_D / 2 - 0.3, 0.92), _m("clcounter", (0.95, 0.95, 0.95), rough=0.3))
    cylinder("cl_sink", 0.18, 0.02, (-1.45, CL_D / 2 - 0.32, 0.935), _m("clsteel", (0.75, 0.76, 0.78), metal=1.0, rough=0.25), verts=24)
    box("cl_wallcab", (1.4, 0.35, 0.7), (-1.2, CL_D / 2 - 0.18, 1.85), wood, bevel=0.01)
    cylinder("cl_stool", 0.2, 0.06, (0.9, 0.25, 0.55), vinyl, verts=24)
    cylinder("cl_stoolpole", 0.025, 0.5, (0.9, 0.25, 0.27), grey, verts=12)
    if decals_dir and os.path.exists(os.path.join(decals_dir, "clinic_poster.png")):
        decal("cl_poster", os.path.join(decals_dir, "clinic_poster.png"), 0.6, (0.35, CL_D / 2 - 0.005, 1.65), rot=(90, 0, 0))
    return {"table": EXAM.copy(), "top": EXAM_TOP, "monitor": MONITOR.copy(), "screen": scr, "mon_normal": nrm}


# ============================================================================ the front door (both sides)
FD_W, FD_H = 0.96, 2.1             # doorway (the door's outside face is at y = 0; inside is +y)


def front_door(decals_dir=None):
    """Your new house's front door: the facade (white siding, trim, a porch light, the house number) with the
    doorway at the origin, a hallway inside (+y: warm walls, a runner, a lamp, a coat rack) and outside (-y) the
    porch, the path, the lawn, the street and the houses across (living._door_outside). The door swings inward on
    its left hinge (key its 'rotation_euler' z: 0 shut, ~95 open). Returns a dict: hinge, porch spot, hall spot."""
    lib.world_color((0.62, 0.72, 0.85), 0.6)
    siding = nb.siding_mat()
    trim = nb.trim_mat()
    th = 0.16
    x0, x1 = -FD_W / 2, FD_W / 2
    box("fd_wall_l", (4.0, th, 3.4), (x0 - 2.0, th / 2, 1.7), siding)
    box("fd_wall_r", (4.0, th, 3.4), (x1 + 2.0, th / 2, 1.7), siding)
    box("fd_wall_t", (FD_W, th, 3.4 - FD_H), (0, th / 2, (FD_H + 3.4) / 2), siding)
    for nm, sz, lc in (("t", (FD_W + 0.3, 0.06, 0.14), (0, -0.03, FD_H + 0.07)),
                       ("l", (0.14, 0.06, FD_H), (x0 - 0.07, -0.03, FD_H / 2)), ("r", (0.14, 0.06, FD_H), (x1 + 0.07, -0.03, FD_H / 2))):
        box(f"fd_trim{nm}", sz, lc, trim)
    box("fd_eave", (8.5, 1.2, 0.2), (0, -0.45, 3.5), _m("fdeave", (0.93, 0.93, 0.92), rough=0.7))
    box("fd_roof", (8.5, 1.6, 0.12), (0, -0.4, 3.66), _m("fdroof", (0.3, 0.29, 0.31), rough=0.8), rot=(-12, 0, 0))
    lampm = _m("fdlamp", (1.0, 0.92, 0.7), emit=(1.0, 0.85, 0.55), emit_strength=2.0)
    box("fd_lampbox", (0.14, 0.12, 0.26), (x1 + 0.45, -0.07, 1.75), _m("fdlampframe", (0.08, 0.08, 0.09), rough=0.4))
    box("fd_lampglass", (0.1, 0.13, 0.2), (x1 + 0.45, -0.075, 1.75), lampm)
    if decals_dir and os.path.exists(os.path.join(decals_dir, "house_number.png")):
        decal("fd_number", os.path.join(decals_dir, "house_number.png"), 0.22, (x0 - 0.42, -0.005, 1.7), rot=(90, 0, 0), alpha=True)
    hinge = empty("fd_hinge", (x0 + 0.02, th - 0.03, 0.0)); hinge.rotation_mode = "XYZ"
    door = _m("fddoor", (0.12, 0.25, 0.42), rough=0.45)
    w, h, t = FD_W - 0.04, FD_H - 0.02, 0.05
    box("fd_door", (w, t, h), (w / 2, -t / 2, h / 2 + 0.005), door, bevel=0.006).parent = hinge
    for k, (px, pz, ph) in enumerate(((-0.2, 0.55, 0.75), (0.2, 0.55, 0.75), (-0.2, 1.48, 0.9), (0.2, 1.48, 0.9))):
        box(f"fd_doorraise{k}", (0.3, t + 0.012, ph), (w / 2 + px, -t / 2, pz), door, bevel=0.008).parent = hinge
    brass = nb._mat("brass", lambda: mat_flat("nb_brass", (0.8, 0.62, 0.25), metal=1.0, rough=0.25))
    for sy in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.032, location=(w - 0.08, -t / 2 + sy * 0.045, 1.0))
        kn = bpy.context.object; kn.name = f"fd_knob{sy}"; kn.data.materials.append(brass); kn.parent = hinge
    # the hallway inside
    hw, hd, hh = 2.2, 3.6, 2.6
    hall = _m("fdhall", (0.93, 0.88, 0.78), rough=0.85)
    plane("fd_hallfloor", (hw + 0.4, hd), (0, th + hd / 2, 0.0), nb._mat("fdhfloor", lambda: mat_tex("fd_hallfloorm", "wood_floor", scale=0.9, tint=(0.8, 0.62, 0.45))))
    plane("fd_hallceil", (hw + 0.4, hd), (0, th + hd / 2, hh), _m("fdhceil", (0.95, 0.95, 0.94), rough=0.9), rot=(180, 0, 0))
    box("fd_hall_l", (0.1, hd, hh), (-hw / 2 - 0.05, th + hd / 2, hh / 2), hall)
    box("fd_hall_r", (0.1, hd, hh), (hw / 2 + 0.05, th + hd / 2, hh / 2), hall)
    box("fd_hall_back", (hw + 0.2, 0.1, hh), (0, th + hd + 0.05, hh / 2), hall)
    plane("fd_runner", (0.9, 2.8), (0, th + 1.6, 0.004), _m("fdrunner", (0.55, 0.16, 0.14), rough=1.0))
    box("fd_table", (0.9, 0.35, 0.8), (hw / 2 - 0.2, th + 2.2, 0.4), _m("fdtable", (0.35, 0.22, 0.12), rough=0.5), bevel=0.01)
    cylinder("fd_vase", 0.07, 0.25, (hw / 2 - 0.2, th + 2.2, 0.93), _m("fdvase", (0.2, 0.45, 0.6), rough=0.3), verts=16)
    point("fd_halllamp", (0, th + 1.8, hh - 0.3), energy=70, color=(1.0, 0.85, 0.62), radius=0.3, shadow=False)
    # the facade's inside face round the doorway
    for nm, sz, lc in (("l", ((hw + 0.4) / 2 - FD_W / 2, 0.02, hh), (-((hw + 0.4) / 2 + FD_W / 2) / 2, th + 0.01, hh / 2)),
                       ("r", ((hw + 0.4) / 2 - FD_W / 2, 0.02, hh), (((hw + 0.4) / 2 + FD_W / 2) / 2, th + 0.01, hh / 2)),
                       ("t", (FD_W, 0.02, hh - FD_H), (0, th + 0.01, (hh + FD_H) / 2))):
        box(f"fd_hallin{nm}", sz, lc, hall)
    # outside: porch, path, lawn, street, houses across, sky
    living._door_outside(0.0, 0.0)
    sun_o = lib.sun(energy=3.0, rot=(50, 0, 200), color=(1.0, 0.96, 0.9), angle=3.0)
    return {"hinge": hinge, "porch": Vector((0.0, -0.75, 0.0)), "hall": Vector((0.0, th + 0.55, 0.0))}


# ============================================================================ daycare
DC_W, DC_D, DC_H = 6.4, 6.0, 3.0
DC_DOOR_X = -1.6
DC_CRIBS = [Vector((-1.9, DC_D / 2 - 0.55, 0)), Vector((0.0, DC_D / 2 - 0.55, 0)), Vector((1.9, DC_D / 2 - 0.55, 0))]


def _tile_mat(name, path, rough=0.6):
    """An image repeated across the surface (box UVs: one image per metre)."""
    m = lib.mat_image(name, path, rough=rough)
    for nd in m.node_tree.nodes:
        if nd.type == "TEX_IMAGE":
            nd.extension = "REPEAT"
    return m


def daycare(decals_dir=None):
    """The daycare playroom (see the module doc). Returns a dict: crib centres, the floor spots for sitting babies,
    the doorway."""
    lib.world_color((0.7, 0.72, 0.75), 0.25)
    wall = _m("dcwall", (0.99, 0.9, 0.6), rough=0.85)
    mat_img = os.path.join(decals_dir, "puzzle_mat.png") if decals_dir else None
    if mat_img and os.path.exists(mat_img):
        floor = nb._mat("dcfloor", lambda: _tile_mat("fam_dcfloor", mat_img, rough=0.7))
    else:
        floor = _m("dcfloorflat", (0.6, 0.75, 0.9), rough=0.7)
    door = _room("dc", DC_W, DC_D, DC_H, wall, floor, door=(DC_DOOR_X, 1.0, 2.15), uv=1.0)
    box("dc_skirt", (DC_W, 0.02, 0.15), (0, DC_D / 2 - 0.01, 0.075), _m("dcskirt", (0.35, 0.65, 0.95)))
    if decals_dir:
        p = os.path.join(decals_dir, "abc_banner.png")
        if os.path.exists(p):
            decal("dc_banner", p, 4.6, (0, DC_D / 2 - 0.005, 2.45), rot=(90, 0, 0), alpha=True)
        p = os.path.join(decals_dir, "daycare_sign.png")
        if os.path.exists(p):
            decal("dc_sign", p, 1.4, (DC_DOOR_X, -DC_D / 2 + 0.005, 2.5), rot=(90, 0, 180), alpha=True)
    for k, c in enumerate(DC_CRIBS):
        crib(f"dc_crib{k}", c, sheet=((0.98, 0.8, 0.86), (0.75, 0.9, 0.75), (0.75, 0.85, 1.0))[k])
    # toy blocks, a low table with little chairs, shelves with bins
    r = random.Random(7)
    cols = ((0.95, 0.25, 0.2), (0.2, 0.5, 0.95), (0.98, 0.8, 0.15), (0.3, 0.8, 0.35), (0.85, 0.4, 0.85))
    for k in range(9):
        x, y = r.uniform(-2.6, 2.6), r.uniform(-1.8, 1.2)
        if abs(x) < 0.7 and -0.6 < y < 1.0:
            continue
        box(f"dc_block{k}", (0.1, 0.1, 0.1), (x, y, 0.05), _m(f"dcblock{k % 5}", cols[k % 5], rough=0.5), rot=(0, 0, r.uniform(0, 90)), bevel=0.008)
    tbl = _m("dctable", (0.95, 0.95, 0.92), rough=0.5)
    box("dc_table", (1.0, 0.6, 0.04), (2.2, -1.4, 0.5), tbl, bevel=0.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cylinder(f"dc_tleg{sx}{sy}", 0.02, 0.48, (2.2 + sx * 0.44, -1.4 + sy * 0.24, 0.24), _m("dctleg", (0.3, 0.55, 0.95)), verts=10)
    for k, (cx, cy) in enumerate(((1.6, -1.4), (2.8, -1.4))):
        box(f"dc_chair{k}", (0.28, 0.28, 0.03), (cx, cy, 0.3), _m(f"dcchair{k}", cols[k + 2], rough=0.5), bevel=0.01)
        box(f"dc_chairback{k}", (0.03, 0.28, 0.25), (cx + (-0.14 if k == 0 else 0.14), cy, 0.45), _m(f"dcchair{k}", cols[k + 2], rough=0.5))
    shelf = _m("dcshelf", (0.96, 0.96, 0.94), rough=0.5)
    box("dc_shelf", (0.4, 1.8, 1.1), (-DC_W / 2 + 0.22, -0.6, 0.55), shelf, bevel=0.01)
    for k in range(6):
        box(f"dc_bin{k}", (0.32, 0.5, 0.25), (-DC_W / 2 + 0.25, -1.2 + (k % 3) * 0.6, 0.2 + (k // 3) * 0.48),
            _m(f"dcbin{k % 5}", cols[k % 5], rough=0.5), bevel=0.02)
    plane("dc_window", (1.6, 1.2), (DC_W / 2 - 0.006, 0.8, 1.6), _m("dcwin", (0.62, 0.8, 0.98), emit=(0.62, 0.8, 0.98), emit_strength=1.6), rot=(90, 0, -90))
    box("dc_winframe", (0.06, 1.7, 1.3), (DC_W / 2 - 0.02, 0.8, 1.6), nb.trim_mat())
    plane("dc_window2", (1.5, 1.1), (DC_W / 2 - 0.04, 0.8, 1.6), _m("dcwin", (0.62, 0.8, 0.98), emit=(0.62, 0.8, 0.98), emit_strength=1.6), rot=(90, 0, -90))
    area("dc_sun", (DC_W / 2 - 0.4, 0.8, 1.8), (0, 0.5, 0.4), energy=180, size=0.3, color=(1.0, 0.96, 0.88), shadow=True)
    area("dc_fill", (0, -DC_D / 2 + 0.6, 2.6), (0, 1.0, 0.6), energy=160, size=3.0, color=(1.0, 0.98, 0.94))
    area("dc_top", (0, 0.8, DC_H - 0.05), (0, 0.8, 0), energy=200, size=3.0, color=(1.0, 0.98, 0.95))
    spots = [Vector((-1.15, 0.6, 0)), Vector((0.95, 0.75, 0)), Vector((-0.2, -0.35, 0)), Vector((1.6, -0.25, 0)),
             Vector((-1.9, -0.6, 0)), Vector((0.7, -1.3, 0))]
    return {"cribs": [c.copy() for c in DC_CRIBS], "floor": spots, "door": door}


# ============================================================================ courtroom
CT_W, CT_D, CT_H = 9.0, 11.0, 4.2
BENCH = Vector((0.0, 3.9, 0.0))            # front of the judge's bench (its desk faces -Y)
BENCH_TOP = 1.32                           # desk top height (on the 0.45 platform)
JUDGE_SEAT = Vector((0.0, 4.75, 0.45 + 0.5))   # the judge's chair seat (on the platform)
JURY_X = 3.35                              # the jury box along the right wall (jurors face -X)
JURY_ROWS = ((0.0, 3.55), (0.4, 4.05))     # (platform height, x of the seat row) front and back
JURY_Y = (-0.9, 0.0, 0.9, 1.8)             # the four seats' y in each row
TABLES = {"you": Vector((-1.5, 0.6, 0.0)), "dale": Vector((1.5, 0.6, 0.0))}   # counsel tables (people sit at -Y side)


def courtroom(decals_dir=None):
    """The courtroom (see the module doc). Returns a dict: bench, judge's chair (root, spins on z), jury seats,
    counsel tables and chairs."""
    lib.world_color((0.55, 0.5, 0.45), 0.25)
    upper = _m("ctupper", (0.93, 0.88, 0.78), rough=0.85)
    floor = nb._mat("ctfloor", lambda: mat_tex("fam_ctfloor", "wood_floor", scale=0.8, tint=(0.62, 0.42, 0.28)))
    _room("ct", CT_W, CT_D, CT_H, upper, floor, ceil_rgb=(0.9, 0.87, 0.8))
    panel = nb._mat("ctpanel", lambda: mat_tex("fam_ctpanel", "wood_floor", scale=1.4, tint=(0.5, 0.3, 0.17), rot=90))
    dark = _m("ctdark", (0.22, 0.12, 0.06), rough=0.45)
    for nm, sz, lc in (("b", (CT_W, 0.04, 1.4), (0, CT_D / 2 - 0.02, 0.7)), ("l", (0.04, CT_D, 1.4), (-CT_W / 2 + 0.02, 0, 0.7)),
                       ("r", (0.04, CT_D, 1.4), (CT_W / 2 - 0.02, 0, 0.7))):
        box(f"ct_wainscot{nm}", sz, lc, panel)
    for nm, sz, lc in (("b", (CT_W, 0.07, 0.07), (0, CT_D / 2 - 0.04, 1.42)), ("l", (0.07, CT_D, 0.07), (-CT_W / 2 + 0.04, 0, 1.42)),
                       ("r", (0.07, CT_D, 0.07), (CT_W / 2 - 0.04, 0, 1.42))):
        box(f"ct_cap{nm}", sz, lc, dark)
    # the judge's bench: platform, tall desk with panels, seal on the wall behind
    box("ct_platform", (3.6, 1.6, 0.45), (BENCH.x, BENCH.y + 0.8, 0.225), dark)
    box("ct_bench", (3.4, 0.7, BENCH_TOP), (BENCH.x, BENCH.y + 0.35, BENCH_TOP / 2), panel, bevel=0.01)
    box("ct_benchtop", (3.5, 0.8, 0.05), (BENCH.x, BENCH.y + 0.35, BENCH_TOP + 0.025), dark, bevel=0.01)
    for k in range(3):
        box(f"ct_benchpanel{k}", (0.95, 0.02, 0.8), (BENCH.x - 1.1 + 1.1 * k, BENCH.y - 0.005, 0.65), dark, bevel=0.01)
    if decals_dir and os.path.exists(os.path.join(decals_dir, "court_seal.png")):
        decal("ct_seal", os.path.join(decals_dir, "court_seal.png"), 1.3, (BENCH.x, CT_D / 2 - 0.01, 2.75), rot=(90, 0, 0), alpha=True)
    # the judge's high-backed leather chair (root on the platform; spin it on z)
    leather = _m("ctleather", (0.075, 0.026, 0.02), rough=0.4)        # (deep oxblood: lighter read as pink)
    chair = empty("ct_judgechair", (JUDGE_SEAT.x, JUDGE_SEAT.y, 0.45)); chair.rotation_mode = "XYZ"
    soft_box("ct_jc_seat", (0.62, 0.6, 0.14), (0, 0, 0.5), leather, lv=1, bevel=0.025).parent = chair
    soft_box("ct_jc_back", (0.66, 0.16, 1.05), (0, 0.33, 1.05), leather, lv=1, bevel=0.025).parent = chair
    for sx in (-1, 1):
        soft_box(f"ct_jc_arm{sx}", (0.1, 0.5, 0.1), (sx * 0.34, 0.02, 0.72), leather, lv=1, bevel=0.025).parent = chair
    cylinder("ct_jc_pole", 0.04, 0.4, (0, 0, 0.22), _m("ctsteel", (0.3, 0.3, 0.32), metal=1.0, rough=0.3), verts=12).parent = chair
    # the jury box: two tiers, a panelled front rail, four chairs per row
    seats = []
    for r_, (pz, sx) in enumerate(JURY_ROWS):
        if pz > 0:
            box(f"ct_jurytier{r_}", (0.7, 4.0, pz), (sx + 0.05, 0.45, pz / 2), dark)
        for k, sy in enumerate(JURY_Y):
            soft_box(f"ct_juryseat{r_}{k}", (0.5, 0.5, 0.1), (sx, sy, pz + 0.46), leather, lv=1, bevel=0.025)
            soft_box(f"ct_juryback{r_}{k}", (0.1, 0.5, 0.55), (sx + 0.27, sy, pz + 0.78), leather, lv=1, bevel=0.025)
            box(f"ct_juryleg{r_}{k}", (0.42, 0.42, pz + 0.41), (sx, sy, (pz + 0.41) / 2), dark)
            seats.append(Vector((sx, sy, pz + 0.51)))
    box("ct_juryfront", (0.06, 4.1, 1.0), (JURY_X - 0.55, 0.45, 0.5), panel)
    box("ct_juryfronttop", (0.14, 4.15, 0.05), (JURY_X - 0.55, 0.45, 1.02), dark)
    box("ct_juryside", (1.2, 0.06, 1.0), (JURY_X + 0.05, -1.6, 0.5), panel)
    # counsel tables and chairs
    chairs = {}
    for k, (who, c) in enumerate(TABLES.items()):
        box(f"ct_table{k}", (1.9, 0.85, 0.05), (c.x, c.y, 0.76), dark, bevel=0.01)
        box(f"ct_tablemod{k}", (1.85, 0.05, 0.6), (c.x, c.y + 0.38, 0.45), panel)
        for sx in (-1, 1):
            box(f"ct_tableleg{k}{sx}", (0.06, 0.8, 0.74), (c.x + sx * 0.88, c.y, 0.37), dark)
        chairs[who] = []
        for j, dx in enumerate((-0.45, 0.45)):
            p = Vector((c.x + dx, c.y - 0.75, 0.0))
            soft_box(f"ct_chair{k}{j}", (0.5, 0.5, 0.1), (p.x, p.y, 0.46), leather, lv=1, bevel=0.025)
            soft_box(f"ct_chairback{k}{j}", (0.5, 0.1, 0.55), (p.x, p.y - 0.27, 0.78), leather, lv=1, bevel=0.025)
            box(f"ct_chairleg{k}{j}", (0.4, 0.4, 0.41), (p.x, p.y, 0.205), dark)
            chairs[who].append(Vector((p.x, p.y, 0.51)))
        box(f"ct_papers{k}", (0.3, 0.22, 0.012), (c.x - 0.3, c.y - 0.15, 0.79), _m("ctpaper", (0.96, 0.96, 0.94), rough=0.9), rot=(0, 0, 8))
    # the bar rail and the gallery
    for sx in (-1, 1):
        box(f"ct_bar{sx}", (3.4, 0.08, 0.05), (sx * 2.25, -0.95, 0.95), dark)
        for k in range(9):
            cylinder(f"ct_baluster{sx}{k}", 0.025, 0.9, (sx * 2.25 - 1.6 + k * 0.4, -0.95, 0.45), dark, verts=10)
    for r_ in range(3):
        box(f"ct_gallery{r_}", (7.6, 0.45, 0.08), (0, -2.0 - r_ * 1.0, 0.46), dark, bevel=0.01)
        box(f"ct_galleryback{r_}", (7.6, 0.06, 0.5), (0, -2.22 - r_ * 1.0, 0.75), dark)
    # tall windows on the left wall, warm lights
    for k, wy in enumerate((-2.5, 0.5, 3.0)):
        plane(f"ct_window{k}", (1.0, 2.0), (-CT_W / 2 + 0.006, wy, 2.6), _m("ctwin", (0.85, 0.9, 0.98), emit=(0.85, 0.9, 0.98), emit_strength=2.0), rot=(90, 0, 90))
        box(f"ct_winframe{k}", (0.05, 1.1, 2.1), (-CT_W / 2 + 0.02, wy, 2.6), _m("ctwinframe", (0.9, 0.88, 0.84)))
    area("ct_winlight", (-CT_W / 2 + 0.5, 0.5, 2.8), (1.0, 0.5, 0.6), energy=300, size=0.5, color=(0.95, 0.97, 1.0), shadow=True)
    area("ct_winsoft", (-CT_W / 2 + 0.5, 0.5, 2.8), (1.0, 0.5, 0.6), energy=220, size=3.0, color=(0.95, 0.97, 1.0))
    area("ct_top", (0, 1.5, CT_H - 0.1), (0, 1.5, 0), energy=600, size=4.0, color=(1.0, 0.92, 0.8))
    area("ct_fill", (0, -3.5, 2.6), (0, 2.0, 1.0), energy=220, size=3.0, color=(1.0, 0.95, 0.88))
    return {"bench": BENCH.copy(), "bench_top": BENCH_TOP, "judge_chair": chair, "judge_seat": JUDGE_SEAT.copy(),
            "jury": seats, "tables": {k: v.copy() for k, v in TABLES.items()}, "chairs": chairs}


# ============================================================================ props
def diaper_bag(name="diaperbag", rgb=(0.98, 0.62, 0.74)):
    """A pastel diaper bag: a soft rounded body, a white front pocket with a star, a long strap. Origin at the top
    of the strap (hang it from a hand or a shoulder); the bag hangs below along -Z."""
    root = empty(name)
    body = _m(f"bag{rgb}", rgb, rough=0.8)
    white = _m("bagwhite", (0.97, 0.96, 0.95), rough=0.8)
    soft_box(f"{name}_body", (0.38, 0.17, 0.3), (0, 0, -0.42), body, lv=2, bevel=0.03).parent = root
    soft_box(f"{name}_pocket", (0.26, 0.04, 0.15), (0, -0.09, -0.46), white, lv=1, bevel=0.01).parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035, location=(0, -0.112, -0.45))
    st = bpy.context.object; st.name = f"{name}_star"; st.scale = (1, 0.3, 1)
    st.data.materials.append(_m("bagstar", (1.0, 0.8, 0.2), rough=0.5)); st.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=0.17, minor_radius=0.012, location=(0, 0, -0.27), rotation=(math.radians(90), 0, 0))
    s = bpy.context.object; s.name = f"{name}_strap"; s.scale = (1.0, 1.6, 1.0)
    s.data.materials.append(body); s.parent = root
    bpy.ops.object.shade_smooth()
    return root


def sold_sign(name, loc, rot_z=0.0, img=None):
    """A realtor's yard sign: a white post and arm with a hanging SOLD panel."""
    root = empty(name, loc); root.rotation_euler = (0, 0, math.radians(rot_z))
    white = _m("signpost", (0.95, 0.95, 0.94), rough=0.5)
    box(f"{name}_post", (0.07, 0.07, 1.5), (0, 0, 0.75), white).parent = root
    box(f"{name}_arm", (0.75, 0.06, 0.06), (0.35, 0, 1.42), white).parent = root
    if img:
        d = decal(f"{name}_panel", img, 0.6, (0.4, -0.012, 1.12), rot=(90, 0, 0), rough=0.6)
        d.parent = root
        d2 = decal(f"{name}_panelback", img, 0.6, (0.4, 0.012, 1.12), rot=(90, 0, 180), rough=0.6)
        d2.parent = root
    else:
        box(f"{name}_panel", (0.6, 0.02, 0.42), (0.4, 0, 1.12), _m("signred", (0.75, 0.08, 0.08))).parent = root
    for sx in (0.15, 0.65):
        cylinder(f"{name}_hook{sx}", 0.004, 0.08, (sx, 0, 1.36), white, verts=6).parent = root
    return root


def gavel(name="gavel"):
    """A judge's gavel. Origin at the end of the handle (the grip); the head is at +Z (handle along +Z)."""
    root = empty(name)
    wood = _m("gavelwood", (0.4, 0.2, 0.08), rough=0.35)
    cylinder(f"{name}_handle", 0.014, 0.26, (0, 0, 0.13), wood, verts=12).parent = root
    cylinder(f"{name}_head", 0.038, 0.15, (0, 0, 0.27), wood, rot=(0, 90, 0), verts=20).parent = root
    for sx in (-1, 1):
        cylinder(f"{name}_band{sx}", 0.04, 0.012, (sx * 0.05, 0, 0.27), _m("gavelband", (0.8, 0.62, 0.25), metal=1.0, rough=0.3),
                 rot=(0, 90, 0), verts=20).parent = root
    return root
