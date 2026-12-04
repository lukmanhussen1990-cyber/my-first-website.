"""Shot definitions for Episode 26 "Photobomb": you're just trying to take one cute photo with your girl (gf_kr, a cute
Korean girl in an off-shoulder top and denim shorts), but your gay neighbor Dale keeps photobombing. A plain white
wall: his head pops up behind you. You lock the door and shut the curtains: he's in the mirror. You cover every
mirror: he was on the ceiling the whole time. The beach: he's already in the water - then out of it, in a tiny pink
thong. A mountain top: he's already up there doing yoga. A deserted island, no one for a thousand miles: he floats by
on a pink flamingo. "Say cheese, daddy." You pop the flamingo, set the timer, pose the perfect photo... and she posts
it with you cropped out: "Me and my bestie, Dale."
Same pipeline as before (imports episode 25 -> 24 -> ...). Phone shots: the camera sits at the phone (a selfie, the
front camera) with a camera-app overlay parented to it and a white flash; a snap freezes the frame (FREEZE: the
render stops at the snap and render_shot.py copies the frozen frame to the end of the shot)."""
import bpy, bmesh, json, math, os, random, re, sys, importlib.util
from mathutils import Vector, Euler, Matrix
import lib
from lib import (empty, mat_flat, mat_tex, box, plane, decal, cylinder, world_color, sun, area, point, Cam, key_loc,
                 key_rot, key_scale)
import cuts

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "world"))
import neighborhood as nb  # noqa: E402
import rooms, cast, vacation as vc  # noqa: E402


