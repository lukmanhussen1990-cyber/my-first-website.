"""Shot definitions for Episode 19 "Barking Mailbox": a stand-alone "What to do if..." short in the style of the user's
reference videos (absurd advice, a new shot per phrase, one word on screen at a time), with Dale as a side character:
if your mailbox starts barking at night, most people will feed it a sandwich. This is a mistake. Instead, race a garbage
truck to the moon. If the mailman is already there, it's Dale, and he mails himself to you. Sign for him. You are now the
mailbox. Your first task as the mailbox is to bark at your neighbor's car. And just like that, Dale is delivering your
pizza in a wedding dress.
Same pipeline as episodes 1-18 (imports the newest episode, 18 -> 17 -> ...). Cast from the existing character files
only: you (you_night: white tee, light trousers - the reference's look) and Dale. Props and sets are scene objects.
Smoothness rules: no finger close-ups, forward-facing idle range, whole-body motion through pivots, hand targets
world-fixed or riding the moving thing, look-ats at fixed empties."""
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


ep18 = _load("ep18shots", "ep18")         # newest episode (its chain: 17, 16, 15, ... 1)
ep17, ep16, ep15, ep14, ep13, ep12, ep11 = ep18.ep17, ep18.ep16, ep18.ep15, ep18.ep14, ep18.ep13, ep18.ep12, ep18.ep11
ep9, ep7, ep6, ep4, ep2, ep1 = ep18.ep9, ep18.ep7, ep18.ep6, ep18.ep4, ep18.ep2, ep18.ep1
from ep2shots import (SMILE, SMUG, CREEPY, CREEPY_ENJOY, UNEASY, DETERMINED, SHOCK, DEADPAN, SERENE, TADA, face,
                      blink, look_at, hand_ik, src, pose, settle, on_bone)  # noqa: E402
STERN, RAGE = ep1.STERN, ep1.RAGE
GRIN, SCREAM = ep6.GRIN, ep9.SCREAM
load_char, closeup, face_light = ep9.load_char, ep9.closeup, ep9.face_light
look_keys = ep12.look_keys
rocker, glue, rock, hold, head = ep13.rocker, ep13.glue, ep13.rock, ep13.hold, ep13.head
dale_char, idle = ep15.dale_char, ep15.idle
BEAM, WINK, WIDE = ep17.BEAM, ep17.WINK, ep17.WIDE
reik, hide, hearts, face_cam = ep18.reik, ep18.hide, ep18.hearts, ep18.face_cam
D19 = os.path.join(lib.SCRATCH, "ep19", "decals")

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


BARK_FACE = {"jawOpen": 1.0, "mouthFunnel": 0.2, "browDownLeft": 0.8, "browDownRight": 0.8, "noseSneerLeft": 0.7,
             "noseSneerRight": 0.7, "mouthStretchLeft": 0.5, "mouthStretchRight": 0.5}
NIGHT = (0.75, 0.82, 1.0)
MB = Vector((2.3, -1.15, 0.0))        # the mailbox at the edge of the lawn by the sidewalk (door toward the road)


def you_char(loc=(0, 0, 0), rot_z=0.0, sd=True):
    """You in the reference's look: white tee and light trousers (the existing you_night file)."""
    return load_char("you_night", loc, rot_z=rot_z, subdiv=sd, tag="you")


# ============================================================================ props
def barky_mailbox(loc=MB, s=1.15, name="mbx"):
    """Mailbox on a post with a front door hinged at the bottom (it snaps open like a mouth) and googly eyes.
    Door end faces -Y (the street). Returns (root, door hinge, flag pivot): hinge.rotation_euler.x < 0 opens it."""
    root = empty(name, loc)
    wood = mat_flat("mbpost19", (0.45, 0.3, 0.18), rough=0.8)
    blue = mat_flat("mbblue19", (0.12, 0.3, 0.75), metal=0.4, rough=0.4)
    dark = mat_flat("mbdark19", (0.02, 0.01, 0.01), rough=1.0)
    box(f"{name}_post", (0.08 * s, 0.08 * s, 1.05 * s), (0, 0, 0.525 * s), wood).parent = root
    zb = 1.05 * s
    L, Wd, Hb = 0.46 * s, 0.22 * s, 0.17 * s
    box(f"{name}_floor", (Wd, L, 0.012), (0, 0.006 * s, zb + 0.006), blue).parent = root
    for sx in (-1, 1):
        box(f"{name}_side{sx}", (0.012, L, Hb), (sx * (Wd / 2 - 0.006), 0.006 * s, zb + Hb / 2), blue).parent = root
    box(f"{name}_back", (Wd, 0.012, Hb + 0.11 * s), (0, L / 2, zb + (Hb + 0.11 * s) / 2), blue).parent = root
    c = cylinder(f"{name}_top", Wd / 2, L, (0, 0.006 * s, zb + Hb), blue, rot=(90, 0, 0), verts=24); c.parent = root
    box(f"{name}_inside", (Wd - 0.03, 0.02, Hb + 0.08 * s), (0, -L / 2 + 0.03, zb + (Hb + 0.08 * s) / 2), dark).parent = root
    h = empty(f"{name}_hinge"); h.parent = root; h.location = (0, -L / 2 - 0.004, zb)
    dh = Hb + Wd / 2
    box(f"{name}_door", (Wd + 0.01, 0.014, dh), (0, -0.007, dh / 2), blue, bevel=0.004).parent = h
    cylinder(f"{name}_knob", 0.012 * s, 0.03, (0, -0.025, dh - 0.03), mat_flat("mbknob", (0.9, 0.9, 0.9), metal=0.8),
             rot=(90, 0, 0), verts=10).parent = h
    white = mat_flat("eyewhite19", (0.97, 0.97, 0.97), rough=0.3)
    black = mat_flat("pupil19", (0.01, 0.01, 0.01), rough=0.2)
    for sx in (-1, 1):                                                   # googly eyes on top of the front edge
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.045 * s,
                                             location=(sx * 0.055 * s, -L / 2 + 0.05, zb + Hb + Wd / 2 + 0.02))
        e = bpy.context.object; e.data.materials.append(white); e.parent = root
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.022 * s,
                                             location=(sx * 0.055 * s, -L / 2 + 0.012, zb + Hb + Wd / 2 + 0.015))
        p = bpy.context.object; p.data.materials.append(black); p.parent = root
    fp = empty(f"{name}_flagpiv"); fp.parent = root; fp.location = (Wd / 2 + 0.012, 0.08 * s, zb + 0.05)
    red = mat_flat("mbflag19", (0.9, 0.08, 0.08))
    box(f"{name}_flagarm", (0.012, 0.012, 0.16 * s), (0, 0, 0.08 * s), red).parent = fp
    box(f"{name}_flag", (0.012, 0.1 * s, 0.07 * s), (0, 0.05 * s, 0.15 * s), red).parent = fp
    return root, h, fp


