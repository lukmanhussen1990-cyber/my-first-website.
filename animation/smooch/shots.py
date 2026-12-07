""""Smooch" shot definitions (stand-alone short, December 2026), in the style of the user's reference video:
realistic MakeHuman people, a dark stadium cinema with red seats, night exteriors and a teal bedroom.
Story (the user's voiceover): a couple starts making out right behind you at the movies. You could turn around or move
seats, but you paid 15 bucks for that seat, so you sit there and take it - every single smooch. When the credits roll
you follow them to the car park and tail their car home. Once they're asleep you sneak into their bedroom, pull up a
chair behind their bed, open a bucket of popcorn and start kissing the back of your hand - loud, wet - until sunrise.
Pipeline: the Larry series' tools (animation/larry: lib, mocap, the episode helpers through episode 28 and the world
modules) with this project's own cast (scripts/build_character.py "Smooch" recipes: sm_guy, sm_bf, sm_gf, sm_ex1-5)
and sets (sets.py)."""
import bpy, bmesh, json, math, os, random, re, sys, importlib.util
from mathutils import Vector, Euler, Matrix, Quaternion
import lib
from lib import (empty, mat_flat, mat_tex, box, plane, decal, cylinder, world_color, sun, area, point, Cam, key_loc,
                 key_rot, key_scale)
import cuts

_HERE = os.path.dirname(os.path.abspath(__file__))
LARRY = os.path.normpath(os.path.join(_HERE, "..", "larry"))
sys.path.insert(0, os.path.join(LARRY, "world"))
import neighborhood as nb  # noqa: E402
import rooms, living, cast, family as fam  # noqa: E402
import sets as cin  # noqa: E402