def _load(modname, folder):
    spec = importlib.util.spec_from_file_location(modname, os.path.join(_HERE, "..", folder, "shots.py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[modname] = m
    spec.loader.exec_module(m)
    return m


ep25 = _load("ep25shots", "ep25")         # newest episode (its chain: 24, 23, ... 1)
ep24, ep23, ep2, ep1 = ep25.ep24, ep25.ep23, ep25.ep2, ep25.ep1
from ep2shots import (SMILE, SMUG, CREEPY, CREEPY_ENJOY, UNEASY, DETERMINED, SHOCK, DEADPAN, SERENE, TADA, face,
                      look_at, pose)  # noqa: E402
STERN, RAGE = ep1.STERN, ep1.RAGE
GRIN, SAD, SCREAM, GROSSED = ep24.GRIN, ep24.SAD, ep24.SCREAM, ep24.GROSSED
BEAM, WINK, WIDE = ep24.BEAM, ep24.WINK, ep24.WIDE
CRUSHED, RELIEF = ep24.CRUSHED, ep24.RELIEF
PUPPY, PUZZLED, DEVIL, CRY, SHOUT = ep24.PUPPY, ep24.PUZZLED, ep24.DEVIL, ep24.CRY, ep24.SHOUT
LOVE = ep23.LOVE
GRIN_WIDE, CREEPY_SMILE, INNOCENT, EAGER, PROUD = ep25.GRIN_WIDE, ep25.CREEPY_SMILE, ep25.INNOCENT, ep25.EAGER, ep25.PROUD
NERVOUS, STUNNED, FIRM = ep25.NERVOUS, ep25.STUNNED, ep25.FIRM
face_light, look_keys, glue, idle = ep24.face_light, ep24.look_keys, ep24.glue, ep24.idle
pose_seq, merge, fwd_of, right_of, _update = ep24.pose_seq, ep24.merge, ep24.fwd_of, ep24.right_of, ep24._update
grip, grip_at, fingers, eye, head_follower = ep24.grip, ep24.grip_at, ep24.fingers, ep24.eye, ep24.head_follower
key_obj, floor_feet, cam_eye, plant_feet, sparkle = ep24.key_obj, ep24.floor_feet, ep24.cam_eye, ep24.plant_feet, ep24.sparkle
cut_cam, hide_keys, blink, breathe, auto_blink = ep25.cut_cam, ep25.hide_keys, ep25.blink, ep25.breathe, ep25.auto_blink
orient, key_orient, sweat, aim_between = ep25.orient, ep25.key_orient, ep25.sweat, ep25.aim_between
arms_crossed = ep25.arms_crossed
LEVEL, SIT, STAND = ep24.LEVEL, ep24.SIT, ep24.STAND
src = ep2.src
D26 = os.path.join(lib.SCRATCH, "ep26", "decals")

SHOTS = {}
FREEZE = {}                 # shot -> frame of the snap: the render stops there and the frame is held to the end
POST = {}                   # shot -> {"ui": overlay png, "flash": first white frame}: composited onto the rendered
                            # frames by render_shot.py (a camera-parented card would show up in the mirror)


def shot(fn):
    """Register a shot (keyed to and rendered at its real length on the voiceover); every character breathes and
    blinks."""
    def run():
        _current[0] = fn.__name__
        fn()
        n = cuts.render_len(fn.__name__)
        for r in [o for o in bpy.data.objects if o.type == "ARMATURE"]:
            breathe(r, n, *BREATH.get(r.name, {}).get(fn.__name__, CALM), seed=f"{r.name}{fn.__name__}")
            if (fn.__name__, r.name) not in NO_BLINK:
                auto_blink(r, n, seed=f"{r.name}{fn.__name__}")
        return n
    run.__name__, run.__doc__ = fn.__name__, fn.__doc__
    SHOTS[fn.__name__] = run
    return run


CALM, UPSET, PANT = (3.6, 0.5), (2.2, 0.8), (1.1, 1.6)
BREATH = {"you_ref": {"sh15": PANT}, "gf_kr": {"sh15": PANT}}
NO_BLINK = {("sh02", "dale_ref"), ("sh21", "dale_ref_beach"), ("sh19", "gf_kr")}


def frames_of(name):
    return cuts.frames_of(name)


def at(name, t):
    """The shot frame at which voiceover time t (seconds) falls."""
    return cuts.t_of(name, t)


def dc(name):
    return os.path.join(D26, name)


_WORDS = []


def vo_words():
    if not _WORDS:
        _WORDS.extend(json.load(open(os.path.join(lib.SCRATCH, "ep26", "words.json"))))
    return _WORDS


def say(ch, sh, t0, t1, amp=1.0, rest=0.03):
    """Mouth the words the voiceover speaks between t0 and t1 (one open per vowel group, 'o'/'u' rounded). Call after
    face(): these keys win."""
    keys = {}
    for w in vo_words():
        if not (t0 - 0.02 <= w["s"] <= t1):
            continue
        txt = re.sub(r"[^a-z]", "", w["w"].lower())
        vg = re.findall(r"[aeiouy]+", txt) or ["a"]
        d = max(0.06, (w["e"] - w["s"]) / len(vg))
        for k, v in enumerate(vg):
            a = w["s"] + k * d
            fo, fc = at(sh, a + d * 0.4), at(sh, a + d * 0.95)
            op = amp * (0.38 if v[0] in "ao" else 0.28)
            fun = 0.5 if v[0] in "ou" else 0.0
            keys[fo] = max(keys.get(fo, (0.0, 0.0)), (op, fun))
            keys.setdefault(fc, (rest, 0.0))
    if not keys:
        return
    f0 = min(keys) - 2
    ch.expr(max(1, f0), {"jawOpen": rest, "mouthFunnel": 0.0})
    for f in sorted(keys):
        op, fun = keys[f]
        ch.expr(f, {"jawOpen": op, "mouthFunnel": fun})
    ch.expr(max(keys) + 2, {"jawOpen": rest, "mouthFunnel": 0.0})


# ============================================================================ faces
SWEET = {"mouthSmileLeft": 0.75, "mouthSmileRight": 0.75, "cheekSquintLeft": 0.45, "cheekSquintRight": 0.45,
         "eyeSquintLeft": 0.25, "eyeSquintRight": 0.25, "browInnerUp": 0.25, "mouthDimpleLeft": 0.3, "mouthDimpleRight": 0.3}
# (her photo smile: soft, cheeks up, eyes a little smiley)
CHEESE = dict(BEAM, mouthSmileLeft=0.9, mouthSmileRight=0.9, mouthUpperUpLeft=0.3, mouthUpperUpRight=0.3,
              cheekSquintLeft=0.5, cheekSquintRight=0.5, jawOpen=0.06)
# (your big photo grin)
ANNOYED = dict(STERN, browDownLeft=0.7, browDownRight=0.7, mouthPressLeft=0.6, mouthPressRight=0.6,
               mouthFrownLeft=0.35, mouthFrownRight=0.35, eyeSquintLeft=0.3, eyeSquintRight=0.3)
JAZZ = dict(GRIN_WIDE, eyeWideLeft=0.85, eyeWideRight=0.85, browOuterUpLeft=0.9, browOuterUpRight=0.9, jawOpen=0.22)
# (Dale mid-photobomb: mouth open in a huge grin, eyes wide)
KISSY = {"mouthPucker": 0.9, "mouthFunnel": 0.25, "eyeBlinkLeft": 0.15, "eyeBlinkRight": 1.0, "browOuterUpLeft": 0.6,
         "cheekSquintRight": 0.5, "mouthSmileLeft": 0.2}
# (Dale's wink with a kissy mouth)
EXHAUSTED = dict(SAD, jawOpen=0.35, eyeBlinkLeft=0.45, eyeBlinkRight=0.45, browInnerUp=0.7, mouthStretchLeft=0.3,
                 mouthStretchRight=0.3)
ZEN = {"eyeBlinkLeft": 1.0, "eyeBlinkRight": 1.0, "mouthSmileLeft": 0.45, "mouthSmileRight": 0.45, "browInnerUp": 0.15}


# ============================================================================ cast
def you(loc=(0, 0, 0), rot_z=0.0):
    """The main guy (white tee, jeans, sneakers)."""
    return cast.you(loc, rot_z=rot_z)


def gf(loc=(0, 0, 0), rot_z=0.0):
    """Your girlfriend: off-shoulder top, light denim shorts, black hair with a soft fringe."""
    ch = cast.load("gf_kr", loc, rot_z=rot_z, tag="gf")
    for m in ch.body.data.materials:                                 # (a warmer complexion than the build's)
        for nd in (m.node_tree.nodes if m and m.use_nodes else []):
            if nd.type == "GROUP" and "colorMixInStrength" in nd.inputs:
                nd.inputs["colorMixInStrength"].default_value = 0.26
    return ch


def dale(loc=(0, 0, 0), rot_z=0.0):
    """Dale (dark jacket, jeans)."""
    return cast.dale(loc, rot_z=rot_z)


def dale_beach(loc=(0, 0, 0), rot_z=0.0, glasses=True):
    """Dale at the beach: a tiny pink thong and nothing else (sunglasses optional)."""
    ch = cast.load("dale_ref_beach", loc, rot_z=rot_z, tag="dale")
    if not glasses:
        for o in ch.meshes:
            if "sunglass" in o.name.lower():
                o.hide_render = True; o.hide_viewport = True
    return ch


# ============================================================================ phone
def phone_mats():
    body = nb._mat("phbody", lambda: mat_flat("ph_body", (0.86, 0.8, 0.76), metal=0.6, rough=0.3))
    glass = nb._mat("phglass", lambda: mat_flat("ph_glass", (0.01, 0.01, 0.012), rough=0.08))
    lens = nb._mat("phlens", lambda: mat_flat("ph_lens", (0.0, 0.0, 0.0), rough=0.05))
    return body, glass, lens


def phone(name="phone", screen_img=None, glow=1.0):
    """A phone (7.4 x 15.5 cm, 8 mm thick, a pale gold back with a camera bump). Local axes: +Z up the long side,
    the screen faces -Y. Returns (root, screen)."""
    body, glass, lens = phone_mats()
    root = empty(name)
    box(f"{name}_body", (0.074, 0.008, 0.155), (0, 0, 0), body, bevel=0.004).parent = root
    if screen_img:
        scr = decal(f"{name}_screen", screen_img, 0.068, (0, -0.0042, 0), rot=(90, 0, 0), emit=glow)
    else:
        scr = box(f"{name}_screen", (0.069, 0.001, 0.149), (0, -0.0041, 0), glass)
    scr.parent = root
    box(f"{name}_bump", (0.03, 0.003, 0.03), (-0.019, 0.0052, 0.055), body, bevel=0.003).parent = root
    for k, (x, z) in enumerate(((-0.026, 0.063), (-0.012, 0.063), (-0.026, 0.048))):
        cylinder(f"{name}_lens{k}", 0.0045, 0.002, (x, 0.0068, z), lens, rot=(90, 0, 0), verts=16).parent = root
    return root, scr


def key_phone(ph, f, loc, look_to, roll=0.0):
    """Key the phone at loc with its screen (-Y) facing look_to (the selfie side), its long side up (rolled by
    roll degrees)."""
    loc = Vector(loc); d = (Vector(look_to) - loc).normalized()
    up = Vector((0, 0, 1))
    if abs(roll) > 1e-3:
        up = Matrix.Rotation(math.radians(roll), 3, d) @ up
    # local -Y = d  ->  +Z (normal for orient) must be the up axis; build the frame directly
    y = -d; z = (up - y * up.dot(y)).normalized(); x = y.cross(z)
    ph.rotation_mode = "QUATERNION"
    q = Matrix((x, y, z)).transposed().to_quaternion()
    prev = ph.get("_q")
    if prev is not None and Vector(prev).dot(Vector(q)) < 0:
        q.negate()
    ph["_q"] = list(q)
    ph.location = loc; ph.rotation_quaternion = q
    ph.keyframe_insert("location", frame=f); ph.keyframe_insert("rotation_quaternion", frame=f)


def selfie_grip(ch, ph, side="Right"):
    """The hand holds the phone: the wrist IK target rides on the phone, a hand's length behind it toward the
    shoulder; the elbow is steered down and out (pole) and the fingers curl round the phone."""
    _update()
    shp = ch.world(f"{side}Arm"); pp = ph.matrix_world.translation.copy()
    dvec = (pp - shp).normalized()
    t = empty(f"selfgrip_{ch.name}", pp - dvec * 0.085 + Vector((0, 0, -0.025)))
    glue(t, ph)
    R = right_of(ch) * (1 if side == "Right" else -1)
    pole = empty(f"selfpole_{ch.name}", shp + R * 0.35 + Vector((0, 0, -0.45)) + dvec * 0.2)
    c = ch.ik(f"{side}ForeArm", t, chain=2, pole=pole)
    c.pole_angle = math.radians(-90)
    fingers(ch, side, [(1, 55, 25)])
    return t


def ui_overlay(cam, img=None, d=0.11):
    """The camera-app overlay, composited over the frames after rendering (POST)."""
    POST.setdefault(_current[0], {})["ui"] = img or dc("ui_camera.png")


def flash(cam, f, d=0.1, n_white=2, fade=4):
    """The camera flash at frame f (composited after rendering: white for n_white frames, fading over `fade`)."""
    POST.setdefault(_current[0], {})["flash"] = (f, n_white, fade)


_current = [""]


def handheld(cam, n, amp=0.004, every=5, seed=1):
    """A little phone-in-hand drift on the camera (location noise, smooth)."""
    r = random.Random(seed)
    base = cam.cam.location.copy()
    for f in range(1, n + 1, every):
        cam.cam.location = base + Vector((r.uniform(-amp, amp), r.uniform(-amp, amp), r.uniform(-amp, amp)))
        cam.cam.keyframe_insert("location", frame=f)
    cam.cam.location = base


def pov_cam(ph_loc, faces, lens=24.0, ahead=0.0, up=0.0):
    """The phone's front camera: at the top of the phone, a little in front of it (the hand stays behind the near
    clip), aimed at the faces."""
    ph_loc = Vector(ph_loc)
    mid = sum((Vector(p) for p in faces), Vector()) / len(faces)
    d = (mid - ph_loc).normalized()
    c = ph_loc + d * ahead + Vector((0, 0, up))
    cam = Cam(lens=lens, loc=tuple(c), target=tuple(mid))
    cam.cam.data.clip_start = 0.04
    return cam


# ============================================================================ posing
SELFIE_Y = merge(STAND, {"lowerneck": {"rz": -5}, "upperneck": {"rz": -4}})            # (your head tips toward hers)
SELFIE_G = merge(STAND, {"lowerneck": {"rz": 8}, "upperneck": {"rz": 6}, "lowerback": {"rz": 3}})   # (hers toward yours)


def cheek_hand(ch, side="Left", name=None):
    """A hand up by the cheek (palm toward the face, fingers soft), the elbow down in front of the chest: the cute
    selfie pose. The target rides on the head."""
    _update()
    hd = ch.world("Head"); F = fwd_of(ch); R = right_of(ch) * (1 if side == "Right" else -1)
    t = empty(name or f"cheek_{ch.name}_{side}", hd + F * 0.09 + R * 0.12 + Vector((0, 0, -0.17)))
    ch.attach(t, "Head")
    sh = ch.world(f"{side}Arm")
    pole = empty(f"{t.name}_pole", sh + F * 0.25 + R * 0.05 + Vector((0, 0, -0.5)))
    c = ch.ik(f"{side}ForeArm", t, chain=2, pole=pole)
    c.pole_angle = math.radians(-90)
    aim = empty(f"{t.name}_aim", hd + F * 0.06 + R * 0.06 + Vector((0, 0, 0.04)))   # fingers up along the cheek
    ch.attach(aim, "Head")
    hc = ch.rig.pose.bones[f"{side}Hand"].constraints.new("DAMPED_TRACK"); hc.target = aim; hc.track_axis = "TRACK_Y"
    fingers(ch, side, [(1, 25, 15)])
    return t


def hand_on(ch, side, target_ch, bone, off=(0, 0, 0), name=None, pole=None, pole_angle=-90.0):
    """A hand resting on another character's bone (shoulder, chest): IK to an empty riding that bone (pole: where
    the elbow points, a world point)."""
    _update()
    p = target_ch.world(bone) + Vector(off)
    t = empty(name or f"handon_{ch.name}_{side}", p)
    target_ch.attach(t, bone)
    if pole is not None:
        pe = empty(f"{t.name}_pole", tuple(pole))
        c = ch.ik(f"{side}ForeArm", t, chain=2, pole=pe); c.pole_angle = math.radians(pole_angle)
    else:
        ch.ik(f"{side}ForeArm", t, chain=2)
    fingers(ch, side, [(1, 15, 10)])
    return t


def skin_front(ch, p, F, R, half=0.04, f=1):
    """p moved along F onto the front of ch's body or clothes (the outermost vertex within `half` of p, sideways and
    in height)."""
    import numpy as np
    _update(f)
    dg = bpy.context.evaluated_depsgraph_get()
    best = None
    for o in ch.rig.children_recursive:
        if o.type != "MESH" or o.hide_render:
            continue
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        co = np.empty(len(me.vertices) * 3, dtype=np.float32); me.vertices.foreach_get("co", co)
        oe.to_mesh_clear()
        m = np.array(o.matrix_world, dtype=np.float64)
        rel = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3] - np.array(p)
        sel = (np.abs(rel @ np.array(R)) < half) & (np.abs(rel[:, 2]) < half)
        if sel.any():
            k = float((rel[sel] @ np.array(F)).max())
            best = k if best is None else max(best, k)
    return Vector(p) + F * (best or 0.0)


def sink(ch, keys):
    """Offset the rig's keyed height (on top of plant_feet's keys): keys = [(frame, dz)] - hidden low behind
    someone, then rising into view."""
    act = ch.rig.animation_data.action
    fc = next((c for c in act.fcurves if c.data_path == "location" and c.array_index == 2), None)
    base = (lambda f: fc.evaluate(f)) if fc else (lambda f: ch.rig.location.z)
    vals = [(f, base(f) + dz) for f, dz in keys]
    for f, z in vals:
        ch.rig.location.z = z; ch.rig.keyframe_insert("location", index=2, frame=f)


def couple_selfie(y_loc, rot_z, gap=0.42, name="cs", her_pose=True, pov=False, high=0.0):
    """You and her side by side (you on the left as the phone sees you), facing the phone you hold up in your right
    hand at arm's length, a little above your eyes, screen to you both; her head tips onto your shoulder, her right
    hand on your chest, her left up by her cheek. rot_z: the way you both face (0 = -Y).
    Returns (you, her, phone, phone_loc, [your eye, her eye])."""
    a = math.radians(rot_z)
    R = Vector((-math.cos(a), -math.sin(a), 0))                       # your right (the rig faces -Y at rot_z 0)
    F = Vector((math.sin(a), -math.cos(a), 0))                        # the way you face
    yl = Vector(y_loc)
    gl = yl - R * gap + F * 0.03
    y = you(tuple(yl), rot_z=rot_z + 4)
    g = gf(tuple(gl), rot_z=rot_z - 8)
    pose(y, SELFIE_Y); pose(g, SELFIE_G)
    floor_feet(y, z=yl.z); floor_feet(g, z=gl.z)
    _update()
    ey, eg = eye(y), eye(g)
    mid = (ey + eg) * 0.5
    shp = y.world("RightArm")
    want = mid + R * 0.14 + F * 0.5 + Vector((0, 0, 0.08 + high))    # in front of the faces, a little high
    dv = want - shp
    pl = shp + dv.normalized() * min(dv.length, 0.6)                 # (within arm's reach)
    if pov:                                                           # (the lens: arm's length plus the phone,
        pl = mid + R * 0.05 + F * (0.74 - 0.35 * min(1.0, high / 0.5)) + Vector((0, 0, 0.1 + high))  # wide enough)
    if pov:                                                           # the phone's own view: no phone; the arm
        ph = None                                                     # reaches past the lens and out of frame
        dvec = (mid - pl).normalized()
        t = empty(f"{name}_povgrip", pl - dvec * 0.12 + R * 0.3 + Vector((0, 0, -0.2)))
        pole = empty(f"{name}_povpole", shp + R * 0.35 + Vector((0, 0, -0.45)) + F * 0.2)
        c = y.ik("RightForeArm", t, chain=2, pole=pole); c.pole_angle = math.radians(-90)
        fingers(y, "Right", [(1, 55, 25)])
    else:
        ph, scr = phone(f"{name}_phone")
        key_phone(ph, 1, pl, mid)
        selfie_grip(y, ph)
    if her_pose:
        sp = y.world("Spine1")                                        # her palm flat on your chest, fingers up
        palm = skin_front(y, sp - R * 0.03 + Vector((0, 0, -0.05)), F, R) + F * 0.022   # (toward your shoulder),
        up = (Vector((0, 0, 0.85)) + R * 0.4 - F * 0.08).normalized()                 # her elbow down
        hand_on(g, "Right", y, "Spine1", off=palm - up * 0.07 - sp, name=f"{name}_chest",
                pole=g.world("RightArm") + F * 0.2 + Vector((0, 0, -0.5)), pole_angle=-160.0)
        hand_frame(g, "Right", 1, up, R - Vector((0, 0, 0.45)), y.rig, f"{name}_chest_ori")
        fingers(g, "Right", [(1, 26, 14)])                            # (relaxed, a little curved)
        cheek_hand(g, "Left")
    return y, g, ph, pl, [ey, eg]


# ============================================================================ sets
FENCE_X = 0.5 * nb.STEP           # the fence between your lawn and Dale's (x = 6.5)


def front_yard():
    """Your front lawn by day: short mown 3D grass where the camera looks; a tall wooden privacy fence (1.8 m) to
    Dale's yard at x = 6.5 instead of the pickets."""
    info = nb.street(night=False, grass=None, props=False)
    nb.grass("ep26_lawn", (0.8, -1.25, 6.4, 3.6), density=11000.0, seed=3, scale=(0.38, 0.62), z=0.012)
    root = bpy.data.objects.get("nb_pk2")
    if root:
        for o in [root] + list(root.children_recursive):
            bpy.data.objects.remove(o, do_unlink=True)
    nb.wood_fence((FENCE_X, -1.05), (FENCE_X, 4.5), h=1.8, name="ep26_fence")
    return info


def white_wall():
    """A plain white wall in the sun: a big smooth white wall, a pale pavement in front, soft sky light."""
    world_color((0.62, 0.68, 0.78), 0.9)
    sun(energy=3.4, rot=(52, 0, -25), color=(1.0, 0.96, 0.9), angle=4.0)
    wm = nb._mat("whitewall", lambda: mat_flat("ww_wall", (0.9, 0.9, 0.88), rough=0.9))
    box("ww_wall", (14.0, 0.3, 5.0), (0, 0.15, 2.5), wm)
    plane("ww_ground", (30, 20), (0, -8, 0), nb.walk_mat(), uv_scale=1.0)
    box("ww_kerb", (14.0, 0.06, 0.12), (0, -0.03, 0.06), nb._mat("wwkerb", lambda: mat_flat("ww_kerbm", (0.7, 0.7, 0.68), rough=0.9)))


# ============================================================================ shots
@shot
def sh01():
    """You're just trying to take one cute photo with your girl. - your front lawn on a sunny day: you hold the
    phone up at arm's length, she leans in with her hands under her chin; you both beam at the phone. The camera
    drifts in from the path."""
    n = frames_of("sh01")
    front_yard()
    y, g, ph, pl, faces = couple_selfie((4.3, 0.9, 0.012), 0.0)
    face(y, 1, CHEESE); face(g, 1, SWEET)
    look_keys(y, ph, [(1, 1.0)]); look_keys(g, ph, [(1, 1.0)])
    _update()
    mid = (y.world("Head") + g.world("Head")) * 0.5
    c0 = mid + Vector((1.25, -2.6, -0.2)); c1 = mid + Vector((1.05, -2.15, -0.18))
    tg = mid + Vector((0.05, 0, -0.32))
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg + Vector((0, 0, 0.03))))
    face_light(cam, energy=10, size=1.0)
    return n


