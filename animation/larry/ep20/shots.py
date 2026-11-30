"""Shot definitions for Episode 20 "Dear Santa" - Dale's point of view at Christmas: YOU are Dale, snow is falling, and
all you want for Christmas is to spend time with your baby. But your baby hates you: he won't open the door, won't
answer your calls, he even changed his name. So you write a letter to Santa. Santa reads it and cries, jumps in his
sleigh, flies to your baby's house, slides down the chimney and stuffs your baby in his sack. Christmas morning: a big
present under your tree with a big red bow. You open it. It's your baby, screaming. Thank you, Santa.
Same pipeline as episodes 1-19 (imports the newest episode, 19 -> 18 -> ...). Cast from the existing character files
only: Dale, you (you_night, pyjamas) and Larry, who plays Santa in a costume (his clothes tinted red for the shot, a
hat, beard and fur trim as props). Props and sets are scene objects; character files untouched. Smoothness rules: no
finger close-ups, forward-facing idle range, whole-body motion through pivots, look-ats at fixed empties."""
import bpy, math, os, random, sys, importlib.util
from mathutils import Vector, Euler
import lib
from lib import (empty, mat_flat, mat_tex, box, plane, decal, cylinder, model, world_color,
                 sun, area, point, Cam, key_loc, key_rot, key_scale)
from cuts import CUTS

_HERE = os.path.dirname(os.path.abspath(__file__))


def _load(modname, folder):
    spec = importlib.util.spec_from_file_location(modname, os.path.join(_HERE, "..", folder, "shots.py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[modname] = m
    spec.loader.exec_module(m)
    return m


ep19 = _load("ep19shots", "ep19")         # newest episode (its chain: 18, 17, 16, ... 1)
ep18, ep17, ep16, ep15, ep14, ep13, ep12 = ep19.ep18, ep19.ep17, ep19.ep16, ep19.ep15, ep19.ep14, ep19.ep13, ep19.ep12
ep11, ep9, ep7, ep6, ep4, ep2, ep1 = ep19.ep11, ep19.ep9, ep19.ep7, ep19.ep6, ep19.ep4, ep19.ep2, ep19.ep1
from ep2shots import (SMILE, SMUG, CREEPY, CREEPY_ENJOY, UNEASY, DETERMINED, SHOCK, DEADPAN, SERENE, TADA, face,
                      blink, look_at, hand_ik, src, pose, settle, on_bone)  # noqa: E402
STERN, RAGE, SLEEP = ep1.STERN, ep1.RAGE, ep1.SLEEP
GRIN, SAD, SCREAM, GROSSED = ep6.GRIN, ep7.SAD, ep9.SCREAM, ep12.GROSSED
load_char, closeup, face_light = ep9.load_char, ep9.closeup, ep9.face_light
look_keys, sit_level = ep12.look_keys, ep12.sit_level
rocker, glue, rock, hold, head = ep13.rocker, ep13.glue, ep13.rock, ep13.hold, ep13.head
dale_char, idle, tears, sob = ep15.dale_char, ep15.idle, ep15.tears, ep15.sob
BEAM, WINK, WIDE, SNUG = ep17.BEAM, ep17.WINK, ep17.WIDE, ep17.SNUG
LOVE, DREAMY, FROZEN = ep18.LOVE, ep18.DREAMY, ep18.FROZEN
reik, hide, hearts, floaters, face_cam = ep18.reik, ep18.hide, ep18.hearts, ep18.floaters, ep18.face_cam
TOP_Z = ep17.TOP_Z
DOOR_X = ep19.DOOR_X
D20 = os.path.join(lib.SCRATCH, "ep20", "decals")

SHOTS = {}


def shot(fn):
    SHOTS[fn.__name__] = fn
    return fn


def frames_of(name):
    for i, (n, t) in enumerate(CUTS[:-1]):
        if n == name:
            return round(CUTS[i + 1][1] * lib.FPS) - round(t * lib.FPS)
    raise KeyError(name)


def at(name, t):
    t0 = dict(CUTS)[name]
    return max(1, round((t - t0) * lib.FPS) + 1)


NIGHT = (0.75, 0.82, 1.0)
WARM = (1.0, 0.82, 0.6)
RED = (0.78, 0.04, 0.05)


# ============================================================================ characters and costumes
def baby(loc=(0, 0, 0), rot_z=0.0, sd=True):
    """Your baby (you, in the white tee and pyjama trousers)."""
    return load_char("you_night", loc, rot_z=rot_z, subdiv=sd, tag="baby")


def santa_hat(ch, bone="Head", loc=(0, 0.1, -0.01), name=None):
    name = name or f"santahat_{ch.name}"
    root = empty(name)
    redm = mat_flat("santared20", RED, rough=0.6)
    white = mat_flat("santafur20", (0.97, 0.97, 0.97), rough=1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.12, depth=0.26, location=(0, 0, 0.11))
    c = bpy.context.object; c.data.materials.append(redm); c.rotation_euler = (math.radians(-20), 0, 0); c.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=0.115, minor_radius=0.032, location=(0, 0, 0.0))
    t = bpy.context.object; t.data.materials.append(white); t.parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035, location=(0, -0.08, 0.22))
    p = bpy.context.object; p.data.materials.append(white); p.parent = root
    root.scale = (0.85, 0.85, 0.85)
    on_bone(ch, root, bone, loc, rot=(-90, 0, 0))
    return root


def santa(ch):
    """Larry as Santa: red suit (his polo and trousers tinted red for this shot), white beard, moustache whitened,
    fur trim at the hem, a black belt with a gold buckle, the hat."""
    ch.set_color("polo", RED)
    ch.set_color("wool_pants", (0.7, 0.04, 0.04))
    ch.set_color("moustache", (0.95, 0.95, 0.95))
    white = mat_flat("santafur20", (0.97, 0.97, 0.97), rough=1.0)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(0, 0, 0))
    b = bpy.context.object; b.name = f"beard_{ch.name}"; b.scale = (0.085, 0.055, 0.065); b.data.materials.append(white)
    bpy.ops.object.shade_smooth()
    on_bone(ch, b, "Head", (0.0, -0.075, 0.07), rot=(-90, 0, 0))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.04, location=(0, 0, 0))
    hem = bpy.context.object; hem.name = f"hem_{ch.name}"; hem.scale = (1.0, 0.85, 1.0); hem.data.materials.append(white)
    on_bone(ch, hem, "Hips", (0.0, 0.02, 0.0), rot=(-90, 0, 0))
    santa_hat(ch, loc=(0, 0.1, -0.01))
    return ch


def larry_santa(loc=(0, 0, 0), rot_z=0.0, sd=True):
    ch = load_char("larry", loc, rot_z=rot_z, subdiv=sd, tag="larry")
    return santa(ch)


def dale_x(loc=(0, 0, 0), rot_z=0.0, sd=True, hat=True):
    """Dale, festive: a Santa hat."""
    d = dale_char(loc, rot_z=rot_z, sd=sd)
    if hat:
        santa_hat(d, loc=(0, 0.1, -0.005))
    return d