def _load(modname, folder):
    spec = importlib.util.spec_from_file_location(modname, os.path.join(LARRY, folder, "shots.py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[modname] = m
    spec.loader.exec_module(m)
    return m


ep28 = _load("ep28shots", "ep28")           # the newest Larry episode (its chain: 27, 26, ... 1): every helper
_OWN = {"SHOTS", "FREEZE", "POST", "TWO_D", "shot", "test", "BREATH", "NO_BLINK", "frames_of", "at", "dc", "vo_words",
        "say", "cuts", "lib", "bpy", "bmesh", "json", "math", "os", "random", "re", "sys", "importlib", "Vector", "Euler",
        "Matrix", "Quaternion", "nb", "rooms", "living", "cast", "fam", "cin", "LARRY"}
for _k in dir(ep28):
    if not _k.startswith("__") and _k not in _OWN and not re.fullmatch(r"sh\d+|t_\w+|ep\d+", _k):
        globals()[_k] = getattr(ep28, _k)
ep27, ep26, ep25, ep24, ep23, ep2, ep1 = ep28.ep27, ep28.ep26, ep28.ep25, ep28.ep24, ep28.ep23, ep28.ep2, ep28.ep1
ep12 = sys.modules.get("ep12shots")
ep13 = sys.modules.get("ep13shots")
ep15 = ep23.ep15
ep9 = ep23.ep9


def _find(name):
    """A helper from the newest episode module that has it (the chain's modules are loaded as epNshots)."""
    mods = sorted((m for k, m in sys.modules.items() if re.fullmatch(r"ep\d+shots", k)),
                  key=lambda m: -int(re.findall(r"\d+", m.__name__)[0]))
    for m in mods + [ep1]:
        if hasattr(m, name):
            return getattr(m, name)
    raise AttributeError(name)


for _k in ("sit_level", "look_keys", "rocker", "glue", "rock", "idle", "face", "pose", "settle", "hand_ik", "look_at",
           "breathe", "auto_blink", "blink", "src", "loop_move"):
    if _k not in globals():
        globals()[_k] = _find(_k)
sit_level, look_keys, rocker, glue, rock = ep12.sit_level, ep12.look_keys, ep13.rocker, ep13.glue, ep13.rock

W = os.path.join(lib.SCRATCH, "smooch")
DEC = os.path.join(W, "decals")

SHOTS = {}
FREEZE = {}
POST = {}
TWO_D = {}
_current = [""]
CALM, UPSET, PANT = (3.6, 0.5), (2.2, 0.8), (1.1, 1.6)
BREATH = {}
NO_BLINK = set()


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


def test(n):
    """A test setup (not in the cut list): rendered like a shot of n frames."""
    def deco(fn):
        def run():
            _current[0] = fn.__name__
            fn()
            for r in [o for o in bpy.data.objects if o.type == "ARMATURE"]:
                breathe(r, n, *CALM, seed=f"{r.name}{fn.__name__}")
                auto_blink(r, n, seed=f"{r.name}{fn.__name__}")
            return n
        run.__name__ = fn.__name__
        SHOTS[fn.__name__] = run
        return run
    return deco


def frames_of(name):
    return cuts.frames_of(name)


def at(name, t):
    """The shot frame at which voiceover time t (seconds) falls."""
    return cuts.t_of(name, t)


# ============================================================================ the cast
SD = cast.SD


def person(name, loc=(0, 0, 0), rot_z=0.0, subdiv=None, tag=None):
    """Load one of the Smooch cast (sm_guy = you, sm_bf / sm_gf = the couple, sm_ex1-5 = the audience)."""
    return cast.load(name, loc, rot_z=rot_z, subdiv=SD if subdiv is None else subdiv, tag=tag or name)


def add_rot(ch, bone, keys, name=None):
    """Additive rotation on top of whatever the pose does (as breathe() does): keys = [(frame, (rx, ry, rz) degrees)]
    in the bone's own axes (+Y along the bone, +Z face-forward: rx nods/bends forward, ry turns, rz tilts sideways).
    Placed first in the bone's stack, so IK and look-at still act after it."""
    e = bpy.data.objects.new(name or f"rot_{ch.name}_{bone}", None)
    lib.scene().collection.objects.link(e)
    e.rotation_mode = "XYZ"
    for f, (rx, ry, rz) in keys:
        e.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        e.keyframe_insert("rotation_euler", frame=max(1, f))
    pb = ch.rig.pose.bones[bone]
    c = pb.constraints.new("COPY_ROTATION"); c.name = "addrot"
    c.target = e; c.mix_mode = "AFTER"; c.target_space = "WORLD"; c.owner_space = "LOCAL"
    pb.constraints.move(len(pb.constraints) - 1, 0)
    return e


def lip_index(ch):
    """Index of the upper-lip centre vertex of a character's body (rest mesh: facing -Y): the frontmost vertex on
    the midline a little below the nose tip."""
    me = ch.body.data
    vs = me.vertices
    mid = [v for v in vs if abs(v.co.x) < 0.004]
    top = max(v.co.z for v in vs)
    head = [v for v in mid if v.co.z > top - 0.3]
    nose = min(head, key=lambda v: v.co.y)
    lips = [v for v in head if nose.co.z - 0.055 < v.co.z < nose.co.z - 0.022]
    return min(lips, key=lambda v: v.co.y).index


def vpos(ch, idx, frame=None):
    """World position of a body vertex as posed (evaluated mesh)."""
    sc = bpy.context.scene
    if frame is not None:
        sc.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    ob = ch.body.evaluated_get(dg)
    me = ob.to_mesh()
    p = ob.matrix_world @ me.vertices[idx].co
    ob.to_mesh_clear()
    return p


def in_seat(ch, row, i, dy=0.03, hands="arms", yaw=0.0, dx=0.0, look=None):
    """Sit a character in cinema seat (row, i), facing the screen (or turned by yaw degrees), head level.
    hands: "arms" - forearms along both armrests (elbows back, hands at the front ends); "lap" - hands in the lap;
    None - left to the caller. look: a point the head keeps facing (the screen), None for the pose's own."""
    p = cin.seat_xyz(row, i)
    ch.rig.location = (p.x + dx, p.y + dy, 0)
    ch.rig.rotation_euler = (0, 0, math.radians(yaw))
    sit_level(ch, p.z + cin.SEAT_Z)
    tg = {}
    if hands == "arms":
        for side, sx in (("Left", 1), ("Right", -1)):
            t = empty(f"arm_{ch.name}_{side}", (p.x + sx * (cin.SEAT_W / 2 - 0.03), p.y - 0.27, p.z + 0.715))
            pole = empty(f"armpole_{ch.name}_{side}", (p.x + sx * 0.45, p.y + 0.45, p.z + 0.55))
            c = hand_ik(ch, side, t); c.pole_target = pole; c.pole_angle = math.radians(-90)
            tg[side] = t
    elif hands == "lap":
        for side, sx in (("Left", 1), ("Right", -1)):
            t = empty(f"lap_{ch.name}_{side}", (p.x + dx + sx * 0.1, p.y - 0.3, p.z + cin.SEAT_Z + 0.17))
            hand_ik(ch, side, t); tg[side] = t
    if look is not None:
        tgt = look if hasattr(look, "location") else empty(f"look_{ch.name}", look)
        look_at(ch, tgt, 0.8)
    return tg


SCREEN_PT = (0.3, cin.SCREEN["y"], cin.SCREEN["z0"] + cin.SCREEN["h"] * 0.45)


def _aim(ch, bone, target, influence=1.0):
    """Damped Track on a bone (+Z = face-forward on the cmu_mb rig) toward an object."""
    c = ch.rig.pose.bones[bone].constraints.new("DAMPED_TRACK")
    c.target = target; c.track_axis = "TRACK_Z"; c.influence = influence
    return c


def _fwd(ch, bone="Head"):
    """World forward (+Z) of a bone, flattened."""
    bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
    M = ch.rig.matrix_world @ ch.rig.pose.bones[bone].matrix
    f = M.to_3x3() @ Vector((0, 0, 1)); f.z = 0
    return f.normalized()


def _sign(ch, e, axis, test_fn, deg=12.0):
    """+1 if a positive rotation of the add_rot empty e about axis (0 x, 1 y, 2 z) increases test_fn(), else -1."""
    vals = []
    for sgn in (1, -1):
        r = list(e.rotation_euler); r[axis] = math.radians(deg * sgn); e.rotation_euler = r
        e.keyframe_insert("rotation_euler", frame=1)
        vals.append(test_fn())
    r = list(e.rotation_euler); r[axis] = 0.0; e.rotation_euler = r; e.keyframe_insert("rotation_euler", frame=1)
    return 1 if vals[0] > vals[1] else -1


def _set(e, rx=None, ry=None, rz=None):
    r = list(e.rotation_euler)
    for k, v in enumerate((rx, ry, rz)):
        if v is not None:
            r[k] = math.radians(v)
    e.rotation_euler = r
    e.keyframe_insert("rotation_euler", frame=1)


def kiss(a, b, row, i, f_n, gap=0.01, yaw=24.0, seed=1, lean=12.0, turn=34.0, tilt=16.0):
    """The couple making out in seats (row, i) [a, him] and (row, i + 1) [b, her]: bodies turned to each other, upper
    bodies leaning in, necks turned so the faces meet, heads tilted the same way in their own frames (noses pass),
    lips together; her near hand on his cheek, his near hand on her waist; slow making-out motion (heads rolling, jaws
    working, eyes shut) for f_n frames. Every rotation's direction is measured on the rig (no guessed signs).
    Returns the kiss point."""
    in_seat(a, row, i, hands=None, yaw=yaw, dx=0.07)
    in_seat(b, row, i + 1, hands=None, yaw=-yaw, dx=-0.07)
    ia, ib = lip_index(a), lip_index(b)
    E = {}
    for ch in (a, b):
        for bone in ("LowerBack", "Spine", "Spine1", "Neck", "Neck1", "Head"):
            E[(ch.name, bone)] = add_rot(ch, bone, [(1, (0, 0, 0))], name=f"k_{ch.name}_{bone}")
    for ch, other in ((a, b), (b, a)):
        tgt = lambda ch=ch, other=other: other.world("Head", frame=1)
        # lean: side bend (z) that brings the head toward the partner; forward (x) that brings it lower/forward
        closer = lambda ch=ch, other=other: -(ch.world("Head", frame=1) - other.world("Head", frame=1)).length
        sz = _sign(ch, E[(ch.name, "Spine")], 2, closer)
        for bone, k in (("LowerBack", 0.3), ("Spine", 0.35), ("Spine1", 0.35)):
            _set(E[(ch.name, bone)], rz=sz * lean * k)
        down = lambda ch=ch: -ch.world("Head", frame=1).z
        sx = _sign(ch, E[(ch.name, "Spine1")], 0, down)
        for bone, k in (("Spine", 0.5), ("Spine1", 0.5)):
            _set(E[(ch.name, bone)], rx=sx * 6 * k)
        # turn: neck twist (y) toward the partner
        facing = lambda ch=ch, other=other: _fwd(ch).dot((lambda d: Vector((d.x, d.y, 0)).normalized())(other.world("Head", frame=1) - ch.world("Head", frame=1)))
        sy = _sign(ch, E[(ch.name, "Neck")], 1, facing)
        _set(E[(ch.name, "Neck")], ry=sy * turn * 0.5); _set(E[(ch.name, "Neck1")], ry=sy * turn * 0.5)
        sy2 = _sign(ch, E[(ch.name, "Head")], 1, facing)
        _set(E[(ch.name, "Head")], ry=sy2 * turn * 0.35)
        E[(ch.name, "sx")] = sx
    # tilt: both heads roll the same way in their own frames (so the noses pass each other)
    _set(E[(a.name, "Head")], rz=tilt); _set(E[(b.name, "Head")], rz=tilt)
    # close the gap: slide the hips toward each other; the taller one bends forward to match the lip heights
    for it in range(12):
        pa, pb_ = vpos(a, ia, 1), vpos(b, ib, 1)
        d = pb_ - pa
        dh = Vector((d.x, d.y, 0))
        if dh.length < gap * 1.4 and abs(d.z) < 0.008:
            break
        mv = dh * (0.5 * max(0.0, dh.length - gap) / max(dh.length, 1e-6))
        a.rig.location += mv * 0.85
        b.rig.location -= mv * 0.85
        if abs(d.z) > 0.006:
            tall = a if d.z < 0 else b
            e = E[(tall.name, "Spine1")]
            _set(e, rx=math.degrees(e.rotation_euler.x) + E[(tall.name, "sx")] * max(-5, min(5, abs(d.z) * 80)))
    pa, pb_ = vpos(a, ia, 1), vpos(b, ib, 1)
    ang = math.degrees(_fwd(a).angle(-_fwd(b)))
    print("KISS lips", tuple(round(c, 3) for c in pa), tuple(round(c, 3) for c in pb_), "gap", round((pb_ - pa).length, 3),
          "faces off-parallel by", round(ang, 1), "deg")
    mid = (pa + pb_) / 2
    # making out: the heads roll a little against each other (opposite phases), jaws work, eyes shut
    per = 22
    for ch, ph in ((a, 0.0), (b, 0.5)):
        e = E[(ch.name, "Head")]
        base = e.rotation_euler.copy()
        for f in range(1, f_n + 6, 4):
            w = 2 * math.pi * ((f - 1) / per + ph)
            e.rotation_euler = (base.x + math.radians(2.5 * math.sin(w)), base.y, base.z + math.radians(4 * math.sin(w)))
            e.keyframe_insert("rotation_euler", frame=f)
        for f in range(1, f_n + 6, 3):
            w = 2 * math.pi * ((f - 1) / (per / 2) + ph)
            face(ch, f, {"eyeBlinkLeft": 1.0, "eyeBlinkRight": 1.0, "jawOpen": 0.05 + 0.05 * (1 + math.sin(w)),
                         "mouthPucker": 0.5 + 0.25 * math.sin(w + 1.0), "mouthFunnel": 0.2 + 0.12 * math.sin(w + 2.0),
                         "browInnerUp": 0.25, "cheekSquintLeft": 0.15, "cheekSquintRight": 0.15})
        NO_BLINK.add((_current[0], ch.rig.name))
    # hands (the faces stay clear for a camera in front, -Y): her far hand on his far cheek, behind his jaw; her near
    # hand flat on his chest; his near hand on her waist; his far hand in his lap
    bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
    M = a.rig.matrix_world @ a.rig.pose.bones["Head"].matrix
    R = M.to_3x3()
    lat = (R @ Vector((1, 0, 0))).normalized()
    if lat.y < 0:
        lat = -lat                                                   # (his far side, +Y)
    pl = vpos(a, ia, 1)
    cheek = empty(f"cheek_{a.name}", pl + lat * 0.065 + (R @ Vector((0, 1, 0))).normalized() * 0.02
                  - (R @ Vector((0, 0, 1))).normalized() * 0.06)
    a.attach(cheek, "Head", keep_world=True)
    near_b = "Left" if (b.world("LeftHand", frame=1).y < b.world("RightHand", frame=1).y) else "Right"
    far_b = "Right" if near_b == "Left" else "Left"
    hand_ik(b, far_b, cheek)
    to_b = b.world("Spine1", frame=1) - a.world("Spine1", frame=1); to_b.z = 0; to_b.normalize()
    chest = empty(f"chest_{a.name}", a.world("Spine1", frame=1) + to_b * 0.13 + Vector((0.0, -0.05, 0.1)))
    a.attach(chest, "Spine1", keep_world=True)
    hand_ik(b, near_b, chest)
    side_a = "Left" if (a.world("LeftHand", frame=1).y < a.world("RightHand", frame=1).y) else "Right"
    waist = empty(f"waist_{b.name}", b.world("Spine", frame=1) + Vector((0.0, -0.13, -0.03)))
    hand_ik(a, side_a, waist)
    s_ = "Right" if side_a == "Left" else "Left"
    p = a.world("Hips", frame=1) + (a.rig.matrix_world.to_3x3() @ Vector((0.0, -0.27, 0.13)))
    t = empty(f"lap_{a.name}_{s_}", p); hand_ik(a, s_, t)
    return mid


# ============================================================================ more helpers from the series
ep6 = sys.modules.get("ep6shots")
lie, place, lie_back = _find("lie"), _find("place"), _find("lie_back")
walk, track_cam = _find("walk"), _find("track_cam")
right_of, fwd_of, key_obj, _update = _find("right_of"), _find("fwd_of"), _find("key_obj"), _find("_update")
face_light = ep23.face_light
CROUCH = _find("CROUCH")

# expressions (ARKit-style shape keys on the MPFB faces)
ANNOY = {"browDownLeft": 0.45, "browDownRight": 0.45, "mouthPressLeft": 0.4, "mouthPressRight": 0.4, "mouthRollLower": 0.15}
FEDUP = {"browDownLeft": 0.85, "browDownRight": 0.85, "mouthPressLeft": 0.7, "mouthPressRight": 0.7, "eyeSquintLeft": 0.3,
         "eyeSquintRight": 0.3, "noseSneerLeft": 0.15, "noseSneerRight": 0.15, "mouthFrownLeft": 0.25, "mouthFrownRight": 0.25}
SNEAKY = {"eyeSquintLeft": 0.35, "eyeSquintRight": 0.35, "browDownLeft": 0.5, "browDownRight": 0.5, "mouthPressLeft": 0.4,
          "mouthPressRight": 0.4}
SMOOCH = {"mouthPucker": 1.0, "mouthFunnel": 0.35, "eyeBlinkLeft": 1.0, "eyeBlinkRight": 1.0, "browInnerUp": 0.45,
          "cheekSquintLeft": 0.2, "cheekSquintRight": 0.2}
SMOOCH_OFF = dict(SMOOCH, mouthPucker=0.55, mouthFunnel=0.15, jawOpen=0.08)
ASLEEP = {"eyeBlinkLeft": 1.0, "eyeBlinkRight": 1.0, "jawOpen": 0.05}
HORROR = {"eyeWideLeft": 1.0, "eyeWideRight": 1.0, "browInnerUp": 0.9, "mouthFrownLeft": 0.45, "mouthFrownRight": 0.45,
          "mouthStretchLeft": 0.3, "mouthStretchRight": 0.3, "jawOpen": 0.04}

YOU_SEAT, COUPLE_SEAT = (4, 6), (5, 6)
EXTRAS = (("sm_ex1", 3, 2, "arms"), ("sm_ex2", 2, 9, "arms"), ("sm_ex3", 2, 10, "lap"), ("sm_ex4", 6, 1, "arms"),
          ("sm_ex5", 5, 11, "arms"))
CIN_FACE = (0.72, 0.8, 1.0)       # the screen's light on faces (face_light colour in the cinema)


def cinema_set(n, couple=True, extras=True, you_hands="arms", you_look=True, house=0.0, skip=(), kiss_kw=None,
               you_seat=YOU_SEAT):
    """The cinema with you in row 4 (or you_seat), the couple making out in row 5 and the audience around."""
    st = cin.cinema(house_lights=house)
    cin.flicker(st["screen_light"], n + 2, st["screen_light"].data.energy, amp=0.1, seed=len(_current[0]))
    you = person("sm_guy", tag="you")
    tg = in_seat(you, *you_seat, hands=you_hands, look=SCREEN_PT if you_look else None)
    face(you, 1, ANNOY)
    out = dict(st=st, you=you, you_tg=tg)
    if couple:
        bf, gf = person("sm_bf", tag="bf"), person("sm_gf", tag="gf")
        out.update(bf=bf, gf=gf, mid=kiss(bf, gf, *COUPLE_SEAT, n, **(kiss_kw or {})))
    if extras:
        for nm, r, i, h in EXTRAS:
            if nm in skip:
                continue
            ch = person(nm, tag=nm)
            in_seat(ch, r, i, hands=h, look=SCREEN_PT)
    return out


def fold_arms(ch, tg=None, f0=None, f1=1):
    """Arms folded across the chest (episode 25's arms_crossed: built from the elbows, measured against the chest).
    tg: in_seat()'s armrest targets - with f0 the hands go from the armrests (frame f0) to the fold (frame f1),
    without it the armrest reach is removed and the arms are folded from the start."""
    bones = ("LeftForeArm", "RightForeArm", "LeftHand", "RightHand")
    old = []
    if tg:
        for side in ("Left", "Right"):
            pb = ch.rig.pose.bones[f"{side}ForeArm"]
            for c in list(pb.constraints):
                if c.type == "IK" and c.target == tg[side]:
                    if f0 is None:
                        pb.constraints.remove(c)
                    else:
                        c.influence = 0.0; old.append(c)          # (out of the way while the fold is measured)
    before = {(b, c.name) for b in bones for c in ch.rig.pose.bones[b].constraints}
    ep25.arms_crossed(ch)
    if f0 is not None:
        new = [c for b in bones for c in ch.rig.pose.bones[b].constraints if (b, c.name) not in before]
        for cs, v0, v1 in ((new, 0.0, 1.0), (old, 1.0, 0.0)):
            for c in cs:
                c.influence = v0; c.keyframe_insert("influence", frame=f0)
                c.influence = v1; c.keyframe_insert("influence", frame=f1)


def gray(name):
    """The hypothetical shots ("you could turn around, or move seats") are black and white, as in the reference."""
    POST[name] = {"gray": True}


# ============================================================================ SHOTS: the cinema
@shot
def sh01():
    """If a couple starts - from the front-right, over the rows in front: the dark cinema of red seats in the film's
    light, the audience; you (bald) in the middle; right behind you a couple leans in to each other. Slow push."""
    n = frames_of("sh01")
    S = cinema_set(n)
    c0, c1 = Vector((2.4, -0.1, 2.8)), Vector((2.15, 0.45, 2.78))              # front-right, over the rows in front
    tg0, tg1 = Vector((-0.2, 4.7, 2.7)), Vector((-0.2, 4.7, 2.72))              # you, the couple just behind you
    cam = Cam(lens=35, loc=tuple(c0), target=tuple(tg0))
    cam.key(1, loc=tuple(c0), target=tuple(tg0)); cam.key(n, loc=tuple(c1), target=tuple(tg1))
    return n


@shot
def sh02():
    """making out behind you - close on you, staring straight ahead, jaw set; behind you the couple is all over each
    other."""
    n = frames_of("sh02")
    S = cinema_set(n)
    you = S["you"]
    face(you, 1, ANNOY); face(you, n // 2, dict(ANNOY, browDownLeft=0.7, browDownRight=0.7, mouthPressLeft=0.6, mouthPressRight=0.6))
    hd = you.world("Head", frame=1)
    c0, c1 = hd + Vector((0.25, -1.3, 0.2)), hd + Vector((0.22, -1.08, 0.18))
    tg = hd + Vector((0.1, 0.5, 0.25))
    cam = Cam(lens=35, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    face_light(cam, energy=6, size=1.0, color=CIN_FACE)
    return n


@shot
def sh03():
    """at the movies, you could turn around, - (black and white: what you could do) you twist round in your seat and
    look back at them over your shoulder."""
    n = frames_of("sh03")
    gray("sh03")
    S = cinema_set(n, you_look=False)
    you = S["you"]
    t0, t1 = at("sh03", 3.55), at("sh03", 4.1)
    E = {b: add_rot(you, b, [(1, (0, 0, 0))], name=f"turn_{b}") for b in ("LowerBack", "Spine", "Spine1", "Neck", "Head")}
    toward = lambda: _fwd(you).x                     # (the couple sit behind you to your left: +X, then +Y)
    for b, k in (("LowerBack", 0.1), ("Spine", 0.16), ("Spine1", 0.2), ("Neck", 0.27), ("Head", 0.27)):
        sg = _sign(you, E[b], 1, toward)
        e = E[b]
        for f, a in ((1, 0), (t0, 0), (t1, 150 * k), (n, 155 * k)):
            e.rotation_euler = (0, math.radians(sg * a), 0); e.keyframe_insert("rotation_euler", frame=f)
    lk = look_at(you, empty("look_scr3", SCREEN_PT), 0.8)       # eyes on the film until you turn
    for f, v in ((1, 0.8), (t0, 0.8), (t0 + 5, 0.0)):
        lk.influence = v; lk.keyframe_insert("influence", frame=f)
    face(you, 1, ANNOY); face(you, t1, FEDUP)
    hd = you.world("Head", frame=1)
    c0, c1 = hd + Vector((0.75, -1.3, 0.28)), hd + Vector((0.68, -1.15, 0.27))
    tg = hd + Vector((0.18, 0.5, 0.18))
    cam = Cam(lens=28, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    face_light(cam, energy=6, size=1.0, color=CIN_FACE)
    return n


@shot
def sh04():
    """or move seats. - (black and white) the other option: you, moved down to the front row, alone, neck craned
    right back at the giant screen, squinting; far behind, the couple is still at it."""
    n = frames_of("sh04")
    gray("sh04")
    S = cinema_set(n, you_seat=(0, 7), you_look=False)
    you, tg = S["you"], S["you_tg"]
    for side in ("Left", "Right"):                  # (hands a little further back on the armrests, gripping them)
        tg[side].location.y += 0.08
        fingers(you, side, [(1, 42, 22)])
    def up_z():
        bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
        M = you.rig.matrix_world @ you.rig.pose.bones["Head"].matrix
        return (M.to_3x3() @ Vector((0, 0, 1))).normalized().z
    for b, a0, a1 in (("Spine1", 4, 6), ("Neck", 14, 17), ("Neck1", 12, 15), ("Head", 12, 15)):   # (a slow strain)
        e = add_rot(you, b, [(1, (0, 0, 0))], name=f"crane_{b}")
        sg = _sign(you, e, 0, up_z)
        for f, a in ((1, a0), (n, a1)):
            e.rotation_euler = (math.radians(sg * a), 0, 0); e.keyframe_insert("rotation_euler", frame=f)
    face(you, 1, dict(FEDUP, eyeSquintLeft=0.6, eyeSquintRight=0.6, cheekSquintLeft=0.3, cheekSquintRight=0.3))
    hd = you.world("Head", frame=1)
    c0, c1 = hd + Vector((0.75, -1.5, -0.55)), hd + Vector((0.66, -1.32, -0.5))     # low, in front: you and the rows
    tgt = hd + Vector((-0.05, 1.2, 0.35))
    cam = Cam(lens=26, loc=tuple(c0), target=tuple(tgt))
    cam.key(1, loc=tuple(c0), target=tuple(tgt)); cam.key(n, loc=tuple(c1), target=tuple(tgt))
    face_light(cam, energy=8, size=1.2, color=CIN_FACE)
    return n


@shot
def sh05():
    """But you paid 15 bucks for that seat, - close on your ticket stub, standing in the cup holder of your armrest:
    $15.00; behind it, out of focus, you glare ahead."""
    n = frames_of("sh05")
    S = cinema_set(n, you_hands="lap")             # (the cup holder free: no hand on the armrest)
    you = S["you"]
    p = cin.seat_xyz(*YOU_SEAT)
    cup = Vector((p.x - cin.SEAT_W / 2, p.y - 0.31, p.z + 0.68))
    tk = cin.ticket("ticket", (cup.x, cup.y - 0.005, cup.z + 0.02), rot=(59, 0, -9), img=os.path.join(DEC, "ticket.png"))
    face(you, 1, FEDUP)
    c0, c1 = cup + Vector((-0.06, -0.35, 0.27)), cup + Vector((-0.05, -0.31, 0.24))   # (just over the seat back in front)
    tgt = cup + Vector((0.0, 0.0, 0.04))
    cam = Cam(lens=40, loc=tuple(c0), target=tuple(tgt), dof=2.4)
    cam.key(1, loc=tuple(c0), target=tuple(tgt)); cam.key(n, loc=tuple(c1), target=tuple(tgt))
    point("tk_light", cup + Vector((-0.2, -0.35, 0.3)), energy=4, color=CIN_FACE, radius=0.1)
    return n


@shot
def sh06():
    """so you sit there - you sink back into your seat and fold your arms: not moving."""
    n = frames_of("sh06")
    S = cinema_set(n)
    you, tg = S["you"], S["you_tg"]
    f0, f1 = 3, 15
    fold_arms(you, tg, f0=f0, f1=f1)
    z0 = you.rig.location.z
    key_loc(you.rig, f0, you.rig.location.copy()); key_loc(you.rig, f1, you.rig.location + Vector((0, 0.02, -0.025)))
    face(you, 1, ANNOY); face(you, f1, FEDUP)
    hd = you.world("Head", frame=1)
    c0, c1 = hd + Vector((-0.2, -1.6, -0.12)), hd + Vector((-0.18, -1.45, -0.1))
    tgt = hd + Vector((0.0, 0.0, -0.3))
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(tgt))
    cam.key(1, loc=tuple(c0), target=tuple(tgt)); cam.key(n, loc=tuple(c1), target=tuple(tgt))
    face_light(cam, energy=6, size=1.0, color=CIN_FACE)
    return n


@shot
def sh07():
    """and take it, every - you, arms folded, eyes front, taking it; behind you the couple goes at it harder."""
    n = frames_of("sh07")
    S = cinema_set(n, kiss_kw=dict(seed=2))
    you, tg = S["you"], S["you_tg"]
    fold_arms(you, tg)
    face(you, 1, FEDUP)
    for f in (14, 30, 44):                          # (each smooch behind you: a flinch of the brows)
        face(you, f, dict(FEDUP, browDownLeft=1.0, browDownRight=1.0, eyeSquintLeft=0.55, eyeSquintRight=0.55))
        face(you, f + 5, FEDUP)
    hd = you.world("Head", frame=1)
    mid = S["mid"]
    c0, c1 = hd + Vector((0.12, -2.0, -0.05)), hd + Vector((0.12, -1.7, -0.02))
    tgt = (hd + mid) / 2 + Vector((0.05, 0.0, -0.05))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(tgt))
    cam.key(1, loc=tuple(c0), target=tuple(tgt)); cam.key(n, loc=tuple(c1), target=tuple(tgt))
    face_light(cam, energy=6, size=1.2, color=CIN_FACE)
    return n


@shot
def sh08():
    """single - extreme close-up: your eye twitches."""
    n = frames_of("sh08")
    S = cinema_set(n, extras=False)
    you, tg = S["you"], S["you_tg"]
    fold_arms(you, tg)
    NO_BLINK.add(("sh08", you.rig.name))
    face(you, 1, FEDUP)
    for k, f in enumerate((5, 8, 11, 17, 20, 23)):
        tw = dict(FEDUP, eyeSquintLeft=0.95, eyeBlinkLeft=0.55, cheekSquintLeft=0.8, browDownLeft=1.0, noseSneerLeft=0.45,
                  mouthLeft=0.2)
        face(you, f, tw); face(you, f + 2, FEDUP)
    _update()
    R, F = right_of(you), fwd_of(you)
    e = vpos(you, lip_index(you), 1) + Vector((0, 0, 0.075)) - F * 0.015 - R * 0.032    # your left eye (screen right)
    c0, c1 = e + Vector((-0.03, -0.34, 0.02)), e + Vector((-0.025, -0.28, 0.015))
    cam = Cam(lens=85, loc=tuple(c0), target=tuple(e + Vector((0.0, 0.0, -0.005))), dof=2.8)
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=4, size=0.8, color=CIN_FACE)
    return n


@shot
def sh09():
    """smooch. - close on the couple: a big, wet smooch."""
    n = frames_of("sh09")
    S = cinema_set(n, extras=False, kiss_kw=dict(seed=3))
    mid = S["mid"]
    c0, c1 = mid + Vector((0.06, -1.0, -0.16)), mid + Vector((0.05, -0.86, -0.14))   # a little below the lips
    tgt = mid + Vector((0.0, 0.0, 0.03))
    cam = Cam(lens=55, loc=tuple(c0), target=tuple(tgt))
    cam.key(1, loc=tuple(c0), target=tuple(tgt)); cam.key(n, loc=tuple(c1), target=tuple(tgt))
    face_light(cam, energy=5, size=1.0, color=CIN_FACE)
    return n


@shot
def sh10():
    """When the credits roll, - from the back rows: the end credits roll up the screen and the house lights come up;
    the couple is still at it; you, below them, haven't moved."""
    n = frames_of("sh10")
    S = cinema_set(n, house=1.0)
    cin.credits(S["st"]["screen"], os.path.join(DEC, "credits.png"), 1, n)
    for k, L in enumerate(S["st"]["house"]):
        cin.key_energy(L, [(1, L.data.energy * 0.15), (n - 4, L.data.energy)])
    you, tg = S["you"], S["you_tg"]
    fold_arms(you, tg)
    sl = S["st"]["screen_light"]                     # (white text on black: the screen hardly lights the room now)
    if sl.data.animation_data:
        sl.data.animation_data_clear()
    sl.data.energy *= 0.3; S["st"]["key"].data.energy *= 0.3
    c0, c1 = Vector((0.75, 7.7, 3.95)), Vector((0.7, 7.45, 3.88))
    tgt = Vector((0.0, -3.0, 2.35))
    cam = Cam(lens=28, loc=tuple(c0), target=tuple(tgt))
    cam.key(1, loc=tuple(c0), target=tuple(tgt)); cam.key(n, loc=tuple(c1), target=tuple(tgt))
    return n


# ============================================================================ SHOTS: the car park, the drive, their house
def lot_car(name, color, x, y, nose=90.0, kind="family"):
    car = ep6.Car(name, kind, color, interior=True, windows_down=False)      # (parked: windows up, tinted glass)
    car.root.location = (x, y, 0); car.root.rotation_euler = (0, 0, math.radians(nose))
    for o in car.root.children_recursive:                                      # parked: lamps off (they always glow)
        for sl in getattr(o, "material_slots", []):
            m = sl.material
            if m and m.name.startswith(("headlight", "taillight")) and m.use_nodes:
                m = m.copy(); sl.material = m
                b = m.node_tree.nodes.get("Principled BSDF")
                if b is not None:
                    b.inputs["Emission Strength"].default_value = 0.0
    return car


@shot
def sh11():
    """you follow them to the parking lot - night, the cinema's car park, over your shoulder: you crouch behind a
    parked car, peeking over the corner of its boot; beyond it the couple strolls across the lot, arm in arm, under
    the lit CINEMA sign."""
    n = frames_of("sh11")
    cin.parking_lot()
    lot_car("lot_c1", (0.55, 0.56, 0.58), 0.4, -2.6, nose=90, kind="sedan")      # the car you hide behind (its boot to you)
    lot_car("lot_c2", (0.08, 0.1, 0.2), -5.6, -2.5, nose=90)
    lot_car("lot_red", (0.55, 0.03, 0.03), 3.4, 7.4, nose=-90)                   # their car
    lot_car("lot_c3", (0.85, 0.85, 0.82), 6.1, 7.5, nose=-90, kind="sedan")
    lot_car("lot_c4", (0.2, 0.22, 0.24), -5.3, 7.5, nose=-90)
    you = person("sm_guy", tag="you")
    you.rig.location = (-0.1, -5.6, 0); you.rig.rotation_euler = (0, 0, math.radians(190))    # (facing +Y, a bit left)
    # a half crouch (between ep24's HOVER and ep25's CROUCH): eyes just over the boot lid, shoulders at its height,
    # so the hands rest on it (the deep crouch held them up by his head: it read as hands up)
    pose(you, merge(CROUCH, {"root": {"rx": 27}, "lfemur": {"rx": -96}, "rfemur": {"rx": -96}, "ltibia": {"rx": 106},
                             "rtibia": {"rx": 106}, "lowerneck": {"rx": -6}, "upperneck": {"rx": -4}}))
    floor_feet(you)
    for side, x in (("Left", -0.3), ("Right", 0.13)):                           # flat on the boot lid, inside its edges
        grip(you, side, Vector((x, -4.97, 1.0)), name=f"boot_{side}")
    face(you, 1, SNEAKY)
    bf = person("sm_bf", tag="bf"); gf = person("sm_gf", tag="gf")
    bf.rig.location = (-4.7, 0.75, 0); bf.rig.rotation_euler = (0, 0, math.radians(90))
    gf.rig.location = (-4.7, 1.3, 0); gf.rig.rotation_euler = (0, 0, math.radians(90))
    walk(bf, n, speed=0.85, start=60); walk(gf, n, speed=0.85, start=72)
    face(bf, 1, {"mouthSmileLeft": 0.6, "mouthSmileRight": 0.6}); face(gf, 1, {"mouthSmileLeft": 0.7, "mouthSmileRight": 0.7})
    look_keys(gf, bf, [(1, 0.6)])
    look_keys(you, gf, [(1, 0.7)])                                              # (his head follows them)
    area("lot_couplefill", (-3.2, -1.5, 4.0), (-4.0, 1.0, 1.0), energy=60, size=3.0, color=(1.0, 0.7, 0.45))
    # high over your right shoulder: your hands on the boot lid, the car's flank running off right, the couple beyond
    c0, c1 = Vector((0.5, -7.2, 2.3)), Vector((0.43, -7.05, 2.27))             # high: down over you onto the boot lid
    t0, t1 = Vector((-3.7, 1.0, 0.75)), Vector((-2.8, 1.0, 0.75))
    cam = Cam(lens=28, loc=tuple(c0), target=tuple(t0))
    cam.key(1, loc=tuple(c0), target=tuple(t0)); cam.key(n, loc=tuple(c1), target=tuple(t1))
    face_light(cam, energy=2, size=1.0, color=(1.0, 0.75, 0.5))
    return n


def street_night(sky=0.1):
    nb.street(night=True, grass=None, lit=(1,))
    bpy.context.scene.world.node_tree.nodes["Background"].inputs[1].default_value = sky   # darker (the reference's nights)


@shot
def sh12():
    """and tail their car all the way home. - night, a quiet street: their red car rolls along; right behind it,
    your car, lights off; over your shoulder: you hunched over the wheel, their tail lights through the windshield."""
    n = frames_of("sh12")
    street_night()
    red = ep6.Car("theirs", "family", (0.55, 0.03, 0.03), interior=True, windows_down=True)
    mine = ep6.Car("mine", "family", (0.42, 0.38, 0.27), interior=True, windows_down=True)
    bf = person("sm_bf", tag="bf"); gf = person("sm_gf", tag="gf")
    red.seat_char(bf, 0); red.seat_char(gf, 1, hands="lap")
    you = person("sm_guy", tag="you")
    mine.seat_char(you, 0)
    for side in ("Left", "Right"):                     # (fingers wrapped round the rim, not held up straight)
        fingers(you, side, [(1, 72, 30)])
    lean = add_rot(you, "Spine1", [(1, (0, 0, 0))], name="hunch")
    sx = _sign(you, lean, 0, lambda: -you.world("Head", frame=1).z)
    _set(lean, rx=sx * 10)
    face(you, 1, SNEAKY)
    y_lane, v = -4.9, 5.2                              # m / s
    d = v * n / cuts.FPS
    x0 = -8.0
    red.drive([(1, (x0 + 8.5, y_lane), 0), (n, (x0 + 8.5 + d, y_lane), 0)], n=n)
    mine.drive([(1, (x0, y_lane), 0), (n, (x0 + d, y_lane), 0)], n=n)
    cin.car_lights(red, beams=True)                    # (yours: lights off)
    matte = mat_flat("mine_matte", (0.035, 0.035, 0.04), rough=0.95)
    for o in bpy.data.objects:                         # from inside: no mirror glare, a matte dashboard
        if o.name.startswith("mine_rvm"):
            o.hide_render = True
        elif o.name.startswith("mine_dash") and o.type == "MESH":
            o.data.materials.clear(); o.data.materials.append(matte)
    # over your shoulder from the back seat: your bald head and hands on the wheel, the dashboard, and through the
    # windshield their red car's tail lights just ahead; the camera creeps in a little
    # (closer over your shoulder and tipped down: less of the dark roof lining, your head and hand bigger)
    hd = you.world("Head", frame=1)
    c0, t0 = hd + Vector((-0.62, -0.2, 0.18)), hd + Vector((12.0, -0.25, -1.9))
    c1, t1 = hd + Vector((d - 0.55, -0.2, 0.17)), hd + Vector((d + 12.0, -0.25, -1.9))
    cam = Cam(lens=26, loc=tuple(c0), target=tuple(t0))
    cam.key(1, loc=tuple(c0), target=tuple(t0), interp="LINEAR")
    cam.key(n, loc=tuple(c1), target=tuple(t1), interp="LINEAR")
    face_light(cam, energy=4, size=1.0, color=(0.6, 0.7, 1.0))
    return n


@shot
def sh13():
    """And once they're asleep, - their house at night from across the street, your car parked in the shadows in
    front; the light in the upstairs window goes out."""
    n = frames_of("sh13")
    street_night()
    off = at("sh13", 18.4)
    g = bpy.data.objects.get("nbh2_w1_glass")
    if g is not None:                                # (their bedroom window: its own glass, keyed off)
        m = g.data.materials[0].copy(); g.data.materials[0] = m
        b = m.node_tree.nodes["Principled BSDF"]
        es = b.inputs["Emission Strength"]
        for f, v in ((1, 2.2), (off, 2.2), (off + 2, 0.0)):
            es.default_value = v; es.keyframe_insert("default_value", frame=f)
        lt = point("bedroom_glow", (0.0, 4.6, 4.2), energy=60, color=(1.0, 0.78, 0.45), radius=0.3)
        cin.key_energy(lt, [(1, 60), (off, 60), (off + 2, 0)], interp="CONSTANT")
    mine = ep6.Car("mine", "family", (0.42, 0.38, 0.27), interior=True, windows_down=False)   # (glass in: no bare frame)
    you = person("sm_guy", tag="you")
    mine.seat_char(you, 0)
    mine.root.location = (1.5, -9.0, 0)
    look_keys(you, empty("look_house", (0.0, 4.0, 5.0)), [(1, 0.9)])
    face(you, 1, SNEAKY)
    c0, c1 = Vector((3.6, -12.6, 2.3)), Vector((3.35, -12.1, 2.32))            # higher: over your car's roof (its
    tgt = Vector((0.4, 2.0, 3.1))                                               # wheel out of frame), you inside
    cam = Cam(lens=26, loc=tuple(c0), target=tuple(tgt))
    cam.key(1, loc=tuple(c0), target=tuple(tgt)); cam.key(n, loc=tuple(c1), target=tuple(tgt))
    return n


# ============================================================================ SHOTS: their bedroom
CHAIR_SEAT = 0.47                                 # the dining chair (Poly Haven dining_chair_02): its seat top
POP = dict(height=0.26, r_top=0.12, r_bot=0.08)   # the popcorn bucket
hand_frame = _find("hand_frame")


# legs for lying on the back: every leg dof set (the base mocap frame is mid-step, so only rx left them splayed and
# one leg raised); straight, a little apart, knees soft, feet relaxed (toes tipped toward the foot of the bed)
BED_LEGS = {"lfemur": {"rx": 3, "ry": 0, "rz": -15}, "rfemur": {"rx": 3, "ry": 0, "rz": 15},
            "ltibia": {"rx": 4, "ry": 0, "rz": 0}, "rtibia": {"rx": 4, "ry": 0, "rz": 0},
            "lfoot": {"rx": 26, "ry": 0, "rz": 0}, "rfoot": {"rx": 26, "ry": 0, "rz": 0}}


def couple_in_bed(info, awake=None):
    """The couple asleep on their backs on top of the bed (still dressed), heads on the pillows; awake: (frame,
    face) when they lie there wide awake instead."""
    bf, gf = person("sm_bf", tag="bf"), person("sm_gf", tag="gf")
    c, top = info["bed"], info["top"] + 0.1
    verts = _find("_verts")
    for ch, x in ((bf, c.x - 0.38), (gf, c.x + 0.38)):
        lie_back(ch, x, c.y + 0.72, top, legs=BED_LEGS)
        _update()
        hp = ch.world("Hips")
        tgs = []
        for side, k in (("Left", 1), ("Right", -1)):                       # hands down along the thighs
            t = empty(f"side_{ch.name}_{side}", hp + Vector((k * 0.27, -0.14, 0.03)))
            ch.ik(f"{side}ForeArm", t, chain=2); tgs.append(t)
        # settle the hips onto the duvet: resting on its lowest points (heels, the head on the pillow, a swung-back arm
        # of the base frame) the body hung straight above it like a plank, ~8 cm up (it floated in the wide shots)
        V = verts([ch]); hy = ch.world("Head", frame=1).y
        butt = V[(V[:, 1] > hy - 0.85) & (V[:, 1] < hy - 0.4)][:, 2].min()
        heel = V[(V[:, 1] > hy - 1.8) & (V[:, 1] < hy - 1.15)][:, 2].min()
        dz = min(0.0, max(top - 0.012 - butt, top - 0.03 - heel))
        ch.rig.location.z += dz
        for t in tgs:
            t.location.z += dz
        _update()
        face(ch, 1, ASLEEP)
        NO_BLINK.add((_current[0], ch.rig.name))
        if awake:
            face(ch, awake[0], awake[1])
    return bf, gf


def chair_spot(info):
    """The chair behind the headboard: far enough back that your knees clear it."""
    return Vector((info["bed"].x + 0.05, info["hb_back"] + 0.42, 0.0))


def chair(loc):
    return lib.model("dining_chair_02", tuple(loc), rot_z=0.0, name="chair")


def bucket_spot(p):
    """Where you hold the popcorn bucket (its bottom centre): in your left hand, out front on your left (+X: you face
    -Y), the heap of popcorn just over the headboard."""
    return Vector((p.x + 0.21, p.y - 0.36, 0.84))


def you_in_chair(info, look=None, lid=False):
    """You on the chair behind the headboard, facing the bed (-Y), the popcorn bucket in your left hand.
    Returns (you, bucket root, its lid or None)."""
    p = chair_spot(info)
    chair(p)
    you = person("sm_guy", tag="you")
    you.rig.location = (p.x, p.y + 0.02, 0); you.rig.rotation_euler = (0, 0, 0)
    sit_level(you, CHAIR_SEAT)
    b = bucket_spot(p)
    pop, lid_o = cin.popcorn("pop", tuple(b), lid=lid, **POP)
    grip(you, "Left", b + Vector((0.12, 0.03, 0.11)), name="popL")          # the palm on its outer side
    area("you_moonkey", (p.x - 0.35, p.y - 1.15, 1.8), (p.x, p.y, 1.25), energy=5, size=0.8, color=(0.6, 0.7, 1.0))
    if look is not None:
        look_at(you, look if hasattr(look, "location") else empty("look_you", look), 0.7)
    return you, pop, lid_o


def hand_kiss(you, kisses, f_up, n, side="Right", name="hk"):
    """Making out with the back of your hand: the hand held flat across your mouth (palm out, fingers toward the other
    side, level; turned by hand_frame), its back on your lips, eyes and nose clear above it. It comes up by frame f_up
    (already up if f_up is 1); at each kiss frame it presses in while your head rolls into it (wet smooches)."""
    _update()
    R, F = right_of(you), fwd_of(you)
    sR = 1 if side == "Right" else -1
    lips = vpos(you, lip_index(you), 1)
    up = Vector((0, 0, 1))
    D = (-R * sR - up * 0.15).normalized()                         # the fingers: across the mouth, tipped ~9 deg down
    at_lips = lips - D * 0.085 + F * 0.025 - up * 0.022            # the wrist: the hand's upper edge on the lips, nose clear
    away = at_lips + F * 0.05 - up * 0.01
    low = you.world(f"{side}Arm") + R * (sR * 0.1) + F * 0.28 - up * 0.4
    keys = [(1, low), (max(2, f_up - 8), low), (f_up, away)] if f_up > 1 else [(1, away)]
    for f in kisses:
        keys += [(f - 3, away), (f, at_lips), (f + 4, at_lips - F * 0.006), (f + 7, away)]
    keys = [(f, p) for f, p in keys if f <= n + 6]
    pole = lips + R * (sR * 0.4) + F * 0.15 - up * 0.5
    key_target(you, side, name, keys, pole=pole)
    fingers(you, side, [(1, 14, 10)])
    hand_frame(you, side, max(1, f_up), D, -up, you.rig, f"{name}_turn")   # (thumb down: palm out, back to the lips)
    if f_up > 1:                                                    # (the hand turns as it comes up)
        c = you.rig.pose.bones[f"{side}Hand"].constraints[-1]
        for f, v in ((1, 0.0), (max(2, f_up - 8), 0.0), (f_up, 1.0)):
            c.influence = v; c.keyframe_insert("influence", frame=f)
    roll = [(1, (0, 0, 0))]                                         # the head rolls into each kiss, side to side
    for k, f in enumerate(kisses):
        s_ = 1 if k % 2 == 0 else -1
        roll += [(f - 3, (0, 0, 0)), (f, (6, 7 * s_, 9 * s_)), (f + 4, (8, -5 * s_, -6 * s_)), (f + 8, (0, 0, 0))]
    add_rot(you, "Head", sorted({f: r for f, r in roll if f <= n + 8}.items()), name=f"{name}_roll")
    face(you, 1, SNEAKY)
    face(you, max(2, f_up - 2), SMOOCH_OFF)
    for f in kisses:
        face(you, f - 2, SMOOCH_OFF); face(you, f, SMOOCH); face(you, f + 5, SMOOCH); face(you, f + 8, SMOOCH_OFF)
    NO_BLINK.add((_current[0], you.rig.name))


@shot
def sh14():
    """you sneak into their bedroom, - their dark bedroom, moonlight: the door eases open and you tiptoe in, hunched,
    hands up; the couple sleeps."""
    n = frames_of("sh14")
    info = cin.bedroom(door_keys=[(1, 0), (4, 0), (16, -78), (n, -82)])
    couple_in_bed(info)
    you = person("sm_guy", tag="you")
    you.rig.location = (-2.9, cin.BDOOR[1] + 0.05, 0); you.rig.rotation_euler = (0, 0, math.radians(90))
    walk(you, n + 10, speed=0.5, start=60)
    floor_feet(you)
    hunch = add_rot(you, "LowerBack", [(1, (0, 0, 0))], name="sneak")
    sx = _sign(you, hunch, 0, lambda: -you.world("Head", frame=1).z)
    _set(hunch, rx=sx * 16)
    for side, k in (("Left", 1), ("Right", -1)):                 # cartoon sneak: hands up by the chest, wrists limp
        t = empty(f"sneak_{side}", (k * 0.17, 0.14, 0.24))         # (Spine1 space: x across, y up the spine, z forward)
        c = t.constraints.new("CHILD_OF"); c.target = you.rig; c.subtarget = "Spine1"
        c.inverse_matrix = Matrix.Identity(4)
        you.ik(f"{side}ForeArm", t, chain=2)
        fingers(you, side, [(1, 55, 20)])
    face(you, 1, SNEAKY)
    c0, c1 = Vector((1.9, -2.3, 1.75)), Vector((1.75, -2.15, 1.72))
    tgt = Vector((-1.4, -0.6, 1.0))
    cam = Cam(lens=24, loc=tuple(c0), target=tuple(tgt))
    cam.key(1, loc=tuple(c0), target=tuple(tgt)); cam.key(n, loc=tuple(c1), target=tuple(tgt))
    return n


@shot
def sh15():
    """pull up a chair behind their bed, - over the foot of the bed: the couple asleep; behind the headboard you lower
    a dining chair to the floor, slowly, without a sound."""
    n = frames_of("sh15")
    info = cin.bedroom()
    couple_in_bed(info)
    p = chair_spot(info)
    ch = chair(p)
    f0, f1, lift = 3, 22, 0.28
    for f, z in ((1, lift), (f0, lift), (f1, 0.0), (n, 0.0)):
        key_loc(ch, f, (p.x, p.y, z))
    you = person("sm_guy", tag="you")
    you.rig.location = (p.x + 0.56, p.y + 0.2, 0); you.rig.rotation_euler = (0, 0, math.radians(-90))   # facing -X
    pose(you, merge(STAND, {"lowerback": {"rx": 14}, "upperback": {"rx": 6}, "lowerneck": {"rx": 16}, "upperneck": {"rx": 10}}),
         base=RELAX)
    floor_feet(you)
    bend = add_rot(you, "LowerBack", [(1, (0, 0, 0))], name="bend")       # he bends further as the chair goes down
    sx = _sign(you, bend, 0, lambda: -you.world("Head", frame=1).z)
    for f, a in ((1, 0.0), (f0, 0.0), (f1, 20.0), (n, 21.0)):
        bend.rotation_euler = (math.radians(sx * a), 0, 0); bend.keyframe_insert("rotation_euler", frame=f)
    _update()
    for side, dx in (("Right", -0.1), ("Left", 0.13)):                     # both hands on the backrest's top rail
        grip(you, side, Vector((p.x + dx, p.y + 0.29, lift + 0.96)), parent=ch, name=f"railg_{side}")
    face(you, 1, SNEAKY)
    c = info["bed"]
    c0, c1 = Vector((c.x + 1.75, c.y - 1.15, 1.7)), Vector((c.x + 1.62, c.y - 0.98, 1.66))
    tgt = Vector((p.x + 0.25, p.y - 0.25, 0.85))
    cam = Cam(lens=28, loc=tuple(c0), target=tuple(tgt))
    cam.key(1, loc=tuple(c0), target=tuple(tgt)); cam.key(n, loc=tuple(c1), target=tuple(tgt))
    return n


@shot
def sh16():
    """open a bucket of popcorn, - from above (the reference's overhead shot of the bed): the couple asleep side by
    side; behind their headboard you sit on the chair and pop the lid off a big bucket of popcorn."""
    n = frames_of("sh16")
    info = cin.bedroom()
    bpy.data.objects["bed_ceil"].hide_render = True                     # (the camera looks down from above it)
    couple_in_bed(info)
    you, pop, lid = you_in_chair(info, lid=True)
    fp = at("sh16", 23.05)                                             # "popcorn": the lid comes off
    lid_rest = lid.location.copy()
    for f, dl in ((1, (0, 0, 0)), (fp - 3, (0, 0, 0)), (fp, (-0.04, 0.02, 0.1)), (fp + 6, (-0.15, 0.08, 0.15)),
                  (n, (-0.19, 0.1, 0.12))):
        key_loc(lid, f, lid_rest + Vector(dl))
    for f, r in ((fp - 1, (0, 0, 0)), (fp + 6, (25, 0, 0)), (n, (30, 0, 0))):
        key_rot(lid, f, r)
    _update()
    lid_w = lambda f: (bpy.context.scene.frame_set(f), lid.matrix_world.translation.copy())[1]
    off = Vector((0.0, 0.13, 0.04))                                    # the wrist, back from the lid's near edge
    keys = [(1, lid_w(1) + off + Vector((0, 0.06, 0.05))), (fp - 6, lid_w(fp - 6) + off)]
    for f in (fp, fp + 6, n):
        keys.append((f, lid_w(f) + off))
    key_target(you, "Right", "lidhand", keys, pole=you.world("RightArm", frame=1) + Vector((-0.35, 0.1, -0.45)))
    face(you, 1, SNEAKY); face(you, fp, dict(SNEAKY, mouthSmileLeft=0.35, mouthSmileRight=0.35))
    c = info["bed"]
    c0, c1 = Vector((c.x, c.y - 1.3, 4.3)), Vector((c.x, c.y - 1.15, 4.1))
    tgt = Vector((c.x, c.y + 0.75, 0.6))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(tgt))
    cam.key(1, loc=tuple(c0), target=tuple(tgt)); cam.key(n, loc=tuple(c1), target=tuple(tgt))
    return n


@shot
def sh17():
    """and start kissing the back of your hand, - from the foot of the bed, over the sleeping couple: behind their
    headboard you lift the back of your hand to your lips and kiss it, slowly, eyes closed."""
    n = frames_of("sh17")
    info = cin.bedroom()
    couple_in_bed(info)
    you, pop, _ = you_in_chair(info)
    ks = [at("sh17", t) for t in (24.70, 26.12)]
    hand_kiss(you, ks, f_up=ks[0] - 2, n=n)
    c = info["bed"]; p = chair_spot(info)
    c0, c1 = Vector((c.x + 0.12, c.y - 0.95, 1.95)), Vector((c.x + 0.1, c.y - 0.75, 1.9))
    tgt = Vector((p.x, p.y - 0.6, 0.98))
    cam = Cam(lens=36, loc=tuple(c0), target=tuple(tgt))
    cam.key(1, loc=tuple(c0), target=tuple(tgt)); cam.key(n, loc=tuple(c1), target=tuple(tgt))
    face_light(cam, energy=3, size=1.0, color=(0.55, 0.65, 1.0))
    return n


@shot
def sh18():
    """loud, wet, - close on you: smooch after wet smooch on the back of your hand."""
    n = frames_of("sh18")
    info = cin.bedroom()
    couple_in_bed(info)
    you, pop, _ = you_in_chair(info)
    ks = [at("sh18", t) for t in (26.93, 27.84)]
    ks = [max(4, ks[0])] + ks[1:]
    hand_kiss(you, ks, f_up=1, n=n)
    _update()
    hd = you.world("Head") + Vector((0, 0, -0.03))
    c0, c1 = hd + Vector((0.2, -0.95, 0.04)), hd + Vector((0.17, -0.8, 0.035))
    cam = Cam(lens=50, loc=tuple(c0), target=tuple(hd))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=3, size=0.8, color=(0.55, 0.65, 1.0))
    return n


