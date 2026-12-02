"""New-world interiors (December 2026), in the look of the user's reference video: soft, clean rooms lit by lamps and
a window. bedroom(): a bedroom in three styles - "yours" (light blue-grey walls, blue duvet with a white band),
"hotel" (beige, dark headboard, painting, TV, room number on the door) and "theirs" (Larry and Dale's: pink walls,
red pillows, framed photos of you) - with a real window in the right wall (can open, can be boarded up), an optional
hole in the floor, a double or single bed, and a door in the front wall that can swing open onto a corridor.
Room axes: the room is centred on the origin, the camera usually looks +Y; the bed's head is against the back wall."""
import bpy, math, os, random
from mathutils import Vector
import lib
from lib import empty, mat_flat, mat_tex, box, plane, cylinder, area, point, decal, key_loc, key_rot
import neighborhood as nb

W, D, H = 4.4, 4.8, 2.7            # room width (x), depth (y), height
BACK = D / 2                        # back wall y
BED = Vector((0.4, BACK - 1.1, 0))  # bed centre on the floor (double bed)
WIN = (-0.85, 0.25, 0.8, 2.1)       # window opening in the right wall: y0, y1, z0, z1
DOOR_X, DOOR_W, DOOR_H = -1.3, 0.92, 2.08
HOLE = (-1.55, -1.25, -0.6, -0.3)   # floor hole x0, y0, x1, y1 (beside the bed, toward the camera)
STYLES = {
    "yours": dict(wall=(0.7, 0.76, 0.84), duvet=(0.1, 0.28, 0.62), band=True, head=(0.78, 0.8, 0.83), floor_tint=(0.85, 0.72, 0.6)),
    "hotel": dict(wall=(0.86, 0.78, 0.64), duvet=(0.93, 0.92, 0.9), band=False, head=(0.25, 0.15, 0.08), floor_tint=(0.6, 0.48, 0.38)),
    "theirs": dict(wall=(0.95, 0.66, 0.76), duvet=(0.86, 0.16, 0.3), band=False, head=(0.95, 0.9, 0.92), floor_tint=(0.85, 0.72, 0.6),
                   pillow=(0.9, 0.12, 0.22)),
}


def _wall_mat(rgb):
    """Smooth painted walls (the reference's rooms are clean and plain; the plaster texture read as dirty)."""
    return nb._mat(f"rwall{rgb}", lambda: mat_flat("rm_wall", rgb, rough=0.88))


def _floor(tint, hole=None):
    m = nb._mat(f"rfloor{tint}", lambda: mat_tex("rm_floor", "wood_floor", scale=0.9, tint=tint))
    if not hole:
        plane("rm_floor", (W, D), (0, 0, 0), m, uv_scale=1.0)
        return
    x0, y0, x1, y1 = hole
    wood = nb._mat("broken", lambda: mat_flat("rm_broken", (0.4, 0.27, 0.17), rough=0.8))
    for nm, (a0, b0, a1, b1) in (("l", (-W / 2, -D / 2, x0, D / 2)), ("r", (x1, -D / 2, W / 2, D / 2)),
                                 ("f", (x0, -D / 2, x1, y0)), ("b", (x0, y1, x1, D / 2))):
        plane(f"rm_floor{nm}", (a1 - a0, b1 - b0), ((a0 + a1) / 2, (b0 + b1) / 2, 0), m, uv_scale=1.0)
    pit = nb._mat("pit", lambda: mat_flat("rm_pit", (0.035, 0.026, 0.02), rough=1.0))
    cx, cy, dp = (x0 + x1) / 2, (y0 + y1) / 2, 2.2                  # an open pit under the hole: dark joists and dirt
    for nm, sz, lc in (("w0", (0.05, y1 - y0 + 0.1, dp), (x0 - 0.025, cy, -dp / 2)), ("w1", (0.05, y1 - y0 + 0.1, dp), (x1 + 0.025, cy, -dp / 2)),
                       ("w2", (x1 - x0 + 0.1, 0.05, dp), (cx, y0 - 0.025, -dp / 2)), ("w3", (x1 - x0 + 0.1, 0.05, dp), (cx, y1 + 0.025, -dp / 2)),
                       ("bot", (x1 - x0 + 0.1, y1 - y0 + 0.1, 0.05), (cx, cy, -dp))):
        box(f"rm_pit{nm}", sz, lc, pit)
    for k in range(3):                                              # joists seen through the hole
        box(f"rm_joist{k}", (x1 - x0 + 0.1, 0.06, 0.2), (cx, y0 + (k + 0.5) * (y1 - y0) / 3, -0.13), wood)
    r = random.Random(4)
    for k in range(5):                                              # splintered boards around the hole
        bx = x0 + r.uniform(0, x1 - x0); by = (y0 if k % 2 else y1) + r.uniform(-0.05, 0.05)
        box(f"rm_splinter{k}", (r.uniform(0.15, 0.35), 0.09, 0.025), (bx, by, 0.02), wood, rot=(r.uniform(-15, 15), r.uniform(-20, 20), r.uniform(-30, 30)))


