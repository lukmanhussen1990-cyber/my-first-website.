"""Shot definitions for Episode 24 "Wipe It": Dale can't wipe his own butt, so every time he's done, he calls you -
"DONE!" For three years you've wiped it. Today you're done. "One last wipe," Dale begs, "and I'll leave you alone
forever." So you suit up (goggles, yellow rubber gloves) and wipe it one last time - holding your nose. The next
morning: "DONE!" He lied. "Wipe it, or I sit on your couch." You say no; he sits on your couch. "Or I sit in your
car"; he sits in your car. You buy him a bidet: it launches him through the roof, and he lands right back on the
toilet - "DONE!" You move to another city; he follows you, pants at his ankles, all the way down the highway.
"Wipe it, or I sit on your toothbrush." So you wipe it... "DONE!" That's not Dale. That's Larry, on a second toilet.
The new look (episode 23): you_ref, Dale and Larry with their trousers down round the ankles (dale_ref_down /
larry_down, scripts/build_character.py), the new world (world/bathroom.py, world/living.py, world/city.py, the
street from world/neighborhood.py, episode 6's car). Same pipeline as before (imports episode 23 -> 22 -> ...).
Props are animated in world space and the hands reach for grip points on them (IK), so a roll, a phone or a
toothbrush always sits the way the shot needs whatever the arm's roll."""
import bpy, bmesh, math, os, random, sys, importlib.util
from mathutils import Vector, Euler, Matrix
import numpy as np
import lib, mocap
from lib import (empty, mat_flat, mat_tex, box, plane, decal, cylinder, model, world_color,
                 sun, area, point, Cam, key_loc, key_rot, key_scale)
import cuts
from cuts import CUTS

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "world"))
import neighborhood as nb  # noqa: E402
import rooms, cast, bathroom as bt, living, city  # noqa: E402


