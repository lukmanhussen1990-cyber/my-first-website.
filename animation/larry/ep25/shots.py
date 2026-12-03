"""Shot definitions for Episode 25 "Mission Complete" (part 1): your girlfriend is missing, and Dale can't stop
smiling. You kick down his door: he's on the couch, knitting a sweater with two neck holes. You drop to your knees
and beg; "Anything?" asks Dale. "Except spooning." "Then I didn't do anything." Her phone rings - inside his couch.
"That's my phone." Her face is on the screen. "We look alike." And he's wearing her high heels: "I'm a size six
now." Then you see his notebook: her schedule, her address, a drawing of you and Dale spooning... and the last page
says MISSION COMPLETE. "That's my grocery list." So... did Dale do it? Comment YES or NO - part 2 is up to you.
The new look (episode 23): you_ref and dale_ref; the girlfriend is the existing `wife` character, seen only in photos
(rendered for the decals). Dale's living room is world/living.py dale_room(); the street is world/neighborhood.py.
Same pipeline as before (imports episode 24 -> 23 -> ...). Props are animated in world space and the hands reach
for grip points on them (IK)."""
import bpy, bmesh, json, math, os, random, re, sys, importlib.util
from mathutils import Vector, Euler, Matrix
import numpy as np
import lib, mocap
from lib import (empty, mat_flat, mat_tex, mat_image, box, plane, decal, cylinder, model, world_color,
                 sun, area, point, Cam, key_loc, key_rot, key_scale)
import cuts
from cuts import CUTS

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "world"))
import neighborhood as nb  # noqa: E402
import rooms, cast, living  # noqa: E402


def _load(modname, folder):
    spec = importlib.util.spec_from_file_location(modname, os.path.join(_HERE, "..", folder, "shots.py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[modname] = m
    spec.loader.exec_module(m)
    return m


ep24 = _load("ep24shots", "ep24")         # newest episode (its chain: 23, 22, ... 1)
ep23, ep17, ep15, ep13, ep12, ep9, ep6, ep4, ep2, ep1 = (ep24.ep23, ep24.ep17, ep24.ep15, ep24.ep13, ep24.ep12,
                                                          ep24.ep9, ep24.ep6, ep24.ep4, ep24.ep2, ep24.ep1)
from ep2shots import (SMILE, SMUG, CREEPY, CREEPY_ENJOY, UNEASY, DETERMINED, SHOCK, DEADPAN, SERENE, TADA, face,
                      blink, look_at, hand_ik, src, pose, settle, on_bone)  # noqa: E402
STERN, RAGE = ep1.STERN, ep1.RAGE
GRIN, SAD, SCREAM, GROSSED = ep24.GRIN, ep24.SAD, ep24.SCREAM, ep24.GROSSED
BEAM, WINK, WIDE = ep24.BEAM, ep24.WINK, ep24.WIDE
CRUSHED, RELIEF = ep24.CRUSHED, ep24.RELIEF
PUPPY, PUZZLED, DEVIL, CRY, SHOUT = ep24.PUPPY, ep24.PUZZLED, ep24.DEVIL, ep24.CRY, ep24.SHOUT
LOVE = ep23.LOVE
face_light, look_keys, glue, hold, head, idle = ep24.face_light, ep24.look_keys, ep24.glue, ep24.hold, ep24.head, ep24.idle
pose_seq = ep24.pose_seq
_update, merge, seat_on, fwd_of, right_of = ep24._update, ep24.merge, ep24.seat_on, ep24.fwd_of, ep24.right_of
grip, grip_at, fingers, eye, head_follower = ep24.grip, ep24.grip_at, ep24.fingers, ep24.eye, ep24.head_follower
tears, key_obj, floor_feet, cam_eye, cut_cam = ep24.tears, ep24.key_obj, ep24.floor_feet, ep24.cam_eye, ep24.cut_cam
plant_feet, arms_crossed, sparkle, _rest_co = ep24.plant_feet, ep24.arms_crossed, ep24.sparkle, ep24._rest_co
lap_hands = ep24.lap_hands


FOLD = dict(elbow=(0.2, 0.9), rise=(0.25, -0.05), depth=0.12, top=0.05, curl=((50, 30), (30, 20)),
            palm="TRACK_Z")
# Folded arms. elbow = (out, forward) per unit down: where each upper arm points from its shoulder (elbows at the
# sides, a little forward); rise = each forearm's slope from the elbow across to the wrist (left on top, rising;
# right below); depth = forearm thickness (in shoulder widths) the wrist keeps off the measured front of the chest
# or clothes (top: the left forearm that much further out, over the right); curl = finger curl and thumb (degrees);
# palm = the hand bone axis turned to face back toward the body (the side the fingers curl to).


def arms_crossed(ch, f0=1, name=None):
    """Arms folded across the chest in front of the clothes, built from the elbows: each upper arm hangs to an elbow
    at the side, each forearm goes across from it (swinging forward just enough to clear the measured chest or
    belly), the left forearm over the right; pole targets hold the elbows there (the pole angle picked by trying)
    and each hand points round the other upper arm (damped track: the left hand over it, the right tucked under).
    The targets ride on the chest bone, so the fold leans with the body. (ep24's fixed wrist offsets put the
    forearms inside a bulky jacket and the elbows in front of the belly: it read as reaching out.)"""
    _update()
    F = fwd_of(ch); Rt = right_of(ch); up = Vector((0, 0, 1)); sp = ch.world("Spine1")
    sw = (ch.world("LeftArm") - ch.world("RightArm")).length              # shoulder width scales the fold
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and (o.parent == ch.rig or any(
        m.type == "ARMATURE" and m.object == ch.rig for m in o.modifiers))]
    own = {o.name for o in meshes}
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()

    def front(p):
        """How far in front of p (along F) the chest - or the clothes over it - ends."""
        a = p + F * 0.8; d = -F; left = 1.6
        while left > 0:
            hit, loc, nrm, fi, ob, m2 = sc.ray_cast(dg, a, d, distance=left)
            if not hit:
                return 0.15
            if ob.name in own:
                return (loc - p).dot(F)
            step = (loc - a).length + 1e-4; a = loc + d * 1e-4; left -= step
        return 0.15
    fd = FOLD; nm = name or "fold_" + ch.name
    tmp = []                                                               # (arms out of the way while measuring)
    for side, sg in (("Left", 1), ("Right", -1)):
        e = empty(f"{nm}_tmp_{side}", ch.world(f"{side}Arm") - Rt * (sg * 0.8) + up * 0.1)
        tmp.append((side, e, ch.ik(f"{side}ForeArm", e, chain=2)))
    _update(); dg = bpy.context.evaluated_depsgraph_get()
    arm = {}
    for k, (side, sg) in enumerate((("Left", 1), ("Right", -1))):
        S = ch.world(f"{side}Arm"); E0 = ch.world(f"{side}ForeArm"); W0 = ch.world(f"{side}ForeArm", tail=True)
        L1, L2 = (E0 - S).length, (W0 - E0).length
        outv = -Rt * sg                                                    # (out to its own side)
        E = S + (outv * fd["elbow"][0] + F * fd["elbow"][1] - up).normalized() * L1
        clear = sw * (fd["depth"] + (fd["top"] if k == 0 else 0.0))
        for i in range(16):                                                # (swing forward until it clears)
            W = E + (-outv + F * (0.1 * i) + up * fd["rise"][k]).normalized() * L2
            if (W - sp).dot(F) >= front(W - F * (W - sp).dot(F)) + clear:
                break
        arm[side] = (k, sg, S, E, W)
    for side, e, c in tmp:
        ch.rig.pose.bones[f"{side}ForeArm"].constraints.remove(c); bpy.data.objects.remove(e)
    _update()
    for side, (k, sg, S, E, W) in arm.items():
        mid = (S + W) * 0.5
        pole = empty(f"{nm}_{side}_pole", E + (E - mid).normalized() * sw)
        t = empty(f"{nm}_{side}", W)
        oS, oE = arm["Right" if side == "Left" else "Left"][2:4]
        if k == 0:                                                         # (over the front of the other upper arm)
            ap = oE + (oS - oE) * 0.35 + F * (0.08 * sw)
        else:                                                              # (tucked in under it, against the chest)
            ap = oE + (oS - oE) * 0.35 - F * (0.06 * sw) + Rt * (sg * 0.03)
        aim = empty(f"{nm}_{side}_aim", ap)
        for o in (pole, t, aim):
            ch.attach(o, "Spine1")                                         # (rides on the chest)
        c = ch.ik(f"{side}ForeArm", t, chain=2, pole=pole)
        def miss(ang):
            c.pole_angle = math.radians(ang); _update()
            return (ch.world(f"{side}ForeArm") - E).length
        best = min(range(-180, 180, 15), key=miss)                         # (whichever puts the elbow where planned)
        for step in (7.5, 3.75):
            best = min((best - step, best, best + step), key=miss)
        c.pole_angle = math.radians(best)
        hc = ch.rig.pose.bones[f"{side}Hand"].constraints.new("DAMPED_TRACK")
        hc.target = aim; hc.track_axis = "TRACK_Y"
        if fd["palm"]:                                                     # (palm back toward the body)
            pt = empty(f"{nm}_{side}_palm", W - F * (0.5 * sw))
            ch.attach(pt, "Spine1")
            lc = ch.rig.pose.bones[f"{side}Hand"].constraints.new("LOCKED_TRACK")
            lc.target = pt; lc.lock_axis = "LOCK_Y"; lc.track_axis = fd["palm"]
        fingers(ch, side, [(1, *fd["curl"][k])])
    _update()


def cut_cam(cam, f, loc, target, lens=None):
    """A hard cut inside a shot: the camera jumps at frame f. Only the last key before f holds (CONSTANT), so a move
    keyed before the cut still plays (ep24's version froze every earlier key: a push-in became a 1-frame jump)."""
    def hold_last(fcurves, path):
        for fc in [c for c in fcurves if c.data_path == path]:           # (object and data can share one action)
            before = [kp for kp in fc.keyframe_points if kp.co.x < f]
            if before:
                max(before, key=lambda kp: kp.co.x).interpolation = "CONSTANT"
    for ob, val in ((cam.cam, Vector(loc)), (cam.tgt, Vector(target))):
        ob.location = val; ob.keyframe_insert("location", frame=f)
        hold_last(ob.animation_data.action.fcurves, "location")
    if lens:
        ad = cam.cam.data.animation_data
        if not (ad and ad.action and any(kp.co.x < f for fc in ad.action.fcurves if fc.data_path == "lens"
                                         for kp in fc.keyframe_points)):
            cam.cam.data.keyframe_insert("lens", frame=max(1, f - 1))          # (the lens before the cut)
        cam.cam.data.lens = lens; cam.cam.data.keyframe_insert("lens", frame=f)
        hold_last(cam.cam.data.animation_data.action.fcurves, "lens")
hearts = ep23.hearts
LEVEL, SIT, STAND = ep24.LEVEL, ep24.SIT, ep24.STAND
D25 = os.path.join(lib.SCRATCH, "ep25", "decals")

SHOTS = {}


def shot(fn):
    """Register a shot (the voiceover came first: every shot is keyed to and rendered at its real length); every
    character in it breathes (breathe())."""
    def run():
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


CALM, UPSET = (3.6, 0.5), (2.2, 0.8)                 # a breath: (period in seconds, chest pitch in degrees)
BREATH = {"you_ref": {"sh01": UPSET, "sh03": UPSET, "sh05": UPSET, "sh06": UPSET, "sh17": UPSET, "sh21": UPSET},
          "dale_ref": {"sh10": UPSET, "sh12": UPSET, "sh15": UPSET, "sh24": UPSET}}


NO_BLINK = {("sh02", "dale_ref"), ("sh25", "dale_ref")}   # the unblinking grin and the creepy stare into the lens


def auto_blink(rig, n, seed=""):
    """Natural blinks every 2.6-3.8 s where the face has none of its own: not within 10 frames of a keyed expression
    or blink, not while the eyes are wide (shock, a stare), squinting (a grin) or already half shut (a pout, tears);
    the lids close from and reopen to whatever the expression has. Returns the blink frames."""
    import zlib
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys
              and "eyeBlinkLeft" in o.data.shape_keys.key_blocks
              and (o.parent == rig or any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers))]
    if not meshes:
        return []
    body = max(meshes, key=lambda o: len(o.data.vertices))
    ad = body.data.shape_keys.animation_data
    fc = {}
    for c in (ad.action.fcurves if ad and ad.action else []):
        m = re.match(r'key_blocks\["(\w+)"\]\.value', c.data_path)
        if m:
            fc[m.group(1)] = c
    val = lambda k, f: fc[k].evaluate(f) if k in fc else 0.0
    own = sorted({int(round(k.co[0])) for k in fc["eyeBlinkLeft"].keyframe_points}) if "eyeBlinkLeft" in fc else []
    rnd = random.Random(zlib.crc32(seed.encode()))
    out, f = [], rnd.randint(16, 44)
    while f < n - 6:
        if (all(abs(f - k) > 10 for k in own) and max(val("eyeWideLeft", f), val("eyeSquintLeft", f)) < 0.45
                and val("eyeBlinkLeft", f) < 0.25):
            b0, b1 = val("eyeBlinkLeft", f - 2), val("eyeBlinkLeft", f + 3)
            _dip_wide(meshes, f)
            for o in meshes:
                kbs = o.data.shape_keys.key_blocks
                for k in ("eyeBlinkLeft", "eyeBlinkRight"):
                    if k in kbs:
                        for ff, v in ((f - 2, b0), (f, 1.0), (f + 3, b1)):
                            kbs[k].value = v; kbs[k].keyframe_insert("value", frame=ff)
            out.append(f)
            f += rnd.randint(62, 92)
        else:
            f += 5
    if os.environ.get("BLINK_LOG"):
        print(f"BLINKS {seed}: {out} (own keys {own})")
    return out


def breathe(rig, n, period, deg, seed=""):
    """Life in the held poses: the chest rises and falls - the thorax and upper back pitch a degree or so in their
    own space on top of whatever the pose does (Copy Rotation, after the original, from a keyed empty). Arms on IK
    keep their hands where they are; the head, tears and sweat ride along. The phase comes from the name, so a shot
    resumed in a new process breathes the same."""
    import zlib
    e = bpy.data.objects.new(f"breath_{rig.name}", None); lib.scene().collection.objects.link(e)
    e.rotation_mode = "XYZ"
    ph = (zlib.crc32(seed.encode()) % 1000) / 1000.0
    for f in range(1, n + 3, 2):
        e.rotation_euler = (math.radians(deg) * math.sin(2 * math.pi * ((f - 1) / (24.0 * period) + ph)), 0.0, 0.0)
        e.keyframe_insert("rotation_euler", index=0, frame=f)
    for bn, k, inv in (("Spine1", 1.0, False), ("Spine", 0.6, False), ("Neck", 1.0, True), ("Neck1", 0.6, True)):
        pb = rig.pose.bones.get(bn)                              # (the neck takes the pitch back out: the face stays
        if pb is None:                                           # steady while the chest and shoulders heave)
            continue
        c = pb.constraints.new("COPY_ROTATION"); c.name = "breathe"; c.invert_x = inv
        c.target = e; c.mix_mode = "AFTER"; c.target_space = "WORLD"; c.owner_space = "LOCAL"; c.influence = k
        # (WORLD for the target: a parentless object's LOCAL space has its own rotation taken out - identity)
        pb.constraints.move(len(pb.constraints) - 1, 0)          # first: before any IK or look-at on the bone
    return e


def _sk_curves(meshes):
    """{shape key name: fcurve} of the biggest of these meshes (the body), for reading keyed expression values."""
    meshes = [o for o in meshes if o.type == "MESH" and o.data.shape_keys and "eyeBlinkLeft" in o.data.shape_keys.key_blocks]
    if not meshes:
        return {}
    ad = max(meshes, key=lambda o: len(o.data.vertices)).data.shape_keys.animation_data
    out = {}
    for c in (ad.action.fcurves if ad and ad.action else []):
        m = re.match(r'key_blocks\["(\w+)"\]\.value', c.data_path)
        if m:
            out[m.group(1)] = c
    return out


def _dip_wide(meshes, f):
    """For a blink at frame f: wide-open eyes (eyeWide keyed) dip to 0 so the lids really shut."""
    fc = _sk_curves(meshes)
    if "eyeWideLeft" not in fc:
        return
    w0, w1 = fc["eyeWideLeft"].evaluate(f - 2), fc["eyeWideLeft"].evaluate(f + 3)
    if max(w0, w1) < 0.08:
        return
    for o in meshes:
        kbs = o.data.shape_keys.key_blocks if o.type == "MESH" and o.data.shape_keys else {}
        for k in ("eyeWideLeft", "eyeWideRight"):
            if k in kbs:
                for ff, v in ((f - 2, w0), (f, 0.0), (f + 3, w1)):
                    kbs[k].value = v; kbs[k].keyframe_insert("value", frame=ff)


_blink_ep2 = blink