@shot
def sh02():
    """But your gay neighbor, Dale, - the tall wooden fence to his yard: his fingers curl over the top, then Dale's
    head rises slowly until his eyes clear it, staring at you two with the biggest, creepiest grin."""
    n = frames_of("sh02")
    front_yard()
    hy = 1.5
    d = dale((FENCE_X + 0.32, hy, 0.0), rot_z=-90.0)
    pose(d, merge(STAND, {"lowerneck": {"rx": -6}, "upperneck": {"rx": -4}}))
    floor_feet(d, z=0.0)
    z0 = d.rig.location.z
    fh, fr0, fr1 = 7, 9, 24
    for f, dz in ((1, -0.42), (fr0, -0.42), (fr1, 0.17), (n, 0.2)):
        d.rig.location.z = z0 + dz; d.rig.keyframe_insert("location", index=2, frame=f)
    for side, s_ in (("Left", -1), ("Right", 1)):                       # hands curl over the top of the fence
        top = Vector((FENCE_X + 0.07, hy + s_ * 0.21, 1.83))
        t = empty(f"fence_{side}", top - Vector((0, 0, 0.22)))
        key_obj(t, 1, top - Vector((0, 0, 0.22))); key_obj(t, fh, top)
        c = d.ik(f"{side}ForeArm", t, chain=2)
        aim = empty(f"fenceaim_{side}", top + Vector((0.03, 0, 0.1)))        # (pointing up, then over the edge)
        key_obj(aim, 1, top + Vector((0.03, 0, 0.1))); key_obj(aim, fh - 2, top + Vector((0.03, 0, 0.15)))
        key_obj(aim, fh + 2, top + Vector((-0.12, 0, -0.1)))
        hc = d.rig.pose.bones[f"{side}Hand"].constraints.new("DAMPED_TRACK"); hc.target = aim; hc.track_axis = "TRACK_Y"
        fingers(d, side, [(1, 20, 10), (fh, 60, 25)])
    face(d, 1, GRIN_WIDE); face(d, fr1, CREEPY_SMILE); face(d, n, dict(CREEPY_SMILE, eyeWideLeft=0.55, eyeWideRight=0.55))
    cp = Vector((FENCE_X - 1.6, hy - 0.4, 1.86)); tg = Vector((FENCE_X, hy, 1.93))
    cam = Cam(lens=38, loc=tuple(cp), target=tuple(tg))
    cam.key(1, loc=tuple(cp), target=tuple(tg)); cam.key(n, loc=tuple(cp + Vector((0.22, 0.03, 0.0))), target=tuple(tg + Vector((0, 0, 0.03))))
    look_keys(d, cam_eye(cam), [(1, 1.0)])
    face_light(cam, energy=12, size=1.0)
    return n


@shot
def sh03():
    """keeps fucking photo bombing. - the phone's view (the selfie camera): you two beaming; Dale springs up between
    and behind you, jazz hands and a huge open grin - FLASH - the photo freezes with him in it."""
    n = frames_of("sh03")
    front_yard()
    y, g, ph, pl, faces = couple_selfie((4.3, 0.9, 0.012), 0.0, pov=True)
    face(y, 1, CHEESE); face(g, 1, SWEET)
    cam = pov_cam(pl, faces, lens=18)
    look_keys(y, cam_eye(cam), [(1, 1.0)]); look_keys(g, cam_eye(cam), [(1, 1.0)])
    _update()
    hy, hg = y.world("Head"), g.world("Head")
    mid = (hy + hg) * 0.5
    F = Vector((0, -1, 0))
    dl = Vector((mid.x, mid.y + 0.55, 0.012))
    d = dale(tuple(dl), rot_z=0.0)
    LOW = merge(STAND, {"lfemur": {"rx": -100}, "rfemur": {"rx": -100}, "ltibia": {"rx": 125}, "rtibia": {"rx": 125},
                        "root": {"rx": 30}, "lfoot": {"rx": 20}, "rfoot": {"rx": 20}})
    UP = merge(STAND, {"lfemur": {"rx": -8, "rz": -10}, "rfemur": {"rx": -8, "rz": 10}, "lowerneck": {"rz": 6},
                       "upperneck": {"rz": 5}})
    fs = at("sh03", 5.18); fsnap = at("sh03", 5.62)
    pose_seq(d, [(1, LOW), (fs - 4, LOW), (fs + 3, UP), (n, UP)], n)
    plant_feet(d, [1, fs - 4, fs, fs + 3, n])
    sink(d, [(1, -0.5), (fs - 4, -0.5), (fs + 3, 0.04)])
    _update(fs + 3)
    hd = d.world("Head")
    for side, s in (("Left", 1), ("Right", -1)):                       # jazz hands up by his face
        e0 = hd + Vector((s * 0.2, -0.05, -0.55)); e1 = hd + Vector((s * 0.36, -0.12, 0.1))
        t = empty(f"jazz_{side}", e0)
        low = e0 + Vector((0, 0, -0.5))                                  # (down with him while he hides)
        key_obj(t, 1, low); key_obj(t, fs - 4, low); key_obj(t, fs + 3, e1)
        for k, f in enumerate(range(fs + 3, n + 1, 3)):
            key_obj(t, f, e1 + Vector((0, 0, 0.025 if k % 2 else -0.01)))
        d.ik(f"{side}ForeArm", t, chain=2)
        fingers(d, side, [(1, 5, -10)])
    face(d, 1, GRIN_WIDE); face(d, fs + 2, JAZZ)
    look_keys(d, cam_eye(cam), [(1, 1.0)])
    handheld(cam, n, amp=0.003)
    ui_overlay(cam)
    flash(cam, fsnap + 1)
    FREEZE["sh03"] = fsnap
    face_light(cam, energy=8, size=0.8)
    return n


@shot
def sh04():
    """So you pose in front of a plain white wall, - a big plain white wall in the sun; you two step into place in
    front of it, you lift the phone, she leans in."""
    n = frames_of("sh04")
    white_wall()
    y, g, ph, pl, faces = couple_selfie((0.25, -0.75, 0.0), 0.0)
    face(y, 1, SMILE); face(y, 18, CHEESE); face(g, 1, SWEET)
    look_keys(y, ph, [(1, 1.0)]); look_keys(g, ph, [(1, 1.0)])
    _update()
    mid = (y.world("Head") + g.world("Head")) * 0.5
    c0 = mid + Vector((1.0, -2.5, -0.25)); c1 = mid + Vector((0.85, -2.1, -0.22))
    tg = mid + Vector((0.0, 0, -0.35))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    face_light(cam, energy=8, size=1.2)
    return n


@shot
def sh05():
    """except Dale's head pops up right behind you. - the phone's view: you two against the white wall; Dale's head
    rises up from below, right between and behind your heads, grinning - FLASH."""
    n = frames_of("sh05")
    white_wall()
    y, g, ph, pl, faces = couple_selfie((0.25, -0.75, 0.0), 0.0, pov=True)
    face(y, 1, CHEESE); face(g, 1, SWEET)
    cam = pov_cam(pl, faces, lens=18)
    look_keys(y, cam_eye(cam), [(1, 1.0)]); look_keys(g, cam_eye(cam), [(1, 1.0)])
    _update()
    hy, hg = y.world("Head"), g.world("Head")
    mid = (hy + hg) * 0.5
    d = dale((mid.x, -0.3, 0.0), rot_z=0.0)
    SQUAT = merge(STAND, {"lfemur": {"rx": -110, "rz": -15}, "rfemur": {"rx": -110, "rz": 15}, "ltibia": {"rx": 135},
                          "rtibia": {"rx": 135}, "root": {"rx": 15}, "lfoot": {"rx": 25}, "rfoot": {"rx": 25}})
    RISE = merge(STAND, {"lfemur": {"rx": -30, "rz": -8}, "rfemur": {"rx": -30, "rz": 8}, "ltibia": {"rx": 45},
                         "rtibia": {"rx": 45}, "root": {"rx": 6}, "lowerneck": {"rz": -4}})
    fr0, fr1 = at("sh05", 9.9), at("sh05", 10.75)
    fsnap = at("sh05", 11.35)
    pose_seq(d, [(1, SQUAT), (fr0, SQUAT), (fr1, RISE), (n, RISE)], n)
    plant_feet(d, [1, fr0, (fr0 + fr1) // 2, fr1, n])
    sink(d, [(1, -0.45), (fr0, -0.45), (fr1, 0.0)])
    arms_crossed(d)
    face(d, 1, GRIN_WIDE); face(d, fr1, CREEPY_SMILE)
    look_keys(d, cam_eye(cam), [(1, 1.0)])
    handheld(cam, n, amp=0.003, seed=5)
    ui_overlay(cam)
    flash(cam, fsnap + 1)
    FREEZE["sh05"] = fsnap
    face_light(cam, energy=8, size=0.8)
    return n


# ============================================================================ the bedroom (locked, curtained, mirrored)
RW, RD, RH = rooms.W, rooms.D, rooms.H
MIR = Vector((-RW / 2 + 0.035, -1.4, 1.15))        # the big mirror on the left wall (faces +X), 0.9 x 2.0
MIR_SIZE = (0.9, 2.0)
MIR2 = Vector((-RW / 2 + 0.03, 1.25, 1.55))         # a small round mirror past the wardrobe
BOLT_Z = 1.3                                        # the barrel bolt on the door (door-local; the room side is +y)
BOLT_OPEN, BOLT_SHUT = -rooms.DOOR_W + 0.15, -rooms.DOOR_W + 0.08   # its knob's x, unlocked / locked
WIN_CY = 0.5 * (rooms.WIN[0] + rooms.WIN[1])


def curtain(name, outer_y, sign, width=1.08, h=2.3, folds=9):
    """A curtain hanging on the right wall in front of the window: a pleated sheet (sine folds), its origin at the
    outer edge; it grows toward the window centre along `sign` (+-Y) with scale.y (open ~0.37, shut 1.0)."""
    bm = bmesh.new()
    nx, nz = 72, 2
    rows = []
    for j in range(nz + 1):
        z = -h / 2 + h * j / nz
        rows.append([bm.verts.new((0.035 * math.sin(2 * math.pi * folds * i / nx), sign * width * i / nx, z)) for i in range(nx + 1)])
    for j in range(nz):
        for i in range(nx):
            f = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
            f.smooth = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); lib.scene().collection.objects.link(o)
    sm = o.modifiers.new("thick", "SOLIDIFY"); sm.thickness = 0.012
    o.data.materials.append(nb._mat("curtainfab", lambda: mat_flat("ep26_curtain", (0.78, 0.74, 0.66), rough=0.95)))
    o.location = (RW / 2 - 0.16, outer_y, 1.27)
    edge = empty(f"{name}_edge", (0, 0, 0)); edge.parent = o; edge.location = (0, sign * width, 0.2)
    return o, edge


def mirror(name, center, size, normal_rot=(0, 90, 0), frame=True, probe=True):
    """A real mirror (metal, roughness 0) with an EEVEE planar probe on it (needs ray tracing on: mirror_rt())."""
    mm = nb._mat("mirrorglass", lambda: mat_flat("ep26_mirror", (0.93, 0.93, 0.93), metal=1.0, rough=0.0))
    w, h = size
    pl = plane(name, (h, w), tuple(center), mm, rot=normal_rot)       # (rot (0,90,0): local x -> -z, so (h, w))
    if frame:
        fm = nb._mat("mirrorframe", lambda: mat_flat("ep26_mframe", (0.15, 0.1, 0.06), rough=0.4))
        box(f"{name}_frame", (0.025, w + 0.07, h + 0.07), tuple(Vector(center) + Vector((-0.014, 0, 0))), fm, bevel=0.008)
    if probe:
        bpy.ops.object.lightprobe_add(type="PLANE", location=tuple(Vector(center) + Vector((0.002, 0, 0))),
                                      rotation=tuple(math.radians(a) for a in normal_rot))
        pr = bpy.context.object; pr.name = f"{name}_probe"; pr.scale = (h / 2, w / 2, 1.0)
    return pl


def mirror_rt():
    """Ray tracing on, so the planar probes show reflections."""
    ee = bpy.context.scene.eevee
    ee.use_raytracing = True
    ee.ray_tracing_method = "SCREEN"
    for o in bpy.data.objects:                                       # (area lights would show as white panels)
        if o.type == "LIGHT":
            o.visible_glossy = False


def barrel_bolt(hinge):
    """A brass barrel bolt on the room side of the door by its edge: plate, two straps, the keeper on the frame and
    the sliding bolt (empty 'ep26_bolt' at its knob, slides along door-local x). Returns (bolt, knob ball empty)."""
    brass = nb._mat("brass", lambda: mat_flat("nb_brass", (0.8, 0.62, 0.25), metal=1.0, rough=0.25))
    dw = rooms.DOOR_W

    def kid(o, par=hinge):
        o.parent = par
        return o
    kid(box("ep26_boltplate", (0.205, 0.004, 0.045), (-dw + 0.1125, 0.0245, BOLT_Z), brass, bevel=0.0015))
    for k, x in enumerate((0.035, 0.19)):
        kid(box(f"ep26_boltstrap{k}", (0.022, 0.024, 0.028), (-dw + x, 0.035, BOLT_Z), brass, bevel=0.003))
    kid(box("ep26_boltkeeper", (0.035, 0.03, 0.04), (-dw - 0.03, 0.035, BOLT_Z), brass, bevel=0.004))
    bolt = kid(empty("ep26_bolt", (BOLT_OPEN, 0.035, BOLT_Z)))
    kid(cylinder("ep26_boltrod", 0.0075, 0.19, (-0.04, 0, 0), brass, rot=(0, 90, 0), verts=20), bolt)
    kid(cylinder("ep26_boltstem", 0.0055, 0.034, (0, 0.017, 0), brass, rot=(90, 0, 0), verts=16), bolt)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.011, location=(0, 0.036, 0), segments=20, ring_count=10)
    ball = bpy.context.object; ball.name = "ep26_boltball"; ball.data.materials.append(brass)
    bpy.ops.object.shade_smooth(); kid(ball, bolt)
    knob = kid(empty("ep26_boltknob", (0, 0.036, 0)), bolt)
    return bolt, knob