def _load(modname, folder):
    spec = importlib.util.spec_from_file_location(modname, os.path.join(_HERE, "..", folder, "shots.py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[modname] = m
    spec.loader.exec_module(m)
    return m


ep23 = _load("ep23shots", "ep23")         # newest episode (its chain: 22, 21, ... 1)
ep22, ep21, ep18, ep17, ep15, ep14, ep13, ep12 = (ep23.ep22, ep23.ep21, ep23.ep18, ep23.ep17, ep23.ep15, ep23.ep14,
                                                  ep23.ep13, ep23.ep12)
ep9, ep6, ep4, ep2, ep1 = ep23.ep9, ep23.ep6, ep23.ep4, ep23.ep2, ep23.ep1
from ep2shots import (SMILE, SMUG, CREEPY, CREEPY_ENJOY, UNEASY, DETERMINED, SHOCK, DEADPAN, SERENE, TADA, face,
                      blink, look_at, hand_ik, src, pose, settle, on_bone)  # noqa: E402
STERN, RAGE = ep1.STERN, ep1.RAGE
GRIN, SAD, SCREAM, GROSSED = ep6.GRIN, ep23.SAD, ep9.SCREAM, ep12.GROSSED
BEAM, WINK, WIDE = ep17.BEAM, ep17.WINK, ep17.WIDE
DEAD_INSIDE, BLISS, CRUSHED, RELIEF = ep23.DEAD_INSIDE, ep23.BLISS, ep23.CRUSHED, ep23.RELIEF
face_light, look_keys, glue, hold, head, idle = ep23.face_light, ep12.look_keys, ep13.glue, ep13.hold, ep13.head, ep15.idle
pose_seq = ep4.pose_seq
pops, billboard = ep23.pops, ep23.billboard
LEVEL = ep23.LEVEL
D24 = os.path.join(lib.SCRATCH, "ep24", "decals")

SHOTS = {}


def shot(fn):
    """Register a shot (the voiceover came first: every shot is keyed to and rendered at its real length)."""
    def run():
        fn()
        return cuts.render_len(fn.__name__)
    run.__name__, run.__doc__ = fn.__name__, fn.__doc__
    SHOTS[fn.__name__] = run
    return run


def frames_of(name):
    return cuts.frames_of(name)


def at(name, t):
    """The shot frame at which voiceover time t (seconds) falls."""
    return cuts.t_of(name, t)


# ============================================================================ faces
SHOUT = {"jawOpen": 0.85, "mouthFunnel": 0.25, "mouthStretchLeft": 0.35, "mouthStretchRight": 0.35,
         "mouthSmileLeft": 0.35, "mouthSmileRight": 0.35, "eyeSquintLeft": 0.55, "eyeSquintRight": 0.55,
         "browInnerUp": 0.35, "browOuterUpLeft": 0.5, "browOuterUpRight": 0.5}
PUPPY = {"browInnerUp": 1.0, "mouthFrownLeft": 0.45, "mouthFrownRight": 0.45, "mouthPucker": 0.35,
         "eyeWideLeft": 0.35, "eyeWideRight": 0.35, "mouthPressLeft": 0.2, "mouthPressRight": 0.2}
PUZZLED = {"browOuterUpLeft": 0.9, "browDownRight": 0.6, "eyeSquintRight": 0.45, "mouthPucker": 0.4,
           "mouthLeft": 0.35, "eyeWideLeft": 0.3}
GAG = dict(GROSSED, eyeBlinkLeft=0.85, eyeBlinkRight=0.85, mouthFrownLeft=0.6, mouthFrownRight=0.6,
           mouthStretchLeft=0.4, mouthStretchRight=0.4, jawOpen=0.08)
SOLEMN = {"eyeBlinkLeft": 0.75, "eyeBlinkRight": 0.75, "browInnerUp": 0.55, "mouthPressLeft": 0.45,
          "mouthPressRight": 0.45, "mouthSmileLeft": 0.1, "mouthSmileRight": 0.1}
DEVIL = dict(SMUG, browDownRight=0.7, browOuterUpLeft=0.9, mouthSmileLeft=1.0, mouthSmileRight=0.75, eyeSquintRight=0.5)
HERO = dict(DETERMINED, mouthPressLeft=0.5, mouthPressRight=0.5, browDownLeft=0.55, browDownRight=0.55)
DAZED = {"eyeBlinkLeft": 0.45, "eyeBlinkRight": 0.2, "jawOpen": 0.25, "browInnerUp": 0.5, "mouthLeft": 0.3}
CRY = dict(SAD, eyeBlinkLeft=0.8, eyeBlinkRight=0.8, jawOpen=0.25, mouthStretchLeft=0.45, mouthStretchRight=0.45)


# ============================================================================ cast
def you(loc=(0, 0, 0), rot_z=0.0):
    """The main guy (white tee, jeans, sneakers)."""
    return cast.you(loc, rot_z=rot_z)


def show_boxers(ch, on=True):
    for o in ch.meshes:
        if ".boxers" in o.name:
            o.hide_render = not on; o.hide_viewport = not on


def dale(loc=(0, 0, 0), rot_z=0.0, boxers=True):
    """Dale with his trousers round his ankles (the whole episode): boxers on, or down too (on the toilet)."""
    ch = cast.load("dale_ref_down", loc, rot_z=rot_z, tag="dale")
    show_boxers(ch, boxers)
    return ch


def larry(loc=(0, 0, 0), rot_z=0.0, boxers=False):
    ch = cast.load("larry_down", loc, rot_z=rot_z, tag="larry")
    show_boxers(ch, boxers)
    return ch


# ============================================================================ posing
SIT = dict(ep2.SIT, **LEVEL)
SIT.update(lfemur={"rx": -88, "ry": -10, "rz": -20}, rfemur={"rx": -88, "ry": 10, "rz": 20})   # knees together (the base
#                                                                   pose splays the thighs ~20 degrees)
LEAN = dict(SIT, root={"rx": 28}, lfemur={"rx": -116, "ry": -25, "rz": -30}, rfemur={"rx": -116, "ry": 25, "rz": 30},
            lowerneck={"rx": 2}, upperneck={"rx": 4})                       # leaning forward on the seat, face up
STAND = dict(LEVEL)


def _update(f=1):
    bpy.context.scene.frame_set(f)
    bpy.context.view_layer.update()


def merge(*ds):
    """Pose override dicts merged bone by bone (later ones win per dof)."""
    out = {}
    for d in ds:
        for b, v in d.items():
            out[b] = dict(out.get(b, {}), **v)
    return out


def seat_on(ch, p, seat_z, rot_z=0.0, over=None, seq=None, n=None):
    """Sit on a seat whose top centre is p (world): the pose (static, or seq = [(frame, overrides)] over n frames),
    then the rig moved so the hips sit 4 cm behind the seat centre, at seat height."""
    ch.rig.rotation_euler = (0, 0, math.radians(rot_z))
    if seq:
        pose_seq(ch, seq, n)
    else:
        pose(ch, over or SIT)
    _update()
    hp = ch.world("Hips")
    back = Vector((0, 0.04, 0)); back.rotate(Euler((0, 0, math.radians(rot_z))))
    ch.rig.location.x += p[0] + back.x - hp.x
    ch.rig.location.y += p[1] + back.y - hp.y
    settle(ch, "Hips", seat_z + 0.1)
    return ch


def fwd_of(ch):
    """The character's facing direction (world, horizontal)."""
    v = ch.rig.matrix_world.to_3x3() @ Vector((0, -1, 0)); v.z = 0
    return v.normalized()


def right_of(ch):
    v = ch.rig.matrix_world.to_3x3() @ Vector((-1, 0, 0)); v.z = 0
    return v.normalized()


def grip(ch, side, p, parent=None, keys=None, name=None, reach=0.075):
    """The hand reaches for world point p (a grip point on a prop): the IK target sits a hand's length short of p,
    back toward the shoulder, so the palm (not the wrist) lands on it. parent: the prop it moves with.
    keys = [(frame, influence)] fades the reach in and out."""
    _update()
    sh = ch.world(f"{side}Arm")
    p = Vector(p)
    d = (p - sh); d = d.normalized() if d.length > 1e-4 else Vector((0, -1, 0))
    t = empty(name or f"grip_{ch.name}_{side}", p - d * reach)
    if parent is not None:
        glue(t, parent)
    c = ch.ik(f"{side}ForeArm", t, chain=2)
    for f, v in (keys or []):
        c.influence = v; c.keyframe_insert("influence", frame=max(1, f))
    return t


def grip_at(ch, side, p_fn, frame, parent=None, keys=None, reach=0.075, name=None):
    """grip(), with the grip point and its parent taken at `frame` (a prop that has turned by then)."""
    _update(frame)
    p = Vector(p_fn())
    sh = ch.world(f"{side}Arm")
    d = (p - sh).normalized()
    t = empty(name or f"gripat_{ch.name}_{side}", p - d * reach)
    if parent is not None:
        glue(t, parent)
    _update()
    c = ch.ik(f"{side}ForeArm", t, chain=2)
    for f, v in (keys or []):
        c.influence = v; c.keyframe_insert("influence", frame=max(1, f))
    return t


def fingers(ch, side, keys):
    """Keyed finger curl (both finger bones) and thumb: keys = [(frame, curl_deg, thumb_deg)]."""
    act = ch.rig.animation_data.action if ch.rig.animation_data else None
    names = (f"{side}FingerBase", f"{side}HandFinger1", f"{side[0]}Thumb")
    if act:
        for fc in list(act.fcurves):
            if any(f'"{n}"' in fc.data_path for n in names):
                act.fcurves.remove(fc)
    for f, curl, th in keys:
        for n in names[:2]:
            pb = ch.rig.pose.bones[n]; pb.rotation_mode = "XYZ"; pb.rotation_euler = (math.radians(curl), 0, 0)
            pb.keyframe_insert("rotation_euler", frame=max(1, f))
        tb = ch.rig.pose.bones[names[2]]; tb.rotation_mode = "XYZ"; tb.rotation_euler = (math.radians(th), 0, 0)
        tb.keyframe_insert("rotation_euler", frame=max(1, f))


def eye(ch):
    return ep6.eye_point(ch)


def head_follower(ch, name, off_world):
    """An empty that rides with the head bone at a world offset from it taken at frame 1 (nose, mouth, ear)."""
    _update()
    p = ch.world("Head") + Vector(off_world)
    e = empty(name, p)
    c = e.constraints.new("CHILD_OF"); c.target = ch.rig; c.subtarget = "Head"
    _update()
    c.inverse_matrix = (ch.rig.matrix_world @ ch.rig.pose.bones["Head"].matrix).inverted()
    return e


def nose_point(ch):
    _update()
    return eye(ch) + fwd_of(ch) * 0.045 + Vector((0, 0, -0.035))


def pinch_nose(ch, side, keys, name=None):
    """Hold your nose: the hand comes up to the nose (rides with the head) and pinches. keys = [(frame, influence)]."""
    _update()
    n0 = nose_point(ch)
    tgt = head_follower(ch, name or f"nose_{ch.name}", n0 - ch.world("Head"))
    sh = ch.world(f"{side}Arm")
    d = (n0 - sh).normalized()
    t = empty(f"pinch_{ch.name}_{side}", n0 - d * 0.085 + Vector((0, 0, -0.035)))
    glue(t, tgt)
    c = ch.ik(f"{side}ForeArm", t, chain=2)
    for f, v in keys:
        c.influence = v; c.keyframe_insert("influence", frame=max(1, f))
    fingers(ch, side, [(1, 15, 10), (keys[0][0], 15, 10)] + [(f, 55 if v > 0.5 else 15, 35 if v > 0.5 else 10) for f, v in keys[1:]])
    return t


# ============================================================================ props
def rubber():
    return nb._mat("rubberglove", lambda: mat_flat("ep24_rubber", (0.95, 0.72, 0.06), rough=0.22))


def _rest_co(o):
    """Rest-pose vertex positions of a character mesh, phenotype shape keys mixed in (MPFB keeps them as keys)."""
    me = o.data; n = len(me.vertices)
    sk = me.shape_keys
    co = np.empty(n * 3, np.float32)
    if not sk:
        me.vertices.foreach_get("co", co); return co.reshape(-1, 3)
    sk.reference_key.data.foreach_get("co", co); base = co.reshape(-1, 3).copy(); out = base.copy()
    for kb in sk.key_blocks:
        if kb == sk.reference_key or kb.value == 0 or kb.mute:
            continue
        k = np.empty(n * 3, np.float32); kb.data.foreach_get("co", k)
        out += kb.value * (k.reshape(-1, 3) - base)
    return out


def gloves(ch, keys=None):
    """Yellow rubber gloves to mid-forearm: the body's hand and lower-forearm faces get the rubber (mixed by a keyed
    factor: keys = [(frame, 0/1)] to snap them on or off), plus a rolled cuff round each forearm."""
    body = ch.body
    co = _rest_co(body)
    names = {g.index: g.name for g in body.vertex_groups}
    bones = {b.name: b for b in ch.rig.data.bones}
    hand_set = {"LeftHand", "RightHand", "LThumb", "RThumb", "LeftFingerBase", "RightFingerBase", "LeftHandFinger1", "RightHandFinger1"}
    is_g = np.zeros(len(co), bool)
    cut_pts = {"Left": [], "Right": []}
    for v in body.data.vertices:
        bg = [g for g in v.groups if names[g.group] in bones]
        if not bg:
            continue
        dom = names[max(bg, key=lambda g: g.weight).group]
        if dom in hand_set:
            is_g[v.index] = True
        elif dom in ("LeftForeArm", "RightForeArm"):
            b = bones[dom]; h, t = b.head_local, b.tail_local
            ax = t - h; L = ax.length; ax.normalize()
            s = (Vector(co[v.index].tolist()) - h).dot(ax) / L
            if s > 0.45:
                is_g[v.index] = True
            if abs(s - 0.45) < 0.04:
                cut_pts[dom[:-7]].append(Vector(co[v.index].tolist()))
    m_skin = body.data.materials[0]
    # one material: the skin, mixed to rubber where a vertex colour attribute says so (keyed factor in the shader)
    attr = body.data.color_attributes.get("glove") or body.data.color_attributes.new("glove", "FLOAT_COLOR", "POINT")
    vals = np.zeros((len(co), 4), np.float32); vals[is_g] = (1, 1, 1, 1)
    attr.data.foreach_set("color", vals.ravel())
    nt = m_skin.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    sh = out.inputs["Surface"].links[0].from_socket
    ca = nt.nodes.new("ShaderNodeAttribute"); ca.attribute_name = "glove"
    mixf = nt.nodes.new("ShaderNodeMath"); mixf.operation = "MULTIPLY"; mixf.name = "glove_on"
    mixf.inputs[1].default_value = 1.0
    nt.links.new(ca.outputs["Fac"], mixf.inputs[0])
    rb = nt.nodes.new("ShaderNodeBsdfPrincipled")
    rb.inputs["Base Color"].default_value = (0.95, 0.72, 0.06, 1); rb.inputs["Roughness"].default_value = 0.22
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mixf.outputs[0], mx.inputs["Fac"]); nt.links.new(sh, mx.inputs[1]); nt.links.new(rb.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    cuffs = []
    for side in ("Left", "Right"):
        pts = cut_pts[side]
        b = bones[f"{side}ForeArm"]; h, t = b.head_local, b.tail_local
        c0 = h + (t - h) * 0.45
        ax = (t - h).normalized()
        r = sorted((p - c0 - ax * (p - c0).dot(ax)).length for p in pts)[int(len(pts) * 0.8)] if pts else 0.035
        bpy.ops.mesh.primitive_torus_add(major_radius=r + 0.004, minor_radius=0.0075, major_segments=24, minor_segments=8)
        cf = bpy.context.object; cf.name = f"{ch.name}_cuff{side}"; cf.data.materials.append(rubber())
        bpy.ops.object.shade_smooth()
        ch.attach(cf, f"{side}ForeArm", keep_world=False)
        cf.location = (0, (t - h).length * 0.45, 0); cf.rotation_euler = (math.radians(90), 0, 0)
        cuffs.append(cf)
    if keys:
        for f, v in keys:
            mixf.inputs[1].default_value = v; mixf.inputs[1].keyframe_insert("default_value", frame=max(1, f))
            for cf in cuffs:
                cf.hide_render = v < 0.5; cf.keyframe_insert("hide_render", frame=max(1, f))
    return cuffs


def goggles(ch, keys=None, tint=(0.25, 0.55, 0.75)):
    """Swim goggles on the head: keys = [(frame, 0 up on the forehead .. 1 down over the eyes)]."""
    _update()
    e = eye(ch); hd = ch.world("Head")
    M = (ch.rig.matrix_world @ ch.rig.pose.bones["Head"].matrix)
    local_eye = M.inverted() @ e
    root = empty(f"{ch.name}_goggles", (0, 0, 0))
    lens = mat_flat("ep24_lens", tint, rough=0.05, metal=0.3)
    strap = nb._mat("gogstrap", lambda: mat_flat("ep24_strap", (0.05, 0.05, 0.06), rough=0.6))
    for s in (-1, 1):
        cylinder(f"{ch.name}_lens{s}", 0.022, 0.016, (s * 0.033, 0, 0), lens, rot=(90, 0, 0), verts=20).parent = root
        bpy.ops.mesh.primitive_torus_add(major_radius=0.023, minor_radius=0.005, major_segments=20, minor_segments=6,
                                         location=(s * 0.033, 0.002, 0), rotation=(math.radians(90), 0, 0))
        rr = bpy.context.object; rr.data.materials.append(strap); rr.parent = root
    box(f"{ch.name}_bridge", (0.022, 0.006, 0.006), (0, 0.003, 0), strap).parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=0.095, minor_radius=0.005, major_segments=40, minor_segments=6,
                                     location=(0, 0.085, 0))
    st = bpy.context.object; st.name = f"{ch.name}_strap"; st.scale = (0.85, 1.0, 1.0); st.data.materials.append(strap); st.parent = root
    ch.attach(root, "Head", keep_world=False)
    down = (local_eye.x, local_eye.y, local_eye.z + 0.012)
    up = (local_eye.x, local_eye.y + 0.065, local_eye.z - 0.005)
    root.rotation_euler = (math.radians(-90), 0, 0)

    def put(f, v):
        root.location = tuple(a + (b - a) * v for a, b in zip(up, down))
        root.keyframe_insert("location", frame=max(1, f))
    for f, v in (keys or [(1, 1.0)]):
        put(f, v)
    return root


def wad(name="wad"):
    """A crumpled wad of toilet paper."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.035)
    o = bpy.context.object; o.name = name
    r = random.Random(4)
    for v in o.data.vertices:
        v.co *= 1.0 + r.uniform(-0.25, 0.25)
    o.scale = (1.0, 0.75, 1.15)
    o.data.materials.append(bt.paper_mat()); bpy.ops.object.shade_smooth()
    return o


def stink(center, n, f0=1, count=3, seed=1, size=1.0, rgb=(0.45, 0.78, 0.2), name="stink"):
    """Cartoon stink: wavy green lines rising and swaying out of a spot, fading as they go (looping)."""
    r = random.Random(seed)
    m = mat_flat(f"{name}_m", rgb, rough=0.5, emit=rgb, emit_strength=1.6)
    for k in range(count):
        cu = bpy.data.curves.new(f"{name}{k}", "CURVE"); cu.dimensions = "3D"
        sp = cu.splines.new("POLY"); pts = 14; sp.points.add(pts - 1)
        ph = r.uniform(0, 6.28)
        for i in range(pts):
            t = i / (pts - 1)
            sp.points[i].co = (0.04 * size * math.sin(t * 9 + ph), 0.0, t * 0.3 * size, 1)
        cu.bevel_depth = 0.0065 * size; cu.bevel_resolution = 2
        o = bpy.data.objects.new(f"{name}{k}", cu); lib.scene().collection.objects.link(o)
        o.data.materials.append(m)
        base = Vector(center) + Vector((r.uniform(-0.12, 0.12) * size, r.uniform(-0.05, 0.05) * size, 0))
        life = 26
        st = f0 + int(k * life / count)
        f = st - life
        while f < n + life:
            for ff, rise, sc in ((f, 0.0, 0.05), (f + life * 0.3, 0.1, 1.0), (f + life * 0.8, 0.22, 0.9), (f + life, 0.3, 0.02)):
                fi = int(ff)
                if fi < 1 - life or fi > n + life:
                    continue
                o.location = base + Vector((0.02 * math.sin(ff * 0.4 + ph), 0, rise * size))
                o.scale = (sc, sc, sc)
                o.keyframe_insert("location", frame=fi); o.keyframe_insert("scale", frame=fi)
            f += life
    return True


def flies(center, n, count=3, seed=2, radius=0.18, name="fly"):
    """Two or three cartoon flies circling a spot."""
    r = random.Random(seed)
    blk = mat_flat(f"{name}_m", (0.02, 0.02, 0.02), rough=0.5)
    for k in range(count):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.007, segments=8, ring_count=6)
        o = bpy.context.object; o.name = f"{name}{k}"; o.data.materials.append(blk)
        ph, sp, rr = r.uniform(0, 6.28), r.uniform(0.25, 0.4), radius * r.uniform(0.6, 1.1)
        for f in range(1, n + 1, 2):
            a = ph + f * sp
            o.location = Vector(center) + Vector((rr * math.cos(a), rr * math.sin(a) * 0.6, 0.06 * math.sin(a * 2.3)))
            o.keyframe_insert("location", frame=f)


def tears(ch, n, drops=3, life=12, seed=1):
    """Small blue cartoon tears welling out of both eyes and running down (smaller and bluer than episode 15's)."""
    m = nb._mat("tear24", lambda: mat_flat("ep24_tear", (0.25, 0.55, 0.95), rough=0.05, emit=(0.2, 0.45, 0.9), emit_strength=0.5))
    _update()
    e = eye(ch); Rt = right_of(ch); F = fwd_of(ch)
    r = random.Random(seed)
    for side in (-1, 1):
        start = e + Rt * (0.032 * side) + F * 0.012 + Vector((0, 0, -0.008))
        for k in range(drops):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0055, segments=10, ring_count=8)
            o = bpy.context.object; o.name = f"tear_{ch.name}{side}{k}"; o.scale = (0.8, 0.8, 1.35)
            o.data.materials.append(m); bpy.ops.object.shade_smooth()
            hf = head_follower(ch, f"tearpath_{ch.name}{side}{k}", start - ch.world("Head"))
            o.parent = hf
            ph = int(k * life / drops) + r.randint(0, 3)
            f = 1 - life + ph
            while f <= n + life:
                for ff, dz, sc in ((f, 0.0, 0.2), (f + 3, -0.004, 1.0), (f + life, -0.07, 0.6)):
                    o.location = (Rt * (0.004 * side) * (ff - f) / life) + Vector((0, 0, dz))
                    o.scale = (0.8 * sc, 0.8 * sc, 1.35 * sc)
                    o.keyframe_insert("location", frame=ff); o.keyframe_insert("scale", frame=ff)
                f += life


def roll(name, loc, axis="X", tail=0.1):
    return bt.tp_roll(name, loc, axis=axis, tail=tail)


def key_obj(o, f, loc=None, rot=None):
    if loc is not None:
        o.location = Vector(loc); o.keyframe_insert("location", frame=max(1, f))
    if rot is not None:
        o.rotation_mode = "XYZ"
        o.rotation_euler = [math.radians(a) for a in rot]; o.keyframe_insert("rotation_euler", frame=max(1, f))


def lap_hands(ch, sides=("Left", "Right")):
    """Hands resting on the knees (sitting), toward the outside of each knee. Only for hands nothing else will use:
    two IK targets on one arm are solved together (averaged), so a later grip would not win."""
    _update()
    hp = ch.world("Hips"); Rt = right_of(ch)
    for side in sides:
        k = ch.world(f"{side}Leg")
        out = Rt * (0.05 if side == "Right" else -0.05)
        grip(ch, side, k + (hp - k) * 0.12 + out + Vector((0, 0, 0.09)), reach=0.075, name=f"lap_{ch.name}_{side}")
        fingers(ch, side, [(1, 25, 10)])


# ============================================================================ sets
def your_bathroom(**kw):
    """Your bathroom (world/bathroom.py, "yours"), always with three years of tally marks on the back wall."""
    return bt.bathroom(style="yours", tally=True, decals_dir=D24, **kw)


def apt_bathroom(**kw):
    return bt.bathroom(style="apt", decals_dir=D24, **kw)


def on_toilet(ch, info, key="toilet", over=None, seq=None, n=None):
    tr = info[key]
    _update()
    p = tr.matrix_world.translation
    return seat_on(ch, (p.x, p.y), info[f"{key}_info"]["seat_z"], over=over, seq=seq, n=n)


# ============================================================================ shots
def floor_feet(ch, f=1, z=0.0):
    """Shift the rig so the lower foot sits on the floor (after a pose that bends the knees)."""
    _update(f)
    lo = min(ch.world(b, tail=True).z for b in ("LeftToeBase", "RightToeBase", "LeftFoot", "RightFoot"))
    ch.rig.location.z += z + 0.025 - lo


def cam_eye(cam):
    """An empty at the camera (frame 1): a look target for 'looking into the lens'."""
    _update()
    return empty(f"camlook_{cam.cam.name}", cam.cam.matrix_world.translation.copy())


@shot
def sh01():
    """Dale can't wipe his own butt. - THE HOOK: Dale on the toilet, trousers round his ankles, turning a toilet roll
    over in his hands like an alien artefact, then peering through it at us like a telescope."""
    n = frames_of("sh01")
    info = your_bathroom()
    d = dale(boxers=False)
    on_toilet(d, info)
    _update()
    hp = d.world("Hips"); F = fwd_of(d); Rt = right_of(d)
    c0 = hp + F * 0.36 + Vector((0, 0, 0.36))                      # the roll in front of his chest
    tel = eye(d) + F * 0.1 + Rt * 0.033                             # up to his right eye
    r = roll("roll01", c0, axis="X", tail=0.0)
    ft = at("sh01", 1.15)                                           # telescope on "his own"
    key_obj(r, 1, c0, (0, 0, 0)); key_obj(r, 8, c0 + Vector((0, 0, 0.02)), (0, 0, 70))
    key_obj(r, 15, c0, (25, 0, 160)); key_obj(r, ft - 6, c0 + Vector((0, 0, 0.02)), (0, 0, 200))
    key_obj(r, ft + 2, tel, (0, 0, 270)); key_obj(r, n, tel + Vector((0, 0, 0.005)), (0, 0, 270))
    grip(d, "Right", c0 + Rt * 0.065 + Vector((0, 0, -0.01)), parent=r, keys=[(1, 1.0), (ft - 4, 1.0), (ft, 0.0)])
    grip_at(d, "Right", lambda: r.matrix_world.translation + Vector((0, 0, -0.06)) + Rt * 0.02, ft + 2, parent=r,
            keys=[(1, 0.0), (ft - 4, 0.0), (ft, 1.0)])          # then from underneath, the roll at his eye
    grip(d, "Left", c0 - Rt * 0.065 + Vector((0, 0, -0.01)), parent=r, keys=[(1, 1.0), (ft - 3, 1.0), (ft + 3, 0.0)])
    kn = d.world("LeftLeg")
    grip(d, "Left", kn + (hp - kn) * 0.38 + Vector((0, 0, 0.07)), name="dale01_lap", reach=0.0,
         keys=[(1, 0.0), (ft - 3, 0.0), (ft + 3, 1.0)])
    fingers(d, "Right", [(1, 55, 30)]); fingers(d, "Left", [(1, 55, 30), (ft, 55, 30), (ft + 4, 20, 10)])
    face(d, 1, PUZZLED); face(d, 14, dict(PUZZLED, browOuterUpLeft=0.4, browOuterUpRight=0.8, mouthLeft=0.0, mouthRight=0.4))
    face(d, ft - 2, PUZZLED); face(d, ft + 4, {"eyeBlinkLeft": 1.0, "eyeWideRight": 0.9, "browOuterUpRight": 0.9, "mouthPucker": 0.5})
    lk = empty("look01", c0); glue(lk, r)
    look_keys(d, lk, [(1, 0.8), (ft - 4, 0.8), (ft + 1, 0.0)])
    c0c = hp + F * 1.5 + Vector((0.1, 0, 0.8)); c1c = hp + F * 1.15 + Vector((0.08, 0, 0.8))
    cam = Cam(lens=32, loc=tuple(c0c), target=tuple(hp + Vector((0, 0, 0.52))))
    cam.key(1, loc=tuple(c0c)); cam.key(n, loc=tuple(c1c))
    face_light(cam, energy=14, size=1.0)
    return n


def popcorn_bowl(name, loc):
    root = empty(name, loc)
    m = mat_flat(f"{name}_m", (0.75, 0.12, 0.1), rough=0.3)
    bt._loft(f"{name}_bowl", [(0.0, 0.05, 0.05, 0.0), (0.02, 0.09, 0.09, 0.0), (0.07, 0.11, 0.11, 0.0)], m, cap_first=True, parent=root, sub=1)
    pc = mat_flat(f"{name}_pc", (1.0, 0.92, 0.65), rough=0.8)
    r = random.Random(3)
    for k in range(26):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.014, location=(r.uniform(-0.07, 0.07), r.uniform(-0.07, 0.07), 0.07 + r.uniform(0, 0.03)))
        o = bpy.context.object; o.data.materials.append(pc); o.parent = root
    return root