def barks(root, hinge, flag, frames, size=1.0, base=None):
    """Bark at each frame in `frames`: the door snaps open and shut, the box jumps and the flag flips."""
    base = Vector(base if base is not None else root.location)
    key_loc(root, 1, base); hinge.rotation_euler = (0, 0, 0); hinge.keyframe_insert("rotation_euler", frame=1)
    flag.rotation_euler = (0, 0, 0); flag.keyframe_insert("rotation_euler", frame=1)
    for f in frames:
        for df, ang, dz, fl in ((-1, 0, 0.0, 0), (1, -75 * size, 0.06 * size, 70), (4, -10, 0.0, 20), (6, 0, 0.0, 0)):
            fr = max(1, f + df)
            hinge.rotation_euler = (math.radians(ang), 0, 0); hinge.keyframe_insert("rotation_euler", frame=fr)
            key_loc(root, fr, base + Vector((0, 0, dz)))
            flag.rotation_euler = (math.radians(-fl), 0, 0); flag.keyframe_insert("rotation_euler", frame=fr)


def sandwich(name="sandwich"):
    root = empty(name)
    bread = mat_flat("bread19", (0.86, 0.68, 0.4), rough=0.8)
    box(f"{name}_b1", (0.12, 0.12, 0.022), (0, 0, 0.011), bread, bevel=0.008).parent = root
    box(f"{name}_let", (0.135, 0.135, 0.006), (0, 0, 0.025), mat_flat("lettuce19", (0.3, 0.7, 0.15))).parent = root
    cylinder(f"{name}_tom", 0.045, 0.008, (0.02, 0.0, 0.031), mat_flat("tomato19", (0.85, 0.12, 0.08)), verts=16).parent = root
    b = box(f"{name}_cheese", (0.12, 0.12, 0.005), (0, 0, 0.037), mat_flat("cheese19", (1.0, 0.8, 0.15)))
    b.rotation_euler = (0, 0, math.radians(45)); b.parent = root
    box(f"{name}_b2", (0.12, 0.12, 0.022), (0, 0, 0.051), bread, bevel=0.008).parent = root
    return root


def parcel(name="parcel", s=0.62):
    """Open cardboard box with its flaps folded out; the shipping label faces -Y. Origin under the middle."""
    root = empty(name)
    card = lib.mat_image(f"{name}_card", f"{D19}/cardboard.png", rough=0.9)
    t = 0.015
    for k, (sz, lc) in enumerate((((s, t, s), (0, s / 2, s / 2)), ((t, s, s), (-s / 2, 0, s / 2)),
                                  ((t, s, s), (s / 2, 0, s / 2)), ((s, s, t), (0, 0, t / 2)))):
        box(f"{name}_w{k}", sz, lc, card).parent = root
    box(f"{name}_front", (s, t, s), (0, -s / 2, s / 2), card).parent = root
    decal(f"{name}_label", f"{D19}/parcel_side.png", s * 0.96, (0, -s / 2 - t / 2 - 0.002, s / 2), rot=(90, 0, 0)).parent = root
    for k, (lc, rot) in enumerate((((0, -s / 2 - 0.12, s + 0.06), (-35, 0, 0)), ((0, s / 2 + 0.12, s + 0.06), (35, 0, 0)),
                                   ((-s / 2 - 0.12, 0, s + 0.06), (0, 35, 0)), ((s / 2 + 0.12, 0, s + 0.06), (0, -35, 0)))):
        sz = (s, 0.26, t) if k < 2 else (0.26, s, t)
        b = box(f"{name}_flap{k}", sz, lc, card); b.rotation_euler = tuple(math.radians(a) for a in rot); b.parent = root
    return root