def palm_axis(ch, side, f):
    """The hand bone's local axis that points out of the palm (the side its fingers curl to), at frame f."""
    _update(f)
    mw = ch.rig.matrix_world; pb = ch.rig.pose.bones[f"{side}Hand"]
    m = mw.to_3x3() @ pb.matrix.to_3x3()
    yv = m.col[1].normalized()
    v = (mw @ ch.rig.pose.bones[f"{side}HandFinger1"].tail) - (mw @ pb.tail)
    v -= yv * v.dot(yv)
    ax = {"TRACK_X": m.col[0], "TRACK_NEGATIVE_X": -m.col[0], "TRACK_Z": m.col[2], "TRACK_NEGATIVE_Z": -m.col[2]}
    return max(ax, key=lambda k: ax[k].normalized().dot(v.normalized()))


def hand_frame(ch, side, f, knuckles, thumb, parent, name):
    """Turn the hand (COPY_ROTATION from an empty riding on `parent`) so that, in its pose at frame f, its knuckles
    (the finger base bone) point along `knuckles` and its thumb lies toward `thumb` (world directions). (This rig's
    fingers run along the hand bone's -X, so aiming the hand bone itself doesn't aim the fingers.)"""
    _update(f)
    mw = ch.rig.matrix_world; pbs = ch.rig.pose.bones
    hm = (mw.to_3x3() @ pbs[f"{side}Hand"].matrix.to_3x3()).normalized()
    a_w = (mw.to_3x3() @ pbs[f"{side}FingerBase"].matrix.to_3x3()).col[1]
    b_w = (mw @ pbs[f"{side[0]}Thumb"].tail) - (mw @ pbs[f"{side}FingerBase"].head)

    def frame(a, b):
        a = a.normalized(); b = (b - a * b.dot(a)).normalized()
        return Matrix((a, b, a.cross(b))).transposed()
    want = frame(Vector(knuckles), Vector(thumb)) @ frame(hm.transposed() @ a_w, hm.transposed() @ b_w).transposed()
    o = empty(name, (0, 0, 0)); o.parent = parent
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (parent.matrix_world.to_3x3().normalized().inverted() @ want).to_quaternion()
    c = pbs[f"{side}Hand"].constraints.new("COPY_ROTATION"); c.target = o
    return o


def hollow(ch, side, f):
    """The hollow of a closed hand, where a held knob sits: between the knuckles, the curled fingertips and the
    thumb tip (at frame f)."""
    _update(f)
    mw = ch.rig.matrix_world; pb = ch.rig.pose.bones
    pts = (mw @ pb[f"{side}FingerBase"].head, mw @ pb[f"{side}HandFinger1"].tail, mw @ pb[f"{side[0]}Thumb"].tail)
    return sum(pts, Vector()) / 3.0


def mirror_unlit():
    """Light linking: no light falls on the mirror glass (lit directly, a perfect mirror shows every area light as a
    white panel; its picture is all reflection anyway). Call after the shot's last light."""
    coll = bpy.data.collections.get("ep26_glass") or bpy.data.collections.new("ep26_glass")
    for nm in ("ep26_mirror", "ep26_mirror2"):
        o = bpy.data.objects.get(nm)
        if o and o.name not in coll.objects:
            coll.objects.link(o)
    for co in coll.collection_objects:
        co.light_linking.link_state = "EXCLUDE"
    lamp = bpy.data.objects.get("rm_ceillamp")                       # (its glowing disc reads as a white glitch
    if lamp:                                                          # in the glass)
        lamp.hide_probe_plane = True
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.light_linking.receiver_collection = coll


def your_bedroom(curtains_shut=True, f_shut=None, mirrors=True, covered=False, sheet=None, beam=False):
    """Your bedroom by day (rooms.bedroom "yours") with a deadbolt on the door, pleated curtains (shut, or shutting
    over f_shut = (f0, f1)), the full-length mirror on the left wall and a small round one past the wardrobe
    (covered: both draped; sheet: the big one gets its sheet in sh10). Returns rooms' dict plus 'lock', 'curtains',
    'sun'."""
    info = rooms.bedroom(night=False, style="yours")
    for nm in ("rm_curtain-1", "rm_curtain1"):
        o = bpy.data.objects.get(nm)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    hinge = info["door"]
    bolt, knob = barrel_bolt(hinge)
    y0, y1 = rooms.WIN[0], rooms.WIN[1]
    cr, er = curtain("ep26_curtR", y0 - 0.5, 1)       # (y0 - 0.5 -> grows +Y)
    cl, el = curtain("ep26_curtL", y1 + 0.5, -1)
    sun_l = bpy.data.objects.get("rm_sun")
    s_open, s_shut = (0.37, 1.0)
    if f_shut:
        f0, f1 = f_shut
        for o in (cr, cl):
            for f, v in ((1, s_open), (f0, s_open), (f1, s_shut)):
                o.scale = (1, v, 1); o.keyframe_insert("scale", index=1, frame=f)
        if sun_l:
            for f, e in ((1, 110), (f0, 110), (f1, 14)):
                sun_l.data.energy = e; sun_l.data.keyframe_insert("energy", frame=f)
    else:
        v = s_shut if curtains_shut else s_open
        for o in (cr, cl):
            o.scale = (1, v, 1)
        if sun_l and curtains_shut:                                   # (the curtains block it; in a mirror it
            bpy.data.objects.remove(sun_l, do_unlink=True); sun_l = None  # would show as a white panel)
    if curtains_shut or f_shut:                                       # cosy: the lamp and a warm fill carry it
        area("ep26_warmfill", (0.6, -1.2, 2.5), (-0.8, -1.0, 0.8), energy=70, size=2.0, color=(1.0, 0.86, 0.68))
    if mirrors:
        mirror("ep26_mirror", MIR, MIR_SIZE)
        rm = bpy.data.objects["ep26_mirror"]
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.24, depth=0.012, location=tuple(MIR2), rotation=(0, math.radians(90), 0))
        r2 = bpy.context.object; r2.name = "ep26_mirror2"; r2.data.materials.append(rm.data.materials[0])
        fr = nb._mat("mirrorframe", lambda: mat_flat("ep26_mframe", (0.15, 0.1, 0.06), rough=0.4))
        bpy.ops.mesh.primitive_torus_add(major_radius=0.25, minor_radius=0.018, location=tuple(MIR2), rotation=(0, math.radians(90), 0))
        bpy.context.object.data.materials.append(fr)
        if covered:
            towel("ep26_towel2", MIR2, (0.62, 0.7), (0.9, 0.9, 0.88))
        if covered and sheet is None:
            towel("ep26_sheet", MIR + Vector((0.03, 0, 0.0)), (1.06, 2.14), (0.95, 0.95, 0.97), folds=7)
    info.update({"bolt": bolt, "knob": knob, "curtains": (cr, cl), "edges": (er, el), "sun": sun_l})
    return info


def towel(name, center, size, rgb, folds=4):
    """A cloth draped over a wall mirror (a pleated hanging sheet, slightly off the wall), origin at its top edge."""
    w, h = size
    bm = bmesh.new()
    nx, nz = 40, 16
    rows = []
    for j in range(nz + 1):
        t = j / nz
        z = -h * t
        rows.append([bm.verts.new((0.02 + 0.03 * t + 0.018 * math.sin(math.pi * folds * i / nx * 2) * (0.3 + t),
                                   -w / 2 + w * i / nx, z)) for i in range(nx + 1)])
    for j in range(nz):
        for i in range(nx):
            f = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i])); f.smooth = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); lib.scene().collection.objects.link(o)
    o.modifiers.new("thick", "SOLIDIFY").thickness = 0.008
    o.data.materials.append(nb._mat(f"towel{rgb}", lambda: mat_flat("ep26_towel", rgb, rough=0.95)))
    o.location = Vector(center) + Vector((0.0, 0, h / 2 + 0.03))
    return o


@shot
def sh06():
    """So you lock the door - close on the inside of your bedroom door: your hand comes in, takes the knob of the
    brass barrel bolt and slides it home into the keeper - clack."""
    n = frames_of("sh06")
    info = your_bedroom(curtains_shut=False, mirrors=False)
    bolt, knob = info["bolt"], info["knob"]
    fs0, fs1 = 10, 15
    for f, x in ((1, BOLT_OPEN), (fs0, BOLT_OPEN), (fs1, BOLT_SHUT)):
        bolt.location.x = x; bolt.keyframe_insert("location", index=0, frame=f)
    _update()
    kp = knob.matrix_world.translation.copy()
    y = you((kp.x + 0.42, -RD / 2 + 0.5, 0.0), rot_z=10.0)
    pose(y, merge(STAND, {"lowerneck": {"rx": 14}}))
    floor_feet(y)
    fg = 8                                                            # the hand closes on the knob
    t = empty("lockhand", (0, 0, 0)); t.parent = bolt                 # the wrist target rides on the bolt
    t.location = (0.06, 0.03, 0.04)
    pole = empty("lockpole", y.world("RightArm") + Vector((0.05, 0.2, -0.5)))
    c = y.ik("RightForeArm", t, chain=2, pole=pole); c.pole_angle = math.radians(-90)
    fingers(y, "Right", [(1, 12, 8), (fg - 3, 12, 8), (fg, 105, 60)])
    hand_frame(y, "Right", fg + 1, Vector((-1.0, 0.0, -0.3)), Vector((0.0, -1.0, -0.3)), bolt, "lockori")
    inv = bolt.matrix_world.to_3x3().inverted()
    for _ in range(4):                                                # put the hand's hollow on the knob
        err = knob.matrix_world.translation - hollow(y, "Right", fg + 1)
        t.location = t.location + inv @ err
    print("SH06_GRIP_ERR", round(err.length, 4))
    gp = t.location.copy()
    key_obj(t, 1, gp + inv @ Vector((0.22, 0.3, -0.32))); key_obj(t, fg - 2, gp); key_obj(t, n, gp)
    face(y, 1, FIRM)
    mid = kp + Vector((-0.035, 0, 0))
    cp = mid + Vector((-0.3, 0.5, 0.1))
    cam = Cam(lens=40, loc=tuple(cp), target=tuple(mid + Vector((0.05, 0, -0.04))))
    cam.key(1, loc=tuple(cp), target=tuple(mid + Vector((0.05, 0, -0.04))))
    cam.key(n, loc=tuple(cp + Vector((0.03, -0.05, 0))), target=tuple(mid + Vector((0.02, 0, -0.04))))
    face_light(cam, energy=6, size=0.8)
    return n


@shot
def sh07():
    """and shut the curtains. - you at the window, from behind: you sweep both curtains shut - the sunlight goes,
    the room drops to cosy lamplight."""
    n = frames_of("sh07")
    f0, f1 = 7, 17
    info = your_bedroom(f_shut=(f0, f1), mirrors=False)
    er, el = info["edges"]
    y = you((RW / 2 - 0.62, WIN_CY, 0.0), rot_z=90.0)
    pose(y, merge(STAND, {"lowerneck": {"rx": 4}}))
    floor_feet(y)
    _update()
    for side, edge in (("Right", er), ("Left", el)):
        t = empty(f"curt_{side}", (0, 0, 0))
        t.parent = edge; t.location = (-0.07, 0.0, 0.0)
        reach = empty(f"curtreach_{side}", (0, 0, 0))
        sh_ = y.world(f"{side}Arm")
        c = y.ik(f"{side}ForeArm", t, chain=2)
        c.influence = 0.0; c.keyframe_insert("influence", frame=1)
        c.influence = 1.0; c.keyframe_insert("influence", frame=f0 - 1)
        fingers(y, side, [(1, 20, 10), (f0 - 1, 70, 30)])
        bpy.data.objects.remove(reach)
    face(y, 1, FIRM)
    cp = Vector((0.15, -1.75, 1.55)); tg = Vector((RW / 2 - 0.2, WIN_CY, 1.35))
    cam = Cam(lens=26, loc=tuple(cp), target=tuple(tg))
    cam.key(1, loc=tuple(cp), target=tuple(tg)); cam.key(n, loc=tuple(cp + Vector((0.12, 0.1, 0))), target=tuple(tg))
    face_light(cam, energy=5, size=1.0)
    return n


def mirror_pair(name="mp"):
    """You two in front of the full-length mirror, backs to it, facing the phone (its own view: no phone)."""
    y, g, ph, pl, faces = couple_selfie((MIR.x + 0.72, MIR.y - 0.31, 0.0), 90.0, pov=True, name=name)
    return y, g, pl, faces


def virtual(p):
    """A point's image in the big mirror (reflected across its plane x = MIR.x)."""
    p = Vector(p)
    return Vector((2 * MIR.x - p.x, p.y, p.z))


@shot
def sh08():
    """Much better. - the phone's view in the cosy room: you two smiling, the full-length mirror behind you shows
    only your backs and the room."""
    n = frames_of("sh08")
    your_bedroom(curtains_shut=True)
    mirror_rt()
    y, g, pl, faces = mirror_pair()
    face(y, 1, CHEESE); face(g, 1, SWEET)
    cam = pov_cam(pl, faces, lens=18)
    look_keys(y, cam_eye(cam), [(1, 1.0)]); look_keys(g, cam_eye(cam), [(1, 1.0)])
    handheld(cam, n, amp=0.002, seed=8)
    ui_overlay(cam)
    face_light(cam, energy=6, size=0.8)
    mirror_unlit()
    return n