def cut_cam(cam, f, loc, target, lens=None):
    """A hard cut inside a shot: the camera jumps at frame f (constant keys)."""
    for ob, path, val in ((cam.cam, "location", Vector(loc)), (cam.tgt, "location", Vector(target))):
        setattr(ob, path, val); ob.keyframe_insert(path, frame=f)
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                if kp.co.x == f - 1 or kp.co.x < f:
                    kp.interpolation = "CONSTANT"
    if lens:
        cam.cam.data.lens = lens; cam.cam.data.keyframe_insert("lens", frame=f)
        for fc in cam.cam.data.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                if kp.co.x < f:
                    kp.interpolation = "CONSTANT"


@shot
def sh02():
    """So every time he's done, he calls you. - you on your white couch eating popcorn... then the phone on the coffee
    table lights up - DALE - buzzing (a cut to it from above)."""
    n = frames_of("sh02")
    info = living.living_room("yours")
    y = you()
    seat_on(y, (living.COUCH.x + 0.1, living.COUCH.y - 0.08), living.SEAT_Z, over=merge(SIT, {"lowerback": {"rx": -6}}))
    _update()
    hp = y.world("Hips"); F = fwd_of(y); Rt = right_of(y)
    bowl_p = hp + F * 0.3 + Vector((0, 0, 0.13))
    popcorn_bowl("bowl02", bowl_p)
    grip(y, "Left", bowl_p - Rt * 0.1 + Vector((0, 0, 0.05)), reach=0.06)
    fingers(y, "Left", [(1, 45, 25)])
    fc = at("sh02", 3.92)                                           # the call lands on "calls you"
    mouth = eye(y) + F * 0.05 + Vector((0, 0, -0.075))
    w_bowl = bowl_p + Rt * 0.02 + Vector((0, 0, 0.11)) - F * 0.05
    w_mouth = mouth + Vector((0, 0, -0.1)) + F * 0.06
    hand = empty("snack02", w_bowl)
    for f, p in ((1, w_bowl), (9, w_mouth), (16, w_bowl), (25, w_mouth), (32, w_bowl), (n, w_bowl)):
        key_obj(hand, f, p)
    grip(y, "Right", hand.location, parent=hand, reach=0.0)
    fingers(y, "Right", [(1, 50, 30)])
    for f in (9, 25):
        y.expr(f - 2, {"jawOpen": 0.05}); y.expr(f + 1, {"jawOpen": 0.3}); y.expr(f + 5, {"jawOpen": 0.05})
    face(y, 1, dict(SERENE, eyeBlinkLeft=0.2, eyeBlinkRight=0.2))
    tt = info["table_top"]
    ct = info["table"].matrix_world.translation
    ph = living.phone("phone02", screen=os.path.join(D24, "phone_dale.png"), lit=True)
    pp = Vector((ct.x + 0.12, ct.y + 0.02, tt)); ph.location = pp; ph.rotation_euler = (0, 0, math.radians(-12))
    scr = bpy.data.objects["phone02_screen"]
    scr.hide_render = True; scr.keyframe_insert("hide_render", frame=1); scr.keyframe_insert("hide_render", frame=fc - 1)
    scr.hide_render = False; scr.keyframe_insert("hide_render", frame=fc)
    for k, f in enumerate(range(fc, n + 1, 2)):                     # buzz
        ph.location = pp + Vector((0.005 if k % 2 else -0.005, 0, 0)); ph.keyframe_insert("location", frame=f)
    pl = point("phoneglow", pp + Vector((0, 0, 0.12)), energy=0, color=(0.6, 0.7, 1.0), radius=0.05)
    pl.data.energy = 0; pl.data.keyframe_insert("energy", frame=fc - 1); pl.data.energy = 3; pl.data.keyframe_insert("energy", frame=fc)
    ca = hp + F * 1.75 + Rt * 0.35 + Vector((0, 0, 0.42))
    cam = Cam(lens=30, loc=tuple(ca), target=tuple(hp + Vector((0, 0, 0.36))))
    cam.key(1, loc=tuple(ca), target=tuple(hp + Vector((0, 0, 0.36))))
    cam.key(fc - 1, loc=tuple(ca + Vector((0, 0.12, 0))), target=tuple(hp + Vector((0, 0, 0.36))))
    cut_cam(cam, fc, pp + Vector((0.02, -0.1, 0.33)), pp, lens=42)
    cam.key(n, loc=tuple(pp + Vector((0.02, -0.08, 0.29))), target=tuple(pp))
    face_light(cam, energy=10, size=1.0)
    return n


def shout_pose(d, n, roll_side="Left"):
    """On the toilet: one hand cupped at the mouth, the other waving the roll up high - DONE!"""
    _update()
    hd = d.world("Head"); F = fwd_of(d); Rt = right_of(d)
    m = eye(d) + F * 0.05 + Vector((0, 0, -0.07))
    cside = "Right" if roll_side == "Left" else "Left"
    sg = 1 if cside == "Right" else -1                             # +1: the cupping hand on his right
    grip(d, cside, m + Rt * (0.07 * sg) + Vector((0, 0, -0.075)) + F * 0.02, reach=0.0)
    fingers(d, cside, [(1, 30, 15)])
    hi = hd - Rt * (0.3 * sg) + Vector((0, 0, 0.36)) + F * 0.12
    r = roll(f"roll_{d.name}", hi, axis="Z", tail=0.12)
    for k, f in enumerate(range(1, n + 1, 4)):
        key_obj(r, f, hi + Rt * (0.035 * (1 if k % 2 else -1)), (0, (14 if k % 2 else -14), 0))
    grip(d, roll_side, hi + Vector((0, 0, -0.075)), parent=r, reach=0.0)
    fingers(d, roll_side, [(1, 62, 38)])
    return r


@shot
def sh03():
    """DONE! - Dale on the toilet, one hand cupped to his mouth, waving the roll overhead, yelling for you."""
    n = frames_of("sh03")
    info = your_bathroom()
    d = dale(boxers=False)
    on_toilet(d, info, over=merge(SIT, {"lowerneck": {"rx": 8}, "upperneck": {"rx": 6}, "lowerback": {"rx": -5}}))
    shout_pose(d, n)
    face(d, 1, SHOUT); face(d, n, dict(SHOUT, jawOpen=0.95))
    _update()
    hp = d.world("Hips"); F = fwd_of(d)
    c0 = hp + F * 1.3 + Vector((-0.22, 0, 0.72)); c1 = hp + F * 1.0 + Vector((-0.18, 0, 0.74))
    cam = Cam(lens=26, loc=tuple(c0), target=tuple(hp + Vector((0, 0, 0.66))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=14, size=1.0)
    return n


@shot
def sh04():
    """For three years, you've wiped it. - the wall behind the toilet is covered in tally marks (three years of
    them); you stand beside Dale, dead inside, snapping on a yellow rubber glove, while he waves the roll at you."""
    n = frames_of("sh04")
    info = your_bathroom()
    d = dale(boxers=False)
    on_toilet(d, info)
    lap_hands(d, sides=("Right",))
    _update()
    tp = info["toilet"].matrix_world.translation
    y = you((tp.x + 0.62, tp.y - 0.5, 0), rot_z=-20)
    idle(y, n)
    gloves(y)
    _update()
    F = fwd_of(y)
    lw0 = y.world("LeftForeArm", tail=True)
    hold(y, "Left", lw0 + F * 0.22 + Vector((0, 0, 0.22)), name="lhand04")
    _update()
    lw = y.world("LeftForeArm", tail=True); le = y.world("LeftForeArm")
    la = empty("cuffpull04", lw)
    for f, s_ in ((1, 0.12), (14, 0.5), (22, 0.14), (32, 0.55), (38, 0.6)):
        key_obj(la, f, lw + (le - lw) * s_ + Vector((0, 0, 0.012)))
    grip(y, "Right", la.location, parent=la, reach=0.07, keys=[(1, 1.0), (38, 1.0), (43, 0.0)])
    fingers(y, "Right", [(1, 50, 35)])
    face(y, 1, DEAD_INSIDE); blink(y, [20, 46])
    look_keys(y, d, [(1, 0.0), (36, 0.0), (44, 0.7)])
    hd = d.world("Head"); Rd = right_of(d)
    hi = hd - Rd * 0.3 + Vector((0, 0, 0.3)) + fwd_of(d) * 0.1
    r = roll("roll04", hi, axis="Z", tail=0.1)
    for k, f in enumerate(range(1, n + 1, 6)):
        key_obj(r, f, hi + Rd * (0.04 if k % 2 else -0.04), (0, 15 if k % 2 else -15, 0))
    grip(d, "Left", hi + Vector((0, 0, -0.075)), parent=r, reach=0.0)
    fingers(d, "Left", [(1, 62, 38)])
    face(d, 1, BEAM)
    look_keys(d, y, [(1, 0.85)])
    c0 = Vector((-0.4, tp.y - 1.75, 1.42)); c1 = Vector((-0.32, tp.y - 1.55, 1.4))
    cam = Cam(lens=24, loc=tuple(c0), target=(0.28, tp.y - 0.2, 1.05))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=12, size=1.2)
    return n