# ============================================================================ props
def xmas_tree(loc, h=2.1, lit=True, name="xtree"):
    """Christmas tree: stacked green cones, baubles, glowing fairy lights, a gold star; presents underneath."""
    root = empty(name, loc)
    green = mat_flat("treegreen20", (0.05, 0.28, 0.1), rough=0.8)
    cylinder(f"{name}_trunk", 0.06, 0.3, (0, 0, 0.15), mat_flat("trunk20", (0.3, 0.18, 0.08)), verts=12).parent = root
    for k, (r, z, dpt) in enumerate(((0.75, 0.55, 0.8), (0.58, 1.05, 0.7), (0.4, 1.5, 0.6))):
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r * h / 2.1, depth=dpt * h / 2.1, location=(0, 0, z * h / 2.1))
        c = bpy.context.object; c.data.materials.append(green); bpy.ops.object.shade_smooth(); c.parent = root
    r = random.Random(7)
    cols = [(0.85, 0.05, 0.08), (0.95, 0.75, 0.15), (0.15, 0.3, 0.85), (0.9, 0.9, 0.95)]
    bulbs = [(1.0, 0.85, 0.4), (1.0, 0.3, 0.3), (0.4, 0.6, 1.0), (0.4, 1.0, 0.5)]
    for k in range(34):
        zf = r.uniform(0.15, 0.85)
        rad = (0.78 * (1 - zf)) * h / 2.1
        a = r.uniform(0, 6.28)
        p = (rad * math.cos(a), rad * math.sin(a), 0.3 + zf * (h - 0.3) * 0.86)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.045 if k % 2 else 0.035, location=p)
        o = bpy.context.object; o.parent = root
        if k % 2 == 0 and lit:
            c = bulbs[(k // 2) % 4]
            o.data.materials.append(mat_flat(f"bulb20_{(k // 2) % 4}", c, emit=c, emit_strength=3.0)); o.visible_shadow = False
        else:
            o.data.materials.append(mat_flat(f"bauble20_{k % 4}", cols[k % 4], metal=0.7, rough=0.2))
    star = mat_flat("star20", (1.0, 0.85, 0.3), emit=(1.0, 0.8, 0.25), emit_strength=2.5, metal=0.5)
    me = bpy.data.meshes.new(f"{name}_starm")
    vs = [(0, 0, 0)]
    for i in range(10):
        rr = 0.13 if i % 2 == 0 else 0.055
        a = math.pi / 2 + i * math.pi / 5
        vs.append((rr * math.cos(a), 0, rr * math.sin(a)))
    me.from_pydata(vs, [], [(0, 1 + i, 1 + (i + 1) % 10) for i in range(10)]); me.update()
    st = bpy.data.objects.new(f"{name}_star", me); bpy.context.scene.collection.objects.link(st)
    st.data.materials.append(star); st.parent = root; st.location = (0, 0, h + 0.05)
    sol = st.modifiers.new("t", "SOLIDIFY"); sol.thickness = 0.03
    if lit:
        point(f"{name}_glow", Vector(loc) + Vector((0, -0.6, 1.2)), energy=40, color=(1.0, 0.75, 0.4), radius=0.3)
    for k, (dx, dy, s, c) in enumerate(((-0.45, -0.25, 0.28, (0.15, 0.35, 0.85)), (0.35, -0.35, 0.22, (0.1, 0.55, 0.2)),
                                        (0.0, -0.5, 0.2, (0.9, 0.8, 0.2)))):
        gift(f"{name}_gift{k}", Vector(loc) + Vector((dx, dy, 0)), s, c)
    return root


def gift(name, loc, s, color, ribbon=(0.95, 0.85, 0.3)):
    m = mat_flat(f"{name}_m", color, rough=0.5)
    rb = mat_flat(f"{name}_rb", ribbon, metal=0.4, rough=0.3)
    box(f"{name}_box", (s, s, s * 0.8), (loc[0], loc[1], s * 0.4), m)
    box(f"{name}_rx", (s + 0.004, s * 0.12, s * 0.8 + 0.004), (loc[0], loc[1], s * 0.4), rb)
    box(f"{name}_ry", (s * 0.12, s + 0.004, s * 0.8 + 0.004), (loc[0], loc[1], s * 0.4), rb)


def bow(name, loc, s=1.0, color=(0.85, 0.05, 0.08), parent=None):
    """Big satin bow: two loops, two tails, a knot."""
    root = empty(name, loc)
    m = mat_flat(f"{name}_m", color, rough=0.35)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.1 * s, minor_radius=0.03 * s, location=(sx * 0.1 * s, 0, 0.05 * s))
        t = bpy.context.object; t.rotation_euler = (math.radians(90), math.radians(sx * 25), 0); t.scale = (1.0, 0.7, 1.0)
        t.data.materials.append(m); t.parent = root
        b = box(f"{name}_tail{sx}", (0.06 * s, 0.02 * s, 0.2 * s), (sx * 0.06 * s, -0.02 * s, -0.06 * s), m)
        b.rotation_euler = (0, math.radians(sx * 25), 0); b.parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05 * s, location=(0, 0, 0.05 * s))
    k = bpy.context.object; k.data.materials.append(m); k.parent = root
    if parent is not None:
        root.parent = parent
    return root


def present(loc=(0.0, 1.2, 0.0), s=0.75, name="present"):
    """The big present: red box, gold ribbons, the lid separate (key it to open), a big red bow on the lid and the
    gift tag. Returns (box root, lid root)."""
    root = empty(name, loc)
    redm = mat_flat("presentred20", (0.8, 0.05, 0.06), rough=0.45)
    gold = mat_flat("ribbongold20", (0.95, 0.78, 0.25), metal=0.6, rough=0.3)
    hgt = s * 0.85
    t = 0.02
    for k, (sz, lc) in enumerate((((s, t, hgt), (0, s / 2, hgt / 2)), ((s, t, hgt), (0, -s / 2, hgt / 2)),
                                  ((t, s, hgt), (-s / 2, 0, hgt / 2)), ((t, s, hgt), (s / 2, 0, hgt / 2)),
                                  ((s, s, t), (0, 0, t / 2)))):
        box(f"{name}_w{k}", sz, lc, redm).parent = root
    box(f"{name}_rib1", (0.1, s + 0.01, hgt + 0.004), (0, 0, hgt / 2), gold).parent = root
    box(f"{name}_rib2", (s + 0.01, 0.1, hgt + 0.004), (0, 0, hgt / 2), gold).parent = root
    decal(f"{name}_tag", f"{D20}/gift_tag.png", 0.26, (0.18, -s / 2 - 0.012, hgt * 0.55), rot=(90, 0, 8), alpha=True).parent = root
    lid = empty(f"{name}_lid"); lid.parent = root; lid.location = (0, 0, hgt)
    box(f"{name}_lidbox", (s + 0.05, s + 0.05, 0.1), (0, 0, 0.05), redm).parent = lid
    box(f"{name}_lidr1", (0.1, s + 0.06, 0.104), (0, 0, 0.05), gold).parent = lid
    box(f"{name}_lidr2", (s + 0.06, 0.1, 0.104), (0, 0, 0.05), gold).parent = lid
    bow(f"{name}_bow", (0, 0, 0.12), s=1.4, parent=lid)
    return root, lid


def sack(name="sack", loc=(0, 0, 0)):
    """Santa's big brown sack (open at the top), origin on the floor."""
    root = empty(name, loc)
    m = mat_flat("sack20", (0.45, 0.3, 0.16), rough=0.95)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1.0, location=(0, 0, 0.62))
    s = bpy.context.object; s.name = f"{name}_bag"; s.scale = (0.42, 0.38, 0.68)
    tx = bpy.data.textures.get("sack20") or bpy.data.textures.new("sack20", "CLOUDS"); tx.noise_scale = 0.3
    md = s.modifiers.new("d", "DISPLACE"); md.texture = tx; md.strength = 0.05
    s.data.materials.append(m); bpy.ops.object.shade_smooth(); s.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=0.17, minor_radius=0.035, location=(0, 0, 1.28))
    t = bpy.context.object; t.data.materials.append(mat_flat("rope20", (0.75, 0.6, 0.35), rough=0.9)); t.parent = root
    return root