@shot
def sh09():
    """But now this fucking weirdo is in the mirror behind you. - the same view: in the mirror, between your heads,
    Dale - standing right behind the phone - grins and gives a slow little wave; she sees him and gasps; the phone
    zooms into the mirror on his face."""
    n = frames_of("sh09")
    your_bedroom(curtains_shut=True)
    mirror_rt()
    y, g, pl, faces = mirror_pair()
    cam = pov_cam(pl, faces, lens=18)
    _update()
    cpos = cam.cam.matrix_world.translation.copy()
    vtx = Vector((2 * MIR.x - (cpos.x + 0.35), 0, 0))                # his image: 17 deg right, 8 deg up
    dx = cpos.x - vtx.x
    dy_, ez = dx * math.tan(math.radians(17)), cpos.z + dx * math.tan(math.radians(8))
    stool_h = 0.0
    d = dale((cpos.x + 0.35, cpos.y + dy_, 0.0), rot_z=-90.0)
    pose(d, merge(STAND, {"lowerneck": {"rz": 5}}))
    floor_feet(d)
    _update()
    stool_h = max(0.0, ez - eye(d).z)
    d.rig.location.z += stool_h
    stool = nb._mat("stool", lambda: mat_flat("ep26_stool", (0.55, 0.35, 0.18), rough=0.6))
    box("ep26_stool", (0.42, 0.36, stool_h), (cpos.x + 0.35, cpos.y + dy_, stool_h / 2), stool, bevel=0.01)
    _update()
    hd = d.world("Head"); Rd = right_of(d); Fd = fwd_of(d)
    base = hd + Rd * 0.28 + Vector((0, 0, 0.1)) + Fd * 0.12
    wv = empty("wave09", base)
    for k, f in enumerate(range(1, n + 1, 7)):
        key_obj(wv, f, base + Rd * (0.06 if k % 2 else -0.02))
    grip(d, "Right", base, parent=wv, reach=0.0)
    fingers(d, "Right", [(1, 8, 5)])
    face(d, 1, CREEPY_SMILE)
    look_keys(d, empty("dale_mirrorlook", Vector((MIR.x, hd.y, hd.z + 0.05))), [(1, 1.0)])
    fsee, fz0, fz1 = at("sh09", 16.55), at("sh09", 16.9), at("sh09", 17.7)
    face(y, 1, CHEESE); face(y, fsee + 4, dict(STUNNED, jawOpen=0.2))
    face(g, 1, SWEET); face(g, fsee, dict(STUNNED, jawOpen=0.3, mouthFunnel=0.3))
    look_keys(y, cam_eye(cam), [(1, 1.0), (fsee + 2, 1.0), (fsee + 8, 0.0)])
    look_keys(g, cam_eye(cam), [(1, 1.0), (fsee - 2, 1.0), (fsee + 4, 0.3)])
    vd = virtual(eye(d))
    tg0 = (Vector(faces[0]) + Vector(faces[1])) * 0.5
    cam.key(1, loc=tuple(cpos), target=tuple(tg0)); cam.key(fz0, loc=tuple(cpos), target=tuple(tg0))
    cam.key(fz1, loc=tuple(cpos), target=tuple(vd + Vector((0, 0, -0.02))))
    cam.cam.data.lens = 18; cam.cam.data.keyframe_insert("lens", frame=fz0)
    cam.cam.data.lens = 46; cam.cam.data.keyframe_insert("lens", frame=fz1)
    handheld(cam, n, amp=0.0015, seed=9)
    ui_overlay(cam)
    face_light(cam, energy=6, size=0.8)
    mirror_unlit()
    return n


@shot
def sh10():
    """So you cover every mirror in the house, - the small round mirror is already under a towel; you fling a white
    sheet up over the big one and it drops down over the glass."""
    n = frames_of("sh10")
    your_bedroom(curtains_shut=True, covered=True, sheet=True)
    mirror_rt()
    f_up, f_drop = 10, 22
    sh = towel("ep26_sheet", MIR + Vector((0.03, 0, 0.0)), (1.06, 2.14), (0.95, 0.95, 0.97), folds=7)
    top = sh.location.copy()
    for f, sz, dz in ((1, 0.12, 0.25), (f_up, 0.12, 0.2), (f_drop, 1.0, 0.0), (f_drop + 3, 0.97, 0.0), (f_drop + 6, 1.0, 0.0)):
        sh.scale = (1, 1, sz); sh.location = top + Vector((0.05 * (1 - sz), 0, dz))
        sh.keyframe_insert("scale", index=2, frame=f); sh.keyframe_insert("location", frame=f)
    y = you((MIR.x + 0.62, MIR.y + 0.1, 0.0), rot_z=-90.0)
    REACH = merge(STAND, {"lowerneck": {"rx": -12}})
    pose(y, REACH)
    floor_feet(y)
    _update()
    for side, s_ in (("Left", -1), ("Right", 1)):
        p_hi = top + Vector((0.12, s_ * 0.36, 0.28)); p_lo = top + Vector((0.18, s_ * 0.38, -0.1))
        t = empty(f"sheet_{side}", p_hi)
        key_obj(t, 1, p_hi + Vector((0.15, 0, -0.35))); key_obj(t, f_up, p_hi); key_obj(t, f_drop, p_lo)
        key_obj(t, n, p_lo + Vector((0.15, 0, -0.45)))
        y.ik(f"{side}ForeArm", t, chain=2)
        fingers(y, side, [(1, 60, 30), (f_drop, 60, 30), (f_drop + 4, 15, 10)])
    face(y, 1, FIRM); face(y, f_drop + 4, dict(PROUD))
    cp = Vector((0.55, MIR.y - 0.6, 1.5)); tg = Vector((MIR.x, MIR.y + 0.9, 1.25))
    cam = Cam(lens=24, loc=tuple(cp), target=tuple(tg))
    cam.key(1, loc=tuple(cp), target=tuple(tg)); cam.key(n, loc=tuple(cp + Vector((-0.15, 0.05, 0))), target=tuple(tg))
    face_light(cam, energy=6, size=1.0)
    mirror_unlit()
    return n


@shot
def sh11():
    """except Dale was hanging from the ceiling the whole time. - you two pose for a high selfie in front of the
    covered mirror (framed tight, the ceiling out of frame); the camera cranes down and tilts up past the phone:
    Dale is spread flat on the ceiling right above you, face down, grinning at us."""
    n = frames_of("sh11")
    your_bedroom(curtains_shut=True, covered=True)
    y, g, ph, pl, faces = couple_selfie((MIR.x + 1.3, MIR.y - 0.21, 0.0), 90.0, high=0.3)
    face(y, 1, CHEESE); face(g, 1, SWEET)
    look_keys(y, ph, [(1, 1.0)]); look_keys(g, ph, [(1, 1.0)])
    _update()
    mid = (y.world("Head") + g.world("Head")) * 0.5
    d = dale((mid.x, mid.y, RH - 0.3), rot_z=90.0)
    pose_dale_ceiling(d, mid.x + 0.1, mid.y)
    face(d, 1, CREEPY_SMILE); face(d, n, dict(CREEPY_SMILE, eyeWideLeft=0.5, eyeWideRight=0.5))
    _update()
    ft0, ft1 = at("sh11", 22.15), at("sh11", 22.75)
    c0 = mid + Vector((1.25, 0.3, -0.2)); c1 = mid + Vector((1.0, 0.3, -0.45))
    t0 = mid + Vector((0, 0.05, -0.32)); t1 = eye(d) + Vector((0.05, 0, 0.1))
    cam = Cam(lens=34, loc=tuple(c0), target=tuple(t0))
    cam.key(1, loc=tuple(c0), target=tuple(t0)); cam.key(ft0, loc=tuple(c0), target=tuple(t0))
    cam.key(ft1, loc=tuple(c1), target=tuple(t1))
    cam.key(n, loc=tuple(c1 + Vector((-0.04, 0, -0.03))), target=tuple(t1))
    cam.cam.data.lens = 34; cam.cam.data.keyframe_insert("lens", frame=ft0)
    cam.cam.data.lens = 20; cam.cam.data.keyframe_insert("lens", frame=ft1)
    look_keys(d, cam_eye(cam), [(1, 1.0)])
    face_light(cam, energy=6, size=1.0)
    return n


def pose_dale_ceiling(d, head_x, y):
    """Dale flat on the ceiling, face down, arms and legs spread like a gecko: turned so his front faces the floor
    (rot x 90) and his head points +X (toward the camera, so his face reads upright from below), his back against
    the ceiling; his head over head_x."""
    pose(d, {"lfemur": {"rz": -20}, "rfemur": {"rz": 20}, "lhumerus": {"rz": 75}, "rhumerus": {"rz": -75},
             "lradius": {"rx": 30}, "rradius": {"rx": 30}, "lowerneck": {"rx": -30}, "upperneck": {"rx": -25}})
    d.rig.rotation_mode = "XYZ"
    d.rig.rotation_euler = (math.radians(90), 0, math.radians(90))
    d.rig.location = (head_x - 1.7, y, RH - 0.3)
    _update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = d.body.evaluated_get(dg); me = ev.to_mesh()
    pts = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    top = max(p.z for p in pts); front = max(p.x for p in pts)
    d.rig.location.z += (RH - 0.012) - top
    d.rig.location.x += (head_x + 0.1) - front
    _update()


# ============================================================================ the beach
def walk(ch, n, speed=1.0, start=60):
    """A mocap stroll along the way the character faces (CMU 07_01)."""
    ch.clip("07_01", **src(n, start, speed=speed, in_place=False))


def track_cam(cam, chars, n, off, look_off=(0, 0, 0), every=6):
    """Key the camera to ride with the characters (their hips' midpoint): at mid + off, aimed at mid + look_off."""
    for f in sorted(set(list(range(1, n + 1, every)) + [n])):
        _update(f)
        m = sum((c.world("Hips") for c in chars), Vector()) / len(chars)
        cam.key(f, loc=tuple(m + Vector(off)), target=tuple(m + Vector(look_off)), interp="LINEAR")


def wave_arms(ch, n, f0=1, every=4, amp=0.12, both=True, name="wave"):
    """Both arms up over the head, hands waving side to side (IK targets keyed)."""
    _update(f0)
    hd = ch.world("Head"); R = right_of(ch); F = fwd_of(ch)
    for side, s in (("Left", -1), ("Right", 1)) if both else (("Right", 1),):
        base = hd + R * (s * 0.3) + F * 0.08 + Vector((0, 0, 0.32))
        t = empty(f"{name}_{ch.name}_{side}", base)
        for k, f in enumerate(range(f0, n + 1, every)):
            key_obj(t, f, base + R * (amp if (k + (s > 0)) % 2 else -amp * 0.6))
        pole = empty(f"{name}pole_{ch.name}_{side}", ch.world(f"{side}Arm") + R * (s * 0.4) + Vector((0, 0, -0.3)) - F * 0.2)
        c = ch.ik(f"{side}ForeArm", t, chain=2, pole=pole); c.pole_angle = math.radians(-90)
        fingers(ch, side, [(1, 5, -5)])


@shot
def sh12():
    """So you take her to the beach instead. - a bright beach: you two stroll along the sand by the turquoise sea,
    happy at last; the camera tracks with you, low."""
    n = frames_of("sh12")
    vc.beach()
    y = you((-2.2, 3.0, 0.0), rot_z=90.0)
    g = gf((-2.28, 2.55, 0.0), rot_z=90.0)
    walk(y, n, speed=0.85, start=60); walk(g, n, speed=0.85, start=78)
    face(y, 1, SMILE); face(g, 1, SWEET)
    look_keys(g, y, [(1, 0.6)])
    cam = Cam(lens=30, loc=(0, 0, 1), target=(0, 0, 1))
    track_cam(cam, [y, g], n, off=(2.3, -2.1, -0.12), look_off=(0.2, 0.15, 0.1))
    face_light(cam, energy=10, size=1.2)
    return n


BEACH_X, BEACH_Y = 0.6, 6.6                         # where you two take the beach selfie (the sea behind you at +Y)


def beach_pair(name="bp", pov=True):
    z = vc.beach_z(BEACH_Y, BEACH_X)
    return couple_selfie((BEACH_X, BEACH_Y, z), 0.0, pov=pov, name=name)