def clipboard(name="clip"):
    """Clipboard modelled flat (Z-up), receipt on top, clip at +Y."""
    root = empty(name)
    box(f"{name}_board", (0.23, 0.31, 0.008), (0, 0, 0), mat_flat("clipboard19", (0.5, 0.33, 0.18), rough=0.6)).parent = root
    decal(f"{name}_paper", f"{D19}/receipt.png", 0.2, (0, -0.01, 0.0055), rot=(0, 0, 0), rough=1.0).parent = root
    box(f"{name}_clip", (0.09, 0.03, 0.015), (0, 0.14, 0.01), mat_flat("clipmetal19", (0.8, 0.8, 0.82), metal=0.9)).parent = root
    return root


def pizza_box(name="pizza"):
    root = empty(name)
    box(f"{name}_box", (0.38, 0.38, 0.05), (0, 0, 0.025), mat_flat("pizzabox19", (0.96, 0.95, 0.9), rough=0.7)).parent = root
    decal(f"{name}_lid", f"{D19}/pizza_lid.png", 0.36, (0, 0, 0.0515), rot=(0, 0, 180), rough=0.9).parent = root
    return root


def mail_bag(ch):
    bag = empty(f"bag_{ch.name}")
    box(f"bag_{ch.name}_m", (0.3, 0.1, 0.24), (0, 0, 0), mat_flat("mailbag19", (0.42, 0.27, 0.14), rough=0.7), bevel=0.02).parent = bag
    box(f"bag_{ch.name}_flap", (0.3, 0.105, 0.1), (0, -0.002, 0.08), mat_flat("mailbagflap19", (0.32, 0.2, 0.1), rough=0.7)).parent = bag
    on_bone(ch, bag, "Hips", (0.22, 0.0, 0.02), rot=(-90, 0, 0))
    return bag


def mailman(ch):
    """Dale's mail-carrier kit: episode 2's peaked uniform cap and a mail bag on the hip."""
    on_bone(ch, ep2.cap(), "Head", (0, 0.105, 0.0))
    mail_bag(ch)


def mailbox_head(ch):
    """You as the mailbox: a big blue mailbox shell round your head (open at the front, so your face peeks out),
    red flag up on the side. Rides on the Head bone."""
    root = empty(f"mbhead_{ch.name}")
    blue = mat_flat("mbblue19h", (0.12, 0.3, 0.75), metal=0.4, rough=0.4)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.2, depth=0.44, end_fill_type="NOTHING", location=(0, 0, 0))
    t = bpy.context.object; t.name = "mbshell"; t.data.materials.append(blue)
    sol = t.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.015
    t.parent = root
    cylinder("mbshell_back", 0.2, 0.015, (0, 0, -0.22), blue, verts=32).parent = root
    red = mat_flat("mbflag19h", (0.9, 0.08, 0.08))
    box("mbhead_arm", (0.015, 0.2, 0.015), (0.215, 0.1, -0.08), red).parent = root
    box("mbhead_flag", (0.015, 0.08, 0.12), (0.215, 0.24, -0.08), red).parent = root
    on_bone(ch, root, "Head", (0.0, 0.1, 0.02), rot=(0, 0, 0))
    return root


# ============================================================================ sets
def night_lawn():
    ep4.house_exterior(night=True, chimney=False)
    point("porchkey19", (1.3, 0.6, 2.6), energy=160, color=(1.0, 0.85, 0.65), radius=0.3, shadow=True)


def teal_set():
    """The reference's plain teal 'This is a mistake' backdrop, with a potted plant."""
    world_color((0.3, 0.66, 0.7), 1.0)
    plane("tealfloor", (40, 40), (0, 0, 0), mat_flat("tealfloor19", (0.3, 0.64, 0.68), rough=0.9))
    sun(energy=2.6, rot=(45, 0, 20), color=(1.0, 0.97, 0.92))
    area("tealkey", (-1.5, -2.5, 2.5), (0, 0, 1.0), energy=300, size=2.5, color=(1.0, 0.98, 0.95))
    model("potted_plant_02", (-0.75, 0.5, 0), scale=1.0)


def mat_repeat(name, path, rough=0.7, tint=None):
    """Tiling image material (siding, shingles) for box-projected UVs."""
    m = lib.mat_image(name, path, rough=rough)
    t = next(nd for nd in m.node_tree.nodes if nd.type == "TEX_IMAGE")
    t.extension = "REPEAT"
    return m