def sleigh(name="sleigh"):
    """Santa's sleigh: red curved body, gold trim, a seat, long gold runners curling up at the front. Faces +X;
    origin on the ground under the seat. Returns (root, seat height)."""
    root = empty(name)
    redm = mat_flat("sleighred20", (0.75, 0.04, 0.05), rough=0.35, metal=0.2)
    gold = mat_flat("sleighgold20", (0.95, 0.75, 0.25), metal=1.0, rough=0.25)
    box(f"{name}_floor", (1.7, 1.0, 0.1), (0.1, 0, 0.45), redm, bevel=0.03).parent = root
    for sy in (-1, 1):
        box(f"{name}_side{sy}", (1.7, 0.08, 0.55), (0.1, sy * 0.5, 0.75), redm, bevel=0.03).parent = root
        box(f"{name}_trim{sy}", (1.72, 0.1, 0.05), (0.1, sy * 0.5, 1.03), gold).parent = root
    box(f"{name}_back", (0.1, 1.08, 0.95), (-0.75, 0, 0.95), redm, bevel=0.04).parent = root
    box(f"{name}_front", (0.1, 1.08, 0.5), (0.95, 0, 0.72), redm, bevel=0.04).parent = root
    box(f"{name}_seat", (0.5, 0.9, 0.1), (-0.45, 0, 0.62), mat_flat("sleighseat20", (0.15, 0.4, 0.15), rough=0.6)).parent = root
    for sy in (-1, 1):
        box(f"{name}_run{sy}", (2.3, 0.05, 0.05), (0.15, sy * 0.45, 0.06), gold).parent = root
        b = box(f"{name}_curl{sy}", (0.45, 0.05, 0.05), (1.38, sy * 0.45, 0.22), gold); b.rotation_euler = (0, math.radians(-50), 0); b.parent = root
        for k, x in enumerate((-0.55, 0.65)):
            box(f"{name}_strut{sy}{k}", (0.05, 0.05, 0.4), (x, sy * 0.45, 0.25), gold).parent = root
    return root, 0.67


def armchair(loc, rot_z=0.0, name="armchair"):
    """Santa's big red armchair (seat height 0.48); facing -Y before rot_z."""
    root = empty(name, loc); root.rotation_euler = (0, 0, math.radians(rot_z))
    m = mat_flat("armchair20", (0.6, 0.05, 0.06), rough=0.7)
    gold = mat_flat("armgold20", (0.85, 0.65, 0.2), metal=0.8, rough=0.3)
    box(f"{name}_seat", (0.8, 0.75, 0.42), (0, 0.05, 0.21), m, bevel=0.04).parent = root
    box(f"{name}_back", (0.8, 0.18, 1.0), (0, 0.42, 0.8), m, bevel=0.05).parent = root
    for sx in (-1, 1):
        box(f"{name}_arm{sx}", (0.15, 0.75, 0.25), (sx * 0.42, 0.05, 0.55), m, bevel=0.04).parent = root
    box(f"{name}_crest", (0.84, 0.2, 0.06), (0, 0.42, 1.32), gold).parent = root
    return root


def phone_prop(name="phone"):
    root = empty(name)
    box(f"{name}_body", (0.075, 0.155, 0.008), (0, 0, 0.004), mat_flat("phonebody20", (0.05, 0.05, 0.06), rough=0.3), bevel=0.004).parent = root
    return root


def snowman(loc, name="snowman"):
    root = empty(name, loc)
    snow = mat_flat("snowman20", (0.95, 0.96, 1.0), rough=0.9)
    for k, (r, z) in enumerate(((0.38, 0.33), (0.28, 0.9), (0.2, 1.3))):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=r, location=(0, 0, z))
        o = bpy.context.object; o.data.materials.append(snow); bpy.ops.object.shade_smooth(); o.parent = root
    coal = mat_flat("coal20", (0.02, 0.02, 0.02))
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.025, location=(sx * 0.07, -0.18, 1.36))
        o = bpy.context.object; o.data.materials.append(coal); o.parent = root
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.03, depth=0.16, location=(0, -0.26, 1.3))
    n = bpy.context.object; n.rotation_euler = (math.radians(90), 0, 0); n.data.materials.append(mat_flat("carrot20", (0.95, 0.45, 0.05))); n.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=0.19, minor_radius=0.04, location=(0, 0, 1.13))
    s = bpy.context.object; s.data.materials.append(mat_flat("scarf20", (0.8, 0.05, 0.08))); s.parent = root
    return root


def snow(cam, n, center, size=(4.0, 3.0, 3.5), count=260, seed=1, speed=0.03, flake=0.014, emit=0.35, near=1.0):
    """Falling snow in a box round `center` (seen by `cam`): little discs drifting down, always turned to the camera."""
    r = random.Random(seed)
    m = mat_flat("flake20", (1.0, 1.0, 1.0), rough=1.0, emit=(1.0, 1.0, 1.0), emit_strength=emit)
    fall = speed * n
    for k in range(count):
        x = center[0] + r.uniform(-size[0] / 2, size[0] / 2)
        y = center[1] + r.uniform(-size[1] / 2, size[1] / 2)
        z0 = center[2] + r.uniform(-size[2] / 2, size[2] / 2 + fall)
        if (Vector((x, y, z0)) - cam.cam.location).length < near:
            continue
        bpy.ops.mesh.primitive_circle_add(vertices=6, radius=flake * r.uniform(0.6, 1.3), fill_type="TRIFAN", location=(x, y, z0))
        o = bpy.context.object; o.name = f"flake{k}"; o.data.materials.append(m); o.visible_shadow = False
        face_cam(o, cam.cam)
        dx = r.uniform(-0.15, 0.15) * n / 24
        key_loc(o, 1, (x, y, z0), interp="LINEAR"); key_loc(o, n, (x + dx, y, z0 - fall * r.uniform(0.8, 1.2)), interp="LINEAR")


# ============================================================================ sets
def snowy(night=True):
    """Episode 19's street under snow: white lawns, snow caps on the roofs, Christmas lights along your baby's eaves, a
    wreath on his door, a snowman in his yard, a brick chimney on his roof."""
    ep19.suburb(night=night)
    snowm = mat_flat("snowground20", (0.9, 0.92, 0.97), rough=0.95)
    lawn = bpy.data.objects.get("lawn19")
    if lawn:
        lawn.data.materials.clear(); lawn.data.materials.append(snowm)
    for o in list(bpy.data.objects):
        if o.type == "MESH" and ("_roof-1" in o.name or "_roof1" in o.name):
            cap = o.copy(); cap.data = o.data.copy(); bpy.context.scene.collection.objects.link(cap)
            cap.data.materials.clear(); cap.data.materials.append(snowm)
            n = o.matrix_world.to_3x3() @ Vector((0, 0, 1))
            cap.matrix_world = o.matrix_world.copy(); cap.location = o.matrix_world.translation + n.normalized() * 0.07
            cap.scale = (0.98, 0.99, 0.6)
    ep19_house_lights("hyou", 7.0, 2.9)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.25, minor_radius=0.07, location=(DOOR_X, 3.4, 1.6))
    wr = bpy.context.object; wr.name = "wreath20"; wr.rotation_euler = (math.radians(90), 0, 0); wr.data.materials.append(mat_flat("wreath20", (0.05, 0.3, 0.1), rough=0.8))
    bow("wreathbow", (DOOR_X, 3.33, 1.4), s=0.5)
    snowman((3.4, 1.2, 0), name="snowman20")
    box("chimney20", (0.7, 0.7, 1.7), (1.5, 7.0, 4.5), mat_tex("brick20", "brick_wall_02", scale=1.0), uv_scale=1.0)
    box("chimneycap20", (0.8, 0.8, 0.1), (1.5, 7.0, 5.38), mat_flat("chimneycap20", (0.35, 0.35, 0.36)))
    box("chimneysnow20", (0.78, 0.78, 0.06), (1.5, 7.0, 5.45), snowm)