@shot
def sh05():
    """Today, you're done. - you rip the gloves off, fling them on the floor and fold your arms, chin up."""
    n = frames_of("sh05")
    info = your_bathroom()
    tp = info["toilet"].matrix_world.translation
    y = you((tp.x + 0.55, tp.y - 0.95, 0), rot_z=15)
    idle(y, n)
    fr = 12
    gloves(y, keys=[(1, 1.0), (fr, 1.0), (fr + 1, 0.0)])
    _update()
    F = fwd_of(y); Rt = right_of(y); ch_ = y.world("Spine1")
    for side, sg in (("Left", 1), ("Right", -1)):                  # sg: +1 your left hand (on the -Rt side)
        t = empty(f"arms05{side}", (0, 0, 0))
        up = ch_ + F * 0.32 - Rt * (0.17 * sg) + Vector((0, 0, 0.1))
        yank = ch_ + F * 0.42 - Rt * (0.32 * sg) + Vector((0, 0, -0.32))
        fold = ch_ + F * (0.19 if side == "Left" else 0.22) + Rt * (0.05 * sg) + Vector((0, 0, 0.0 if side == "Left" else -0.04))
        for f, p in ((1, up), (fr - 2, up + Vector((0, 0, 0.04))), (fr + 2, yank), (fr + 10, fold), (n, fold)):
            key_obj(t, f, p)
        grip(y, side, t.location, parent=t, reach=0.0)
        fingers(y, side, [(1, 15, 10), (fr + 6, 15, 10), (fr + 10, 75, 45)])
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.05)
        gl = bpy.context.object; gl.name = f"glove05{side}"; gl.scale = (0.7, 1.3, 0.35); gl.data.materials.append(rubber())
        bpy.ops.object.shade_smooth()
        floor = Vector((yank.x + F.x * 0.25, yank.y + F.y * 0.25, 0.02))
        gl.hide_render = True; gl.keyframe_insert("hide_render", frame=1); gl.keyframe_insert("hide_render", frame=fr)
        gl.hide_render = False; gl.keyframe_insert("hide_render", frame=fr + 1)
        key_obj(gl, fr + 1, yank + F * 0.08, (0, 0, 0)); key_obj(gl, fr + 7, floor, (0, 0, 40 * sg)); key_obj(gl, n, floor, (0, 0, 40 * sg))
    face(y, 1, STERN); face(y, fr, dict(RAGE, jawOpen=0.2)); face(y, fr + 8, HERO); blink(y, [32])
    hd = y.world("Head")
    c0 = hd + F * 1.15 + Vector((-0.12, 0, -0.28)); c1 = hd + F * 0.98 + Vector((-0.1, 0, -0.26))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.3))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=14, size=1.0)
    return n


@shot
def sh06():
    """One last wipe, Dale begs, - Dale on the toilet, leaning in, hands clasped, enormous puppy eyes up at you."""
    n = frames_of("sh06")
    info = your_bathroom()
    d = dale(boxers=False)
    on_toilet(d, info, over=merge(SIT, {"root": {"rx": 14}, "lfemur": {"rx": -102}, "rfemur": {"rx": -102},
                                        "lowerneck": {"rx": 8}, "upperneck": {"rx": 10}}))
    _update()
    F = fwd_of(d); ch_ = d.world("Spine1")
    cl = empty("clasp06", ch_ + F * 0.3 + Vector((0, 0, 0.1)))
    for k, f in enumerate(range(1, n + 1, 5)):                      # pleading shakes
        key_obj(cl, f, ch_ + F * 0.3 + Vector((0, 0, 0.1 + (0.018 if k % 2 else -0.012))))
    for side, sg in (("Left", 1), ("Right", -1)):
        grip(d, side, cl.location + right_of(d) * (-0.025 * sg), parent=cl, reach=0.07)
        fingers(d, side, [(1, 70, 45)])
    face(d, 1, PUPPY); blink(d, [26, 48])
    tears(d, n, drops=3)
    _update()
    hd = d.world("Head")
    c0 = hd + F * 1.0 + Vector((0.1, 0, 0.3)); c1 = hd + F * 0.82 + Vector((0.08, 0, 0.27))
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.14))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    look_keys(d, cam_eye(cam), [(1, 0.9)])
    face_light(cam, energy=12, size=1.0)
    return n


@shot
def sh07():
    """and I'll leave you alone forever. - right hand raised like an oath, left on his heart, eyes closed, solemn...
    and on "forever" a sly wink at us."""
    n = frames_of("sh07")
    info = your_bathroom()
    d = dale(boxers=False)
    on_toilet(d, info, over=merge(SIT, {"lowerback": {"rx": -4}}))
    _update()
    F = fwd_of(d); Rt = right_of(d); hd = d.world("Head"); ch_ = d.world("Spine1")
    oath = hd + Rt * 0.28 + Vector((0, 0, -0.27)) + F * 0.12               # the wrist at shoulder height: palm up by his head
    o = empty("oath07", oath)
    key_obj(o, 1, oath + Vector((0, 0, -0.3))); key_obj(o, 8, oath)
    grip(d, "Right", oath, parent=o, reach=0.0)
    fingers(d, "Right", [(1, 0, 0)])
    grip(d, "Left", ch_ + F * 0.12 - Rt * 0.06 + Vector((0, 0, 0.02)), reach=0.0)
    fingers(d, "Left", [(1, 10, 5)])
    fw = at("sh07", 13.3)                                           # "forever"
    face(d, 1, SOLEMN); face(d, 6, SOLEMN); face(d, fw - 2, dict(SOLEMN, eyeBlinkLeft=0.6, eyeBlinkRight=0.6))
    face(d, fw + 2, WINK); face(d, fw + 12, WINK); face(d, n, SMUG)
    c0 = hd + F * 1.45 + Vector((-0.05, 0, -0.04)); c1 = hd + F * 1.22 + Vector((-0.04, 0, -0.05))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.18))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    look_keys(d, cam_eye(cam), [(1, 0.0), (fw - 4, 0.0), (fw + 1, 0.9)])
    face_light(cam, energy=12, size=1.0)
    return n


@shot
def sh08():
    """So you suit up, - hero shot from low: you snap the swim goggles down over your eyes, yellow gloves on, jaw set."""
    n = frames_of("sh08")
    info = your_bathroom()
    tp = info["toilet"].matrix_world.translation
    y = you((tp.x + 0.5, tp.y - 1.0, 0), rot_z=15)
    idle(y, n)
    gloves(y)
    fs = 14
    goggles(y, keys=[(1, 0.0), (fs - 3, 0.0), (fs, 1.0)])
    _update()
    hd = y.world("Head"); F = fwd_of(y)
    g = empty("gogpull08", (0, 0, 0))
    for f, p in ((1, hd + F * 0.12 + Vector((0.06, 0, 0.16))), (fs - 3, hd + F * 0.13 + Vector((0.06, 0, 0.17))),
                 (fs, hd + F * 0.16 + Vector((0.06, 0, 0.08))), (fs + 8, hd + F * 0.3 + Vector((0.18, 0, -0.35)))):
        key_obj(g, f, p)
    grip(y, "Right", g.location, parent=g, reach=0.06, keys=[(1, 1.0), (fs + 4, 1.0), (fs + 10, 0.0)])
    fingers(y, "Right", [(1, 45, 30)])
    face(y, 1, DETERMINED); face(y, fs + 2, HERO)
    c0 = hd + F * 0.85 + Vector((0.15, 0, -0.55)); c1 = hd + F * 0.7 + Vector((0.12, 0, -0.5))
    cam = Cam(lens=24, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.05))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=14, size=1.0)
    return n


WIPER = {"lowerback": {"rx": 24, "rz": 14}, "upperback": {"rx": 6}, "lfemur": {"rx": -20}, "rfemur": {"rx": -20},
         "ltibia": {"rx": 26}, "rtibia": {"rx": 26}, "lowerneck": {"rx": 8, "ry": 34}, "upperneck": {"rx": 8, "ry": 30}}


def wipe_scene(info, n, tag, cry=False, phone=True, stink_on=True, key="toilet", dale_seq=None):
    """The wipe: Dale leaning forward on the toilet, smiling at his phone; you beside him facing us, knees bent,
    leaning away, goggles on, eyes screwed shut, holding your nose with your left hand while your right arm reaches
    round behind his back with a wad of paper - up, down, up, down. Returns (dale, you)."""
    d = dale(boxers=False)
    if dale_seq:
        on_toilet(d, info, key=key, seq=dale_seq, n=n)
    else:
        on_toilet(d, info, key=key, over=LEAN)
    _update()
    F = fwd_of(d); Rt = right_of(d); hp = d.world("Hips")
    if phone:
        pp = hp + F * 0.47 + Vector((0, 0, 0.36))                    # up in front of his face
        ph = living.phone(f"phone{tag}", screen=os.path.join(D24, "phone_dale.png"), lit=True)
        ph.location = pp; ph.rotation_euler = (math.radians(-75), 0, 0)
        look_keys(d, ph, [(1, 0.6)])
        for side, sg in (("Left", 1), ("Right", -1)):
            grip(d, side, pp + Rt * (-0.05 * sg), reach=0.065)
            fingers(d, side, [(1, 50, 30)])
    face(d, 1, dict(BLISS, eyeBlinkLeft=0.35, eyeBlinkRight=0.35)); blink(d, [30, 58])
    tp = info[key].matrix_world.translation
    y = you((tp.x + 0.46, tp.y + 0.0, 0), rot_z=-12)
    pose(y, merge(LEVEL, WIPER))
    floor_feet(y)
    gloves(y)
    goggles(y)
    _update()
    behind = hp + Vector((0, 0, 0.26)) - F * 0.13                 # round behind his lower back
    w = empty(f"wipe{tag}", behind)
    for k, f in enumerate(range(1, n + 1, 7)):
        key_obj(w, f, behind + Vector((0, 0, 0.09 if k % 2 else 0.0)) + Rt * 0.025 * (1 if k % 3 else -1))
    grip(y, "Right", behind, parent=w, reach=0.07)
    wd = wad(f"wad{tag}"); y.attach(wd, "RightHand", keep_world=False); wd.location = (0, 0.07, 0.02)
    fingers(y, "Right", [(1, 55, 35)])
    pinch_nose(y, "Left", [(1, 1.0)])
    face(y, 1, CRY if cry else GAG)
    if cry:
        tears(y, n, drops=4)
    if stink_on:
        stink(hp + Rt * 0.3 + F * 0.05 + Vector((0, 0, 0.08)), n, count=3, seed=7, size=1.6, name=f"stinkA{tag}")
        stink(hp - Rt * 0.3 + F * 0.05 + Vector((0, 0, 0.08)), n, count=3, seed=9, size=1.6, name=f"stinkB{tag}")
        flies(hp + F * 0.15 + Vector((0, 0, 0.62)), n, count=3)
    return d, y


@shot
def sh09():
    """and wipe it one last time. - the wipe (see wipe_scene): goggles, gloves, holding your nose, eyes screwed shut,
    stink rising; Dale blissfully scrolling his phone."""
    n = frames_of("sh09")
    info = your_bathroom()
    d, y = wipe_scene(info, n, "09")
    _update()
    hp = d.world("Hips"); F = fwd_of(d)
    mid = (hp + y.world("Hips")) / 2
    c0 = mid + F * 1.85 + Vector((0.05, 0, 0.78)); c1 = mid + F * 1.55 + Vector((0.04, 0, 0.76))
    cam = Cam(lens=26, loc=tuple(c0), target=tuple(mid + Vector((0, 0, 0.45))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=12, size=1.2)
    return n


# ---------------------------------------------------------------------------- the next morning, the couch
HOVER = {"root": {"rx": 24}, "lfemur": {"rx": -70, "ry": -10, "rz": -14}, "rfemur": {"rx": -70, "ry": 10, "rz": 14},
         "ltibia": {"rx": 78}, "rtibia": {"rx": 78}, "lowerneck": {"rx": 4}, "upperneck": {"rx": 6}}      # half-squat
SIT_COUCH = merge(SIT, {"lowerback": {"rx": -10}, "lowerneck": {"rx": 22}, "upperneck": {"rx": 18}})


def plant_feet(ch, frames, floor=0.0):
    """Key the rig's height so the lower foot stays on the floor at each of these frames (an animated squat or sit
    lifts the feet otherwise: the pose keeps the hips in place)."""
    sc = bpy.context.scene
    zs = []
    for f in frames:
        sc.frame_set(f); bpy.context.view_layer.update()
        lo = min(ch.world(b, tail=True).z for b in ("LeftToeBase", "RightToeBase", "LeftFoot", "RightFoot"))
        zs.append((f, ch.rig.location.z + floor + 0.025 - lo))
    for f, z in zs:
        ch.rig.location.z = z; ch.rig.keyframe_insert("location", index=2, frame=f)
    sc.frame_set(1)


def morning_room():
    return living.living_room("yours", morning=True)


def you_at_window(n):
    """You by the sunny living-room window with a mug of coffee (sh10, sh12). Returns (you, mug, mug position)."""
    y = you((living.W / 2 - 1.05, 0.35, 0), rot_z=-28)
    pose(y, STAND)
    _update()
    F = fwd_of(y); Rt = right_of(y); sp = y.world("Spine1")
    mp = sp + F * 0.3 - Rt * 0.04 + Vector((0, 0, -0.02))
    m = ep23.mug("mug10", mp)
    grip(y, "Right", mp + Rt * 0.055 + Vector((0, 0, 0.05)), parent=m, reach=0.06)
    grip(y, "Left", mp - Rt * 0.05 + Vector((0, 0, 0.03)), parent=m, reach=0.06)
    fingers(y, "Right", [(1, 60, 35)]); fingers(y, "Left", [(1, 55, 30)])
    return y, m, mp


@shot
def sh10():
    """The next morning. - sunshine through the living-room window: you, mug of coffee in both hands, eyes closed,
    breathing in the peace."""
    n = frames_of("sh10")
    morning_room()
    y, m, mp = you_at_window(n)
    key_obj(m, 1, mp); key_obj(m, 12, mp + Vector((0, 0, 0.025))); key_obj(m, n, mp + Vector((0, 0, 0.03)))
    face(y, 1, RELIEF); face(y, n, dict(RELIEF, mouthSmileLeft=0.75, mouthSmileRight=0.75))
    _update()
    hd = y.world("Head"); F = fwd_of(y); Rt = right_of(y)
    c0 = hd + F * 1.3 + Rt * 0.2 + Vector((0, 0, -0.15)); c1 = hd + F * 1.1 + Rt * 0.16 + Vector((0, 0, -0.14))
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.2))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=8, size=1.0, color=(1.0, 0.9, 0.78))
    return n


