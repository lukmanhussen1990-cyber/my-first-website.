"""New-world living rooms (episode 24, December 2026), in the soft clean look of the user's reference video.
living_room("yours"): pale blue-grey walls, your nice white couch against the back wall (the one Dale threatens), a
coffee table on a rug, a floor lamp, a plant, a bookshelf, two framed prints, and a window in the right wall onto the
sunny street (morning=True: low warm sun through it). living_room("apt"): the new city apartment - bare warm-white
walls, light floor, moving boxes, and a big window in the back wall onto the city skyline.
Room axes as in rooms.py: centred on the origin, back wall at y = +D/2, the camera usually looking +Y."""
import bpy, math, os, random
from mathutils import Vector
import lib
from lib import empty, mat_flat, mat_tex, box, plane, cylinder, area, point, decal
import neighborhood as nb

W, D, H = 5.0, 5.0, 2.7
BACK = D / 2
COUCH = Vector((-0.2, BACK - 0.5, 0.0))      # couch centre on the floor, seat facing -Y
SEAT_Z = 0.47                                # top of the seat cushions
WIN_Y, WIN_Z = (-0.6, 0.9), (0.85, 2.2)      # window in the right wall (yours)


def fabric(rgb, key):
    def make():
        m = bpy.data.materials.new(f"lv_fabric_{key}"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = 0.95
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 260.0
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
        return m
    return nb._mat(f"fabric{key}{rgb}", make)


def _soft_box(name, size, loc, mat, parent=None, rot=(0, 0, 0), lv=2):
    """A cushion: a box with a bevel and subdivision, so its edges are round and soft."""
    o = box(name, size, loc, mat, rot=rot, bevel=min(size) * 0.22)
    md = o.modifiers.new("soft", "SUBSURF"); md.levels = 0; md.render_levels = lv
    for p in o.data.polygons:
        p.use_smooth = True
    if parent is not None:
        o.parent = parent
    return o


def couch(name="couch", loc=COUCH, rgb=(0.9, 0.88, 0.84), pillows=((0.2, 0.36, 0.7), (0.85, 0.6, 0.15))):
    """Three-seat couch, front toward -Y, origin on the floor under the middle of the seat. Seat top at SEAT_Z."""
    root = empty(name, loc)
    fm = fabric(rgb, name)
    wood = nb._mat("lvleg", lambda: mat_flat("lv_leg", (0.25, 0.16, 0.09), rough=0.4))
    _soft_box(f"{name}_base", (2.3, 0.92, 0.24), (0, 0.0, 0.2), fm, parent=root)
    for k, x in enumerate((-0.72, 0.0, 0.72)):
        _soft_box(f"{name}_seat{k}", (0.72, 0.78, 0.16), (x, -0.05, SEAT_Z - 0.08), fm, parent=root)
        _soft_box(f"{name}_back{k}", (0.72, 0.24, 0.5), (x, 0.33, SEAT_Z + 0.22), fm, parent=root, rot=(-8, 0, 0))
    for s in (-1, 1):
        _soft_box(f"{name}_arm{s}", (0.22, 0.92, 0.62), (s * 1.24, 0.0, 0.39), fm, parent=root)
        for yy in (-0.38, 0.38):
            cylinder(f"{name}_leg{s}{yy}", 0.025, 0.09, (s * 1.25, yy, 0.045), wood, verts=12).parent = root
    for k, (rgb_p, x, rz) in enumerate(((pillows[0], -0.86, 12), (pillows[1], 0.88, -10))):
        _soft_box(f"{name}_pillow{k}", (0.42, 0.14, 0.42), (x, 0.2, SEAT_Z + 0.2), fabric(rgb_p, f"pil{k}"), parent=root,
                  rot=(-14, 0, rz))
    return root


def phone(name="phone", screen=None, lit=True):
    """A smartphone lying flat, screen up (a decal image when given). Origin at its centre, long side along Y."""
    root = empty(name, (0, 0, 0))
    box(f"{name}_body", (0.075, 0.155, 0.008), (0, 0, 0.004), nb._mat("phonebody", lambda: mat_flat("lv_phone", (0.05, 0.05, 0.06), rough=0.25)), bevel=0.003).parent = root
    if screen:
        s = decal(f"{name}_screen", screen, 0.068, (0, 0, 0.0085), rot=(0, 0, 0), emit=1.6 if lit else 0.0, rough=0.15)
        s.parent = root
    return root


def coffee_table(name="ctable", loc=(0, 0, 0)):
    root = empty(name, loc)
    wood = nb._mat("lvoak", lambda: mat_tex("lv_oak", "wood_floor", scale=1.2, tint=(1.0, 0.85, 0.68)))
    box(f"{name}_top", (1.15, 0.62, 0.045), (0, 0, 0.42), wood, bevel=0.008).parent = root
    blk = nb._mat("lvblk", lambda: mat_flat("lv_black", (0.04, 0.04, 0.045), rough=0.4))
    for sx in (-1, 1):
        for sy in (-1, 1):
            cylinder(f"{name}_leg{sx}{sy}", 0.018, 0.4, (sx * 0.5, sy * 0.24, 0.2), blk, verts=12).parent = root
    return root, 0.4425


def moving_box(name, loc, size=(0.55, 0.42, 0.4), rot_z=0.0, label=None, open_top=False):
    cb = nb._mat("cardboard", lambda: mat_flat("lv_cardboard", (0.62, 0.44, 0.26), rough=0.9))
    tape = nb._mat("tape", lambda: mat_flat("lv_tape", (0.72, 0.58, 0.36), rough=0.4))
    root = empty(name, loc); root.rotation_euler = (0, 0, math.radians(rot_z))
    box(f"{name}_b", size, (0, 0, size[2] / 2), cb, bevel=0.004).parent = root
    if not open_top:
        box(f"{name}_tape", (0.06, size[1] + 0.004, 0.004), (0, 0, size[2] + 0.001), tape).parent = root
    if label:
        d = decal(f"{name}_label", label, size[0] * 0.62, (0, -size[1] / 2 - 0.002, size[2] * 0.55), rot=(90, 0, 0), rough=0.9)
        d.parent = root
    return root


def _street_window(x, y0, y1, z0, z1, morning=False):
    """Window in the right wall (x): white frame and mullions, no glass; outside, a sunny street backdrop."""
    t = nb.trim_mat()
    cy, cz, w, h = (y0 + y1) / 2, (z0 + z1) / 2, y1 - y0, z1 - z0
    for nm, sz, lc in (("t", (0.16, w + 0.14, 0.08), (x - 0.02, cy, z1 + 0.04)), ("b", (0.24, w + 0.2, 0.06), (x - 0.05, cy, z0 - 0.03)),
                       ("l", (0.16, 0.07, h), (x - 0.02, y0 - 0.035, cz)), ("r", (0.16, 0.07, h), (x - 0.02, y1 + 0.035, cz)),
                       ("m", (0.05, 0.04, h), (x - 0.02, cy, cz)), ("h", (0.05, w, 0.04), (x - 0.02, cy, cz + 0.12))):
        box(f"lv_wf{nm}", sz, lc, t)
    ox = x + 3.0
    sky = nb._mat("lvsky", lambda: mat_flat("lv_sky", (0.62, 0.8, 0.98), emit=(0.62, 0.8, 0.98), emit_strength=2.2))
    plane("lv_outside", (14, 7), (ox + 2.0, cy, 2.0), sky, rot=(90, 0, -90))
    house = nb._mat("lvnext", lambda: mat_flat("lv_nexthouse", (0.93, 0.9, 0.84), rough=0.9))
    box("lv_nexthouse", (0.2, 5.0, 3.2), (ox + 1.2, cy - 1.0, 1.4), house)
    box("lv_nextroof", (0.25, 5.4, 0.5), (ox + 1.18, cy - 1.0, 3.1), nb._mat("lvnextroof", lambda: mat_flat("lv_nextroof", (0.32, 0.3, 0.32), rough=0.8)))
    win = nb._mat("lvnextwin", lambda: mat_flat("lv_nextwin", (0.35, 0.45, 0.55), rough=0.2))
    for k, wy in enumerate((cy - 0.4, cy - 2.2)):
        plane(f"lv_nextwin{k}", (0.6, 0.75), (ox + 1.09, wy, 1.6), win, rot=(90, 0, -90))
    hedge = nb._mat("lvhedge", lambda: mat_flat("lv_hedge", (0.16, 0.36, 0.12), rough=0.9))
    box("lv_hedge", (0.6, 9.0, 1.1), (ox - 0.6, cy, 0.3), hedge, bevel=0.2)
    if morning:
        area("lv_sunbeam", (x + 1.6, cy - 0.5, cz + 1.0), (x - 2.0, cy + 0.4, 0.4), energy=300, size=1.4,
             color=(1.0, 0.82, 0.58), shadow=True)
    else:
        area("lv_sunbeam", (x + 1.6, cy - 0.3, cz + 0.6), (x - 2.0, cy, 0.8), energy=240, size=1.2,
             color=(1.0, 0.95, 0.88), shadow=True)


def living_room(style="yours", morning=False, decals_dir=None, skyline=None):
    """The living room (see the module doc). Returns a dict: couch root, seat height, coffee table top, window."""
    lib.world_color((0.62, 0.66, 0.74), 0.25)
    out = {}
    T = 0.12
    if style == "yours":
        wall = nb._mat("lvwall", lambda: mat_flat("lv_wall", (0.78, 0.8, 0.84), rough=0.9))
        floor = nb._mat("lvfloor", lambda: mat_tex("lv_floor", "wood_floor", scale=0.9, tint=(0.85, 0.72, 0.6)))
    else:
        wall = nb._mat("lvwallapt", lambda: mat_flat("lv_wallapt", (0.92, 0.9, 0.86), rough=0.9))
        floor = nb._mat("lvfloorapt", lambda: mat_tex("lv_floorapt", "wood_floor", scale=0.9, tint=(1.0, 0.9, 0.78)))
    plane("lv_floor", (W, D), (0, 0, 0), floor)
    plane("lv_ceil", (W, D), (0, 0, H), nb._mat("lvceil", lambda: mat_flat("lv_ceil", (0.94, 0.94, 0.93), rough=0.9)), rot=(180, 0, 0))
    box("lv_left", (T, D, H), (-W / 2 - T / 2, 0, H / 2), wall)
    box("lv_front", (W + 2 * T, T, H), (0, -D / 2 - T / 2, H / 2), wall)
    base = nb.trim_mat()
    if style == "yours":
        box("lv_back", (W + 2 * T, T, H), (0, BACK + T / 2, H / 2), wall)
        y0, y1 = WIN_Y; z0, z1 = WIN_Z; x = W / 2 + T / 2
        for nm, sz, lc in (("rb", (T, D, z0), (x, 0, z0 / 2)), ("rt", (T, D, H - z1), (x, 0, (z1 + H) / 2)),
                           ("rf", (T, y0 + D / 2, z1 - z0), (x, (-D / 2 + y0) / 2, (z0 + z1) / 2)),
                           ("rk", (T, D / 2 - y1, z1 - z0), (x, (y1 + D / 2) / 2, (z0 + z1) / 2))):
            box(f"lv_{nm}", sz, lc, wall)
        _street_window(W / 2, y0, y1, z0, z1, morning=morning)
        cur = nb._mat("lvcurtain", lambda: mat_flat("lv_curtain", (0.93, 0.9, 0.82), rough=0.95))
        for s, yy in ((-1, y0 - 0.28), (1, y1 + 0.28)):
            _soft_box(f"lv_curtain{s}", (0.07, 0.36, 2.3), (W / 2 - 0.14, yy, 1.2), cur, lv=1)
        out["couch"] = couch("couch", COUCH)
        ct, top = coffee_table("ctable", (COUCH.x, COUCH.y - 1.2, 0)); out["table"] = ct; out["table_top"] = top
        plane("lv_rug", (2.8, 1.9), (COUCH.x, COUCH.y - 1.05, 0.004), nb._mat("lvrug", lambda: mat_flat("lv_rugm", (0.62, 0.56, 0.5), rough=1.0)))
        # floor lamp, plant, bookshelf, prints
        lx = COUCH.x + 1.62
        cylinder("lv_lampbase", 0.14, 0.02, (lx, BACK - 0.35, 0.01), nb._mat("lvlampm", lambda: mat_flat("lv_lampmetal", (0.1, 0.1, 0.1), metal=0.6, rough=0.3)), verts=24)
        cylinder("lv_lamppole", 0.012, 1.45, (lx, BACK - 0.35, 0.74), nb._mat("lvlampm", lambda: None), verts=10)
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.22, radius2=0.16, depth=0.28, location=(lx, BACK - 0.35, 1.55))
        sh = bpy.context.object; sh.name = "lv_lampshade"
        sh.data.materials.append(nb._mat("lvshade", lambda: mat_flat("lv_shade", (1.0, 0.95, 0.85), rough=0.8, emit=(1.0, 0.85, 0.6), emit_strength=1.5)))
        point("lv_lamplight", (lx, BACK - 0.35, 1.5), energy=40, color=(1.0, 0.8, 0.55), radius=0.15)
        lib.model("potted_plant_02", (COUCH.x - 1.75, BACK - 0.35, 0), rot_z=20, scale=1.0, name="lv_plant")
        shelf = nb._mat("lvshelf", lambda: mat_flat("lv_shelf", (0.93, 0.93, 0.9), rough=0.5))
        sxx = -W / 2 + 0.2
        box("lv_bookcase", (0.36, 1.1, 1.9), (sxx, -0.6, 0.95), shelf)
        r = random.Random(5)
        cols = [(0.7, 0.15, 0.12), (0.15, 0.3, 0.6), (0.9, 0.75, 0.3), (0.2, 0.45, 0.3), (0.85, 0.85, 0.82), (0.3, 0.2, 0.15)]
        for row, z in enumerate((0.42, 0.85, 1.28, 1.7)):
            box(f"lv_shelfboard{row}", (0.34, 1.06, 0.02), (sxx + 0.01, -0.6, z - 0.02), shelf)
            yy = -1.1
            while yy < -0.15:
                bw = r.uniform(0.03, 0.06); bh = r.uniform(0.22, 0.32)
                box(f"lv_book{row}_{yy:.2f}", (0.22, bw, bh), (sxx + 0.04, yy + bw / 2, z + bh / 2), mat_flat(f"lv_bookm", r.choice(cols), rough=0.6))
                yy += bw + r.uniform(0.0, 0.01)
        frame = nb._mat("lvframe", lambda: mat_flat("lv_framem", (0.08, 0.08, 0.08), rough=0.4))
        for k, (px, cols2) in enumerate(((COUCH.x - 0.55, ((0.85, 0.45, 0.3), (0.95, 0.85, 0.6), (0.3, 0.45, 0.6))),
                                         (COUCH.x + 0.55, ((0.3, 0.55, 0.5), (0.95, 0.9, 0.8), (0.85, 0.65, 0.25))))):
            box(f"lv_print{k}", (0.62, 0.025, 0.8), (px, BACK - 0.015, 1.62), frame)
            box(f"lv_printmat{k}", (0.54, 0.01, 0.72), (px, BACK - 0.03, 1.62), mat_flat("lv_printpaper", (0.95, 0.94, 0.92), rough=0.9))
            for j, c in enumerate(cols2):                           # an abstract print: three soft colour blocks
                box(f"lv_printblk{k}{j}", (0.36 - j * 0.08, 0.008, 0.18), (px + (j - 1) * 0.04, BACK - 0.036, 1.4 + j * 0.2), mat_flat("lv_printink", c, rough=0.9))
        out["window"] = (W / 2, WIN_Y, WIN_Z)
    else:                                                          # the new apartment: a big window onto the skyline
        x0, x1, z0, z1 = -1.6, 1.6, 0.45, 2.45
        wy = BACK + T / 2
        for nm, sz, lc in (("bl", (x0 + W / 2 + T, T, H), ((-W / 2 - T + x0) / 2, wy, H / 2)), ("br", (W / 2 + T - x1, T, H), ((x1 + W / 2 + T) / 2, wy, H / 2)),
                           ("bb", (x1 - x0, T, z0), ((x0 + x1) / 2, wy, z0 / 2)), ("bt", (x1 - x0, T, H - z1), ((x0 + x1) / 2, wy, (z1 + H) / 2))):
            box(f"lv_{nm}", sz, lc, wall)
        box("lv_right", (T, D, H), (W / 2 + T / 2, 0, H / 2), wall)
        blk = nb._mat("lvmull", lambda: mat_flat("lv_mullion", (0.12, 0.12, 0.13), rough=0.4, metal=0.5))
        for k in range(5):
            box(f"lv_mull{k}", (0.05, 0.08, z1 - z0), (x0 + k * (x1 - x0) / 4, BACK, (z0 + z1) / 2), blk)
        for z in (z0, z1, z0 + 0.62):
            box(f"lv_mullh{z:.2f}", (x1 - x0, 0.08, 0.05), ((x0 + x1) / 2, BACK, z), blk)
        if skyline:
            skyline()
        area("lv_citylight", (0, BACK - 0.4, 1.6), (0, -1.0, 1.0), energy=260, size=3.0, color=(1.0, 0.92, 0.82), shadow=True)
        dd = decals_dir or ""
        for k, (nm, lc, rz, sz, lab) in enumerate((("mb0", (-1.2, 0.9, 0), 12, (0.55, 0.42, 0.4), "box_kitchen.png"),
                                                    ("mb1", (-1.25, 0.95, 0.4), -6, (0.5, 0.4, 0.36), None),
                                                    ("mb2", (1.3, 1.1, 0), -18, (0.6, 0.45, 0.42), "box_secret.png"),
                                                    ("mb3", (0.9, 0.3, 0), 25, (0.5, 0.4, 0.38), "box_stuff.png"),
                                                    ("mb4", (-0.5, 1.5, 0), 4, (0.45, 0.38, 0.34), None))):
            moving_box(f"lv_{nm}", lc, size=sz, rot_z=rz, label=os.path.join(dd, lab) if lab else None)
    for nm, sz, lc in (("bb_left", (0.02, D, 0.1), (-W / 2 + 0.01, 0, 0.05)), ("bb_back", (W, 0.02, 0.1), (0, BACK - 0.01, 0.05))):
        box(f"lv_{nm}", sz, lc, base)
    cylinder("lv_ceillamp", 0.25, 0.06, (0, 0, H - 0.03), nb._mat("lvceillamp", lambda: mat_flat("lv_ceillampm", (1, 1, 0.97), emit=(1, 0.96, 0.88), emit_strength=2.5)), verts=32)
    point("lv_ceilglow", (0, 0, H - 0.25), energy=45, color=(1.0, 0.92, 0.8), radius=0.3, shadow=True)
    area("lv_fill", (0, -D / 2 + 0.5, 2.3), (0, BACK, 0.9), energy=110, size=3.0, color=(1.0, 0.97, 0.93))
    return out


