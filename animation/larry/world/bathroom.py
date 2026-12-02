"""New-world bathrooms (episode 24, December 2026), in the soft clean look of the user's reference video.
bathroom(): your bathroom ("yours": white subway tiles, mint walls) or the new city apartment's ("apt": sage tiles,
warm white walls) - the toilet against the back wall facing -Y (the camera's usual side), a roll on a chrome stand
beside it and a pyramid of spare rolls on the shelf above, the sink, mirror and toothbrush cup on the right wall, the
bath with its shower curtain on the left, a frosted window, a towel, a bath mat. Options: a bidet seat with a
control panel, tally marks all over the back wall (opaque, painted into the wall itself: no transparent decal), a
hole in the ceiling above the toilet with the sky showing through, and a second toilet beside the first.
toilet() builds the toilet alone (porcelain bowl lofted from ellipses, seat, raised lid, tank, flush lever).
Room axes as in rooms.py: centred on the origin, back wall at y = +D/2, camera usually looking +Y."""
import bpy, bmesh, math, os, random
from mathutils import Vector
import lib
from lib import empty, mat_flat, box, plane, cylinder, area, point, decal
import neighborhood as nb

W, D, H = 2.8, 3.2, 2.5
BACK = D / 2
TOILET = Vector((0.0, BACK - 0.37, 0.0))     # floor point under the seat centre
TOILET2 = Vector((1.05, BACK - 0.37, 0.0))   # the second toilet (apartment, the last shot)
SEAT_Z = 0.42                                # top of the seat
TILE_Z = 1.22                                # top of the tiles on the walls
STYLES = {
    "yours": dict(tile=(0.93, 0.93, 0.91), grout=(0.62, 0.64, 0.64), paint=(0.62, 0.8, 0.72), floor=(0.82, 0.84, 0.86),
                  towel=(0.32, 0.56, 0.86), curtain=(0.95, 0.95, 0.96), stripe=(0.45, 0.68, 0.9), mat=(0.95, 0.75, 0.55)),
    "apt": dict(tile=(0.5, 0.6, 0.55), grout=(0.85, 0.86, 0.84), paint=(0.9, 0.87, 0.82), floor=(0.3, 0.31, 0.33),
                towel=(0.93, 0.93, 0.9), curtain=(0.82, 0.84, 0.86), stripe=(0.55, 0.6, 0.65), mat=(0.4, 0.5, 0.48)),
}


# ============================================================================ materials
def porcelain():
    return nb._mat("porcelain", lambda: mat_flat("bt_porcelain", (0.93, 0.93, 0.92), rough=0.07))


def chrome():
    return nb._mat("btchrome", lambda: mat_flat("bt_chrome", (0.85, 0.86, 0.88), metal=1.0, rough=0.12))


def paper_mat():
    return nb._mat("tpaper", lambda: mat_flat("bt_paper", (0.97, 0.97, 0.95), rough=0.95))


def core_mat():
    return nb._mat("tpcore", lambda: mat_flat("bt_core", (0.55, 0.4, 0.26), rough=0.9))


def water_mat():
    return nb._mat("btwater", lambda: mat_flat("bt_water", (0.55, 0.75, 0.85), rough=0.03,
                                               emit=(0.3, 0.5, 0.6), emit_strength=0.25))