def gable_house(cx, front_y, w=7.0, d=9.0, h=2.9, pitch=35.0, siding="siding_grey", door_x=-1.3, win_xs=(1.5,),
                facing=0.0, night=False, name="h19"):
    """Suburban house like the reference shorts: lap-siding walls, a front gable with dark shingles, dark 4-pane
    windows, a brown front door with a step. Built facing -Y (front at y = 0 locally), turned by `facing`.
    Returns the root empty."""
    root = empty(name, (cx, front_y, 0.0))
    side = mat_repeat(f"{name}_siding", f"{D19}/{siding}.png", rough=0.75)
    walls = box(f"{name}_walls", (w, d, h), (0, d / 2, h / 2), side, uv_scale=0.5); walls.parent = root
    rh = (w / 2) * math.tan(math.radians(pitch))
    me = bpy.data.meshes.new(f"{name}_gable")
    vs = [(-w / 2, 0, h), (w / 2, 0, h), (0, 0, h + rh), (-w / 2, d, h), (w / 2, d, h), (0, d, h + rh)]
    me.from_pydata(vs, [], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)])
    me.update()
    g = bpy.data.objects.new(f"{name}_gable", me); bpy.context.scene.collection.objects.link(g)
    lib._cube_uv(g, 0.5); g.data.materials.append(side); g.parent = root
    roofm = mat_repeat(f"{name}_roof", f"{D19}/shingles_r.png", rough=0.85)
    ov = 0.35
    sl = math.hypot(w / 2, rh) + ov
    for sx in (-1, 1):
        cxs = sx * (w / 4 + ov * 0.5 * math.cos(math.radians(pitch)))
        czs = h + rh / 2 - ov * 0.5 * math.sin(math.radians(pitch)) + 0.07
        b = box(f"{name}_roof{sx}", (sl, d + 2 * ov, 0.12), (cxs, d / 2, czs), roofm,
                rot=(0, -sx * pitch, 0), uv_scale=0.5)
        b.parent = root
    box(f"{name}_ridge", (0.2, d + 2 * ov, 0.12), (0, d / 2, h + rh + 0.1), mat_flat(f"{name}_ridgem", (0.2, 0.2, 0.22))).parent = root
    trim = mat_flat("trim19", (0.95, 0.95, 0.95), rough=0.5)
    for sx in (-1, 1):                                                   # corner boards
        box(f"{name}_corner{sx}", (0.12, 0.12, h), (sx * (w / 2 + 0.01), -0.01, h / 2), trim).parent = root
    box(f"{name}_door", (1.0, 0.08, 2.1), (door_x, -0.03, 1.05), mat_flat("door19", (0.42, 0.2, 0.1), rough=0.45), bevel=0.02).parent = root
    for nm, sz, lc in (("dl", (0.09, 0.1, 2.2), (door_x - 0.55, -0.04, 1.1)), ("dr", (0.09, 0.1, 2.2), (door_x + 0.55, -0.04, 1.1)),
                       ("dt", (1.2, 0.1, 0.09), (door_x, -0.04, 2.2))):
        box(f"{name}_{nm}", sz, lc, trim).parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035, location=(door_x + 0.38, -0.09, 1.0))
    k = bpy.context.object; k.data.materials.append(mat_flat("knob19", (0.85, 0.7, 0.3), metal=1.0, rough=0.25)); k.parent = root
    box(f"{name}_step", (1.6, 0.8, 0.16), (door_x, -0.42, 0.08), mat_flat("step19", (0.72, 0.72, 0.72), rough=0.9)).parent = root
    glass = mat_flat("winglass19n" if night else "winglass19", (0.12, 0.15, 0.2) if not night else (1.0, 0.8, 0.5),
                     rough=0.08, emit=(1.0, 0.75, 0.45) if night else None, emit_strength=1.2 if night else 1.0)
    frame = mat_flat("winframe19", (0.18, 0.19, 0.21), rough=0.5)

    def window(x, z, ww=1.1, wh=1.25, tag="w"):
        box(f"{name}_{tag}glass", (ww, 0.05, wh), (x, -0.02, z), glass).parent = root
        for nm, sz, lc in (("l", (0.08, 0.08, wh + 0.08), (x - ww / 2, -0.05, z)), ("r", (0.08, 0.08, wh + 0.08), (x + ww / 2, -0.05, z)),
                           ("t", (ww + 0.08, 0.08, 0.08), (x, -0.05, z + wh / 2)), ("b", (ww + 0.16, 0.12, 0.08), (x, -0.06, z - wh / 2)),
                           ("mv", (0.05, 0.06, wh), (x, -0.05, z)), ("mh", (ww, 0.06, 0.05), (x, -0.05, z))):
            box(f"{name}_{tag}{nm}", sz, lc, frame).parent = root

    for i, x in enumerate(win_xs):
        window(x, 1.55, tag=f"w{i}")
    window(0.0, h + rh * 0.38, ww=0.7, wh=0.75, tag="att")
    root.rotation_euler = (0, 0, math.radians(facing))
    return root


def fence(x0, y0, x1, y1, name="fence19", h=1.2):
    wood = mat_flat("fence19m", (0.55, 0.42, 0.3), rough=0.9)
    L = math.hypot(x1 - x0, y1 - y0)
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    cxy = ((x0 + x1) / 2, (y0 + y1) / 2)
    for k, z in enumerate((0.35, 0.95)):
        box(f"{name}_rail{k}", (L, 0.05, 0.08), (cxy[0], cxy[1], z), wood, rot=(0, 0, ang))
    n = int(L / 0.16)
    for i in range(n):
        t = (i + 0.5) / n
        box(f"{name}_p{i}", (0.12, 0.03, h), (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h / 2), wood, rot=(0, 0, ang))


DOOR_X = -1.3


