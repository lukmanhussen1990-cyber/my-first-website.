"""Shot definitions for Episode 23 "Spooned": all you want is to sleep, but every night Larry and Dale climb into your
bed and spoon you. You lock the door - they come in through the window; you nail the window shut - they come up
through the floor; you buy a tiny single bed - they sleep on top of you; you check into a hotel - room service is
Larry and Dale in bathrobes; you sleep in your car - they're already in the back seat. You stop sleeping for three
days. On the fourth night they don't come: finally, you sleep like a baby... and wake up in THEIR bed, spooning them.
The first episode in the new look (the user's reference video): the reference-style main guy (you_ref / you_ref_pj)
and the new Dale (dale_ref, Dale's own skin) from world/cast.py, Larry as before, and the new world - world/rooms.py
(bedrooms: yours, a hotel room, theirs) and world/neighborhood.py (the street). Same pipeline as episodes 1-22
(imports the newest episode, 22 -> 21 -> ...). People lying in bed: a static pose tipped over as a whole
(on the back, on the side, face down), rested on the mattress (lowest point) or on each other (height fields),
arms placed with IK, and a duvet draped over everyone with a height field (episode 4's blanket, for several people)."""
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
import rooms, cast  # noqa: E402


def _load(modname, folder):
    spec = importlib.util.spec_from_file_location(modname, os.path.join(_HERE, "..", folder, "shots.py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[modname] = m
    spec.loader.exec_module(m)
    return m


ep22 = _load("ep22shots", "ep22")         # newest episode (its chain: 21, 20, 19, ... 1)
ep21, ep20, ep19, ep18, ep17, ep16, ep15, ep14 = (ep22.ep21, ep22.ep20, ep22.ep19, ep22.ep18, ep22.ep17, ep22.ep16,
                                                  ep22.ep15, ep22.ep14)
ep13, ep12, ep11, ep9, ep7, ep6, ep4, ep2, ep1 = (ep22.ep13, ep22.ep12, ep22.ep11, ep22.ep9, ep22.ep7, ep22.ep6,
                                                   ep22.ep4, ep22.ep2, ep22.ep1)
from ep2shots import (SMILE, SMUG, CREEPY, CREEPY_ENJOY, UNEASY, DETERMINED, SHOCK, DEADPAN, SERENE, TADA, face,
                      blink, look_at, hand_ik, src, pose, settle, on_bone)  # noqa: E402
STERN, RAGE, SLEEP = ep1.STERN, ep1.RAGE, ep1.SLEEP
GRIN, SAD, SCREAM, GROSSED = ep6.GRIN, ep7.SAD, ep9.SCREAM, ep12.GROSSED
closeup = ep9.closeup


def face_light(cam, energy=60, size=0.8, offset=(0.35, 0.35, 0.0), color=(0.85, 0.9, 1.0)):
    """Episode 9's soft key riding with the camera, without shadows: its big soft shadows on the walls were the grain
    in the draft renders, and a fill this close to the lens has nothing useful to shade."""
    o = ep9.face_light(cam, energy=energy, size=size, offset=offset, color=color)
    o.data.use_shadow = False
    return o
look_keys = ep12.look_keys
glue, hold, head = ep13.glue, ep13.hold, ep13.head
idle = ep15.idle
BEAM, WINK, WIDE, SNUG = ep17.BEAM, ep17.WINK, ep17.WIDE, ep17.SNUG
LOVE = ep18.LOVE
reik, hide, hearts, over = ep18.reik, ep18.hide, ep18.hearts, ep18.over
vis = ep14.vis
fwd, left_of, front_cam, darken = ep21.fwd, ep21.left_of, ep21.front_cam, ep21.darken
ANNOYED, STRAIN = ep14.ANNOYED, ep22.STRAIN
D23 = os.path.join(lib.SCRATCH, "ep23", "decals")

SHOTS = {}


def shot(fn):
    """Register a shot. The shot keys its animation to its frozen design length (frames_of below) and returns it;
    the registered runner returns the length to render instead (cuts.render_len)."""
    def run():
        fn()
        return cuts.render_len(fn.__name__)
    run.__name__, run.__doc__ = fn.__name__, fn.__doc__
    SHOTS[fn.__name__] = run
    return run


def frames_of(name):
    """The design length the shot's animation is keyed to (see cuts.py)."""
    return cuts.DESIGN[name]


# ============================================================================ faces
SLEEPY = {"eyeBlinkLeft": 0.62, "eyeBlinkRight": 0.62, "browInnerUp": 0.25, "mouthPressLeft": 0.2, "mouthPressRight": 0.2}
DEAD_INSIDE = dict(DEADPAN, eyeWideLeft=0.25, eyeWideRight=0.25, mouthFrownLeft=0.45, mouthFrownRight=0.45)
BLISS = {"eyeBlinkLeft": 1.0, "eyeBlinkRight": 1.0, "mouthSmileLeft": 0.8, "mouthSmileRight": 0.8,
         "cheekSquintLeft": 0.5, "cheekSquintRight": 0.5, "browInnerUp": 0.2}
CRUSHED = dict(STRAIN, jawOpen=0.3, eyeSquintLeft=1.0, eyeSquintRight=1.0)
WIRED = {"eyeWideLeft": 1.0, "eyeWideRight": 1.0, "browOuterUpLeft": 0.5, "browOuterUpRight": 0.5,
         "mouthStretchLeft": 0.35, "mouthStretchRight": 0.35, "mouthSmileLeft": 0.15, "mouthSmileRight": 0.15}
RELIEF = {"eyeBlinkLeft": 1.0, "eyeBlinkRight": 1.0, "mouthSmileLeft": 0.55, "mouthSmileRight": 0.55,
          "browInnerUp": 0.45}


# ============================================================================ cast
def you(loc=(0, 0, 0), rot_z=0.0, pj=True):
    return (cast.you_pj if pj else cast.you)(loc, rot_z=rot_z)


def dale(loc=(0, 0, 0), rot_z=0.0):
    return cast.dale(loc, rot_z=rot_z)


def larry(loc=(0, 0, 0), rot_z=0.0):
    return ep14.larry_char(loc, rot_z=rot_z, sd=cast.SD, dress=False)


# ============================================================================ lying down
LEVEL = {"lowerneck": {"rx": 18}, "upperneck": {"rx": 16}}       # the base frame tips the head back 34 degrees
BACK = (-90, 0, 0)          # rig tipped over: on the back, head toward +Y
SIDE_PX = (-90, 90, 0)      # on the left side, facing +X
SIDE_NX = (-90, -90, 0)     # on the right side, facing -X
PRONE = (-90, 180, 0)       # face down, head toward +Y
TURN_R = {"lowerneck": {"rx": 18, "ry": -35}, "upperneck": {"rx": 16, "ry": -35}}   # head turned to the right
CURL = {"lfemur": {"rx": -48}, "rfemur": {"rx": -58}, "ltibia": {"rx": 62}, "rtibia": {"rx": 74},
        "lowerback": {"rx": 8}}                                  # a sleeper's side curl (thighs forward, knees bent)
CURL_R = {"lfemur": {"rx": -58}, "rfemur": {"rx": -48}, "ltibia": {"rx": 74}, "rtibia": {"rx": 62},
          "lowerback": {"rx": 8}}                                # the same with the left leg on top
FLAT = {"lfemur": {"rx": -4}, "rfemur": {"rx": -4}, "ltibia": {"rx": 6}, "rtibia": {"rx": 6}}
LONG = {"lfemur": {"rx": -16}, "rfemur": {"rx": -24}, "ltibia": {"rx": 22}, "rtibia": {"rx": 30}}   # on the side, legs long


def _update(f=1):
    bpy.context.scene.frame_set(f)
    bpy.context.view_layer.update()


def _verts(chars, f=1):
    """World positions of every evaluated mesh vertex of the characters (posed, deformed, subdivided)."""
    _update(f)
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for ch in chars:
        for o in ch.meshes:
            if o.hide_render:
                continue
            oe = o.evaluated_get(dg); me = oe.to_mesh()
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
            M = np.array(oe.matrix_world); oe.to_mesh_clear()
            out.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    return np.concatenate(out) if out else np.zeros((0, 3))


def lie(ch, rot, over=None, name=None):
    """A static pose (episode 2's pose(): the standing base frame with joints replaced; the head levelled) with the
    whole rig tipped over by rot (degrees, XYZ order): BACK, SIDE_PX, SIDE_NX or PRONE."""
    ov = dict(LEVEL)
    ov.update(over or {})
    pose(ch, ov, name=name)
    ch.rig.rotation_mode = "XYZ"
    ch.rig.rotation_euler = [math.radians(a) for a in rot]
    return ch


def place(ch, head_xy, z_rest, sink=0.015):
    """Slide the tipped-over rig so the head is over head_xy and the lowest point of the body rests at z_rest."""
    _update()
    h = ch.world("Head")
    ch.rig.location.x += head_xy[0] - h.x
    ch.rig.location.y += head_xy[1] - h.y
    zmin = _verts([ch])[:, 2].min()
    ch.rig.location.z += z_rest - sink - zmin
    _update()
    return ch


def rest_on(ch, under, res=0.025, sink=0.02, y_range=None):
    """Lower ch (already over them in x/y) straight down onto the characters under it: height fields of their top
    surfaces and of its underside, lifted by the largest overlap so it touches at the highest point. y_range limits
    the contact to a band (e.g. the torso: toes pointing up would otherwise hold the whole body off)."""
    top = _verts(under); bot = _verts([ch])
    if y_range:
        top = top[(top[:, 1] > y_range[0]) & (top[:, 1] < y_range[1])]
        bot = bot[(bot[:, 1] > y_range[0]) & (bot[:, 1] < y_range[1])]
    lo = np.minimum(top[:, :2].min(0), bot[:, :2].min(0)); hi = np.maximum(top[:, :2].max(0), bot[:, :2].max(0))
    nx, ny = (((hi - lo) / res).astype(int) + 1)
    Ht = np.full((ny, nx), -1e9); Lb = np.full((ny, nx), 1e9)
    for V, A, fn in ((top, Ht, np.maximum), (bot, Lb, np.minimum)):
        ix = ((V[:, 0] - lo[0]) / res).astype(int); iy = ((V[:, 1] - lo[1]) / res).astype(int)
        fn.at(A, (iy, ix), V[:, 2])
    both = (Ht > -1e8) & (Lb < 1e8)
    lift = float((Ht - Lb)[both].max()) if both.any() else 0.0
    ch.rig.location.z += lift - sink
    _update()
    return lift


def duvet_over(chars, bed_c, top, y_top, width=1.6, length=2.05, color=(0.1, 0.28, 0.62), band=(0.1, 0.26),
               res=0.025, name="duvet"):
    """A duvet over everyone in the bed (episode 4's blanket_over, for several people): a height field of the bodies
    from the foot of the bed up to y_top, dilated and relaxed so it tents softly over them, hung over the mattress
    sides and foot. Blue with a white band (band = distances below its top edge), like the reference's duvet."""
    hw = width / 2
    xr = (bed_c.x - hw - 0.22, bed_c.x + hw + 0.22)
    yr = (bed_c.y - length / 2 - 0.22, y_top)
    nx = int(round((xr[1] - xr[0]) / res)) + 1; ny = int(round((yr[1] - yr[0]) / res)) + 1
    H = np.full((ny, nx), top)
    V = _verts(chars) if chars else np.zeros((0, 3))
    if len(V):
        ix = np.round((V[:, 0] - xr[0]) / res).astype(int); iy = np.round((V[:, 1] - yr[0]) / res).astype(int)
        ok = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny)
        np.maximum.at(H, (iy[ok], ix[ok]), V[ok, 2])

    def shift_max(A, k):
        P = np.pad(A, k, mode="edge"); out = A.copy()
        for dy in range(-k, k + 1):
            for dx in range(-k, k + 1):
                out = np.maximum(out, P[k + dy:k + dy + A.shape[0], k + dx:k + dx + A.shape[1]])
        return out

    def blur(A):
        P = np.pad(A, 1, mode="edge")
        return sum(P[1 + dy:1 + dy + A.shape[0], 1 + dx:1 + dx + A.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9.0

    floor_ = shift_max(H, 2) + 0.03
    Z = floor_.copy()
    for _ in range(30):
        Z = np.maximum(blur(Z), floor_)
    for _ in range(3):
        Z = blur(Z)
    Z = np.maximum(Z, floor_ - 0.005)
    xs = xr[0] + np.arange(nx) * res; ys = yr[0] + np.arange(ny) * res
    dx_out = np.clip(np.abs(xs - bed_c.x) - hw, 0, None)[None, :]
    dy_out = np.clip((bed_c.y - length / 2) - ys, 0, None)[:, None]
    Z = Z - 3.2 * (dx_out + dy_out)
    Z = np.maximum(Z, 0.33)                                          # hangs down the bed frame, not through the floor
    _DUVET.update(Z=Z, x0=xr[0], y0=yr[0], res=res)
    verts = [(float(xs[i]), float(ys[j]), float(Z[j, i])) for j in range(ny) for i in range(nx)]
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    bl = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(bl)
    bpy.ops.object.select_all(action="DESELECT"); bl.select_set(True); bpy.context.view_layer.objects.active = bl
    tex = bpy.data.textures.get("duvet_wr23") or bpy.data.textures.new("duvet_wr23", "CLOUDS")
    tex.noise_scale = 0.12
    dd = bl.modifiers.new("wr", "DISPLACE"); dd.texture = tex; dd.strength = 0.012; dd.texture_coords = "GLOBAL"
    bl.modifiers.new("t", "SOLIDIFY").thickness = 0.03
    sd = bl.modifiers.new("s", "SUBSURF"); sd.levels = 1; sd.render_levels = 1
    bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new(name + "_m"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.9
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    lo_ = nt.nodes.new("ShaderNodeMath"); lo_.operation = "GREATER_THAN"; lo_.inputs[1].default_value = y_top - band[1]
    hi_ = nt.nodes.new("ShaderNodeMath"); hi_.operation = "LESS_THAN"; hi_.inputs[1].default_value = y_top - band[0]
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs["A"].default_value = (*color, 1); mx.inputs["B"].default_value = (0.93, 0.93, 0.95, 1)
    nt.links.new(tc.outputs["Object"], sp.inputs[0])
    nt.links.new(sp.outputs["Y"], lo_.inputs[0]); nt.links.new(sp.outputs["Y"], hi_.inputs[0])
    nt.links.new(lo_.outputs[0], mul.inputs[0]); nt.links.new(hi_.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], mx.inputs["Factor"]); nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    bl.data.materials.append(m)
    return bl


_DUVET = {}


def duvet_z(x, y):
    """Height of the last draped duvet's top surface at (x, y) (bilinear)."""
    Z, res = _DUVET["Z"], _DUVET["res"]
    fx = min(max((x - _DUVET["x0"]) / res, 0), Z.shape[1] - 1.001); fy = min(max((y - _DUVET["y0"]) / res, 0), Z.shape[0] - 1.001)
    i, j = int(fx), int(fy); u, v = fx - i, fy - j
    return float(Z[j, i] * (1 - u) * (1 - v) + Z[j, i + 1] * u * (1 - v) + Z[j + 1, i] * (1 - u) * v + Z[j + 1, i + 1] * u * v)


def hide_flat_duvet(name="bed"):
    hide(f"{name}_duvet", f"{name}_band")


# ============================================================================ the spoon (the bed's three sleepers)
def lie_side(ch, x, y_head, top, facing=+1, curl=None, name=None):
    """On the side across the bed, facing +X (facing=+1, lying on the left side) or -X, head on the pillow."""
    lie(ch, SIDE_PX if facing > 0 else SIDE_NX, curl if curl is not None else (CURL if facing > 0 else CURL), name=name)
    place(ch, (x, y_head), top)
    return ch


PILLOW_NECK = {"lowerneck": {"rx": 30}, "upperneck": {"rx": 24}}   # on the back, head propped on the pillow


def lie_back(ch, x, y_head, top, legs=None, name=None):
    ov = dict(legs if legs is not None else FLAT)
    ov.update(PILLOW_NECK)
    lie(ch, BACK, ov, name=name)
    place(ch, (x, y_head), top)
    return ch


def arm_to(ch, side, p, name=None):
    return hold(ch, side, Vector(p), name=name or f"arm_{ch.name}_{side}")




def arm_ik(ch, side, p, keys=None, name=None, parent=None):
    """Hand IK onto a new target at p; keys = [(frame, influence)] fades the reach in (e.g. once someone lands)."""
    t = empty(name or f"ik_{ch.name}_{side}", Vector(p))
    if parent is not None:
        glue(t, parent)
    c = ch.ik(f"{side}ForeArm", t, chain=2)
    for f, v in (keys or []):
        c.influence = v; c.keyframe_insert("influence", frame=max(1, f))
    return t


def billboard(o, cam):
    c = o.constraints.new("COPY_ROTATION"); c.target = cam.cam
    return o


def pops(cam, img, center, n, count=6, size=0.1, seed=1, f0=1, life=26, spread=(0.28, 0.16), rise=0.012, emit=0.3,
         name="pop"):
    """Cards (hearts, Zzz) popping up round center, drifting up the picture and shrinking away; each card copies the
    camera's rotation, so it reads upright in overhead shots too (episode 18's floaters drift up in world Z)."""
    _update()
    M = cam.cam.matrix_world.to_3x3()
    right, up = M.col[0].normalized(), M.col[1].normalized()
    r = random.Random(seed)
    span = max(1, n - f0 - 4)
    for k in range(count):
        st = f0 + int(k * span / count)
        p0 = Vector(center) + right * r.uniform(-spread[0], spread[0]) + up * r.uniform(-0.04, spread[1])
        o = decal(f"{name}{k}", img, size, p0, rot=(0, 0, 0), emit=emit, alpha=True)
        billboard(o, cam)
        sc = r.uniform(0.8, 1.2)
        key_scale(o, 1, 0.0, interp="CONSTANT")
        if st > 2:
            key_scale(o, st - 1, 0.0, interp="CONSTANT")
        key_scale(o, st + 3, 1.2 * sc); key_scale(o, st + 6, sc)
        end = st + life
        key_scale(o, end - 5, sc); key_scale(o, end, 0.0)
        key_loc(o, st, p0); key_loc(o, end, p0 + up * rise * life + right * r.uniform(-0.04, 0.04))


HEART = os.path.join(ep18.D18, "heart_red.png")
ZZZ = os.path.join(D23, "zzz.png")


def love(cam, ch, n, f0=2, seed=1, count=5, size=0.07):
    hd = head(ch)
    pops(cam, HEART, hd + Vector((0, 0, 0.12)), n, count=count, size=size, seed=seed, f0=f0, rise=0.006,
         spread=(0.16, 0.08), name=f"hrt{ch.name}")


def snore(cam, ch, n, f0=2, seed=3, count=4, size=0.07):
    hd = head(ch)
    pops(cam, ZZZ, hd + Vector((0, 0, 0.14)), n, count=count, size=size, seed=seed, f0=f0, life=30, emit=0.5,
         name=f"zzz{ch.name}")


def twitch(ch, frames, side="Left", amt=0.55):
    """One eyelid jumping (no sleep for days)."""
    k = f"eyeBlink{side}"
    for f in frames:
        ch.expr(max(1, f - 1), {k: 0.0}); ch.expr(f, {k: amt}); ch.expr(f + 1, {k: 0.0})


def bounce(ch, f_land, drop=0.5, side=0.0, dz=0.035):
    """Flop into place: the rig falls in from above (and from the side) and lands at f_land with a little bounce."""
    p = ch.rig.location.copy()
    start = p + Vector((side, 0.0, drop))
    key_loc(ch.rig, 1, start, interp="CONSTANT")
    key_loc(ch.rig, max(2, f_land - 8), start)
    key_loc(ch.rig, f_land, p - Vector((0, 0, dz)))
    key_loc(ch.rig, f_land + 3, p + Vector((0, 0, dz * 0.6)))
    key_loc(ch.rig, f_land + 6, p)


def dim(name, k):
    o = bpy.data.objects.get(name)
    if o and o.type == "LIGHT":
        o.data.energy *= k


# ============================================================================ sets
BED_YH = 0.72                     # head on the pillow: this far from the bed centre toward the headboard


def your_room(night=True, lamp_on=True, **kw):
    """Your bedroom (world/rooms.py, "yours"): light blue-grey walls, the blue duvet, lamp, window, door."""
    return rooms.bedroom(night=night, lamp_on=lamp_on, style="yours", decals_dir=D23, **kw)


def you_in_bed(info, legs=None, x_off=0.0, duvet=True, chest=0.02, others=()):
    """You on your back under the duvet (pulled up to the chest). Returns you."""
    bc, top = info["bed"], info["mattress_top"]
    y = lie_back(you(), bc.x + x_off, bc.y + BED_YH, top, legs=legs)
    if duvet:
        hide_flat_duvet()
        duvet_over([y] + list(others), bc, top, y_top=y.world("Spine1").y + chest)
    return y


def spoon3(info, order, facing, gap=0.27, x0=None, chest=-0.12, duvet=True, color=(0.1, 0.28, 0.62), hug=(True, True, True)):
    """Three on their sides across the bed (order: back to front along +X), each facing +X or -X (facing list);
    every top arm goes over the person in front of it (the one it faces), bottom arms rest forward on the mattress.
    The duvet comes up to the waist so the arms show. Returns the characters in order."""
    bc, top = info["bed"], info["mattress_top"]
    xs = [bc.x + (i - 1) * gap for i in range(3)] if x0 is None else [x0 + i * gap for i in range(3)]
    yh = bc.y + BED_YH
    chars = []
    for i, (mk, fc) in enumerate(zip(order, facing)):
        ch = mk()
        lie(ch, SIDE_PX if fc > 0 else SIDE_NX, CURL)
        place(ch, (xs[i], yh + (0.03 if fc > 0 and i == 0 else 0.0)), top)
        chars.append(ch)
    for i, (ch, fc) in enumerate(zip(chars, facing)):
        nb_i = i + 1 if fc > 0 else i - 1                       # the one this person faces
        top_side, bot_side = ("Right", "Left") if fc > 0 else ("Left", "Right")
        sp = ch.world("Spine1")
        if 0 <= nb_i < 3 and hug[i]:
            o = chars[nb_i].world("Spine1")
            arm_ik(ch, top_side, o + Vector((fc * 0.15, -0.03, 0.07)))
        else:                                                    # nobody in front: the arm rests along the body
            arm_ik(ch, top_side, sp + Vector((fc * 0.14, -0.26, 0.09)))
        arm_ik(ch, bot_side, (sp.x + fc * 0.22, sp.y + 0.28, top + 0.07))
    if duvet:
        hide_flat_duvet()
        duvet_over(chars, bc, top, y_top=chars[1].world("Spine1").y + chest, color=color)
    return chars


# ============================================================================ props
def key_prop(name="key"):
    """A brass door key, shaft along +Y from the origin (in the lock), bow at the +Y end."""
    root = empty(name)
    brass = nb._mat("brass", lambda: mat_flat("nb_brass", (0.8, 0.62, 0.25), metal=1.0, rough=0.25))
    box(f"{name}_shaft", (0.008, 0.05, 0.008), (0, 0.025, 0), brass).parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=0.016, minor_radius=0.006, location=(0, 0.066, 0), rotation=(0, math.radians(90), 0))
    b = bpy.context.object; b.name = f"{name}_bow"; b.data.materials.append(brass); b.parent = root
    return root


def hammer(name="hammer"):
    """Claw hammer, origin at the grip; upright: handle along +Z, head on top, striking face toward +X."""
    root = empty(name)
    wood = nb._mat("hamwood", lambda: mat_flat("ham_wood", (0.55, 0.36, 0.18), rough=0.5))
    steel = nb._mat("hamsteel", lambda: mat_flat("ham_steel", (0.5, 0.52, 0.55), metal=1.0, rough=0.3))
    cylinder(f"{name}_handle", 0.014, 0.3, (0, 0, 0.11), wood, verts=10).parent = root
    box(f"{name}_head", (0.13, 0.03, 0.03), (0.0, 0, 0.26), steel, bevel=0.005).parent = root
    cylinder(f"{name}_face", 0.017, 0.02, (0.07, 0, 0.26), steel, rot=(0, 90, 0), verts=12).parent = root
    return root


def mug(name="mug", loc=(0, 0, 0)):
    root = empty(name, loc)
    cer = nb._mat("mugcer", lambda: mat_flat("mug_ceramic", (0.95, 0.95, 0.94), rough=0.25))
    cof = nb._mat("coffee", lambda: mat_flat("coffee", (0.12, 0.06, 0.03), rough=0.15))
    cylinder(f"{name}_body", 0.042, 0.1, (0, 0, 0.05), cer, verts=24).parent = root
    cylinder(f"{name}_coffee", 0.037, 0.004, (0, 0, 0.09), cof, verts=24).parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=0.026, minor_radius=0.007, location=(0.045, 0, 0.05), rotation=(math.radians(90), 0, 0))
    h = bpy.context.object; h.data.materials.append(cer); h.parent = root
    return root


def cups_everywhere(spots, seed=7):
    """Empty coffee cups on every surface (paper cups and mugs, some tipped over)."""
    r = random.Random(seed)
    paper = nb._mat("papercup", lambda: mat_flat("papercup", (0.95, 0.93, 0.88), rough=0.6))
    sleeve = nb._mat("cupsleeve", lambda: mat_flat("cupsleeve", (0.55, 0.36, 0.2), rough=0.8))
    lid = nb._mat("cuplid", lambda: mat_flat("cuplid", (0.1, 0.1, 0.1), rough=0.4))
    for k, (x, y, z) in enumerate(spots):
        if r.random() < 0.35:
            m = mug(f"cupm{k}", (x, y, z)); m.rotation_euler = (0, 0, r.uniform(0, 6.28))
            continue
        tip = r.random() < 0.25
        root = empty(f"cup{k}", (x, y, z + (0.04 if tip else 0)))
        root.rotation_euler = (math.radians(90) if tip else 0, 0, r.uniform(0, 6.28))
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.032, radius2=0.042, depth=0.13, location=(0, 0, 0.065))
        c = bpy.context.object; c.data.materials.append(paper); c.parent = root
        cylinder(f"cup{k}_sl", 0.04, 0.05, (0, 0, 0.07), sleeve, verts=20).parent = root
        cylinder(f"cup{k}_lid", 0.044, 0.012, (0, 0, 0.134), lid, verts=20).parent = root


