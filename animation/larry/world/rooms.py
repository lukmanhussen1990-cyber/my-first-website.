"""New-world interiors (December 2026), in the look of the user's reference video: soft, clean rooms lit by lamps and
a window. bedroom(): your bedroom - light blue-grey walls, wood floor, a double bed with a blue duvet and a white
band, white pillows, a nightstand lamp, a wardrobe, a window with curtains, a door. Room axes: the camera usually looks
+Y; the bed's head is against the back wall (y = BACK). Returns a dict of useful points."""
import bpy, math, random
from mathutils import Vector
import lib
from lib import empty, mat_flat, mat_tex, box, plane, cylinder, area, point
import neighborhood as nb

W, D, H = 4.4, 4.8, 2.7            # room width (x), depth (y), height
BACK = D / 2                        # back wall y (the room is centred on the origin)
BED = Vector((0.4, BACK - 1.1, 0))  # bed centre on the floor


def _room(wall_rgb=(0.7, 0.76, 0.84), floor="wood_floor", ceiling_light=True):
    wall = nb._mat(f"rwall{wall_rgb}", lambda: mat_tex("rm_wall", "painted_plaster_wall", scale=0.7, tint=wall_rgb))
    plane("rm_floor", (W, D), (0, 0, 0), nb._mat(f"rfloor_{floor}", lambda: mat_tex("rm_floor", floor, scale=0.9, tint=(0.85, 0.72, 0.6))), uv_scale=1.0)
    plane("rm_ceil", (W, D), (0, 0, H), nb._mat("rceil", lambda: mat_flat("rm_ceil", (0.92, 0.92, 0.9), rough=0.9)), rot=(180, 0, 0))
    for nm, sz, lc in (("back", (W, 0.12, H), (0, BACK + 0.06, H / 2)), ("left", (0.12, D, H), (-W / 2 - 0.06, 0, H / 2)),
                       ("right", (0.12, D, H), (W / 2 + 0.06, 0, H / 2)), ("front", (W, 0.12, H), (0, -D / 2 - 0.06, H / 2))):
        box(f"rm_{nm}", sz, lc, wall, uv_scale=1.0)
    base = nb.trim_mat()
    for nm, sz, lc in (("bb_back", (W, 0.02, 0.1), (0, BACK - 0.01, 0.05)), ("bb_left", (0.02, D, 0.1), (-W / 2 + 0.01, 0, 0.05)),
                       ("bb_right", (0.02, D, 0.1), (W / 2 - 0.01, 0, 0.05))):
        box(f"rm_{nm}", sz, lc, base)
    if ceiling_light:
        cylinder("rm_ceillamp", 0.22, 0.07, (0, 0, H - 0.035), nb._mat("rlamp", lambda: mat_flat("rm_ceillampm", (1, 1, 0.97), emit=(1, 0.96, 0.88), emit_strength=3.0)), verts=32)


def bed(center=BED, duvet=(0.1, 0.28, 0.62), name="bed"):
    """Double bed, head against +Y: wooden frame, padded headboard, mattress, blue duvet with a white band, pillows.
    Returns the root and the mattress top height."""
    root = empty(name, center)
    wood = nb._mat("bedwood", lambda: mat_flat("rm_bedwood", (0.32, 0.2, 0.11), rough=0.45))
    pad = nb._mat("bedpad", lambda: mat_flat("rm_bedpad", (0.78, 0.8, 0.83), rough=0.8))
    sheet = nb._mat("sheet", lambda: mat_flat("rm_sheet", (0.93, 0.93, 0.95), rough=0.75))
    blue = nb._mat(f"duvet{duvet}", lambda: mat_flat("rm_duvet", duvet, rough=0.8))
    bw, bl = 1.6, 2.05
    box(f"{name}_frame", (bw + 0.08, bl + 0.06, 0.3), (0, 0, 0.15), wood, bevel=0.02).parent = root
    box(f"{name}_head", (bw + 0.12, 0.1, 1.1), (0, bl / 2 + 0.05, 0.55), pad, bevel=0.04).parent = root
    top = 0.3 + 0.24
    box(f"{name}_mattress", (bw, bl, 0.24), (0, 0, 0.42), sheet, bevel=0.05).parent = root
    dv = box(f"{name}_duvet", (bw + 0.14, bl * 0.72, 0.12), (0, -bl * 0.14, top + 0.04), blue, bevel=0.05)
    dv.parent = root
    box(f"{name}_band", (bw + 0.16, 0.24, 0.125), (0, bl * 0.08, top + 0.045), sheet, bevel=0.04).parent = root
    for s in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(s * 0.38, bl / 2 - 0.3, top + 0.09))
        p = bpy.context.object; p.scale = (0.66, 0.38, 0.16); bpy.ops.object.transform_apply(scale=True)
        sm = p.modifiers.new("soft", "SUBSURF"); sm.levels = 2; sm.render_levels = 2
        p.data.materials.append(sheet); bpy.ops.object.shade_smooth(); p.parent = root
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