def suburb(night=False):
    """The reference shorts' street: your grey lap-siding house with a front gable (front at y = 3.5), neighbours'
    houses either side and across the road, a bright green lawn, a concrete path and sidewalk, a dark road, round
    trees, wooden fences, a clear blue sky (or a moonlit night with lit windows)."""
    if night:
        world_color((0.02, 0.03, 0.08), 0.6)
        sun(energy=0.8, rot=(55, 0, -150), color=(0.55, 0.65, 1.0))
        area("moonfill19", (-4, -8, 6), (0, 2, 1.5), energy=700, size=6, color=(0.45, 0.55, 1.0))
    else:
        lib.world_hdri("kloofendal_43d_clear_puresky", strength=1.0, rot_z=40)
        sun(energy=3.2, rot=(50, 0, 145), color=(1.0, 0.96, 0.9), angle=2.0)
    plane("lawn19", (200, 120), (0, 40, 0), mat_tex("lawn19", "leafy_grass", scale=1.0, tint=(0.62, 0.9, 0.45)), uv_scale=0.4)
    plane("road19", (300, 7), (0, -6.5, 0.006), mat_tex("road19", "asphalt_02", scale=1.0, tint=(0.55, 0.55, 0.57)), uv_scale=0.3)
    conc = mat_tex("conc19", "concrete_floor_02", scale=1.0, tint=(1.15, 1.15, 1.13))
    plane("sidewalk19", (300, 1.7), (0, -2.15, 0.012), conc, uv_scale=0.5)
    box("curb19", (300, 0.16, 0.12), (0, -3.02, 0.06), mat_flat("curb19m", (0.66, 0.66, 0.65), rough=0.9))
    plane("path19", (1.25, 4.9), (DOOR_X, 0.95, 0.014), conc, uv_scale=0.5)
    plane("drive19", (3.0, 6.6), (5.3, 0.2, 0.013), conc, uv_scale=0.5)
    gable_house(0.0, 3.5, siding="siding_grey", door_x=DOOR_X, win_xs=(1.6,), night=night, name="hyou")
    gable_house(-10.5, 3.5, siding="siding_cream", door_x=1.2, win_xs=(-1.6,), night=night, name="hleft")
    gable_house(10.5, 3.5, siding="siding_blue", door_x=-1.2, win_xs=(1.6,), night=night, name="hright")
    gable_house(-6.5, -10.6, siding="siding_white", door_x=1.0, win_xs=(-1.6,), facing=180.0, night=night, name="hacross1")
    gable_house(6.5, -10.6, siding="siding_cream", door_x=-1.0, win_xs=(1.6,), facing=180.0, night=night, name="hacross2")
    for k, (x, y, s) in enumerate(((-4.9, 1.2, 0.9), (6.2, 7.5, 1.0), (-14.5, -0.5, 1.1), (14.0, 0.8, 0.95),
                                   (0.5, -15.0, 1.0), (-12.0, -14.0, 0.9), (12.5, -14.5, 1.05))):
        ep6.tree_at((x, y, 0), k=k, s=s, rz=k * 1.3)
    fence(-5.2, 3.6, -5.2, 12.0, name="fenceL")
    fence(4.0, 9.0, 8.0, 9.0, name="fenceB")
    if night:
        point("porch19", (DOOR_X, 2.8, 2.5), energy=120, color=(1.0, 0.8, 0.55), radius=0.2, shadow=True)
        point("streetglow19", (3.5, -2.5, 4.0), energy=500, color=(1.0, 0.8, 0.5), radius=0.3, shadow=True)


# ============================================================================ SHOTS
@shot
def sh01():
    """(bark!) If your mailbox starts barking at night, - night: the mailbox at the edge of the lawn snaps its door
    like a dog; you stare at it from the lawn."""
    n = frames_of("sh01")
    closeup()
    suburb(night=True)
    root, hg, fl = barky_mailbox()
    barks(root, hg, fl, [3, 13, 52])
    you = you_char((3.4, 0.6, 0), rot_z=212)
    idle(you, n)
    look_at(you, empty("look_mb", MB + Vector((0, -0.1, 1.35))), 0.75)
    face(you, 1, SHOCK); blink(you, [40])
    cam = Cam(lens=28, loc=(4.2, -4.6, 1.4), target=(2.7, -0.2, 1.05))
    cam.key(1, loc=(4.2, -4.6, 1.4)); cam.key(n, loc=(4.1, -4.3, 1.4))
    face_light(cam, energy=30, size=1.2, color=NIGHT)
    return n


@shot
def sh02():
    """most people will feed it a sandwich. - you hold out a sandwich; the mailbox snaps it up."""
    n = frames_of("sh02")
    closeup()
    suburb(night=True)
    root, hg, fl = barky_mailbox()
    eat = 27
    barks(root, hg, fl, [eat])
    you = you_char((MB.x + 0.02, MB.y - 0.95, 0), rot_z=180)
    idle(you, n)
    door = MB + Vector((0.0, -0.36, 1.32))
    t = empty("feedhand")
    for f, p in ((1, door + Vector((0.12, -0.32, -0.12))), (12, door + Vector((0.05, -0.12, -0.04))),
                 (eat, door + Vector((0.05, -0.1, -0.04))), (eat + 6, door + Vector((0.14, -0.3, -0.2))),
                 (n, door + Vector((0.16, -0.35, -0.25)))):
        key_loc(t, f, p)
    hand_ik(you, "Right", t)                                                  # facing +Y: right is +X
    sw = sandwich()
    for f, p in ((1, door + Vector((0.07, -0.3, -0.12))), (12, door + Vector((0.0, -0.1, -0.04))),
                 (eat, door + Vector((0.0, -0.08, -0.04))), (eat + 2, door + Vector((0.0, 0.12, -0.02)))):
        key_loc(sw, f, p)
    lib.hide_after(sw, eat + 3)
    face(you, 1, SMILE); face(you, eat + 1, SHOCK)
    cam = Cam(lens=30, loc=(MB.x + 2.3, MB.y - 1.6, 1.45), target=(MB.x - 0.1, MB.y - 0.35, 1.2))
    cam.key(1, loc=(MB.x + 2.3, MB.y - 1.6, 1.45)); cam.key(n, loc=(MB.x + 2.15, MB.y - 1.45, 1.43))
    face_light(cam, energy=30, size=1.2, color=NIGHT)
    return n