def room_service_cart(name="cart", lifted=None):
    """Hotel room-service trolley with a white cloth, a silver cloche and a plate (cloche lifted between frames)."""
    root = empty(name)
    cloth = nb._mat("cartcloth", lambda: mat_flat("cart_cloth", (0.96, 0.96, 0.95), rough=0.8))
    steel = nb._mat("cartsteel", lambda: mat_flat("cart_steel", (0.85, 0.86, 0.88), metal=1.0, rough=0.18))
    dark = nb._mat("cartdark", lambda: mat_flat("cart_dark", (0.05, 0.05, 0.05), rough=0.5))
    box(f"{name}_top", (0.95, 0.6, 0.04), (0, 0, 0.82), cloth, bevel=0.01).parent = root
    for s in (-1, 1):
        box(f"{name}_drape{s}", (0.95, 0.01, 0.42), (0, s * 0.305, 0.61), cloth).parent = root
        box(f"{name}_drapeE{s}", (0.01, 0.6, 0.42), (s * 0.48, 0, 0.61), cloth).parent = root
        for t in (-1, 1):
            cylinder(f"{name}_leg{s}{t}", 0.012, 0.8, (s * 0.44, t * 0.27, 0.42), steel, verts=8).parent = root
            cylinder(f"{name}_wheel{s}{t}", 0.035, 0.025, (s * 0.44, t * 0.27, 0.035), dark, rot=(90, 0, 0), verts=12).parent = root
    cylinder(f"{name}_plate", 0.16, 0.015, (0, 0, 0.848), nb._mat("plate", lambda: mat_flat("plate23", (0.97, 0.97, 0.97), rough=0.2)), verts=32).parent = root
    hp = decal(f"{name}_pancake", HEART, 0.17, (0, 0, 0.857), rot=(0, 0, 0), alpha=True); hp.parent = root
    cl = empty(f"{name}_cloche", (0, 0, 0.85)); cl.parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.17, segments=32, ring_count=16, location=(0, 0, 0))
    dome = bpy.context.object; dome.name = f"{name}_dome"; dome.scale = (1, 1, 0.75)
    bm = bmesh.new(); bm.from_mesh(dome.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.001], context="VERTS"); bm.to_mesh(dome.data); bm.free()
    dome.data.materials.append(steel); bpy.ops.object.shade_smooth(); dome.parent = cl
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.022, location=(0, 0, 0.135))
    k = bpy.context.object; k.data.materials.append(steel); k.parent = cl
    if lifted:
        f0, f1 = lifted
        key_loc(cl, 1, (0, 0, 0.85)); key_loc(cl, f0, (0, 0, 0.85)); key_loc(cl, f1, (0.12, -0.05, 1.22))
        key_rot(cl, f0, (0, 0, 0)); key_rot(cl, f1, (-25, 0, 0))
    return root, cl