@shot
def sh11():
    """DONE! - again: Dale on the toilet, yelling, roll waving - seen from the bathroom doorway this time."""
    n = frames_of("sh11")
    info = your_bathroom()
    d = dale(boxers=False)
    on_toilet(d, info, over=merge(SIT, {"lowerneck": {"rx": 6}, "upperneck": {"rx": 4}, "lowerback": {"rx": -5}}))
    shout_pose(d, n, roll_side="Right")
    face(d, 1, dict(SHOUT, mouthSmileLeft=0.6, mouthSmileRight=0.6)); face(d, n, dict(SHOUT, jawOpen=1.0))
    _update()
    hp = d.world("Hips"); F = fwd_of(d); Rt = right_of(d)
    c0 = hp + F * 1.45 - Rt * 0.7 + Vector((0, 0, 0.95)); c1 = hp + F * 1.2 - Rt * 0.55 + Vector((0, 0, 0.92))
    cam = Cam(lens=28, loc=tuple(c0), target=tuple(hp + Vector((0, 0, 0.6))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=14, size=1.0)
    return n


@shot
def sh12():
    """He lied. - close on you at the window: the mug slips out of your hands and drops out of frame; your face falls."""
    n = frames_of("sh12")
    morning_room()
    y, m, mp = you_at_window(n)
    fd = 4
    key_obj(m, 1, mp + Vector((0, 0, 0.03)), (0, 0, 0)); key_obj(m, fd, mp + Vector((0, 0, 0.03)), (0, 0, 0))
    key_obj(m, fd + 9, mp + Vector((0, 0, -0.9)), (35, 10, 0))
    for c in y.rig.pose.bones["LeftForeArm"].constraints:
        c.influence = 1.0; c.keyframe_insert("influence", frame=fd); c.influence = 0.0; c.keyframe_insert("influence", frame=fd + 6)
    for c in y.rig.pose.bones["RightForeArm"].constraints:
        c.influence = 1.0; c.keyframe_insert("influence", frame=fd + 1); c.influence = 0.0; c.keyframe_insert("influence", frame=fd + 7)
    _update()
    hd = y.world("Head"); F = fwd_of(y); Rt = right_of(y)
    face(y, 1, RELIEF); face(y, fd, dict(SHOCK, jawOpen=0.25)); face(y, fd + 8, CRUSHED); face(y, n, dict(CRUSHED, jawOpen=0.4))
    c0 = hd + F * 0.85 + Rt * 0.12 + Vector((0, 0, -0.06)); c1 = hd + F * 0.7 + Rt * 0.1 + Vector((0, 0, -0.06))
    cam = Cam(lens=34, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.08))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=8, size=1.0, color=(1.0, 0.9, 0.78))
    return n


def couch_scene():
    """The living room by day, Dale (boxers on, trousers round his ankles) standing in front of your white couch."""
    living.living_room("yours")
    d = dale((living.COUCH.x + 0.72, living.COUCH.y - 0.62, 0), rot_z=0, boxers=True)
    return d


@shot
def sh13():
    """Wipe it, he says, or I sit on your couch. - Dale in front of your white couch holds the roll out to you;
    then he sinks into a half-squat, his bare-ish behind hovering over the cushion, eyebrows going."""
    n = frames_of("sh13")
    d = couch_scene()
    ts = at("sh13", 23.58)                                           # "or I sit"
    pose_seq(d, [(1, STAND), (ts - 2, STAND), (ts + 12, HOVER), (n, HOVER)], n)
    plant_feet(d, [1, ts - 2, ts + 3, ts + 7, ts + 12, n])
    _update()
    F = fwd_of(d); Rt = right_of(d); sp = d.world("Spine1")
    out = sp + F * 0.45 + Rt * 0.12 + Vector((0, 0, 0.02))
    r = roll("roll13", out, axis="X", tail=0.12)
    key_obj(r, 1, out - F * 0.15 + Vector((0, 0, -0.1)), (0, 0, 0)); key_obj(r, 7, out, (0, 0, 0))
    key_obj(r, ts - 2, out + Vector((0, 0, 0.02)), (0, 0, 0))
    _update(ts + 12)
    out2 = d.world("Spine1") + F * 0.42 + Rt * 0.14
    key_obj(r, ts + 12, out2, (0, 0, -15)); key_obj(r, n, out2 + Vector((0, 0, 0.01)), (0, 0, -15))
    grip(d, "Right", out, parent=r, reach=0.07)
    fingers(d, "Right", [(1, 62, 38)])
    _update()
    lp = d.world("Hips") - Rt * 0.25 + Vector((0, 0, -0.05))
    lh = empty("lhand13", lp)
    _update(ts + 12)
    key_obj(lh, 1, lp); key_obj(lh, ts, lp)
    key_obj(lh, ts + 10, d.world("Hips") - Rt * 0.42 + F * 0.05 + Vector((0, 0, 0.12)))         # patting toward the cushion
    for k, f in enumerate(range(ts + 14, n + 1, 5)):
        key_obj(lh, f, d.world("Hips") - Rt * 0.42 + F * 0.05 + Vector((0, 0, 0.12 + (0.04 if k % 2 else 0.0))))
    grip(d, "Left", lp, parent=lh, reach=0.0)
    face(d, 1, dict(SMILE)); face(d, ts, DEVIL)
    for k, f in enumerate(range(ts + 6, n, 6)):                     # eyebrows going up and down
        d.expr(f, {"browOuterUpLeft": 1.0 if k % 2 == 0 else 0.3, "browOuterUpRight": 1.0 if k % 2 == 0 else 0.3,
                   "browInnerUp": 0.8 if k % 2 == 0 else 0.1})
    y = you((living.COUCH.x + 0.35, living.COUCH.y - 2.0, 0), rot_z=180 + 14)
    idle(y, n)
    face(y, 1, STERN)
    _update()
    hd_y = y.world("Head"); hd_d = d.world("Head")
    c0 = hd_y + Vector((0.2, -0.82, 0.05)); c1 = hd_y + Vector((0.21, -0.74, 0.04))
    cam = Cam(lens=28, loc=tuple(c0), target=tuple(hd_d + Vector((0.02, 0, -0.5))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    look_keys(d, cam_eye(cam), [(1, 0.8)])
    face_light(cam, energy=10, size=1.2)
    return n


def arms_crossed(ch, f0=1):
    _update()
    F = fwd_of(ch); Rt = right_of(ch); ch_ = ch.world("Spine1")
    for side, sg in (("Left", 1), ("Right", -1)):
        p = ch_ + F * (0.19 if side == "Left" else 0.22) + Rt * (0.05 * sg) + Vector((0, 0, 0.0 if side == "Left" else -0.04))
        grip(ch, side, p, reach=0.0)
        fingers(ch, side, [(1, 100, 50)])


@shot
def sh14():
    """You say no. - close on you, arms folded, shaking your head: no."""
    n = frames_of("sh14")
    living.living_room("yours")
    y = you((living.COUCH.x - 0.35, living.COUCH.y - 2.05, 0), rot_z=180 - 12)
    keys = [(1, STAND)]
    for k, f in enumerate(range(4, n - 2, 5)):
        keys.append((f, merge(STAND, {"lowerneck": {"ry": 22 if k % 2 == 0 else -22}, "upperneck": {"ry": 16 if k % 2 == 0 else -16}})))
    keys.append((n, STAND))
    pose_seq(y, keys, n)
    arms_crossed(y)
    face(y, 1, STERN); face(y, 6, dict(STERN, mouthPressLeft=0.6, mouthPressRight=0.6, browDownLeft=0.8, browDownRight=0.8))
    _update()
    hd = y.world("Head"); F = fwd_of(y)
    c0 = hd + F * 1.05 + Vector((0, 0, -0.12)); c1 = hd + F * 0.9 + Vector((0, 0, -0.12))
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.22))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=10, size=1.0)
    return n


@shot
def sh15():
    """He sits on your couch. - Dale drops onto your white couch and wiggles his behind into it, blissful, green stink
    rising; you clutch your head and scream."""
    n = frames_of("sh15")
    d = couch_scene()
    fs = 6
    wig = [(1, HOVER), (fs, SIT_COUCH)]
    for k, f in enumerate(range(fs + 3, n + 1, 3)):
        wig.append((f, merge(SIT_COUCH, {"root": {"rz": 7 if k % 2 == 0 else -7}})))
    pose_seq(d, wig, n)
    _update(fs)
    hp = d.world("Hips")
    dz = living.SEAT_Z + 0.06 - hp.z
    z0 = d.rig.location.z
    plant_feet(d, [1])
    z1 = d.rig.location.z
    for f, z in ((1, z1), (fs, z0 + dz - 0.03), (fs + 3, z0 + dz + 0.02), (fs + 6, z0 + dz)):
        d.rig.location.z = z; d.rig.keyframe_insert("location", index=2, frame=f)
    y0 = d.rig.location.y
    for f, yy in ((1, y0), (fs, y0 + 0.28), (n, y0 + 0.28)):
        d.rig.location.y = yy; d.rig.keyframe_insert("location", index=1, frame=f)
    lap_hands(d)
    face(d, 1, DEVIL); face(d, fs + 1, BLISS); face(d, n, dict(BLISS, mouthSmileLeft=1.0, mouthSmileRight=1.0))
    _update(fs + 6)
    hp = d.world("Hips")
    stink(hp + Vector((0.35, -0.1, -0.02)), n, f0=fs, count=3, seed=3, size=1.5, name="stink15a")
    stink(hp + Vector((-0.38, -0.1, -0.02)), n, f0=fs + 4, count=3, seed=5, size=1.5, name="stink15b")
    y = you((living.COUCH.x - 0.02, living.COUCH.y - 1.8, 0), rot_z=24)
    idle(y, n)
    _update()
    hd = y.world("Head"); Ry = right_of(y)
    for side, sg in (("Left", -1), ("Right", 1)):
        grip(y, side, hd + Ry * (0.1 * sg) + Vector((0, 0, 0.02)), reach=0.07, keys=[(1, 0.0), (fs, 0.0), (fs + 4, 1.0)])
    face(y, 1, SHOCK); face(y, fs + 3, SCREAM)
    _update(fs + 6)
    c0 = Vector((living.COUCH.x + 0.95, living.COUCH.y - 3.55, 1.42)); c1 = c0 + Vector((0.0, 0.1, -0.01))
    cam = Cam(lens=24, loc=tuple(c0), target=(living.COUCH.x + 0.32, living.COUCH.y - 0.95, 0.95))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=10, size=1.2)
    return n


# ---------------------------------------------------------------------------- the car
CAR_AT = Vector((1.2, -4.15, 0.0))          # your car at the kerb, facing +X: the driver's side toward the pavement


def street_car(night=False):
    """The street by day with your blue family car at the kerb outside your house, windows down (episode 6's car,
    the headliner fix from episode 23). The car root stays at the origin until car_park() (seat people first)."""
    nb.street(night=night, grass_density=2500)
    car = ep6.Car("mycar", "family", (0.08, 0.3, 0.72), interior=True, windows_down=True)
    P = car.P
    box("mycar_headliner", (P["x_ws"] - P["rake"] - P["x_rt"] + 0.1, P["W"] - 0.25, 0.02),
        ((P["x_ws"] - P["rake"] + P["x_rt"]) / 2, 0, P["roof"] - 0.035),
        mat_flat("headliner", (0.16, 0.16, 0.17), rough=0.95)).parent = car.root
    for s_ in (1, -1):
        ep18.hide(f"mycar_boost{s_}")
    return car


def hide_trees():
    for o in bpy.data.objects:
        if o.name.startswith("nb_tree") or (o.parent and o.parent.name.startswith("nb_tree")):
            o.hide_render = True; o.hide_viewport = True


def car_park(car):
    car.root.location = CAR_AT
    car.root.rotation_euler = (0, 0, 0)
    _update()