def blink(ch, frames, base=0.0):
    """ep2's blink, with wide eyes dipping for it (_dip_wide)."""
    for f in frames:
        _dip_wide(ch.meshes, f)
    _blink_ep2(ch, frames, base)


def frames_of(name):
    return cuts.frames_of(name)


def at(name, t):
    """The shot frame at which voiceover time t (seconds) falls."""
    return cuts.t_of(name, t)


def dc(name):
    return os.path.join(D25, name)


_WORDS = []


def vo_words():
    if not _WORDS:
        _WORDS.extend(json.load(open(os.path.join(lib.SCRATCH, "ep25", "words.json"))))
    return _WORDS


def say(ch, sh, t0, t1, amp=1.0, rest=0.03):
    """Mouth the words the voiceover speaks between t0 and t1 (the narrator reads the characters' lines; the speaker's
    mouth moves with them): one open per vowel group, 'o'/'u' rounded. Call after face(): these keys win."""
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


def hide_keys(obj, keys):
    """Key hide_render on an object and everything under it: keys = [(frame, hidden)]."""
    stack = [obj]
    while stack:
        o = stack.pop()
        for f, hdn in keys:
            o.hide_render = hdn; o.keyframe_insert("hide_render", frame=max(1, f))
        stack.extend(o.children)


# ============================================================================ faces
GRIN_WIDE = dict(BEAM, mouthSmileLeft=1.0, mouthSmileRight=1.0, mouthUpperUpLeft=0.55, mouthUpperUpRight=0.55,
                 mouthLowerDownLeft=0.45, mouthLowerDownRight=0.45, eyeWideLeft=0.45, eyeWideRight=0.45,
                 cheekSquintLeft=0.4, cheekSquintRight=0.4, browInnerUp=0.25, jawOpen=0.04)
INNOCENT = {"mouthSmileLeft": 0.35, "mouthSmileRight": 0.35, "browInnerUp": 0.8, "eyeWideLeft": 0.3, "eyeWideRight": 0.3,
            "mouthPucker": 0.2}
EAGER = {"mouthSmileLeft": 0.85, "mouthSmileRight": 0.85, "browOuterUpLeft": 1.0, "browOuterUpRight": 1.0,
         "browInnerUp": 0.6, "eyeWideLeft": 0.7, "eyeWideRight": 0.7, "jawOpen": 0.12}
POUT = {"mouthPucker": 0.75, "mouthFrownLeft": 0.5, "mouthFrownRight": 0.5, "eyeBlinkLeft": 0.85, "eyeBlinkRight": 0.85,
        "browDownLeft": 0.3, "browDownRight": 0.3, "mouthShrugUpper": 0.4}
NERVOUS = {"mouthSmileLeft": 0.75, "mouthSmileRight": 0.75, "mouthStretchLeft": 0.5, "mouthStretchRight": 0.5,
           "eyeWideLeft": 0.8, "eyeWideRight": 0.8, "browInnerUp": 0.9, "jawOpen": 0.05}
PROUD = dict(SMUG, mouthSmileLeft=0.8, mouthSmileRight=0.8, eyeBlinkLeft=0.5, eyeBlinkRight=0.5, browOuterUpLeft=0.6,
             browOuterUpRight=0.6)
BEG = dict(CRY, browInnerUp=1.0, eyeBlinkLeft=0.35, eyeBlinkRight=0.35, jawOpen=0.3, mouthFrownLeft=0.7, mouthFrownRight=0.7)
FIRM = dict(STERN, browDownLeft=0.85, browDownRight=0.85, mouthPressLeft=0.7, mouthPressRight=0.7, mouthFrownLeft=0.3,
            mouthFrownRight=0.3)
STUNNED = dict(SHOCK, jawOpen=0.35, eyeWideLeft=1.0, eyeWideRight=1.0, browInnerUp=0.9)
CREEPY_SMILE = dict(CREEPY, mouthSmileLeft=1.0, mouthSmileRight=1.0, mouthUpperUpLeft=0.7, mouthUpperUpRight=0.7,
                    mouthLowerDownLeft=0.55, mouthLowerDownRight=0.55, mouthStretchLeft=0.35, mouthStretchRight=0.35,
                    cheekSquintLeft=0.8, cheekSquintRight=0.8, eyeSquintLeft=0.45, eyeSquintRight=0.45,
                    eyeWideLeft=0.0, eyeWideRight=0.0, browDownLeft=0.2, browDownRight=0.2, jawOpen=0.06)
# (a huge toothy grin, cheeks pushed up into the eyes: the "can't stop smiling")


# ============================================================================ cast
def you(loc=(0, 0, 0), rot_z=0.0):
    """The main guy (white tee, jeans, sneakers)."""
    return cast.you(loc, rot_z=rot_z)


def dale(loc=(0, 0, 0), rot_z=0.0, in_heels=True):
    """Dale (dark jacket, jeans) - indoors he's wearing her pink high heels (heels() builds them on his feet)."""
    ch = cast.dale(loc, rot_z=rot_z)
    if in_heels:
        heels(ch)
    return ch


# ============================================================================ posing
KNEEL = merge(LEVEL, {"lfemur": {"rx": -4, "ry": 20, "rz": -12}, "rfemur": {"rx": -4, "ry": -12, "rz": 12},
                      "ltibia": {"rx": 96}, "rtibia": {"rx": 96}, "lfoot": {"rx": 80}, "rfoot": {"rx": 80}})
# (upright on both knees, knees a hand apart, shins straight back, the tops of the feet flat on the floor; the base
# frame's thighs are twisted differently left and right, hence the uneven ry - measured with a pose probe)
SIT_HEELS = merge(SIT, {"lfemur": {"rx": -104, "ry": -15, "rz": -16}, "rfemur": {"rx": -104, "ry": 15, "rz": 6},
                        "ltibia": {"rx": 80}, "rtibia": {"rx": 80}, "lfoot": {"rx": 55}, "rfoot": {"rx": 55},
                        "ltoes": {"rx": -30}, "rtoes": {"rx": -30}})
# (on the couch in heels: knees up and together, shins slanted forward, feet pointed - the ball of each foot on the
# floor 3 cm, the ankle 14 cm up - so the stilettos have room under the heels; +foot rx points the toes down)
SIT_D = merge(SIT_HEELS, {"lowerback": {"rx": -8}, "lowerneck": {"rx": 20}, "upperneck": {"rx": 16}})


def plant_low(ch, frames, floor=0.0):
    """Key the rig's height so the knees (joint 5 cm up), the ankles (5 cm) and the toes (2.5 cm) clear the floor,
    the lowest of them touching it (kneeling)."""
    sc = bpy.context.scene
    zs = []
    for f in frames:
        sc.frame_set(f); bpy.context.view_layer.update()
        need = max([floor + 0.05 - ch.world(b).z for b in ("LeftLeg", "RightLeg", "LeftFoot", "RightFoot")] +
                   [floor + 0.025 - ch.world(b, tail=True).z for b in ("LeftToeBase", "RightToeBase")])
        zs.append((f, ch.rig.location.z + need))
    for f, z in zs:
        ch.rig.location.z = z; ch.rig.keyframe_insert("location", index=2, frame=f)
    sc.frame_set(1)


def dale_on_couch(over=None, seq=None, n=None, in_heels=True):
    """Dale sitting on the right-hand seat of his green couch, facing the front door (-Y)."""
    d = dale(in_heels=in_heels)
    seat_on(d, (living.DALE_SEAT.x, living.DALE_SEAT.y), living.SEAT_Z, rot_z=0.0, over=over or SIT_D, seq=seq, n=n)
    return d


YOU_KNEEL = Vector((living.DALE_SEAT.x - 0.02, living.DALE_SEAT.y - 1.02, 0.0))   # kneeling in front of Dale


def you_kneeling(seq=None, n=None, rot_z=180.0, at_=None):
    """You on your knees in front of Dale's couch, facing him (+Y)."""
    y = you(tuple(at_ or YOU_KNEEL), rot_z=rot_z)
    if seq:
        pose_seq(y, seq, n)
    else:
        pose(y, KNEEL)
    plant_low(y, [1] + ([f for f, _ in seq] if seq else []))
    return y


def bone_follower(ch, bone, name, off_world=(0, 0, 0)):
    """An empty that rides with a bone at a world offset from it taken at frame 1."""
    _update()
    e = empty(name, ch.world(bone) + Vector(off_world))
    c = e.constraints.new("CHILD_OF"); c.target = ch.rig; c.subtarget = bone
    _update()
    c.inverse_matrix = (ch.rig.matrix_world @ ch.rig.pose.bones[bone].matrix).inverted()
    return e