def bathrobe(ch, color=(0.96, 0.96, 0.95)):
    """Hotel bathrobe: every piece of clothing turned white terry, a tied belt and a thick shawl collar."""
    terry = nb._mat(f"terry{color}", lambda: mat_flat("terry", color, rough=1.0))
    for o in ch.meshes:
        if o is ch.body or not o.data.materials:
            continue
        nm = " ".join(m.name.lower() for m in o.data.materials if m)
        if any(k in nm for k in ("hair", "brow", "lash", "eye", "teeth", "tongue", "glasses", "shoe", "sneaker")):
            continue
        for i in range(len(o.data.materials)):
            o.data.materials[i] = terry
    bpy.ops.mesh.primitive_torus_add(major_radius=0.16, minor_radius=0.022, location=(0, 0, 0))
    belt = bpy.context.object; belt.name = f"{ch.name}_belt"; belt.scale = (1.0, 0.78, 1.0); belt.data.materials.append(terry)
    on_bone(ch, belt, "Hips", (0.0, 0.12, 0.02), rot=(-90, 0, 0))
    for s in (-1, 1):
        e = box(f"{ch.name}_beltend{s}", (0.05, 0.02, 0.22), (0, 0, 0), terry, bevel=0.008)
        on_bone(ch, e, "Hips", (s * 0.05, 0.02, 0.15), rot=(-90 + 8, 0, s * 12))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.1, minor_radius=0.035, location=(0, 0, 0))
    col = bpy.context.object; col.name = f"{ch.name}_collar"; col.scale = (1.0, 0.85, 1.0); col.data.materials.append(terry)
    on_bone(ch, col, "Spine1", (0.0, 0.2, 0.01), rot=(-80, 0, 0))
    return terry


