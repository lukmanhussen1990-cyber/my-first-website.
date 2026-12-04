"""Shot definitions for Episode 27 "Twins": you're sick of your gay neighbor, Dale - he ruined your life, he got you
pregnant (nobody knows how). Now you've got a one-month-old baby that looks exactly like Dale: same face, same
cornrows, same creepy smile. You move across town: Dale moves in next door with a diaper bag. You hire a babysitter:
Dale in a blonde wig. Daycare: every baby there is Dale. Court: the judge, the jury and your lawyer are Dale. The
baby's first word is "Mommy." - looking at you. Then you feel a kick: pregnant again. Twins.
Same pipeline as before (imports episode 26 -> 25 -> ...). Costumes are scene objects built here: the baby is Dale's
own rig (the beach build, nothing on but a diaper made from his hips) scaled down with a baby's big head and short
limbs; your pregnant belly is a displacement of your body and clothes (a dome on the front, keyed); the judge's robe
is his jacket darkened; the babysitter's wig is the recipe variant dale_ref_wig (like ep26's beach Dale)."""
import bpy, bmesh, json, math, os, random, re, sys, importlib.util
from mathutils import Vector, Euler, Matrix
import lib
from lib import (empty, mat_flat, mat_tex, box, plane, decal, cylinder, world_color, sun, area, point, Cam, key_loc,
                 key_rot, key_scale)
import cuts

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "world"))
import neighborhood as nb  # noqa: E402
import rooms, living, cast, family as fam, vacation as vc  # noqa: E402