def baked_ik(ch, side, srcs, n, name, chain=2):
    """ONE IK target for an arm, keyed every frame at the weighted blend of several source empties: several IK
    constraints on one arm share a solver tree, and there a low or far target can stall 10 cm short.
    srcs = [(empty, [(frame, weight), ...])] - linear between keys, held outside them, normalised per frame."""
    def wt(keys, f):
        if f <= keys[0][0]:
            return keys[0][1]
        for (f0, w0), (f1, w1) in zip(keys, keys[1:]):
            if f <= f1:
                return w0 + (w1 - w0) * (f - f0) / max(1, f1 - f0)
        return keys[-1][1]
    sc = bpy.context.scene
    pts = []
    for f in range(1, n + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        ws = [wt(k, f) for _, k in srcs]
        tot = sum(ws) or 1.0
        p = Vector()
        for (e, _), w in zip(srcs, ws):
            p = p + e.matrix_world.translation * (w / tot)
        pts.append(p)
    sc.frame_set(1)
    t = empty(name, tuple(pts[0]))
    for f, p in enumerate(pts, 1):
        t.location = p; t.keyframe_insert("location", frame=f)
    return t, ch.ik(f"{side}ForeArm", t, chain=chain)


def thigh_hands(ch, sides=("Left", "Right"), along=0.48, up=0.1):
    """Hands resting on the thighs, a little past half way to the knee (sitting knees-up in the heels pose the
    knees are out of reach: ep24's lap_hands fell 7-10 cm short)."""
    _update()
    Rt = right_of(ch)
    for side in sides:
        h = ch.world(f"{side}UpLeg"); k = ch.world(f"{side}Leg")
        out = Rt * (0.03 if side == "Right" else -0.03)
        fol = bone_follower(ch, f"{side}UpLeg", f"thighfol_{ch.name}_{side}")     # the hand rides the thigh
        grip(ch, side, h + (k - h) * along + out + Vector((0, 0, up)), parent=fol, reach=0.075, name=f"thigh_{ch.name}_{side}")
        fingers(ch, side, [(1, 25, 10)])


def clasp(ch, height=0.26, out=0.27, shake=None, name=None):
    """Hands clasped in front of the chest (begging), riding with the chest (they stay put when he drops to his
    knees). shake = (f0, f1): the clasped hands tremble."""
    _update()
    F = fwd_of(ch); Rt = right_of(ch)
    nm = name or f"clasp_{ch.name}"
    fol = bone_follower(ch, "Spine1", nm, F * out + Vector((0, 0, height)))
    tl = empty(f"{nm}_L", (0, 0, 0)); tl.parent = fol; tl.location = (0, 0, 0)
    tr = empty(f"{nm}_R", (0, 0, 0)); tr.parent = fol; tr.location = (0, 0, 0)
    for t, side, sg in ((tl, "Left", -1), (tr, "Right", 1)):
        _update()
        tw = fol.matrix_world.translation + Rt * (0.03 * sg) - F * 0.06 + Vector((0, 0, -0.03))
        t.matrix_world = Matrix.Translation(tw)
        ch.ik(f"{side}ForeArm", t, chain=2)
        fingers(ch, side, [(1, 80, 45)])
    if shake:
        r = random.Random(7)
        base = fol.location.copy()
        for f in range(shake[0], shake[1] + 1, 2):
            fol.location = base + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * 0.006
            fol.keyframe_insert("location", frame=f)
    return fol


def fourth_wall(prefixes, floor_out=None):
    """Hide walls (and what hangs on them) from the camera only - it can stand outside the room - while they still
    light and shadow the room. floor_out = (x0, x1, y0, y1): the floor carries on out there (no void at the bottom of
    the frame)."""
    for o in bpy.data.objects:
        if any(o.name.startswith(p_) for p_ in prefixes):
            o.visible_camera = False
    if floor_out:
        x0, x1, y0, y1 = floor_out
        fl = bpy.data.objects.get("dl_floor")
        plane("dl_floorout", (x1 - x0, y1 - y0), ((x0 + x1) / 2, (y0 + y1) / 2, -0.0005), fl.data.materials[0] if fl else None)


RIGHT_WALL = ("dl_rb", "dl_rt", "dl_rf", "dl_rk", "lv_wf", "dl_curtain")
FRONT_WALL = ("dl_frontl", "dl_frontr", "dl_frontt", "dl_casing")


# ============================================================================ props
def pink():
    return nb._mat("pumppink", lambda: mat_flat("ep25_pump", (0.95, 0.12, 0.42), rough=0.18))


def heels(ch):
    """Her hot-pink high heels on Dale's feet: his own shoes off, the bare feet shown, and a glossy pump built round
    each foot from the body's foot faces (sole, sides, heel cup and toe box; the instep left open), weighted to the
    foot bones, plus a stiletto under each heel (riding the foot bone). Pose the feet with lfoot/ltoes (SIT_HEELS)."""
    body = ch.body
    for o in ch.meshes:
        if "shoes" in o.name:
            o.hide_render = True; o.hide_viewport = True
    for m in list(body.modifiers):
        if m.type == "MASK" and "shoes" in m.name:
            body.modifiers.remove(m)
    co = _rest_co(body)
    names = {g.index: g.name for g in body.vertex_groups}
    bones = ch.rig.data.bones
    feet = {"LeftFoot", "LeftToeBase", "RightFoot", "RightToeBase"}
    sel = np.zeros(len(co), bool)
    vinfo = {}
    for side in ("Left", "Right"):
        fb = bones[f"{side}Foot"]
        ank, toe = fb.head_local, bones[f"{side}ToeBase"].tail_local
        ax = Vector((toe.x - ank.x, toe.y - ank.y, 0)).normalized()        # heel -> toe, horizontal
        L = (Vector((toe.x, toe.y, 0)) - Vector((ank.x, ank.y, 0))).length
        for v in body.data.vertices:
            gs = [g for g in v.groups if names.get(g.group) in feet and g.weight > 0.3]
            if not gs and not any(names.get(g.group) == f"{side}Leg" for g in v.groups):
                continue
            p = Vector(co[v.index].tolist())
            if (side == "Left") != (p.x > 0):
                continue
            s = (Vector((p.x, p.y, 0)) - Vector((ank.x, ank.y, 0))).dot(ax) / L    # 0 at the ankle, 1 at the toe tip
            if s < -0.35 or p.z > ank.z + 0.02:
                continue
            cut = ank.z - 0.012 if s < 0.12 else ank.z - 0.012 - (s - 0.12) / 0.4 * 0.03 if s < 0.52 else ank.z - 0.045
            if p.z < cut:
                sel[v.index] = True
                vinfo[v.index] = (1 if side == "Left" else -1, s)
    bm = bmesh.new()
    me_src = body.data
    vmap = {}
    for v in me_src.vertices:
        if sel[v.index]:
            vmap[v.index] = bm.verts.new(co[v.index].tolist())
    for poly in me_src.polygons:
        if all(sel[i] for i in poly.vertices):
            try:
                bm.faces.new([vmap[i] for i in poly.vertices])
            except ValueError:
                pass
    for _ in range(4):                                                # round off the toe bumps and the stair-step rim
        bmesh.ops.smooth_vert(bm, verts=list(bm.verts), factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * 0.007
    me = bpy.data.meshes.new(f"{ch.name}_pumps"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(f"{ch.name}_pumps", me); lib.scene().collection.objects.link(o)
    o.data.materials.append(pink())
    for p in o.data.polygons:
        p.use_smooth = True
    inv = {}                                                          # copy the foot weights
    for g in body.vertex_groups:
        if g.name in feet or g.name in ("LeftLeg", "RightLeg"):
            inv[g.index] = o.vertex_groups.new(name=g.name)
    for new_i, old_i in enumerate(sorted(vmap)):
        for g in me_src.vertices[old_i].groups:
            if g.group in inv:
                inv[g.group].add([new_i], g.weight, "REPLACE")
    sol = o.modifiers.new("solid", "SOLIDIFY"); sol.thickness = 0.003; sol.offset = 1.0
    arm = o.modifiers.new("arm", "ARMATURE"); arm.object = ch.rig
    o.parent = ch.rig
    sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 1
    ch.meshes.append(o)
    ch.extra = getattr(ch, "extra", {}); ch.extra["pumps"] = o
    ch.extra["pump_vs"] = [vinfo[i] for i in sorted(vmap)]
    return o


def stilettos(ch, f=1, floor=0.0):
    """The heels' stilettos: a tapered spike from the bottom of each heel cup down to the floor, riding the foot bone.
    Call after the pose (and the seat) are set: each spike is sized from the posed heel (the pump mesh evaluated at
    frame f) to the floor."""
    o = ch.extra["pumps"]; info = ch.extra["pump_vs"]
    mods = [m for m in o.modifiers if m.type != "ARMATURE"]
    for m in mods:
        m.show_viewport = False
    _update(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = ev.matrix_world.copy()
    pts = {1: [], -1: []}
    for i, v in enumerate(me.vertices):
        sd, sv = info[i]
        if sv < 0.05:
            pts[sd].append(mw @ v.co)
    ev.to_mesh_clear()
    for m in mods:
        m.show_viewport = True
    out = []
    for sd, side in ((1, "Left"), (-1, "Right")):
        P = pts[sd]
        lo = min(p.z for p in P)
        low = [p for p in P if p.z < lo + 0.01]
        c = sum(low, Vector()) / len(low)
        h = c.z + 0.004 - floor
        if h < 0.02:
            continue
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.005, radius2=0.012, depth=h, location=(c.x, c.y, floor + h / 2))
        sp = bpy.context.object; sp.name = f"{ch.name}_stiletto{side}"; sp.data.materials.append(pink())
        bpy.ops.object.shade_smooth()
        cn = sp.constraints.new("CHILD_OF"); cn.target = ch.rig; cn.subtarget = f"{side}Foot"
        _update(f)
        cn.inverse_matrix = (ch.rig.matrix_world @ ch.rig.pose.bones[f"{side}Foot"].matrix).inverted()
        out.append(sp)
    _update()
    return out


def poster(name="poster", width=0.42):
    """The MISSING poster (a card you hold up)."""
    o = decal(name, dc("poster_missing.png"), width, (0, 0, 0), rot=(90, 0, 0), rough=0.8)
    return o


def hold_card(ch, card, w, h, sides=("Right", "Left"), toward=-1.0, up=0.14):
    """Both hands on the card's side edges, a little below the middle, wrists just outside and behind the edges so
    the hands show (toward = the card's local z side the hands are on: -1 when the card faces away from the holder).
    The card's local -x edge is the holder's right hand when the card faces away from him."""
    out = []
    for side in sides:
        sg = -1 if side == "Right" else 1
        t = empty(f"hold_{card.name}_{side}", (0, 0, 0))
        t.parent = card; t.location = (sg * (w / 2 + 0.015), -h / 2 + up, toward * 0.03)
        out.append(t)
        ch.ik(f"{side}ForeArm", t, chain=2)
        fingers(ch, side, [(1, 55, 30)])
    return out


def door_kick(door, f_hit, f_land):
    """The door bursts in and falls flat into the room: a jolt at f_hit, then down like a plank (accelerating),
    flat at f_land with a small bounce."""
    door.rotation_mode = "XYZ"
    key_obj(door, 1, None, (0, 0, 0)); key_obj(door, f_hit, None, (0, 0, 0))
    key_obj(door, f_hit + 2, None, (-14, 0, 2))
    frames = list(range(f_hit + 3, f_land + 1))
    for k, f in enumerate(frames):
        t = (k + 1) / len(frames)
        key_obj(door, f, None, (-14 - 76 * t * t, 0, 2 * (1 - t)))
    key_obj(door, f_land + 2, None, (-86.5, 0, 0)); key_obj(door, f_land + 4, None, (-90, 0, 0))


def door_dust(f0, seed=4):
    """Dust squeezed out from under the slammed-down door: small soft grey-beige puffs along its two long sides and
    its far edge that burst out, swell, drift outward and shrink away (no transparency: alpha in Eevee is grain)."""
    m = nb._mat("dust25", lambda: mat_flat("ep25_dust", (0.72, 0.68, 0.62), rough=1.0))
    tx = bpy.data.textures.get("dust25") or bpy.data.textures.new("dust25", "CLOUDS"); tx.noise_scale = 0.4
    r = random.Random(seed)
    x0, y0, L, hw = living.DOOR_X, -living.D / 2, living.DOOR_H, living.DOOR_W / 2
    spots = [(Vector((x0 + s_ * (hw + 0.04), y0 + r.uniform(0.3, L - 0.2), 0.03)), Vector((s_, 0, 0))) for s_ in (-1, 1) for _ in range(4)]
    spots += [(Vector((x0 + r.uniform(-hw, hw), y0 + L + 0.05, 0.03)), Vector((0, 1, 0))) for _ in range(4)]
    for k, (p0, out) in enumerate(spots):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=p0)
        o = bpy.context.object; o.name = f"dust{k}"
        md = o.modifiers.new("d", "DISPLACE"); md.texture = tx; md.strength = 0.25
        o.data.materials.append(m); bpy.ops.object.shade_smooth(); o.visible_shadow = False
        sz = r.uniform(0.05, 0.09); v = out * r.uniform(0.012, 0.02) + Vector((0, 0, r.uniform(0.002, 0.005)))
        for f, sc, dt in ((f0 - 1, 0.001, 0), (f0, sz * 0.5, 0), (f0 + 5, sz, 5), (f0 + 16, sz * 1.25, 16), (f0 + 28, 0.001, 28)):
            o.scale = (sc, sc, sc * 0.75); o.keyframe_insert("scale", frame=max(1, f))
            o.location = p0 + v * dt; o.keyframe_insert("location", frame=max(1, f))


def sweater(name="sweater"):
    """A hand-knitted red sweater for two: one wide body, two sleeves, and TWO neck holes - each a U cut into the
    front with a cream ribbed collar, the darker inside of the back showing through; a cream heart between them.
    Origin at the centre of its top edge, front facing -Y, hanging down (-Z). Each sleeve hangs from a pivot at its
    shoulder (rotation_euler.y = side * angle below horizontal: sleeves(pivots, f, deg)).
    Returns (root, neck-hole centres (local), sleeve pivots)."""
    root = empty(name, (0, 0, 0))
    knit = living.yarn_mat((0.62, 0.05, 0.09), "sweater")
    inside = nb._mat("sweaterin", lambda: mat_flat("ep25_sweater_in", (0.2, 0.02, 0.03), rough=1.0))
    rib = living.yarn_mat((0.95, 0.88, 0.74), "rib")
    Wd, Ht, nx, nr = 0.86, 0.6, 0.21, 0.095
    for k, (yy, mat, r_) in enumerate(((-0.018, knit, nr), (0.018, inside, nr * 0.55))):
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=48, y_segments=32, size=0.5)
        for v in bm.verts:
            v.co = Vector((v.co.x * Wd, yy, -(v.co.y + 0.5) * Ht))
        kill = [f for f in bm.faces if any(math.hypot(f.calc_center_median().x - s * nx, f.calc_center_median().z) < r_ for s in (-1, 1))]
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        me = bpy.data.meshes.new(f"{name}_panel{k}"); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(f"{name}_panel{k}", me); lib.scene().collection.objects.link(o)
        o.data.materials.append(mat); o.parent = root
        so = o.modifiers.new("s", "SOLIDIFY"); so.thickness = 0.012
        su = o.modifiers.new("sub", "SUBSURF"); su.levels = 1; su.render_levels = 2
        for p in o.data.polygons:
            p.use_smooth = True
    for s in (-1, 1):                                                  # the two collars (front half rings)
        bpy.ops.mesh.primitive_torus_add(major_radius=nr + 0.006, minor_radius=0.016, major_segments=36, minor_segments=10,
                                         location=(s * nx, -0.012, 0.0), rotation=(math.radians(90), 0, 0))
        c = bpy.context.object; c.name = f"{name}_collar{s}"; c.data.materials.append(rib)
        bpy.context.view_layer.update()
        bm = bmesh.new(); bm.from_mesh(c.data)
        mw = c.matrix_world.copy()
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if (mw @ v.co).z > 0.004], context="VERTS")
        bm.to_mesh(c.data); bm.free()
        c.parent = root
        bpy.ops.object.shade_smooth()
    piv = []
    for s in (-1, 1):                                                  # sleeves on shoulder pivots (built horizontal)
        pv = empty(f"{name}_slpiv{s}", (s * (Wd / 2 - 0.05), 0, -0.09)); pv.parent = root
        sl = cylinder(f"{name}_sleeve{s}", 0.078, 0.46, (s * 0.23, 0, 0), knit, rot=(0, 90, 0), verts=20)
        sl.parent = pv; sl.scale = (1.0, 0.55, 1.0)
        cf = cylinder(f"{name}_cuff{s}", 0.08, 0.06, (s * 0.47, 0, 0), rib, rot=(0, 90, 0), verts=20)
        cf.parent = pv; cf.scale = (1.0, 0.56, 1.0)
        pv.rotation_euler = (0, math.radians(s * 50), 0)
        piv.append(pv)
    box(f"{name}_hem", (Wd + 0.01, 0.045, 0.06), (0, 0.0, -Ht + 0.02), rib, bevel=0.01).parent = root
    hb = bmesh.new()                                                   # the cream heart on the front
    pts = []
    for k in range(48):
        t = 2 * math.pi * k / 48
        x = 16 * math.sin(t) ** 3; zz = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append(hb.verts.new((x * 0.0062, -0.027, -0.32 + zz * 0.0062)))
    hb.faces.new(pts)
    me = bpy.data.meshes.new(f"{name}_heart"); hb.to_mesh(me); hb.free()
    ho = bpy.data.objects.new(f"{name}_heart", me); lib.scene().collection.objects.link(ho)
    ho.data.materials.append(rib); ho.parent = root
    so = ho.modifiers.new("s", "SOLIDIFY"); so.thickness = 0.006
    return root, [Vector((-nx, 0, 0)), Vector((nx, 0, 0))], piv


def sleeves(piv, f, deg):
    """Key both sleeves' angle below horizontal (50 hanging off a held-up sweater, ~88 folded along its sides)."""
    for pv, s in zip(piv, (-1, 1)):
        pv.rotation_euler = (0, math.radians(s * deg), 0); pv.keyframe_insert("rotation_euler", frame=max(1, f))


def sweater_on_seat(name="sweater_s", x=None):
    """The sweater lying flat on a seat cushion (default the middle one, at Dale's right), front up, sleeves folded
    along its sides."""
    sw, necks, piv = sweater(name)
    sw.location = (living.DALE_COUCH.x - 0.08 if x is None else x, living.DALE_COUCH.y + 0.18, living.SEAT_Z + 0.032)
    sw.rotation_euler = (math.radians(-90), 0, math.radians(4))
    for pv, s_ in zip(piv, (-1, 1)):
        pv.rotation_euler = (0, math.radians(s_ * 86), 0)
    return sw


def needles(name="needles"):
    """Two wooden knitting needles with pink end caps. Each one's origin is where the fingers hold it (8 cm from the
    cap end): the rod runs along -X to the tip (26 cm), the cap is at +X."""
    out = []
    wood = nb._mat("needlewood", lambda: mat_flat("ep25_needle", (0.82, 0.62, 0.36), rough=0.4))
    cap = nb._mat("needlecap", lambda: mat_flat("ep25_needlecap", (0.95, 0.3, 0.55), rough=0.3))
    for k in range(2):
        root = empty(f"{name}{k}", (0, 0, 0))
        cylinder(f"{name}{k}_rod", 0.0035, 0.34, (-0.09, 0, 0), wood, rot=(0, 90, 0), verts=10).parent = root
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.0035, radius2=0.0005, depth=0.02, location=(-0.27, 0, 0),
                                        rotation=(0, math.radians(-90), 0))
        tp = bpy.context.object; tp.name = f"{name}{k}_tip"; tp.data.materials.append(wood); tp.parent = root
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.009, location=(0.08, 0, 0), segments=12, ring_count=8)
        c = bpy.context.object; c.name = f"{name}{k}_cap"; c.data.materials.append(cap); c.parent = root
        bpy.ops.object.shade_smooth()
        out.append(root)
    return out


def yarn_ball(name, loc, rgb=(0.62, 0.05, 0.09), r=0.06):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=20, ring_count=12)
    o = bpy.context.object; o.name = name; o.data.materials.append(living.yarn_mat(rgb, "sweater"))
    bpy.ops.object.shade_smooth()
    return o


def her_phone(name="gfphone"):
    """Her phone: lock screen = her selfie (the clock, "Mom - incoming call"). Origin at its centre, screen +Z."""
    return living.phone(name, screen=dc("phone_gf.png"), lit=True)


def ring_frames(f0, n, on=12, off=7):
    """The phone's vibrate pattern: bursts of `on` frames separated by `off` frames, from f0 to n."""
    out, f = [], f0
    while f <= n:
        out.extend(range(f, min(n, f + on - 1) + 1)); f += on + off
    return set(out)


def buzz(name, center, cam, n, f0=1, r0=0.05, count=3, gap=0.03, on=12, off=7):
    """Cartoon vibration marks: short white arcs either side of a point, facing the camera ( ((( o ))) ), rippling
    outward while the phone buzzes (ring_frames bursts), gone in the pauses."""
    m = nb._mat("buzz25", lambda: mat_flat("ep25_buzz", (1, 1, 1), emit=(1, 1, 1), emit_strength=1.5))
    _update()
    R = cam.cam.matrix_world.col[0].xyz.normalized(); U = cam.cam.matrix_world.col[1].xyz.normalized()
    C = Vector(center)
    live = ring_frames(f0, n, on, off)
    out = []
    for sd in (-1, 1):
        for k in range(count):
            r = r0 + gap * k
            cu = bpy.data.curves.new(f"{name}{sd}{k}", "CURVE"); cu.dimensions = "3D"
            cu.bevel_depth = 0.0035 + 0.0008 * k; cu.bevel_resolution = 2
            sp = cu.splines.new("POLY"); sp.points.add(6)
            for j in range(7):
                th = math.radians(-32 + 64 * j / 6)
                q = C + (R * (sd * math.cos(th)) + U * math.sin(th)) * r
                sp.points[j].co = (q.x, q.y, q.z, 1.0)
            ob = bpy.data.objects.new(f"{name}{sd}{k}", cu); lib.scene().collection.objects.link(ob)
            ob.data.materials.append(m); ob.visible_shadow = False
            for f in range(1, n + 1):
                vis = f in live and ((f - f0) // 2) % count == k
                ob.hide_render = not vis; ob.keyframe_insert("hide_render", frame=f)
            out.append(ob)
    return out


def jitter(o, n, f0=1, amp=0.004, on=12, off=7, seed=3):
    """Shake an object (a cushion, a phone) in the ring bursts."""
    r = random.Random(seed)
    base = o.location.copy()
    live = ring_frames(f0, n, on, off)
    for f in range(1, n + 1):
        o.location = base + (Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-0.5, 0.5))) * amp if f in live else Vector())
        o.keyframe_insert("location", frame=f)
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT"


def orient(o, normal, up):
    """Turn an object so its local +Z points along `normal` and its local +Y along `up` (made perpendicular)."""
    z = Vector(normal).normalized(); u = Vector(up)
    y = (u - z * u.dot(z)).normalized(); x = y.cross(z)
    o.rotation_mode = "QUATERNION"
    q = Matrix((x, y, z)).transposed().to_quaternion()
    prev = getattr(o, "_prevq", None)
    o.rotation_quaternion = q
    return q


def key_orient(o, f, loc, normal, up, keep=None):
    """Key an object's location and orientation (quaternions kept in one hemisphere so the blend takes the short way)."""
    z = Vector(normal).normalized(); u = Vector(up)
    y = (u - z * u.dot(z)).normalized(); x = y.cross(z)
    q = Matrix((x, y, z)).transposed().to_quaternion()
    o.rotation_mode = "QUATERNION"
    if o.animation_data and o.animation_data.action:
        cur = o.rotation_quaternion
        if cur.dot(q) < 0:
            q.negate()
    o.location = Vector(loc); o.keyframe_insert("location", frame=max(1, f))
    o.rotation_quaternion = q; o.keyframe_insert("rotation_quaternion", frame=max(1, f))
    return q


def sweat(ch, f0, n, side=1, name=None, pop=True, slide=0.012, gone=None):
    """A big cartoon sweat drop on the temple, sliding down a little. pop=False: it is already there from the shot
    before (full size, already slid down 3 cm) and creeps on by `slide`; gone = frame by which it has melted away."""
    m = nb._mat("sweat25", lambda: mat_flat("ep25_sweat", (0.55, 0.8, 1.0), rough=0.05, emit=(0.4, 0.7, 1.0), emit_strength=0.4))
    _update()
    e = eye(ch); Rt = right_of(ch); F = fwd_of(ch)
    p = e + Rt * (0.075 * side) + Vector((0, 0, 0.045)) + F * 0.0
    hf = head_follower(ch, name or f"sweat_{ch.name}", p - ch.world("Head"))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.011, segments=14, ring_count=10)
    o = bpy.context.object; o.name = (name or f"sweat_{ch.name}") + "_drop"; o.data.materials.append(m)
    bpy.ops.object.shade_smooth(); o.parent = hf
    if pop:
        o.scale = (0.001,) * 3; o.keyframe_insert("scale", frame=max(1, f0 - 1))
        o.scale = (0.85, 0.85, 1.25); o.keyframe_insert("scale", frame=f0 + 3)
        o.location = (0, 0, 0); o.keyframe_insert("location", frame=f0 + 3)
        o.location = (0, 0, -0.03); o.keyframe_insert("location", frame=min(n, f0 + 24))
    else:
        o.scale = (0.85, 0.85, 1.25); o.keyframe_insert("scale", frame=1)
        o.location = (0, 0, -0.03); o.keyframe_insert("location", frame=1)
        o.location = (0, 0, -0.03 - slide); o.keyframe_insert("location", frame=n)
    if gone:
        o.scale = (0.85, 0.85, 1.25); o.keyframe_insert("scale", frame=max(2, gone - 5))
        o.scale = (0.001,) * 3; o.keyframe_insert("scale", frame=gone)
    return o


