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


def _dome(co, c, radius, depth, y_front):
    """Dome weights (1 at c on the front, 0 at the rim) over rest coordinates co (N x 3)."""
    import numpy as np
    rx, rz_up, rz_dn = radius
    dx = (co[:, 0] - c[0]) / rx
    dzv = co[:, 2] - c[2]
    dz = np.where(dzv > 0, dzv / rz_up, dzv / rz_dn)
    dy = np.clip(co[:, 1] - y_front, 0, None) / depth
    r2 = dx * dx + dz * dz + dy * dy
    return np.where(r2 < 1, (1 - np.clip(r2, 0, 1)) ** 0.8, 0.0)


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


def belly(ch, keys=((1, 1.0),), name="belly", center=(0.0, 0.06), radius=(0.21, 0.24, 0.15), depth=0.18,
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
        w = _dome(co, (c_rest.x, c_rest.y, c_rest.z), radius, depth, yf)
        if w.max() <= 0:
            continue
        vg = o.vertex_groups.get(f"ep27_{name}") or o.vertex_groups.new(name=f"ep27_{name}")
        for i in np.nonzero(w > 1e-4)[0]:
            vg.add([int(i)], float(w[i]), "REPLACE")
        lo = o.name.lower()
        extra = 0.0 if o is ch.body else 0.014 if "shirt" in lo else 0.008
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