@shot
def sh13():
    """But Dale is already in the water behind you - the phone's view on the beach: you two beaming, the sea behind;
    out in the water past her shoulder, Dale - waist deep, sunglasses - waves both arms at the lens."""
    n = frames_of("sh13")
    vc.beach()
    y, g, ph, pl, faces = beach_pair()
    face(y, 1, CHEESE); face(g, 1, SWEET)
    cam = pov_cam(pl, faces, lens=18)
    look_keys(y, cam_eye(cam), [(1, 1.0)]); look_keys(g, cam_eye(cam), [(1, 1.0)])
    d = dale_beach((BEACH_X + 0.78, BEACH_Y + 7.4, 0.0), rot_z=-5.0)     # (in the gap between your heads)
    pose(d, STAND)
    floor_feet(d, z=vc.SEA_Z - 0.98)                                 # (waist deep: the sea hides the rest)
    wave_arms(d, n, every=4, amp=0.11)
    face(d, 1, GRIN_WIDE); face(d, n // 2, JAZZ)
    look_keys(d, cam_eye(cam), [(1, 1.0)])
    _update()
    cpos = cam.cam.matrix_world.translation.copy()
    tg0 = (Vector(faces[0]) + Vector(faces[1])) * 0.5
    fz0, fz1 = at("sh13", 27.55), at("sh13", 28.25)                  # (the phone zooms in on him)
    cam.key(1, loc=tuple(cpos), target=tuple(tg0)); cam.key(fz0, loc=tuple(cpos), target=tuple(tg0))
    cam.key(fz1, loc=tuple(cpos), target=tuple(d.world("Head") + Vector((0, 0, -0.12))))
    cam.cam.data.lens = 18; cam.cam.data.keyframe_insert("lens", frame=fz0)
    cam.cam.data.lens = 50; cam.cam.data.keyframe_insert("lens", frame=fz1)
    handheld(cam, n, amp=0.002, seed=13)
    ui_overlay(cam)
    face_light(cam, energy=8, size=0.8)
    return n


@shot
def sh14():
    """in a tiny pink thong. - low on the sand, slow motion: Dale wades out of the shallows toward us in nothing but a
    tiny pink thong and sunglasses, strutting like a lifeguard."""
    n = frames_of("sh14")
    vc.beach()
    x0 = BEACH_X + 1.2
    d = dale_beach((x0, BEACH_Y + 4.3, 0.0), rot_z=4.0)
    walk(d, n, speed=0.5, start=70)
    _update(1); y_a = d.world("Hips").y
    _update(n); y_b = d.world("Hips").y
    z_a = vc.beach_z(y_a, x0) - 0.02; z_b = vc.beach_z(y_b, x0) - 0.02
    for f, z in ((1, z_a), (n, z_b)):                                 # (up the slope out of the water)
        d.rig.location.z = z; d.rig.keyframe_insert("location", index=2, frame=f)
    face(d, 1, SMUG); face(d, n - 10, dict(SMUG, browOuterUpLeft=0.9))
    cam = Cam(lens=32, loc=(0, 0, 1), target=(0, 0, 1))
    track_cam(cam, [d], n, off=(-0.3, -3.0, -0.5), look_off=(0.0, 0.0, 0.08), every=8)
    look_keys(d, cam_eye(cam), [(1, 0.8)])
    face_light(cam, energy=40, size=2.0)
    return n


# ============================================================================ the mountain top
BENT = merge(STAND, {"root": {"rx": 52}, "lfemur": {"rx": -74, "rz": 0}, "rfemur": {"rx": -74, "rz": 0},
                     "ltibia": {"rx": 42}, "rtibia": {"rx": 42}, "lfoot": {"rx": 12}, "rfoot": {"rx": 12},
                     "lowerneck": {"rx": -30}, "upperneck": {"rx": -16}})


def hands_on_knees(ch, name="hk"):
    for side in ("Left", "Right"):
        _update()
        F = fwd_of(ch)
        t = empty(f"{name}_{ch.name}_{side}", ch.world(f"{side}Leg") + F * 0.07 + Vector((0, 0, 0.03)))
        ch.attach(t, f"{side}UpLeg")
        ch.ik(f"{side}ForeArm", t, chain=2)
        fingers(ch, side, [(1, 35, 20)])


@shot
def sh15():
    """So you hike all day to the top of a mountain, - the top of the trail, a sea of blue peaks behind: you two drag
    yourselves onto the summit, bent double, hands on knees, gasping and dripping sweat."""
    n = frames_of("sh15")
    vc.summit()
    y = you((-0.3, -1.9, vc.summit_z(-0.3, -1.9)), rot_z=172.0)
    g = gf((0.25, -2.05, vc.summit_z(0.25, -2.05)), rot_z=192.0)
    for ch in (y, g):
        pose(ch, BENT); floor_feet(ch, z=ch.rig.location.z); hands_on_knees(ch)
    face(y, 1, EXHAUSTED); face(g, 1, dict(EXHAUSTED, browInnerUp=0.9))
    sweat(y, 4, n, side=1); sweat(g, 8, n, side=-1)
    _update()
    mid = (y.world("Head") + g.world("Head")) * 0.5
    c0 = mid + Vector((1.55, 2.2, 0.1)); c1 = mid + Vector((1.3, 1.85, 0.05))
    tg = mid + Vector((0.0, 0.0, -0.3))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(tg), clip_end=20000)
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    face_light(cam, energy=8, size=1.2)
    return n


def tree_pose(d, top):
    """Yoga tree pose on a rock: standing on the left leg, the right sole on the inner left thigh (knee out), palms
    together over the head; eyes shut, a serene little smile."""
    pose(d, merge(STAND, {"rfemur": {"rx": -35, "rz": 55}, "rtibia": {"rx": 120}, "lowerneck": {"rx": 4}}))
    floor_feet(d, z=top.z)
    _update()
    R = right_of(d); F = fwd_of(d)
    knee_in = d.world("LeftLeg")
    ft = empty("tree_foot", knee_in + R * 0.07 + Vector((0, 0, 0.12)) + F * 0.02)
    pole = empty("tree_knee", d.world("RightUpLeg") + R * 0.7 + F * 0.15 + Vector((0, 0, -0.2)))
    c = d.ik("RightLeg", ft, chain=2, pole=pole); c.pole_angle = math.radians(-90)
    hd = d.world("Head")
    for side, s in (("Left", -1), ("Right", 1)):
        t = empty(f"tree_hand_{side}", hd + R * (s * 0.035) + Vector((0, 0, 0.36)) + F * 0.02)
        pole_h = empty(f"tree_elbow_{side}", d.world(f"{side}Arm") + R * (s * 0.5) + Vector((0, 0, 0.1)))
        ch = d.ik(f"{side}ForeArm", t, chain=2, pole=pole_h); ch.pole_angle = math.radians(-90)
        aim = empty(f"tree_aim_{side}", hd + Vector((0, 0, 0.7)) + F * 0.02)
        hc = d.rig.pose.bones[f"{side}Hand"].constraints.new("DAMPED_TRACK"); hc.target = aim; hc.track_axis = "TRACK_Y"
        fingers(d, side, [(1, 0, 0)])


@shot
def sh16():
    """except Dale is already up there doing yoga. - the reverse: you two straighten up, panting - and on the flat rock
    right in front of you Dale stands in a perfect tree pose in his thong, eyes closed, at peace; the camera drifts in."""
    n = frames_of("sh16")
    info = vc.summit()
    top = info["yoga_top"]
    y = you((-0.3, -1.9, vc.summit_z(-0.3, -1.9)), rot_z=172.0)
    g = gf((0.25, -2.05, vc.summit_z(0.25, -2.05)), rot_z=192.0)
    fu = 14
    for ch in (y, g):
        pose_seq(ch, [(1, BENT), (fu - 6, BENT), (fu + 4, STAND), (n, STAND)], n)
        plant_feet(ch, [1, fu - 6, fu + 4, n])
    face(y, 1, EXHAUSTED); face(y, fu + 4, dict(STUNNED, jawOpen=0.3)); face(g, 1, EXHAUSTED); face(g, fu + 2, STUNNED)
    d = dale_beach((top.x, top.y, top.z), rot_z=0.0, glasses=False)
    tree_pose(d, top)
    face(d, 1, ZEN)
    _update()
    look_keys(y, d, [(1, 0.0), (fu, 0.0), (fu + 6, 1.0)]); look_keys(g, d, [(1, 0.0), (fu - 2, 0.0), (fu + 4, 1.0)])
    dh = d.world("Head")
    c0 = Vector((-1.75, -3.85, 1.5)); c1 = Vector((-1.45, -3.25, 1.48))
    t0 = Vector((0.0, 0.0, 1.1)); t1 = Vector((top.x * 0.55, top.y * 0.55, dh.z - 0.6))
    cam = Cam(lens=27, loc=tuple(c0), target=tuple(t0), clip_end=20000)
    cam.key(1, loc=tuple(c0), target=tuple(t0)); cam.key(fu, loc=tuple(c0), target=tuple(t0))
    cam.key(n, loc=tuple(c1), target=tuple(t1))
    face_light(cam, energy=8, size=1.2)
    return n


# ============================================================================ the deserted island
KISS = {"mouthPucker": 0.85, "mouthFunnel": 0.2, "eyeBlinkLeft": 1.0, "eyeBlinkRight": 1.0, "browInnerUp": 0.2,
        "cheekSquintLeft": 0.3, "cheekSquintRight": 0.3}
LOUNGE = merge(STAND, {"root": {"rx": -35}, "lfemur": {"rx": -55, "rz": -12}, "rfemur": {"rx": -55, "rz": 12},
                       "ltibia": {"rx": 45}, "rtibia": {"rx": 45}, "lowerneck": {"rx": 10}, "upperneck": {"rx": 6}})
SHORE_SPOT = Vector((0.6, 9.0))                      # the selfie on the island's shore (the sea behind you, +Y)
PHOTO_SPOT = Vector((0.6, 9.4))                      # the perfect photo: you two here, the tripod in front (-Y)
TRIPOD = Vector((0.75, 7.4))
TRIPOD_H = 1.45
FLOAT_Y = 14.2                                       # Dale's flamingo drifts along here
PHOTO_MODE, PHOTO_CAM = [False], [None, 1]


def isle_z(x, y):
    return vc.island_z(math.hypot(x, y))


def flamingo_dale(p0, p1, n, bob=True, rot=90.0, right_hand="head"):
    """Dale lounging in the giant inflatable flamingo (its head leading, +X), hands behind his head, drifting from
    p0 to p1 (x, y) over the shot. Returns (flamingo root, Dale)."""
    fl = vc.flamingo("ep26_flamingo", (p0.x, p0.y, 0.06), rot_z=rot)
    d = dale_beach((p0.x, p0.y, 0.0), rot_z=rot, glasses=False)
    pose(d, LOUNGE)
    _update()
    want = Vector((p0.x, p0.y, 0.04)) + fwd_of(d) * 0.04                # (his seat in the ring's hole)
    d.rig.location += want - d.world("Hips")
    base_d, base_f = d.rig.location.copy(), fl.location.copy()
    delta = Vector((p1.x - p0.x, p1.y - p0.y, 0.0))
    for f in sorted(set(list(range(1, n + 1, 12)) + [n])):
        t = (f - 1) / max(1, n - 1)
        bz = Vector((0, 0, 0.025 * math.sin(f * 0.27) if bob else 0.0))
        d.rig.location = base_d + delta * t + bz; d.rig.keyframe_insert("location", frame=f)
        fl.location = base_f + delta * t + bz; fl.keyframe_insert("location", frame=f)
    _update()
    hd = d.world("Head"); R = right_of(d); F = fwd_of(d)
    for side, s in (("Left", -1), ("Right", 1)):                      # hands laced behind his head, elbows out
        if side == "Right" and right_hand == "ring":                  # (or the right arm along the ring)
            t = empty("lounge_ring", d.world("RightArm") + R * 0.32 - F * 0.12 + Vector((0, 0, -0.38)))
            d.attach(t, "Hips")
            c = d.ik("RightForeArm", t, chain=2)
            fingers(d, side, [(1, 25, 10)])
            continue
        t = empty(f"lounge_{side}", hd + R * (s * 0.09) - F * 0.1 + Vector((0, 0, 0.03)))
        d.attach(t, "Head")
        pole = empty(f"lounge_pole_{side}", d.world(f"{side}Arm") + R * (s * 0.5) + Vector((0, 0, 0.3)) + F * 0.05)
        d.attach(pole, "Spine1")
        c = d.ik(f"{side}ForeArm", t, chain=2, pole=pole); c.pole_angle = math.radians(-90)
        fingers(d, side, [(1, 40, 20)])
    return fl, d


@shot
def sh17():
    """So you fly her to a deserted island - over the glittering sea a little white seaplane drones toward a tiny
    island on the horizon; the camera rides along behind and above it."""
    n = frames_of("sh17")
    vc.island()
    plane_, prop = vc.seaplane("ep26_plane", (-3.0, -95.0, 14.0), rot_z=180.0)
    y0, y1 = -95.0, -47.0
    for f, yy, roll, dz in ((1, y0, -3.0, 0.0), (n // 2, (y0 + y1) / 2, 2.5, 0.3), (n, y1, -1.5, 0.05)):
        plane_.location = (-3.0, yy, 14.0 + dz); plane_.keyframe_insert("location", frame=f)
        plane_.rotation_euler = (math.radians(1.5), math.radians(roll), math.radians(180.0))
        plane_.keyframe_insert("rotation_euler", frame=f)
    for fc in plane_.animation_data.action.fcurves:
        if fc.data_path == "location" and fc.array_index == 1:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    cam = Cam(lens=35, loc=(0, 0, 0), target=(0, 0, 0), clip_end=60000)
    for f in (1, n):
        cam.key(f, loc=(-3.0 + 1.6, y0 + (y1 - y0) * (f - 1) / (n - 1) - 9.5, 18.2),
                target=(-3.0, y0 + (y1 - y0) * (f - 1) / (n - 1) + 14.0, 10.8), interp="LINEAR")
    return n


@shot
def sh18():
    """with no one for a thousand miles. - high over the tiny island: the seaplane moored in the shallows, you two
    small on the sand; the camera soars up and away until the island is a speck in an endless blue sea."""
    n = frames_of("sh18")
    vc.island()
    vc.seaplane("ep26_plane", (9.0, -11.5, 1.12), rot_z=140.0)
    y = you((0.4, -0.9, 0.0), rot_z=25.0); g = gf((0.85, -0.7, 0.0), rot_z=12.0)
    for ch in (y, g):
        pose(ch, STAND); floor_feet(ch, z=vc.ISLAND_TOP)
    wave_arms(y, n, every=5, amp=0.1, both=False, name="isw")
    cam = Cam(lens=30, loc=(4.0, -22.0, 26.0), target=(1.0, -1.5, 0.0), clip_end=60000)
    cam.key(1, loc=(4.0, -22.0, 26.0), target=(1.0, -1.5, 0.0))
    cam.key(n, loc=(60.0, -330.0, 380.0), target=(0.0, 0.0, 0.0))
    return n


@shot
def sh19():
    """Finally, just you and her. - under the palms on the little island, the selfie at last: she turns and kisses
    your cheek, you beam; the camera drifts in."""
    n = frames_of("sh19")
    vc.island()
    y, g, ph, pl, faces = couple_selfie((0.3, 0.2, vc.ISLAND_TOP), 0.0, name="is", high=0.1)
    fk = 14
    face(y, 1, CHEESE); face(y, fk + 4, dict(CHEESE, eyeSquintLeft=0.5, eyeSquintRight=0.5))
    face(g, 1, SWEET); face(g, fk - 3, SWEET)
    face(g, fk + 3, dict(SWEET, eyeBlinkLeft=0.92, eyeBlinkRight=0.92, mouthSmileLeft=0.95, mouthSmileRight=0.95))
    look_keys(y, ph, [(1, 1.0)])
    look_keys(g, ph, [(1, 1.0)])
    lean_in(g, y, fk - 4, fk + 3, deg=3.5)
    _update()
    mid = (y.world("Head") + g.world("Head")) * 0.5
    c0 = mid + Vector((0.95, -1.95, -0.12)); c1 = mid + Vector((0.8, -1.6, -0.1))
    tg = mid + Vector((0.02, 0, -0.18))
    cam = Cam(lens=35, loc=tuple(c0), target=tuple(tg), clip_end=60000)
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg + Vector((-0.07, 0, 0.03))))
    face_light(cam, energy=10, size=1.2)
    return n