def _walls(rgb, door_open=None, corridor=False):
    """Back, left and front (with a doorway) walls; the right wall with the window opening. Returns the door hinge."""
    wall = _wall_mat(rgb)
    T = 0.12
    box("rm_back", (W + 2 * T, T, H), (0, BACK + T / 2, H / 2), wall, uv_scale=1.0)
    box("rm_left", (T, D, H), (-W / 2 - T / 2, 0, H / 2), wall, uv_scale=1.0)
    y0, y1, z0, z1 = WIN
    x = W / 2 + T / 2
    for nm, sz, lc in (("rb", (T, D, z0), (x, 0, z0 / 2)), ("rt", (T, D, H - z1), (x, 0, (z1 + H) / 2)),
                       ("rf", (T, y0 + D / 2, z1 - z0), (x, (-D / 2 + y0) / 2, (z0 + z1) / 2)),
                       ("rk", (T, D / 2 - y1, z1 - z0), (x, (y1 + D / 2) / 2, (z0 + z1) / 2))):
        box(f"rm_{nm}", sz, lc, wall, uv_scale=1.0)
    dx0, dx1 = DOOR_X - DOOR_W / 2, DOOR_X + DOOR_W / 2
    fy = -D / 2 - T / 2
    for nm, sz, lc in (("fl", (dx0 + W / 2 + T, T, H), ((-W / 2 - T + dx0) / 2, fy, H / 2)),
                       ("fr", (W / 2 + T - dx1, T, H), ((dx1 + W / 2 + T) / 2, fy, H / 2)),
                       ("ft", (DOOR_W, T, H - DOOR_H), (DOOR_X, fy, (DOOR_H + H) / 2))):
        box(f"rm_{nm}", sz, lc, wall, uv_scale=1.0)
    t = nb.trim_mat()
    for nm, sz, lc in (("dt", (DOOR_W + 0.18, 0.04, 0.09), (DOOR_X, -D / 2 + 0.02, DOOR_H + 0.045)),
                       ("dl", (0.09, 0.04, DOOR_H), (dx0 - 0.045, -D / 2 + 0.02, DOOR_H / 2)),
                       ("dr", (0.09, 0.04, DOOR_H), (dx1 + 0.045, -D / 2 + 0.02, DOOR_H / 2))):
        box(f"rm_{nm}", sz, lc, t)
    hinge = empty("rm_doorhinge", (dx1, -D / 2 + 0.02, 0)); hinge.rotation_mode = "XYZ"
    dm = nb._mat("rmdoor", lambda: mat_flat("rm_doorm", (0.9, 0.9, 0.88), rough=0.4))
    box("rm_door", (DOOR_W - 0.02, 0.045, DOOR_H - 0.01), (-DOOR_W / 2, 0, DOOR_H / 2), dm, bevel=0.01).parent = hinge
    brass = nb._mat("brass", lambda: mat_flat("nb_brass", (0.8, 0.62, 0.25), metal=1.0, rough=0.25))
    for s in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.03, location=(-DOOR_W + 0.1, s * 0.05, 1.0))
        k = bpy.context.object; k.data.materials.append(brass); k.parent = hinge
    box("rm_keyhole", (0.03, 0.06, 0.05), (-DOOR_W + 0.1, 0, 0.9), brass).parent = hinge
    if door_open:
        f0, f1 = door_open
        for f, a in ((1, 0), (f0, 0), (f1, -100)):
            hinge.rotation_euler = (0, 0, math.radians(a)); hinge.keyframe_insert("rotation_euler", frame=f)
    if corridor:                                                   # hotel corridor outside the door
        cm = nb._mat("corr", lambda: mat_flat("rm_corridor", (0.75, 0.62, 0.45), rough=0.9))
        carpet = nb._mat("carpet", lambda: mat_flat("rm_carpet", (0.35, 0.08, 0.08), rough=1.0))
        plane("rm_corr_floor", (8, 2.4), (DOOR_X, -D / 2 - 1.3, 0), carpet)
        box("rm_corr_wall", (8, 0.1, H), (DOOR_X, -D / 2 - 2.5, H / 2), cm)
        plane("rm_corr_ceil", (8, 2.4), (DOOR_X, -D / 2 - 1.3, H), nb._mat("rceil", lambda: mat_flat("rm_ceil", (0.92, 0.92, 0.9), rough=0.9)), rot=(180, 0, 0))
        point("rm_corr_light", (DOOR_X, -D / 2 - 1.3, H - 0.3), energy=120, color=(1.0, 0.85, 0.65), radius=0.3, shadow=True)
    return hinge