def ep19_house_lights(name, w, h, front_y=3.5, pitch=35.0):
    """Fairy lights along the front gable edges and the eaves of a house from episode 19's gable_house()."""
    rh = (w / 2) * math.tan(math.radians(pitch))
    cols = [(1.0, 0.2, 0.2), (0.3, 1.0, 0.4), (0.3, 0.5, 1.0), (1.0, 0.85, 0.3)]
    mats = [mat_flat(f"xl20_{i}", c, emit=c, emit_strength=4.0) for i, c in enumerate(cols)]
    pts = []
    for sx in (-1, 1):
        for i in range(14):
            t = i / 13
            pts.append((sx * (w / 2) * (1 - t), front_y - 0.08, h + rh * t + 0.05))
    for i, p in enumerate(pts):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.045, location=p)
        o = bpy.context.object; o.data.materials.append(mats[i % 4]); o.visible_shadow = False


def living_xmas(morning=False):
    """Your (Dale's) living room at Christmas: episode 15's room, a lit Christmas tree with presents in the corner by
    the couch; cosy lamp light by night, warm sun by morning."""
    ep15.living_room()
    for o in list(bpy.data.objects):
        if "potted_plant" in o.name:
            for c in [o] + list(o.children_recursive):
                c.hide_render = True; c.hide_viewport = True
    xmas_tree((-1.75, 1.95, 0.0), h=2.1)
    if not morning:
        for o in bpy.data.objects:
            if o.type == "LIGHT" and o.data.type in ("SUN", "AREA") and not o.name.startswith("xtree"):
                o.data.energy *= 0.25
        world_color((0.03, 0.04, 0.08), 0.3)
        point("lamp20", (0.6, 0.6, 2.2), energy=120, color=WARM, radius=0.4, shadow=True)
    else:
        area("morning20", (2.4, 0.5, 1.6), (-0.5, 1.5, 0.8), energy=140, size=1.6, color=(1.0, 0.8, 0.55), shadow=True)
        for o in bpy.data.objects:
            if o.type == "LIGHT" and o.data.type in ("SUN", "AREA") and o.name != "morning20" and not o.name.startswith("xtree"):
                o.data.energy *= 0.6


def north_pole(chair=True):
    ep11.north_pole()
    if chair:
        armchair((0.0, 1.6, 0.0), rot_z=0, name="santachair")


def kneel_behind_box(n, sd=True):
    """Dale on his knees right behind the open present, arms round your baby's shoulders (your baby faces us)."""
    dale = dale_x((PX, PY + 0.62, 0), rot_z=0, sd=sd)
    pose(dale, ep14.KNEEL_LEVEL)
    knee = min(("LeftLeg", "RightLeg"), key=lambda b: dale.world(b).z)
    settle(dale, knee, 0.06)
    piv = rocker(dale, at="knees")
    rock(piv, [(1, 14.0), (n, 16.0)])
    for side, dx in (("Left", 0.2), ("Right", -0.2)):                         # facing -Y: left is +X
        hold(dale, side, (PX + dx, PY - 0.05, 0.62), piv=piv, name=f"hug_{side}")
    return dale, piv


# ============================================================================ SHOTS: you are Dale
@shot
def sh01():
    """You are DALE. - close on Dale in a Santa hat, his glowing Christmas tree behind him, beaming."""
    n = frames_of("sh01")
    closeup()
    living_xmas()
    dale = dale_x((-0.95, 1.05, 0), rot_z=20)
    idle(dale, n)
    face(dale, 1, LOVE); blink(dale, [18])
    hd = head(dale)
    cam = Cam(lens=40, loc=tuple(hd + Vector((0.55, -1.05, 0.0))), target=tuple(hd + Vector((-0.12, 0.0, -0.12))))
    cam.key(1, loc=tuple(hd + Vector((0.55, -1.05, 0.0)))); cam.key(n, loc=tuple(hd + Vector((0.45, -0.85, -0.01))))
    face_light(cam, energy=18, size=1.0, color=WARM)
    return n


@shot
def sh02():
    """It's CHRISTMAS. - night: the snowy street, your baby's house strung with lights, a snowman, snow falling."""
    n = frames_of("sh02")
    closeup()
    snowy()
    cam = Cam(lens=26, loc=(4.0, -6.2, 1.7), target=(0.4, 3.0, 2.4))
    cam.key(1, loc=(4.0, -6.2, 1.7)); cam.key(n, loc=(3.6, -5.6, 1.7))
    snow(cam, n, (2.4, -2.5, 2.0), size=(6.0, 6.0, 4.0), count=320, seed=2)
    return n


@shot
def sh03():
    """Snow is falling... - Dale in the snow outside your baby's house, face up, catching snowflakes, dreamy."""
    n = frames_of("sh03")
    closeup()
    snowy()
    dale = dale_x((1.2, -2.0, 0), rot_z=15)
    idle(dale, n)
    look_at(dale, empty("skylook03", (1.0, -4.0, 4.5)), 0.7)
    hd = head(dale)
    t = empty("palm03", hd + Vector((-0.28, -0.3, -0.35)))
    hand_ik(dale, "Right", t)                                                 # facing ~-Y: right is -X
    face(dale, 1, DREAMY)
    cam = Cam(lens=35, loc=tuple(hd + Vector((0.35, -1.6, -0.2))), target=tuple(hd + Vector((0, 0, -0.25))))
    cam.key(1, loc=tuple(hd + Vector((0.35, -1.6, -0.2)))); cam.key(n, loc=tuple(hd + Vector((0.3, -1.35, -0.2))))
    face_light(cam, energy=30, size=1.2, color=NIGHT)
    snow(cam, n, hd + Vector((0, -0.6, 0.0)), size=(2.4, 1.8, 2.4), count=220, seed=3)
    return n


def dale_on_couch(n, x=0.2):
    living_xmas()
    dale = dale_x()
    ep15.couch_sit(dale, x)
    return dale


@shot
def sh04():
    """And all you want for Christmas - Dale alone on his couch by the tree, a long sigh."""
    n = frames_of("sh04")
    closeup()
    dale = dale_on_couch(n)
    piv = rocker(dale)
    rock(piv, [(1, 0.0), (20, 6.0), (n, 4.0)])
    face(dale, 1, dict(SAD, eyeBlinkLeft=0.3, eyeBlinkRight=0.3))
    cam = Cam(lens=32, loc=(0.0, -0.7, 1.25), target=(-0.15, 2.1, 0.95))
    cam.key(1, loc=(0.0, -0.7, 1.25)); cam.key(n, loc=(0.0, -0.4, 1.22))
    face_light(cam, energy=16, size=1.2, color=WARM)
    return n


@shot
def sh05():
    """is to spend time with your BABY. - Dale on the couch gazing at a framed photo of his baby on the side table;
    hearts."""
    n = frames_of("sh05")
    closeup()
    dale = dale_on_couch(n, x=-0.4)
    box("sidetable20", (0.4, 0.4, 0.5), (0.25, 1.45, 0.25), mat_flat("sidetable20m", (0.45, 0.28, 0.14), rough=0.5))
    decal("photo20", f"{D20}/photo_baby.png", 0.26, (0.25, 1.43, 0.5 + 0.16), rot=(78, 0, 20), rough=0.9)
    look_at(dale, empty("look_photo", (0.25, 1.43, 0.66)), 0.75)
    face(dale, 1, LOVE); blink(dale, [26])
    cam = Cam(lens=32, loc=(0.75, 0.0, 1.2), target=(-0.05, 1.85, 0.85))
    cam.key(1, loc=(0.75, 0.0, 1.2)); cam.key(n, loc=(0.7, 0.2, 1.18))
    face_light(cam, energy=12, size=1.0, color=WARM)
    hearts(cam, head(dale) + Vector((0.05, -0.1, 0.25)), n, count=6, f0=3, seed=5, size=0.08, emit=0.3)
    return n


