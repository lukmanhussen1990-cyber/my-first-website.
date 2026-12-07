""""Smooch" sets (December 2026), built to look like the user's reference video.
cinema()   - a dark stadium cinema: red velvet seats (Poly Haven velour_velvet) with black armrests and cup holders on
             stepped rows, dark navy walls washed by soft spotlights from the ceiling, white LED strips on the aisle
             steps, a dark carpet (Poly Haven dirty_carpet), and the big screen glowing at the front, lighting the
             audience. Seats are collection instances (one seat model, ~140 copies: cheap to render).
Props: popcorn() (a striped cinema bucket heaped with popcorn, optional lid), ticket() (the $15 stub).
Cinema axes: the screen is at the front (-Y); the rows climb toward +Y; seats face -Y (the way every character faces
when loaded unrotated). Row r: platform top z = ROW_H * r, seat centre y = ROW_D * r; seat i: x = X0 + i * SEAT_W.
The aisle runs up the +X side."""
import bpy, bmesh, math, os, random
from mathutils import Vector
import lib
from lib import empty, mat_flat, mat_tex, box, plane, cylinder, area, point, key_loc, key_rot

ROW_D, ROW_H, NROWS = 1.05, 0.36, 10
SEAT_W, NSEATS = 0.58, 14
SEAT_Z = 0.47                                   # cushion top above the row's platform
X0 = -(NSEATS - 1) / 2 * SEAT_W                 # first seat's x
AISLE = (X0 + (NSEATS - 0.5) * SEAT_W + 0.06, X0 + (NSEATS - 0.5) * SEAT_W + 1.3)
WALL_L, WALL_R = X0 - SEAT_W / 2 - 0.14, AISLE[1] + 0.12
FRONT_Y, BACK_Y = -6.6, (NROWS - 1) * ROW_D + 1.3
CEIL = 7.4
SCREEN = dict(w=10.6, h=4.5, z0=1.25, y=FRONT_Y + 0.06)
_MATS = {}


def _mat(key, make):
    if key not in _MATS:
        _MATS[key] = make()
    return _MATS[key]


def seat_xyz(row, i):
    """Floor point under the middle of seat i in row r (the seat model's origin)."""
    return Vector((X0 + i * SEAT_W, row * ROW_D, row * ROW_H))


def seat_top(row, i):
    return seat_xyz(row, i) + Vector((0, -0.06, SEAT_Z))


# ---------------------------------------------------------------- materials
def velvet():
    """Deep red velvet: the Poly Haven velour (pinkish) tinted to cinema red, with a soft sheen."""
    def make():
        m = mat_tex("cin_velvet", "velour_velvet", scale=2.5, tint=(0.5, 0.075, 0.07), normal_strength=0.6)
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Sheen Weight"].default_value = 0.5
        b.inputs["Sheen Roughness"].default_value = 0.4
        b.inputs["Sheen Tint"].default_value = (1.0, 0.45, 0.45, 1)
        return m
    return _mat("velvet", make)


def plastic_black():
    return _mat("blackplastic", lambda: mat_flat("cin_black", (0.012, 0.012, 0.014), rough=0.38))


def wall_navy():
    """Dark navy acoustic fabric walls (soft fine bump)."""
    def make():
        m = mat_flat("cin_wall", (0.018, 0.034, 0.105), rough=0.9)
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 90.0; nz.inputs["Detail"].default_value = 3.0
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.12
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
        return m
    return _mat("wall", make)


def carpet():
    return _mat("carpet", lambda: mat_tex("cin_carpet", "dirty_carpet", scale=3.0, tint=(0.3, 0.33, 0.5), normal_strength=0.7))


def led():
    return _mat("led", lambda: mat_flat("cin_led", (1, 1, 1), emit=(1.0, 0.97, 0.92), emit_strength=9.0))