# ============================================================================ SHOTS: every night
@shot
def sh01():
    """All you want is to sleep. - your bedroom at night, the lamp on: you in bed under the blue duvet, eyes drooping."""
    n = frames_of("sh01")
    closeup()
    info = your_room(pillow="long")
    y = you_in_bed(info)
    face(y, 1, SLEEPY); face(y, int(n * 0.5), SLEEPY); face(y, n - 4, SLEEP)
    blink(y, [int(n * 0.28)])
    bc, top = info["bed"], info["mattress_top"]
    hd = head(y)
    c0 = hd + Vector((0.55, -0.72, 0.5)); c1 = hd + Vector((0.45, -0.58, 0.42))
    cam = Cam(lens=26, loc=tuple(c0), target=(hd.x - 0.12, hd.y + 0.06, hd.z - 0.05))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=7, size=1.2, color=(1.0, 0.86, 0.72))
    return n


@shot
def sh02():
    """But every night, Larry and Dale climb into your bed. - from the foot of the bed: you lie there, eyes open;
    Larry flops in on one side, Dale on the other, and they snuggle right up against you."""
    n = frames_of("sh02")
    closeup()
    info = your_room(pillow="long")
    bc, top = info["bed"], info["mattress_top"]
    y = you_in_bed(info)
    sp = y.world("Spine1")
    zt = duvet_z(bc.x - 0.45, sp.y) - 0.01
    fl, fd = int(n * 0.47), int(n * 0.58)                         # land on "Larry" and on "Dale" in the voiceover
    l = lie_side(larry(), bc.x - 0.38, bc.y + BED_YH + 0.02, zt, facing=+1, curl=LONG)
    d = lie_side(dale(), bc.x + 0.39, bc.y + BED_YH + 0.05, zt, facing=-1, curl=LONG)
    bounce(l, fl, drop=0.75, side=-0.9); bounce(d, fd, drop=0.75, side=0.9)
    arm_ik(l, "Right", sp + Vector((0.06, 0.02, 0.17)), keys=[(fl + 3, 0.0), (fl + 10, 1.0)])
    arm_ik(d, "Left", sp + Vector((-0.04, 0.07, 0.19)), keys=[(fd + 3, 0.0), (fd + 10, 1.0)])
    face(y, 1, SLEEPY); face(y, fl - 2, WIDE); face(y, fd + 8, DEAD_INSIDE)
    face(l, 1, GRIN); face(l, fl + 6, BLISS); face(d, 1, GRIN); face(d, fd + 6, BLISS)
    look_keys(y, empty("look_l2", head(y) + Vector((-0.5, 0.1, 0.25))), [(1, 0.0), (fl - 2, 0.0), (fl + 2, 0.7),
                                                                          (fd - 2, 0.7), (fd + 3, 0.0)])
    cam = over(n, (bc.x, bc.y + 0.3, top), height=2.0, back=0.6, lens=24, drift=0.1)
    face_light(cam, energy=10, size=1.4, color=(1.0, 0.9, 0.8))
    return n