def driver_window(car):
    """World point at the middle of the driver's open window."""
    x, y, z = car.seats[0]
    return car.root.matrix_world @ Vector((x + 0.05, car.P["W"] / 2, car.P["belt"] + 0.2))


@shot
def sh16():
    """Wipe it, or I sit in your car. - on the pavement by your car: Dale holds the roll out to you, then leans to the
    open driver's window and pats the seat, eyebrows up."""
    n = frames_of("sh16")
    car = street_car()
    car_park(car)
    hide_trees()
    win = driver_window(car)
    d = dale((win.x + 0.35, win.y + 0.55, 0), rot_z=180 + 35, boxers=True)
    ts = at("sh16", 28.66)                                           # "or I sit"
    LEANW = {"root": {"rx": 28}, "lfemur": {"rx": -24}, "rfemur": {"rx": -24}, "lowerneck": {"rx": -6, "ry": 30}, "upperneck": {"rx": -4, "ry": 24}}
    pose_seq(d, [(1, STAND), (ts - 2, STAND), (ts + 9, LEANW), (n, LEANW)], n)
    plant_feet(d, [1, ts - 2, ts + 4, ts + 9, n])
    _update()
    F = fwd_of(d); Rt = right_of(d); sp = d.world("Spine1")
    out = sp + F * 0.45 + Rt * 0.1
    r = roll("roll16", out, axis="X", tail=0.12)
    key_obj(r, 1, out - F * 0.12 + Vector((0, 0, -0.1))); key_obj(r, 6, out); key_obj(r, ts, out + Vector((0, 0, 0.02)))
    _update(ts + 9)
    out2 = d.world("Spine1") + F * 0.3 + Rt * 0.25 + Vector((0, 0, -0.15))
    key_obj(r, ts + 9, out2); key_obj(r, n, out2)
    grip(d, "Right", out, parent=r, reach=0.07)
    fingers(d, "Right", [(1, 62, 38)])
    seat = car.root.matrix_world @ Vector((car.seats[0][0] + 0.05, car.seats[0][1], car.seats[0][2] + 0.05))
    pat = empty("pat16", seat)
    _update()
    rest = d.world("Hips") - Rt * 0.22 + Vector((0, 0, -0.05))
    key_obj(pat, 1, rest); key_obj(pat, ts, rest)
    for k, f in enumerate(range(ts + 9, n + 1, 5)):
        key_obj(pat, f, seat + Vector((0, 0, 0.06 if k % 2 else 0.0)))
    grip(d, "Left", rest, parent=pat, reach=0.0)
    face(d, 1, SMILE); face(d, ts, DEVIL)
    for k, f in enumerate(range(ts + 8, n, 6)):
        d.expr(f, {"browOuterUpLeft": 1.0 if k % 2 == 0 else 0.3, "browOuterUpRight": 1.0 if k % 2 == 0 else 0.3})
    y = you((win.x + 1.2, win.y + 1.25, 0), rot_z=-50)
    idle(y, n)
    face(y, 1, STERN); face(y, ts + 6, dict(SHOCK, jawOpen=0.0))
    _update()
    hd_y = y.world("Head"); hd_d = d.world("Head")
    c0 = Vector((win.x + 1.75, win.y + 2.45, 1.85)); c1 = c0 + Vector((-0.12, -0.15, -0.02))
    cam = Cam(lens=26, loc=tuple(c0), target=tuple(win + Vector((-0.15, 0.3, -0.12))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    look_keys(d, cam_eye(cam), [(1, 0.8), (ts, 0.8), (ts + 6, 0.6)])
    face_light(cam, energy=12, size=1.2)
    return n


@shot
def sh17():
    """He sits in your car. - Dale in the driver's seat, wiggling his behind into it, eyes closed in bliss; green
    stink pours out of the open window; you on the pavement, hands on your head, screaming."""
    n = frames_of("sh17")
    car = street_car()
    d = dale(boxers=True)
    keys = [(1, merge(ep6.DRIVE, LEVEL))]
    for k, f in enumerate(range(4, n + 1, 3)):
        keys.append((f, merge(ep6.DRIVE, LEVEL, {"root": {"rz": 6 if k % 2 == 0 else -6}})))
    car.seat_char(d, 0, pose_over=merge(ep6.DRIVE, LEVEL), hands="wheel")
    pose_seq(d, keys, n)
    car_park(car)
    hide_trees()
    face(d, 1, BLISS); face(d, n, dict(BLISS, mouthSmileLeft=1.0, mouthSmileRight=1.0))
    win = driver_window(car)
    stink(win + Vector((0.0, 0.05, -0.05)), n, count=4, seed=4, size=1.8, name="stink17a")
    stink(win + Vector((-0.45, 0.05, 0.0)), n, f0=4, count=3, seed=6, size=1.6, name="stink17b")
    y = you((win.x + 1.15, win.y + 1.05, 0), rot_z=75)
    idle(y, n)
    _update()
    hd = y.world("Head"); Ry = right_of(y)
    for side, sg in (("Left", -1), ("Right", 1)):
        grip(y, side, hd + Ry * (0.1 * sg) + Vector((0, 0, 0.02)), reach=0.07)
    face(y, 1, SCREAM)
    hd_d = d.world("Head")
    c0 = Vector((win.x + 3.1, win.y + 0.75, 1.55)); c1 = c0 + Vector((-0.25, 0.0, -0.02))
    cam = Cam(lens=24, loc=tuple(c0), target=tuple((hd_d + hd) / 2 + Vector((0, 0, -0.25))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=12, size=1.2)
    return n


# ---------------------------------------------------------------------------- the bidet
def water_mat():
    return nb._mat("jetwater", lambda: mat_flat("ep24_jet", (0.6, 0.82, 0.95), rough=0.05, emit=(0.45, 0.7, 0.9), emit_strength=0.6))


def jet(name, base, top_fn, frames, radius=0.06):
    """A column of water from `base` up to a moving point: top_fn(frame) -> world point (None = off). Keyed scale."""
    o = cylinder(name, radius, 1.0, (0, 0, 0), water_mat(), verts=20)
    for v in o.data.vertices:
        v.co.z += 0.5
    nz = o.modifiers.new("wobble", "DISPLACE"); tx = bpy.data.textures.new(f"{name}_tx", "CLOUDS"); tx.noise_scale = 0.05
    nz.texture = tx; nz.strength = 0.02
    o.location = base
    for f in frames:
        t = top_fn(f)
        if t is None:
            o.scale = (0.01, 0.01, 0.01)
        else:
            h = max(0.01, (Vector(t) - Vector(base)).length)
            o.scale = (1.0, 1.0, h)
        o.keyframe_insert("scale", frame=f)
    return o


def spray(name, center, n, f0=1, count=14, seed=1, speed=0.06, up=0.05, size=0.012):
    """Droplets flying out of a point and falling (one burst, then looping every 10 frames)."""
    r = random.Random(seed)
    m = water_mat()
    for k in range(count):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=size * r.uniform(0.6, 1.3), segments=8, ring_count=6)
        o = bpy.context.object; o.name = f"{name}{k}"; o.data.materials.append(m)
        a = r.uniform(0, 6.28); v = Vector((math.cos(a) * speed, math.sin(a) * speed, up * r.uniform(0.6, 1.4)))
        st = f0 + r.randint(0, 9)
        o.scale = (0.01,) * 3; o.keyframe_insert("scale", frame=1); o.keyframe_insert("scale", frame=max(1, st - 1))
        f = st
        while f < n:
            for i in range(0, 11):
                p = Vector(center) + v * i - Vector((0, 0, 0.004 * i * i))
                o.location = p; o.keyframe_insert("location", frame=f + i)
                o.scale = (1, 1, 1) if i < 10 else (0.01, 0.01, 0.01); o.keyframe_insert("scale", frame=f + i)
            f += 10


def bidet_box(loc, rot_z=0.0):
    root = empty("bidetbox", loc); root.rotation_euler = (0, 0, math.radians(rot_z))
    cb = nb._mat("bidetboxm", lambda: mat_flat("ep24_boxwhite", (0.92, 0.92, 0.9), rough=0.7))
    box("bidetbox_b", (0.56, 0.36, 0.4), (0, 0, 0.2), cb, bevel=0.004).parent = root
    d = decal("bidetbox_label", os.path.join(D24, "bidet_box.png"), 0.5, (0, -0.182, 0.2), rot=(90, 0, 0), rough=0.6)
    d.parent = root
    for s_ in (-1, 1):                                              # open flaps
        box(f"bidetbox_flap{s_}", (0.56, 0.17, 0.006), (0, s_ * 0.24, 0.43), cb, rot=(s_ * -35, 0, 0)).parent = root
    return root


@shot
def sh18():
    """So you buy him a bidet. - ta-da! The new bidet seat with its control panel, its box on the floor; you present
    it like a game-show host; Dale, on it, eyes the buttons."""
    n = frames_of("sh18")
    info = your_bathroom(bidet=True)
    d = dale(boxers=False)
    on_toilet(d, info)
    lap_hands(d, sides=("Left",))
    _update()
    btn = info["toilet"].matrix_world @ info["toilet_info"]["button"]
    grip(d, "Right", btn + Vector((0.0, -0.02, 0.06)), reach=0.07)
    fingers(d, "Right", [(1, 30, 20)])
    look_keys(d, empty("look18", btn), [(1, 0.9), (26, 0.9), (32, 0.0)])
    face(d, 1, PUZZLED); face(d, 30, dict(SMILE)); face(d, n, BEAM)
    tp = info["toilet"].matrix_world.translation
    bidet_box((tp.x + 0.42, tp.y - 1.25, 0), rot_z=-12)
    y = you((tp.x + 0.8, tp.y - 0.95, 0), rot_z=-15)
    idle(y, n)
    _update()
    F = fwd_of(y); Ry = right_of(y); sh_l = y.world("LeftArm"); sh_r = y.world("RightArm")
    for side, sh_, sg in (("Left", sh_l, -1), ("Right", sh_r, 1)):
        t = empty(f"tada18{side}", sh_)
        low = sh_ + Vector((0, 0, -0.45)) + F * 0.1
        wide = (sh_ + Ry * 0.16 + F * 0.32 + Vector((0, 0, -0.42))) if side == "Right" else \
               (sh_ - Ry * 0.38 + F * 0.12 + Vector((0, 0, 0.02)))
        key_obj(t, 1, low); key_obj(t, 6, low); key_obj(t, 12, wide); key_obj(t, n, wide + Vector((0, 0, 0.02)))
        grip(y, side, low, parent=t, reach=0.0)
        fingers(y, side, [(1, 20, 10), (12, 0, 0)])
    face(y, 1, SMILE); face(y, 10, TADA)
    look_keys(y, d, [(1, 0.0), (12, 0.0), (20, 0.6)])
    c0 = Vector((tp.x + 0.42, tp.y - 2.8, 1.38)); c1 = c0 + Vector((0, 0.18, -0.02))
    cam = Cam(lens=24, loc=tuple(c0), target=(tp.x + 0.42, tp.y - 0.55, 0.85))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=12, size=1.2)
    sparkle("spark18", (tp.x + 0.25, tp.y - 0.05, 0.62), n, f0=10)
    return n


def sparkle(name, center, n, f0=1, count=6, seed=2, size=0.035):
    """Little four-point sparkles popping around a new thing."""
    r = random.Random(seed)
    m = mat_flat(f"{name}_m", (1.0, 0.95, 0.6), emit=(1.0, 0.95, 0.6), emit_strength=3.0)
    for k in range(count):
        bm = bmesh.new()
        pts = []
        for i in range(8):
            a = math.pi * i / 4; rr = 1.0 if i % 2 == 0 else 0.25
            pts.append(bm.verts.new((rr * math.cos(a), 0, rr * math.sin(a))))
        bm.faces.new(pts)
        me = bpy.data.meshes.new(f"{name}{k}"); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(f"{name}{k}", me); lib.scene().collection.objects.link(o); me.materials.append(m)
        p = Vector(center) + Vector((r.uniform(-0.25, 0.25), r.uniform(-0.1, 0.1), r.uniform(-0.1, 0.25)))
        o.location = p
        st = f0 + k * 3
        for f, sc in ((1, 0.0), (max(1, st - 1), 0.0), (st + 3, size * 1.2), (st + 8, 0.0)):
            o.scale = (sc, sc, sc); o.keyframe_insert("scale", frame=f)
        o.rotation_euler = (0, 0, 0); o.keyframe_insert("rotation_euler", frame=st)
        o.rotation_euler = (0, math.radians(90), 0); o.keyframe_insert("rotation_euler", frame=st + 8)


FLAIL_A = {"lhumerus": {"rx": -60, "rz": 40}, "rhumerus": {"rx": -60, "rz": -40}, "lfemur": {"rx": -70, "rz": -10}, "rfemur": {"rx": -40, "rz": 10},
           "ltibia": {"rx": 60}, "rtibia": {"rx": 30}}
FLAIL_B = {"lhumerus": {"rx": -40, "rz": 70}, "rhumerus": {"rx": -40, "rz": -70}, "lfemur": {"rx": -40, "rz": -10}, "rfemur": {"rx": -70, "rz": 10},
           "ltibia": {"rx": 30}, "rtibia": {"rx": 60}}


@shot
def sh19():
    """It launches him - Dale jabs the big red button; a geyser of water blasts out under him and he rockets up out
    of frame, eyes popping."""
    n = frames_of("sh19")
    info = your_bathroom(bidet=True)
    d = dale(boxers=True)
    fp = 5
    for o in d.meshes:                                              # down with the trousers until the blast
        if ".boxers" in o.name:
            o.hide_render = True; o.keyframe_insert("hide_render", frame=1); o.keyframe_insert("hide_render", frame=fp + 2)
            o.hide_render = False; o.keyframe_insert("hide_render", frame=fp + 3)
    on_toilet(d, info, seq=[(1, SIT), (fp + 3, SIT), (fp + 8, merge(SIT, FLAIL_A)), (fp + 12, merge(SIT, FLAIL_B)), (n, merge(SIT, FLAIL_A))], n=n)
    _update()
    btn = info["toilet"].matrix_world @ info["toilet_info"]["button"]
    grip(d, "Right", btn + Vector((0, -0.01, 0.07)), reach=0.07, keys=[(1, 1.0), (fp + 2, 1.0), (fp + 5, 0.0)])
    fingers(d, "Right", [(1, 30, 20)])
    face(d, 1, dict(SMILE)); face(d, fp, dict(SMILE, eyeWideLeft=0.4, eyeWideRight=0.4)); face(d, fp + 3, SCREAM)
    z0 = d.rig.location.z
    for f, dz in ((1, 0.0), (fp + 2, 0.0), (fp + 3, -0.02), (fp + 6, 0.35), (n, 2.6)):
        d.rig.location.z = z0 + dz; d.rig.keyframe_insert("location", index=2, frame=f)
    tp = info["toilet"].matrix_world.translation
    base = tp + Vector((0, 0.02, 0.28))
    hips_z = {f: None for f in range(1, n + 1)}

    def top(f):
        if f < fp + 3:
            return None
        _update(f)
        return d.world("Hips") + Vector((0, 0, -0.1))
    tops = {f: top(f) for f in range(1, n + 1)}
    _update()
    jet("jet19", base, lambda f: tops[f], range(1, n + 1), radius=0.08)
    spray("spr19", base + Vector((0, 0, 0.15)), n, f0=fp + 3, count=18, speed=0.05, up=0.06)
    _update()
    hp = d.world("Hips"); F = fwd_of(d)
    c0 = hp + F * 1.25 + Vector((0.18, 0, 0.42))
    cam = Cam(lens=26, loc=tuple(c0), target=tuple(hp + Vector((0, 0, 0.42))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c0 + Vector((0, 0.05, 0.08))), target=tuple(hp + Vector((0, 0, 0.62))))
    face_light(cam, energy=14, size=1.0)
    return n


@shot
def sh20():
    """through the roof. - outside: shingles burst off your roof and Dale shoots up out of the hole on a geyser,
    flailing, trousers round his ankles, high into the sky."""
    n = frames_of("sh20")
    nb.street(night=False, grass_density=2500)
    hole = Vector((2.2, 6.0, 7.2))                                   # on the front slope of your roof, above the bathroom
    blk = mat_flat("roofhole", (0.03, 0.025, 0.02), rough=1.0)
    hb = cylinder("roofhole", 0.6, 0.02, hole + Vector((0, -0.04, 0.02)), blk, rot=(-32, 0, 0), verts=12)
    r = random.Random(5)
    for v in hb.data.vertices:                                       # a jagged hole
        if abs(v.co.z) < 0.02:
            k = 1.0 + r.uniform(-0.3, 0.25); v.co.x *= k; v.co.y *= k
    sh = nb.shingle_mat()
    for k in range(16):                                              # shingles bursting off
        b = box(f"shingle{k}", (r.uniform(0.25, 0.45), r.uniform(0.15, 0.3), 0.03), hole, sh)
        a = r.uniform(0, 6.28); sp = r.uniform(0.05, 0.12)
        v = Vector((math.cos(a) * sp, math.sin(a) * sp * 0.6 - 0.04, r.uniform(0.18, 0.3)))
        for f in range(1, n + 1, 2):
            t = f - 1
            b.location = hole + v * t - Vector((0, 0, 0.006 * t * t)); b.keyframe_insert("location", frame=f)
            b.rotation_euler = (t * 0.3, t * 0.2, t * 0.1); b.keyframe_insert("rotation_euler", frame=f)
    d = dale((hole.x, hole.y - 0.05, hole.z - 1.0), rot_z=0, boxers=True)
    keys = []
    for k, f in enumerate(range(1, n + 1, 4)):
        keys.append((f, merge(STAND, FLAIL_A if k % 2 == 0 else FLAIL_B)))
    pose_seq(d, keys, n)
    face(d, 1, SCREAM)
    z = [(1, hole.z - 0.9), (5, hole.z + 0.6), (14, hole.z + 6.0), (n, hole.z + 10.5)]
    for f, zz in z:
        d.rig.location.z = zz; d.rig.keyframe_insert("location", index=2, frame=f)
    for f in range(1, n + 1, 3):
        d.rig.rotation_euler = (0, 0, math.radians(f * 18)); d.rig.keyframe_insert("rotation_euler", frame=f)
    tops = {}
    for f in range(1, n + 1):
        _update(f); tops[f] = d.world("LeftFoot") + Vector((0, 0, -0.1))
    _update()
    jet("jet20", hole, lambda f: tops[f], range(1, n + 1), radius=0.32)
    spray("spr20", hole + Vector((0, 0, 0.3)), n, count=22, speed=0.12, up=0.2, size=0.06)
    c0 = Vector((hole.x - 0.8, -3.2, 1.6))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(hole + Vector((0, 0, 1.5))))
    cam.key(1, target=tuple(hole + Vector((0, 0, 1.0))))
    cam.key(16, target=tuple(hole + Vector((0, 0, 5.5))))
    cam.key(n, target=tuple(hole + Vector((0, 0, 9.0))), loc=tuple(c0 + Vector((0, 0.5, 0.2))))
    return n