def _load(modname, folder):
    spec = importlib.util.spec_from_file_location(modname, os.path.join(_HERE, "..", folder, "shots.py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[modname] = m
    spec.loader.exec_module(m)
    return m


ep26 = _load("ep26shots", "ep26")         # newest episode (its chain: 25, 24, ... 1)
ep25, ep24, ep23, ep2, ep1 = ep26.ep25, ep26.ep24, ep26.ep23, ep26.ep2, ep26.ep1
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
SWEET, CHEESE, ANNOYED, JAZZ, KISSY, EXHAUSTED = ep26.SWEET, ep26.CHEESE, ep26.ANNOYED, ep26.JAZZ, ep26.KISSY, ep26.EXHAUSTED
face_light, look_keys, glue, idle = ep24.face_light, ep24.look_keys, ep24.glue, ep24.idle
pose_seq, merge, fwd_of, right_of, _update = ep24.pose_seq, ep24.merge, ep24.fwd_of, ep24.right_of, ep24._update
grip, grip_at, fingers, eye, head_follower = ep24.grip, ep24.grip_at, ep24.fingers, ep24.eye, ep24.head_follower
key_obj, floor_feet, cam_eye, plant_feet, sparkle = ep24.key_obj, ep24.floor_feet, ep24.cam_eye, ep24.plant_feet, ep24.sparkle
cut_cam, hide_keys, blink, breathe, auto_blink = ep25.cut_cam, ep25.hide_keys, ep25.blink, ep25.breathe, ep25.auto_blink
orient, key_orient, sweat, aim_between = ep25.orient, ep25.key_orient, ep25.sweat, ep25.aim_between
arms_crossed = ep25.arms_crossed
hand_on, skin_front, sink, hand_frame, hollow = ep26.hand_on, ep26.skin_front, ep26.sink, ep26.hand_frame, ep26.hollow
fingers2, best_pole, clamp_reach, touch = ep26.fingers2, ep26.best_pole, ep26.clamp_reach, ep26.touch
handheld, front_yard, FENCE_X = ep26.handheld, ep26.front_yard, ep26.FENCE_X
LEVEL, SIT, STAND = ep24.LEVEL, ep24.SIT, ep24.STAND
seat_on, settle = ep24.seat_on, ep2.settle
src = ep2.src
D27 = os.path.join(lib.SCRATCH, "ep27", "decals")

SHOTS = {}
FREEZE = {}                 # shot -> frame held to the end (render_shot.py)
POST = {}                   # shot -> post effects composited onto the rendered frames (post_fx.py)
TWO_D = {}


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
            return n
        run.__name__ = fn.__name__
        SHOTS[fn.__name__] = run
        return run
    return deco


_current = [""]
CALM, UPSET, PANT = (3.6, 0.5), (2.2, 0.8), (1.1, 1.6)
BREATH = {}
NO_BLINK = set()


def frames_of(name):
    return cuts.frames_of(name)


def at(name, t):
    """The shot frame at which voiceover time t (seconds) falls."""
    return cuts.t_of(name, t)


def dc(name):
    return os.path.join(D27, name)


_WORDS = []


def vo_words():
    if not _WORDS:
        _WORDS.extend(json.load(open(os.path.join(lib.SCRATCH, "ep27", "words.json"))))
    return _WORDS


def say(ch, sh, t0, t1, amp=1.0, rest=0.03):
    """Mouth the words the voiceover speaks between t0 and t1 (ep26's say, on this episode's transcript)."""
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
DREAD = dict(STUNNED, mouthFrownLeft=0.45, mouthFrownRight=0.45, browInnerUp=0.75, eyeWideLeft=0.35, eyeWideRight=0.35)
# (your slow realisation: eyes a little wide, mouth turned down, inner brows up)
MISERABLE = dict(EXHAUSTED, mouthFrownLeft=0.6, mouthFrownRight=0.6, jawOpen=0.08)
FOND = dict(SMILE, mouthSmileLeft=0.6, mouthSmileRight=0.6, cheekSquintLeft=0.3, cheekSquintRight=0.3,
            browInnerUp=0.3)
# (a tired, loving smile at your baby)


# ============================================================================ cast
def hide_parts(ch, *frags):
    for o in ch.meshes:
        if any(f in o.name.lower() for f in frags):
            o.hide_render = True; o.hide_viewport = True


def you(loc=(0, 0, 0), rot_z=0.0):
    """The main guy (white tee, jeans, sneakers)."""
    return cast.you(loc, rot_z=rot_z)


def dale(loc=(0, 0, 0), rot_z=0.0):
    """Dale (dark jacket, jeans, cornrows)."""
    return cast.dale(loc, rot_z=rot_z)


def dale_wig(loc=(0, 0, 0), rot_z=0.0):
    """Dale the babysitter: the same Dale in a long platinum-blonde wig."""
    return cast.load("dale_ref_wig", loc, rot_z=rot_z, tag="dalewig")


def doctor(loc=(0, 0, 0), rot_z=0.0):
    """The doctor: Brenda (the HR lady's build) in a white coat - her trouser suit turned clinical white."""
    ch = cast.load("hr", loc, rot_z=rot_z, tag="doctor")
    for o in ch.meshes:
        if "suit" in o.name.lower():
            for m in o.data.materials:
                for nd in m.node_tree.nodes:
                    if nd.type == "BSDF_PRINCIPLED":
                        nd.inputs["Base Color"].default_value = (0.92, 0.93, 0.95, 1.0)
                        lk = nd.inputs["Base Color"].links
                        for l in list(lk):
                            m.node_tree.links.remove(l)
                        nd.inputs["Roughness"].default_value = 0.7
                    if nd.type == "NORMAL_MAP":
                        nd.inputs["Strength"].default_value = 0.25
    return ch


def judge_robe(ch):
    """Dale's jacket (and jeans) darkened to a judge's black robe."""
    for o in ch.meshes:
        if "casualsuit" in o.name.lower():
            for m in o.data.materials:
                for nd in m.node_tree.nodes:
                    if nd.type == "BSDF_PRINCIPLED":
                        for l in list(nd.inputs["Base Color"].links):
                            m.node_tree.links.remove(l)
                        nd.inputs["Base Color"].default_value = (0.018, 0.018, 0.022, 1.0)
                        nd.inputs["Roughness"].default_value = 0.45
                        if "Coat Weight" in nd.inputs:
                            nd.inputs["Coat Weight"].default_value = 0.15


# ---------------------------------------------------------------------------- the baby (mini Dale)
BABY_S = 0.36            # the rig's scale (Dale's 2 m -> a toddler-sized baby: readable on a phone)
BABY_HEAD = 2.0          # the head bone's scale: a baby's big head on Dale's own face
BABY_LEG = (1.12, 0.72, 1.12)     # thigh bone scale (x, length, z): short chubby legs (shin and foot follow, aligned)
BABY_ARM = (1.1, 0.82, 1.1)       # upper arm likewise
BABY_TUM = (1.2, 1.0, 1.2)        # the lower back: a round baby tummy (the chest above keeps its width)


def _body_rest(body):
    """The body's rest coordinates with the character's phenotype shape keys mixed in (numpy N x 3)."""
    import numpy as np
    nb_ = len(body.data.vertices)
    skd = body.data.shape_keys
    co = np.empty(nb_ * 3, np.float32)
    if not skd:
        body.data.vertices.foreach_get("co", co)
        return co.reshape(-1, 3)
    skd.reference_key.data.foreach_get("co", co); base = co.reshape(-1, 3).copy()
    out = base.copy()
    for kb in skd.key_blocks:
        if kb == skd.reference_key or kb.mute or kb.value == 0 or kb.name.startswith(("mouth", "jaw", "eye", "brow",
                                                                                         "cheek", "nose", "tongue")):
            continue
        kc = np.empty(nb_ * 3, np.float32); kb.data.foreach_get("co", kc)
        out += kb.value * (kc.reshape(-1, 3) - base)
    return out


def diaper(ch, name=None):
    """A white diaper on Dale's hips: the body's own hip faces between a waistband and leg openings that rise from
    the crotch to the hips (a brief's cut), copied out as a new skinned object, pushed out along the normals (puffy)
    with a little thickness; white cotton with a soft quilted bump."""
    import numpy as np
    body = ch.body
    B = ch.rig.data.bones
    hip_z = B["LeftUpLeg"].head_local.z
    co = _body_rest(body)
    bodyg = body.vertex_groups.get("body")
    names = {g.index: g.name for g in body.vertex_groups}
    bone_names = {b.name for b in B}
    hipset = {"Hips", "LHipJoint", "RHipJoint", "LeftUpLeg", "RightUpLeg", "LowerBack"}
    nv = len(body.data.vertices)
    ok = np.zeros(nv, bool)
    for v in body.data.vertices:
        if bodyg is not None and not any(g.group == bodyg.index and g.weight > 0.5 for g in v.groups):
            continue
        bg = [g for g in v.groups if names[g.group] in bone_names]
        if bg and names[max(bg, key=lambda g: g.weight).group] in hipset:
            ok[v.index] = True
    X, Y, Z = co[:, 0], co[:, 1], co[:, 2]
    mid = ok & (np.abs(X) < 0.015) & (Z < hip_z)
    crotch_z = float(Z[mid].min()) if mid.any() else hip_z - 0.12
    band_z = hip_z + 0.075
    leg_z = crotch_z - 0.02 + 0.55 * np.clip(np.abs(X) - 0.03, 0, None)      # the leg openings (rise to the sides)
    inside = ok & (Z <= band_z) & (Z >= leg_z)
    faces = [p for p in body.data.polygons if all(inside[i] for i in p.vertices)]
    used = sorted({i for p in faces for i in p.vertices})
    remap = {i: k for k, i in enumerate(used)}
    nm = name or f"{ch.name}.diaper"
    me = bpy.data.meshes.new(nm)
    me.from_pydata([tuple(co[i]) for i in used], [], [[remap[i] for i in p.vertices] for p in faces])
    me.update()
    ob = bpy.data.objects.new(nm, me)
    for c in body.users_collection:
        c.objects.link(ob)
    ob.parent = ch.rig
    for g in body.vertex_groups:
        if g.name in bone_names:
            ob.vertex_groups.new(name=g.name)
    for i in used:
        for g in body.data.vertices[i].groups:
            gn = names[g.group]
            if gn in bone_names and g.weight > 0:
                ob.vertex_groups[gn].add([remap[i]], g.weight, "REPLACE")
    for p in me.polygons:
        p.use_smooth = True
    am = ob.modifiers.new("Armature", "ARMATURE"); am.object = ch.rig
    dm = ob.modifiers.new("puff", "DISPLACE"); dm.direction = "NORMAL"; dm.mid_level = 0.0; dm.strength = 0.022
    so = ob.modifiers.new("thick", "SOLIDIFY"); so.thickness = 0.008; so.offset = 1.0
    ob.modifiers.new("smooth", "SUBSURF").levels = 1
    m = nb._mat("diaper", lambda: _diaper_mat())
    ob.data.materials.append(m)
    ch.objs.append(ob); ch.meshes.append(ob)
    return ob


def _diaper_mat():
    m = bpy.data.materials.new("ep27_diaper"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.93, 0.94, 0.96, 1.0)
    b.inputs["Roughness"].default_value = 0.85
    tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "BANDS"; wv.inputs["Scale"].default_value = 9.0; wv.inputs["Distortion"].default_value = 1.5
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    bm_ = nt.nodes.new("ShaderNodeBump"); bm_.inputs["Strength"].default_value = 0.12
    nt.links.new(wv.outputs["Fac"], bm_.inputs["Height"]); nt.links.new(bm_.outputs["Normal"], b.inputs["Normal"])
    return m


def baby(loc=(0, 0, 0), rot_z=0.0, tag="baby", scale=BABY_S):
    """The baby: Dale's rig (the beach build: no clothes, his cornrows and face) scaled down, with a baby's big head
    and short limbs, in a diaper. Returns the Char."""
    ch = cast.load("dale_ref_beach", loc, rot_z=rot_z, tag=tag)
    hide_parts(ch, "sunglass", "thong")
    diaper(ch)
    ch.rig.scale = (scale, scale, scale)
    pb, bd = ch.rig.pose.bones, ch.rig.data.bones
    pb["Head"].scale = (BABY_HEAD,) * 3
    pb["LowerBack"].scale = BABY_TUM
    bd["Spine"].inherit_scale = "ALIGNED"; bd["Spine1"].inherit_scale = "NONE"
    for s in ("Left", "Right"):
        pb[f"{s}UpLeg"].scale = BABY_LEG
        pb[f"{s}Arm"].scale = BABY_ARM
        for b in (f"{s}Leg", f"{s}Foot", f"{s}ToeBase", f"{s}ForeArm", f"{s}Hand", f"{s[0]}Thumb", f"{s}FingerBase",
                  f"{s}HandFinger1"):
            bd[b].inherit_scale = "ALIGNED"
    ch.baby = True
    return ch


# ---------------------------------------------------------------------------- the pregnant belly


def _dome(co, c, radius, depth, y_front, pw=0.8):
    """Dome weights (1 at c on the front, 0 at the rim) over rest coordinates co (N x 3)."""
    import numpy as np
    rx, rz_up, rz_dn = radius
    dx = (co[:, 0] - c[0]) / rx
    dzv = co[:, 2] - c[2]
    dz = np.where(dzv > 0, dzv / rz_up, dzv / rz_dn)
    dy = np.clip(co[:, 1] - y_front, 0, None) / depth
    r2 = dx * dx + dz * dz + dy * dy
    return np.where(r2 < 1, (1 - np.clip(r2, 0, 1)) ** pw, 0.0)


def _front_y(ch, x, z):
    import numpy as np
    co = _body_rest(ch.body)
    sel = (np.abs(co[:, 0] - x) < 0.03) & (np.abs(co[:, 2] - z) < 0.03)
    return float(co[sel, 1].min())                                    # (the rig faces -Y: the front is the min y)


def _waist_top(ch, yf):
    """The top of the trousers' waistband at the front (rest z), or None."""
    import numpy as np
    for o in ch.meshes:
        if "pants" in o.name.lower() and not o.hide_render:
            co = _body_rest(o)
            sel = (np.abs(co[:, 0]) < 0.06) & (co[:, 1] < yf + 0.08)
            if sel.any():
                return float(co[sel, 2].max())
    return None


def belly(ch, keys=((1, 1.0),), name="belly", center=(0.0, 0.06), radius=(0.18, 0.27, 0.15), depth=0.18,
          bulge=0.13, back=0.16):
    """A pregnant belly: a dome of weights on the front of the body (computed from the rest shape, so the body and
    the tee and jeans over it move together) casts each mesh toward a sphere `back` behind the belly's front, of
    radius back + bulge (the clothes a little bigger, so they stay outside). The sphere's centre rides the lower
    back. keys = [(frame, size 0..1)]. center = (x, dz above the lower-back joint). Returns the Cast modifiers."""
    import numpy as np
    B = ch.rig.data.bones
    zc = B["LowerBack"].head_local.z + center[1]
    yf = _front_y(ch, center[0], zc)
    zj = _waist_top(ch, yf)                                           # (the dome ends just above the waistband:
    if zj is not None:                                                # the tee hem tucked under it can't cross it)
        radius = (radius[0], radius[1], max(0.06, min(radius[2], zc - zj - 0.004)))
    c_rest = Vector((center[0], yf + back, zc))
    _update()
    ce = empty(f"ep27_{name}_c_{ch.name}", ch.rig.matrix_world @ c_rest)
    ch.attach(ce, "LowerBack")
    mods = []
    for o in ch.meshes:
        if o.hide_render:
            continue
        co = _body_rest(o)
        w = _dome(co, (c_rest.x, c_rest.y, c_rest.z), radius, depth, yf, pw=1.4)   # (a soft rim: a steep one sheared
                                                                                    # the tee's hem into a ragged edge)
        if w.max() <= 0:
            continue
        vg = o.vertex_groups.get(f"ep27_{name}") or o.vertex_groups.new(name=f"ep27_{name}")
        for i in np.nonzero(w > 1e-4)[0]:
            vg.add([int(i)], float(w[i]), "REPLACE")
        lo = o.name.lower()
        extra = -0.01 if o is ch.body else 0.016 if "shirt" in lo else 0.008
        cm = o.modifiers.new(f"ep27_{name}", "CAST")
        cm.cast_type = "SPHERE"; cm.object = ce; cm.use_transform = True
        cm.use_radius_as_size = False; cm.radius = 0.0; cm.size = back + bulge + extra
        cm.vertex_group = vg.name
        for f, sz in keys:
            cm.factor = sz; cm.keyframe_insert("factor", frame=max(1, f))
        mods.append(cm)
    return mods


def kick(ch, frames, name="kick", center=(0.06, 0.05), size=0.05, d=0.035):
    """A kick from inside: a small bump pushes the belly (and the tee) out for a few frames at each of `frames`
    (a Displace along the normals, on a small dome of weights)."""
    import numpy as np
    keys = {}
    for f in frames:
        for df, v in ((-3, 0.0), (0, 1.0), (2, 0.85), (7, 0.0)):
            if f + df >= 1:
                keys[f + df] = v
    B = ch.rig.data.bones
    zc = B["LowerBack"].head_local.z + center[1]
    yf = _front_y(ch, center[0], zc)
    mods = []
    for o in ch.meshes:
        if o.hide_render:
            continue
        co = _body_rest(o)
        w = _dome(co, (center[0], yf, zc), (size, size, size), 0.06, yf)
        if w.max() <= 0:
            continue
        vg = o.vertex_groups.get(f"ep27_{name}") or o.vertex_groups.new(name=f"ep27_{name}")
        for i in np.nonzero(w > 1e-4)[0]:
            vg.add([int(i)], float(w[i]), "REPLACE")
        k = 1.0 if o is ch.body else 1.12
        dm = o.modifiers.new(f"ep27_{name}", "DISPLACE")
        dm.direction = "NORMAL"; dm.mid_level = 0.0; dm.vertex_group = vg.name
        for f in sorted(keys):
            dm.strength = k * d * keys[f]; dm.keyframe_insert("strength", frame=f)
        mods.append(dm)
    return mods


# ============================================================================ tests
@test(3)
def t_cast():
    """Lineup: you pregnant, the baby, Dale, Dale in the wig, the doctor."""
    world_color((0.6, 0.62, 0.66), 0.9)
    sun(energy=3.0, rot=(55, 0, -30))
    plane("floor", (20, 20), (0, 0, 0), mat_flat("tfloor", (0.5, 0.5, 0.5), rough=0.9))
    y = you((-1.2, 0, 0)); pose(y, STAND); floor_feet(y); belly(y)
    b = baby((-0.45, 0, 0)); pose(b, STAND); floor_feet(b)
    face(b, 1, CREEPY_SMILE)
    d = dale((0.3, 0, 0)); pose(d, STAND); floor_feet(d); face(d, 1, CREEPY_SMILE)
    if os.path.exists(os.path.join(lib.CHARDIR, "dale_ref_wig.blend")):
        w = dale_wig((1.1, 0, 0)); pose(w, STAND); floor_feet(w); face(w, 1, KISSY)
    doc = doctor((1.9, 0, 0)); pose(doc, STAND); floor_feet(doc)
    cam = Cam(lens=30, loc=(0.35, -6.2, 1.2), target=(0.35, 0, 0.95))
    face_light(cam, energy=20, size=2.0)


@test(3)
def t_baby():
    """The baby close: front and three-quarter."""
    world_color((0.6, 0.62, 0.66), 0.9)
    sun(energy=3.0, rot=(55, 0, -30))
    plane("floor", (20, 20), (0, 0, 0), mat_flat("tfloor", (0.5, 0.5, 0.5), rough=0.9))
    b = baby((0, 0, 0)); pose(b, STAND); floor_feet(b); face(b, 1, CREEPY_SMILE)
    b2 = baby((0.55, 0.3, 0), rot_z=-35, tag="baby2"); pose(b2, STAND); floor_feet(b2); face(b2, 1, CREEPY_SMILE)
    y = you((-0.7, 0.5, 0), rot_z=40); pose(y, STAND); floor_feet(y); belly(y)
    cam = Cam(lens=40, loc=(0.1, -3.0, 0.75), target=(0.05, 0, 0.55))
    face_light(cam, energy=15, size=1.5)


@test(5)
def t_close():
    """Close-ups: the baby's face (front), your belly (side), Dale's wig (front)."""
    world_color((0.6, 0.62, 0.66), 0.9)
    sun(energy=3.0, rot=(55, 0, -30))
    plane("floor", (20, 20), (0, 0, 0), mat_flat("tfloor", (0.5, 0.5, 0.5), rough=0.9))
    b = baby((0, 0, 0)); pose(b, STAND); floor_feet(b); face(b, 1, CREEPY_SMILE)
    y = you((1.6, 0.4, 0), rot_z=-90); pose(y, STAND); floor_feet(y); belly(y)
    w = dale_wig((-1.4, 0.6, 0), rot_z=0); pose(w, STAND); floor_feet(w); face(w, 1, KISSY)
    _update()
    hb = b.world("Head")
    cam = Cam(lens=50, loc=tuple(hb + Vector((0.12, -1.0, 0.0))), target=tuple(hb + Vector((0, 0, -0.08))))
    cam.key(1, loc=tuple(hb + Vector((0.12, -1.0, 0.0))), target=tuple(hb + Vector((0, 0, -0.08))))
    sp = y.world("Spine")
    cut_cam(cam, 2, tuple(sp + Vector((-0.3, -2.6, 0.05))), tuple(sp + Vector((0, 0, -0.12))))
    cut_cam(cam, 3, tuple(sp + Vector((-2.0, -1.5, 0.2))), tuple(sp + Vector((0, 0, -0.12))))
    face_light(cam, energy=15, size=1.5)


def _set_test(build, cam_loc, cam_tg, lens=24):
    world_color((0.6, 0.62, 0.66), 0.5)
    build()
    cam = Cam(lens=lens, loc=cam_loc, target=cam_tg)
    face_light(cam, energy=10, size=2.0)


@test(1)
def t_nursery():
    _set_test(lambda: fam.nursery(D27), (-0.6, -2.0, 1.5), (0.4, 2.0, 0.9))


@test(1)
def t_clinic():
    _set_test(lambda: fam.clinic(None, D27), (-1.2, -1.8, 1.6), (0.6, 1.2, 0.9))


@test(1)
def t_door_out():
    _set_test(lambda: fam.front_door(D27), (0.3, -2.6, 1.5), (0.0, 0.5, 1.2), lens=28)


@test(1)
def t_door_in():
    def b():
        info = fam.front_door(D27)
        info["hinge"].rotation_euler.z = math.radians(95)
    _set_test(b, (0.2, 2.8, 1.55), (0.0, -2.0, 1.2), lens=28)


@test(1)
def t_daycare():
    _set_test(lambda: fam.daycare(D27), (-1.0, -2.6, 1.6), (0.2, 2.5, 0.6))


@test(1)
def t_court():
    _set_test(lambda: fam.courtroom(D27), (-1.5, -4.0, 1.8), (0.8, 3.0, 1.2), lens=22)


# ============================================================================ helpers (this episode)
def clones(ch, places, name="clone"):
    """Copies of a posed character as collection instances (the same motion, one set of meshes in memory): the
    character's own collection is taken out of the scene and shown only through empties at places =
    [(loc, rot_z_deg)]. Build and pose the original at the origin, facing -Y."""
    coll = ch.rig.users_collection[0]
    sc = bpy.context.scene
    if sc.collection.children.get(coll.name):
        sc.collection.children.unlink(coll)
    out = []
    for k, (loc, rz) in enumerate(places):
        e = bpy.data.objects.new(f"{name}{k}", None)
        e.instance_type = "COLLECTION"; e.instance_collection = coll
        e.location = Vector(loc); e.rotation_euler = (0, 0, math.radians(rz))
        sc.collection.objects.link(e)
        out.append(e)
    return out


def key_target(ch, side, name, keys, pole=None, pole_angle=-90.0, interp=None):
    """An arm IK target keyed through world points, keys = [(frame, point)]; pole: where the elbow points."""
    t = empty(f"{name}_{ch.name}_{side}", tuple(keys[0][1]))
    for f, p in keys:
        key_obj(t, f, tuple(p))
    if interp and t.animation_data:
        for fc in t.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = interp
    if pole is not None:
        pe = empty(f"{t.name}_pole", tuple(pole))
        c = ch.ik(f"{side}ForeArm", t, chain=2, pole=pe); c.pole_angle = math.radians(pole_angle)
    else:
        c = ch.ik(f"{side}ForeArm", t, chain=2)
    return t, c


def palms_up(ch, f_on, f_full, name="palms"):
    """Both hands turned palm-up (a shrug): the hands' rotation from frame f_full, faded in from f_on."""
    _update(f_full)
    F, Rt = fwd_of(ch), right_of(ch)
    for side, s in (("Left", -1), ("Right", 1)):
        fingers(ch, side, [(1, 8, 5)])                                  # (the curl first: hand_frame measures it)
        o = hand_frame(ch, side, f_full, F * 0.75 + Rt * (s * 0.55) + Vector((0, 0, 0.1)), Rt * s + Vector((0, 0, -0.15)),
                       ch.rig, f"{name}_{ch.name}_{side}")
        c = ch.rig.pose.bones[f"{side}Hand"].constraints[-1]
        for f, v in ((1, 0.0), (f_on, 0.0), (f_full, 1.0)):
            c.influence = v; c.keyframe_insert("influence", frame=max(1, f))


def shrug(ch, f0, f1, n, spread=0.42, lift=0.0, name="shrug"):
    """A big shrug: from the arms at the sides (f0) out to the hands open beside the hips, palms up (f1)."""
    _update(f1)
    hd = ch.world("Head"); F, Rt = fwd_of(ch), right_of(ch)
    for side, s in (("Left", -1), ("Right", 1)):
        sh = ch.world(f"{side}Arm")
        rest = sh + Rt * (s * 0.12) + Vector((0, 0, -0.5)) + F * 0.05
        out = hd + Rt * (s * spread) + F * 0.38 + Vector((0, 0, -0.62 + lift))
        key_target(ch, side, name, [(1, rest), (f0, rest), (f1, out), (n, out + Vector((0, 0, 0.015)))],
                   pole=sh + Rt * (s * 0.35) + Vector((0, 0, -0.45)) - F * 0.25)
    palms_up(ch, f0, f1, name=f"{name}_palm")


def rain_cloud(name, center, n, f_in=1, drops=16, seed=4, fall=0.62, period=8):
    """A little grey rain cloud (a cluster of puffs) at center, popping in at f_in, with streaks of rain falling
    from it (each drop loops: a straight fall, then back up under the cloud)."""
    root = empty(name, tuple(center))
    for f, s in ((max(1, f_in - 1), 0.001), (f_in + 4, 0.84), (f_in + 7, 0.75)):
        key_obj(root, f); root.scale = (s, s, s); root.keyframe_insert("scale", frame=f)
    grey = nb._mat("raincloud", lambda: mat_flat("ep27_cloud", (0.16, 0.17, 0.2), rough=1.0))
    for k, (dx, dy, dz, rad) in enumerate(((0, 0, 0, 0.15), (0.14, 0.02, -0.03, 0.12), (-0.14, 0.0, -0.03, 0.12),
                                           (0.06, 0.05, 0.08, 0.11), (-0.07, -0.04, 0.07, 0.11), (0.24, 0, -0.06, 0.08),
                                           (-0.24, 0.02, -0.06, 0.085), (0, 0.1, -0.02, 0.1), (0, -0.1, -0.02, 0.1))):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rad, location=(dx, dy, dz), segments=20, ring_count=10)
        o = bpy.context.object; o.name = f"{name}_puff{k}"; o.data.materials.append(grey); bpy.ops.object.shade_smooth()
        o.parent = root
    wet = nb._mat("raindrop", lambda: mat_flat("ep27_rain", (0.3, 0.45, 0.75), rough=0.1))
    r = random.Random(seed)
    for k in range(drops):
        x, y = r.uniform(-0.22, 0.22), r.uniform(-0.09, 0.09)
        ln = fall * r.uniform(0.75, 1.0)
        d = cylinder(f"{name}_drop{k}", 0.0028, 0.06, (x, y, -0.08), wet, verts=6)
        d.parent = root
        ph = r.randint(0, period - 1)
        for f in range(f_in - period + ph, n + period, period):
            d.location = (x, y, -0.08); d.keyframe_insert("location", index=2, frame=f)
            d.location = (x, y, -0.08 - ln); d.keyframe_insert("location", index=2, frame=f + period - 1)
        for fc in d.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
        hide_keys(d, [(1, True), (f_in + 3, False)])
    return root


# ============================================================================ SHOTS: the neighbour
YOU_YARD = Vector((5.25, 0.8, 0.0))            # you on your lawn, the tall fence to Dale's (x = 6.5) behind you
YOU_YARD_ROT = -90.0                           # (facing -X: the camera looks +X at you, over your lawn)
DALE_FENCE = Vector((FENCE_X + 0.32, 0.32, 0.0))
DALE_UP = 0.24                                 # Dale stands on something: his whole face clears the 1.8 m fence


def dale_over_fence(n, wave_from=None, faces=((1, None),)):
    """Dale behind the tall fence, chin over the top, fingers curled over it (the right hand wiggles a wave)."""
    d = dale(tuple(DALE_FENCE), rot_z=-90.0)
    pose(d, merge(STAND, {"lowerneck": {"rx": -6}, "upperneck": {"rx": -4}}))
    floor_feet(d, z=0.0)
    d.rig.location.z += DALE_UP
    hy = DALE_FENCE.y
    for side, s_ in (("Left", -1), ("Right", 1)):
        top = Vector((FENCE_X + 0.07, hy + s_ * 0.21, 1.83))
        t = empty(f"fence_{side}", top)
        d.ik(f"{side}ForeArm", t, chain=2)
        aim = empty(f"fenceaim_{side}", top + Vector((-0.12, 0, -0.1)))
        hc = d.rig.pose.bones[f"{side}Hand"].constraints.new("DAMPED_TRACK"); hc.target = aim; hc.track_axis = "TRACK_Y"
        if side == "Right" and wave_from:
            fingers(d, side, [(f, 60 if k % 2 else 15, 25) for k, f in enumerate(range(wave_from, n + 1, 3))])
        else:
            fingers(d, side, [(1, 60, 25)])
    for f, fc in faces:
        face(d, f, fc or CREEPY_SMILE)
    return d


@shot
def sh01():
    """You're sick of your gay neighbor, Dale. - your front lawn: you, fed up, arms crossed, glaring into the lens;
    behind you, over the tall fence, Dale's head - grinning, fingers wiggling a wave."""
    n = frames_of("sh01")
    front_yard()
    y = you(tuple(YOU_YARD), rot_z=YOU_YARD_ROT)
    pose(y, STAND); floor_feet(y)
    face(y, 1, ANNOYED); face(y, at("sh01", 1.0), dict(ANNOYED, eyeBlinkLeft=0.35, eyeBlinkRight=0.35))
    face(y, at("sh01", 2.55), dict(ANNOYED, browDownLeft=0.8, browDownRight=0.8))
    d = dale_over_fence(n, wave_from=8, faces=((1, GRIN_WIDE), (at("sh01", 2.55), CREEPY_SMILE)))
    cp0, cp1 = Vector((2.55, 0.66, 1.64)), Vector((2.85, 0.66, 1.64))
    tg = Vector((5.6, 0.62, 1.52))
    cam = Cam(lens=40, loc=tuple(cp0), target=tuple(tg))
    cam.key(1, loc=tuple(cp0), target=tuple(tg)); cam.key(n, loc=tuple(cp1), target=tuple(tg))
    look_keys(y, cam_eye(cam), [(1, 0.8)])
    look_keys(d, cam_eye(cam), [(1, 1.0)])
    face_light(cam, energy=10, size=1.2)
    return n


@shot
def sh02():
    """He ruined your life. - closer on you: you slump, defeated; a little grey rain cloud pops in over your head and
    rains on you (on a sunny day); Dale still grinning over the fence behind."""
    n = frames_of("sh02")
    front_yard()
    y = you(tuple(YOU_YARD), rot_z=YOU_YARD_ROT)
    SLUMP = merge(STAND, {"lowerneck": {"rx": 22}, "upperneck": {"rx": 12}, "lowerback": {"rx": 10},
                          "lclavicle": {"rz": -6}, "rclavicle": {"rz": 6}})
    pose_seq(y, [(1, STAND), (10, SLUMP), (n, SLUMP)], n)
    floor_feet(y)
    face(y, 1, ANNOYED); face(y, 9, MISERABLE)
    _update(10)
    hd = y.world("Head")
    cl = rain_cloud("cloud02", hd + Vector((0.0, 0.0, 0.55)), n, f_in=at("sh02", 3.32), fall=0.5)
    dale_over_fence(n, wave_from=1, faces=((1, CREEPY_SMILE),))
    cp0, cp1 = Vector((3.25, 0.68, 1.8)), Vector((3.4, 0.68, 1.8))
    tg = Vector((5.6, 0.66, 1.78))
    cam = Cam(lens=38, loc=tuple(cp0), target=tuple(tg))
    cam.key(1, loc=tuple(cp0), target=tuple(tg)); cam.key(n, loc=tuple(cp1), target=tuple(tg))
    face_light(cam, energy=10, size=1.2)
    return n


@shot
def sh03():
    """He got you pregnant. - side view on your lawn: POP - your belly swells to full term in an instant; you jolt,
    arms out, and stare down at it."""
    n = frames_of("sh03")
    front_yard()
    y = you(tuple(YOU_YARD), rot_z=YOU_YARD_ROT)
    fp = at("sh03", 5.3)
    JOLT = merge(STAND, {"lowerneck": {"rx": 26}, "upperneck": {"rx": 14}, "lowerback": {"rx": -6}})
    pose_seq(y, [(1, STAND), (fp, STAND), (fp + 5, JOLT), (n, JOLT)], n)
    floor_feet(y)
    belly(y, keys=((1, 0.0), (fp - 1, 0.0), (fp + 3, 1.12), (fp + 6, 0.95), (fp + 9, 1.0)))
    face(y, 1, MISERABLE); face(y, fp + 1, SHOCK)
    _update(fp + 6)
    F, Rt = fwd_of(y), right_of(y)
    for side, s in (("Left", -1), ("Right", 1)):                       # arms jerk out and back, fingers spread
        sh = y.world(f"{side}Arm")
        rest = sh + Rt * (s * 0.12) + Vector((0, 0, -0.52)) + F * 0.04
        out = sh + Rt * (s * 0.3) + Vector((0, 0, -0.42)) - F * 0.14
        key_target(y, side, "jolt", [(1, rest), (fp, rest), (fp + 4, out), (n, out + Vector((0, 0, 0.015)))],
                   pole=sh + Rt * (s * 0.45) - F * 0.3 + Vector((0, 0, -0.3)))
        fingers(y, side, [(1, 12, 8), (fp, 12, 8), (fp + 4, -5, -10)])
    c = YOU_YARD + Rt * 1.85 + F * 0.4 + Vector((0, 0, 1.25))
    tg = YOU_YARD + F * 0.2 + Vector((0, 0, 1.05))
    cam = Cam(lens=34, loc=tuple(c), target=tuple(tg))
    cam.key(1, loc=tuple(c), target=tuple(tg)); cam.key(n, loc=tuple(c + (tg - c).normalized() * 0.15), target=tuple(tg))
    face_light(cam, energy=10, size=1.2)
    return n


# ============================================================================ SHOTS: the clinic
YOU_EXAM = Vector((-0.35, fam.EXAM.y - 0.12, 0.0))     # you sit on the front edge of the exam table
DOC_SPOT = Vector((0.8, 0.7, 0.0))


def clinic_set():
    img = dc("ultra_one.png")
    return fam.clinic(img if os.path.exists(img) else None, D27)


def you_on_table(frames=None, n=None):
    y = you()
    if frames:
        seat_on(y, (YOU_EXAM.x, YOU_EXAM.y), fam.EXAM_TOP, rot_z=0.0, seq=frames, n=n)
    else:
        seat_on(y, (YOU_EXAM.x, YOU_EXAM.y), fam.EXAM_TOP, rot_z=0.0, over=SIT)
    belly(y)
    return y


@shot
def sh04():
    """Doctors don't know how, - the exam room: the doctor at the ultrasound monitor, scratching her head, baffled;
    you on the exam table with your huge belly, worried."""
    n = frames_of("sh04")
    info = clinic_set()
    y = you_on_table()
    face(y, 1, DREAD)
    doc = doctor(tuple(DOC_SPOT), rot_z=-15.0)
    pose(doc, STAND); floor_feet(doc)
    face(doc, 1, dict(PUZZLED, browInnerUp=0.6))
    mon = empty("mon04", tuple(info["monitor"]))
    look_keys(doc, mon, [(1, 0.6), (8, 0.6), (15, 0.0)])               # (a glance back at the screen, then to you)
    look_keys(y, doc, [(1, 0.8)])
    shrug(doc, 8, at("sh04", 7.12), n, spread=0.3, lift=0.12, name="dshrug")
    cp0, cp1 = Vector((-0.1, -1.8, 1.5)), Vector((-0.06, -1.6, 1.5))
    tg = Vector((0.35, 0.95, 1.15))
    cam = Cam(lens=24, loc=tuple(cp0), target=tuple(tg))
    cam.key(1, loc=tuple(cp0), target=tuple(tg)); cam.key(n, loc=tuple(cp1), target=tuple(tg))
    face_light(cam, energy=8, size=1.5)
    return n


@shot
def sh05():
    """you don't know how. - close on you on the exam table, belly out: a big helpless shrug, palms up."""
    n = frames_of("sh05")
    clinic_set()
    y = you_on_table()
    f0, f1 = 3, at("sh05", 8.0)
    shrug(y, f0, f1, n, spread=0.3, lift=0.1)
    face(y, 1, DREAD); face(y, f1, dict(PUZZLED, browInnerUp=0.9))
    _update()
    hd = y.world("Head")
    cp0 = hd + Vector((0.12, -1.55, -0.18)); cp1 = hd + Vector((0.1, -1.35, -0.17))
    tg = hd + Vector((0.0, 0.0, -0.42))
    cam = Cam(lens=30, loc=tuple(cp0), target=tuple(tg))
    cam.key(1, loc=tuple(cp0), target=tuple(tg)); cam.key(n, loc=tuple(cp1), target=tuple(tg))
    look_keys(y, cam_eye(cam), [(1, 0.6)])
    face_light(cam, energy=10, size=1.2)
    return n


# ============================================================================ SHOTS: the baby
CRIB = fam.NURSERY_CRIB                               # crib centre (0.55, 1.9): long side along x, at the back wall
MATTRESS_Z = fam.CRIB_MAT_Z
RAIL_Y = CRIB.y - fam.CRIB_W / 2 + 0.0275             # the front rail (toward the room, -y)
LIE_BABY = Vector((0.6, CRIB.y + 0.02, 0.0))           # the baby's head, lying on its back (head toward +x; far
LIE_DALE = Vector((0.62, CRIB.y - 0.16, 0.0))          # enough from the end that the frame's top stays in the crib)
LIE_BABY2 = Vector((0.61, CRIB.y + 0.16, 0.0))         # Dale's head beside it (sh08-sh10)


def nursery_set(mobile_spin=None):
    info = fam.nursery(D27)
    mob = bpy.data.objects.get("ns_mobile")
    if mob and mobile_spin:
        n, deg = mobile_spin
        key_obj(mob, 1, rot=(0, 0, 0)); key_obj(mob, n, rot=(0, 0, deg))
        for fc in mob.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    return info


def _low_z(ch, c, r):
    """The lowest point of the character's evaluated skin and clothes within r of point c."""
    import numpy as np
    dg = bpy.context.evaluated_depsgraph_get()
    lo = None
    for o in ch.meshes:
        if o.hide_render:
            continue
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
        oe.to_mesh_clear()
        m = np.array(o.matrix_world, dtype=np.float64)
        pts = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        sel = np.linalg.norm(pts - np.array(c), axis=1) < r
        if sel.any():
            z = float(pts[sel, 2].min()); lo = z if lo is None else min(lo, z)
    return lo if lo is not None else c.z - 0.1


def lie_down(ch, head_xy, floor_z, over=None, r=0.5):
    """Lay a character on its back, the head toward +x, the head bone over head_xy, resting on floor_z."""
    ch.rig.rotation_euler = (math.radians(-90), 0.0, math.radians(-90))
    pose(ch, over or STAND)
    _update()
    hp = ch.world("Head")
    ch.rig.location.x += head_xy[0] - hp.x
    ch.rig.location.y += head_xy[1] - hp.y
    _update()
    ch.rig.location.z += floor_z + 0.004 - _low_z(ch, ch.world("Head"), r)
    _update()
    return ch


def arms_at_sides(ch, name="sides"):
    """Lying on the back: both hands down along the thighs (IK), elbows in."""
    _update()
    hp = ch.world("Hips"); s = ch.rig.scale.x
    feet = Vector((-1, 0, 0)); rt = Vector((0, 1, 0))                   # (his right is +y when lying head to +x)
    for side, k in (("Left", -1), ("Right", 1)):
        t = empty(f"{name}_{ch.name}_{side}", hp + feet * (0.12 * s / 1.0) + rt * (k * 0.27 * s) + Vector((0, 0, 0.03 * s)))
        ch.ik(f"{side}ForeArm", t, chain=2)


def arms_up_baby(ch, name="up"):
    """A baby asleep-style: both little hands up beside its head (IK), elbows out."""
    _update()
    hd = ch.world("Head")
    rt = Vector((0, 1, 0))
    for side, k in (("Left", -1), ("Right", 1)):
        t = empty(f"{name}_{ch.name}_{side}", hd + rt * (k * 0.13) + Vector((-0.01, 0, 0.01)))
        pe = empty(f"{name}pole_{ch.name}_{side}", hd + rt * (k * 0.3) + Vector((-0.12, 0, 0.0)))
        c = ch.ik(f"{side}ForeArm", t, chain=2, pole=pe); c.pole_angle = math.radians(-90)
        fingers(ch, side, [(1, 35, 15)])


def crib_cam(c, n, lens=32, h0=0.95, h1=0.8, back=0.36, tg_dz=0.13, push=True):
    """Looking down into the crib (a parent's view from the foot end): the heads upright in the frame."""
    cp0 = c + Vector((-back, 0, h0)); cp1 = c + Vector((-back * h1 / h0, 0, h1))
    tg = c + Vector((0.07, 0, tg_dz))                                 # (the faces: up the head from its bone)
    cam = Cam(lens=lens, loc=tuple(cp0), target=tuple(tg))
    cam.key(1, loc=tuple(cp0), target=tuple(tg)); cam.key(n, loc=tuple(cp1 if push else cp0), target=tuple(tg))
    return cam


@shot
def sh06():
    """Now you've got a one-month-old baby, - the nursery: you lean over the crib's rail, gazing down with a tired,
    loving smile; the star mobile turns above."""
    n = frames_of("sh06")
    nursery_set(mobile_spin=(n, 40))
    y = you((0.6, RAIL_Y - 0.38, 0.0), rot_z=180.0)
    LEAN = merge(STAND, {"lowerback": {"rx": 26}, "upperback": {"rx": 8}, "lowerneck": {"rx": 22}, "upperneck": {"rx": 10}})
    pose(y, LEAN); floor_feet(y)
    _update()
    F, Rt = fwd_of(y), right_of(y)
    for side, s in (("Left", -1), ("Right", 1)):
        sh = y.world(f"{side}Arm")
        p = Vector((sh.x + Rt.x * s * 0.06, RAIL_Y - 0.035, fam.CRIB_RAIL_Z + 0.02))
        key_target(y, side, "rail", [(1, p), (n, p)], pole=sh + Rt * (s * 0.4) - F * 0.2 + Vector((0, 0, -0.3)))
        fingers(y, side, [(1, 40, 20)])
    face(y, 1, dict(FOND, eyeBlinkLeft=0.3, eyeBlinkRight=0.3))
    _update()
    hd = y.world("Head")
    cp0 = Vector((1.45, fam.rooms.BACK - 0.12, 1.42)); cp1 = cp0 + Vector((-0.08, -0.06, 0.0))
    tg = hd + Vector((0.0, 0.05, -0.05))
    cam = Cam(lens=30, loc=tuple(cp0), target=tuple(tg))
    cam.key(1, loc=tuple(cp0), target=tuple(tg)); cam.key(n, loc=tuple(cp1), target=tuple(tg))
    face_light(cam, energy=10, size=1.0)
    return n


@shot
def sh07():
    """and it looks exactly like Dale. - your view down into the crib: the baby on its back, staring up at you with
    Dale's face and Dale's cornrows - a slow push in; at "Dale" a sly little smirk."""
    n = frames_of("sh07")
    nursery_set()
    b = baby()
    lie_down(b, LIE_BABY, MATTRESS_Z, r=0.25)
    arms_up_baby(b)
    face(b, 1, DEADPAN); face(b, at("sh07", 12.2), dict(SMUG, mouthSmileLeft=0.45))
    _update()
    cam = crib_cam(b.world("Head"), n, lens=34, h0=0.8, h1=0.6, back=0.3, tg_dz=0.09)
    look_keys(b, cam_eye(cam), [(1, 0.5)])
    face_light(cam, energy=8, size=1.0)
    return n


def crib_pair(dale_face, baby_face):
    """Dale lying on his back in the crib right beside the baby (sh08-sh10): their heads side by side."""
    nursery_set()
    b = baby()
    lie_down(b, LIE_BABY2, MATTRESS_Z, r=0.25)
    arms_up_baby(b)
    d = dale()
    lie_down(d, LIE_DALE, MATTRESS_Z, r=0.4)
    arms_at_sides(d)
    for f, fc in baby_face:
        face(b, f, fc)
    for f, fc in dale_face:
        face(d, f, fc)
    _update()
    return d, b, (d.world("Head") + b.world("Head")) * 0.5


@shot
def sh08():
    """Same face, - cut: Dale is lying in the crib right next to the baby, cheek to cheek - both staring up at you,
    the same blank face."""
    n = frames_of("sh08")
    d, b, mid = crib_pair([(1, DEADPAN)], [(1, DEADPAN)])
    cam = crib_cam(mid, n, lens=34, h0=0.8, h1=0.75, back=0.13, tg_dz=0.12)
    eye_ = cam_eye(cam)
    look_keys(b, eye_, [(1, 0.5)]); look_keys(d, eye_, [(1, 0.5)])
    face_light(cam, energy=8, size=1.0)
    return n


@shot
def sh09():
    """same hairline, - closer, up to their foreheads: the same cornrows, side by side."""
    n = frames_of("sh09")
    d, b, mid = crib_pair([(1, DEADPAN)], [(1, DEADPAN)])
    c0 = mid + Vector((0.15, 0, 0.0)); c1 = mid + Vector((0.17, 0, 0.0))
    cp0, cp1 = c0 + Vector((-0.1, 0, 0.75)), c1 + Vector((-0.08, 0, 0.66))
    cam = Cam(lens=34, loc=tuple(cp0), target=tuple(c0 + Vector((0, 0, 0.12))))
    cam.key(1, loc=tuple(cp0), target=tuple(c0 + Vector((0, 0, 0.12))))
    cam.key(n, loc=tuple(cp1), target=tuple(c1 + Vector((0, 0, 0.12))))
    eye_ = cam_eye(cam)
    look_keys(b, eye_, [(1, 0.5)]); look_keys(d, eye_, [(1, 0.5)])
    face_light(cam, energy=8, size=1.0)
    return n


@shot
def sh10():
    """same creepy smile. - back on their faces: at the same instant they both break into the same slow, creepy
    smile; push in."""
    n = frames_of("sh10")
    fs = at("sh10", 15.45)
    d, b, mid = crib_pair([(1, DEADPAN), (fs, DEADPAN), (fs + 8, CREEPY_SMILE), (n, dict(CREEPY_SMILE, eyeWideLeft=0.3, eyeWideRight=0.3))],
                          [(1, DEADPAN), (fs, DEADPAN), (fs + 8, CREEPY_SMILE), (n, dict(CREEPY_SMILE, eyeWideLeft=0.3, eyeWideRight=0.3))])
    cam = crib_cam(mid, n, lens=34, h0=0.84, h1=0.68, back=0.14, tg_dz=0.12)
    eye_ = cam_eye(cam)
    look_keys(b, eye_, [(1, 0.5)]); look_keys(d, eye_, [(1, 0.5)])
    face_light(cam, energy=8, size=1.0)
    return n


# ============================================================================ SHOTS: the move, the babysitter
NEW_X = -nb.STEP                                      # your new house across town (the blue one, door at x + 1.6)
DALE_NEW_X = -2 * nb.STEP                             # Dale's: next door (the picket fence between at x = -19.5)
PICKET_X = NEW_X - nb.STEP / 2


def new_street(grass):
    """The street of your new house, by day: 3D grass only where the camera looks."""
    info = nb.street(night=False, grass=None, props=False)
    for k, r in enumerate(grass):
        nb.grass(f"ep27_lawn{k}", r, density=9000.0, seed=11 + k, scale=(0.38, 0.62), z=0.012)
    return info


def carry_box(ch, label, name="carry", size=(0.5, 0.4, 0.34), drop=0.2, out=0.3):
    """A moving box held in front of the chest (it rides the chest bone), both hands on its sides."""
    _update()
    F, Rt = fwd_of(ch), right_of(ch)
    sp = ch.world("Spine1")
    base = sp + F * out + Vector((0, 0, -drop - size[2] / 2))
    rz = math.degrees(math.atan2(F.x, -F.y))
    bx = living.moving_box(name, tuple(base), size=size, rot_z=rz, label=label)
    ch.attach(bx, "Spine1")
    for side, s in (("Left", -1), ("Right", 1)):
        p = base + Vector((0, 0, size[2] * 0.55)) + Rt * (s * (size[0] / 2 + 0.035)) - F * 0.02
        t = empty(f"{name}_{ch.name}_{side}", tuple(p))
        glue(t, bx)
        pe = empty(f"{name}pole_{ch.name}_{side}", tuple(ch.world(f"{side}Arm") + Rt * (s * 0.5) - F * 0.1 + Vector((0, 0, -0.4))))
        c = ch.ik(f"{side}ForeArm", t, chain=2, pole=pe); c.pole_angle = math.radians(-90)
        fingers(ch, side, [(1, 20, 10)])
    return bx


def hold_bag(ch, side, target, rgb=(0.98, 0.62, 0.74), name="bag"):
    """The diaper bag held up by its strap in a fist: the hand's IK target at `target`, the bag hung from it."""
    t = empty(f"{name}_{ch.name}_{side}", tuple(target))
    ch.ik(f"{side}ForeArm", t, chain=2)
    fingers(ch, side, [(1, 75, 40)])
    _update()
    bag = fam.diaper_bag(f"{name}_{ch.name}", rgb)
    bag.location = hollow(ch, side, 1) + Vector((0, 0, 0.01))
    _update()
    ch.attach(bag, f"{side}Hand")
    return bag


@shot
def sh11():
    """So you move across town to start fresh. - a new street, a new (blue) house with a SOLD sign on the lawn: you
    stand there with a moving box in your arms, taking a deep, hopeful breath."""
    n = frames_of("sh11")
    new_street([(NEW_X - 6.2, -1.3, NEW_X + 0.9, 3.6)])
    fam.sold_sign("sold11", (NEW_X - 2.55, 0.35, 0.0), rot_z=0.0, img=dc("sold.png"))
    living.moving_box("box11a", (NEW_X + 0.6, 1.6, 0.012), rot_z=12, label=dc("box_kitchen.png"))
    living.moving_box("box11b", (NEW_X + 0.75, 1.65, 0.412), size=(0.45, 0.38, 0.34), rot_z=-8)
    y = you((NEW_X - 1.4, 0.55, 0.0), rot_z=-8.0)
    pose(y, STAND); floor_feet(y)
    carry_box(y, dc("box_baby.png"))
    face(y, 1, SMILE); face(y, at("sh11", 18.5), RELIEF); face(y, at("sh11", 19.0), dict(SMILE, mouthSmileLeft=0.7, mouthSmileRight=0.7))
    BREATH.setdefault(y.rig.name, {})["sh11"] = (2.4, 1.2)
    _update()
    hd = y.world("Head")
    cp0 = hd + Vector((0.3, -3.4, -0.3)); cp1 = hd + Vector((0.25, -2.9, -0.28))
    tg = hd + Vector((-0.35, 0.6, -0.35))
    cam = Cam(lens=30, loc=tuple(cp0), target=tuple(tg))
    cam.key(1, loc=tuple(cp0), target=tuple(tg)); cam.key(n, loc=tuple(cp1), target=tuple(tg))
    look_keys(y, cam_eye(cam), [(1, 0.3)])
    face_light(cam, energy=10, size=1.2)
    return n


@shot
def sh12():
    """But Dale moves in next door with a diaper bag. - the two front lawns side by side, a picket fence between:
    on the next lawn, by his own SOLD sign and a box marked DALE <3, Dale holds up a pink diaper bag and waves at
    you; you freeze with your box."""
    n = frames_of("sh12")
    new_street([(PICKET_X - 3.2, -1.3, PICKET_X + 3.0, 3.0)])
    fam.sold_sign("sold12a", (PICKET_X + 2.6, 2.1, 0.0), rot_z=0.0, img=dc("sold.png"))
    fam.sold_sign("sold12b", (PICKET_X - 2.4, 1.9, 0.0), rot_z=0.0, img=dc("sold.png"))
    living.moving_box("box12d", (PICKET_X - 1.55, 0.35, 0.012), rot_z=20, label=dc("box_dale.png"))
    d = dale((PICKET_X - 1.05, 0.95, 0.0), rot_z=58.0)
    pose(d, STAND); floor_feet(d)
    _update()
    F, Rt = fwd_of(d), right_of(d)
    hold_bag(d, "Right", d.world("RightArm") + F * 0.2 + Rt * 0.36 + Vector((0, 0, -0.18)))
    fw = at("sh12", 20.3)
    sh = d.world("LeftArm")
    base = sh + F * 0.18 - Rt * 0.3 + Vector((0, 0, 0.22))
    keys = [(1, sh - Rt * 0.1 + Vector((0, 0, -0.5))), (fw - 4, sh - Rt * 0.1 + Vector((0, 0, -0.5))), (fw + 2, base)]
    keys += [(f, base + Rt * (0.07 if k % 2 else -0.07)) for k, f in enumerate(range(fw + 6, n + 1, 5))]
    key_target(d, "Left", "wave", keys, pole=sh - Rt * 0.5 + Vector((0, 0, -0.35)) - F * 0.1)
    fingers(d, "Left", [(1, 5, -5)])
    face(d, 1, CREEPY_SMILE); face(d, at("sh12", 21.5), dict(GRIN_WIDE, eyeWideLeft=0.3, eyeWideRight=0.3))
    y = you((PICKET_X + 1.15, 0.7, 0.0), rot_z=-58.0)
    pose(y, STAND); floor_feet(y)
    carry_box(y, dc("box_kitchen.png"))
    face(y, 1, SMILE); face(y, at("sh12", 20.0), DREAD); face(y, at("sh12", 21.6), dict(SHOCK, jawOpen=0.35))
    look_keys(y, d, [(1, 0.0), (at("sh12", 19.85), 0.0), (at("sh12", 20.2), 0.9)])
    cp0, cp1 = Vector((PICKET_X + 0.6, -3.3, 1.5)), Vector((PICKET_X + 0.55, -2.95, 1.5))
    tg = Vector((PICKET_X - 0.1, 0.85, 1.25))
    cam = Cam(lens=26, loc=tuple(cp0), target=tuple(tg))
    cam.key(1, loc=tuple(cp0), target=tuple(tg)); cam.key(n, loc=tuple(cp1), target=tuple(tg))
    look_keys(d, y, [(1, 0.8)])
    face_light(cam, energy=10, size=1.5)
    return n


WIG_PORCH = Vector((0.12, -0.72, 0.0))                # the babysitter on your porch (front_door: doorway at the origin)
YOU_DOOR = Vector((0.08, 0.5, 0.0))                   # you inside, just behind the doorway


@shot
def sh13():
    """So you hire a babysitter, - your front door opens: over the babysitter's shoulder - long platinum-blonde hair
    from behind - you smile in welcome."""
    n = frames_of("sh13")
    info = fam.front_door(D27)
    hg = info["hinge"]
    key_obj(hg, 1, rot=(0, 0, 0)); key_obj(hg, 3, rot=(0, 0, 0)); key_obj(hg, 13, rot=(0, 0, 96))
    y = you(tuple(YOU_DOOR), rot_z=0.0)
    pose(y, STAND); floor_feet(y)
    face(y, 1, SMILE); face(y, 12, dict(BEAM, mouthSmileLeft=0.75, mouthSmileRight=0.75))
    w = dale_wig(tuple(WIG_PORCH), rot_z=180.0)
    pose(w, STAND); floor_feet(w)
    _update()
    hw = w.world("Head")
    cp0 = hw + Vector((0.66, -1.0, 0.05)); cp1 = hw + Vector((0.6, -0.9, 0.05))
    tg = Vector((YOU_DOOR.x - 0.05, YOU_DOOR.y, 1.55))
    cam = Cam(lens=34, loc=tuple(cp0), target=tuple(tg))
    point("hall_face13", (0.45, 0.15, 2.0), energy=45, color=(1.0, 0.9, 0.78), radius=0.2)
    cam.key(1, loc=tuple(cp0), target=tuple(tg)); cam.key(n, loc=tuple(cp1), target=tuple(tg))
    look_keys(y, w, [(1, 0.8)])
    look_keys(w, y, [(1, 0.7)])
    face_light(cam, energy=12, size=1.2)
    return n


@shot
def sh14():
    """except it's Dale in a blonde wig. - the reverse, from inside: the babysitter on your porch is Dale, in a long
    platinum-blonde wig - he flips the hair, blows a kiss-face and wiggles his fingers hello."""
    n = frames_of("sh14")
    info = fam.front_door(D27)
    info["hinge"].rotation_euler.z = math.radians(96)
    w = dale_wig(tuple(WIG_PORCH), rot_z=180.0)
    fl = at("sh14", 25.9)
    TOSS = merge(STAND, {"lowerneck": {"rz": 14, "rx": -10}, "upperneck": {"rz": 8, "rx": -6}})
    pose_seq(w, [(1, STAND), (fl - 3, STAND), (fl + 2, TOSS), (fl + 9, STAND), (n, STAND)], n)
    floor_feet(w)
    _update()
    F, Rt = fwd_of(w), right_of(w)
    sh = w.world("RightArm"); hd = w.world("Head")
    base = hd + Rt * 0.24 + F * 0.22 + Vector((0, 0, -0.08))
    key_target(w, "Right", "hi", [(1, sh + Rt * 0.1 + Vector((0, 0, -0.5))), (6, base), (n, base + Vector((0, 0, 0.01)))],
               pole=sh + Rt * 0.45 + Vector((0, 0, -0.35)))
    fingers(w, "Right", [(f, 55 if k % 2 else 10, 10) for k, f in enumerate(range(6, n + 1, 3))])
    face(w, 1, dict(SMILE, mouthSmileLeft=0.6, mouthSmileRight=0.6)); face(w, at("sh14", 24.9), KISSY)
    face(w, fl + 6, dict(KISSY, eyeBlinkRight=0.0, eyeBlinkLeft=1.0))
    y = you(tuple(YOU_DOOR), rot_z=0.0)
    pose(y, STAND); floor_feet(y)
    face(y, 1, BEAM); face(y, at("sh14", 24.6), DREAD)
    _update()
    hw = w.world("Head")
    cp0 = Vector((-0.3, 1.75, 1.72)); cp1 = Vector((-0.27, 1.5, 1.72))
    tg = hw + Vector((0.0, 0.0, -0.12))
    cam = Cam(lens=40, loc=tuple(cp0), target=tuple(tg))
    cam.key(1, loc=tuple(cp0), target=tuple(tg)); cam.key(n, loc=tuple(cp1), target=tuple(tg))
    look_keys(w, cam_eye(cam), [(1, 0.8)])
    face_light(cam, energy=26, size=1.2)
    return n


# ============================================================================ SHOTS: daycare
SITF = merge(STAND, {"lfemur": {"rx": -82, "rz": -14}, "rfemur": {"rx": -82, "rz": 14}, "ltibia": {"rx": 18},
                     "rtibia": {"rx": 18}, "lowerback": {"rx": 6}})    # a baby sitting up on the floor, legs out


def sit_floor(ch, xy, rot_z, over=None, seq=None, n=None, z=0.0):
    """Sit a character on the floor at xy: the pose, then the lowest point of the body down onto the floor."""
    ch.rig.rotation_euler = (0, 0, math.radians(rot_z))
    if seq:
        pose_seq(ch, seq, n)
    else:
        pose(ch, over or SITF)
    _update()
    hp = ch.world("Hips")
    ch.rig.location.x += xy[0] - hp.x
    ch.rig.location.y += xy[1] - hp.y
    _update()
    ch.rig.location.z += z + 0.004 - _low_z(ch, ch.world("Hips"), 0.6)
    _update()
    return ch


DC_YOURS = Vector((-0.2, -0.35, 0.0))


@shot
def sh15():
    """So you drop the baby off at daycare, - a bright playroom: your baby sits on the puzzle mat (from behind: the
    little cornrows); at the door you wave bye-bye, relieved and free."""
    n = frames_of("sh15")
    info = fam.daycare(D27)
    door = info["door"]
    yl = Vector((door.x + 0.15, door.y + 0.75, 0.0))
    to_you = (yl - DC_YOURS); to_you.z = 0
    rz = math.degrees(math.atan2(to_you.x, -to_you.y))
    b = baby()
    sit_floor(b, DC_YOURS, rz)
    face(b, 1, DEADPAN)
    y = you(tuple(yl), rot_z=rz + 180.0 + 15.0)
    pose(y, STAND); floor_feet(y)
    _update()
    F, Rt = fwd_of(y), right_of(y)
    sh = y.world("RightArm"); hd = y.world("Head")
    base = hd + Rt * 0.3 + F * 0.15 + Vector((0, 0, 0.02))
    keys = [(1, sh + Vector((0, 0, -0.5)) + Rt * 0.1), (5, base)]
    keys += [(f, base + Rt * (0.07 if k % 2 else -0.06)) for k, f in enumerate(range(9, n + 1, 5))]
    key_target(y, "Right", "bye", keys, pole=sh + Rt * 0.5 + Vector((0, 0, -0.35)))
    fingers(y, "Right", [(1, 5, -5)])
    face(y, 1, SMILE); face(y, 10, dict(RELIEF, mouthSmileLeft=0.6, mouthSmileRight=0.6))
    look_keys(y, b, [(1, 0.6)])
    _update()
    hb = b.world("Head")
    cp0 = hb + (-to_you.normalized()) * 1.15 + Vector((0.15, 0, 0.45)); cp1 = cp0 + to_you.normalized() * 0.15
    tg = yl + Vector((0, 0, 1.15))
    cam = Cam(lens=30, loc=tuple(cp0), target=tuple(tg))
    cam.key(1, loc=tuple(cp0), target=tuple(tg)); cam.key(n, loc=tuple(cp1), target=tuple(tg))
    face_light(cam, energy=8, size=1.2)
    return n


@shot
def sh16():
    """but every single baby in there looks like Dale. - the camera pans across the playroom: babies on the mat,
    babies standing in the cribs - every one of them a little Dale; on "Dale" they all lift their heads to the lens
    at once, with the same creepy smile."""
    n = frames_of("sh16")
    info = fam.daycare(D27)
    fl = at("sh16", 31.05)
    c0, c1 = Vector((-1.6, -2.2, 1.1)), Vector((0.1, -2.05, 1.05))
    t0, t1 = Vector((-1.8, 0.3, 0.45)), Vector((0.15, 0.5, 0.5))
    fe = fl - 3                                                           # (the pan ends just before they look up)
    # the sitting babies: one rig, cloned at every floor spot, each facing the camera's final spot
    DOWN = merge(SITF, {"lowerneck": {"rx": 28}, "upperneck": {"rx": 12}})
    sb = baby(tag="dcsit")
    sit_floor(sb, (0, 0), 0.0, seq=[(1, DOWN), (fl, DOWN), (fl + 6, SITF), (n, SITF)], n=n)
    for f, fc in ((1, DEADPAN), (fl + 2, DEADPAN), (fl + 8, CREEPY_SMILE), (n, dict(CREEPY_SMILE, eyeWideLeft=0.3, eyeWideRight=0.3))):
        face(sb, f, fc)
    places = []
    for p in (Vector((-1.85, -0.55, 0)), Vector((-0.9, -0.3, 0)), Vector((-0.1, -0.15, 0)), Vector((0.75, -0.25, 0)),
              Vector((-0.5, 0.6, 0)), Vector((0.35, 0.7, 0)), Vector((1.2, 0.5, 0))):
        v = c1 - p; v.z = 0
        places.append((p, math.degrees(math.atan2(v.x, -v.y))))
    clones(sb, places, name="dcsit")
    # the babies standing in the cribs, holding the top rail
    cb = baby(tag="dccrib")
    cb.rig.location.z = 0.0
    LOOK = merge(STAND, {"lowerneck": {"rx": 20}})
    pose_seq(cb, [(1, LOOK), (fl, LOOK), (fl + 6, STAND), (n, STAND)], n)
    floor_feet(cb, z=fam.CRIB_MAT_Z)
    _update()
    for side, s in (("Left", -1), ("Right", 1)):                       # (the rail 17 cm in front of the baby)
        sh = cb.world(f"{side}Arm")
        t = empty(f"crib_{side}", (sh.x - s * 0.03, -0.13, fam.CRIB_RAIL_Z + 0.005))
        cb.ik(f"{side}ForeArm", t, chain=2)
        fingers(cb, side, [(1, 60, 30)])
    for f, fc in ((1, DEADPAN), (fl + 2, DEADPAN), (fl + 8, CREEPY_SMILE), (n, dict(CREEPY_SMILE, eyeWideLeft=0.3, eyeWideRight=0.3))):
        face(cb, f, fc)
    rail = -fam.CRIB_W / 2 + 0.0275
    clones(cb, [(Vector((c.x, c.y + rail + 0.175, 0.0)), 0.0) for c in info["cribs"]], name="dccrib")
    cam = Cam(lens=22, loc=tuple(c0), target=tuple(t0))
    cam.key(1, loc=tuple(c0), target=tuple(t0)); cam.key(fe, loc=tuple(c1), target=tuple(t1))
    cam.key(n, loc=tuple(c1 + (t1 - c1).normalized() * 0.25), target=tuple(t1))
    face_light(cam, energy=8, size=1.5)
    return n