# ============================================================================ SHOTS: he hates you
def open_door(name="hyou", door_x=DOOR_X, front_y=3.5):
    """Cut a real doorway into a gable house from episode 19 (a short warm hallway behind it) and hang the door on a
    hinge at its left edge (rotation +Z opens it inward). Returns the hinge."""
    walls = bpy.data.objects[f"{name}_walls"]
    hide(f"{name}_door")
    cut = box("doorcut20", (1.0, 2.6, 2.1), (door_x, front_y + 1.2, 1.05))
    md = walls.modifiers.new("doorhole", "BOOLEAN"); md.object = cut; md.operation = "DIFFERENCE"; md.solver = "EXACT"
    ep6.bake_mods(walls)
    bpy.data.objects.remove(cut, do_unlink=True)
    lib._cube_uv(walls, 0.5)
    box("hall_end20", (1.0, 0.1, 2.1), (door_x, front_y + 2.4, 1.05),
        mat_tex("hall20", "painted_plaster_wall", scale=1.0, tint=(0.95, 0.85, 0.72)), uv_scale=0.5)
    plane("hall_floor20", (1.0, 2.5), (door_x, front_y + 1.2, 0.004), mat_tex("hallfl20", "wood_floor", scale=1.0, tint=(0.7, 0.55, 0.42)), uv_scale=0.6)
    point("hallglow20", (door_x, front_y + 1.6, 1.9), energy=150, color=(1.0, 0.85, 0.65), radius=0.3, shadow=True)
    h = empty("door20", (door_x - 0.5, front_y - 0.03, 0))
    box("door20_panel", (1.0, 0.06, 2.08), (0.5, 0.0, 1.04), mat_flat("door20m", (0.42, 0.2, 0.1), rough=0.45), bevel=0.02).parent = h
    return h


@shot
def sh06():
    """But your baby HATES you. - Dale's point of view at your baby's door: he stands in the doorway in his pyjamas
    and glares at you like you are garbage."""
    n = frames_of("sh06")
    closeup()
    snowy()
    h = open_door()
    ep15.door_keys(h, [(1, 80)])
    hide("wreathbow", "wreath20")
    wb = bpy.data.objects.get("wreathbow")
    for c in (wb.children_recursive if wb else []):                          # hiding an empty leaves its children
        c.hide_render = True; c.hide_viewport = True
    bb = baby((DOOR_X, 3.75, 0), rot_z=0)
    idle(bb, n)
    hb = head(bb)
    eye = Vector((DOOR_X + 0.05, 2.3, hb.z - 0.02))
    look_keys(bb, empty("lookdale06", eye), [(1, 0.9)])
    face(bb, 1, GROSSED)
    cam = Cam(lens=32, loc=tuple(eye), target=tuple(hb + Vector((0, 0, -0.25))))
    cam.key(1, loc=tuple(eye)); cam.key(n, loc=tuple(eye + Vector((0, 0.2, 0))))
    face_light(cam, energy=20, size=1.0, color=NIGHT)
    snow(cam, n, eye + Vector((0, 0.6, 0)), size=(2.0, 1.2, 2.2), count=140, seed=6)
    return n


@shot
def sh07():
    """He won't open the door. - Dale on the snowy doorstep knocking and knocking; nothing."""
    n = frames_of("sh07")
    closeup()
    snowy()
    dale = dale_x((DOOR_X + 0.15, 2.85, 0), rot_z=180)
    idle(dale, n)
    k = empty("knock07")
    for i, f in enumerate(range(1, n + 1, 5)):
        key_loc(k, f, (DOOR_X + 0.3, 3.33 if i % 2 else 3.22, 1.4))
    hand_ik(dale, "Right", k)                                                 # facing +Y: right is +X
    face(dale, 1, dict(LOVE, eyeBlinkLeft=0.0, eyeBlinkRight=0.0))
    cam = Cam(lens=30, loc=(DOOR_X + 1.9, 1.7, 1.55), target=(DOOR_X + 0.1, 3.2, 1.35))
    cam.key(1, loc=(DOOR_X + 1.9, 1.7, 1.55)); cam.key(n, loc=(DOOR_X + 1.75, 1.85, 1.53))
    face_light(cam, energy=26, size=1.2, color=NIGHT)
    snow(cam, n, (DOOR_X + 0.8, 2.6, 1.6), size=(2.6, 2.0, 2.6), count=180, seed=7)
    return n