@shot
def sh03():
    """And spoon you. - straight down on the bed: Dale spooning you from behind, Larry face to face with you, both
    wrapped round you, blissed out, hearts popping; you, squashed in the middle, dead inside."""
    n = frames_of("sh03")
    closeup()
    info = your_room(pillow="long")
    bc, top = info["bed"], info["mattress_top"]
    d, y, l = spoon3(info, (dale, you, larry), (+1, +1, -1), hug=(True, False, True))
    for ch, dx in ((d, 0.015), (l, -0.015)):                      # a slow squeeze
        p = ch.rig.location.copy()
        key_loc(ch.rig, 1, p); key_loc(ch.rig, n, p + Vector((dx, 0, 0)))
    face(y, 1, DEAD_INSIDE); blink(y, [int(n * 0.55)])
    face(d, 1, BLISS); face(l, 1, BLISS)
    sp = y.world("Spine1")
    cam = over(n, (bc.x, sp.y + 0.36, top), height=1.75, back=0.34, lens=29)
    face_light(cam, energy=10, size=1.2, color=(1.0, 0.9, 0.8))
    love(cam, d, n, f0=3, seed=1); love(cam, l, n, f0=6, seed=2)
    return n


# ============================================================================ SHOTS: the door, the window, the floor
@shot
def sh04():
    """So you lock the door. - at your bedroom door: you turn the key, click, and shoot a smug look back."""
    n = frames_of("sh04")
    closeup()
    info = your_room(pillow="long")
    hinge = info["door"]
    ft = int(n * 0.38)
    _update()
    kp = hinge.matrix_world @ Vector((-rooms.DOOR_W + 0.1, 0.03, 0.9))
    k = key_prop(); k.location = kp
    k.rotation_mode = "XYZ"
    key_rot(k, 1, (0, 0, 0)); key_rot(k, ft, (0, 0, 0)); key_rot(k, ft + 5, (0, 90, 0))
    y = you((kp.x + 0.1, kp.y + 0.42, 0), rot_z=0, pj=True)
    idle(y, n)
    t = empty("keyhand", kp + Vector((0.0, 0.07, -0.01))); t.parent = k; t.location = (0.0, 0.07, -0.01)
    hand_ik(y, "Right", t)
    face(y, 1, DETERMINED); face(y, ft + 7, SMUG)
    c0, c1 = Vector((-0.55, -1.72, 1.55)), Vector((-0.66, -1.8, 1.53))
    lk = empty("look_cam4", c0 + Vector((0, 0.1, 0)))
    look_keys(y, lk, [(1, 0.0), (ft + 6, 0.0), (ft + 13, 0.85)])
    cam = Cam(lens=26, loc=tuple(c0), target=(kp.x + 0.05, kp.y + 0.2, 1.15))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=16, size=1.0, color=(1.0, 0.86, 0.7))
    return n


@shot
def sh05():
    """They come in through the window. - from your pillow: the window slides up and Larry squeezes in head first,
    grinning, Dale's face pressed to the glass behind him."""
    n = frames_of("sh05")
    closeup()
    fw0, fw1 = int(n * 0.1), int(n * 0.32)
    info = your_room(pillow="long", window_open=(fw0, fw1))
    y = you_in_bed(info)
    y0, y1, z0, z1 = rooms.WIN
    cy = (y0 + y1) / 2
    wx = rooms.W / 2
    l = larry((wx + 0.95, cy - 0.05, 0), rot_z=-90)
    pose(l, {"root": {"rx": 52}, "lfemur": {"rx": -52}, "rfemur": {"rx": -52},      # bent at the waist, legs straight
             "lowerneck": {"rx": -10}, "upperneck": {"rx": -12}})
    p = l.rig.location.copy()
    key_loc(l.rig, 1, p); key_loc(l.rig, fw1 - 2, p); key_loc(l.rig, n - 4, p + Vector((-0.62, 0, 0)))
    for side, dy in (("Left", -0.28), ("Right", 0.28)):              # facing -X: his left hand is at -Y
        arm_ik(l, side, (wx - 0.02, cy + dy, z0 + 0.03), keys=[(fw1 + 2, 0.0), (fw1 + 10, 1.0)])
    d = dale((wx + 0.75, cy + 0.32, 0), rot_z=-90)
    idle(d, n)
    face(l, 1, CREEPY); face(d, 1, GRIN)
    face(y, 1, SLEEPY); face(y, fw0 + 4, WIDE); face(y, fw1 + 8, SHOCK)
    look_keys(y, empty("look_win5", (wx, cy, 1.2)), [(1, 0.0), (fw0 + 2, 0.0), (fw0 + 8, 0.8)])
    area("win_moon5", (wx + 1.6, cy - 0.4, 2.2), (wx + 0.6, cy, 1.3), energy=90, size=1.2, color=(0.55, 0.65, 1.0))
    c0, c1 = (1.02, 0.78, 1.32), (1.12, 0.62, 1.3)
    cam = Cam(lens=26, loc=c0, target=(wx - 0.05, cy - 0.02, 1.25))
    cam.key(1, loc=c0); cam.key(n, loc=c1)
    face_light(cam, energy=9, size=1.2, color=(1.0, 0.9, 0.8))
    return n