# ============================================================================ sets
DALE_HOUSE_X = 0.5 * nb.STEP + 1.6        # Dale's porch across the street (house nbx2, door_x -1.6, facing +Y)
ACROSS_Y = nb.ROAD_Y[0] - 3.4             # front wall of the houses across the street (y = -13.4)


def street_day():
    """The suburb street by day: no 3D grass (the lawns are texture at this distance), no street props (a lamp post
    would grow out of your head in the hook)."""
    return nb.street(night=False, grass=None, props=False)


def dale_room(door_down=False, nb=True):
    """Dale's living room; door_down: his front door lies flat on the floor where you kicked it in (after sh03);
    nb: his pink notebook lies closed on the coffee table (until he snatches it back in sh24)."""
    info = living.dale_room(decals_dir=D25)
    if door_down:
        info["door"].rotation_euler = (math.radians(-90), 0, 0)
    if nb:
        notebook()
    return info


# ============================================================================ shots
def aim_between(cam_p, pts_w):
    """A camera target that frames several points: the weighted mean of the directions to them."""
    d = Vector((0, 0, 0))
    for p, w in pts_w:
        d += (Vector(p) - cam_p).normalized() * w
    return cam_p + d.normalized() * 5.0


@shot
def sh01():
    """Your girlfriend is missing, - THE HOOK: you on the pavement holding a MISSING poster up to us - her photo -
    close to tears; across the street, small and above your shoulder, Dale on his porch, waving and grinning."""
    n = frames_of("sh01")
    street_day()
    pos = Vector((DALE_HOUSE_X + 2.0, nb.WALK_Y[0] + 1.1, 0.02))
    y = you(tuple(pos), rot_z=180.0 - 6)
    pose(y, merge(STAND, {"lowerneck": {"rx": -4}}))
    floor_feet(y, z=0.02)
    _update()
    F = fwd_of(y); Rt = right_of(y); sp = y.world("Spine1")
    pw = 0.42; ph = pw * 1100 / 850
    pc = sp + F * 0.34 + Vector((0, 0, 0.0))
    pst = poster("poster01", width=pw)
    yaw = math.degrees(math.atan2(F.y, F.x)) + 90.0                # the card's normal (+local z) along F
    key_obj(pst, 1, pc + Vector((0, 0, -0.04)), (90, 0, yaw))
    key_obj(pst, 7, pc + F * 0.04, (90, 0, yaw))
    key_obj(pst, n, pc + F * 0.05 + Vector((0, 0, 0.01)), (90, 0, yaw))
    hold_card(y, pst, pw, ph, toward=-1.0)
    face(y, 1, dict(CRUSHED, browInnerUp=1.0)); face(y, n, dict(BEG, jawOpen=0.12))
    blink(y, [20])
    tears(y, n, drops=3, life=14, seed=2)
    dpos = Vector((DALE_HOUSE_X, ACROSS_Y + 1.3, 0.35))
    d = dale(tuple(dpos), rot_z=180.0 + 8, in_heels=False)
    pose(d, STAND)
    floor_feet(d, z=0.35)
    _update()
    hd_d = d.world("Head"); Rd = right_of(d); Fd = fwd_of(d)
    base = hd_d + Rd * 0.3 + Vector((0, 0, 0.12)) + Fd * 0.1
    wv = empty("wave01", base)
    for k, f in enumerate(range(1, n + 1, 6)):
        key_obj(wv, f, base + Rd * (0.07 if k % 2 else -0.03))
    grip(d, "Right", base, parent=wv, reach=0.0)
    fingers(d, "Right", [(1, 8, 5)])
    face(d, 1, GRIN_WIDE)
    hd = y.world("Head")
    c0 = hd + F * 1.7 + Vector((0, 0, 0.42)); c1 = hd + F * 1.5 + Vector((0, 0, 0.38))
    pts = [(hd, 0.5), (pc, 0.2), (hd_d, 0.3)]
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(aim_between(c0, pts)))
    cam.key(1, loc=tuple(c0), target=tuple(aim_between(c0, pts)))
    cam.key(n, loc=tuple(c1), target=tuple(aim_between(c1, pts)))
    look_keys(y, cam_eye(cam), [(1, 0.85)])
    look_keys(d, cam_eye(cam), [(1, 0.6)])
    face_light(cam, energy=10, size=1.0)
    return n


@shot
def sh02():
    """and Dale can't stop smiling, - Dale on his porch across the street, a slow little wave and the biggest,
    creepiest grin; on "smiling" a hard cut into a close-up of the grin."""
    n = frames_of("sh02")
    street_day()
    d = dale((DALE_HOUSE_X, ACROSS_Y + 0.85, 0.35), rot_z=180.0, in_heels=False)
    pose(d, merge(STAND, {"lowerneck": {"rz": 6}, "upperneck": {"rz": 6}}))
    floor_feet(d, z=0.35)
    _update()
    hd = d.world("Head"); F = fwd_of(d); Rt = right_of(d)
    wv = empty("wave02", hd + Rt * 0.3 + Vector((0, 0, 0.1)) + F * 0.12)
    for k, f in enumerate(range(1, n + 1, 7)):
        key_obj(wv, f, hd + Rt * (0.3 + (0.06 if k % 2 else -0.02)) + Vector((0, 0, 0.1)) + F * 0.12)
    grip(d, "Right", wv.location, parent=wv, reach=0.0)
    fingers(d, "Right", [(1, 10, 5)])
    ts = at("sh02", 3.10)
    face(d, 1, GRIN_WIDE); face(d, ts, CREEPY_SMILE); face(d, n, dict(CREEPY_SMILE, eyeWideLeft=0.6, eyeWideRight=0.6))
    c0 = hd + F * 2.3 + Rt * 0.25 + Vector((0, 0, -0.25)); c1 = hd + F * 1.9 + Rt * 0.22 + Vector((0, 0, -0.22))
    cam = Cam(lens=40, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.28))))
    cam.key(1, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.28))))
    cam.key(ts - 1, loc=tuple(c1), target=tuple(hd + Vector((0, 0, -0.26))))
    m = eye(d) + F * 0.04 + Vector((0, 0, -0.06))
    cut_cam(cam, ts, m + F * 0.42 + Vector((0, 0, 0.02)), m, lens=45)
    cam.key(n, loc=tuple(m + F * 0.37 + Vector((0, 0, 0.02))), target=tuple(m))
    look_keys(d, cam_eye(cam), [(1, 0.9)])
    face_light(cam, energy=12, size=1.0)
    return n


@shot
def sh03():
    """so you kick down his door. - inside Dale's living room, low on the floor: the front door bursts and slams
    down flat toward us in a puff of dust; there you are in the doorway, leg still up from the kick, daylight behind."""
    n = frames_of("sh03")
    info = dale_room()
    door = info["door"]
    fh, fl = at("sh03", 4.50), at("sh03", 5.12)
    door_kick(door, fh, fl)
    door_dust(fl)
    y = you((living.DOOR_X - 0.05, -living.D / 2 - 0.78, 0.0), rot_z=180.0)
    CHAMBER = merge(STAND, {"rfemur": {"rx": -72}, "rtibia": {"rx": 95}, "root": {"rx": -6},
                            "lhumerus": {"rz": 30}, "rhumerus": {"rz": -30}})
    KICK = merge(STAND, {"rfemur": {"rx": -78}, "rtibia": {"rx": 8}, "rfoot": {"rx": -25}, "root": {"rx": -14},
                         "lhumerus": {"rz": 42}, "rhumerus": {"rz": -42}})
    ANGRY = merge(STAND, {"lowerneck": {"rx": 8}})
    pose_seq(y, [(1, CHAMBER), (fh - 3, CHAMBER), (fh, KICK), (fh + 8, KICK), (fh + 16, ANGRY), (n, ANGRY)], n)
    plant_feet(y, [1, fh - 3, fh, fh + 8, fh + 12, fh + 16, n])
    face(y, 1, RAGE); face(y, n, dict(RAGE, jawOpen=0.2))
    _update()
    cp = Vector((living.DOOR_X + 0.35, -living.D / 2 + 3.2, 0.32))
    tg = Vector((living.DOOR_X, -living.D / 2, 1.0))
    cam = Cam(lens=26, loc=tuple(cp), target=tuple(tg))
    cam.key(1, loc=tuple(cp), target=tuple(tg))
    cam.key(n, loc=tuple(cp + Vector((0, -0.25, 0.04))), target=tuple(tg + Vector((0, 0, 0.02))))
    face_light(cam, energy=10, size=1.2)
    return n


def yarn_strand(name, p0_fn, p1_fn, frames, sag=0.12):
    """A strand of yarn from the ball to the knitting: a thin curve whose ends are keyed every frame to two moving
    points (functions of the evaluated scene), sagging in the middle."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.0022; cu.bevel_resolution = 2
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(1)
    ob = bpy.data.objects.new(name, cu); lib.scene().collection.objects.link(ob)
    ob.data.materials.append(living.yarn_mat((0.62, 0.05, 0.09), "sweater"))
    sc = bpy.context.scene
    for f in frames:
        sc.frame_set(f); bpy.context.view_layer.update()
        a, b = Vector(p0_fn()), Vector(p1_fn())
        mid = (a + b) / 2 + Vector((0, 0, -sag))
        for bp, co, hl, hr in ((sp.bezier_points[0], a, a, a + (mid - a) * 0.6), (sp.bezier_points[1], b, b + (mid - b) * 0.6, b)):
            bp.co, bp.handle_left, bp.handle_right = co, hl, hr
            for attr in ("co", "handle_left", "handle_right"):
                bp.keyframe_insert(attr, frame=f)
    sc.frame_set(1)
    return ob


def knit_rig(d, n, lift=None, name="04"):
    """Dale knitting: the sweater hangs from the needles in front of his knees (the two neck holes along its top
    edge), a needle in each hand, the tips meeting in the middle, little alternating stitches; a strand of yarn runs
    up from a ball on the seat beside him. lift = (f0, f1): the needles go and he holds the sweater up against
    himself by its shoulders - his own neck in one neck hole, the other one empty (for you).
    Returns (sweater root, needles, neck-hole world points at the end)."""
    _update()
    hp = d.world("Hips"); F = fwd_of(d); Rt = right_of(d)
    sw, necks, piv = sweater(f"sweater{name}")
    yaw = math.degrees(math.atan2(F.y, F.x)) + 90.0                 # sweater front (-local y) along F
    lx = Vector((1, 0, 0)); lx.rotate(Euler((0, 0, math.radians(yaw))))
    K0 = hp + F * 0.55 + Vector((0, 0, 0.36))                       # top edge, above his knees
    key_obj(sw, 1, K0, (-24, 0, yaw))
    sleeves(piv, 1, 80)
    nd = needles(f"needle{name}")
    ball = yarn_ball(f"yarn{name}", tuple(hp + Rt * 0.45 + F * 0.06 + Vector((0, 0, -0.04))))
    top = {}
    for side, sg in (("Left", 1), ("Right", -1)):                  # his left = sweater +x here
        p = K0 + lx * (0.22 * sg) * (1 if lx.dot(-Rt) > 0 else -1) - F * 0.11 + Vector((0, 0, 0.0))
        top[side] = p
    hl = empty(f"knitL{name}", top["Left"]); hr = empty(f"knitR{name}", top["Right"])
    stop = lift[0] if lift else n
    for k, f in enumerate(range(1, stop + 1, 4)):
        a = 0.016 if k % 2 else -0.006
        key_obj(hl, f, top["Left"] + Vector((0, 0, a)) - Rt * 0.012 * (1 if k % 2 else 0))
        key_obj(hr, f, top["Right"] + Vector((0, 0, -a)) + Rt * 0.012 * (0 if k % 2 else 1))
    for nd_, h, out_dir in ((nd[0], hl, -Rt), (nd[1], hr, Rt)):
        nd_.parent = h
        nd_.location = F * 0.06 - out_dir * 0.02                    # in the fingers, ahead of the wrist
        dvec = (out_dir * 1.0 + Vector((0, 0, 0.3)) - F * 0.25).normalized()   # cap end out, up and back; tip inward
        nd_.rotation_mode = "QUATERNION"
        nd_.rotation_quaternion = dvec.to_track_quat("X", "Z")
    fingers(d, "Left", [(1, 50, 30)]); fingers(d, "Right", [(1, 50, 30)])
    holes = None
    if not lift:
        d.ik("LeftForeArm", hl, chain=2); d.ik("RightForeArm", hr, chain=2)
    if lift:
        f0, f1 = lift
        _update()
        nk = d.world("Neck")
        off = Vector((necks[0].x, 0, 0)); off.rotate(Euler((0, 0, math.radians(yaw))))
        up = nk + F * 0.24 + Vector((0, 0, -0.03)) - off               # neck hole 0 round his neck
        key_obj(sw, f0, K0, (-24, 0, yaw)); key_obj(sw, f1, up, (0, 0, yaw)); key_obj(sw, n, up + Vector((0, 0, 0.012)), (0, 0, yaw))
        sleeves(piv, f0, 80); sleeves(piv, f1 + 3, 50)
        for nd_ in nd:                                              # the needles go (dropped on the lap)
            hide_keys(nd_, [(1, False), (f0 + 1, False), (f0 + 2, True)])
        ls = 1 if lx.dot(-Rt) > 0 else -1                           # does the sweater's +x run to his left?
        # (neck hole 0 round his neck; the spare half sticks out to his left: the left hand holds its far shoulder,
        # arm out, showing it off; the right hand holds the near shoulder; both from behind, fingers over the edge)
        gl = empty(f"swgripL{name}", (0, 0, 0)); gl.parent = sw; gl.location = (ls * 0.3, 0.03, -0.035)
        gr = empty(f"swgripR{name}", (0, 0, 0)); gr.parent = sw; gr.location = (-ls * 0.38, 0.03, -0.035)
        baked_ik(d, "Left", [(hl, [(f0, 1.0), (f0 + 5, 0.0)]), (gl, [(f0, 0.0), (f0 + 5, 1.0)])], n, f"knithandL{name}")
        baked_ik(d, "Right", [(hr, [(f0, 1.0), (f0 + 5, 0.0)]), (gr, [(f0, 0.0), (f0 + 5, 1.0)])], n, f"knithandR{name}")
        fingers(d, "Left", [(1, 50, 30), (f0, 50, 30), (f0 + 5, 70, 45)]); fingers(d, "Right", [(1, 50, 30), (f0, 50, 30), (f0 + 5, 70, 45)])
        _update(n)
        holes = [sw.matrix_world @ v for v in necks]
        _update()
    tip = empty(f"yarntip{name}", (0, 0, 0)); tip.parent = sw          # the yarn comes off the sweater's near corner
    tip.location = (-0.36 * (1 if lx.dot(-Rt) > 0 else -1), -0.01, -0.01)
    yarn_strand(f"strand{name}", lambda: ball.matrix_world.translation + Vector((0, 0, 0.03)),
                lambda: tip.matrix_world.translation, range(1, n + 1), sag=0.1)
    return sw, nd, holes


@shot
def sh04():
    """He's on the couch, knitting a sweater with two neck holes. - Dale on his green velvet couch, calm as a
    grandma, knitting: the sweater hangs from his needles, two neck holes along its top edge. Then he holds it up
    against himself: his head through one neck hole... and the other one empty, for you. A hopeful little smile."""
    n = frames_of("sh04")
    dale_room(door_down=True)
    d = dale_on_couch()
    stilettos(d)
    fl0, fl1 = at("sh04", 7.62), at("sh04", 8.02)
    sw, nd, holes = knit_rig(d, n, lift=(fl0, fl1))
    calm = dict(SERENE, mouthSmileLeft=0.35, mouthSmileRight=0.35)
    face(d, 1, calm); face(d, fl0, calm)
    face(d, fl1, INNOCENT); face(d, fl1 + 10, dict(EAGER, jawOpen=0.0)); face(d, n, dict(EAGER, jawOpen=0.0, browInnerUp=0.9))
    blink(d, [22, fl1 + 22])
    _update()
    F = fwd_of(d); Rt = right_of(d); hp = d.world("Hips")
    side = -Rt * 0.2                                                # frame centre toward his left (the spare half)
    c0 = hp + F * 1.95 + side + Vector((0, 0, 0.62)); c1 = hp + F * 1.8 + side + Vector((0, 0, 0.66))
    cam = Cam(lens=26, loc=tuple(c0), target=tuple(hp + side + Vector((0, 0, 0.52))))
    cam.key(1, loc=tuple(c0), target=tuple(hp + side + Vector((0, 0, 0.52))))
    cam.key(fl0, loc=tuple(c0 + (c1 - c0) * 0.4), target=tuple(hp + side + Vector((0, 0, 0.53))))
    cam.key(n, loc=tuple(c1), target=tuple(hp + side + Vector((0, 0, 0.6))))
    lk = empty("look04", hp + F * 0.6 + Vector((0, 0, 0.3)))
    look_keys(d, lk, [(1, 0.75), (fl0, 0.75), (fl0 + 4, 0.0)])
    look_keys(d, cam_eye(cam), [(1, 0.0), (fl0, 0.0), (fl0 + 6, 0.85)])
    face_light(cam, energy=10, size=1.2)
    return n


@shot
def sh05():
    """You drop to your knees. - wide, side-on (the right wall out of the way): you stand before Dale's couch,
    hands clasped, then drop hard onto both knees - the camera jolts; Dale, in her heels, legs together, looks down at
    you, delighted, still holding the two-neck sweater up against himself."""
    n = frames_of("sh05")
    dale_room(door_down=True)
    fourth_wall(RIGHT_WALL, floor_out=(living.W / 2, living.W / 2 + 2.2, -living.D / 2, living.D / 2))
    d = dale_on_couch()
    stilettos(d)
    sweater_held(d, n)                                 # (still holding it up from sh04: one neck hole for you)
    fd, fi = at("sh05", 9.64), at("sh05", 9.96)        # the drop starts on "drop"; knees hit before "your"
    y = you(tuple(YOU_KNEEL), rot_z=180.0)
    STAND_B = merge(STAND, {"lowerneck": {"rx": 4}, "upperneck": {"rx": 4}})
    HIT = merge(KNEEL, {"lowerback": {"rx": 16}, "lowerneck": {"rx": 26}, "upperneck": {"rx": 18}})
    UP = merge(KNEEL, {"lowerback": {"rx": -4}, "lowerneck": {"rx": 4}, "upperneck": {"rx": 2}})
    pose_seq(y, [(1, STAND_B), (fd, STAND_B), (fi, KNEEL), (fi + 3, HIT), (fi + 11, UP), (n, UP)], n)
    plant_low(y, list(range(1, n + 1)))
    clasp(y, shake=(fi + 8, n))
    face(y, 1, dict(BEG, jawOpen=0.08)); face(y, fi, dict(BEG, jawOpen=0.35, eyeBlinkLeft=0.7, eyeBlinkRight=0.7))
    face(y, fi + 8, BEG)
    tears(y, n, drops=3, life=12, seed=5)
    look_keys(y, d, [(1, 0.8)])
    face(d, 1, dict(EAGER, jawOpen=0.0, browInnerUp=0.9)); face(d, fi + 2, dict(EAGER, jawOpen=0.0))   # (as sh04 ends)
    face(d, n, dict(GRIN_WIDE, eyeWideLeft=0.2, eyeWideRight=0.2))
    _update(n)
    lk = empty("look05", y.world("Head") + Vector((0, 0, 0.05)))
    _update()
    look_keys(d, lk, [(1, 0.85)])
    mid = (YOU_KNEEL + living.DALE_SEAT) / 2
    cp = Vector((3.8, mid.y - 0.12, 0.82)); tg = Vector((mid.x, mid.y - 0.1, 0.66))
    cam = Cam(lens=28, loc=tuple(cp), target=tuple(tg))
    cam.key(1, loc=tuple(cp), target=tuple(tg)); cam.key(n, loc=tuple(cp + Vector((-0.2, 0, -0.04))), target=tuple(tg + Vector((0, 0, -0.03))))
    cam.shake(fi, fi + 7, amp=0.035, freq=0.6, seed=3)
    face_light(cam, energy=9, size=1.4)
    return n


@shot
def sh06():
    """Please, Dale. Tell me where she is. I'll do anything. - Dale's point of view: you on your knees looking up at
    him, hands clasped and trembling, tears running; on "anything" you shuffle closer, desperate."""
    n = frames_of("sh06")
    dale_room(door_down=True)
    fa = at("sh06", 13.30)
    y = you(tuple(YOU_KNEEL), rot_z=180.0)
    UP = merge(KNEEL, {"lowerback": {"rx": -6}, "lowerneck": {"rx": 0}, "upperneck": {"rx": -2}})
    NEAR = merge(KNEEL, {"lowerback": {"rx": 8}, "lowerneck": {"rx": -10}, "upperneck": {"rx": -8},
                         "lfemur": {"rx": -16, "ry": 20, "rz": -12}, "rfemur": {"rx": -16, "ry": -12, "rz": 12}})
    pose_seq(y, [(1, UP), (fa, UP), (fa + 6, NEAR), (n, NEAR)], n)
    plant_low(y, list(range(1, n + 1, 2)) + [n])
    clasp(y, height=0.3, shake=(1, n))
    face(y, 1, BEG); face(y, fa, BEG); face(y, fa + 5, dict(BEG, browInnerUp=1.0, eyeWideLeft=0.3, eyeWideRight=0.3))
    say(y, "sh06", 11.05, 13.9)
    tears(y, n, drops=4, life=11, seed=6)
    blink(y, [30])
    _update()
    hd = y.world("Head"); F = fwd_of(y)
    c0 = hd + F * 0.78 + Vector((0.06, 0, 0.16)); c1 = hd + F * 0.66 + Vector((0.05, 0, 0.14))
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.12))))
    cam.key(1, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.12))))
    cam.key(fa, loc=tuple(c0 + (c1 - c0) * 0.3), target=tuple(hd + Vector((0, 0, -0.12))))
    cam.key(n, loc=tuple(c1), target=tuple(hd + F * 0.05 + Vector((0, 0, -0.12))))
    look_keys(y, cam_eye(cam), [(1, 0.9)])
    face_light(cam, energy=11, size=1.0)
    return n


def yarn_on_seat(d, sw, n, ls, name):
    """The ball of yarn on the seat beside him and its strand up to the sweater's near corner - where sh04 left them."""
    _update()
    hp = d.world("Hips"); F = fwd_of(d); Rt = right_of(d)
    ball = yarn_ball(f"yarn{name}", tuple(hp + Rt * 0.45 + F * 0.06 + Vector((0, 0, -0.04))))
    tip = empty(f"yarntip{name}", (0, 0, 0)); tip.parent = sw
    tip.location = (-0.36 * ls, -0.01, -0.01)
    yarn_strand(f"strand{name}", lambda: ball.matrix_world.translation + Vector((0, 0, 0.03)),
                lambda: tip.matrix_world.translation, range(1, n + 1), sag=0.1)