def lean_in(g, y, f0, f1, deg=3.5):
    """She leans her whole body toward you (a small roll about her feet), from frame f0 to f1."""
    Ry = right_of(y)
    r0 = tuple(g.rig.rotation_euler)
    sgn = 1 if Ry.x < 0 else -1                                       # (rig at rot ~0: -Y roll moves the head to -X)
    for f, k in ((1, 0.0), (f0, 0.0), (f1, 1.0)):
        g.rig.rotation_euler = (r0[0], r0[1] - math.radians(deg) * k * sgn, r0[2])
        g.rig.keyframe_insert("rotation_euler", frame=f)


@shot
def sh20():
    """Except Dale comes floating by on a pink flamingo. - the phone's view on the island shore: you two beaming;
    behind you, out on the water, Dale drifts past lounging in a giant inflatable flamingo, hands behind his head."""
    n = frames_of("sh20")
    vc.island()
    sx, sy = SHORE_SPOT
    y, g, ph, pl, faces = couple_selfie((sx, sy, isle_z(sx, sy)), 0.0, pov=True, name="sp", high=0.5)
    face(y, 1, CHEESE); face(g, 1, SWEET)
    cam = pov_cam(pl, faces, lens=18)
    cam.cam.data.clip_end = 60000
    look_keys(y, cam_eye(cam), [(1, 1.0)]); look_keys(g, cam_eye(cam), [(1, 1.0)])
    fl, d = flamingo_dale(Vector((sx - 3.4, FLOAT_Y)), Vector((sx + 1.6, FLOAT_Y)), n)
    face(d, 1, SMUG); face(d, n // 2, dict(SMUG, mouthSmileLeft=1.0, mouthSmileRight=0.7))
    look_keys(d, cam_eye(cam), [(1, 0.9)])
    handheld(cam, n, amp=0.002, seed=20)
    ui_overlay(cam)
    face_light(cam, energy=8, size=0.8)
    return n


@shot
def sh21():
    """"Say cheese, daddy." - close on Dale lounging in his flamingo, hands behind his head: he purrs it straight at
    us, then a wink and a kissy face."""
    n = frames_of("sh21")
    vc.island()
    p = Vector((SHORE_SPOT.x + 1.4, FLOAT_Y))
    fl, d = flamingo_dale(p, p + Vector((0.2, 0)), n, rot=58.0, right_hand="ring")
    face(d, 1, SMUG)
    t_end = 47.45
    face(d, at("sh21", t_end), SMUG); face(d, at("sh21", t_end) + 4, KISSY)
    say(d, "sh21", 46.1, t_end, amp=0.9)
    _update()
    hd = d.world("Head")
    cp = hd + Vector((0.3, -2.0, -0.1)); tg = hd + Vector((0.06, 0, -0.2))
    cam = Cam(lens=52, loc=tuple(cp), target=tuple(tg), clip_end=60000)
    cam.key(1, loc=tuple(cp), target=tuple(tg)); cam.key(n, loc=tuple(cp + Vector((0.02, 0.22, 0.02))), target=tuple(tg))
    look_keys(d, cam_eye(cam), [(1, 1.0)])
    face_light(cam, energy=45, size=1.6)
    return n


def dart(name="dart"):
    """A little throwing dart (red flights), pointing along local +Y; origin at its middle."""
    red = nb._mat("dartred", lambda: mat_flat("ep26_dartred", (0.85, 0.08, 0.1), rough=0.4))
    steel = nb._mat("dartsteel", lambda: mat_flat("ep26_dartsteel", (0.75, 0.75, 0.78), metal=1.0, rough=0.25))
    root = empty(name)
    cylinder(f"{name}_shaft", 0.0045, 0.11, (0, 0, 0), steel, rot=(90, 0, 0), verts=10).parent = root
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.0035, radius2=0.0, depth=0.05, location=(0, 0.08, 0),
                                    rotation=(math.radians(-90), 0, 0))
    tip = bpy.context.object; tip.name = f"{name}_tip"; tip.data.materials.append(steel); tip.parent = root
    for k in range(3):
        a = math.radians(120 * k)
        fl = box(f"{name}_flight{k}", (0.002, 0.045, 0.028), (math.cos(a) * 0.012, -0.05, math.sin(a) * 0.012), red,
                 rot=(0, -math.degrees(a), 0))
        fl.parent = root
    return root


@shot
def sh22():
    """So you pop his flamingo, - over your shoulder on the shore: you fling a dart; it streaks out over the water -
    POP - the flamingo bursts in a puff of pink shreds and Dale drops into the sea with a big splash."""
    n = frames_of("sh22")
    vc.island()
    yx, yy = SHORE_SPOT.x + 0.3, 10.8
    y = you((yx, yy, isle_z(yx, yy)), rot_z=184.0)
    pose(y, STAND); floor_feet(y, z=isle_z(yx, yy))
    fp = Vector((SHORE_SPOT.x + 0.9, FLOAT_Y))
    fl, d = flamingo_dale(fp, fp + Vector((0.1, 0)), n, bob=False)
    f_rel, f_hit = 7, 12
    _update()
    sh_ = y.world("RightArm"); F = fwd_of(y); R = right_of(y)
    t = empty("throw", sh_ + R * 0.12 - F * 0.12 + Vector((0, 0, 0.22)))
    key_obj(t, 1, sh_ + R * 0.12 - F * 0.12 + Vector((0, 0, 0.22)))
    key_obj(t, f_rel - 3, sh_ + R * 0.14 - F * 0.16 + Vector((0, 0, 0.25)))
    key_obj(t, f_rel, sh_ + F * 0.5 + R * 0.06 + Vector((0, 0, 0.08)))
    key_obj(t, f_rel + 6, sh_ + F * 0.42 + R * 0.04 + Vector((0, 0, -0.3)))
    pole = empty("throw_pole", sh_ + R * 0.45 + Vector((0, 0, -0.35)))
    c = y.ik("RightForeArm", t, chain=2, pole=pole); c.pole_angle = math.radians(-90)
    fingers(y, "Right", [(1, 60, 30), (f_rel, 60, 30), (f_rel + 2, 10, 5)])
    face(y, 1, FIRM); face(y, f_hit + 2, dict(SMUG, mouthSmileLeft=0.6, mouthSmileRight=0.6))
    dt = dart("ep26_dart")
    dt.rotation_mode = "QUATERNION"; dt.scale = (1.3, 1.3, 1.3)
    hit = fl.matrix_world.translation + Vector((0, 0, 0.18))
    for f in range(1, f_rel + 1):                                     # in the hand (cocked up by the ear, tip
        _update(f)                                                    # forward), then off along a low arc
        p = y.world("RightHand", tail=True) + F * 0.05
        dt.location = p; dt.keyframe_insert("location", frame=f)
        aim = (hit - p).normalized()
        if f < f_rel - 1:
            aim = (aim + Vector((0, 0, 0.85))).normalized()
        dt.rotation_quaternion = aim.to_track_quat("Y", "Z"); dt.keyframe_insert("rotation_quaternion", frame=f)
    p_rel = dt.location.copy()
    arc = lambda u: p_rel.lerp(hit, u) + Vector((0, 0, 0.25 * 4 * u * (1 - u)))
    for f in range(f_rel + 1, f_hit + 1):
        u = (f - f_rel) / (f_hit - f_rel)
        dt.location = arc(u); dt.keyframe_insert("location", frame=f)
        tang = (arc(min(1.0, u + 0.05)) - arc(max(0.0, u - 0.05))).normalized()
        dt.rotation_quaternion = tang.to_track_quat("Y", "Z"); dt.keyframe_insert("rotation_quaternion", frame=f)
    dt.hide_render = False; dt.keyframe_insert("hide_render", frame=f_hit)
    dt.hide_render = True; dt.keyframe_insert("hide_render", frame=f_hit + 1)
    vc.pop(fl, f_hit, n)
    z0 = d.rig.location.z
    fz = next(c for c in d.rig.animation_data.action.fcurves if c.data_path == "location" and c.array_index == 2)
    while any(k.co.x > f_hit for k in fz.keyframe_points):    # (flamingo_dale's drift keys his height every 12
        fz.keyframe_points.remove(next(k for k in fz.keyframe_points if k.co.x > f_hit))   # frames: he'd bob back up)
    for f, dz in ((f_hit, 0.0), (f_hit + 3, 0.12), (f_hit + 9, -1.6)):
        d.rig.location.z = z0 + dz; d.rig.keyframe_insert("location", index=2, frame=f)
    d.rig.rotation_mode = "XYZ"
    for f, rx in ((f_hit, 0.0), (f_hit + 8, -35.0)):
        d.rig.rotation_euler = (math.radians(rx), 0, math.radians(90.0)); d.rig.keyframe_insert("rotation_euler", frame=f)
    face(d, 1, SMUG); face(d, f_hit, SHOCK)
    vc.splash("ep26_splash", (fp.x + 0.05, fp.y, 0.02), f_hit + 6, size=1.2, n=18)
    _update()
    hd = y.world("Head")
    cp = hd + R * 0.3 - F * 0.8 + Vector((0, 0, 0.08))
    tg = Vector((cp.x + (fp.y - cp.y) * math.tan(math.radians(-4)), fp.y, 0.7))
    cam = Cam(lens=28, loc=tuple(cp), target=tuple(tg), clip_end=60000)
    cam.key(1, loc=tuple(cp), target=tuple(tg)); cam.key(n, loc=tuple(cp + F * 0.12), target=tuple(tg))
    face_light(cam, energy=10, size=1.2)
    return n


def tripod_phone(screens=()):
    """The phone on its tripod in front of the photo spot (back camera toward you two, +Y; the screen toward -Y).
    screens = [(image, first frame, last frame)]: screen decals shown in turn. Returns (root, phone)."""
    gz = isle_z(TRIPOD.x, TRIPOD.y)
    root, ph, _ = vc.tripod("ep26_tripod", (TRIPOD.x, TRIPOD.y, gz), rot_z=180.0, height=TRIPOD_H)
    for k, (img, f0, f1) in enumerate(screens):
        if not os.path.exists(img):
            continue
        scr = decal(f"ep26_tscreen{k}", img, 0.068, (0, 0.0048 + 0.0002 * k, 0.0), rot=(90, 0, 180), emit=1.3, rough=0.15)
        scr.parent = ph
        for f, h in ((1, f0 > 1), (f0, False), (f1 + 1, True)):
            scr.hide_render = h; scr.keyframe_insert("hide_render", frame=max(1, f))
    return root, ph


def fingers2(ch, side, keys):
    """Keyed finger curl with the two finger bones apart: keys = [(frame, base_deg, tip_deg, thumb_deg)]."""
    names = (f"{side}FingerBase", f"{side}HandFinger1", f"{side[0]}Thumb")
    act = ch.rig.animation_data.action if ch.rig.animation_data else None
    if act:
        for fc in list(act.fcurves):
            if any(f'"{nm}"' in fc.data_path for nm in names):
                act.fcurves.remove(fc)
    for f, cb, ct, th in keys:
        for nm, v in zip(names, (cb, ct, th)):
            pb = ch.rig.pose.bones[nm]; pb.rotation_mode = "XYZ"; pb.rotation_euler = (math.radians(v), 0, 0)
            pb.keyframe_insert("rotation_euler", frame=max(1, f))


def best_pole(ch, side, c, pole, f=1, step=15):
    """Set the arm IK's pole angle so the elbow really points at the pole empty (this rig's arms differ: no one
    angle fits every arm and pose)."""
    best = None
    for a in range(-180, 180, step):
        c.pole_angle = math.radians(a); _update(f)
        d = (ch.world(f"{side}ForeArm") - pole.matrix_world.translation).length
        if best is None or d < best[0]:
            best = (d, a)
    c.pole_angle = math.radians(best[1])
    return best[1]