# ============================================================================ Dale's living room (episode 25)
DALE_COUCH = Vector((-0.2, BACK - 0.5, 0.0))  # same spot as yours; Dale sits on its right-hand seat (x + 0.72)
DALE_SEAT = Vector((DALE_COUCH.x + 0.72, DALE_COUCH.y - 0.08, 0.0))   # where Dale's hips go (seat_on point)
DALE_TABLE = Vector((-0.45, DALE_COUCH.y - 1.25, 0.0))               # coffee table, off to the left of Dale's seat
DOOR_X, DOOR_W, DOOR_H = 0.95, 0.95, 2.15                              # the front door, in the front wall (y = -D/2)


def _door_outside(x, y):
    """What you see through Dale's front door (the camera inside, looking -Y): his porch, the front path, the lawn,
    the street and the houses across, under a bright sky; a sun-like light from outside floods in."""
    con = nb.concrete_mat()
    box("dl_porch", (2.6, 1.6, 0.06), (x, y - 0.8, -0.03), con)
    box("dl_step", (1.4, 0.35, 0.18), (x, y - 1.75, -0.12), con)
    plane("dl_lawn", (40, 18), (x, y - 10.0, -0.2), nb._mat("dllawn", lambda: mat_tex("dl_lawnm", "grass_ground", scale=0.3, tint=(0.5, 0.62, 0.32))), uv_scale=0.3)
    plane("dl_path", (1.2, 6.0), (x, y - 4.9, -0.19), nb.walk_mat())
    plane("dl_road", (60, 7.0), (x, y - 13.5, -0.19), nb.road_mat())
    hedge = nb._mat("dlhedge", lambda: mat_flat("dl_hedge", (0.17, 0.36, 0.13), rough=0.9))
    for k, xx in enumerate((x - 3.2, x + 3.2)):
        box(f"dl_hedge{k}", (3.6, 0.7, 1.1), (xx, y - 2.6, 0.3), hedge, bevel=0.2)
    across = nb._mat("dlacross", lambda: mat_flat("dl_acrossm", (0.86, 0.9, 0.95), rough=0.9))
    box("dl_across", (9.0, 0.3, 5.2), (x, y - 20.0, 2.2), across)
    box("dl_acrossroof", (9.6, 0.4, 0.8), (x, y - 19.9, 5.0), nb._mat("dlroof", lambda: mat_flat("dl_roofm", (0.3, 0.29, 0.31), rough=0.8)))
    win = nb._mat("dlwin", lambda: mat_flat("dl_winm", (0.32, 0.42, 0.52), rough=0.2))
    for k, (wx, wz) in enumerate(((-2.6, 1.3), (2.6, 1.3), (-2.6, 3.6), (0.0, 3.6), (2.6, 3.6))):
        plane(f"dl_acrosswin{k}", (1.0, 1.2), (x + wx, y - 19.84, wz), win, rot=(90, 0, 0))
    plane("dl_acrossdoor", (0.95, 2.1), (x, y - 19.84, 0.85), nb.door_mat(), rot=(90, 0, 0))
    sky = nb._mat("dlsky", lambda: mat_flat("dl_sky", (0.62, 0.8, 0.98), emit=(0.62, 0.8, 0.98), emit_strength=2.2))
    plane("dl_sky", (60, 30), (x, y - 26.0, 8.0), sky, rot=(90, 0, 0))
    area("dl_daylight", (x + 0.6, y - 2.2, 2.6), (x - 0.4, y + 2.0, 0.6), energy=420, size=1.3, color=(1.0, 0.95, 0.86), shadow=True)