@shot
def sh21():
    """He lands right back on the toilet. - inside, under the hole in the ceiling, sky beyond: Dale drops through it
    and lands bang on the seat, water raining down after him, stars circling his head."""
    n = frames_of("sh21")
    info = your_bathroom(bidet=True, hole=True)
    d = dale(boxers=True)
    on_toilet(d, info, over=merge(SIT, {"lowerneck": {"rx": 14}, "upperneck": {"rx": 10}}))
    lap_hands(d)
    fl = 12
    z0 = d.rig.location.z
    for f, dz in ((1, 2.6), (fl - 1, 0.25), (fl, -0.04), (fl + 3, 0.05), (fl + 6, 0.0)):
        d.rig.location.z = z0 + dz; d.rig.keyframe_insert("location", index=2, frame=f)
    face(d, 1, SCREAM); face(d, fl, dict(SHOCK)); face(d, fl + 5, DAZED)
    _update(fl + 6)
    hd = d.world("Head")
    stars("star21", hd + Vector((0, 0, 0.3)), n, f0=fl + 2)
    tp = info["toilet"].matrix_world.translation
    for k in range(3):                                               # water dribbling from the hole
        dr = cylinder(f"drip21_{k}", 0.008, 1.0, (tp.x - 0.33 + 0.33 * k + (0.0 if k != 1 else 0.05), tp.y - 0.75 + 0.05 * k, bt.H), water_mat(), verts=8)
        for v in dr.data.vertices:
            v.co.z -= 0.5
        for f, sc in ((1, 0.01), (fl, 0.01), (fl + 4, 1.2), (n, 1.6)):
            dr.scale = (1, 1, sc); dr.keyframe_insert("scale", frame=f)
    spray("spr21", tp + Vector((0, -0.1, 0.5)), n, f0=fl, count=16, speed=0.04, up=0.03)
    c0 = Vector((tp.x + 0.4, tp.y - 2.0, 0.62)); c1 = c0 + Vector((0, 0.15, 0.02))
    cam = Cam(lens=20, loc=tuple(c0), target=(tp.x, tp.y - 0.35, 1.35))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=12, size=1.2)
    return n


def stars(name, center, n, f0=1, count=4, radius=0.17):
    """Cartoon stars circling a dazed head."""
    m = mat_flat(f"{name}_m", (1.0, 0.75, 0.05), emit=(1.0, 0.7, 0.05), emit_strength=3.5)
    for k in range(count):
        bm = bmesh.new()
        pts = [bm.verts.new(((0.07 if i % 2 == 0 else 0.03) * math.cos(math.pi / 2 + i * math.pi / 5),
                             0, (0.07 if i % 2 == 0 else 0.03) * math.sin(math.pi / 2 + i * math.pi / 5))) for i in range(10)]
        f_ = bm.faces.new(pts)
        bmesh.ops.solidify(bm, geom=[f_], thickness=0.008)
        me = bpy.data.meshes.new(f"{name}{k}"); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(f"{name}{k}", me); lib.scene().collection.objects.link(o); me.materials.append(m)
        for f in range(1, n + 1):
            a = 2 * math.pi * (k / count + (f - f0) / 20.0)
            o.location = Vector(center) + Vector((radius * math.cos(a), radius * 0.6 * math.sin(a), 0.02 * math.sin(a * 2)))
            o.scale = (0.01,) * 3 if f < f0 else (1, 1, 1)
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)


def wet(ch):
    """Soaked: the clothes darker and glossier, the skin shinier."""
    for o in ch.meshes:
        for m in o.data.materials:
            if not m or not m.use_nodes:
                continue
            b = next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
            if b is None:
                continue
            if ".body" in o.name:
                b.inputs["Roughness"].default_value = 0.22
                continue
            nm = o.name.lower()
            if any(k in nm for k in ("casualsuit", "boxers", "pants_down")):
                inp = b.inputs["Base Color"]
                if inp.links:
                    mul = m.node_tree.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
                    mul.inputs["Factor"].default_value = 1.0; mul.inputs[7].default_value = (0.55, 0.55, 0.58, 1)
                    m.node_tree.links.new(inp.links[0].from_socket, mul.inputs[6]); m.node_tree.links.new(mul.outputs[2], inp)
                else:
                    c = inp.default_value; inp.default_value = (c[0] * 0.6, c[1] * 0.6, c[2] * 0.6, 1)
                b.inputs["Roughness"].default_value = 0.3


@shot
def sh22():
    """DONE! - soaked to the skin under the hole in the ceiling, dripping, Dale raises the soggy roll and yells."""
    n = frames_of("sh22")
    info = your_bathroom(bidet=True, hole=True)
    d = dale(boxers=True)
    on_toilet(d, info, over=merge(SIT, {"lowerneck": {"rx": 8}, "upperneck": {"rx": 6}, "lowerback": {"rx": -5}}))
    wet(d)
    shout_pose(d, n)
    face(d, 1, SHOUT); face(d, n, dict(SHOUT, jawOpen=1.0))
    _update()
    hd = d.world("Head"); hp = d.world("Hips"); F = fwd_of(d)
    spray("drip22", hd + Vector((0, 0, 0.05)), n, count=10, speed=0.015, up=0.0, size=0.008)
    tp = info["toilet"].matrix_world.translation
    for k in range(2):
        dr = cylinder(f"drip22_{k}", 0.007, 1.2, (tp.x - 0.18 + 0.32 * k, tp.y - 0.5, bt.H - 0.6), water_mat(), verts=8)
    c0 = hp + F * 1.05 + Vector((0.15, 0, 0.75)); c1 = hp + F * 0.85 + Vector((0.12, 0, 0.76))
    cam = Cam(lens=26, loc=tuple(c0), target=tuple(hp + Vector((0, 0, 0.7))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=14, size=1.0)
    return n


# ---------------------------------------------------------------------------- the new city
def apt_skyline():
    city.skyline(origin=(0, 150, -70), width=320, rows=3, seed=11, dusk=False, scale=1.2)


@shot
def sh23():
    """You move to another city. - your new apartment, high up: moving boxes everywhere, the skyline filling the big
    window; you stretch both arms up, free at last."""
    n = frames_of("sh23")
    living.living_room("apt", decals_dir=D24, skyline=apt_skyline)
    nb.sky(night=False)
    y = you((0.15, living.BACK - 1.35, 0), rot_z=-15)
    pose(y, STAND)
    _update()
    F = fwd_of(y); Ry = right_of(y)
    for side, sg in (("Left", -1), ("Right", 1)):
        sh_ = y.world(f"{side}Arm")
        t = empty(f"stretch23{side}", sh_)
        low = sh_ + Vector((0, 0, -0.42)) + F * 0.05
        up = sh_ + Ry * (0.12 * sg) + Vector((0, 0, 0.42)) + F * 0.06
        key_obj(t, 1, low); key_obj(t, 6, low); key_obj(t, 18, up); key_obj(t, n, up + Vector((0, 0, 0.03)))
        grip(y, side, low, parent=t, reach=0.0)
        fingers(y, side, [(1, 20, 10), (18, 70, 40)])
    face(y, 1, SMILE); face(y, 14, RELIEF); face(y, n, dict(RELIEF, mouthSmileLeft=0.85, mouthSmileRight=0.85))
    _update()
    hd = y.world("Head")
    c0 = Vector((0.55, living.BACK - 4.0, 1.25)); c1 = c0 + Vector((-0.05, 0.3, 0.0))
    cam = Cam(lens=24, loc=tuple(c0), target=(0.1, living.BACK - 1.0, 1.25))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=10, size=1.2)
    return n


