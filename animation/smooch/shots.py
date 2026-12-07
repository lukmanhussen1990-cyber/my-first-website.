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
    # hands: her near (camera-side) hand on his cheek; his near hand on her waist; the outer hands in their laps
    bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
    M = a.rig.matrix_world @ a.rig.pose.bones["Head"].matrix
    R = M.to_3x3()
    lat = (R @ Vector((1, 0, 0))).normalized()
    if lat.y > 0:
        lat = -lat
    pl = vpos(a, ia, 1)
    cheek = empty(f"cheek_{a.name}", pl + lat * 0.06 + (R @ Vector((0, 1, 0))).normalized() * 0.015
                  - (R @ Vector((0, 0, 1))).normalized() * 0.055)
    a.attach(cheek, "Head", keep_world=True)
    side_b = "Left" if (b.world("LeftHand", frame=1).y < b.world("RightHand", frame=1).y) else "Right"
    hand_ik(b, side_b, cheek)
    side_a = "Left" if (a.world("LeftHand", frame=1).y < a.world("RightHand", frame=1).y) else "Right"
    waist = empty(f"waist_{b.name}", b.world("Spine", frame=1) + Vector((0.0, -0.13, -0.03)))
    hand_ik(a, side_a, waist)
    for ch, s_ in ((a, "Right" if side_a == "Left" else "Left"), (b, "Right" if side_b == "Left" else "Left")):
        p = ch.world("Hips", frame=1) + (ch.rig.matrix_world.to_3x3() @ Vector((0.0, -0.27, 0.13)))
        t = empty(f"lap_{ch.name}_{s_}", p); hand_ik(ch, s_, t)
    return mid


# ============================================================================ tests
def _cin_setup():
    st = cin.cinema()
    you = person("sm_guy", tag="you")
    in_seat(you, 4, 6, look=SCREEN_PT)
    face(you, 1, {"browDownLeft": 0.35, "browDownRight": 0.35, "mouthPressLeft": 0.35, "mouthPressRight": 0.35,
                  "mouthRollLower": 0.15})
    bf, gf = person("sm_bf", tag="bf"), person("sm_gf", tag="gf")
    mid = kiss(bf, gf, 5, 6, 3)
    for nm, r, i in (("sm_ex1", 3, 2), ("sm_ex2", 2, 9), ("sm_ex3", 2, 10), ("sm_ex4", 6, 1), ("sm_ex5", 5, 11)):
        ch = person(nm, tag=nm)
        in_seat(ch, r, i, hands="arms" if nm != "sm_ex3" else "lap", look=SCREEN_PT)
    return you, bf, gf, mid


@test(3)
def t_cin_front():
    you, bf, gf, mid = _cin_setup()
    head = you.world("Head", frame=1)
    Cam(lens=35, loc=(head.x + 0.25, head.y - 1.25, head.z + 0.2), target=(head.x + 0.1, head.y + 0.5, head.z + 0.25))


@test(3)
def t_cin_kiss():
    you, bf, gf, mid = _cin_setup()
    Cam(lens=50, loc=(mid.x + 0.05, mid.y - 1.1, mid.z + 0.02), target=(mid.x, mid.y, mid.z - 0.05))


@test(3)
def t_cin_wide():
    you, bf, gf, mid = _cin_setup()
    Cam(lens=24, loc=(2.6, -3.2, 2.4), target=(-0.4, 4.0, 1.6))