def _front_door(x, y):
    """Dale's front door, inside face white with four raised panels and a brass knob. Its origin is the bottom
    inner edge (the threshold): rotation_euler.x = -90 lays it flat into the room (kicked in)."""
    root = empty("dl_door", (x, y, 0.0))
    w, h, t = DOOR_W - 0.03, DOOR_H - 0.02, 0.05
    white = nb._mat("dldoorw", lambda: mat_flat("dl_doorwhite", (0.93, 0.93, 0.91), rough=0.45))
    box("dl_doorpanel", (w, t, h), (0, -t / 2, h / 2 + 0.005), white, bevel=0.006).parent = root
    for k, (px, pz, ph) in enumerate(((-0.2, 0.55, 0.75), (0.2, 0.55, 0.75), (-0.2, 1.48, 0.9), (0.2, 1.48, 0.9))):
        box(f"dl_doorraise{k}", (0.3, 0.012, ph), (px, 0.004, pz), white, bevel=0.008).parent = root
    brass = nb._mat("brass", lambda: mat_flat("nb_brass", (0.8, 0.62, 0.25), metal=1.0, rough=0.25))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.034, location=(x + w * 0.38, y + 0.05, 1.0))
    kn = bpy.context.object; kn.name = "dl_doorknob"; kn.data.materials.append(brass)
    kn.parent = root; kn.matrix_parent_inverse = root.matrix_world.inverted()
    cylinder("dl_doorbolt", 0.022, 0.02, (w * 0.38, 0.012, 1.25), brass, rot=(90, 0, 0), verts=16).parent = root
    return root