@shot
def sh06():
    """You nail the window shut. - you at the window in your pyjamas, hammering planks across it: bang, bang, bang."""
    n = frames_of("sh06")
    closeup()
    y0, y1, z0, z1 = rooms.WIN
    cy, cz = (y0 + y1) / 2, (z0 + z1) / 2
    wx = rooms.W / 2
    every = 8
    hits = list(range(9, n - 2, every))
    info = your_room(pillow="long", boards=hits[:4])
    y = you((wx - 0.62, cy + 0.08, 0), rot_z=90, pj=True)
    idle(y, n)
    hm = hammer()
    hm.rotation_mode = "XYZ"
    up_p, hit_p = Vector((wx - 0.42, cy - 0.2, 1.62)), Vector((wx - 0.2, cy - 0.16, 1.2))
    f = 1
    key_loc(hm, 1, up_p); key_rot(hm, 1, (0, -75, 0))
    for h in hits:
        key_loc(hm, h - 5, up_p); key_rot(hm, h - 5, (0, -80, 0))
        key_loc(hm, h, hit_p + Vector((0, 0, 0.05 * ((h // every) % 3 - 1)))); key_rot(hm, h, (0, 0, 0))
        key_loc(hm, h + 2, hit_p + Vector((-0.04, 0, 0.06))); key_rot(hm, h + 2, (0, -20, 0))
    hand_ik(y, "Right", hm)
    arm_ik(y, "Left", (wx - 0.16, cy + 0.32, cz - 0.05))
    face(y, 1, RAGE)
    for h in hits:
        face(y, h, dict(RAGE, eyeSquintLeft=1.0, eyeSquintRight=1.0)); face(y, h + 3, RAGE)
    cam = Cam(lens=26, loc=(0.75, 0.95, 1.62), target=(wx - 0.2, cy - 0.05, 1.3))
    cam.key(1, loc=(0.75, 0.95, 1.62)); cam.key(n, loc=(0.82, 0.8, 1.6))
    for h in hits:
        cam.shake(h, h + 3, amp=0.008, freq=0.8, seed=h)
    face_light(cam, energy=10, size=1.2, color=(1.0, 0.9, 0.8))
    return n


@shot
def sh07():
    """They come up through the floor. - from the bed: two heads rise out of a hole in your bedroom floor, grinning
    up at you. The window behind them is still boarded up."""
    n = frames_of("sh07")
    closeup()
    info = your_room(pillow="long", hole=True, boards="all")
    y = you_in_bed(info)
    x0, yy0, x1, yy1 = rooms.HOLE
    hd_y = head(y)
    chars = []
    for mk, x, yy, f0 in ((larry, x0 + 0.27, (yy0 + yy1) / 2 + 0.05, int(n * 0.12)), (dale, x1 - 0.25, (yy0 + yy1) / 2 - 0.04, int(n * 0.2))):
        ch = mk((x, yy, 0), rot_z=150)
        idle(ch, n)
        _update()
        hz = ch.world("Head").z
        lo, hi = -hz - 0.3, -hz + 0.42
        p = ch.rig.location.copy()
        key_loc(ch.rig, 1, (p.x, p.y, lo)); key_loc(ch.rig, f0, (p.x, p.y, lo))
        key_loc(ch.rig, f0 + int(n * 0.38), (p.x, p.y, hi))
        face(ch, 1, CREEPY)
        look_keys(ch, empty(f"look_{ch.name}_7", hd_y), [(1, 0.8)])
        chars.append(ch)
    face(y, 1, WIDE); face(y, int(n * 0.45), SHOCK)
    look_keys(y, empty("look_hole7", ((x0 + x1) / 2, (yy0 + yy1) / 2, 0.4)), [(1, 0.75)])
    point("pit_glow", ((x0 + x1) / 2, (yy0 + yy1) / 2 - 0.2, 0.25), energy=8, color=(1.0, 0.75, 0.5), radius=0.1)
    hc = Vector(((x0 + x1) / 2, (yy0 + yy1) / 2, 0.32))
    c0, c1 = hc + Vector((0.55, 1.05, 0.5)), hc + Vector((0.5, 0.92, 0.42))
    cam = Cam(lens=26, loc=tuple(c0), target=tuple(hc))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=11, size=1.2, color=(1.0, 0.9, 0.8))
    return n


# ============================================================================ SHOTS: the single bed
@shot
def sh08():
    """So you buy a tiny single bed. - your room with a narrow little single bed (the price tag still on): you lie on
    it, hands behind your head, smug. Nobody else fits."""
    n = frames_of("sh08")
    closeup()
    info = your_room(single=True, boards="all")
    bc, top = info["bed"], info["mattress_top"]
    y = lie_back(you(), bc.x, bc.y + BED_YH, top + 0.1)
    hd = head(y)
    arm_ik(y, "Right", hd + Vector((-0.13, 0.07, -0.04)))         # on your back: your right is -X
    arm_ik(y, "Left", hd + Vector((0.13, 0.07, -0.04)))
    face(y, 1, SMUG); blink(y, [int(n * 0.6)])
    tag = decal("pricetag", os.path.join(D23, "tag_single.png"), 0.12, (bc.x + 0.3, bc.y - 1.06, 0.2), rot=(90, 0, 8))
    c0, c1 = (bc.x + 1.2, bc.y - 1.0, 1.95), (bc.x + 1.1, bc.y - 0.85, 1.85)
    cam = Cam(lens=24, loc=c0, target=(bc.x - 0.05, bc.y + 0.15, top + 0.1))
    cam.key(1, loc=c0); cam.key(n, loc=c1)
    face_light(cam, energy=10, size=1.3, color=(1.0, 0.9, 0.8))
    return n


@shot
def sh09():
    """They sleep on top of you. - the single bed from the side: you flat on your back, Larry face down on top of
    you, Dale face down on top of Larry, arms dangling, snoring. You, crushed."""
    n = frames_of("sh09")
    closeup()
    info = your_room(single=True, boards="all")
    bc, top = info["bed"], info["mattress_top"]
    y = lie_back(you(), bc.x, bc.y + BED_YH, top + 0.1)
    yh = head(y)
    l = lie(larry(), PRONE, dict(TURN_R, lfemur={"rx": 4}, rfemur={"rx": 4}))
    torso = (y.world("Hips").y - 0.12, y.world("Spine1").y + 0.1)
    place(l, (bc.x + 0.02, yh.y + 0.04), top + 0.6)
    rest_on(l, [y], y_range=torso)
    d = lie(dale(), PRONE, dict(TURN_R, lfemur={"rx": 4}, rfemur={"rx": 4}))
    place(d, (bc.x - 0.02, yh.y + 0.09), top + 1.0)
    rest_on(d, [y, l], y_range=torso)
    for ch, dx in ((l, 0.0), (d, 0.03)):                           # arms hanging off both sides of the bed
        sp = ch.world("Spine1")
        arm_ik(ch, "Left", (bc.x - 0.55 - dx, sp.y - 0.05, 0.45))   # face down: left is -X
        arm_ik(ch, "Right", (bc.x + 0.55 + dx, sp.y - 0.05, 0.45))
    face(y, 1, CRUSHED); face(l, 1, BLISS); face(d, 1, BLISS)
    for ch, amp in ((l, 0.008), (d, 0.01)):                        # breathing: the stack heaves
        p = ch.rig.location.copy()
        for f in range(1, n + 1, 12):
            key_loc(ch.rig, f, p + Vector((0, 0, amp if (f // 12) % 2 else 0.0)))
    c0, c1 = (bc.x + 1.28, bc.y + 0.05, 1.18), (bc.x + 1.2, bc.y + 0.12, 1.18)
    cam = Cam(lens=22, loc=c0, target=(bc.x, bc.y + 0.5, top + 0.32))
    cam.key(1, loc=c0); cam.key(n, loc=c1)
    face_light(cam, energy=12, size=1.3, color=(1.0, 0.9, 0.8))
    snore(cam, d, n, f0=4, seed=5); snore(cam, l, n, f0=12, seed=6, count=3)
    return n


# ============================================================================ SHOTS: the hotel
def hotel(**kw):
    return rooms.bedroom(night=True, lamp_on=True, style="hotel", decals_dir=D23, **kw)


@shot
def sh10():
    """You check into a hotel. - a quiet hotel room: you flop onto the big white bed, arms out. Peace at last."""
    n = frames_of("sh10")
    closeup()
    info = hotel()
    bc, top = info["bed"], info["mattress_top"]
    y = lie_back(you(pj=False), bc.x, bc.y + BED_YH - 0.1, top + 0.1)
    sp = y.world("Spine1")
    arm_ik(y, "Right", (sp.x - 0.62, sp.y + 0.15, top + 0.16))     # arms flung out
    arm_ik(y, "Left", (sp.x + 0.62, sp.y + 0.15, top + 0.16))
    p = y.rig.location.copy()
    key_loc(y.rig, 1, p + Vector((0, 0, 0.07))); key_loc(y.rig, 5, p - Vector((0, 0, 0.015)))
    key_loc(y.rig, 9, p + Vector((0, 0, 0.012))); key_loc(y.rig, 13, p)
    face(y, 1, RELIEF)
    ep18.roller_case((bc.x + 1.15, bc.y - 1.45, 0), color=(0.12, 0.2, 0.42), name="mycase")
    cam = Cam(lens=24, loc=(bc.x + 1.25, bc.y - 1.85, 1.62), target=(bc.x - 0.1, bc.y + 0.45, 0.95))
    cam.key(1, loc=(bc.x + 1.25, bc.y - 1.85, 1.62)); cam.key(n, loc=(bc.x + 1.1, bc.y - 1.6, 1.55))
    face_light(cam, energy=8, size=1.3, color=(1.0, 0.88, 0.72))
    return n


@shot
def sh11():
    """Room service. - knock knock: the door swings open and a room-service trolley rolls in from the corridor."""
    n = frames_of("sh11")
    closeup()
    fd0, fd1 = int(n * 0.12), int(n * 0.4)
    info = hotel(door_open=(fd0, fd1), corridor=True)
    cart, cl = room_service_cart()
    cart.rotation_euler = (0, 0, math.radians(90))
    y0, y1 = -rooms.D / 2 - 1.1, -rooms.D / 2 + 0.75
    key_loc(cart, 1, (rooms.DOOR_X, y0, 0)); key_loc(cart, fd1 - 4, (rooms.DOOR_X, y0, 0))
    key_loc(cart, n, (rooms.DOOR_X, y1, 0))
    bc = info["bed"]
    cam = Cam(lens=30, loc=(bc.x - 0.15, bc.y - 0.55, 1.3), target=(rooms.DOOR_X, -rooms.D / 2 + 0.2, 1.0))
    cam.key(1, loc=(bc.x - 0.15, bc.y - 0.55, 1.3)); cam.key(n, loc=(bc.x - 0.2, bc.y - 0.75, 1.3))
    cam.shake(2, 4, amp=0.004, seed=1); cam.shake(6, 8, amp=0.004, seed=2)
    return n


@shot
def sh12():
    """It's Larry and Dale. In bathrobes. - behind the trolley: Larry and Dale in fluffy white hotel bathrobes,
    beaming. Larry lifts the cloche: a heart-shaped pancake. Dale winks."""
    n = frames_of("sh12")
    closeup()
    info = hotel(door_open=(1, 2), corridor=True)
    fl0, fl1 = int(n * 0.35), int(n * 0.5)
    cart, cl = room_service_cart(lifted=(fl0, fl1))
    cart.rotation_euler = (0, 0, math.radians(90))
    cx, cyy = rooms.DOOR_X + 0.15, -rooms.D / 2 + 1.25
    cart.location = (cx, cyy, 0)
    l = larry((cx - 0.26, cyy - 0.62, 0), rot_z=180)
    d = dale((cx + 0.3, cyy - 0.66, 0), rot_z=180)
    for ch in (l, d):
        idle(ch, n)
        bathrobe(ch)
    _update()
    knob = cl.matrix_world @ Vector((0, 0, 0.14))
    t = empty("cloche_hand", knob); glue(t, cl)
    hand_ik(l, "Right", t)                                         # facing +Y: his right hand is at +X (the cart side)
    face(l, 1, BEAM); face(d, 1, GRIN); face(d, int(n * 0.62), WINK); face(d, int(n * 0.8), GRIN)
    bc = info["bed"]
    c0, c1 = (cx + 0.25, cyy + 1.05, 1.55), (cx + 0.22, cyy + 0.9, 1.53)
    cam = Cam(lens=28, loc=c0, target=(cx + 0.02, cyy - 0.62, 1.32))
    cam.key(1, loc=c0); cam.key(n, loc=c1)
    face_light(cam, energy=10, size=1.2, color=(1.0, 0.9, 0.8))
    return n


# ============================================================================ SHOTS: the car
def parked_car(night=True, windows_down=True):
    """Your blue family car parked at the kerb outside your house at night (the new street), facing -X so the
    driver's side is on the road; side windows down (no glass to look through), a dark headliner under the roof (the
    bare roof is shiny car paint inside). Returns the car (seats and root as in episode 6)."""
    nb.street(night=night, grass_density=2500)
    car = ep6.Car("mycar", "family", (0.08, 0.3, 0.72), interior=True, windows_down=windows_down)
    P = car.P
    box("mycar_headliner", (P["x_ws"] - P["rake"] - P["x_rt"] + 0.1, P["W"] - 0.25, 0.02),
        ((P["x_ws"] - P["rake"] + P["x_rt"]) / 2, 0, P["roof"] - 0.035),
        mat_flat("headliner", (0.16, 0.16, 0.17), rough=0.95)).parent = car.root
    for s in (1, -1):
        hide(f"mycar_boost{s}")
    for i in (2, 3):                                               # no booster seats: adults in the back
        x, yy, z = car.seats[i]
        car.seats[i] = (x, yy, 0.5)
    return car


def car_place(car):
    car.root.location = (1.2, -4.15, 0)
    car.root.rotation_euler = (0, 0, math.radians(180))
    _update()


@shot
def sh13():
    """You sleep in your car. - night, your car at the kerb under a streetlight: you, reclined in the driver's seat,
    fast asleep."""
    n = frames_of("sh13")
    closeup()
    car = parked_car()
    y = you(pj=True)
    ep9.recline(y, car, 0, deg=26)
    car_place(car)
    face(y, 1, SLEEP)
    dome = point("dome13", (0, 0, 0), energy=6, color=(1.0, 0.85, 0.6), radius=0.15)
    dome.parent = car.root; dome.location = (-0.4, 0.0, 1.45)
    M = car.root.matrix_world
    hd = head(y)                                                   # reclined: the head is level with the rear window
    R = M.to_3x3()
    c0 = hd + R @ Vector((0.12, 1.05, 0.62)); c1 = hd + R @ Vector((0.1, 0.9, 0.55))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(hd + R @ Vector((0.05, 0.0, -0.08))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=6, size=1.0, color=(0.7, 0.8, 1.0))
    return n


@shot
def sh14():
    """They're already in the back seat. - inside the car: you jolt awake; Larry and Dale are sitting right behind
    you in the back seat, grinning, Dale waving."""
    n = frames_of("sh14")
    closeup()
    car = parked_car()
    y = you(pj=True)
    ep9.recline(y, car, 0, deg=26)
    l, d = larry(), dale()
    for i in (2, 3):                                               # sat in towards the middle, leaning forward
        x, yy, z = car.seats[i]
        car.seats[i] = (x, yy * 0.62, z)
    lean = dict(ep6.DRIVE, root={"rx": 14})
    car.seat_char(l, 2, pose_over=lean, hands="lap")
    car.seat_char(d, 3, pose_over=lean, hands="lap")
    fw = int(n * 0.35)
    face(y, 1, SLEEP); face(y, fw, WIDE); face(y, fw + 10, SHOCK)
    face(l, 1, CREEPY); face(d, 1, GRIN)
    car_place(car)
    reik(d, "Left", empty("wave_d14"))
    hd = head(d)
    w = bpy.data.objects["wave_d14"]
    M = car.root.matrix_world
    for i, f in enumerate(range(1, n + 1, 6)):
        key_loc(w, f, hd + M.to_3x3() @ Vector((0.2, 0.2 if i % 2 else 0.12, 0.08)))     # his left: car +Y
    dome = point("dome14", (0, 0, 0), energy=3, color=(1.0, 0.85, 0.6), radius=0.25)
    dome.parent = car.root; dome.location = (-1.1, 0.0, 1.38)
    c0 = M @ Vector((0.05, -0.08, 1.36)); tg = M @ Vector((-1.0, 0.06, 1.05))
    c1 = M @ Vector((0.01, -0.07, 1.35))
    cam = Cam(lens=20, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=15, size=1.2, color=(1.0, 0.9, 0.8))
    return n


# ============================================================================ SHOTS: no sleep
def on_bed_edge(info, ch):
    """Sitting on the window side of the bed, facing +X, feet on the floor."""
    bc, top = info["bed"], info["mattress_top"]
    ch.rig.location = (bc.x + 0.62, bc.y - 0.35, 0); ch.rig.rotation_euler = (0, 0, math.radians(90))
    pose(ch, {"lfemur": {"rx": -60, "rz": 6}, "rfemur": {"rx": -60, "rz": -6}, "ltibia": {"rx": 70}, "rtibia": {"rx": 70},
              "lowerneck": {"rx": 18}, "upperneck": {"rx": 16}})
    settle(ch, "Hips", top + 0.12 + 0.08)
    return ch


def hold_mug(ch, name="mug"):
    _update()
    sp = ch.world("Spine1")
    f = Vector((1, 0, 0))
    m = mug(name, sp + f * 0.3 + Vector((0, 0, -0.1)))
    for side, dy in (("Left", 0.05), ("Right", -0.05)):            # facing +X: left is +Y
        arm_ik(ch, side, m.location + Vector((-0.02, dy, 0.04)))
    return m


@shot
def sh15():
    """So you stop sleeping. - night, the lamp on: you sit bolt upright on the edge of the bed with a mug of coffee,
    eyes wide open. One eye twitches."""
    n = frames_of("sh15")
    closeup()
    info = your_room(pillow="long", boards="all")
    y = on_bed_edge(info, you(pj=True))
    hold_mug(y)
    face(y, 1, WIRED)
    twitch(y, [int(n * 0.35), int(n * 0.42), int(n * 0.7)])
    hd = head(y)
    c0, c1 = (hd.x + 0.9, hd.y - 0.3, hd.z - 0.04), (hd.x + 0.7, hd.y - 0.22, hd.z - 0.04)
    cam = Cam(lens=30, loc=c0, target=(hd.x, hd.y, hd.z - 0.18))
    cam.key(1, loc=c0); cam.key(n, loc=c1)
    face_light(cam, energy=10, size=1.0, color=(1.0, 0.9, 0.8))
    return n


@shot
def sh16():
    """Three days. No sleep. - daylight: the same spot, cups everywhere, a sticky note on the wardrobe: DAY 3."""
    n = frames_of("sh16")
    closeup()
    info = your_room(night=False, lamp_on=True, pillow="long", boards="all")
    bc, top = info["bed"], info["mattress_top"]
    y = on_bed_edge(info, you(pj=True))
    hold_mug(y)
    face(y, 1, dict(WIRED, mouthSmileLeft=0.35, mouthSmileRight=0.35))
    twitch(y, [int(n * 0.25), int(n * 0.3), int(n * 0.55), int(n * 0.6), int(n * 0.85)])
    spots = [(bc.x + 1.2, bc.y - 0.8, 0), (bc.x + 1.45, bc.y - 0.2, 0), (bc.x + 1.1, bc.y + 0.4, 0), (bc.x + 0.9, bc.y - 1.2, 0),
             (bc.x + 0.3, bc.y - 0.6, top + 0.1), (bc.x - 0.1, bc.y - 0.2, top + 0.1), (bc.x + 0.45, bc.y + 0.2, top + 0.1),
             (bc.x - 1.1, bc.y + 0.75, 0.62), (bc.x - 1.25, bc.y + 0.8, 0.62), (bc.x + 1.6, bc.y + 0.1, 0),
             (bc.x + 1.3, bc.y - 1.5, 0), (bc.x + 1.7, bc.y - 0.9, 0), (bc.x - 0.5, bc.y - 1.4, 0)]
    cups_everywhere(spots)
    decal("day3", os.path.join(D23, "day3.png"), 0.3, (bc.x - 1.15, rooms.BACK - 0.01, 1.42), rot=(90, 0, 0))
    hd = head(y)
    c0, c1 = (hd.x + 0.92, hd.y - 0.5, hd.z + 0.1), (hd.x + 0.68, hd.y - 0.32, hd.z + 0.03)
    cam = Cam(lens=26, loc=c0, target=(hd.x - 0.3, hd.y + 0.12, hd.z - 0.25))
    cam.key(1, loc=c0); cam.key(n, loc=c1)
    face_light(cam, energy=6, size=1.0)
    return n


@shot
def sh17():
    """On the fourth night, they don't come. - night: you lie in bed wide awake, eyes on the door, the boarded window,
    the patched floor. Nothing. Nobody."""
    n = frames_of("sh17")
    closeup()
    info = your_room(pillow="long", boards="all")
    x0, yy0, x1, yy1 = rooms.HOLE
    plane("patch", (x1 - x0 + 0.1, yy1 - yy0 + 0.1), ((x0 + x1) / 2, (yy0 + yy1) / 2, 0.003),
          mat_flat("patchwood", (0.62, 0.5, 0.36), rough=0.6))
    y = you_in_bed(info)
    face(y, 1, DEADPAN); blink(y, [int(n * 0.5)])
    lk = empty("look17")
    door = (rooms.DOOR_X, -rooms.D / 2, 1.1); win = (rooms.W / 2, -0.3, 1.3); floor_ = ((x0 + x1) / 2, (yy0 + yy1) / 2, 0.2)
    for f, p in ((1, door), (int(n * 0.3), door), (int(n * 0.38), win), (int(n * 0.62), win), (int(n * 0.7), floor_), (n, floor_)):
        key_loc(lk, f, p)
    look_keys(y, lk, [(1, 0.8)])
    bc, top = info["bed"], info["mattress_top"]
    hd = head(y)
    cam = over(n, (bc.x, hd.y - 0.45, top + 0.1), height=1.45, back=0.4, lens=24, drift=0.15)   # alone in the big bed
    face_light(cam, energy=8, size=1.2, color=(0.85, 0.9, 1.0))
    for nm in ("rm_fill", "rm_moon"):
        dim(nm, 0.75)
    return n


@shot
def sh18():
    """Finally. - close on your face on the pillow: the eyes close, a little smile."""
    n = frames_of("sh18")
    closeup()
    info = your_room(pillow="long", boards="all")
    y = you_in_bed(info)
    face(y, 1, DEADPAN); face(y, int(n * 0.45), RELIEF)
    hd = head(y)
    c0 = hd + Vector((0.28, -0.42, 0.34)); c1 = hd + Vector((0.22, -0.34, 0.3))
    cam = Cam(lens=40, loc=tuple(c0), target=tuple(hd + Vector((0, -0.02, 0.04))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=6, size=1.0, color=(1.0, 0.9, 0.8))
    return n


@shot
def sh19():
    """You sleep like a baby. - curled up on your side, hands tucked under your cheek, smiling in your sleep. Zzz."""
    n = frames_of("sh19")
    closeup()
    info = your_room(pillow="long", lamp_on=False, boards="all")
    bc, top = info["bed"], info["mattress_top"]
    y = lie(you(), SIDE_PX, dict(CURL, lfemur={"rx": -75}, rfemur={"rx": -85}, ltibia={"rx": 95}, rtibia={"rx": 100},
                                  lowerback={"rx": 14}))
    place(y, (bc.x, bc.y + BED_YH), top)
    hd = head(y)
    for side, dy in (("Left", -0.03), ("Right", 0.03)):
        arm_ik(y, side, hd + Vector((0.08, -0.06 + dy, -0.08)))
    hide_flat_duvet()
    duvet_over([y], bc, top, y_top=hd.y - 0.2)
    face(y, 1, dict(SLEEP, mouthSmileLeft=0.45, mouthSmileRight=0.45))
    cam = over(n, (hd.x + 0.06, hd.y - 0.12, hd.z - 0.05), height=0.95, back=0.22, lens=30, drift=0.05)
    face_light(cam, energy=5, size=1.2, color=(0.75, 0.82, 1.0))
    snore(cam, y, n, f0=3, seed=9, count=4, size=0.08)
    return n


# ============================================================================ SHOTS: their bed
def their_room():
    photos = [os.path.join(D23, f"framed_you{k}.png") for k in range(1, 5)]
    info = rooms.bedroom(night=False, lamp_on=True, style="theirs", decals_dir=D23, photos=photos, pillow="long")
    point("pink_glow", (0.4, 0.4, 2.2), energy=40, color=(1.0, 0.75, 0.82), radius=0.4)
    return info


@shot
def sh20():
    """And you wake up in their bed. - your eyes open... pull back: a pink bedroom, red pillows, photos of you all
    over the wall, a heart garland - and Larry and Dale in bed with you."""
    n = frames_of("sh20")
    closeup()
    info = their_room()
    bc, top = info["bed"], info["mattress_top"]
    y, d, l = spoon3(info, (you, dale, larry), (+1, +1, +1), color=(0.86, 0.16, 0.3))
    sd = d.world("Spine1")
    reik(y, "Right", empty("hug_dale20", sd + Vector((0.06, -0.08, 0.17))))
    fo = int(n * 0.18)
    face(y, 1, SLEEP); face(y, fo, UNEASY); face(y, int(n * 0.6), WIDE)
    face(d, 1, BLISS); face(l, 1, BLISS)
    hd = head(y)
    c0 = hd + Vector((0.12, -0.32, 0.42)); t0 = hd + Vector((0.02, 0.0, 0.0))
    c1 = (bc.x + 0.28, bc.y - 1.15, 1.85); t1 = (bc.x + 0.02, bc.y + 1.0, 1.3)
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(t0))
    cam.key(1, loc=tuple(c0), target=tuple(t0)); cam.key(fo + 6, loc=tuple(c0), target=tuple(t0))
    fm = fo + 6 + (n - fo - 6) // 3                                # up and away from the bodies first, then back
    cam.key(fm, loc=tuple(hd + Vector((0.05, -0.55, 0.95))), target=tuple(hd + Vector((0.0, 0.3, 0.15))))
    cam.key(n, loc=c1, target=t1, lens=22)
    cam.key(1, lens=30); cam.key(fo + 6, lens=30)
    face_light(cam, energy=8, size=1.2, color=(1.0, 0.9, 0.9))
    return n


@shot
def sh21():
    """Spooning them. - straight down: you're the big spoon, your arm round Dale, Dale's round Larry. Their eyes pop
    open, huge grins, hearts everywhere. Yours, horror."""
    n = frames_of("sh21")
    closeup()
    info = their_room()
    bc, top = info["bed"], info["mattress_top"]
    y, d, l = spoon3(info, (you, dale, larry), (+1, +1, +1), color=(0.86, 0.16, 0.3))
    sd = d.world("Spine1")                                         # your arm draped over Dale, on top where it shows
    reik(y, "Right", empty("hug_dale21", sd + Vector((0.06, -0.08, 0.17))))
    fo = int(n * 0.4)
    face(y, 1, WIDE); face(y, int(n * 0.25), SHOCK)
    face(d, 1, BLISS); face(l, 1, BLISS); face(d, fo, CREEPY); face(l, fo + 3, CREEPY)
    sp = d.world("Spine1")
    cam = over(n, (bc.x, sp.y + 0.2, top), height=1.75, back=0.36, lens=27, drift=0.25)
    face_light(cam, energy=9, size=1.2, color=(1.0, 0.9, 0.9))
    love(cam, d, n, f0=fo + 2, seed=11, count=5); love(cam, l, n, f0=fo + 5, seed=12, count=5)
    return n