def bedroom(night=False, lamp_on=True):
    """Your bedroom. night: dark window with moonlight, the bedside lamp is the key; day: window daylight."""
    lib.world_color((0.05, 0.06, 0.1) if night else (0.6, 0.65, 0.75), 0.15)
    _room()
    root, top = bed()
    nsx = BED.x - 1.15
    lib.model("painted_wooden_nightstand", (nsx, BACK - 0.35, 0), rot_z=180, name="rm_nightstand")
    lamp((nsx, BACK - 0.35, 0.62), on=lamp_on)
    wood = nb._mat("wardrobe", lambda: mat_flat("rm_wardrobe", (0.28, 0.17, 0.09), rough=0.5))
    box("rm_wardrobe", (1.2, 0.6, 2.1), (-W / 2 + 0.35, -0.6, 1.05), wood, bevel=0.01, rot=(0, 0, 90))
    box("rm_wardrobe_line", (0.01, 0.62, 2.0), (-W / 2 + 0.66, -0.6, 1.05), nb._mat("wardline", lambda: mat_flat("rm_wardline", (0.12, 0.07, 0.04))))
    # window on the right wall with curtains
    wx = W / 2
    sky = nb._mat("rmsky_night" if night else "rmsky", lambda: mat_flat("rm_sky", (0.05, 0.08, 0.18) if night else (0.85, 0.92, 1.0),
                                                                        emit=(0.06, 0.1, 0.25) if night else (0.85, 0.92, 1.0), emit_strength=1.0 if night else 2.5))
    plane("rm_window", (1.1, 1.3), (wx - 0.005, -0.3, 1.45), sky, rot=(90, 0, -90))
    t = nb.trim_mat()
    for nm, sz, lc in (("t", (0.08, 1.3, 0.08), (wx - 0.04, -0.3, 2.14)), ("b", (0.14, 1.36, 0.06), (wx - 0.06, -0.3, 0.77)),
                       ("l", (0.08, 0.08, 1.37), (wx - 0.04, -0.98, 1.45)), ("r", (0.08, 0.08, 1.37), (wx - 0.04, 0.38, 1.45)),
                       ("m", (0.05, 0.05, 1.3), (wx - 0.04, -0.3, 1.45))):
        box(f"rm_wf{nm}", sz, lc, t)
    cur = nb._mat("curtain", lambda: mat_flat("rm_curtain", (0.82, 0.8, 0.74), rough=0.9))
    for s in (-1, 1):
        box(f"rm_curtain{s}", (0.06, 0.38, 2.2), (wx - 0.12, -0.3 + s * 0.78, 1.25), cur, bevel=0.02)
    # door on the front-left
    box("rm_door", (0.9, 0.05, 2.05), (-1.3, -D / 2 + 0.03, 1.025), nb._mat("rmdoor", lambda: mat_flat("rm_doorm", (0.9, 0.9, 0.88), rough=0.4)), bevel=0.01)
    plane("rm_rug", (2.0, 1.4), (BED.x, BED.y - 1.55, 0.004), nb._mat("rug", lambda: mat_flat("rm_rug", (0.55, 0.5, 0.45), rough=1.0)))
    if night:
        area("rm_moon", (wx - 0.3, -0.3, 1.6), (0, 0.5, 0.6), energy=60, size=1.0, color=(0.5, 0.6, 1.0))
        area("rm_fill", (0, -D / 2 + 0.4, 2.3), (0, 0.5, 0.8), energy=40, size=2.0, color=(0.6, 0.65, 0.9))
    else:
        area("rm_sun", (wx - 0.3, -0.3, 1.6), (-0.5, 0.6, 0.6), energy=110, size=1.2, color=(1.0, 0.95, 0.88), shadow=True)
        area("rm_fill", (0, -D / 2 + 0.4, 2.4), (0, 0.5, 0.8), energy=60, size=2.5, color=(1.0, 0.97, 0.92))
        point("rm_ceilglow", (0, 0, H - 0.2), energy=20, color=(1.0, 0.95, 0.88), radius=0.25)
    return {"bed": BED, "mattress_top": top, "door": Vector((-1.3, -D / 2, 0))}