def sweater_offer(d, n, f_up, name="07"):
    """Dale lifts the sweater from his lap and holds it up against himself, hopeful (his neck in one hole, the other
    one for you) - the grips ride on the sweater's shoulders."""
    _update()
    hp = d.world("Hips"); F = fwd_of(d); Rt = right_of(d)
    sw, necks, piv = sweater(f"sweater{name}")
    yaw = math.degrees(math.atan2(F.y, F.x)) + 90.0
    lx = Vector((1, 0, 0)); lx.rotate(Euler((0, 0, math.radians(yaw))))
    ls = 1 if lx.dot(-Rt) > 0 else -1
    nk = d.world("Neck")
    off = Vector((necks[0].x, 0, 0)); off.rotate(Euler((0, 0, math.radians(yaw))))
    lap = hp + F * 0.3 + Vector((0, 0, 0.2))
    up = nk + F * 0.25 + Vector((0, 0, -0.03)) - off
    key_obj(sw, 1, lap, (-70, 0, yaw)); key_obj(sw, max(2, f_up - 9), lap, (-70, 0, yaw))
    key_obj(sw, f_up, up, (0, 0, yaw)); key_obj(sw, n, up + Vector((0, 0, 0.015)), (0, 0, yaw))
    sleeves(piv, 1, 84); sleeves(piv, max(2, f_up - 9), 84); sleeves(piv, f_up + 3, 52)
    gl = empty(f"swgripL{name}", (0, 0, 0)); gl.parent = sw; gl.location = (ls * 0.3, 0.03, -0.035)
    gr = empty(f"swgripR{name}", (0, 0, 0)); gr.parent = sw; gr.location = (-ls * 0.38, 0.03, -0.035)
    d.ik("LeftForeArm", gl, chain=2); d.ik("RightForeArm", gr, chain=2)
    fingers(d, "Left", [(1, 70, 45)]); fingers(d, "Right", [(1, 70, 45)])
    yarn_on_seat(d, sw, n, ls, name)
    return sw


def sweater_held(d, n, name="05"):
    """Dale still holding the two-neck sweater up against himself, his neck in one hole - exactly where sh04 leaves
    it (same seat, same pose, same placement and grips as knit_rig's lift)."""
    _update()
    F = fwd_of(d); Rt = right_of(d)
    sw, necks, piv = sweater(f"sweater{name}")
    yaw = math.degrees(math.atan2(F.y, F.x)) + 90.0
    lx = Vector((1, 0, 0)); lx.rotate(Euler((0, 0, math.radians(yaw))))
    ls = 1 if lx.dot(-Rt) > 0 else -1
    nk = d.world("Neck")
    off = Vector((necks[0].x, 0, 0)); off.rotate(Euler((0, 0, math.radians(yaw))))
    up = nk + F * 0.24 + Vector((0, 0, -0.03)) - off
    key_obj(sw, 1, up + Vector((0, 0, 0.012)), (0, 0, yaw)); key_obj(sw, n, up + Vector((0, 0, 0.02)), (0, 0, yaw))
    sleeves(piv, 1, 50)
    gl = empty(f"swgripL{name}", (0, 0, 0)); gl.parent = sw; gl.location = (ls * 0.3, 0.03, -0.035)
    gr = empty(f"swgripR{name}", (0, 0, 0)); gr.parent = sw; gr.location = (-ls * 0.38, 0.03, -0.035)
    d.ik("LeftForeArm", gl, chain=2); d.ik("RightForeArm", gr, chain=2)
    fingers(d, "Left", [(1, 70, 45)]); fingers(d, "Right", [(1, 70, 45)])
    yarn_on_seat(d, sw, n, ls, name)
    return sw


@shot
def sh07():
    """Anything? asks Dale. - your point of view, looking up at him: his eyebrows shoot up, his eyes light up, he
    leans in... and holds the two-neck sweater up against himself again, the empty neck hole for you."""
    n = frames_of("sh07")
    dale_room(door_down=True)
    f_up = at("sh07", 15.30)
    d = dale(in_heels=False)
    LEANIN = merge(SIT_D, {"lowerback": {"rx": 10}, "lowerneck": {"rx": 4}, "upperneck": {"rx": 2}})
    seat_on(d, (living.DALE_SEAT.x, living.DALE_SEAT.y), living.SEAT_Z, rot_z=0.0,
            seq=[(1, SIT_D), (5, SIT_D), (14, LEANIN), (n, LEANIN)], n=n)
    sweater_offer(d, n, f_up)
    face(d, 1, dict(SMUG, mouthSmileLeft=0.4, mouthSmileRight=0.4))
    face(d, 3, dict(EAGER, eyeWideLeft=1.0, eyeWideRight=1.0, browInnerUp=0.9, jawOpen=0.0))
    face(d, f_up + 4, dict(EAGER, eyeWideLeft=0.8, eyeWideRight=0.8, browInnerUp=1.0, jawOpen=0.0))
    say(d, "sh07", 14.6, 15.2, amp=1.1)
    _update()
    hd = d.world("Head"); F = fwd_of(d)
    eye_you = Vector((YOU_KNEEL.x + 0.03, YOU_KNEEL.y + 0.05, 1.2))
    c0 = eye_you + (hd - eye_you) * 0.1; c1 = eye_you + (hd - eye_you) * 0.18
    tg = hd + Vector((0, 0, -0.13))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg + Vector((0, 0, -0.04))))
    look_keys(d, cam_eye(cam), [(1, 0.85)])
    face_light(cam, energy=10, size=1.0)
    return n


@shot
def sh08():
    """Except spooning. - you, still on your knees: arms folded, a firm shake of the head."""
    n = frames_of("sh08")
    dale_room(door_down=True)
    y = you(tuple(YOU_KNEEL), rot_z=180.0)
    B = merge(KNEEL, {"lowerback": {"rx": -6}, "lowerneck": {"rx": 2}, "upperneck": {"rx": 0}})
    keys = [(1, B)]
    for k, f in enumerate(range(5, n - 4, 5)):
        keys.append((f, merge(B, {"lowerneck": {"rx": 2, "ry": 16 if k % 2 == 0 else -16}, "upperneck": {"rx": 0, "ry": 12 if k % 2 == 0 else -12}})))
    keys.append((n, B))
    pose_seq(y, keys, n)
    plant_low(y, [1, n])
    arms_crossed(y)
    face(y, 1, FIRM); face(y, n, dict(FIRM, browDownLeft=1.0, browDownRight=1.0))
    say(y, "sh08", 16.4, 17.4)
    _update()
    hd = y.world("Head"); F = fwd_of(y); Rt = right_of(y)
    c0 = hd + F * 0.85 + Rt * 0.22 + Vector((0, 0, 0.05)); c1 = hd + F * 0.74 + Rt * 0.2 + Vector((0, 0, 0.05))
    cam = Cam(lens=34, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.16))))
    cam.key(1, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.16))))
    cam.key(n, loc=tuple(c1), target=tuple(hd + Vector((0, 0, -0.15))))
    look_keys(y, cam_eye(cam), [(1, 0.7)])
    face_light(cam, energy=11, size=1.0)
    return n


@shot
def sh09():
    """Then I didn't do anything. - Dale, offended: arms folded, chin up, he turns his head away with a pout."""
    n = frames_of("sh09")
    dale_room(door_down=True)
    d = dale(in_heels=False)
    seat_on(d, (living.DALE_SEAT.x, living.DALE_SEAT.y), living.SEAT_Z, rot_z=0.0,
            seq=[(1, SIT_D), (4, SIT_D), (11, TURN_AWAY), (n, TURN_AWAY)], n=n)
    arms_crossed(d)
    face(d, 1, dict(POUT, eyeBlinkLeft=0.2, eyeBlinkRight=0.2)); face(d, 10, POUT); face(d, n, dict(POUT, mouthPucker=0.9))
    say(d, "sh09", 17.7, 18.8, amp=0.8)
    _update()
    hd = d.world("Head"); F = fwd_of(d); Rt = right_of(d)
    eye_you = Vector((YOU_KNEEL.x + 0.03, YOU_KNEEL.y + 0.05, 1.2))
    c0 = eye_you + (hd - eye_you) * 0.2; c1 = eye_you + (hd - eye_you) * 0.26
    tg = hd + Vector((0, 0, -0.17))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    face_light(cam, energy=10, size=1.0)
    return n


CRACK = Vector((living.DALE_COUCH.x + 0.12, living.DALE_COUCH.y + 0.168, living.SEAT_Z - 0.012))   # phone in the cushions
TURN_AWAY = merge(SIT_D, {"lowerneck": {"rx": 6, "ry": -30}, "upperneck": {"rx": 2, "ry": -26}, "lowerback": {"rx": -10}})
# (sh09's offended head turn, chin up - toward his right, the side the phone is on; sh10 starts from it)


def phone_in_crack(name="gfphone"):
    """Her phone wedged upright in the crack behind the middle seat cushion, screen forward and a little up, only its
    top sticking out; returns the phone root."""
    ph = her_phone(name)
    ph.location = CRACK
    orient(ph, (0.1, -0.96, 0.27), (0.0, 0.27, 0.96))
    return ph


def ring_glow(name, p, n, f0, energy=6.0):
    """The lit screen glowing out of the crack in the ring bursts (a small cool light)."""
    L = point(name, tuple(p), energy=energy, color=(0.85, 0.92, 1.0), radius=0.03)
    live = ring_frames(f0, n)
    for f in range(1, n + 1):
        L.data.energy = energy if f in live else energy * 0.35
        L.data.keyframe_insert("energy", frame=f)
    return L