SHUFFLE_L = {"lfemur": {"rx": -16, "ry": -6, "rz": -6}, "rfemur": {"rx": 2, "ry": 6, "rz": 6}, "ltibia": {"rx": 26}, "rtibia": {"rx": 6},
             "root": {"rz": 5, "rx": 6}, "lowerneck": {"rx": 12}, "upperneck": {"rx": 10}}
SHUFFLE_R = {"lfemur": {"rx": 2, "ry": -6, "rz": -6}, "rfemur": {"rx": -16, "ry": 6, "rz": 6}, "ltibia": {"rx": 6}, "rtibia": {"rx": 26},
             "root": {"rz": -5, "rx": 6}, "lowerneck": {"rx": 12}, "upperneck": {"rx": 10}}


@shot
def sh24():
    """He follows you, pants at his ankles. - golden hour on the highway: Dale shuffles toward us down the shoulder,
    trousers round his ankles, holding the roll up high like an Olympic torch, jaw set; the NEW CITY sign behind."""
    n = frames_of("sh24")
    city.highway(sign_img=os.path.join(D24, "sign_city.png"), skyline_on=False)
    y0 = 22.0
    d = dale((4.4, y0, 0), rot_z=0, boxers=True)
    keys = []
    step = 6
    for k, f in enumerate(range(1, n + 1, step)):
        keys.append((f, SHUFFLE_L if k % 2 == 0 else SHUFFLE_R))
    pose_seq(d, keys, n)
    for f in range(1, n + 1, 3):                                     # tiny steps, a little bob
        d.rig.location = (4.4, y0 - 0.022 * f, 0.012 * abs(math.sin(math.pi * f / step)))
        d.rig.keyframe_insert("location", frame=f)
    plant_feet(d, [1])
    _update()
    hd = d.world("Head"); F = fwd_of(d); Rt = right_of(d)
    tp_ = hd + Rt * 0.25 + Vector((0, 0, 0.42)) + F * 0.05
    torch = empty("torch24", tp_)
    glue(torch, d.rig)
    r = roll("roll24", tp_, axis="Z", tail=0.14)
    glue(r, torch)
    grip(d, "Right", tp_ + Vector((0, 0, -0.075)), parent=torch, reach=0.0)
    fingers(d, "Right", [(1, 65, 40)])
    lap = d.world("Hips") - Rt * 0.24 + Vector((0, 0, -0.05))
    lt = empty("swing24", lap); glue(lt, d.rig)
    grip(d, "Left", lap, parent=lt, reach=0.0)
    face(d, 1, HERO); blink(d, [20, 44])
    _update()
    c0 = Vector((3.6, y0 - 6.5, 0.55))
    cam = Cam(lens=55, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.6))))
    cam.key(1, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.62))))
    cam.key(n, loc=tuple(c0 + Vector((0, -0.9, 0))), target=tuple(hd + Vector((0, -1.25, -0.62))))
    face_light(cam, energy=140, size=1.5, color=(1.0, 0.82, 0.62))
    area("fill24", (4.4 - 1.5, y0 - 4.0, 2.2), (4.4, y0, 1.2), energy=900, size=3.0, color=(1.0, 0.75, 0.55))
    return n


@shot
def sh25():
    """Wipe it, or I sit on your toothbrush. - your new bathroom: Dale shows you your toothbrush... then lowers it
    behind him, sinking a little, eyebrows going. You freeze in the doorway."""
    n = frames_of("sh25")
    info = apt_bathroom()
    sx, sy = bt.W / 2 - 0.27, 0.15
    d = dale((0.55, -0.05, 0), rot_z=12, boxers=True)
    ts = at("sh25", 43.44)                                           # "or I sit"
    HALF = merge(STAND, {"root": {"rx": 14}, "lfemur": {"rx": -36, "rz": -8}, "rfemur": {"rx": -36, "rz": 8},
                         "ltibia": {"rx": 40}, "rtibia": {"rx": 40}})
    pose_seq(d, [(1, STAND), (ts, STAND), (ts + 12, HALF), (n, HALF)], n)
    plant_feet(d, [1, ts, ts + 6, ts + 12, n])
    _update()
    F = fwd_of(d); Rt = right_of(d); hd = d.world("Head")
    tb = bt.toothbrush("brush25", (0.1, 0.4, 1.0)); tb.scale = (1.5, 1.5, 1.5)
    show = hd + Rt * 0.2 + F * 0.22 + Vector((0, 0, -0.12))
    key_obj(tb, 1, show + Vector((0, 0, -0.3)), (0, 0, 0)); key_obj(tb, 7, show, (0, 0, 0)); key_obj(tb, ts, show + Vector((0, 0, 0.02)), (0, 0, 12))
    _update(ts + 12)
    behind = d.world("Hips") + Rt * 0.3 + F * 0.02 + Vector((0, 0, -0.2))
    key_obj(tb, ts + 12, behind, (0, -10, 0)); key_obj(tb, n, behind + Vector((0, 0, 0.02)), (0, -10, 0))
    grip(d, "Right", show + Vector((0, 0, 0.06)), parent=tb, reach=0.07)
    fingers(d, "Right", [(1, 70, 40)])
    lap_hands(d, sides=())
    face(d, 1, SMILE); face(d, ts, DEVIL)
    for k, f in enumerate(range(ts + 8, n, 6)):
        d.expr(f, {"browOuterUpLeft": 1.0 if k % 2 == 0 else 0.3, "browOuterUpRight": 1.0 if k % 2 == 0 else 0.3,
                   "browInnerUp": 0.8 if k % 2 == 0 else 0.1})
    y = you((0.62, -bt.D / 2 - 0.3, 0), rot_z=180)
    idle(y, n)
    face(y, 1, STERN); face(y, ts + 4, dict(SHOCK, jawOpen=0.0)); face(y, ts + 14, WIDE)
    _update()
    hd_y = y.world("Head")
    c0 = hd_y + Vector((0.3, -0.5, 0.0)); c1 = hd_y + Vector((0.3, -0.38, -0.01))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(hd + Vector((0.0, 0, -0.35))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    look_keys(d, cam_eye(cam), [(1, 0.85)])
    face_light(cam, energy=12, size=1.2)
    return n


@shot
def sh26():
    """So you wipe it. - in the new bathroom, the wipe again; behind the goggles you're crying."""
    n = frames_of("sh26")
    info = apt_bathroom()
    d, y = wipe_scene(info, n, "26", cry=True)
    _update()
    hd = y.world("Head"); F = fwd_of(y); hp = d.world("Hips")
    c0 = hd + Vector((-0.35, -1.25, -0.12)); c1 = hd + Vector((-0.3, -1.05, -0.12))
    cam = Cam(lens=28, loc=tuple(c0), target=tuple((hd + hp) / 2 + Vector((0.08, 0, 0.12))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=12, size=1.2)
    return n


def freeze_and_look(d, y, n, f0, side_dir):
    """Both stop dead and turn their heads toward a point off to the side (the second toilet)."""
    _update()
    p = d.world("Head") + side_dir * 1.4 + Vector((0, 0, -0.12))
    lk = empty("lookside", p)
    look_keys(d, lk, [(1, 0.0), (f0, 0.0), (f0 + 5, 0.85)])
    look_keys(y, lk, [(1, 0.0), (f0 + 2, 0.0), (f0 + 8, 0.75)])


@shot
def sh27():
    """DONE! - from off to the side. Mid-wipe, you and Dale freeze and turn your heads - it wasn't Dale."""
    n = frames_of("sh27")
    info = apt_bathroom()
    d, y = wipe_scene(info, n, "27", cry=False, stink_on=True, phone=False,
                      dale_seq=[(1, LEAN), (3, LEAN), (8, merge(SIT, {"lowerback": {"rx": -6}})), (n, merge(SIT, {"lowerback": {"rx": -6}}))])
    _update(8)
    hp8 = d.world("Hips"); R8 = right_of(d)
    for side, sg in (("Left", -1), ("Right", 1)):
        k8 = d.world(f"{side}Leg", frame=8)
        grip(d, side, k8 + R8 * (0.07 * sg) + Vector((0, 0, 0.1)), reach=0.0)
        fingers(d, side, [(1, 25, 10)])
    _update()
    freeze_and_look(d, y, n, 3, Vector((1, 0, 0)))
    face(d, 1, dict(BLISS)); face(d, 4, dict(WIDE)); face(y, 1, GAG); face(y, 5, dict(WIDE, eyeWideLeft=1.0, eyeWideRight=1.0))
    _update()
    hd = y.world("Head"); hp = d.world("Hips")
    mid = (hd + d.world("Head")) / 2
    c0 = mid + Vector((-0.3, -1.45, -0.1)); c1 = mid + Vector((-0.26, -1.3, -0.1))
    cam = Cam(lens=28, loc=tuple(c0), target=tuple(mid + Vector((0.05, 0, -0.12))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=12, size=1.2)
    return n


@shot
def sh28():
    """That's not Dale. - Dale looks up at you and slowly shakes his head - not me - and points off to the side; your
    eyes go wide."""
    n = frames_of("sh28")
    info = apt_bathroom()
    seq = [(1, LEAN)]
    for k, f in enumerate(range(4, n - 3, 6)):
        seq.append((f, merge(LEAN, {"lowerneck": {"rx": 2, "ry": 20 if k % 2 == 0 else -20}, "upperneck": {"rx": 4, "ry": 14 if k % 2 == 0 else -14}})))
    seq.append((n, LEAN))
    d, y = wipe_scene(info, n, "28", phone=False, stink_on=False, dale_seq=seq)
    _update()
    Rt = right_of(d); F = fwd_of(d)
    sh_ = d.world("LeftArm")
    pt = empty("point28", sh_ + F * 0.15 + Vector((0, 0, -0.25)))
    key_obj(pt, 1, sh_ + F * 0.15 + Vector((0, 0, -0.25))); key_obj(pt, 8, sh_ - Rt * 0.5 + F * 0.15 + Vector((0, 0, 0.02)))
    grip(d, "Left", pt.location, parent=pt, reach=0.0)
    fingers(d, "Left", [(1, 10, 5)])
    face(d, 1, dict(WIDE, mouthPressLeft=0.6, mouthPressRight=0.6))
    face(y, 1, dict(WIDE, eyeWideLeft=1.0, eyeWideRight=1.0)); face(y, 16, dict(SHOCK, jawOpen=0.3))
    hd = y.world("Head")
    mid = (hd + d.world("Head")) / 2
    c0 = mid + Vector((-0.15, -1.1, -0.05)); c1 = mid + Vector((-0.12, -0.95, -0.05))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(mid + Vector((0.02, 0, -0.1))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    look_keys(d, cam_eye(cam), [(1, 0.7)])
    lk = empty("lookside28", d.world("Head") + Vector((1.4, 0, -0.12)))
    look_keys(y, lk, [(1, 0.0), (6, 0.0), (14, 0.75)])
    face_light(cam, energy=12, size=1.2)
    return n


@shot
def sh29():
    """That's Larry. - the camera whips right: a second toilet beside Dale's, and on it Larry, trousers round his
    ankles, waving his own roll, beaming. Hearts."""
    n = frames_of("sh29")
    info = apt_bathroom(second=True)
    d, y = wipe_scene(info, n, "29", phone=False, stink_on=False)
    freeze_and_look(d, y, n, 1, Vector((1, 0, 0)))
    face(d, 1, dict(WIDE)); face(y, 1, dict(WIDE, eyeWideLeft=1.0, eyeWideRight=1.0))
    l = larry(boxers=True)                                          # (his polo rides up on the seat)
    on_toilet(l, info, key="toilet2")
    _update()
    hl = l.world("Head"); Rl = right_of(l); Fl = fwd_of(l)
    hi = hl - Rl * 0.3 + Vector((0, 0, 0.3)) + Fl * 0.1
    r = roll("roll29", hi, axis="Z", tail=0.12)
    for k, f in enumerate(range(1, n + 1, 5)):
        key_obj(r, f, hi + Rl * (0.05 if k % 2 else -0.05), (0, 18 if k % 2 else -18, 0))
    grip(l, "Left", hi + Vector((0, 0, -0.075)), parent=r, reach=0.0)
    fingers(l, "Left", [(1, 62, 38)])
    kr = l.world("RightLeg")
    grip(l, "Right", kr + Rl * 0.17 + Vector((0, 0, 0.07)), reach=0.0)
    fingers(l, "Right", [(1, 25, 10)])
    face(l, 1, BEAM); blink(l, [30])
    _update()
    t2 = info["toilet2"].matrix_world.translation
    mid = (y.world("Head") + d.world("Head")) / 2
    c0 = mid + Vector((-0.15, -1.1, -0.05))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(mid + Vector((0.02, 0, -0.1))))
    fw = 9
    cam.key(1, loc=tuple(c0), target=tuple(mid + Vector((0.02, 0, -0.1))))
    cam.key(3, loc=tuple(c0), target=tuple(mid + Vector((0.02, 0, -0.1))))
    c1 = Vector((t2.x - 0.48, t2.y - 1.5, 1.08))
    cam.key(fw, loc=tuple(c1), target=tuple(hl + Vector((-0.05, 0, -0.18))))
    cam.key(n, loc=tuple(c1 + Vector((0, 0.18, 0))), target=tuple(hl + Vector((-0.05, 0, -0.18))))
    look_keys(l, cam_eye(cam), [(1, 0.0)])
    ep23.love(cam, l, n, f0=fw + 2, count=6, size=0.07)
    face_light(cam, energy=12, size=1.2)
    return n