# ---------------------------------------------------------------- geometry helpers
def prism(name, profile, x0, x1, mat):
    """Extrude a closed (y, z) profile along X from x0 to x1 (stairs, platforms)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    a = [bm.verts.new((x0, y, z)) for y, z in profile]
    b = [bm.verts.new((x1, y, z)) for y, z in profile]
    n = len(profile)
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    # box-projected UVs (world-scale) so the carpet tiles evenly
    me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for p in me.polygons:
        nrm = p.normal
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            if abs(nrm.z) > 0.6:
                uv[li].uv = (v.x, v.y)
            elif abs(nrm.y) > 0.6:
                uv[li].uv = (v.x, v.z)
            else:
                uv[li].uv = (v.y, v.z)
    return o


def _into(coll, objs):
    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)


def _seat_collection():
    """One cinema seat (origin on the floor under the middle of the seat, facing -Y) and its left armrest."""
    if "cin_seat" in bpy.data.collections:
        return bpy.data.collections["cin_seat"], bpy.data.collections["cin_arm"]
    import family as fam
    vel, blk = velvet(), plastic_black()
    dark = _mat("seatdark", lambda: mat_flat("cin_seatdark", (0.03, 0.03, 0.035), rough=0.6))
    parts = [fam.soft_box("seat_cushion", (0.5, 0.5, 0.14), (0, -0.07, 0.4), vel, lv=2, bevel=0.03),
             box("seat_pan", (0.46, 0.44, 0.06), (0, -0.05, 0.3), dark),
             fam.soft_box("seat_back", (0.52, 0.13, 0.74), (0, 0.25, 0.81), vel, rot=(-9, 0, 0), lv=2, bevel=0.03),
             box("seat_backshell", (0.5, 0.04, 0.66), (0, 0.33, 0.79), dark, rot=(-9, 0, 0), bevel=0.015)]
    arm = [box("arm_rest", (0.07, 0.56, 0.06), (0, -0.02, 0.65), blk, bevel=0.02),
           box("arm_stand", (0.05, 0.5, 0.6), (0, 0.06, 0.31), dark, bevel=0.01),
           cylinder("arm_cup", 0.044, 0.07, (0, -0.31, 0.645), blk, verts=20),
           cylinder("arm_cuphole", 0.035, 0.012, (0, -0.31, 0.677), _mat("hole", lambda: mat_flat("cin_hole", (0.002, 0.002, 0.002), rough=0.9)), verts=20)]
    for o in arm:
        o.location.x -= SEAT_W / 2
    cs = bpy.data.collections.new("cin_seat")
    _into(cs, parts + arm)
    ca = bpy.data.collections.new("cin_arm")              # the extra armrest closing each row on the right
    arm2 = [o.copy() for o in arm]
    for o in arm2:
        o.location.x += SEAT_W
        bpy.context.scene.collection.objects.link(o)
    _into(ca, arm2)
    return cs, ca


def instance(coll, name, loc, rot_z=0.0):
    e = bpy.data.objects.new(name, None)
    e.instance_type = "COLLECTION"
    e.instance_collection = coll
    e.location = loc
    e.rotation_euler = (0, 0, math.radians(rot_z))
    bpy.context.scene.collection.objects.link(e)
    return e


# ---------------------------------------------------------------- the screen picture
def screen_image(path=None):
    """The film on the screen: a crop of a Poly Haven sky HDRI (a bright landscape sky), or the given image."""
    if path is None:
        path = lib.polyhaven.hdri("kloofendal_48d_partly_cloudy_puresky", "2k")
    return bpy.data.images.load(path, check_existing=True)


def screen_mat(img, strength=1.6, crop=(0.25, 0.55, 0.42, 0.62), key="screen"):
    """Emissive screen: crop = (u0, u1, v0, v1) of the image, animated slowly (a pan) for a living picture."""
    def make():
        m = bpy.data.materials.new("cin_" + key); m.use_nodes = True
        nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
        tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
        u0, u1, v0, v1 = crop
        mp.inputs["Location"].default_value = (u0, v0, 0); mp.inputs["Scale"].default_value = (u1 - u0, v1 - v0, 1)
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; t.extension = "EXTEND"
        nt.links.new(tc.outputs["UV"], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0])
        hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = 1.15
        nt.links.new(t.outputs[0], hsv.inputs["Color"])
        nt.links.new(hsv.outputs[0], em.inputs["Color"]); em.inputs["Strength"].default_value = strength
        nt.links.new(em.outputs[0], out.inputs["Surface"])
        return m
    return _mat(key, make)


# ---------------------------------------------------------------- the cinema
def cinema(screen_strength=1.6, screen_light=2600.0, house_lights=0.0, washes=True, image=None, rows=NROWS,
           skip_seats=()):
    """Build the cinema (see module doc). skip_seats: {(row, i)} left out (someone's own seat model, or none).
    house_lights: 0 = film on (dark), 1 = lights up (credits). Returns a dict of handy objects."""
    sc = bpy.context.scene
    lib.world_color((0.004, 0.006, 0.014), 1.0)
    cm, wl = carpet(), wall_navy()
    # stepped seating block (one riser per row) and the aisle (two half-height steps per row)
    prof = [(FRONT_Y, -0.05), (FRONT_Y, 0.0), (-0.62 + ROW_D, 0.0)]
    for r in range(1, rows):
        y = r * ROW_D - 0.62
        prof += [(y, r * ROW_H), (y + ROW_D if r < rows - 1 else BACK_Y, r * ROW_H)]
    prof += [(BACK_Y, -0.05)]
    prism("cin_rows", prof, WALL_L, AISLE[0], cm)
    aprof = [(FRONT_Y, -0.05), (FRONT_Y, 0.0), (-0.62 + ROW_D, 0.0)]
    for r in range(1, rows):
        y = r * ROW_D - 0.62
        aprof += [(y, (r - 0.5) * ROW_H), (y + ROW_D / 2, (r - 0.5) * ROW_H), (y + ROW_D / 2, r * ROW_H),
                  (y + ROW_D if r < rows - 1 else BACK_Y, r * ROW_H)]
    aprof += [(BACK_Y, -0.05)]
    prism("cin_aisle", aprof, AISLE[0], WALL_R, cm)
    # LED strips: along each aisle step's nosing, and down both edges of each tread
    lm = led()
    for r in range(1, rows):
        y = r * ROW_D - 0.62
        for k, (ys, zs) in enumerate(((y, (r - 0.5) * ROW_H), (y + ROW_D / 2, r * ROW_H))):
            box(f"cin_led_n{r}_{k}", (AISLE[1] - AISLE[0] - 0.1, 0.018, 0.012), ((AISLE[0] + AISLE[1]) / 2, ys + 0.012, zs + 0.004), lm)
            ln = ROW_D / 2 - 0.04
            for x in (AISLE[0] + 0.04, AISLE[1] - 0.04):
                box(f"cin_led_s{r}_{k}_{x:.1f}", (0.018, ln, 0.01), (x, ys + 0.02 + ln / 2, zs + 0.004), lm)
    # walls, ceiling, the screen wall
    H = CEIL
    plane("cin_wallL", (BACK_Y - FRONT_Y, H), (WALL_L, (FRONT_Y + BACK_Y) / 2, H / 2), wl, rot=(90, 0, 90))
    plane("cin_wallR", (BACK_Y - FRONT_Y, H), (WALL_R, (FRONT_Y + BACK_Y) / 2, H / 2), wl, rot=(90, 0, -90))
    plane("cin_wallB", (WALL_R - WALL_L, H), ((WALL_L + WALL_R) / 2, BACK_Y, H / 2), wl, rot=(90, 0, 0))
    plane("cin_wallF", (WALL_R - WALL_L, H), ((WALL_L + WALL_R) / 2, FRONT_Y, H / 2), wl, rot=(90, 0, 180))
    plane("cin_ceil", (WALL_R - WALL_L, BACK_Y - FRONT_Y), ((WALL_L + WALL_R) / 2, (FRONT_Y + BACK_Y) / 2, H),
          _mat("ceil", lambda: mat_flat("cin_ceil", (0.008, 0.009, 0.014), rough=0.95)), rot=(180, 0, 0))
    # the screen (with a black masking border) and its light on the audience
    S = SCREEN
    sx = (WALL_L + AISLE[0]) / 2 + 0.3
    img = screen_image(image)
    scr = plane("cin_screen", (S["w"], S["h"]), (sx, S["y"], S["z0"] + S["h"] / 2), screen_mat(img, screen_strength), rot=(90, 0, 180))
    box("cin_mask", (S["w"] + 0.5, 0.04, S["h"] + 0.5), (sx, S["y"] - 0.03, S["z0"] + S["h"] / 2),
        _mat("mask", lambda: mat_flat("cin_maskm", (0.004, 0.004, 0.004), rough=0.9)))
    sl = area("cin_screenlight", (sx, S["y"] + 0.3, S["z0"] + S["h"] / 2), (sx, 6.0, 1.6), energy=screen_light * 0.7,
              size=S["w"] * 0.9, color=(0.78, 0.85, 1.0), shadow=False, shape="RECTANGLE", size_y=S["h"] * 0.9)
    # (the big soft screen light casts no shadow: its penumbras were grainy at these sample counts; a small key light
    # from the middle of the screen gives the contact shadows - seat backs, heads on the seats behind)
    kd = bpy.data.lights.new("cin_key", "SPOT"); kd.energy = screen_light * 0.55; kd.spot_size = math.radians(70)
    kd.spot_blend = 0.6; kd.color = (0.8, 0.86, 1.0); kd.use_shadow = True; kd.shadow_soft_size = 0.35
    key = bpy.data.objects.new("cin_key", kd); sc.collection.objects.link(key)
    key.location = (sx, S["y"] + 0.4, S["z0"] + S["h"] * 0.55); lib.look_at(key, Vector((sx * 0.5, 5.0, 1.8)))
    # soft wall washes from the ceiling (the reference's pools of light on the dark blue walls)
    wash = []
    if washes:
        for k, y in enumerate((-3.0, 1.5, 6.0)):
            for x, aim in ((WALL_L + 0.5, WALL_L), (WALL_R - 0.5, WALL_R)):
                d = bpy.data.lights.new(f"cin_wash{k}{x:.0f}", "SPOT"); d.energy = 260; d.spot_size = math.radians(80)
                d.spot_blend = 0.9; d.color = (0.7, 0.8, 1.0); d.use_shadow = False
                o = bpy.data.objects.new(d.name, d); sc.collection.objects.link(o)
                o.location = (x, y, H - 0.25)
                lib.look_at(o, Vector((aim, y, H - 3.6)))
                wash.append(o)
        for x in (-2.0, 2.5):
            d = bpy.data.lights.new(f"cin_washB{x:.0f}", "SPOT"); d.energy = 320; d.spot_size = math.radians(85)
            d.spot_blend = 0.9; d.color = (0.7, 0.8, 1.0); d.use_shadow = False
            o = bpy.data.objects.new(d.name, d); sc.collection.objects.link(o)
            o.location = (x, BACK_Y - 0.5, H - 0.25); lib.look_at(o, Vector((x, BACK_Y, H - 3.2))); wash.append(o)
    # house lights (dim downlights over the rows) for the credits
    house = []
    if house_lights:
        for y in (-2.0, 3.0, 8.0):
            for x in (-2.5, 1.5):
                house.append(area(f"cin_house{x:.0f}{y:.0f}", (x, y, H - 0.1), (x, y, 0), energy=900 * house_lights,
                                  size=1.2, color=(1.0, 0.86, 0.68)))
    # seats
    cs, ca = _seat_collection()
    seats = {}
    for r in range(rows):
        for i in range(NSEATS):
            if (r, i) in skip_seats:
                continue
            seats[(r, i)] = instance(cs, f"cin_seat_{r}_{i}", seat_xyz(r, i))
        instance(ca, f"cin_armend_{r}", seat_xyz(r, NSEATS - 1))
    return dict(screen=scr, screen_light=sl, key=key, wash=wash, house=house, seats=seats, screen_x=sx)


def flicker(light, n, base, amp=0.12, seed=0, every=3):
    """The film's light changes a little from frame to frame (cuts, bright and dark scenes)."""
    rnd = random.Random(seed)
    v = base
    for f in range(1, n + 1, every):
        v = base * (1 + rnd.uniform(-amp, amp))
        light.data.energy = v
        light.data.keyframe_insert("energy", frame=f)


# ---------------------------------------------------------------- props
def popcorn(name="popcorn", loc=(0, 0, 0), lid=False, height=0.24, r_top=0.11, r_bot=0.075, fill=1.0, seed=3):
    """A cinema popcorn bucket (red and white stripes, origin at the bottom centre) heaped with popcorn.
    lid=True: a domed clear lid on top (it comes off in the popcorn shot). Returns (root, lid object or None)."""
    root = empty(name, loc)
    def stripes():
        m = bpy.data.materials.new("pop_stripes"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        at = nt.nodes.new("ShaderNodeMath"); at.operation = "ARCTAN2"
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 12 / (2 * math.pi)
        fr = nt.nodes.new("ShaderNodeMath"); fr.operation = "FRACT"
        gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs[6].default_value = (0.93, 0.92, 0.88, 1); mix.inputs[7].default_value = (0.72, 0.03, 0.03, 1)
        nt.links.new(tc.outputs["Object"], sep.inputs[0]); nt.links.new(sep.outputs[1], at.inputs[0])
        nt.links.new(sep.outputs[0], at.inputs[1]); nt.links.new(at.outputs[0], mul.inputs[0])
        nt.links.new(mul.outputs[0], fr.inputs[0]); nt.links.new(fr.outputs[0], gt.inputs[0])
        nt.links.new(gt.outputs[0], mix.inputs["Factor"]); nt.links.new(mix.outputs[2], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.45
        return m
    sm = _mat("popstripes", stripes)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=r_bot, radius2=r_top, depth=height, end_fill_type="NOTHING",
                                    location=(0, 0, height / 2))
    cup = bpy.context.object; cup.name = f"{name}_cup"; cup.data.materials.append(sm)
    sol = cup.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.004
    bpy.ops.object.shade_smooth(); cup.parent = root
    cylinder(f"{name}_bottom", r_bot, 0.004, (0, 0, 0.002), sm, verts=40).parent = root
    # popcorn: a heap of lumpy kernels (instanced icospheres) from the rim up into a dome
    kern = _mat("kernel", lambda: mat_flat("pop_kernel", (0.98, 0.9, 0.62), rough=0.7))
    kern_dark = _mat("kernel2", lambda: mat_flat("pop_kernel2", (0.93, 0.78, 0.42), rough=0.7))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0)
    proto = bpy.context.object; proto.name = f"{name}_kproto"
    rnd = random.Random(seed)
    for v in proto.data.vertices:
        v.co *= rnd.uniform(0.75, 1.2)
    proto.data.materials.append(kern); bpy.ops.object.shade_smooth()
    proto2 = proto.copy(); proto2.data = proto.data.copy(); proto2.data.materials[0] = kern_dark
    bpy.context.scene.collection.objects.link(proto2)
    kernels = []
    ztop = height * fill
    for k in range(int(170 * fill + 30)):
        a = rnd.uniform(0, 2 * math.pi)
        rr = r_top * math.sqrt(rnd.uniform(0, 1)) * 0.95
        dome = 0.055 * (1 - (rr / r_top) ** 2)
        z = ztop - 0.02 + rnd.uniform(0, 1) ** 0.5 * (0.02 + dome)
        o = (proto if rnd.random() < 0.7 else proto2).copy()
        bpy.context.scene.collection.objects.link(o)
        o.location = (rr * math.cos(a), rr * math.sin(a), z)
        s = rnd.uniform(0.011, 0.017)
        o.scale = (s * rnd.uniform(0.8, 1.2), s * rnd.uniform(0.8, 1.2), s * rnd.uniform(0.7, 1.0))
        o.rotation_euler = (rnd.uniform(0, 6.3), rnd.uniform(0, 6.3), rnd.uniform(0, 6.3))
        o.parent = root
        kernels.append(o)
    proto.hide_render = True; proto.hide_viewport = True; proto2.hide_render = True; proto2.hide_viewport = True
    lid_o = None
    if lid:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=12, radius=1.0, location=(0, 0, 0))
        lid_o = bpy.context.object; lid_o.name = f"{name}_lid"
        bm = bmesh.new(); bm.from_mesh(lid_o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context="VERTS"); bm.to_mesh(lid_o.data); bm.free()
        lid_o.scale = (r_top + 0.008, r_top + 0.008, 0.07)
        lid_o.location = (0, 0, height)
        lm = _mat("lid", lambda: mat_flat("pop_lid", (0.92, 0.95, 1.0), rough=0.12, alpha=0.25))
        lid_o.data.materials.append(lm); bpy.ops.object.shade_smooth(); lid_o.parent = root
    return root, lid_o


def ticket(name="ticket", loc=(0, 0, 0), rot=(0, 0, 0), img=None, w=0.15, h=0.065):
    """The ticket stub (an image card, slightly bent). img: the printed face."""
    m = lib.mat_image(f"{name}_m", img, rough=0.55) if img else mat_flat(f"{name}_m", (0.95, 0.9, 0.8))
    o = plane(name, (w, h), loc, m, rot=rot)
    o.data.uv_layers.active  # (plane() gives 0..1 UVs)
    sd = o.modifiers.new("bend", "SIMPLE_DEFORM"); sd.deform_method = "BEND"; sd.angle = math.radians(12); sd.deform_axis = "Y"
    return o