@shot
def sh08():
    """He won't answer your calls. - on his nightstand his phone lights up: DALE is calling... then CALL DECLINED."""
    n = frames_of("sh08")
    ep16.bedroom()
    ns = Vector((1.2, 1.9, 0.62))
    ph = phone_prop(); ph.location = ns + Vector((0, -0.05, 0.0)); ph.rotation_euler = (0, 0, math.radians(12))
    scr1 = decal("scr_call", f"{D20}/phone_call.png", 0.068, (0, 0, 0.0085), rot=(0, 0, 0), emit=1.2); scr1.parent = ph
    scr2 = decal("scr_decl", f"{D20}/phone_declined.png", 0.068, (0, 0, 0.0086), rot=(0, 0, 0), emit=1.2); scr2.parent = ph
    flip = 24
    lib.hide_after(scr1, flip)
    scr2.hide_render = True; scr2.keyframe_insert("hide_render", frame=1)
    scr2.hide_render = False; scr2.keyframe_insert("hide_render", frame=flip)
    base = ph.location.copy()
    for f in range(1, flip, 2):
        key_loc(ph, f, base + Vector((0.004 if (f // 2) % 2 else -0.004, 0, 0)))
    key_loc(ph, flip, base)
    box("nstop20", (0.5, 0.45, 0.04), (ns.x, ns.y, ns.z - 0.02), mat_flat("nstop20m", (0.4, 0.26, 0.14), rough=0.5))
    cam = Cam(lens=50, loc=tuple(ns + Vector((0.05, -0.32, 0.36))), target=tuple(ns + Vector((0, -0.04, 0))))
    cam.key(1, loc=tuple(ns + Vector((0.05, -0.32, 0.36)))); cam.key(n, loc=tuple(ns + Vector((0.04, -0.27, 0.31))))
    area("phonekey20", tuple(ns + Vector((-0.4, -0.4, 0.8))), tuple(ns), energy=8, size=0.6, color=NIGHT)
    return n


@shot
def sh09():
    """He even changed his NAME. - his snowy mailbox: the name plate DALE'S BABY crossed out, GO AWAY; Dale reads it."""
    n = frames_of("sh09")
    closeup()
    snowy()
    mb = Vector((2.3, -1.15, 0))
    ep18.mailbox(tuple(mb))
    decal("nameplate20", f"{D20}/nameplate.png", 0.42, (mb.x, mb.y - 0.27, 1.13), rot=(90, 0, 0))
    box("mbsnow20", (0.26, 0.5, 0.05), (mb.x, mb.y, 1.33), mat_flat("mbsnow20m", (0.92, 0.94, 0.98), rough=0.95))
    dale = dale_x((mb.x + 0.55, mb.y - 0.7, 0), rot_z=35)
    idle(dale, n)
    look_at(dale, empty("look_plate", (mb.x, mb.y - 0.27, 1.13)), 0.75)
    face(dale, 1, dict(SAD, browInnerUp=1.0))
    cam = Cam(lens=30, loc=(mb.x - 0.95, mb.y - 2.0, 1.4), target=(mb.x + 0.2, mb.y - 0.35, 1.2))
    cam.key(1, loc=(mb.x - 0.95, mb.y - 2.0, 1.4)); cam.key(n, loc=(mb.x - 0.85, mb.y - 1.8, 1.38))
    face_light(cam, energy=26, size=1.2, color=NIGHT)
    snow(cam, n, (mb.x, mb.y - 0.4, 1.4), size=(2.6, 2.0, 2.6), count=170, seed=9)
    return n


# ============================================================================ SHOTS: dear Santa
def writing_table(n):
    """Dale at the dining table (episode 17's room) by candlelight, writing; the tree glowing behind."""
    ep17.dining_room()
    ep18.clear_table()
    ep18.dim_dinner(top=60, fill=35, candle=15, room=0.6)
    xmas_tree((-1.6, 2.3, 0.0), h=2.0)
    dale = dale_x()
    ep17.seat(dale, "crush", hands_on_table=False)
    return dale


@shot
def sh10():
    """So you write a letter to SANTA. - Dale at the table by candlelight, tongue out, writing; the tree behind."""
    n = frames_of("sh10")
    closeup()
    dale = writing_table(n)
    lx, ly = 0.38, 1.62 - 0.38
    decal("letter20", f"{D20}/letter_santa.png", 0.2, (lx, ly, TOP_Z + 0.009), rot=(0, 0, 0), rough=1.0)
    hold(dale, "Left", (lx + 0.16, ly + 0.03, TOP_Z + 0.03), name="letter_hold")
    w = empty("write10")
    for k, f in enumerate(range(1, n + 3, 3)):
        key_loc(w, f, (lx - 0.05 + 0.03 * ((k % 4) / 3.0), ly - 0.03 - 0.004 * (k // 4) + (0.01 if k % 2 else 0.0),
                       TOP_Z + 0.04 + (0.012 if k % 2 else 0.0)))
    hand_ik(dale, "Right", w)
    on_bone(dale, ep18.pen_prop(), "RightHand", (0.0, 0.07, 0.02), rot=(0, 0, 0))
    face(dale, 1, dict(LOVE, tongueOut=0.45, jawOpen=0.12))
    look_at(dale, empty("look_letter10", (lx, ly, TOP_Z)), 0.55)
    cam = Cam(lens=30, loc=(0.8, -0.35, 1.55), target=(0.15, 1.6, 1.1))
    cam.key(1, loc=(0.8, -0.35, 1.55)); cam.key(n, loc=(0.75, -0.15, 1.52))
    face_light(cam, energy=20, size=1.0, color=WARM)
    return n


def letter_insert(n, part):
    ep17.dining_room()
    ep18.clear_table()
    ep18.dim_dinner(top=25, fill=15, candle=6, room=0.3)
    lx, ly = 0.3, 0.72
    decal("letter20", f"{D20}/letter_santa.png", 0.2, (lx, ly, TOP_Z + 0.009), rot=(0, 0, 0), rough=1.0)
    pen = ep18.pen_prop(); pen.location = (lx - 0.14, ly - 0.02, TOP_Z + 0.014); pen.rotation_euler = (0, 0, math.radians(-20))
    yc = ly + 0.06 if part == 0 else ly - 0.055
    cam = Cam(lens=50, loc=(lx + 0.03, yc - 0.16, TOP_Z + 0.34), target=(lx, yc, TOP_Z))
    cam.key(1, loc=(lx + 0.03, yc - 0.16, TOP_Z + 0.34)); cam.key(n, loc=(lx + 0.02, yc - 0.13, TOP_Z + 0.29))
    area("letterkey20", (lx - 0.3, ly - 0.4, TOP_Z + 0.8), (lx, ly, TOP_Z), energy=6, size=0.6, color=WARM)
    return cam


@shot
def sh11():
    """"Dear Santa, I've been a very good boy." - the letter, top half."""
    n = frames_of("sh11")
    letter_insert(n, 0)
    return n


@shot
def sh12():
    """"All I want for Christmas is my BABY." - the letter, bottom half."""
    n = frames_of("sh12")
    letter_insert(n, 1)
    return n


@shot
def sh13():
    """"Love, Dale." - out in the snow, Dale kisses his letter and posts it in the LETTERS TO SANTA box."""
    n = frames_of("sh13")
    closeup()
    snowy()
    mb = Vector((-1.6, -1.6, 0))
    root = empty("santabox", mb)
    redm = mat_flat("santabox20", (0.8, 0.05, 0.06), rough=0.4)
    box("santabox_body", (0.5, 0.45, 0.9), (0, 0, 0.75), redm, bevel=0.03).parent = root
    cylinder("santabox_top", 0.25, 0.45, (0, 0, 1.2), redm, rot=(90, 0, 0), verts=24).parent = root
    box("santabox_slot", (0.3, 0.02, 0.04), (0, -0.235, 1.1), mat_flat("slot20", (0.02, 0.02, 0.02))).parent = root
    decal("santabox_sign", f"{D20}/santa_sign.png", 0.42, (0, -0.236, 0.75), rot=(90, 0, 0)).parent = root
    box("santabox_snow", (0.52, 0.47, 0.05), (0, 0, 1.47), mat_flat("sbsnow20", (0.92, 0.94, 0.98))).parent = root
    dale = dale_x((mb.x + 0.05, mb.y - 0.7, 0), rot_z=180)
    idle(dale, n)
    hd = head(dale)
    t = empty("post13")
    slot = mb + Vector((0.0, -0.3, 1.1))
    for f, p in ((1, hd + Vector((0.08, 0.2, -0.12))), (12, hd + Vector((0.08, 0.2, -0.12))), (26, slot), (n, slot + Vector((0.06, -0.12, -0.25)))):
        key_loc(t, f, p)
    hand_ik(dale, "Right", t)                                                 # facing +Y: right is +X
    env = ep18.envelope("env13")
    for f, p in ((1, hd + Vector((0.08, 0.24, -0.1))), (12, hd + Vector((0.08, 0.24, -0.1))), (26, slot + Vector((0, 0.06, 0.02))),
                 (30, slot + Vector((0, 0.25, 0.0)))):
        key_loc(env, f, p)
    lib.hide_after(env, 30)
    face(dale, 1, dict(LOVE, mouthPucker=0.9, mouthSmileLeft=0.0, mouthSmileRight=0.0)); face(dale, 14, BEAM)
    cam = Cam(lens=32, loc=(mb.x + 1.6, mb.y - 1.9, 1.5), target=(mb.x + 0.05, mb.y - 0.4, 1.3))
    cam.key(1, loc=(mb.x + 1.6, mb.y - 1.9, 1.5)); cam.key(n, loc=(mb.x + 1.45, mb.y - 1.75, 1.48))
    face_light(cam, energy=26, size=1.2, color=NIGHT)
    snow(cam, n, (mb.x + 0.5, mb.y - 0.8, 1.5), size=(2.6, 2.0, 2.6), count=180, seed=13)
    return n


# ============================================================================ SHOTS: Santa
def santa_reading(n, sd=True, tears_on=False):
    north_pole()
    sa = larry_santa((0.0, 1.62, 0), rot_z=0, sd=sd)
    sit_level(sa, 0.48)
    sp = sa.world("Spine1", frame=1)
    lt = decal("letter20s", f"{D20}/letter_santa.png", 0.19, sp + Vector((0.0, -0.34, -0.1)), rot=(55, 0, 0), rough=1.0)
    for side, dx in (("Left", 0.1), ("Right", -0.1)):                         # facing -Y: left is +X
        hold(sa, side, sp + Vector((dx, -0.32, -0.17)), name=f"read_{side}")
    look_at(sa, empty("look_letter20", sp + Vector((0, -0.34, -0.1))), 0.55)
    return sa, lt, sp


@shot
def sh14():
    """Santa reads your letter. - the North Pole: Santa (Larry) in his big red armchair in the snow, reading."""
    n = frames_of("sh14")
    closeup()
    sa, lt, sp = santa_reading(n)
    face(sa, 1, dict(SERENE, eyeBlinkLeft=0.2, eyeBlinkRight=0.2)); blink(sa, [24])
    cam = Cam(lens=32, loc=(0.9, -1.6, 1.3), target=(0.0, 1.4, 1.0))
    cam.key(1, loc=(0.9, -1.6, 1.3)); cam.key(n, loc=(0.8, -1.35, 1.28))
    face_light(cam, energy=14, size=1.2)
    return n


@shot
def sh15():
    """Santa CRIES. - close on Santa: his face crumples, fountain tears."""
    n = frames_of("sh15")
    closeup()
    sa, lt, sp = santa_reading(n)
    sob(sa, 1, n)
    tears(sa, n)
    hd = head(sa)
    cam = Cam(lens=45, loc=tuple(hd + Vector((0.12, -0.75, 0.02))), target=tuple(hd + Vector((0, 0, -0.04))))
    cam.key(1, loc=tuple(hd + Vector((0.12, -0.75, 0.02)))); cam.key(n, loc=tuple(hd + Vector((0.1, -0.62, 0.01))))
    face_light(cam, energy=14, size=1.0)
    return n


@shot
def sh16():
    """He has never read anything so BEAUTIFUL. - Santa clutches the letter to his heart and rocks, sobbing."""
    n = frames_of("sh16")
    closeup()
    north_pole()
    sa = larry_santa((0.0, 1.62, 0), rot_z=0)
    sit_level(sa, 0.48)
    piv = rocker(sa)
    sp = sa.world("Spine1", frame=1)
    lt = decal("letter20h", f"{D20}/letter_santa.png", 0.17, sp + Vector((0.0, -0.17, 0.02)), rot=(90, 0, 0), rough=1.0)
    glue(lt, piv)
    for side, dx in (("Left", 0.07), ("Right", -0.07)):
        hold(sa, side, sp + Vector((dx, -0.19, 0.02)), piv=piv, name=f"clutch_{side}")
    ep15.crying_larry(sa, n, piv, amp=3.0, period=8)
    cam = Cam(lens=36, loc=(0.35, -0.9, 1.25), target=(0.0, 1.5, 1.05))
    cam.key(1, loc=(0.35, -0.9, 1.25)); cam.key(n, loc=(0.32, -0.7, 1.23))
    face_light(cam, energy=14, size=1.0)
    hearts(cam, head(sa) + Vector((0, -0.05, 0.3)), n, count=5, f0=6, seed=16, size=0.1)
    return n


@shot
def sh17():
    """So Santa jumps in his sleigh, - at the North Pole Santa hops into his sleigh with a big grin."""
    n = frames_of("sh17")
    closeup()
    north_pole(chair=False)
    sl, seat_z = sleigh()
    sl.location = (0.2, 2.6, 0); sl.rotation_euler = (0, 0, math.radians(180))
    sa = larry_santa((0.0, 0.0, 0), rot_z=0)
    idle(sa, n)
    for f, p in ((1, (1.2, 2.0, 0)), (10, (1.1, 2.2, 0)), (17, (0.55, 2.55, 0.55)), (24, (0.3, 2.6, 0.22)), (n, (0.3, 2.6, 0.22))):
        sa.rig.location = p; sa.rig.keyframe_insert("location", frame=f)
    face(sa, 1, BEAM); face(sa, 20, dict(TADA, mouthSmileLeft=1.0, mouthSmileRight=1.0))
    cam = Cam(lens=30, loc=(1.9, -0.6, 1.45), target=(0.6, 2.4, 1.1))
    cam.key(1, loc=(1.9, -0.6, 1.45)); cam.key(n, loc=(1.75, -0.45, 1.45))
    face_light(cam, energy=14, size=1.2)
    return n


def flying_sleigh(n, keys, sd=True):
    """Santa seated in his flying sleigh; keys = [(frame, (x, y, z))] for the sleigh, facing +X."""
    sl, seat_z = sleigh()
    sa = larry_santa((0, 0, 0), rot_z=90, sd=sd)
    sa.rig.location = (-0.45, 0, 0); sit_level(sa, seat_z)
    sa.rig.parent = sl
    for f, p in keys:
        key_loc(sl, f, p, interp="LINEAR")
    return sl, sa


@shot
def sh18():
    """he flies to your baby's house, - the sleigh streaks across a huge full moon above the snowy rooftops."""
    n = frames_of("sh18")
    closeup()
    snowy()
    moon = mat_flat("bigmoon20", (1.0, 1.0, 0.95), emit=(1.0, 0.98, 0.9), emit_strength=2.2)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=9.0, location=(-4.0, 62.0, 31.0))
    bpy.context.object.data.materials.append(moon)
    ep11.ep5.stars(400, 500, seed=20)
    sl, sa = flying_sleigh(n, [(1, (-16.0, 46.0, 26.0)), (n, (6.0, 46.0, 30.0))])
    sl.scale = (1.8, 1.8, 1.8)
    face(sa, 1, BEAM)
    cam = Cam(lens=30, loc=(8.0, -4.0, 2.0), target=(-3.0, 46.0, 27.0), clip_end=3000)
    return n


@shot
def sh19():
    """he slides down the chimney, - on your baby's snowy roof Santa drops down the chimney, feet first."""
    n = frames_of("sh19")
    closeup()
    snowy()
    sa = larry_santa((1.5, 7.0, 0), rot_z=0)
    sa.hold("137_28", 3700)
    top = 5.48
    for f, z in ((1, top), (8, top + 0.12), (14, top - 0.4), (24, top - 1.2), (n, top - 2.2)):
        sa.rig.location = (1.5, 7.0, z); sa.rig.keyframe_insert("location", frame=f)
    face(sa, 1, BEAM); face(sa, 10, dict(SHOCK, mouthSmileLeft=0.6, mouthSmileRight=0.6))
    cam = Cam(lens=30, loc=(3.5, 4.4, 6.3), target=(1.5, 7.0, 6.0))
    cam.key(1, loc=(3.5, 4.4, 6.3)); cam.key(n, loc=(3.35, 4.55, 6.2))
    face_light(cam, energy=40, size=1.4, color=NIGHT)
    snow(cam, n, (2.2, 6.0, 6.0), size=(3.0, 3.0, 3.0), count=200, seed=19)
    return n


@shot
def sh20():
    """and he STUFFS your baby in his sack. - in his bedroom: Santa pulls the sack up over your baby, who screams."""
    n = frames_of("sh20")
    closeup()
    ep16.bedroom()
    bb = baby((0.6, -0.2, 0), rot_z=0)
    idle(bb, n)
    sk = sack("sack20", (0.6, -0.2, 0))
    for f, s in ((1, (0.6, 0.6, 0.25)), (8, (0.65, 0.65, 0.3)), (30, (1.0, 1.0, 1.0)), (n, (1.02, 1.02, 1.0))):
        key_scale(sk, f, s)
    sa = larry_santa((1.35, -0.25, 0), rot_z=-90)
    idle(sa, n)
    for side, dz in (("Left", 0.05), ("Right", -0.05)):
        t = empty(f"sackhand_{side}")
        key_loc(t, 1, (0.95, -0.2 + dz, 0.55)); key_loc(t, 30, (0.82, -0.2 + dz, 1.25)); key_loc(t, n, (0.82, -0.2 + dz, 1.27))
        hand_ik(sa, side, t)
    face(bb, 1, SHOCK)
    for f in range(4, n + 1, 3):
        face(bb, f, dict(SCREAM, jawOpen=1.0 if (f // 3) % 2 else 0.8))
    face(sa, 1, BEAM)
    cam = Cam(lens=30, loc=(0.85, -2.6, 1.45), target=(0.85, -0.1, 1.2))
    cam.key(1, loc=(0.85, -2.6, 1.45)); cam.key(n, loc=(0.85, -2.35, 1.43))
    face_light(cam, energy=30, size=1.2, color=NIGHT)
    return n


# ============================================================================ SHOTS: Christmas morning
def morning_room():
    living_xmas(morning=True)


def baby_in_present(px, py, keys, sd=True):
    """Your baby standing inside the present (his body sunk below the floor): keys = [(frame, z)]."""
    bb = baby((px, py, keys[0][1]), rot_z=0, sd=sd)
    idle(bb, 120)
    for f, z in keys:
        bb.rig.location = (px, py, z); bb.rig.keyframe_insert("location", frame=f)
    return bb


PX, PY = 0.0, 1.0        # the big present, in front of the couch


@shot
def sh21():
    """Christmas morning: a big present under your tree, - sunlight, the tree, a HUGE present; Dale gasps."""
    n = frames_of("sh21")
    closeup()
    morning_room()
    present((PX, PY, 0))
    dale = dale_x((PX + 0.95, PY - 0.35, 0), rot_z=-65)
    idle(dale, n)
    look_at(dale, empty("look_present21", (PX, PY, 0.6)), 0.7)
    face(dale, 1, WIDE); face(dale, 18, BEAM)
    cam = Cam(lens=28, loc=(PX + 0.5, PY - 2.6, 1.45), target=(PX - 0.2, PY + 0.4, 0.9))
    cam.key(1, loc=(PX + 0.5, PY - 2.6, 1.45)); cam.key(n, loc=(PX + 0.45, PY - 2.3, 1.4))
    face_light(cam, energy=12, size=1.2, color=WARM)
    return n


@shot
def sh22():
    """with a big RED BOW. - close on the big red bow on top, the gift tag: TO DALE, FROM SANTA."""
    n = frames_of("sh22")
    morning_room()
    root, lid = present((PX, PY, 0))
    cam = Cam(lens=40, loc=(PX + 0.35, PY - 1.25, 1.25), target=(PX + 0.05, PY - 0.1, 0.7))
    cam.key(1, loc=(PX + 0.35, PY - 1.25, 1.25)); cam.key(n, loc=(PX + 0.3, PY - 1.05, 1.2))
    return n


@shot
def sh23():
    """You open it. - Dale, behind the present, lifts the lid off, beaming."""
    n = frames_of("sh23")
    closeup()
    morning_room()
    root, lid = present((PX, PY, 0))
    hgt = 0.75 * 0.85
    for f, loc, rot in ((1, (0, 0, hgt), (0, 0, 0)), (6, (0, 0, hgt), (0, 0, 0)), (18, (0.0, 0.25, hgt + 0.5), (30, 0, 0)),
                        (n, (0.0, 0.3, hgt + 0.55), (35, 0, 0))):
        lid.location = loc; lid.keyframe_insert("location", frame=f)
        lid.rotation_euler = tuple(math.radians(a) for a in rot); lid.keyframe_insert("rotation_euler", frame=f)
    dale = dale_x((PX, PY + 0.72, 0), rot_z=0)
    idle(dale, n)
    for side, dx in (("Left", 0.3), ("Right", -0.3)):                         # facing -Y: left is +X
        t = empty(f"lid_{side}")
        t.parent = lid; t.location = (dx, 0.3, 0.05)
        hand_ik(dale, side, t)
    face(dale, 1, BEAM)
    cam = Cam(lens=30, loc=(PX + 0.45, PY - 2.0, 1.45), target=(PX, PY + 0.3, 1.05))
    cam.key(1, loc=(PX + 0.45, PY - 2.0, 1.45)); cam.key(n, loc=(PX + 0.4, PY - 1.8, 1.43))
    face_light(cam, energy=12, size=1.2, color=WARM)
    return n


@shot
def sh24():
    """It's your BABY. SCREAMING! - your baby's head pops up out of the box, screaming his lungs out."""
    n = frames_of("sh24")
    closeup()
    morning_room()
    root, lid = present((PX, PY, 0))
    lid.hide_render = True
    for c in lid.children_recursive:
        c.hide_render = True
    bb = baby_in_present(PX, PY, [(1, -1.6), (4, -1.6), (9, -0.72), (12, -0.8)])
    face(bb, 1, SHOCK)
    for f in range(10, n + 1, 3):
        face(bb, f, dict(SCREAM, jawOpen=1.0 if (f // 3) % 2 else 0.85))
    hb = Vector((PX, PY, 0.85))
    cam = Cam(lens=38, loc=tuple(hb + Vector((0.3, -1.35, 0.25))), target=tuple(hb + Vector((0, 0, -0.08))))
    cam.key(1, loc=tuple(hb + Vector((0.3, -1.35, 0.25)))); cam.key(n, loc=tuple(hb + Vector((0.25, -1.1, 0.2))))
    cam.shake(10, n, amp=0.012, freq=0.6)
    face_light(cam, energy=14, size=1.0, color=WARM)
    return n


def hugging_box(n, sd=True):
    morning_room()
    root, lid = present((PX, PY, 0))
    lid.hide_render = True
    for c in lid.children_recursive:
        c.hide_render = True
    bb = baby_in_present(PX, PY, [(1, -0.8)], sd=sd)
    for f in range(1, n + 1, 3):
        face(bb, f, dict(SCREAM, jawOpen=1.0 if (f // 3) % 2 else 0.85))
    dale, piv = kneel_behind_box(n, sd=sd)
    return dale, bb, piv


@shot
def sh25():
    """Thank you, Santa. - Dale on his knees hugging your baby (screaming in the box), eyes to the heavens."""
    n = frames_of("sh25")
    closeup()
    dale, bb, piv = hugging_box(n)
    look_at(dale, empty("look_up25", head(dale) + Vector((0.3, -0.6, 1.2))), 0.6)
    face(dale, 1, dict(LOVE, eyeBlinkLeft=0.0, eyeBlinkRight=0.0, browInnerUp=0.9))
    cam = Cam(lens=32, loc=(PX + 0.5, PY - 1.9, 1.15), target=(PX, PY + 0.2, 0.85))
    cam.key(1, loc=(PX + 0.5, PY - 1.9, 1.15)); cam.key(n, loc=(PX + 0.45, PY - 1.75, 1.13))
    face_light(cam, energy=12, size=1.2, color=WARM)
    return n


@shot
def sh26():
    """BEST CHRISTMAS EVER! - Dale squeezes your baby tight, your baby screaming, hearts everywhere."""
    n = frames_of("sh26")
    closeup()
    dale, bb, piv = hugging_box(n)
    face(dale, 1, dict(SNUG, mouthSmileLeft=1.0, mouthSmileRight=1.0))
    cam = Cam(lens=36, loc=(PX + 0.3, PY - 1.6, 1.05), target=(PX, PY + 0.2, 0.9))
    cam.key(1, loc=(PX + 0.3, PY - 1.6, 1.05)); cam.key(n, loc=(PX + 0.28, PY - 1.4, 1.03))
    face_light(cam, energy=12, size=1.2, color=WARM)
    hearts(cam, head(dale) + Vector((0.1, -0.1, 0.3)), n, count=8, f0=2, seed=26, size=0.09, spread=(0.4, 0.3))
    return n