def _window(night, open_frames=None, boards=None):
    """Sash window in the right wall: frame, upper and lower sash (the lower one slides up), the view outside
    (night sky with a moon and tree shapes, or a daylight sky with a hedge), and boards nailed across: boards="all", or
    a list of frames at which each board appears (hammered on one by one)."""
    y0, y1, z0, z1 = WIN
    x = W / 2
    t = nb.trim_mat()
    cy, cz, w, h = (y0 + y1) / 2, (z0 + z1) / 2, y1 - y0, z1 - z0
    for nm, sz, lc in (("t", (0.18, w + 0.16, 0.09), (x - 0.02, cy, z1 + 0.04)), ("b", (0.24, w + 0.2, 0.07), (x - 0.05, cy, z0 - 0.03)),
                       ("l", (0.18, 0.08, h), (x - 0.02, y0 - 0.04, cz)), ("r", (0.18, 0.08, h), (x - 0.02, y1 + 0.04, cz))):
        box(f"rm_wf{nm}", sz, lc, t)
    glass = nb._mat("winglass", lambda: mat_flat("rm_winglass", (0.6, 0.7, 0.8), rough=0.05, alpha=0.18))
    sashes = []
    for k, (zz, xo) in enumerate(((cz + h / 4, 0.04), (cz - h / 4, -0.0))):
        s = empty(f"rm_sash{k}", (x - 0.06 + xo, cy, zz))
        for nm, sz, lc in (("t", (0.05, w, 0.05), (0, 0, h / 4 - 0.025)), ("b", (0.05, w, 0.05), (0, 0, -h / 4 + 0.025)),
                           ("l", (0.05, 0.05, h / 2), (0, -w / 2 + 0.025, 0)), ("r", (0.05, 0.05, h / 2), (0, w / 2 - 0.025, 0))):
            box(f"rm_sash{k}{nm}", sz, lc, t).parent = s
        pl = plane(f"rm_pane{k}", (h / 2 - 0.05, w - 0.05), (0, 0, 0), glass, rot=(0, 90, 0)); pl.parent = s
        sashes.append(s)
    if open_frames:
        f0, f1 = open_frames
        low = sashes[1]
        z = low.location.z
        key_loc(low, 1, (low.location.x, cy, z)); key_loc(low, f0, (low.location.x, cy, z)); key_loc(low, f1, (low.location.x, cy, z + h / 2 - 0.05))
    # outside: a clean backdrop (sky, moon, the house next door with a lit window, a fence) - no noisy leaves
    ox = x + 3.2
    if night:
        sky = nb._mat("outnight", lambda: mat_flat("rm_outnight", (0.02, 0.035, 0.09), emit=(0.03, 0.05, 0.14), emit_strength=1.0))
        moon = nb._mat("moon", lambda: mat_flat("rm_moon", (1, 1, 0.95), emit=(1, 0.98, 0.9), emit_strength=3.0))
        cylinder("rm_moondisc", 0.16, 0.01, (ox - 0.05, cy + 0.75, 2.75), moon, rot=(0, 90, 0), verts=32)
        house_c, win_c, fence_c = (0.07, 0.08, 0.12), (1.0, 0.72, 0.38), (0.12, 0.13, 0.17)
    else:
        sky = nb._mat("outday", lambda: mat_flat("rm_outday", (0.55, 0.75, 0.95), emit=(0.55, 0.75, 0.95), emit_strength=2.0))
        house_c, win_c, fence_c = (0.85, 0.83, 0.78), (0.35, 0.45, 0.55), (0.9, 0.9, 0.88)
    plane("rm_outside", (14, 7), (ox, cy, 2.0), sky, rot=(90, 0, -90))
    hm = nb._mat(f"nexthouse{night}", lambda: mat_flat("rm_nexthouse", house_c, rough=0.9))
    box("rm_nexthouse", (0.2, 4.5, 2.4), (ox - 0.4, cy - 1.6, 1.0), hm)
    box("rm_nextroof", (0.2, 4.9, 0.5), (ox - 0.42, cy - 1.6, 2.35), nb._mat(f"nextroof{night}", lambda: mat_flat("rm_nextroof", (0.05, 0.05, 0.06) if night else (0.3, 0.3, 0.32), rough=0.8)), rot=(0, 0, 0))
    wm = nb._mat(f"nextwin{night}", lambda: mat_flat("rm_nextwin", win_c, emit=win_c if night else None, emit_strength=1.6))
    for k, wy in enumerate((cy - 0.7, cy - 2.4)):
        plane(f"rm_nextwin{k}", (0.55, 0.7), (ox - 0.52, wy, 1.35), wm, rot=(90, 0, -90))
    fm = nb._mat(f"fence{night}", lambda: mat_flat("rm_fence", fence_c, rough=0.8))
    for k in range(14):
        box(f"rm_picket{k}", (0.03, 0.09, 1.0), (ox - 1.2, cy - 2.6 + k * 0.4, 0.2), fm)
    box("rm_fencerail", (0.03, 6.0, 0.08), (ox - 1.2, cy, 0.5), fm)
    if boards:
        wood = nb._mat("plank", lambda: mat_tex("rm_plank", "wood_planks_grey", scale=1.0, tint=(0.9, 0.72, 0.5)))
        for k, (ang, dz) in enumerate(((0, 0.38), (0, -0.38), (26, 0.0), (-26, 0.0))):
            b = box(f"rm_board{k}", (0.035, w + 0.5, 0.15), (x - 0.11 - 0.012 * k, cy, cz + dz), wood, rot=(ang, 0, 0))
            if boards != "all" and k < len(boards):
                lib_vis(b, boards[k])
    return sashes