@shot
def sh03():
    """This is a mistake. - on a plain teal backdrop: you, hands on hips, shaking your head."""
    n = frames_of("sh03")
    closeup()
    teal_set()
    you = you_char((0.0, 0.0, 0), rot_z=0)
    idle(you, n)
    hp = you.world("Hips", frame=1)
    for side, dx in (("Left", 0.24), ("Right", -0.24)):                       # facing -Y: left is +X
        hold(you, side, hp + Vector((dx, -0.05, 0.08)), name=f"hip_{side}")
    shake = empty("shake", (0.0, -2.0, 1.6))
    for k, f in enumerate(range(1, n + 1, 5)):
        key_loc(shake, f, (0.9 if k % 2 else -0.9, -2.0, 1.6))
    look_at(you, shake, 0.45)
    face(you, 1, STERN)
    cam = Cam(lens=35, loc=(0.25, -2.7, 1.12), target=(0.0, 0.0, 1.0))
    cam.key(1, loc=(0.25, -2.7, 1.12)); cam.key(n, loc=(0.22, -2.45, 1.1))
    return n


def race(n, moon=False):
    """You sprinting flat out beside a garbage truck, both heading +X at the same pace."""
    you = you_char()
    x0 = 0.0
    v = ep9.loop_move(you, n, *ep9.RUN, 16, (x0, -2.2 if not moon else 9.0, 0), 90)
    root, wheels = ep9.garbage_truck()
    ty = -5.2 if not moon else 12.0
    ep9.drive_truck(root, wheels, [(1, (x0 + 1.0, ty), 0.0), (n, (x0 + 1.0 + v * (n - 1), ty), 0.0)], n)
    face(you, 1, DETERMINED)
    return you, v, x0


@shot
def sh04():
    """Instead, race a garbage truck - broad daylight down your street: you sprinting neck and neck with a garbage
    truck."""
    n = frames_of("sh04")
    closeup()
    suburb()
    you, v, x0 = race(n)
    d = v * (n - 1)
    cam = Cam(lens=24, loc=(x0 + 1.2, 1.6, 1.6), target=(x0 + 0.6, -4.0, 1.3))
    cam.key(1, loc=(x0 + 1.2, 1.6, 1.6), target=(x0 + 0.6, -4.0, 1.3), interp="LINEAR")
    cam.key(n, loc=(x0 + 1.2 + d, 1.6, 1.6), target=(x0 + 0.6 + d, -4.0, 1.3), interp="LINEAR")
    return n


@shot
def sh05():
    """to the moon. - on the moon, Earth in the black sky: still racing the truck."""
    n = frames_of("sh05")
    closeup()
    ep11.moon_set()
    you, v, x0 = race(n, moon=True)
    d = v * (n - 1)
    cam = Cam(lens=24, loc=(x0 + 2.6, 2.6, 1.1), target=(x0 + 0.6, 12.0, 3.2), clip_end=3000)
    cam.key(1, loc=(x0 + 2.6, 2.6, 1.1), target=(x0 + 0.6, 12.0, 3.2), interp="LINEAR")
    cam.key(n, loc=(x0 + 2.6 + d, 2.6, 1.1), target=(x0 + 0.6 + d, 12.0, 3.2), interp="LINEAR")
    return n


def dale_mailman(loc, rot_z=0.0, sd=True):
    dale = dale_char(loc, rot_z=rot_z, sd=sd)
    mailman(dale)
    return dale


@shot
def sh06():
    """If the mailman is already there, - on the moon: a mailbox, and the mailman beside it, waving."""
    n = frames_of("sh06")
    closeup()
    ep11.moon_set()
    ep18.mailbox((0.62, 2.05, 0))
    dale = dale_mailman((0.0, 2.1, 0), rot_z=0)
    idle(dale, n)
    hd = head(dale)
    w = empty("wave06")
    for k, f in enumerate(range(1, n + 1, 6)):
        key_loc(w, f, hd + Vector((-0.38 + (0.08 if k % 2 else -0.04), -0.08, 0.12)))
    hand_ik(dale, "Right", w)                                                 # facing -Y: right is -X
    face(dale, 1, GRIN); blink(dale, [26])
    cam = Cam(lens=32, loc=(0.45, -0.9, 1.45), target=(0.2, 2.0, 1.25), clip_end=3000)
    cam.key(1, loc=(0.45, -0.9, 1.45)); cam.key(n, loc=(0.42, -0.65, 1.44))
    face_light(cam, energy=16, size=1.0)
    return n