@shot
def sh10():
    """Suddenly, her phone rings... - Dale sulking, arms folded: a buzz from the couch cushion right beside him - the
    cushion shakes, light leaks out of the crack, vibration marks; Dale freezes, only his eyes slide toward it, and a
    big sweat drop pops out."""
    n = frames_of("sh10")
    info = dale_room(door_down=True)
    f0 = at("sh10", 19.50)
    d = dale(in_heels=False)
    LOOKDOWN = merge(SIT_D, {"lowerneck": {"rx": 22, "ry": -24}, "upperneck": {"rx": 18, "ry": -20}, "lowerback": {"rx": -6}})
    seat_on(d, (living.DALE_SEAT.x, living.DALE_SEAT.y), living.SEAT_Z, rot_z=0.0,
            seq=[(1, TURN_AWAY), (f0 + 5, TURN_AWAY), (f0 + 13, LOOKDOWN), (n, LOOKDOWN)], n=n)   # (as sh09 ends)
    arms_crossed(d)
    sweater_on_seat(x=living.DALE_COUCH.x - 0.86)
    ph = phone_in_crack()
    for nm in ("dcouch_seat1", "dcouch_back1"):
        o = bpy.data.objects.get(nm)
        if o:
            jitter(o, n, f0, amp=0.004, seed=hash(nm) % 97)
    jitter(ph, n, f0, amp=0.003, seed=11)
    ring_glow("glow10", CRACK + Vector((0, -0.05, 0.08)), n, f0)
    face(d, 1, POUT); face(d, f0 + 2, dict(POUT, eyeWideLeft=0.6, eyeWideRight=0.6, eyeBlinkLeft=0.0, eyeBlinkRight=0.0))
    face(d, f0 + 12, NERVOUS); face(d, n, dict(NERVOUS, eyeWideLeft=1.0, eyeWideRight=1.0))
    sweat(d, f0 + 14, n, side=-1)
    _update()
    hd = d.world("Head")
    eye_you = Vector((YOU_KNEEL.x - 0.12, YOU_KNEEL.y + 0.05, 1.12))
    c0 = eye_you + (hd - eye_you) * 0.05; c1 = eye_you + (hd - eye_you) * 0.12
    pts = [(hd, 0.5), (CRACK, 0.5)]
    cam = Cam(lens=27, loc=tuple(c0), target=tuple(aim_between(c0, pts)))
    cam.key(1, loc=tuple(c0), target=tuple(aim_between(c0, pts)))
    cam.key(n, loc=tuple(c1), target=tuple(aim_between(c1, pts)))
    buzz("buzz10", CRACK + Vector((0, -0.02, 0.07)), cam, n, f0, r0=0.07, gap=0.035)
    look_keys(d, empty("look10", CRACK + Vector((0, 0, 0.1))), [(1, 0.0), (f0 + 5, 0.0), (f0 + 13, 0.5)])
    face_light(cam, energy=9, size=1.2)
    return n


@shot
def sh11():
    """inside his couch. - close on the crack behind the seat cushion: her phone is wedged in there, buzzing, its
    screen glowing; Dale's hand darts in and yanks it out."""
    n = frames_of("sh11")
    dale_room(door_down=True)
    d = dale(in_heels=False)
    seat_on(d, (living.DALE_SEAT.x, living.DALE_SEAT.y), living.SEAT_Z, rot_z=0.0, over=SIT_D)
    ph = phone_in_crack()
    fg = at("sh11", 22.30)                                       # the grab, after "couch"
    for nm in ("dcouch_seat1", "dcouch_back1"):
        o = bpy.data.objects.get(nm)
        if o:
            jitter(o, fg, 1, amp=0.004, seed=hash(nm) % 97)
    ring_glow("glow11", CRACK + Vector((0, -0.05, 0.08)), n, 1)
    _update()
    F = fwd_of(d); Rt = right_of(d); hp = d.world("Hips")
    out = hp + Rt * 0.3 + F * 0.25 + Vector((0, 0, 0.28))          # pulled up to his right, in front of the chest
    nrm0, up0 = Vector((0.1, -0.96, 0.27)), Vector((0.0, 0.27, 0.96))
    key_orient(ph, 1, CRACK, nrm0, up0)
    jit = random.Random(4)
    for f in range(2, fg):                                       # buzzing in the crack until he grabs it
        live = f in ring_frames(1, fg)
        off = Vector((jit.uniform(-1, 1), 0, jit.uniform(-0.5, 0.5))) * (0.003 if live else 0.0)
        key_orient(ph, f, CRACK + off, nrm0, up0)
    key_orient(ph, fg, CRACK + Vector((0, 0, 0.01)), nrm0, up0)
    key_orient(ph, fg + 7, out, -F + Vector((0, 0, 0.3)), Vector((0, 0, 1)))
    key_orient(ph, n, out + Vector((0, 0, 0.02)), -F + Vector((0, 0, 0.3)), Vector((0, 0, 1)))
    gp = empty("phonegrip11", (0, 0, 0)); gp.parent = ph; gp.location = (0.0, 0.05, -0.012)   # behind the top half
    _update(fg)
    c = d.ik("RightForeArm", gp, chain=2)
    c.influence = 0.0; c.keyframe_insert("influence", frame=1); c.keyframe_insert("influence", frame=fg - 7)
    c.influence = 1.0; c.keyframe_insert("influence", frame=fg - 1)
    fingers(d, "Right", [(1, 20, 10), (fg - 2, 20, 10), (fg, 70, 40)])
    _update()
    cp = CRACK + Vector((-0.3, -0.5, 0.2)); tg = CRACK + Vector((0.07, 0, 0.03))
    cam = Cam(lens=38, loc=tuple(cp), target=tuple(tg))
    cam.key(1, loc=tuple(cp), target=tuple(tg)); cam.key(n, loc=tuple(cp + Vector((0.05, 0.06, 0.04))), target=tuple(tg + Vector((0.05, 0, 0.1))))
    buzz("buzz11", CRACK + Vector((0, -0.02, 0.07)), cam, fg, 1, r0=0.06, gap=0.03)
    face_light(cam, energy=6, size=1.0)
    return n


def phone_hold(d, ph, side="Right", grip_local=(0.0, -0.035, -0.012), name=None):
    """A hand holds the phone from behind (palm on its back), riding with it."""
    gp = empty(name or f"phgrip_{side}", (0, 0, 0)); gp.parent = ph; gp.location = grip_local
    d.ik(f"{side}ForeArm", gp, chain=2)
    fingers(d, side, [(1, 72, 45)])
    return gp


@shot
def sh12():
    """That's my phone, says Dale. - Dale clutches the phone to his chest with both hands, a huge nervous smile, eyes
    darting, the sweat drop sliding down."""
    n = frames_of("sh12")
    dale_room(door_down=True)
    d = dale(in_heels=False)
    seat_on(d, (living.DALE_SEAT.x, living.DALE_SEAT.y), living.SEAT_Z, rot_z=0.0,
            over=merge(SIT_D, {"lowerback": {"rx": -12}, "lowerneck": {"rx": 14}}))
    _update()
    F = fwd_of(d); Rt = right_of(d); ch_ = d.world("Spine1")
    ph = her_phone("gfphone")
    p0 = ch_ + F * 0.2 + Vector((0, 0, 0.12))
    key_orient(ph, 1, p0 + F * 0.05, -F, Vector((0, 0, 1)))       # screen against his chest
    key_orient(ph, 6, p0, -F, Vector((0, 0, 1)))
    key_orient(ph, n, p0 + Vector((0, 0, 0.01)), -F, Vector((0, 0, 1)))
    for side, sg in (("Right", 1), ("Left", -1)):                  # both hands over it
        gp = empty(f"clutch12{side}", (0, 0, 0)); gp.parent = ph; gp.location = (sg * 0.05, -0.01, 0.03)
        d.ik(f"{side}ForeArm", gp, chain=2)
        fingers(d, side, [(1, 60, 30)])
    face(d, 1, NERVOUS); face(d, n, dict(NERVOUS, mouthSmileLeft=0.95, mouthSmileRight=0.95))
    blink(d, [13, 35])                                             # (blinks as the eyes dart: nervous)
    say(d, "sh12", 22.95, 23.6, amp=0.8)
    sweat(d, 1, n, side=-1, pop=False, slide=0.02)                # (still there from sh10, sliding down)
    _update()
    hd = d.world("Head")
    eye_you = Vector((YOU_KNEEL.x + 0.02, YOU_KNEEL.y + 0.05, 1.18))
    c0 = eye_you + (hd - eye_you) * 0.22; c1 = eye_you + (hd - eye_you) * 0.3
    tg = hd + Vector((0, 0, -0.2))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    look_keys(d, cam_eye(cam), [(1, 0.4), (14, 0.0), (24, 0.5), (36, 0.0), (n, 0.4)])
    look_keys(d, empty("look12", hd + Rt * 0.8 + F * 0.4), [(1, 0.0), (14, 0.6), (24, 0.0), (36, 0.6), (n, 0.0)])
    face_light(cam, energy=10, size=1.0)
    return n


@shot
def sh13():
    """Her face is on the screen. - insert: the phone in Dale's hand, held up to us: her lock-screen selfie, the
    clock, "Mom - incoming call"; a slow push in."""
    n = frames_of("sh13")
    dale_room(door_down=True)
    d = dale(in_heels=False)
    seat_on(d, (living.DALE_SEAT.x, living.DALE_SEAT.y), living.SEAT_Z, rot_z=0.0, over=SIT_D)
    _update()
    F = fwd_of(d); Rt = right_of(d); ch_ = d.world("Spine1")
    ph = her_phone("gfphone")
    p = ch_ + F * 0.36 + Rt * 0.06 + Vector((0, 0, 0.16))
    key_orient(ph, 1, p, F + Vector((0, 0, 0.12)), Vector((0, 0, 1)))
    key_orient(ph, n, p + Vector((0, 0, 0.01)), F + Vector((0, 0, 0.12)), Vector((0, 0, 1)))
    phone_hold(d, ph, "Right", grip_local=(0.0, -0.03, -0.02))
    _update()
    sc = ph.matrix_world.translation
    nrm = (F + Vector((0, 0, 0.12))).normalized()
    c0 = sc + nrm * 0.42 + Vector((0, 0, 0.02)); c1 = sc + nrm * 0.3 + Vector((0, 0, 0.015))
    cam = Cam(lens=40, loc=tuple(c0), target=tuple(sc))
    cam.key(1, loc=tuple(c0), target=tuple(sc)); cam.key(n, loc=tuple(c1), target=tuple(sc + Vector((0, 0, 0.005))))
    face_light(cam, energy=5, size=0.8)
    return n


@shot
def sh14():
    """We look alike. - Dale holds the phone up beside his face, cheek to cheek with her photo, and beams."""
    n = frames_of("sh14")
    dale_room(door_down=True)
    d = dale(in_heels=False)
    seat_on(d, (living.DALE_SEAT.x, living.DALE_SEAT.y), living.SEAT_Z, rot_z=0.0,
            over=merge(SIT_D, {"lowerneck": {"rx": 14, "rz": -8}, "upperneck": {"rx": 12, "rz": -6}}))
    _update()
    F = fwd_of(d); Rt = right_of(d); hd = d.world("Head")
    ph = her_phone("gfphone")
    p = hd + Rt * 0.15 + F * 0.07 + Vector((0, 0, -0.01))
    key_orient(ph, 1, p + Vector((0, 0, -0.03)) + Rt * 0.02, F - Rt * 0.15, Vector((0, 0, 1)))
    key_orient(ph, 5, p, F - Rt * 0.15, Vector((0, 0, 1)))
    key_orient(ph, n, p + Vector((0, 0, 0.005)), F - Rt * 0.15, Vector((0, 0, 1)))
    phone_hold(d, ph, "Right", grip_local=(0.0, -0.045, -0.02))
    face(d, 1, GRIN_WIDE); face(d, n, dict(GRIN_WIDE, eyeWideLeft=0.6, eyeWideRight=0.6))
    say(d, "sh14", 26.7, 27.6, amp=0.7)
    _update()
    mid = hd + Rt * 0.08 + Vector((0, 0, -0.02))
    c0 = mid + F * 0.95 + Vector((0, 0, 0.0)); c1 = mid + F * 0.85
    cam = Cam(lens=34, loc=tuple(c0), target=tuple(mid))
    cam.key(1, loc=tuple(c0), target=tuple(mid)); cam.key(n, loc=tuple(c1), target=tuple(mid))
    look_keys(d, cam_eye(cam), [(1, 0.9)])
    face_light(cam, energy=10, size=1.0)
    return n


@shot
def sh15():
    """And he's wearing her high heels. - on Dale's nervous face, then the camera tilts and cranes down... to his
    feet: hot-pink stilettos; he gives one heel a little tap."""
    n = frames_of("sh15")
    dale_room(door_down=True)
    d = dale()
    TAP = merge(SIT_D, {"rfoot": {"rx": 40}, "rtibia": {"rx": 74}})
    ft = at("sh15", 29.15)
    seat_on(d, (living.DALE_SEAT.x, living.DALE_SEAT.y), living.SEAT_Z, rot_z=0.0,
            seq=[(1, SIT_D), (ft, SIT_D), (ft + 3, TAP), (ft + 6, SIT_D), (ft + 9, TAP), (ft + 12, SIT_D), (n, SIT_D)], n=n)
    stilettos(d)
    _update()
    thigh_hands(d)
    face(d, 1, NERVOUS); blink(d, [10])
    sweat(d, 1, n, side=-1)
    _update()
    hd = d.world("Head"); F = fwd_of(d); Rt = right_of(d)
    feet = (d.world("LeftFoot") + d.world("RightFoot")) / 2
    eye_you = Vector((YOU_KNEEL.x + 0.05, YOU_KNEEL.y + 0.05, 1.15))
    c0 = eye_you + (hd - eye_you) * 0.2
    c1 = feet + F * 0.75 - Rt * 0.3 + Vector((0, 0, 0.18))
    f_tilt0, f_tilt1 = at("sh15", 28.0), at("sh15", 28.95)
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.12))))
    cam.key(1, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.12))))
    cam.key(f_tilt0, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.13))))
    cam.key(f_tilt1, loc=tuple(c1), target=tuple(feet + Vector((0, 0, 0.02))))
    cam.key(n, loc=tuple(c1 + F * -0.06), target=tuple(feet + Vector((0, 0, 0.02))))
    look_keys(d, cam_eye(cam), [(1, 0.6)])
    face_light(cam, energy=9, size=1.2)
    return n


@shot
def sh16():
    """I'm a size six now. - Dale stretches one leg out to show off the shoe, toe pointed, turning his foot this way
    and that, proud as can be."""
    n = frames_of("sh16")
    dale_room(door_down=True)
    d = dale()
    SHOW = merge(SIT_D, {"rfemur": {"rx": -118, "ry": 15, "rz": 6}, "rtibia": {"rx": 22}, "rfoot": {"rx": 58},
                         "lowerback": {"rx": -14}, "lowerneck": {"rx": 26}})
    TWIST_A = merge(SHOW, {"rfemur": {"rx": -118, "ry": 24, "rz": 6}})
    TWIST_B = merge(SHOW, {"rfemur": {"rx": -118, "ry": 6, "rz": 6}})
    seat_on(d, (living.DALE_SEAT.x, living.DALE_SEAT.y), living.SEAT_Z, rot_z=0.0,
            seq=[(1, SIT_D), (3, SIT_D), (11, SHOW), (19, TWIST_A), (27, TWIST_B), (35, SHOW), (n, SHOW)], n=n)
    stilettos(d)
    _update()
    thigh_hands(d, sides=("Left",), along=0.36, up=0.09)     # (he leans back to show the shoe)
    _update()
    hp = d.world("Hips"); F = fwd_of(d); Rt = right_of(d)
    hand = hp + Rt * 0.25 + Vector((0, 0, 0.42)) + F * 0.12               # right hand up by his face: "ta-da"
    grip(d, "Right", hand, reach=0.0, name="tada16")
    fingers(d, "Right", [(1, 10, 5)])
    face(d, 1, NERVOUS); face(d, 8, PROUD); face(d, n, dict(PROUD, mouthSmileLeft=0.95, mouthSmileRight=0.95))
    sweat(d, 1, n, side=-1, pop=False, gone=11)                   # (sh15's sweat drop melts as he turns proud)
    say(d, "sh16", 29.85, 30.95, amp=0.8)
    _update(20)
    rf = d.world("RightFoot")
    _update()
    look_keys(d, empty("look16", rf + Vector((0, 0, 0.05))), [(1, 0.0), (8, 0.0), (14, 0.7), (30, 0.7), (36, 0.0)])
    mid = (hp + rf) / 2 + Vector((0, 0, 0.25))
    c0 = mid + F * 1.85 - Rt * 0.55 + Vector((0, 0, 0.05)); c1 = mid + F * 1.7 - Rt * 0.5 + Vector((0, 0, 0.05))
    cam = Cam(lens=26, loc=tuple(c0), target=tuple(mid))
    cam.key(1, loc=tuple(c0), target=tuple(mid)); cam.key(n, loc=tuple(c1), target=tuple(mid))
    look_keys(d, cam_eye(cam), [(1, 0.0), (30, 0.0), (37, 0.8)])
    face_light(cam, energy=9, size=1.3)
    return n


# ============================================================================ the notebook
NB_W, NB_H = 0.19, 0.247                                # page size (1000 x 1300 images)
NB_ROOT = Vector((living.DALE_TABLE.x + 0.43, living.DALE_TABLE.y - 0.03, 0.4425))   # spine, at the table's right end
NB_YAW = 90.0                                           # pages open toward +Y; the page tops point -X (away from you)
YOU_TABLE = Vector((0.30, NB_ROOT.y - 0.05, 0.0))       # on your knees at the end of the coffee table, facing -X
LEAVES = (("nb_schedule.png", "nb_fill1.png"), ("nb_address.png", "nb_fill2.png"), ("nb_drawing.png", "nb_fill3.png"),
          ("nb_fill4.png", "nb_fill5.png"), ("nb_fill0.png", "nb_fill2.png"))