def lib_vis(obj, f_on):
    obj.hide_render = True; obj.keyframe_insert("hide_render", frame=1)
    obj.hide_render = True; obj.keyframe_insert("hide_render", frame=max(1, f_on - 1))
    obj.hide_render = False; obj.keyframe_insert("hide_render", frame=f_on)


def bed(center=BED, width=1.6, duvet=(0.1, 0.28, 0.62), band=True, head=(0.78, 0.8, 0.83), name="bed", pillow="pair",
        pillow_rgb=None):
    """Bed, head against +Y: wooden frame, padded headboard, mattress, duvet (with an optional white band), pillows.
    Returns the root and the mattress top height."""
    root = empty(name, center)
    wood = nb._mat("bedwood", lambda: mat_flat("rm_bedwood", (0.32, 0.2, 0.11), rough=0.45))
    pad = nb._mat(f"bedpad{head}", lambda: mat_flat("rm_bedpad", head, rough=0.8))
    sheet = nb._mat("sheet", lambda: mat_flat("rm_sheet", (0.93, 0.93, 0.95), rough=0.75))
    dcol = nb._mat(f"duvet{duvet}", lambda: mat_flat("rm_duvet", duvet, rough=0.8))
    bw, bl = width, 2.05
    box(f"{name}_frame", (bw + 0.08, bl + 0.06, 0.3), (0, 0, 0.15), wood, bevel=0.02).parent = root
    box(f"{name}_head", (bw + 0.12, 0.1, 1.1), (0, bl / 2 + 0.05, 0.55), pad, bevel=0.04).parent = root
    top = 0.3 + 0.24
    box(f"{name}_mattress", (bw, bl, 0.24), (0, 0, 0.42), sheet, bevel=0.05).parent = root
    box(f"{name}_duvet", (bw + 0.14, bl * 0.72, 0.12), (0, -bl * 0.14, top + 0.04), dcol, bevel=0.05).parent = root
    if band:
        box(f"{name}_band", (bw + 0.16, 0.24, 0.125), (0, bl * 0.08, top + 0.045), sheet, bevel=0.04).parent = root
    pm = nb._mat(f"pillow{pillow_rgb}", lambda: mat_flat("rm_pillow", pillow_rgb, rough=0.75)) if pillow_rgb else sheet
    if pillow == "long":                                            # one long pillow right across (room for three heads)
        spots = [(0.0, bw - 0.12)]
    else:
        spots = [(-0.38, 0.66), (0.38, 0.66)] if bw > 1.2 else [(0.0, min(0.66, bw - 0.2))]
    for k, (px, pw) in enumerate(spots):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(px, bl / 2 - 0.3, top + 0.09))
        p = bpy.context.object; p.name = f"{name}_pillow{k}"; p.scale = (pw, 0.38, 0.16); bpy.ops.object.transform_apply(scale=True)
        sm = p.modifiers.new("soft", "SUBSURF"); sm.levels = 2; sm.render_levels = 2
        p.data.materials.append(pm); bpy.ops.object.shade_smooth(); p.parent = root
    return root, top