def dale_room(decals_dir=None):
    """Dale's living room (episode 25): dusty-pink walls, a deep green velvet couch with pink pillows against the back
    wall and your photo above it (a lipstick heart on the glass), a coffee table off to one side, a knitting basket,
    a floor lamp and a plant; a window in the right wall onto the sunny street, and his front door in the front wall
    (x = DOOR_X), facing the couch. Returns a dict: couch, table, table_top, door (kickable), window."""
    lib.world_color((0.66, 0.6, 0.62), 0.25)
    out = {}
    T = 0.12
    wall = nb._mat("dlwall", lambda: mat_flat("dl_wall", (0.8, 0.6, 0.6), rough=0.9))
    floor = nb._mat("lvfloor", lambda: mat_tex("lv_floor", "wood_floor", scale=0.9, tint=(0.85, 0.72, 0.6)))
    plane("dl_floor", (W, D), (0, 0, 0), floor)
    plane("dl_ceil", (W, D), (0, 0, H), nb._mat("lvceil", lambda: mat_flat("lv_ceil", (0.94, 0.94, 0.93), rough=0.9)), rot=(180, 0, 0))
    box("dl_left", (T, D, H), (-W / 2 - T / 2, 0, H / 2), wall)
    box("dl_back", (W + 2 * T, T, H), (0, BACK + T / 2, H / 2), wall)
    fy = -D / 2 - T / 2                                                    # the front wall, with the door opening
    x0, x1 = DOOR_X - DOOR_W / 2, DOOR_X + DOOR_W / 2
    box("dl_frontl", (x0 + W / 2 + T, T, H), ((x0 - W / 2 - T) / 2, fy, H / 2), wall)
    box("dl_frontr", (W / 2 + T - x1, T, H), ((x1 + W / 2 + T) / 2, fy, H / 2), wall)
    box("dl_frontt", (DOOR_W, T, H - DOOR_H), (DOOR_X, fy, (DOOR_H + H) / 2), wall)
    trim = nb.trim_mat()
    for nm, sz, lc in (("l", (0.09, 0.03, DOOR_H + 0.07), (x0 - 0.045, -D / 2 + 0.015, (DOOR_H + 0.07) / 2)),
                       ("r", (0.09, 0.03, DOOR_H + 0.07), (x1 + 0.045, -D / 2 + 0.015, (DOOR_H + 0.07) / 2)),
                       ("t", (DOOR_W + 0.18, 0.03, 0.09), (DOOR_X, -D / 2 + 0.015, DOOR_H + 0.045))):
        box(f"dl_casing{nm}", sz, lc, trim)
    y0, y1 = WIN_Y; z0, z1 = WIN_Z; x = W / 2 + T / 2                       # right wall with the window (as yours)
    for nm, sz, lc in (("rb", (T, D, z0), (x, 0, z0 / 2)), ("rt", (T, D, H - z1), (x, 0, (z1 + H) / 2)),
                       ("rf", (T, y0 + D / 2, z1 - z0), (x, (-D / 2 + y0) / 2, (z0 + z1) / 2)),
                       ("rk", (T, D / 2 - y1, z1 - z0), (x, (y1 + D / 2) / 2, (z0 + z1) / 2))):
        box(f"dl_{nm}", sz, lc, wall)
    _street_window(W / 2, y0, y1, z0, z1)
    cur = nb._mat("dlcurtain", lambda: mat_flat("dl_curtain", (0.62, 0.16, 0.24), rough=0.95))
    for s, yy in ((-1, y0 - 0.28), (1, y1 + 0.28)):
        _soft_box(f"dl_curtain{s}", (0.07, 0.36, 2.3), (W / 2 - 0.14, yy, 1.2), cur, lv=1)
    out["door"] = _front_door(DOOR_X, -D / 2)
    _door_outside(DOOR_X, -D / 2 - T)
    out["couch"] = couch("dcouch", DALE_COUCH, rgb=(0.1, 0.24, 0.17), pillows=((0.9, 0.5, 0.62), (0.95, 0.78, 0.45)))
    ct, top = coffee_table("dtable", DALE_TABLE); out["table"] = ct; out["table_top"] = top
    plane("dl_rug", (2.9, 2.0), (DALE_COUCH.x, DALE_COUCH.y - 1.1, 0.004), nb._mat("dlrug", lambda: mat_flat("dl_rugm", (0.55, 0.2, 0.22), rough=1.0)))
    plane("dl_rugin", (2.6, 1.7), (DALE_COUCH.x, DALE_COUCH.y - 1.1, 0.006), nb._mat("dlrugin", lambda: mat_flat("dl_ruginm", (0.86, 0.78, 0.66), rough=1.0)))
    lx = DALE_COUCH.x + 1.62                                               # floor lamp right of the couch
    lm = nb._mat("lvlampm", lambda: mat_flat("lv_lampmetal", (0.1, 0.1, 0.1), metal=0.6, rough=0.3))
    cylinder("dl_lampbase", 0.14, 0.02, (lx, BACK - 0.35, 0.01), lm, verts=24)
    cylinder("dl_lamppole", 0.012, 1.45, (lx, BACK - 0.35, 0.74), lm, verts=10)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.22, radius2=0.16, depth=0.28, location=(lx, BACK - 0.35, 1.55))
    sh = bpy.context.object; sh.name = "dl_lampshade"
    sh.data.materials.append(nb._mat("dlshade", lambda: mat_flat("dl_shade", (1.0, 0.86, 0.86), rough=0.8, emit=(1.0, 0.75, 0.62), emit_strength=1.5)))
    point("dl_lamplight", (lx, BACK - 0.35, 1.5), energy=40, color=(1.0, 0.78, 0.6), radius=0.15)
    lib.model("potted_plant_02", (DALE_COUCH.x - 1.75, BACK - 0.35, 0), rot_z=20, scale=1.0, name="dl_plant")
    if decals_dir:                                                         # your photo, framed in gold, above the couch
        gold = nb._mat("dlgold", lambda: mat_flat("dl_goldm", (0.85, 0.62, 0.22), metal=1.0, rough=0.3))
        box("dl_frame", (0.78, 0.04, 0.96), (DALE_COUCH.x, BACK - 0.02, 1.68), gold, bevel=0.012)
        decal("dl_portrait", os.path.join(decals_dir, "portrait_you.png"), 0.64, (DALE_COUCH.x, BACK - 0.045, 1.68),
              rot=(90, 0, 0), rough=0.35)
    bk = empty("dl_basket", (DALE_COUCH.x - 1.5, DALE_COUCH.y - 0.35, 0))   # knitting basket with yarn balls
    wick = nb._mat("dlwicker", lambda: mat_flat("dl_wickerm", (0.55, 0.38, 0.2), rough=0.9))
    cylinder("dl_basketbody", 0.2, 0.26, (0, 0, 0.13), wick, verts=24).parent = bk
    for k, (dx, dy, c) in enumerate(((-0.06, 0.03, (0.8, 0.15, 0.2)), (0.07, -0.02, (0.95, 0.85, 0.7)), (0.0, 0.08, (0.85, 0.45, 0.6)))):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.075, location=(dx, dy, 0.28), segments=16, ring_count=10)
        b = bpy.context.object; b.name = f"dl_yarn{k}"; b.data.materials.append(yarn_mat(c, f"b{k}")); b.parent = bk
        bpy.ops.object.shade_smooth()
    for nm, sz, lc in (("bb_left", (0.02, D, 0.1), (-W / 2 + 0.01, 0, 0.05)), ("bb_back", (W, 0.02, 0.1), (0, BACK - 0.01, 0.05))):
        box(f"dl_{nm}", sz, lc, trim)
    cylinder("dl_ceillamp", 0.25, 0.06, (0, 0, H - 0.03), nb._mat("lvceillamp", lambda: mat_flat("lv_ceillampm", (1, 1, 0.97), emit=(1, 0.96, 0.88), emit_strength=2.5)), verts=32)
    point("dl_ceilglow", (0, 0, H - 0.25), energy=45, color=(1.0, 0.92, 0.8), radius=0.3, shadow=True)
    area("dl_fill", (0, -D / 2 + 0.5, 2.3), (0, BACK, 0.9), energy=110, size=3.0, color=(1.0, 0.95, 0.93))
    out["window"] = (W / 2, WIN_Y, WIN_Z)
    return out


def yarn_mat(rgb, key):
    """Wool: soft colour with a fine wavy stripe (the strands) and a fuzzy bump."""
    def make():
        m = bpy.data.materials.new(f"lv_yarn_{key}"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 28.0; wv.inputs["Distortion"].default_value = 6.0
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        mx.inputs[6].default_value = (*[c * 0.7 for c in rgb], 1); mx.inputs[7].default_value = (*rgb, 1)
        nt.links.new(wv.outputs["Fac"], mx.inputs["Factor"]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.4
        nt.links.new(wv.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
        b.inputs["Roughness"].default_value = 1.0
        return m
    return nb._mat(f"yarn{key}{rgb}", make)