# (leaf 2's back is the grocery list - "yarn, more yarn, high heels (size 6), snacks" - it goes by in the riffle)


def _page(name, img, x, z, back=False):
    return decal(name, dc(img), NB_W - 0.004, (x, 0, z), rot=(0, 180, 0) if back else (0, 0, 0), rough=0.75)


def notebook(name="nbk", loc=None, yaw=NB_YAW):
    """Dale's pink notebook lying on a surface. Origin: the middle of the spine on the surface; closed, its pages
    lie on the +x side (local), the page tops toward +y, the cover up (+z). The cover and the leaves turn about the
    spine to the -x side (flip_leaf). Returns (root, cover pivot, leaf pivots, right-hand stack heights)."""
    root = empty(name, tuple(loc if loc is not None else NB_ROOT)); root.rotation_euler = (0, 0, math.radians(yaw))
    pinkm = nb._mat("nbpink", lambda: mat_flat("ep25_nbpink", (0.93, 0.42, 0.62), rough=0.55))
    paper = nb._mat("nbpaper", lambda: mat_flat("ep25_nbpaper", (0.97, 0.95, 0.9), rough=0.9))
    W, H = NB_W, NB_H
    box(f"{name}_back", (W + 0.008, H + 0.01, 0.003), (W / 2, 0, 0.0015), pinkm, bevel=0.0012).parent = root
    box(f"{name}_block", (W - 0.004, H - 0.004, 0.0062), (W / 2 + 0.001, 0, 0.0061), paper).parent = root
    _page(f"{name}_last", "nb_mission.png", W / 2, 0.0094).parent = root
    N = len(LEAVES)
    zr = [0.0098 + (N - 1 - i) * 0.0007 for i in range(N)]
    leaves = []
    for i, (fr, bk) in enumerate(LEAVES):
        pv = empty(f"{name}_leaf{i}", (0, 0, zr[i])); pv.parent = root; pv.rotation_mode = "XYZ"
        _page(f"{name}_leaf{i}f", fr, W / 2, 0.0002).parent = pv
        _page(f"{name}_leaf{i}b", bk, W / 2, -0.0002, back=True).parent = pv
        leaves.append(pv)
    cv = empty(f"{name}_coverpiv", (0, 0, zr[0] + 0.0022)); cv.parent = root; cv.rotation_mode = "XYZ"
    box(f"{name}_cover", (W + 0.008, H + 0.01, 0.003), (W / 2, 0, 0.0), pinkm, bevel=0.0012).parent = cv
    _page(f"{name}_coverimg", "nb_cover.png", W / 2 + 0.002, 0.0017).parent = cv
    return root, cv, leaves, zr


def _zl(order):
    """Height of a turned-over leaf on the left-hand pile (order 0 = the cover, lying at the bottom)."""
    return 0.0016 if order == 0 else 0.0034 + order * 0.0007


def flip_leaf(pv, f0, f1, order, z_from):
    """Turn a leaf (or the cover) about the spine from the right-hand stack to the left: up over the spine (vertical
    a little after half way) and down onto the left-hand pile."""
    f0 = max(1, f0)
    pv.rotation_euler = (0, 0, 0); pv.keyframe_insert("rotation_euler", frame=f0)
    pv.location.z = z_from; pv.keyframe_insert("location", index=2, frame=f0)
    pv.rotation_euler = (0, math.radians(-100), 0); pv.keyframe_insert("rotation_euler", frame=(f0 + f1) // 2)
    pv.rotation_euler = (0, math.radians(-180), 0); pv.keyframe_insert("rotation_euler", frame=f1)
    pv.location.z = _zl(order); pv.keyframe_insert("location", index=2, frame=f1)


def open_state(cv, leaves, upto):
    """The notebook already open: the cover and leaves [0, upto) turned over to the left (static)."""
    for k, pv in enumerate([cv] + leaves[:upto]):
        pv.rotation_euler = (0, math.radians(-180), 0); pv.location.z = _zl(k)


def page_turner(y, flips, n):
    """Your right hand turns the pages: for each flip (pivot, f0, f1) it reaches the leaf's lower outer corner just
    before, lifts it over the spine and lets go past vertical (the page falls over by itself), then goes back to
    rest on the table beside the book; back-to-back flips hand straight over. Baked into ONE IK target keyed every
    frame (several IK constraints on one arm share a solver tree, and there the low corner stalled 9 cm short).
    The left hand rests at the book's left edge."""
    root = flips[0][0].parent
    rest = empty("turn_rest", (0, 0, 0)); rest.parent = root; rest.location = (NB_W + 0.06, -NB_H / 2 + 0.02, 0.03)
    grips, pres = [], []
    for k, (pv, f0, f1) in enumerate(flips):
        g = empty(f"turn_grip{k}", (0, 0, 0)); g.parent = pv; g.location = (NB_W + 0.03, -NB_H / 2 - 0.05, 0.0)
        grips.append(g)
        let_go = f0 + max(3, int((f1 - f0) * 0.62))
        pres.append((f0 - 6, f0 - 1, let_go, let_go + 5))

    def ramp(f, a, b, c, d):
        if f <= a or f >= d:
            return 0.0
        if f < b:
            return (f - a) / max(1, b - a)
        if f <= c:
            return 1.0
        return (d - f) / max(1, d - c)

    sc = bpy.context.scene
    pts = []
    for f in range(1, n + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        ps = [ramp(f, *pr) for pr in pres]
        tot = sum(ps)
        ws = [p / tot for p in ps] if tot > 1.0 else ps
        p = rest.matrix_world.translation * max(0.0, 1.0 - sum(ws))
        for g, w in zip(grips, ws):
            p = p + g.matrix_world.translation * w
        pts.append(p.copy())
    sc.frame_set(1)
    t = empty("turn_hand", tuple(pts[0]))
    for f, p in enumerate(pts, 1):
        t.location = p; t.keyframe_insert("location", frame=f)
    y.ik("RightForeArm", t, chain=3)          # (with the collarbone: the corner is right under the shoulder)
    hold = empty("turn_hold", (0, 0, 0)); hold.parent = root; hold.location = (-NB_W - 0.04, -NB_H / 2 + 0.04, 0.025)
    y.ik("LeftForeArm", hold, chain=2)
    fingers(y, "Right", [(1, 25, 15)]); fingers(y, "Left", [(1, 20, 10)])


SEIZA = merge(KNEEL, {"lfemur": {"rx": -70, "ry": -15, "rz": -16}, "rfemur": {"rx": -70, "ry": 15, "rz": 6},
                      "ltibia": {"rx": 158}, "rtibia": {"rx": 158}, "lfoot": {"rx": 80}, "rfoot": {"rx": 80}})
# (sitting back on the heels: thighs sloping forward under the coffee table, shins flat on the floor - the upright
# kneel left the shoulders too high for the arms to reach the low table; the legs are hidden by the table top)
KNEEL_READ = merge(SEIZA, {"lowerback": {"rx": 20}, "upperback": {"rx": 8}, "lowerneck": {"rx": 28}, "upperneck": {"rx": 22}})


def reader(n, seq=None):
    """You on your knees at the end of the coffee table, leaning over the notebook (facing -X)."""
    y = you(tuple(YOU_TABLE), rot_z=-90.0)
    if seq:
        pose_seq(y, seq, n)
    else:
        pose(y, KNEEL_READ)
    plant_low(y, [1] + ([f for f, _ in seq] if seq else []))
    return y


PAGE_DIR = (-0.08, 0.2, 0.98)      # page camera direction from the page, notebook space (x your right, y page tops):
# almost straight down, from just past the page tops - over your shoulder, your arm filled 56-94% of the frame
PAGE_TY = 0.06                      # where on the page it aims (notebook y: 0 = the middle, + toward the tops; your
# head leaning over the book stays below the frame)


def page_cam(n, push=0.0, page="right", lens=70, f_push=None, push_ty=None):
    """Almost straight down onto the open notebook from just past the page tops (a long lens): the right-hand page
    filling the frame, or the whole spread; your hand comes in from the bottom right. Image up = the page tops.
    push_ty: the push-in ends aimed at that page height (notebook y) instead."""
    _update()
    M = bpy.data.objects["nbk"].matrix_world
    if page == "right":
        tl = Vector((NB_W * 0.5, PAGE_TY, 0.012)); half_w = NB_W * 0.5 / 0.84
    else:
        tl = Vector((0.0, -0.004, 0.012)); half_w = NB_W / 0.86
    tgt = M @ tl
    dist = half_w / (10.125 / lens)
    c0 = tgt + (M.to_3x3() @ Vector(PAGE_DIR).normalized()) * dist
    tg1 = tgt if push_ty is None else M @ Vector((tl.x, push_ty, tl.z))
    c1 = tg1 + (c0 - tgt) * (1.0 - push)
    cam = Cam(lens=lens, loc=tuple(c0), target=tuple(tgt))
    cam.key(f_push or 1, loc=tuple(c0), target=tuple(tgt)); cam.key(n, loc=tuple(c1), target=tuple(tg1))
    cam_up(cam, M.to_3x3() @ Vector((0, 1, 0)), f=1)           # the page tops up in the frame
    face_light(cam, energy=3, size=0.8)
    return cam, tgt


def cam_up(cam, up, f=None, constant=False):
    """The camera's image-up follows a world direction instead of world Z (Track To takes the target's Z axis)."""
    cam.cam.constraints[0].use_target_z = True
    cam.tgt.rotation_mode = "QUATERNION"
    cam.tgt.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(up).normalized())
    if f:
        cam.tgt.keyframe_insert("rotation_quaternion", frame=f)
        if constant:
            for fc in cam.tgt.animation_data.action.fcurves:
                if fc.data_path == "rotation_quaternion":
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"


def lens_cut(cam, f, l0, l1):
    """A lens change exactly at a cut (constant keys)."""
    cam.cam.data.lens = l0; cam.cam.data.keyframe_insert("lens", frame=max(1, f - 1))
    cam.cam.data.lens = l1; cam.cam.data.keyframe_insert("lens", frame=f)
    for fc in cam.cam.data.animation_data.action.fcurves:
        if fc.data_path == "lens":                     # (the camera object can share this action: leave its moves)
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def glint(name, p, cam, f0, size=0.03):
    """A four-point star twinkle facing the camera (a shine on something important)."""
    m = nb._mat("glint25", lambda: mat_flat("ep25_glint", (1.0, 0.97, 0.85), emit=(1.0, 0.97, 0.85), emit_strength=4.0))
    _update()
    R = cam.cam.matrix_world.col[0].xyz.normalized(); U = cam.cam.matrix_world.col[1].xyz.normalized()
    bm = bmesh.new(); pts = []
    for i in range(8):
        a = math.pi * i / 4; rr = 1.0 if i % 2 == 0 else 0.22
        pts.append(bm.verts.new(tuple((R * math.cos(a) + U * math.sin(a)) * rr)))
    bm.faces.new(pts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); lib.scene().collection.objects.link(o); me.materials.append(m)
    o.location = p; o.visible_shadow = False
    for f, sc in ((1, 0.0), (max(1, f0 - 1), 0.0), (f0 + 3, size), (f0 + 6, size * 0.6), (f0 + 10, 0.0)):
        o.scale = (sc, sc, sc); o.keyframe_insert("scale", frame=f)
    return o


# ============================================================================ shots 17-26
@shot
def sh17():
    """Then you see it. - close on you, still on your knees: something on the coffee table catches your eye - your
    head snaps round toward it (toward us), eyes wide, and the camera rushes in."""
    n = frames_of("sh17")
    dale_room(door_down=True, nb=False)
    notebook()
    ft = at("sh17", 31.95)
    y = you(tuple(YOU_KNEEL), rot_z=180.0)
    B = merge(KNEEL, {"lowerback": {"rx": -4}, "lowerneck": {"rx": 4}, "upperneck": {"rx": 2}})
    T = merge(KNEEL, {"lowerback": {"rx": 2, "ry": 10}, "lowerneck": {"rx": 12, "ry": 32}, "upperneck": {"rx": 10, "ry": 26}})
    pose_seq(y, [(1, B), (ft - 2, B), (ft + 4, T), (n, T)], n)
    plant_low(y, [1, n])
    face(y, 1, dict(BEG, jawOpen=0.1)); face(y, ft, dict(BEG, jawOpen=0.1)); face(y, ft + 4, STUNNED)
    face(y, n, dict(STUNNED, jawOpen=0.45))
    blink(y, [ft + 1])
    _update()
    lk = empty("look17", NB_ROOT + Vector((0, 0.1, 0.05)))
    look_keys(y, lk, [(1, 0.0), (ft - 1, 0.0), (ft + 4, 0.6)])
    _update(n)
    hd = y.world("Head")
    _update()
    to_nb = (NB_ROOT - hd); to_nb.z = 0; to_nb.normalize()
    c0 = hd + to_nb * 0.95 + Vector((0, 0, -0.04)); c1 = hd + to_nb * 0.42 + Vector((0, 0, -0.02))
    tg = hd + Vector((0, 0, -0.05))
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(ft + 2, loc=tuple(c0), target=tuple(tg))
    cam.key(ft + 9, loc=tuple(c1), target=tuple(tg)); cam.key(n, loc=tuple(c1 + (tg - c1) * 0.06), target=tuple(tg))
    face_light(cam, energy=10, size=1.0)
    return n


@shot
def sh18():
    """His notebook. - across the coffee table from your side: a pink notebook - DALE'S NOTEBOOK, TOP SECRET, DO NOT
    READ!!! - the camera creeps in; a little glint."""
    n = frames_of("sh18")
    dale_room(door_down=True, nb=False)
    root, cv, leaves, zr = notebook()
    _update()
    M = root.matrix_world
    ctr = M @ Vector((NB_W / 2, 0, 0.012))
    back = M.to_3x3() @ Vector((0, -1, 0))
    c0 = ctr + back * 0.45 + Vector((0, 0, 0.38)); c1 = ctr + back * 0.31 + Vector((0, 0, 0.27))
    cam = Cam(lens=34, loc=tuple(c0), target=tuple(ctr))
    cam.key(1, loc=tuple(c0), target=tuple(ctr)); cam.key(n, loc=tuple(c1), target=tuple(ctr))
    glint("glint18", M @ Vector((NB_W * 0.86, NB_H * 0.38, 0.02)), cam, at("sh18", 33.2), size=0.028)
    face_light(cam, energy=5, size=1.0)
    return n


@shot
def sh19():
    """Page one: her schedule. - your view down at the notebook: your hand flips the cover open - HER SCHEDULE, hour by
    hour, her photo circled in red, "dinner with YOU (ugh)" - and the camera leans in."""
    n = frames_of("sh19")
    dale_room(door_down=True, nb=False)
    root, cv, leaves, zr = notebook()
    f0, f1 = at("sh19", 34.20), at("sh19", 34.64)
    flip_leaf(cv, f0, f1, 0, zr[0] + 0.0022)
    y = reader(n)
    page_turner(y, [(cv, f0, f1)], n)
    page_cam(n, push=0.16, f_push=f1)
    return n


@shot
def sh20():
    """Page two: her address. - the next page: HER ADDRESS - a map from Dale's house to hers, 42 Maple Street,
    "8 min", "bring snacks"."""
    n = frames_of("sh20")
    dale_room(door_down=True, nb=False)
    root, cv, leaves, zr = notebook()
    open_state(cv, leaves, 0)
    f0, f1 = at("sh20", 36.10), at("sh20", 36.52)
    flip_leaf(leaves[0], f0, f1, 1, zr[0])
    y = reader(n)
    page_turner(y, [(leaves[0], f0, f1)], n)
    page_cam(n, push=0.16, f_push=f1)
    return n


@shot
def sh21():
    """Page three: a drawing of you and Dale, spooning. - the next page: a crayon drawing - Dale and you in bed,
    spooning, hearts everywhere, ME + YOU 4EVER - the camera pushes in... and on "spooning", your face: horror."""
    n = frames_of("sh21")
    dale_room(door_down=True, nb=False)
    root, cv, leaves, zr = notebook()
    open_state(cv, leaves, 1)
    f0, f1 = at("sh21", 38.18), at("sh21", 38.60)
    flip_leaf(leaves[1], f0, f1, 2, zr[1])
    fs = at("sh21", 40.86)
    RECOIL = merge(SEIZA, {"lowerback": {"rx": -2}, "upperback": {"rx": 0}, "lowerneck": {"rx": 6}, "upperneck": {"rx": 4}})
    y = reader(n, seq=[(1, KNEEL_READ), (fs - 1, KNEEL_READ), (fs + 3, RECOIL), (n, RECOIL)])
    page_turner(y, [(leaves[1], f0, f1)], n)
    face(y, 1, STUNNED); face(y, fs - 1, STUNNED)
    face(y, fs + 1, dict(GROSSED, jawOpen=0.3)); face(y, n, dict(GROSSED, jawOpen=0.4, eyeWideLeft=0.8, eyeWideRight=0.8))
    cam, tgt = page_cam(fs - 1, push=0.42, f_push=f1, push_ty=-0.004)     # (in on the middle of the drawing)
    _update(fs + 3)
    hd = y.world("Head"); F = fwd_of(y); Rt = right_of(y)
    _update()
    cf = hd + F * 0.62 - Rt * 0.1 + Vector((0, 0, -0.06))                # cut: your face, from across the table
    tf = hd + Vector((0, 0, -0.04))
    cut_cam(cam, fs, cf, tf)
    lens_cut(cam, fs, 70, 34)
    cam_up(cam, (0, 0, 1), f=fs, constant=True)
    cam.key(n, loc=tuple(cf + (tf - cf) * 0.14), target=tuple(tf))
    look_keys(y, empty("look21", root.matrix_world.translation + Vector((0, 0.1, 0.02))), [(1, 0.6), (fs - 1, 0.6), (fs + 3, 0.0)])
    return n


@shot
def sh22():
    """And the last page says... - your hand riffles on through the pages - the grocery list flicks by - then slowly
    lifts the corner of the very last one (a sliver of red marker shows under it) as the camera creeps in."""
    n = frames_of("sh22")
    dale_room(door_down=True, nb=False)
    root, cv, leaves, zr = notebook()
    open_state(cv, leaves, 2)
    fa = at("sh22", 41.84)
    flip_leaf(leaves[2], fa, fa + 6, 3, zr[2]); flip_leaf(leaves[3], fa + 11, fa + 17, 4, zr[3])
    pv = leaves[4]                                                     # the last leaf: up toward vertical, slowly
    fl = fa + 23
    pv.rotation_euler = (0, 0, 0); pv.keyframe_insert("rotation_euler", frame=fl)
    pv.rotation_euler = (0, math.radians(-16), 0); pv.keyframe_insert("rotation_euler", frame=n)
    y = reader(n)
    page_turner(y, [(leaves[2], fa, fa + 6), (leaves[3], fa + 11, fa + 17), (pv, fl, fl + 2 * (n - fl))], n)
    page_cam(n, push=0.22, f_push=fl)
    return n


@shot
def sh23():
    """Mission complete. - the last page drops: MISSION COMPLETE in big red letters, a green tick, a smiley,
    "finally" - the camera punches in with a jolt."""
    n = frames_of("sh23")
    dale_room(door_down=True, nb=False)
    root, cv, leaves, zr = notebook()
    open_state(cv, leaves, 4)
    pv = leaves[4]
    pv.rotation_euler = (0, math.radians(-16), 0); pv.keyframe_insert("rotation_euler", frame=1)
    pv.location.z = zr[4]; pv.keyframe_insert("location", index=2, frame=1)
    pv.rotation_euler = (0, math.radians(-180), 0); pv.keyframe_insert("rotation_euler", frame=6)
    pv.location.z = _zl(5); pv.keyframe_insert("location", index=2, frame=6)
    y = reader(n)
    page_turner(y, [(pv, -9, 6)], n)
    cam, tgt = page_cam(n)
    c0 = Vector(cam.cam.location)
    _update()
    tw = bpy.data.objects["nbk"].matrix_world @ Vector((NB_W * 0.5, 0.02, 0.012))   # the punch-in: on the words,
    cam.key(5, loc=tuple(c0), target=tuple(tgt))                                       # the whole width kept
    cam.key(10, loc=tuple(tw + (c0 - tgt) * 0.8), target=tuple(tw))
    cam.key(n, loc=tuple(tw + (c0 - tgt) * 0.77), target=tuple(tw))
    cam.shake(9, 16, amp=0.005, freq=0.8, seed=5)
    return n


def notebook_hug(d, n, f_in=6, name="nbk", from_side=None):
    """Dale clutching his notebook (closed) to his chest with both hands, cover out; from_side (a world direction):
    it flies in from there first (snatched)."""
    _update()
    F = fwd_of(d); Rt = right_of(d); ch_ = d.world("Spine1")
    root, cv, leaves, zr = notebook(name, loc=(0, 0, 0), yaw=0.0)
    # local +x (the pages) = up x F = toward Dale's left: the spine on his right, the book centred on his chest
    p = ch_ + F * 0.2 + Vector((0, 0, 0.08)) + Rt * (NB_W / 2)
    up = Vector((0, 0, 1))
    if from_side is not None:
        key_orient(root, 1, p + from_side * 0.7 + Vector((0, 0, -0.05)), F + from_side * 0.5, up)
    key_orient(root, f_in, p, F, up)
    key_orient(root, n, p + Vector((0, 0, 0.008)), F, up)
    for side, lx in (("Right", 0.035), ("Left", NB_W - 0.035)):
        g = empty(f"hug_{side}", (0, 0, 0)); g.parent = root; g.location = (lx, -0.03, 0.035)
        c = d.ik(f"{side}ForeArm", g, chain=2)
        if from_side is not None:
            c.influence = 0.0; c.keyframe_insert("influence", frame=1)
            c.influence = 1.0; c.keyframe_insert("influence", frame=f_in)
        fingers(d, side, [(1, 50, 30)])
    return root


@shot
def sh24():
    """That's my grocery list, says Dale. - Dale snatches the notebook and hugs it to his chest: a huge innocent
    smile, eyes darting, the sweat drop back."""
    n = frames_of("sh24")
    dale_room(door_down=True, nb=False)
    d = dale(in_heels=False)
    seat_on(d, (living.DALE_SEAT.x, living.DALE_SEAT.y), living.SEAT_Z, rot_z=0.0,
            over=merge(SIT_D, {"lowerback": {"rx": -12}, "lowerneck": {"rx": 14}}))
    _update()
    Rt = right_of(d)
    notebook_hug(d, n, f_in=5, from_side=Rt)
    face(d, 1, dict(SHOCK, jawOpen=0.2)); face(d, 6, NERVOUS); face(d, n, dict(NERVOUS, mouthSmileLeft=1.0, mouthSmileRight=1.0))
    blink(d, [15, 39, 57])                                         # (blinks as the eyes dart)
    say(d, "sh24", 45.05, 46.1, amp=0.8)
    sweat(d, 8, n, side=-1)
    _update()
    hd = d.world("Head"); F = fwd_of(d)
    eye_you = Vector((YOU_KNEEL.x + 0.02, YOU_KNEEL.y + 0.05, 1.18))
    c0 = eye_you + (hd - eye_you) * 0.2; c1 = eye_you + (hd - eye_you) * 0.28
    tg = hd + Vector((0, 0, -0.22))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    look_keys(d, cam_eye(cam), [(1, 0.5), (16, 0.0), (28, 0.5), (40, 0.0), (52, 0.5), (58, 0.0)])
    look_keys(d, empty("look24", hd - Rt * 0.9 + F * 0.4), [(1, 0.0), (16, 0.6), (28, 0.0), (40, 0.6), (52, 0.0),
                                                            (58, 0.5)])   # (ends looking away, as sh25 begins)
    face_light(cam, energy=10, size=1.0)
    return n


@shot
def sh25():
    """So... did Dale do it? - a slow push in on Dale, the notebook hugged to his chest, your lipstick-hearted photo on
    the wall behind him; the room dims, his eyes slide to us and the grin creeps up."""
    n = frames_of("sh25")
    dale_room(door_down=True, nb=False)
    d = dale(in_heels=False)
    seat_on(d, (living.DALE_SEAT.x, living.DALE_SEAT.y), living.SEAT_Z, rot_z=0.0,
            over=merge(SIT_D, {"lowerback": {"rx": -10}, "lowerneck": {"rx": 16}}))
    notebook_hug(d, n, f_in=1)
    fd = at("sh25", 48.40)
    face(d, 1, dict(NERVOUS, mouthSmileLeft=1.0, mouthSmileRight=1.0))    # (as sh24 ends)
    face(d, 9, INNOCENT); face(d, fd, dict(INNOCENT, mouthSmileLeft=0.5, mouthSmileRight=0.5))
    sweat(d, 1, n, side=-1, pop=False, gone=fd + 13)              # (sh24's sweat drop - gone as the grin comes)
    face(d, fd + 14, CREEPY_SMILE); face(d, n, dict(CREEPY_SMILE, eyeSquintLeft=0.6, eyeSquintRight=0.6))
    for nm in ("dl_fill", "dl_ceilglow"):                              # the room dims a little
        L = bpy.data.objects.get(nm)
        if L:
            e0 = L.data.energy
            L.data.keyframe_insert("energy", frame=1); L.data.keyframe_insert("energy", frame=fd)
            L.data.energy = e0 * 0.55; L.data.keyframe_insert("energy", frame=n)
    _update()
    hd = d.world("Head"); F = fwd_of(d); Rt = right_of(d)
    c0 = hd + F * 1.25 + Rt * 0.06 + Vector((0, 0, -0.12)); c1 = hd + F * 0.55 + Rt * 0.03 + Vector((0, 0, -0.06))
    tg0 = hd + Vector((0, 0, 0.06)); tg1 = hd + Vector((0, 0, -0.01))
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(tg0))
    cam.key(1, loc=tuple(c0), target=tuple(tg0)); cam.key(n, loc=tuple(c1), target=tuple(tg1))
    look_keys(d, empty("look25", hd - Rt * 0.8 + F * 0.5), [(1, 0.5), (fd - 2, 0.5), (fd + 8, 0.0)])
    look_keys(d, cam_eye(cam), [(1, 0.0), (fd - 2, 0.0), (fd + 8, 0.9)])
    face_light(cam, energy=8, size=1.0)
    return n