@shot
def sh19():
    """until sunrise. - the whole room: the window turns from night to orange dawn; you're still at it behind the
    headboard; below you the couple lies wide awake, staring at the ceiling."""
    n = frames_of("sh19")
    info = cin.bedroom()
    couple_in_bed(info, awake=(1, HORROR))
    you, pop, _ = you_in_chair(info)
    ks = [at("sh19", t) for t in (28.9, 29.64, 30.3)]
    hand_kiss(you, ks, f_up=1, n=n)
    sky = info["sky"]
    col = sky.inputs["Color"]; stg = sky.inputs["Strength"]
    for f, cc, st in ((1, (0.05, 0.09, 0.25), 1.0), (int(n * 0.5), (0.6, 0.3, 0.25), 2.0), (n, (1.0, 0.55, 0.22), 4.0)):
        col.default_value = (*cc, 1); col.keyframe_insert("default_value", frame=f)
        stg.default_value = st; stg.keyframe_insert("default_value", frame=f)
    x, y, z = cin.BWIN
    sunL = area("bed_sunrise", (x - 0.3, y, z + 0.2), (info["bed"].x - 0.4, info["bed"].y + 0.6, 0.6), energy=0, size=1.2,
                color=(1.0, 0.6, 0.3), shadow=True)
    cin.key_energy(sunL, [(1, 0), (int(n * 0.35), 10), (n, 140)])
    cin.key_energy(info["moon"], [(1, 70), (n, 15)])
    c = info["bed"]
    c0, c1 = Vector((c.x - 1.55, c.y - 2.55, 1.75)), Vector((c.x - 1.4, c.y - 2.35, 1.7))
    tgt = Vector((c.x + 0.35, c.y + 0.9, 0.85))
    cam = Cam(lens=24, loc=tuple(c0), target=tuple(tgt))
    cam.key(1, loc=tuple(c0), target=tuple(tgt)); cam.key(n, loc=tuple(c1), target=tuple(tgt))
    return n


# ============================================================================ tests
@test(3)
def t_bed():
    info = cin.bedroom()
    couple_in_bed(info)
    you_in_chair(info)
    c = info["bed"]
    Cam(lens=24, loc=(c.x - 1.55, c.y - 2.55, 1.75), target=(c.x + 0.35, c.y + 0.9, 0.85))