def lamp(loc, on=True, name="nslamp"):
    root = empty(name, loc)
    base = nb._mat("lampbase", lambda: mat_flat("rm_lampbase", (0.85, 0.85, 0.82), rough=0.3))
    cylinder(f"{name}_base", 0.07, 0.04, (0, 0, 0.02), base, verts=20).parent = root
    cylinder(f"{name}_stem", 0.012, 0.3, (0, 0, 0.17), base, verts=8).parent = root
    shade = nb._mat("lampshade_on" if on else "lampshade", lambda: mat_flat("rm_shade", (1.0, 0.95, 0.85), rough=0.8,
                                                                            emit=(1.0, 0.85, 0.6) if on else None, emit_strength=2.5))
    bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=0.17, radius2=0.12, depth=0.24, location=(0, 0, 0.42))
    sh = bpy.context.object; sh.data.materials.append(shade); sh.parent = root
    if on:
        pl = point(f"{name}_light", (0, 0, 0), energy=55, color=(1.0, 0.78, 0.5), radius=0.12, shadow=True)
        pl.parent = root; pl.location = (0, 0, 0.42)
    return root


def bedroom(night=False, lamp_on=True, style="yours", single=False, window_open=None, boards=None, hole=False,
            door_open=None, corridor=False, photos=None, decals_dir=None, pillow="pair"):
    """A bedroom (see module doc). photos: image paths for framed pictures on the back wall ("theirs").
    Returns a dict: bed centre, mattress top, door hinge, window sashes."""
    st = STYLES[style]
    lib.world_color((0.05, 0.06, 0.1) if night else (0.6, 0.65, 0.75), 0.15)
    _floor(st["floor_tint"], HOLE if hole else None)
    plane("rm_ceil", (W, D), (0, 0, H), nb._mat("rceil", lambda: mat_flat("rm_ceil", (0.92, 0.92, 0.9), rough=0.9)), rot=(180, 0, 0))
    hinge = _walls(st["wall"], door_open=door_open, corridor=corridor)
    base = nb.trim_mat()
    for nm, sz, lc in (("bb_back", (W, 0.02, 0.1), (0, BACK - 0.01, 0.05)), ("bb_left", (0.02, D, 0.1), (-W / 2 + 0.01, 0, 0.05))):
        box(f"rm_{nm}", sz, lc, base)
    cylinder("rm_ceillamp", 0.22, 0.07, (0, 0, H - 0.035), nb._mat("rlamp", lambda: mat_flat("rm_ceillampm", (1, 1, 0.97), emit=(1, 0.96, 0.88), emit_strength=3.0)), verts=32)
    bc = Vector((BED.x + (0.3 if single else 0.0), BED.y, 0))
    root, top = bed(bc, width=0.95 if single else 1.6, duvet=st["duvet"], band=st["band"], head=st["head"], pillow=pillow,
                    pillow_rgb=st.get("pillow"))
    nsx = BED.x - 1.15
    lib.model("painted_wooden_nightstand", (nsx, BACK - 0.35, 0), rot_z=180, name="rm_nightstand")
    lamp((nsx, BACK - 0.35, 0.62), on=lamp_on)
    wood = nb._mat("wardrobe", lambda: mat_flat("rm_wardrobe", (0.28, 0.17, 0.09), rough=0.5))
    box("rm_wardrobe", (1.2, 0.6, 2.1), (-W / 2 + 0.35, 0.2, 1.05), wood, bevel=0.01, rot=(0, 0, 90))
    box("rm_wardrobe_line", (0.01, 0.62, 2.0), (-W / 2 + 0.66, 0.2, 1.05), nb._mat("wardline", lambda: mat_flat("rm_wardline", (0.12, 0.07, 0.04))))
    sashes = _window(night, open_frames=window_open, boards=boards)
    cur = nb._mat("curtain", lambda: mat_flat("rm_curtain", (0.82, 0.8, 0.74), rough=0.9))
    y0, y1, z0, z1 = WIN
    for s, yy in ((-1, y0 - 0.3), (1, y1 + 0.3)):
        box(f"rm_curtain{s}", (0.06, 0.4, 2.25), (W / 2 - 0.14, yy, 1.24), cur, bevel=0.02)
    plane("rm_rug", (2.0, 1.4), (bc.x, BED.y - 1.55, 0.004), nb._mat("rug", lambda: mat_flat("rm_rug", (0.55, 0.5, 0.45), rough=1.0)))
    if style == "hotel" and decals_dir:
        decal("rm_painting", os.path.join(decals_dir, "painting.png"), 1.1, (bc.x, BACK - 0.01, 1.85), rot=(90, 0, 0))
        box("rm_tv", (1.0, 0.05, 0.6), (-W / 2 + 0.03, -0.9, 1.5), nb._mat("tv", lambda: mat_flat("rm_tv", (0.02, 0.02, 0.025), rough=0.2)), rot=(0, 0, 90))
        hz = os.path.join(decals_dir, "hanger_dnd.png")
        if os.path.exists(hz):                                      # DO NOT DISTURB on the inside knob
            decal("rm_dnd", hz, 0.12, (-DOOR_W + 0.1, 0.075, 0.86), rot=(90, 0, 180), alpha=True).parent = hinge
    if style == "theirs" and photos:                                # a shrine: photos of you all over their wall
        frame = nb._mat("frame", lambda: mat_flat("rm_frame", (0.85, 0.7, 0.3), metal=0.6, rough=0.3))
        spots = ((0.0, 1.68, 0.5), (-1.25, 1.82, 0.4), (-0.78, 2.18, 0.3), (-0.72, 1.4, 0.28), (1.25, 1.78, 0.4),
                 (0.8, 2.2, 0.3), (0.76, 1.38, 0.28), (-1.7, 1.25, 0.3), (1.72, 1.22, 0.3))
        for k, (px, pz, pw) in enumerate(spots):
            img = photos[k % len(photos)]
            im = bpy.data.images.load(img, check_existing=True)
            ph = pw * im.size[1] / im.size[0]
            rz = (-4, 3, -6, 5, 4, -3, 6, -5, 3)[k]
            d = decal(f"rm_photo{k}", img, pw, (bc.x + px, BACK - 0.018, pz), rot=(90, 0, 0))
            d.rotation_euler.y = math.radians(rz)
            fb = box(f"rm_photoframe{k}", (pw + 0.05, 0.012, ph + 0.05), (bc.x + px, BACK - 0.006, pz), frame)
            fb.rotation_euler.y = math.radians(rz)
        if decals_dir:
            decal("rm_banner", os.path.join(decals_dir, "banner.png"), 1.9, (bc.x, BACK - 0.012, 2.47), rot=(90, 0, 0), emit=0.2, alpha=True)
    if night:
        area("rm_moon", (W / 2 - 0.3, -0.3, 1.6), (0, 0.5, 0.6), energy=60, size=1.0, color=(0.5, 0.6, 1.0))
        area("rm_fill", (0, -D / 2 + 0.4, 2.3), (0, 0.5, 0.8), energy=40, size=2.0, color=(0.6, 0.65, 0.9))
    else:
        area("rm_sun", (W / 2 - 0.3, -0.3, 1.6), (-0.5, 0.6, 0.6), energy=110, size=1.2, color=(1.0, 0.95, 0.88), shadow=True)
        area("rm_fill", (0, -D / 2 + 0.4, 2.4), (0, 0.5, 0.8), energy=60, size=2.5, color=(1.0, 0.97, 0.92))
        point("rm_ceilglow", (0, 0, H - 0.2), energy=20, color=(1.0, 0.95, 0.88), radius=0.25)
    return {"bed": bc, "mattress_top": top, "door": hinge, "sashes": sashes, "single": single}