@shot
def sh07():
    """it's Dale, - close on him: Dale, in the mail cap, grinning."""
    n = frames_of("sh07")
    closeup()
    ep11.moon_set()
    dale = dale_mailman((0.0, 2.1, 0), rot_z=0)
    idle(dale, n)
    face(dale, 1, GRIN)
    hd = head(dale)
    cam = Cam(lens=45, loc=tuple(hd + Vector((0.1, -0.75, 0.04))), target=tuple(hd + Vector((0, 0, 0.02))), clip_end=3000)
    cam.key(1, loc=tuple(hd + Vector((0.1, -0.75, 0.04)))); cam.key(n, loc=tuple(hd + Vector((0.08, -0.62, 0.03))))
    face_light(cam, energy=16, size=1.0)
    return n


def dale_in_parcel(px, py, keys, sd=True):
    """Dale standing in the parcel (his body sunk below the ground): keys = [(frame, z)] (-1.3 hidden, -0.85 head out)."""
    dale = dale_char((px, py, keys[0][1]), rot_z=0, sd=sd)
    idle(dale, 120)
    for f, z in keys:
        dale.rig.location = (px, py, z); dale.rig.keyframe_insert("location", frame=f)
    return dale


@shot
def sh08():
    """and he mails himself to you. - a parcel drops out of the black sky and lands at your feet; Dale's head pops
    out of it, grinning."""
    n = frames_of("sh08")
    closeup()
    ep11.moon_set()
    you = you_char((0.55, 1.5, 0), rot_z=-20)
    idle(you, n)
    px, py = -0.2, 1.05
    pc = parcel()
    for f, z in ((1, 6.0), (3, 6.0), (12, 0.0), (15, 0.12), (18, 0.0)):
        key_loc(pc, f, (px, py, z))
    dale = dale_in_parcel(px, py, [(1, -2.1), (12, -2.1), (13, -1.35), (20, -1.35), (25, -0.78), (28, -0.86)])
    face(dale, 1, GRIN)
    look_at(you, empty("look_parcel", (px, py, 0.6)), 0.7)
    face(you, 1, DEADPAN); face(you, 13, SHOCK)
    cam = Cam(lens=30, loc=(0.75, -1.35, 1.3), target=(0.1, 1.2, 0.8), clip_end=3000)
    cam.key(1, loc=(0.75, -1.35, 1.3)); cam.key(n, loc=(0.7, -1.15, 1.25))
    cam.shake(12, 16, amp=0.02, freq=0.6)
    face_light(cam, energy=16, size=1.0)
    return n


@shot
def sh09():
    """Sign for him. - you sign the delivery receipt on a clipboard; Dale's head beams at you from the box."""
    n = frames_of("sh09")
    closeup()
    ep11.moon_set()
    you = you_char((0.55, 1.5, 0), rot_z=-20)
    idle(you, n)
    px, py = -0.2, 1.05
    pc = parcel(); pc.location = (px, py, 0)
    dale = dale_in_parcel(px, py, [(1, -0.86)])
    look_keys(dale, empty("look_you09", head(you)), [(1, 0.7)])
    face(dale, 1, BEAM)
    sp = you.world("Spine1", frame=1)
    cb = clipboard()
    cpos = sp + Vector((-0.06, -0.3, -0.08))
    cb.location = cpos; cb.rotation_euler = (math.radians(55), 0, math.radians(-20))
    hold(you, "Left", cpos + Vector((0.11, 0.02, -0.03)), name="clip_hold")      # facing ~-Y: left is +X
    pen = empty("pen09")
    for k, f in enumerate(range(1, n + 2, 3)):
        key_loc(pen, f, cpos + Vector((-0.03 + 0.025 * (k % 3), -0.03, 0.04 + (0.01 if k % 2 else 0.0))))
    hand_ik(you, "Right", pen)
    on_bone(you, ep18.pen_prop(), "RightHand", (0.0, 0.07, 0.02), rot=(0, 0, 0))
    look_at(you, empty("look_clip", cpos), 0.6)
    face(you, 1, DEADPAN)
    cam = Cam(lens=34, loc=(0.4, -0.75, 1.42), target=(0.15, 1.15, 0.98), clip_end=3000)
    cam.key(1, loc=(0.4, -0.75, 1.42)); cam.key(n, loc=(0.38, -0.6, 1.4))
    face_light(cam, energy=16, size=1.0)
    return n


@shot
def sh10():
    """You are now the mailbox. - back on your lawn in the daylight, where the mailbox stood: you, with a mailbox
    for a head, flag up."""
    n = frames_of("sh10")
    closeup()
    suburb()
    you = you_char((MB.x, MB.y, 0), rot_z=0)
    idle(you, n)
    mailbox_head(you)
    face(you, 1, DEADPAN); blink(you, [30])
    cam = Cam(lens=32, loc=(MB.x + 0.6, MB.y - 2.6, 1.55), target=(MB.x, MB.y, 1.4))
    cam.key(1, loc=(MB.x + 0.6, MB.y - 2.6, 1.55)); cam.key(n, loc=(MB.x + 0.5, MB.y - 2.25, 1.55))
    face_light(cam, energy=18, size=1.0)
    return n


def neighbor_car(n, x_at, f_at, speed=0.45, y=-4.6):
    """The neighbour's red car driving past along the road (+X), at x_at on frame f_at."""
    car = ep6.Car("nbcar", "family", (0.75, 0.04, 0.04))
    for f in (1, n):
        key_loc(car.root, f, (x_at + speed * (f - f_at), y, 0), interp="LINEAR")
    return car