YOU_CTA = Vector((0.55, 0.2, 0.0))       # standing between the coffee table and the fallen door, facing the door (-Y)
CROUCH = merge(STAND, {"root": {"rx": 30}, "lfemur": {"rx": -118, "ry": -10, "rz": -14}, "rfemur": {"rx": -118, "ry": 10, "rz": 14},
                       "ltibia": {"rx": 132}, "rtibia": {"rx": 132}, "lowerneck": {"rx": 8}, "upperneck": {"rx": 6}})
CROUCH = merge(CROUCH, {"lfemur": {"rx": -118, "ry": -10, "rz": 6}, "rfemur": {"rx": -118, "ry": 10, "rz": -6}})
# (a deep version of ep24's half-squat HOVER: Dale hunkered down right behind you, out of sight - he is a head taller -
# knees together; the camera sits high enough that his shins and shoes stay below the frame: checked with vischeck)
DALE_BACK = (0.75, 0.42)                 # how far behind you Dale crouches, and where he stands once he has risen
DALE_X = (0.025, 0.13)                   # and how far to his left (over your left shoulder once up)
DALE_RISE = 26                           # frames from crouched to standing
CTA_CAM = dict(dist=1.4, dz=-0.15, tz=-0.13, end_up=0.02)   # the camera: distance in front of your head, its height and
#                                                          # its target's below your head; the tilt up as Dale rises
DALE_HANDS = "steeple"                   # his fingertips together at his chest (a villain's hands)
CARD_POLE = None                         # (lateral, back, down) of a pole target for your elbows, from the chest


def steeple(ch, name):
    """Fingertips together in front of the chest, riding with it (a villain's steepled hands)."""
    _update()
    F = fwd_of(ch); Rt = right_of(ch)
    fol = bone_follower(ch, "Spine1", f"steeple_{name}")
    sp = ch.world("Spine1")
    for side, sg in (("Left", -1), ("Right", 1)):
        grip(ch, side, sp + F * 0.24 + Rt * (0.035 * sg) + Vector((0, 0, 0.04)), parent=fol, reach=0.07,
             name=f"steeple_{name}_{side}")
        fingers(ch, side, [(1, 12, 6)])


@shot
def sh26():
    """Comment YES or NO. Part 2 is up to you. - you, smiling at us, swing up a green YES card... then a red NO card;
    on "Part 2 is up to you", Dale rises slowly from behind you, grinning into the lens over your shoulder - and
    your smile drops: you can feel him there."""
    n = frames_of("sh26")
    dale_room(door_down=True, nb=False)
    y = you(tuple(YOU_CTA), rot_z=0.0)
    fy, fn = at("sh26", 50.02), at("sh26", 50.84)
    fp = at("sh26", 51.70)
    fk = at("sh26", 53.30)                                    # you sense him (after the last word)
    SENSE = merge(STAND, {"lowerneck": {"ry": 8}, "upperneck": {"ry": 6}})
    pose_seq(y, [(1, STAND), (fk, STAND), (fk + 8, SENSE), (n, SENSE)], n)
    floor_feet(y)
    d = dale(tuple(YOU_CTA + Vector((0.0, DALE_BACK[0], 0.0))), rot_z=0.0, in_heels=False)
    fr = min(n - 2, fp + DALE_RISE)
    pose_seq(d, [(1, CROUCH), (fp, CROUCH), (fr, STAND), (n, STAND)], n)
    plant_feet(d, [1, fp] + list(range(fp + 2, fr + 1, 2)) + [n])
    x0, y0 = d.rig.location.x, d.rig.location.y                # (his feet are below the frame: he can drift)
    for f, dx, dy in ((1, DALE_X[0], 0.0), (fp, DALE_X[0], 0.0), (fr, DALE_X[1], DALE_BACK[1] - DALE_BACK[0]),
                      (n, DALE_X[1] + 0.01, DALE_BACK[1] - DALE_BACK[0])):
        d.rig.location.x = x0 + dx; d.rig.keyframe_insert("location", index=0, frame=f)
        d.rig.location.y = y0 + dy; d.rig.keyframe_insert("location", index=1, frame=f)
    if DALE_HANDS == "steeple":
        steeple(d, "26")
    face(d, 1, CREEPY_SMILE); face(d, fr - 4, CREEPY_SMILE); face(d, n, dict(CREEPY_SMILE, eyeWideLeft=0.35, eyeWideRight=0.35))
    blink(d, [fr + 6])
    _update()
    F = fwd_of(y); Rt = right_of(y); sp = y.world("Spine1"); hd = y.world("Head")
    cw = 0.24; chh = cw * 560 / 800
    yawc = math.degrees(math.atan2(F.y, F.x)) + 90.0
    for k, (img, side, sg, f_up) in enumerate((("card_yes.png", "Right", 1, fy), ("card_no.png", "Left", -1, fn))):
        c = decal(f"card{k}", dc(img), cw, (0, 0, 0), rot=(90, 0, 0), rough=0.6)
        lo = sp + F * 0.16 + Rt * (sg * 0.2) + Vector((0, 0, -0.18))         # held low at the waist, tipped back
        hi = sp + F * 0.28 + Rt * (sg * 0.18 + 0.022) + Vector((0, 0, 0.19))  # up beside your face (clear of it, of
        #                                                       # the frame edges and of the captions: checked)
        key_obj(c, 1, lo, (24, 0, yawc)); key_obj(c, max(2, f_up - 6), lo, (24, 0, yawc))
        key_obj(c, f_up, hi + Vector((0, 0, 0.03)), (94, 0, yawc)); key_obj(c, f_up + 4, hi, (90, 0, yawc))
        for j, f in enumerate(range(f_up + 10, n + 1, 12)):
            key_obj(c, f, hi + Vector((0, 0, 0.012 if j % 2 else 0.0)), (90, 0, yawc))
        t = empty(f"cardhand{k}", (0, 0, 0)); t.parent = c; t.location = (0, -chh / 2 + 0.01, -0.03)
        pole = None
        if CARD_POLE:
            a, b_, c_ = CARD_POLE
            pole = empty(f"cardpole{k}", sp + Rt * (sg * a) - F * b_ - Vector((0, 0, c_)))
        y.ik(f"{side}ForeArm", t, chain=2, pole=pole)
        fingers(y, side, [(1, 60, 35)])
    face(y, 1, dict(SMILE, browInnerUp=0.3)); face(y, fy, dict(SMILE, browInnerUp=0.5)); face(y, fk, dict(SMILE, browInnerUp=0.5))
    face(y, fk + 6, dict(UNEASY, eyeWideLeft=0.5, eyeWideRight=0.5)); face(y, n, dict(UNEASY, eyeWideLeft=0.7, eyeWideRight=0.7))
    blink(y, [fn + 2])
    cc = CTA_CAM
    c0 = hd + F * cc["dist"] + Vector((0, 0, cc["dz"])); c1 = hd + F * (cc["dist"] - 0.12) + Vector((0, 0, cc["dz"] + 0.03))
    tg = hd + Vector((0, 0, cc["tz"]))
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg))
    cp = c0 + (c1 - c0) * (fp / n)                            # the camera tilts up with Dale as he rises (his whole
    cam.key(fp, loc=tuple(cp), target=tuple(tg))              # head stays in frame, a head above yours)
    cam.key(fr, loc=tuple(cp + (c1 - cp) * 0.6), target=tuple(tg + Vector((0, 0, cc["end_up"]))))
    cam.key(n, loc=tuple(c1), target=tuple(tg + Vector((0, 0, cc["end_up"] + 0.01))))
    look_keys(y, cam_eye(cam), [(1, 0.85), (fk, 0.85), (fk + 8, 0.3)])
    look_keys(d, cam_eye(cam), [(1, 0.0), (fp + 8, 0.0), (fr - 4, 0.9)])
    face_light(cam, energy=10, size=1.2)
    return n