def tiles_mat(tile, grout, key, scale=6.6, offset=0.5, row=0.5, width=0.5):
    """Subway / floor tiles: brick texture on the world-size UVs (one UV unit = 1 m), glossy glaze, grout bump."""
    def make():
        m = bpy.data.materials.new(f"bt_tiles_{key}"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord")
        br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = offset
        br.inputs["Color1"].default_value = (*tile, 1)
        br.inputs["Color2"].default_value = (*[c * 0.96 for c in tile], 1)
        br.inputs["Mortar"].default_value = (*grout, 1)
        br.inputs["Scale"].default_value = scale
        br.inputs["Mortar Size"].default_value = 0.012
        br.inputs["Mortar Smooth"].default_value = 0.3
        br.inputs["Brick Width"].default_value = width
        br.inputs["Row Height"].default_value = row
        nt.links.new(tc.outputs["UV"], br.inputs["Vector"])
        nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
        rr = nt.nodes.new("ShaderNodeMapRange")                       # glossy glaze, matte grout
        rr.inputs["To Min"].default_value = 0.65; rr.inputs["To Max"].default_value = 0.12
        nt.links.new(br.outputs["Fac"], rr.inputs["Value"]); nt.links.new(rr.outputs[0], b.inputs["Roughness"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.invert = True
        nt.links.new(br.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
        return m
    return nb._mat(f"tiles{key}{tile}", make)


def paint_mat(rgb):
    return nb._mat(f"btpaint{rgb}", lambda: mat_flat("bt_paint", rgb, rough=0.85))


# ============================================================================ toilet
def _loft(name, rings, mat, nseg=48, cap_first=False, cap_last=False, closed=False, parent=None, sub=2):
    """A smooth surface through elliptical rings: rings = [(z, ax, ay, cy)] (centre x 0); closed joins the last ring
    back to the first (a ring-shaped solid, like the seat)."""
    bm = bmesh.new()
    loops = []
    for (z, ax, ay, cy) in rings:
        loops.append([bm.verts.new((ax * math.cos(2 * math.pi * k / nseg), cy + ay * math.sin(2 * math.pi * k / nseg), z))
                      for k in range(nseg)])
    pairs = list(zip(loops, loops[1:])) + ([(loops[-1], loops[0])] if closed else [])
    for a, b in pairs:
        for k in range(nseg):
            bm.faces.new((a[k], a[(k + 1) % nseg], b[(k + 1) % nseg], b[k]))
    if cap_first:
        bm.faces.new(list(reversed(loops[0])))
    if cap_last:
        bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); lib.scene().collection.objects.link(o)
    me.materials.append(mat)
    if sub:
        md = o.modifiers.new("smooth", "SUBSURF"); md.levels = 0; md.render_levels = sub
    if parent is not None:
        o.parent = parent
    return o


def tp_roll(name, loc=(0, 0, 0), axis="X", tail=0.0, parent=None):
    """A toilet roll (radius 6 cm, 11 cm wide) with its cardboard core; tail > 0 lets a sheet hang down from the
    front. Origin at the roll's centre; axis X (on a holder) or Z (standing)."""
    root = empty(name, loc)
    if parent is not None:
        root.parent = parent; root.location = Vector(loc)
    rot = (0, 90, 0) if axis == "X" else (0, 0, 0)
    cylinder(f"{name}_paper", 0.06, 0.11, (0, 0, 0), paper_mat(), rot=rot, verts=32).parent = root
    cylinder(f"{name}_core", 0.022, 0.114, (0, 0, 0), core_mat(), rot=rot, verts=20).parent = root
    cylinder(f"{name}_hole", 0.017, 0.116, (0, 0, 0), nb._mat("tphole", lambda: mat_flat("bt_hole", (0.05, 0.04, 0.03), rough=1.0)),
             rot=rot, verts=16).parent = root
    if tail > 0:
        s = plane(f"{name}_tail", (0.105, tail), (0, -0.061, -tail / 2), paper_mat(), rot=(90, 0, 0))
        s.parent = root
    return root


def toilet(name="toilet", loc=TOILET, rot_z=0.0, bidet=False, lid="up"):
    """The toilet, front toward -Y (turned by rot_z), origin on the floor under the seat centre. Returns
    (root, info) - info: seat height, the bidet's big button (local) and nozzle (local) when bidet=True."""
    root = empty(name, loc); root.rotation_euler = (0, 0, math.radians(rot_z))
    pm = porcelain()
    _loft(f"{name}_bowl", [(0.0, 0.115, 0.15, 0.06), (0.06, 0.105, 0.14, 0.06), (0.16, 0.115, 0.16, 0.045),
                           (0.26, 0.155, 0.21, 0.015), (0.34, 0.183, 0.243, 0.0), (0.383, 0.19, 0.253, 0.0),
                           (0.394, 0.176, 0.24, 0.0), (0.389, 0.152, 0.207, -0.005), (0.34, 0.13, 0.175, -0.012),
                           (0.27, 0.085, 0.11, -0.03), (0.245, 0.06, 0.075, -0.035)],
          pm, cap_first=True, cap_last=True, parent=root)
    _loft(f"{name}_water", [(0.25, 0.064, 0.08, -0.035), (0.25, 0.0, 0.0, -0.035)], water_mat(), parent=root, sub=0)
    top = SEAT_Z + (0.022 if bidet else 0.0)
    seat_m = pm
    _loft(f"{name}_seat", [(0.396, 0.19, 0.254, 0.0), (top, 0.186, 0.25, 0.0), (top, 0.124, 0.168, -0.01),
                           (0.396, 0.128, 0.172, -0.01)], seat_m, closed=True, parent=root)
    box(f"{name}_tank", (0.46, 0.2, 0.4), (0, 0.305, 0.585), pm, bevel=0.025).parent = root
    box(f"{name}_tanklid", (0.485, 0.225, 0.035), (0, 0.305, 0.8), pm, bevel=0.012).parent = root
    cylinder(f"{name}_flushbase", 0.018, 0.012, (-0.165, 0.2, 0.735), chrome(), rot=(90, 0, 0), verts=16).parent = root
    box(f"{name}_flush", (0.065, 0.014, 0.018), (-0.2, 0.192, 0.735), chrome(), bevel=0.005).parent = root
    if lid == "up":
        hinge = empty(f"{name}_lidhinge", (0, 0.245, top + 0.012)); hinge.parent = root
        hinge.location = (0, 0.245, top + 0.012); hinge.rotation_euler = (math.radians(-101), 0, 0)
        _loft(f"{name}_lid", [(0.0, 0.0, 0.0, -0.25), (0.0, 0.188, 0.25, -0.25), (0.024, 0.186, 0.246, -0.25),
                              (0.026, 0.0, 0.0, -0.25)], pm, parent=hinge)
    info = {"seat_z": top}
    if bidet:                                                       # control panel on the right of the seat
        panel = box(f"{name}_panel", (0.085, 0.3, 0.07), (0.235, 0.0, top - 0.02), pm, bevel=0.02); panel.parent = root
        cols = [(0.15, 0.4, 0.95), (0.95, 0.45, 0.6), (0.9, 0.9, 0.9), (0.2, 0.75, 0.35)]
        for k, c in enumerate(cols):
            cylinder(f"{name}_btn{k}", 0.011, 0.012, (0.235, 0.09 - k * 0.04, top + 0.018),
                     mat_flat(f"bt_btn{k}", c, rough=0.3, emit=c, emit_strength=0.4), verts=16).parent = root
        big = (0.235, -0.1, top + 0.02)
        cylinder(f"{name}_bigbtn", 0.024, 0.02, big, mat_flat("bt_bigbtn", (0.9, 0.06, 0.05), rough=0.25,
                                                               emit=(0.9, 0.06, 0.05), emit_strength=0.5), verts=24).parent = root
        cylinder(f"{name}_nozzle", 0.012, 0.06, (0, 0.11, 0.33), chrome(), rot=(35, 0, 0), verts=12).parent = root
        info["button"] = Vector(big) + Vector((0, 0, 0.012))
        info["nozzle"] = Vector((0, 0.08, 0.34))
    return root, info


def tp_stand(name, loc, parent=None):
    """Chrome stand beside the toilet with a roll on it (a sheet hanging down)."""
    root = empty(name, loc)
    cylinder(f"{name}_base", 0.09, 0.012, (0, 0, 0.006), chrome(), verts=28).parent = root
    cylinder(f"{name}_pole", 0.011, 0.66, (0, 0, 0.34), chrome(), verts=12).parent = root
    cylinder(f"{name}_arm", 0.008, 0.14, (-0.06, 0, 0.6), chrome(), rot=(0, 90, 0), verts=10).parent = root
    tp_roll(f"{name}_roll", (-0.07, 0, 0.6), axis="X", tail=0.12, parent=root)
    return root


# ============================================================================ the room
def _ceiling(hole=False):
    cm = nb._mat("btceil", lambda: mat_flat("bt_ceil", (0.95, 0.95, 0.94), rough=0.9))
    if not hole:
        plane("bt_ceil", (W, D), (0, 0, H), cm, rot=(180, 0, 0))
        return
    hx0, hx1, hy0, hy1 = -0.38, 0.4, BACK - 0.85, BACK - 0.1          # the hole above the toilet
    for nm, (a0, b0, a1, b1) in (("l", (-W / 2, -D / 2, hx0, D / 2)), ("r", (hx1, -D / 2, W / 2, D / 2)),
                                 ("f", (hx0, -D / 2, hx1, hy0)), ("b", (hx0, hy1, hx1, D / 2))):
        plane(f"bt_ceil{nm}", (a1 - a0, b1 - b0), ((a0 + a1) / 2, (b0 + b1) / 2, H), cm, rot=(180, 0, 0))
    r = random.Random(11)
    plaster = nb._mat("plaster", lambda: mat_flat("bt_plaster", (0.9, 0.89, 0.86), rough=1.0))
    for k in range(26):                                             # jagged broken edge
        side = k % 4
        t = r.uniform(0, 1)
        x = hx0 + t * (hx1 - hx0) if side < 2 else (hx0 if side == 2 else hx1)
        y = (hy0 if side == 0 else hy1) if side < 2 else hy0 + t * (hy1 - hy0)
        box(f"bt_jag{k}", (r.uniform(0.06, 0.16), r.uniform(0.04, 0.1), r.uniform(0.02, 0.05)),
            (x, y, H - 0.01), plaster, rot=(r.uniform(-25, 25), r.uniform(-25, 25), r.uniform(0, 90)))
    dark = nb._mat("attic", lambda: mat_flat("bt_attic", (0.16, 0.11, 0.07), rough=1.0))
    cx, cy, w, d, dp = (hx0 + hx1) / 2, (hy0 + hy1) / 2, hx1 - hx0, hy1 - hy0, 0.9
    for nm, sz, lc in (("w0", (0.03, d, dp), (hx0 - 0.015, cy, H + dp / 2)), ("w1", (0.03, d, dp), (hx1 + 0.015, cy, H + dp / 2)),
                       ("w2", (w, 0.03, dp), (cx, hy0 - 0.015, H + dp / 2)), ("w3", (w, 0.03, dp), (cx, hy1 + 0.015, H + dp / 2))):
        box(f"bt_shaft{nm}", sz, lc, dark)
    for k in range(2):                                              # joists across the shaft
        box(f"bt_joist{k}", (0.05, d + 0.1, 0.16), (hx0 + (k + 1) * w / 3, cy, H + 0.12), dark)
    sky = nb._mat("btsky", lambda: mat_flat("bt_sky", (0.5, 0.72, 0.98), emit=(0.5, 0.72, 0.98), emit_strength=2.5))
    plane("bt_holesky", (2.0, 2.0), (cx, cy, H + dp + 0.05), sky, rot=(180, 0, 0))
    area("bt_holelight", (cx, cy, H + 0.6), (cx, cy, 0.5), energy=180, size=0.6, color=(0.85, 0.92, 1.0), shadow=True)
    for k in range(9):                                              # plaster chunks on the floor
        box(f"bt_debris{k}", (r.uniform(0.03, 0.09),) * 2 + (r.uniform(0.015, 0.03),),
            (cx + r.uniform(-0.7, 0.7), cy - r.uniform(0.35, 1.0), 0.012), plaster, rot=(0, 0, r.uniform(0, 90)))


def bathroom(style="yours", bidet=False, tally=False, hole=False, second=False, door_open=True, decals_dir=None):
    """The bathroom (see the module doc). Returns a dict: toilet root and info, the second toilet's, the sink's
    toothbrush cup position, the mirror centre, the door hinge."""
    st = STYLES[style]
    lib.world_color((0.62, 0.66, 0.72), 0.25)
    T = 0.1
    tl = tiles_mat(st["tile"], st["grout"], f"wall{style}", scale=6.6, row=0.5, width=0.5)
    fl = tiles_mat(st["floor"], (0.5, 0.52, 0.54) if style == "yours" else (0.85, 0.85, 0.83), f"floor{style}",
                   scale=3.6, offset=0.0, row=1.0, width=1.0)
    pt = paint_mat(st["paint"])
    plane("bt_floor", (W, D), (0, 0, 0), fl)
    _ceiling(hole)
    # walls: tiles up to TILE_Z, paint above; the back wall's paint can carry the tally marks
    for nm, sz, lc in (("back", (W + 2 * T, T, None), (0, BACK + T / 2)), ("front", (W + 2 * T, T, None), (0, -D / 2 - T / 2)),
                       ("left", (T, D, None), (-W / 2 - T / 2, 0)), ("right", (T, D, None), (W / 2 + T / 2, 0))):
        if nm == "front" and door_open:
            continue
        box(f"bt_{nm}_tile", (sz[0], sz[1], TILE_Z), (lc[0], lc[1], TILE_Z / 2), tl)
        box(f"bt_{nm}_paint", (sz[0], sz[1], H - TILE_Z), (lc[0], lc[1], (TILE_Z + H) / 2), pt)
    if door_open:                                                   # front wall with an open doorway on the right
        dx0, dx1, dh = 0.25, 1.1, 2.05
        fy = -D / 2 - T / 2
        for nm, sz, lc in (("fl", (dx0 + W / 2 + T, T, None), ((-W / 2 - T + dx0) / 2, fy)), ("fr", (W / 2 + T - dx1, T, None), ((dx1 + W / 2 + T) / 2, fy))):
            box(f"bt_{nm}_tile", (sz[0], sz[1], TILE_Z), (lc[0], lc[1], TILE_Z / 2), tl)
            box(f"bt_{nm}_paint", (sz[0], sz[1], H - TILE_Z), (lc[0], lc[1], (TILE_Z + H) / 2), pt)
        box("bt_ft_paint", (dx1 - dx0, T, H - dh), ((dx0 + dx1) / 2, fy, (dh + H) / 2), pt)
        hinge = empty("bt_doorhinge", (dx1, -D / 2, 0)); hinge.rotation_euler = (0, 0, math.radians(-115))
        box("bt_door", (dx1 - dx0 - 0.02, 0.04, dh - 0.01), (-(dx1 - dx0) / 2, -0.02, dh / 2),
            nb._mat("btdoor", lambda: mat_flat("bt_doorm", (0.95, 0.95, 0.93), rough=0.4)), bevel=0.008).parent = hinge
        plane("bt_hall", (3, 3), ((dx0 + dx1) / 2, -D / 2 - 1.6, 0), nb._mat("hallfloor", lambda: lib.mat_tex("bt_hallfloor", "wood_floor", scale=0.9, tint=(0.85, 0.72, 0.6))))
        box("bt_hallwall", (3, 0.1, H), ((dx0 + dx1) / 2, -D / 2 - 2.6, H / 2), paint_mat((0.7, 0.76, 0.84)))
    else:
        hinge = None
    if tally:                                                       # made by ep24/make_decals.py (Pillow)
        img = os.path.join(decals_dir or lib.SCRATCH, f"tally_{style}.png")
        decal("bt_tally", img, W, (0, BACK - 0.004, (TILE_Z + 0.03 + H) / 2 - 0.0), rot=(90, 0, 0), rough=0.85)
    trim = nb.trim_mat()
    box("bt_tilecap", (W, 0.025, 0.03), (0, BACK - 0.012, TILE_Z), trim)
    for s in (-1, 1):
        box(f"bt_tilecap{s}", (0.025, D, 0.03), (s * (W / 2 - 0.012), 0, TILE_Z), trim)
    # the toilet(s), the roll stand, the shelf of spare rolls
    troot, tinfo = toilet("toilet", TOILET, bidet=bidet)
    tp_stand("bt_tpstand", (TOILET.x - 0.42, BACK - 0.3, 0))     # on the left: the right side is where you stand
    out = {"toilet": troot, "toilet_info": tinfo, "door": hinge}
    if second:
        r2, i2 = toilet("toilet2", TOILET2)
        out.update(toilet2=r2, toilet2_info=i2)
    wood = nb._mat("btshelf", lambda: mat_flat("bt_shelf", (0.55, 0.38, 0.22), rough=0.5))
    box("bt_shelf", (0.62, 0.17, 0.025), (TOILET.x, BACK - 0.085, 1.5), wood)
    k = 0
    for row, n_ in enumerate((3, 2, 1)):
        for j in range(n_):
            tp_roll(f"bt_spare{k}", (TOILET.x + (j - (n_ - 1) / 2) * 0.125, BACK - 0.09, 1.5125 + 0.055 + row * 0.11), axis="Z")
            k += 1
    # the sink, the mirror, the toothbrush cup (right wall)
    sx, sy = W / 2 - 0.27, 0.15
    cab = nb._mat(f"btcab{style}", lambda: mat_flat("bt_cab", (0.93, 0.93, 0.9) if style == "yours" else (0.25, 0.3, 0.33), rough=0.45))
    box("bt_vanity", (0.5, 0.82, 0.8), (sx, sy, 0.4), cab, bevel=0.01)
    box("bt_counter", (0.54, 0.86, 0.04), (sx, sy, 0.82), nb._mat("btcounter", lambda: mat_flat("bt_counterm", (0.9, 0.9, 0.88), rough=0.2)), bevel=0.006)
    _loft("bt_basin", [(0.842, 0.17, 0.23, 0.0), (0.846, 0.15, 0.21, 0.0), (0.8, 0.12, 0.17, 0.0), (0.77, 0.06, 0.08, 0.0)],
          porcelain(), cap_last=True, sub=1).location = (sx - 0.02, sy, 0)
    bpy.data.objects["bt_basin"].rotation_euler = (0, 0, math.radians(90))
    cylinder("bt_tapneck", 0.014, 0.2, (sx + 0.19, sy, 0.94), chrome(), verts=16)
    cylinder("bt_tapspout", 0.012, 0.12, (sx + 0.14, sy, 1.03), chrome(), rot=(0, 90, 0), verts=16)
    mir = nb._mat("btmirror", lambda: mat_flat("bt_mirror", (0.72, 0.78, 0.82), metal=1.0, rough=0.04))
    box("bt_mirror", (0.02, 0.62, 0.78), (W / 2 - 0.012, sy, 1.55), mir)
    for nm, sz, lc in (("t", (0.03, 0.68, 0.03), (W / 2 - 0.015, sy, 1.955)), ("b", (0.03, 0.68, 0.03), (W / 2 - 0.015, sy, 1.145)),
                       ("l", (0.03, 0.03, 0.84), (W / 2 - 0.015, sy - 0.325, 1.55)), ("r", (0.03, 0.03, 0.84), (W / 2 - 0.015, sy + 0.325, 1.55))):
        box(f"bt_mirframe{nm}", sz, lc, trim)
    cupp = Vector((sx + 0.12, sy - 0.32, 0.84))
    cylinder("bt_cup", 0.034, 0.1, cupp + Vector((0, 0, 0.05)), nb._mat("btcup", lambda: mat_flat("bt_cupm", (0.3, 0.7, 0.75), rough=0.25)), verts=24)
    for k, (c, tilt) in enumerate((((0.15, 0.45, 0.95), 12), ((0.95, 0.35, 0.45), -10))):
        tb = toothbrush(f"bt_brush{k}", c)
        tb.location = cupp + Vector((0.01 * (1 - 2 * k), 0, 0.04)); tb.rotation_euler = (math.radians(tilt), math.radians(-tilt * 0.6), 0)
    out["cup"] = cupp
    # the bath and its shower curtain (left wall)
    bx_, by_ = -W / 2 + 0.38, BACK - 0.98
    box("bt_tub", (0.76, 1.66, 0.56), (bx_, by_, 0.28), porcelain(), bevel=0.03)
    box("bt_tubin", (0.6, 1.5, 0.02), (bx_, by_, 0.555), nb._mat("tubin", lambda: mat_flat("bt_tubin", (0.86, 0.88, 0.9), rough=0.15)))
    cylinder("bt_rod", 0.012, 1.7, (-W / 2 + 0.76, by_, 2.02), chrome(), rot=(90, 0, 0), verts=12)
    _curtain("bt_curtain", (-W / 2 + 0.76, BACK - 0.06, 2.0), length=0.95, drop=1.45, rgb=st["curtain"], stripe=st["stripe"])
    plane("bt_bathmat", (0.75, 0.48), (-W / 2 + 0.85, by_ - 0.25, 0.006), nb._mat(f"bathmat{style}", lambda: mat_flat("bt_bathmatm", st["mat"], rough=1.0)), rot=(0, 0, 90))
    # window (frosted, opaque glow), towel, ceiling light, a plant
    wx, wz = -0.85, 1.88
    plane("bt_window", (0.55, 0.6), (wx, BACK - 0.008, wz), nb._mat("frost", lambda: mat_flat("bt_frost", (0.92, 0.95, 1.0), emit=(0.9, 0.95, 1.0), emit_strength=1.6)), rot=(90, 0, 0))
    for nm, sz, lc in (("t", (0.65, 0.04, 0.05), (wx, BACK - 0.02, wz + 0.325)), ("b", (0.7, 0.07, 0.04), (wx, BACK - 0.035, wz - 0.32)),
                       ("l", (0.05, 0.04, 0.6), (wx - 0.3, BACK - 0.02, wz)), ("r", (0.05, 0.04, 0.6), (wx + 0.3, BACK - 0.02, wz)),
                       ("m", (0.025, 0.03, 0.6), (wx, BACK - 0.015, wz))):
        box(f"bt_winframe{nm}", sz, lc, trim)
    tx = 0.92 if not second else -0.42
    cylinder("bt_towelbar", 0.01, 0.55, (tx, BACK - 0.06, 1.32), chrome(), rot=(0, 90, 0), verts=10)
    towel = nb._mat(f"towel{style}", lambda: mat_flat("bt_towel", st["towel"], rough=1.0))
    if not second:
        box("bt_towel", (0.42, 0.035, 0.62), (tx, BACK - 0.075, 1.02), towel, bevel=0.012)
    cylinder("bt_ceillamp", 0.16, 0.05, (0, 0.0, H - 0.025), nb._mat("btlamp", lambda: mat_flat("bt_lampm", (1, 1, 0.97), emit=(1, 0.95, 0.85), emit_strength=3.0)), verts=32)
    if not second:
        lib.model("potted_plant_01", (W / 2 - 0.2, BACK - 0.2, 0), rot_z=30, scale=0.55, name="bt_plant")
    # light: warm ceiling lamp, cool window light, soft fill from the door side
    point("bt_lamp", (0, 0.0, H - 0.25), energy=70, color=(1.0, 0.88, 0.72), radius=0.3, shadow=True)
    area("bt_winlight", (wx, BACK - 0.3, wz), (wx + 0.4, 0, 0.6), energy=40, size=0.6, color=(0.85, 0.92, 1.0))
    area("bt_fill", (0.4, -D / 2 + 0.3, 2.2), (0, BACK, 0.8), energy=70, size=1.8, color=(1.0, 0.97, 0.92))
    return out


def _curtain(name, top, length=0.95, drop=1.45, rgb=(0.95, 0.95, 0.96), stripe=(0.45, 0.68, 0.9), folds=0.12):
    """Pleated shower curtain hanging from the rod: top = (x, y_start, z), runs toward -Y for `length`."""
    x0, y0, z0 = top
    nu, nv = 64, 8
    bm = bmesh.new()
    vs = [[bm.verts.new((x0 + 0.035 * math.sin(2 * math.pi * (u / nu) * length / folds), y0 - length * u / nu, z0 - drop * v / nv))
           for v in range(nv + 1)] for u in range(nu + 1)]
    for u in range(nu):
        for v in range(nv):
            f = bm.faces.new((vs[u][v], vs[u + 1][v], vs[u + 1][v + 1], vs[u][v + 1])); f.smooth = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    uv = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = ((y0 - co.y) * 6.0, co.z)
    o = bpy.data.objects.new(name, me); lib.scene().collection.objects.link(o)
    m = bpy.data.materials.new(f"{name}_m"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_profile = "SAW"; wv.inputs["Scale"].default_value = 1.0; wv.inputs["Distortion"].default_value = 0.0
    wv.bands_direction = "X"
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.72
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs[6].default_value = (*rgb, 1); mx.inputs[7].default_value = (*stripe, 1)
    nt.links.new(tc.outputs["UV"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Fac"], gt.inputs[0])
    nt.links.new(gt.outputs[0], mx.inputs["Factor"]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    me.materials.append(m)
    sol = o.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.004
    return o


def toothbrush(name, rgb, parent=None):
    """A toothbrush, handle along +Z from the origin, bristles at the top facing -Y."""
    root = empty(name, (0, 0, 0))
    if parent is not None:
        root.parent = parent
    h = nb._mat(f"brush{rgb}", lambda: mat_flat("bt_brushm", rgb, rough=0.3))
    box(f"{name}_handle", (0.013, 0.008, 0.17), (0, 0, 0.085), h, bevel=0.003).parent = root
    box(f"{name}_head", (0.012, 0.01, 0.03), (0, -0.001, 0.18), h, bevel=0.003).parent = root
    box(f"{name}_bristles", (0.011, 0.012, 0.026), (0, -0.011, 0.18), nb._mat("bristle", lambda: mat_flat("bt_bristle", (0.96, 0.96, 0.98), rough=0.8))).parent = root
    return root