@shot
def sh11():
    """Your first task as the mailbox - you take up your post at the kerb; a red car comes down the road."""
    n = frames_of("sh11")
    closeup()
    suburb()
    you = you_char((2.3, -1.9, 0), rot_z=0)
    idle(you, n)
    mailbox_head(you)
    neighbor_car(n, 2.3, n + 40)
    look_at(you, empty("look_left11", (-8.0, -4.6, 1.4)), 0.6)
    face(you, 1, DETERMINED)
    cam = Cam(lens=28, loc=(6.0, -0.9, 1.45), target=(1.6, -2.6, 1.3))
    cam.key(1, loc=(6.0, -0.9, 1.45)); cam.key(n, loc=(5.85, -1.0, 1.45))
    face_light(cam, energy=16, size=1.0)
    return n


@shot
def sh12():
    """is to bark at your neighbor's car. (bark bark) - the car passes; you lunge after it and bark like mad."""
    n = frames_of("sh12")
    closeup()
    suburb()
    you = you_char((2.3, -1.9, 0), rot_z=0)
    idle(you, n)
    mailbox_head(you)
    speed, f_at = 0.45, 36
    neighbor_car(n, 2.3, f_at, speed=speed)
    piv = rocker(you, at="floor")
    tgt = empty("carlook12")
    for f in (1, n):
        key_loc(tgt, f, (2.3 + speed * (f - f_at), -4.6, 1.0), interp="LINEAR")
    look_keys(you, tgt, [(1, 0.55)])
    bark_frames = [37, 45, 52, 58]
    keys = [(1, 0.0), (30, 0.0)]
    face(you, 1, STERN)
    for f in bark_frames:
        keys += [(f, 4.0), (f + 2, 14.0), (f + 5, 6.0)]
        you.expr(f, {"jawOpen": 0.05}); face(you, f + 1, BARK_FACE); you.expr(f + 5, {"jawOpen": 0.15})
    rock(piv, keys + [(n, 3.0)])
    cam = Cam(lens=28, loc=(6.0, -0.9, 1.45), target=(1.9, -2.5, 1.35))
    cam.key(1, loc=(6.0, -0.9, 1.45)); cam.key(n, loc=(5.85, -1.0, 1.45))
    cam.shake(36, n, amp=0.01, freq=0.6)
    face_light(cam, energy=16, size=1.0)
    return n


def dale_bride(loc=(DOOR_X, 1.4, 0), sd=True, walk=None):
    """Dale in episode 14's wedding dress and veil, a pizza box held out in both hands, facing your door (+Y).
    walk = (n, start_y): he walks up the path from start_y at the slow-walk pace instead of standing."""
    dale = dale_char(loc, rot_z=180, sd=sd)
    if walk:
        n, y0 = walk
        ep9.loop_move(dale, n, *ep9.TRUDGE, 50, (loc[0], y0, 0), 180)
    else:
        idle(dale, 120)
    ep14.wedding_dress(dale)
    ep15.hide_bouquet()
    bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
    sp = dale.world("Spine1", frame=1)
    pz = pizza_box()
    pz.location = sp + Vector((0.0, 0.3, -0.02)); pz.rotation_euler = (math.radians(-65), 0, 0)
    tl, tr = empty("pizza_Left", sp + Vector((-0.18, 0.27, -0.06))), empty("pizza_Right", sp + Vector((0.18, 0.27, -0.06)))
    reik(dale, "Left", tl); reik(dale, "Right", tr)                           # facing +Y: left is -X
    return dale


@shot
def sh13():
    """And just like that, - daylight: Dale comes up your path in a wedding dress, a pizza box held out."""
    n = frames_of("sh13")
    closeup()
    suburb()
    dale = dale_bride(loc=(DOOR_X, -1.2, 0))
    face(dale, 1, BEAM)
    camp = Vector((DOOR_X + 0.3, 3.2, 1.7))
    look_keys(dale, empty("look_cam13", camp), [(1, 0.5)])
    cam = Cam(lens=30, loc=tuple(camp), target=(DOOR_X, -1.2, 1.3))
    cam.key(1, loc=tuple(camp)); cam.key(n, loc=tuple(camp + Vector((0.0, -0.35, -0.03))))
    face_light(cam, energy=16, size=1.0)
    return n


@shot
def sh14():
    """Dale is delivering your pizza in a wedding dress. - from your doorstep: Dale on the path, veil and all, beaming,
    the pizza held out; he winks."""
    n = frames_of("sh14")
    closeup()
    suburb()
    dale = dale_bride(loc=(DOOR_X, 1.5, 0))
    camp = Vector((DOOR_X + 0.2, 3.1, 1.65))
    look_keys(dale, empty("look_cam14", camp), [(1, 0.6)])
    face(dale, 1, BEAM); face(dale, 44, WINK); face(dale, 54, BEAM)
    cam = Cam(lens=30, loc=tuple(camp), target=(DOOR_X, 1.5, 1.4))
    cam.key(1, loc=tuple(camp)); cam.key(n, loc=tuple(camp + Vector((0.0, -0.2, -0.02))))
    face_light(cam, energy=16, size=1.0)
    hearts(cam, head(dale) + Vector((0, -0.05, 0.3)), n, count=5, f0=44, seed=19, size=0.1)
    return n