def clamp_reach(ch, side, tg, f, frac=0.97):
    """Keep an arm's IK target within reach (frac of the arm's length from the shoulder): a target out of reach
    makes the fitting loops below run away."""
    _update(f)
    pb = ch.rig.pose.bones
    L = pb[f"{side}Arm"].length + pb[f"{side}ForeArm"].length
    sh = ch.world(f"{side}Arm")
    d = tg.location - sh
    if d.length > L * frac:
        tg.location = sh + d.normalized() * L * frac
        return False
    return True


def touch(ch, tg, point, nrm, f, near=0.16, gap=0.002, its=4, side="Right"):
    """Slide the IK target tg so the hand's skin first meets the surface (normal nrm, out of it) right at point, at
    frame f: the skin vertex furthest into the surface (near the point) is brought onto it, gap in front."""
    import numpy as np
    meshes = [o for o in ch.rig.children_recursive if o.type == "MESH" and o.vertex_groups.get("RightFingerBase")]
    for _ in range(its):
        _update(f)
        dg = bpy.context.evaluated_depsgraph_get()
        best = None
        for o in meshes:
            oe = o.evaluated_get(dg); me = oe.to_mesh()
            co = np.empty(len(me.vertices) * 3, dtype=np.float32); me.vertices.foreach_get("co", co)
            oe.to_mesh_clear()
            m = np.array(o.matrix_world, dtype=np.float64)
            pts = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
            rel = pts - np.array(point)
            close = np.linalg.norm(rel, axis=1) < near
            if not close.any():
                continue
            depth = -(rel[close] @ np.array(nrm))                         # (into the surface: positive)
            k = int(np.argmax(depth))
            if best is None or depth[k] > best[0]:
                best = (float(depth[k]), Vector(pts[close][k]))
        if best is None:
            print("TOUCH: no skin near the point"); return
        v = best[1]
        tg.location = tg.location + (point + nrm * gap - v)
        if not clamp_reach(ch, side, tg, f):
            print("TOUCH: out of reach"); break
    print("TOUCH depth", round(best[0], 4), "at", tuple(round(c, 3) for c in best[1]))


@shot
def sh23():
    """set the timer, - close on the phone on its little tripod (its live view: the empty photo spot): your finger
    comes in from the right, taps the timer icon at the top of the screen, and the countdown starts."""
    n = frames_of("sh23")
    vc.island()
    ft = 9
    root, ph = tripod_phone([(dc("screen_live_empty.png"), 1, ft), (dc("screen_live_empty_3.png"), ft + 1, n)])
    _update()
    pm = ph.matrix_world
    tap = pm @ Vector((0.0, 0.006, 0.053))                            # (the timer icon, top middle of the screen)
    nrm = (pm.to_3x3() @ Vector((0, 1, 0))).normalized()              # (out of the screen, toward you)
    gz = isle_z(TRIPOD.x, TRIPOD.y)
    y = you((TRIPOD.x + 0.12, TRIPOD.y - 0.26, gz), rot_z=205.0)      # in front of the tripod, a step to its right
    pose(y, merge(STAND, {"lowerneck": {"rx": 12}}))
    floor_feet(y, z=gz)
    R = right_of(y); F = fwd_of(y)
    tg = empty("tap", tap + nrm * 0.12 + Vector((0.03, 0, -0.03)))
    pole = empty("tap_pole", y.world("RightArm") + R * 0.35 - F * 0.05 + Vector((0, 0, -0.5)))
    c = y.ik("RightForeArm", tg, chain=2, pole=pole)
    print("TAP pole angle", best_pole(y, "Right", c, pole, 1))
    fingers2(y, "Right", [(1, 0, 0, 0)])
    fdir = Vector((-0.45, 0.85, 0.12)).normalized()                   # fingers up and in to the icon, palm down
    hand_frame(y, "Right", ft, fdir, Vector((-0.85, -0.45, -0.4)), root, "tap_ori")   # (thumb on the left)
    fingers2(y, "Right", [(1, 10, 22, 40)])                           # fingers together, a little bent
    for _ in range(3):                                                # (first by the bones: fingertips near the icon)
        _update(ft)
        pb = y.rig.pose.bones["RightHandFinger1"]; mw = y.rig.matrix_world
        tip = mw @ pb.tail
        tg.location = tg.location + (tap + nrm * 0.01 - tip)
        clamp_reach(y, "Right", tg, ft)
    touch(y, tg, tap, nrm, ft)                                        # (then by the skin: the first finger on it)
    gp = tg.location.copy()
    key_obj(tg, 1, gp + Vector((0.12, 0, -0.1)) + nrm * 0.1); key_obj(tg, ft - 3, gp + nrm * 0.025)
    key_obj(tg, ft, gp); key_obj(tg, ft + 2, gp); key_obj(tg, ft + 5, gp + nrm * 0.035 + Vector((0.015, 0, -0.01)))
    key_obj(tg, n, gp + Vector((0.12, 0, -0.1)) + nrm * 0.12)
    sc_c = pm @ Vector((0.0, 0.005, 0.0))
    cp = sc_c + Vector((-0.24, 0, 0.05)) + nrm * 0.25; ct = sc_c + Vector((0.015, 0, 0.012))   # (finger side-on)
    cam = Cam(lens=40, loc=tuple(cp), target=tuple(ct), clip_end=60000)
    cam.key(1, loc=tuple(cp), target=tuple(ct)); cam.key(n, loc=tuple(cp - nrm * 0.03), target=tuple(ct))
    face_light(cam, energy=6, size=0.8)
    return n


def photo_pose(name="pp"):
    """You two at the photo spot facing the tripod (-Y): your left arm round her shoulders, your right hand on your
    hip; her head on your shoulder, her hands making a heart in front of her chest."""
    x, yv = PHOTO_SPOT
    z = isle_z(x, yv)
    R = Vector((-1, 0, 0)); F = Vector((0, -1, 0))
    yl = Vector((x, yv, z)); gl = yl - R * 0.42 + F * 0.03
    y = you(tuple(yl), rot_z=4.0)
    g = gf(tuple(gl), rot_z=-8.0)
    pose(y, SELFIE_Y); pose(g, SELFIE_G)
    floor_feet(y, z=z); floor_feet(g, z=gl.z)
    _update()
    hand_on(y, "Left", g, "LeftArm", off=Vector((-0.08, 0.03, 0.08)), name=f"{name}_hug")
    Fg = fwd_of(g); Rg = right_of(g)
    c = g.world("Head") + Fg * 0.26 + Vector((0, 0, -0.33))
    for side, s in (("Left", -1), ("Right", 1)):
        t = empty(f"{name}_heart_{side}", c + Rg * (s * 0.04))
        g.attach(t, "Spine1")
        pole = empty(f"{name}_heartpole_{side}", g.world(f"{side}Arm") + Rg * (s * 0.35) + Vector((0, 0, -0.4)))
        cc = g.ik(f"{side}ForeArm", t, chain=2, pole=pole); cc.pole_angle = math.radians(-90)
        fingers(g, side, [(1, 45, 25)])
    return y, g


@shot
def sh24():
    """and pose the perfect photo. - behind the phone on its tripod: you two strike the cutest pose, her head on your
    shoulder, her hands in a heart; the screen counts 3 - 2 - 1 - FLASH - while out in the sea behind her, Dale's
    head rises from the water, grinning."""
    n = frames_of("sh24")
    vc.island()
    f3, f2, f1, fsnap = 1, 16, 31, at("sh24", 52.05)
    fup = fsnap - 6                                                   # (Dale's head is up out of the water)
    root, ph = tripod_phone([(dc("screen_live_nd_3.png"), f3, f2 - 1), (dc("screen_live_nd_2.png"), f2, f1 - 1),
                             (dc("screen_live_nd_1.png"), f1, fup - 1), (dc("screen_live_1.png"), fup, fsnap - 1),
                             (dc("screen_white.png"), fsnap, fsnap + 1), (dc("screen_live.png"), fsnap + 2, n)])
    y, g = photo_pose()
    face(y, 1, CHEESE); face(g, 1, SWEET)
    look_keys(y, ph, [(1, 1.0)]); look_keys(g, ph, [(1, 1.0)])
    dx, dy = TRIPOD.x + 1.5, 13.0                                    # Dale: waist deep off her right shoulder
    d = dale_beach((dx, dy, 0.0), rot_z=-6.0, glasses=False)
    pose(d, merge(STAND, {"lowerneck": {"rx": -4}}))
    floor_feet(d, z=-0.98)
    sink(d, [(1, -1.0), (fsnap - 13, -1.0), (fsnap - 4, 0.0)])
    face(d, 1, GRIN_WIDE); face(d, fsnap - 6, CREEPY_SMILE)
    look_keys(d, ph, [(1, 1.0)])
    _update()
    lens_p = ph.matrix_world @ Vector((0.022, -0.012, 0.06))
    pc = Cam(lens=26, loc=tuple(lens_p), target=tuple(lens_p + Vector((0, 1.0, -0.13))), clip_end=60000)
    PHOTO_CAM[0], PHOTO_CAM[1] = pc.cam, fsnap
    fl_l = point("ep26_flash", tuple(lens_p + Vector((0, 0.05, 0))), energy=0.0, color=(1.0, 1.0, 1.0), radius=0.02)
    for f, e in ((1, 0.0), (fsnap - 1, 0.0), (fsnap, 600.0), (fsnap + 2, 0.0)):
        fl_l.data.energy = e; fl_l.data.keyframe_insert("energy", frame=f)
    mid = (y.world("Head") + g.world("Head")) * 0.5
    php = ph.matrix_world.translation
    cp = php + Vector((0.22, -0.72, 0.2))                             # (the phone at the left, Dale clear at the right)
    ct = Vector((cp.x + (mid.y - cp.y) * math.tan(math.radians(-3)), mid.y, mid.z - 0.35))
    cam = Cam(lens=28, loc=tuple(cp), target=tuple(ct), clip_end=60000)
    cam.key(1, loc=tuple(cp), target=tuple(ct)); cam.key(n, loc=tuple(cp + Vector((0.03, 0.12, 0))), target=tuple(ct))
    face_light(cam, energy=8, size=1.2)
    return n


@shot
def sh25():
    """Nothing can ruin it now, - over her shoulder: she holds up her phone and the photo fills the screen - the two
    of you, perfect (and, small in the sea behind her, Dale's grinning head)."""
    n = frames_of("sh25")
    vc.island()
    gx, gy = SHORE_SPOT.x + 0.3, 6.4
    g = gf((gx, gy, isle_z(gx, gy)), rot_z=180.0)
    pose(g, merge(STAND, {"lowerneck": {"rx": 22}, "upperneck": {"rx": 8}}))
    floor_feet(g, z=isle_z(gx, gy))
    y = you((gx - 0.38, gy - 0.12, isle_z(gx, gy)), rot_z=196.0)
    pose(y, merge(STAND, {"lowerneck": {"rx": 20, "rz": 8}, "upperneck": {"rx": 6}}))
    floor_feet(y, z=isle_z(gx - 0.38, gy - 0.12))
    _update()
    ph, scr = phone("ep26_herphone", screen_img=dc("screen_photo.png") if os.path.exists(dc("screen_photo.png")) else None, glow=0.95)
    e = eye(g); F = fwd_of(g)
    pp = e + F * 0.36 + Vector((0, 0, -0.3))
    key_phone(ph, 1, pp, e + Vector((0, 0, 0.05)))
    key_phone(ph, n, pp + Vector((0, 0, 0.02)), e + Vector((0, 0, 0.05)))
    selfie_grip(g, ph, side="Right")
    face(g, 1, SWEET); face(y, 1, CHEESE)
    look_keys(g, ph, [(1, 1.0)]); look_keys(y, ph, [(1, 1.0)])
    cp = e + F * -0.12 + right_of(g) * 0.17 + Vector((0, 0, 0.12)); ct = pp
    cam = Cam(lens=70, loc=tuple(cp), target=tuple(ct), clip_end=60000)
    cam.key(1, loc=tuple(cp), target=tuple(ct)); cam.key(n, loc=tuple(cp + F * 0.06), target=tuple(ct))
    face_light(cam, energy=5, size=0.8)
    return n


TWO_D = {}


def screen2d(name, seq, zoom=((1, 1.0),), pan=((1, 0.5, 0.5),)):
    """A flat phone-screen shot: its frames are the screen images themselves (seq = [(first frame, image)]), with a
    slow zoom/pan (render_shot.py hands it to screen_fx.py; nothing is rendered)."""
    TWO_D[name] = {"seq": [[f, p] for f, p in seq], "zoom": [list(z) for z in zoom], "pan": [list(p) for p in pan]}
    Cam(lens=35, loc=(0, -5, 1.6), target=(0, 0, 1.6))


@shot
def sh26():
    """except she posts it and crops you out. - her screen, the crop tool: the frame's left edge slides across until
    you're gone; Done."""
    n = frames_of("sh26")
    s0, s1 = 14, 46                                                   # the slide
    seq = [(1, dc("crop_00.png"))] + [(s0 + round((s1 - s0) * k / 12), dc(f"crop_{k:02d}.png")) for k in range(1, 13)]
    screen2d("sh26", seq, zoom=((1, 1.0), (n, 1.04)))
    return n


@shot
def sh27():
    """Me and my bestie, Dale. - the post: her and Dale's grinning head, "Me and my bestie, Dale", hearts."""
    n = frames_of("sh27")
    screen2d("sh27", [(1, dc("post.png"))], zoom=((1, 1.0), (n, 1.07)), pan=((1, 0.5, 0.45), (n, 0.5, 0.42)))
    return n
