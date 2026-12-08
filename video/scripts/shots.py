"""'Crying Baby' shots. One function per shot; each builds a Blender scene.
Run:  blender -b -P shots.py -- <shot> <mode> [args]
  modes:  stills [pct]        render first / middle / last frame
          frames a b step [pct]
          all [pct]           full shot to /opt/work/render/shotNN/
          save                save the scene .blend for inspection
Frames are local to the shot (1..N). VO time t maps to local frame t*30 - start + 1.
"""
import bpy
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
import retarget as rt  # noqa: E402
import sets  # noqa: E402
from lib import Char, clip, camera, cam_keys, light, empty, kelvin  # noqa: E402
from mathutils import Euler, Matrix, Quaternion, Vector  # noqa: E402

# global start frame (0-based) and length of every shot, cut on the VO words
SHOTS = {
    '01': (0, 35), '02': (35, 37), '03': (72, 64), '04': (136, 50), '05': (186, 40), '06': (226, 39),
    '07': (265, 21), '08': (286, 36), '09': (322, 60), '10': (382, 37), '11': (419, 40), '12': (459, 33),
    '13': (492, 46), '14': (538, 37), '15': (575, 20), '16': (595, 24), '17': (619, 53),
}
BW = {'04', '05', '06', '07', '08'}


def lf(shot, t):
    """Local frame of VO time t (seconds) inside shot."""
    return t * lib.FPS - SHOTS[shot][0] + 1


PHONE_UID = '4328dea00e47497dbeac73c556121bc9'      # iPhone 13 Pro Max, CC-BY
HEADPHONE_UID = '4e902017e4624547b440da0a6658a689'  # Skullcandy headphones, CC-BY


# ---------------------------------------------------------------- staging helpers
def open_set(name):
    bpy.ops.wm.open_mainfile(filepath=f'{lib.SETS}/{name}.blend')
    sc = bpy.context.scene
    lib.setup_render(sc)
    return sc


def ray(origin, direction, dist=5.0):
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, nor, idx, ob, mat = sc.ray_cast(dg, Vector(origin), Vector(direction).normalized(), distance=dist)
    return (loc, ob) if hit else (None, None)


_SEAT_CACHE = {}


def seat_back(seat):
    """Front surface y of a seat's backrest (low and high), its top z and rear y (characters ignored)."""
    if seat in _SEAT_CACHE:
        return _SEAT_CACHE[seat]
    hidden = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.parent and o.parent.type == 'ARMATURE' and not o.hide_viewport:
            o.hide_viewport = True
            hidden.append(o)
    bpy.context.view_layer.update()
    try:
        _SEAT_CACHE[seat] = _seat_back(seat)
    finally:
        for o in hidden:
            o.hide_viewport = False
        bpy.context.view_layer.update()
    return _SEAT_CACHE[seat]


def _seat_back(seat):
    x, y = sets.SEATS[seat]
    lowy, _ = ray((x, y + 0.2, sets.SEAT_TOP + 0.18), (0, -1, 0), 1.0)
    hiy, _ = ray((x, y + 0.2, sets.SEAT_TOP + 0.45), (0, -1, 0), 1.0)
    top = sets.SEAT_TOP
    for dz in [i * 0.02 for i in range(10, 60)]:
        h, _ = ray((x, y - 0.6, sets.SEAT_TOP + dz), (0, 1, 0), 0.8)
        if h is None:
            top = sets.SEAT_TOP + dz - 0.02
            break
    rear, _ = ray((x, y - 0.8, top - 0.08), (0, 1, 0), 1.0)
    return (lowy.y if lowy else y - 0.22), (hiy.y if hiy else y - 0.3), top, (rear.y if rear else y - 0.3)


def eval_points(ch, parts=('body', 'suit', 'casual', 'worksuit', 'elegant', 'sport')):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in ch.meshes:
        if not any(p in o.name for p in parts):
            continue
        oe = o.evaluated_get(dg)
        me = oe.to_mesh()
        mw = o.matrix_world
        pts += [mw @ v.co for v in me.vertices]
        oe.to_mesh_clear()
    return pts


def seat_fit(ch, seat, frame=1, sink=0.012, facing=1):
    """Move a seated character so the seat of the pants rests on the cushion and the back touches the backrest."""
    sc = bpy.context.scene
    sc.frame_set(frame)
    x, y = sets.SEATS[seat]
    back_low, back_hi, top, rear = seat_back(seat)
    root = ch.arm.matrix_world @ ch.arm.pose.bones['root'].head
    pts = eval_points(ch)
    butt = [p for p in pts if (p.xy - root.xy).length < 0.2 and p.z < root.z + 0.02]
    zmin = min(p.z for p in butt)
    lumbar = [p for p in pts if (p.xy - root.xy).length < 0.35 and root.z + 0.08 < p.z < root.z + 0.3]
    ymin = min(p.y for p in lumbar) if facing > 0 else max(p.y for p in lumbar)
    dz = (sets.SEAT_TOP - sink) - zmin
    dy = (back_low + 0.012 * facing) - ymin
    dx = x - root.x
    ch.arm.location += Vector((dx, dy, dz))
    bpy.context.view_layer.update()
    return dz, dy


def plant_feet(ch, floor_z, frame=1, toe_out=0.0):
    """IK the legs so both shoes stand on the floor (no floating / sinking feet)."""
    sc = bpy.context.scene
    sc.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    shoes = [o for o in ch.meshes if 'shoes' in o.name]
    pts = []
    for o in shoes:
        oe = o.evaluated_get(dg)
        me = oe.to_mesh()
        pts += [o.matrix_world @ v.co for v in me.vertices]
        oe.to_mesh_clear()
    targets = []
    for s in ('L', 'R'):
        ank = ch.arm.matrix_world @ ch.arm.pose.bones[f'foot.{s}'].head
        side_pts = [p for p in pts if (p.xy - ank.xy).length < 0.2]
        low = min(p.z for p in side_pts) if side_pts else ank.z - 0.07
        t = empty(f'{ch.name}_foot_{s}', ank + Vector((0, 0, floor_z - low)))
        pb = ch.arm.pose.bones[f'lowerleg02.{s}']
        c = pb.constraints.new('IK')
        c.target = t
        c.chain_count = 4
        c.use_tail = True
        c.use_stretch = False
        targets.append(t)
    return targets


def ik_hand(ch, side, pos, hand_dir=None, palm=None, chain=4, name=None):
    """Put a hand at pos (world). Optional hand_dir/palm (world vectors) set its orientation."""
    t = empty(name or f'{ch.name}_hand_{side}', pos)
    pb = ch.arm.pose.bones[f'lowerarm02.{side}']
    c = pb.constraints.new('IK')
    c.target = t
    c.chain_count = chain
    c.use_tail = True
    c.use_stretch = False
    if hand_dir is not None:
        tgt = rt.Target(ch.arm) if not hasattr(ch, '_tgt') else ch._tgt
        ch._tgt = tgt
        Hh = tgt.head
        rest_dir = Hh[f'finger3-1.{side}'] - Hh[f'wrist.{side}']
        thumb = Hh[f'finger2-1.{side}'] - Hh[f'finger5-1.{side}']
        rest_palm = rest_dir.cross(thumb) if side == 'L' else thumb.cross(rest_dir)
        aw = ch.arm.matrix_world.to_3x3().normalized()
        # desired frame in armature space
        d_arm = aw.inverted() @ Vector(hand_dir)
        p_arm = aw.inverted() @ Vector(palm)
        R = rt.frame_from(d_arm, p_arm) @ rt.frame_from(rest_dir, rest_palm).transposed()
        rot = (R @ tgt.rest[f'wrist.{side}'].to_3x3())
        e = empty(f'{t.name}_rot', pos)
        e.rotation_mode = 'QUATERNION'
        e.rotation_quaternion = (aw @ rot).to_quaternion()
        cr = ch.arm.pose.bones[f'wrist.{side}'].constraints.new('COPY_ROTATION')
        cr.target = e
        cr.target_space = 'WORLD'
        cr.owner_space = 'WORLD'
        t['rot_empty'] = e.name
    return t


def attach_prop(prop, ch, bone, frame=1):
    """Parent a prop to a bone keeping its current world transform (at frame)."""
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    mw = prop.matrix_world.copy()
    prop.parent = ch.arm
    prop.parent_type = 'BONE'
    prop.parent_bone = bone
    bpy.context.view_layer.update()
    pbm = ch.arm.matrix_world @ ch.arm.pose.bones[bone].matrix
    tail_off = Matrix.Translation(Vector((0, ch.arm.pose.bones[bone].length, 0)))
    prop.matrix_parent_inverse = (pbm @ tail_off).inverted()
    prop.matrix_world = mw
    return prop


def hand_frame(ch, side, frame=None):
    """World position of the palm centre, hand direction and palm normal."""
    if frame is not None:
        bpy.context.scene.frame_set(frame)
    A = ch.arm.matrix_world
    pb = ch.arm.pose.bones
    w = A @ pb[f'wrist.{side}'].head
    m = A @ pb[f'finger3-1.{side}'].head
    i = A @ pb[f'finger2-1.{side}'].head
    p = A @ pb[f'finger5-1.{side}'].head
    d = (m - w).normalized()
    thumb = (i - p).normalized()
    palm = d.cross(thumb) if side == 'L' else thumb.cross(d)
    return w.lerp(m, 0.55), d, palm.normalized()


def phone_for(ch, side='R', frame=1, screen_on=True, along=0.0, lift=0.024):
    root, objs = lib.objv(PHONE_UID, f'{ch.name}_phone', size=0.162)
    bpy.context.view_layer.update()
    c, d, palm = hand_frame(ch, side, frame)
    # phone: long axis along the hand, back on the palm, screen facing out of the palm
    lo, hi = lib.bbox([o for o in objs if o.type == 'MESH'])
    dims = hi - lo
    # assume model is upright (long axis Z) with screen facing -Y or +Y; build basis
    z_axis = d
    y_axis = palm                      # model: screen faces +Y, camera/back faces -Y
    x_axis = y_axis.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    R = Matrix((x_axis, y_axis, z_axis)).transposed()
    root.rotation_mode = 'QUATERNION'
    root.rotation_quaternion = R.to_quaternion()
    root.location = c + palm * lift + d * along - z_axis * (0.081 * 0.4)
    bpy.context.view_layer.update()
    if screen_on:
        scr = lib.plane(f'{ch.name}_screen', (0.068, 0.148), (0, 0, 0), mat=screen_mat())
        scr.parent = root
        scr.location = (0, 0.0262 / 0.162 * 0.991, 0.5 * 0.991)
        scr.rotation_euler = (math.radians(-90), 0, 0)
        scr.scale = (0.991 / 0.162,) * 3
    attach_prop(root, ch, f'wrist.{side}', frame)
    return root


def screen_mat():
    m = bpy.data.materials.get('phone_screen')
    if m:
        return m
    m = bpy.data.materials.new('phone_screen')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.02, 0.02, 0.03, 1)
    b.inputs['Roughness'].default_value = 0.08
    tc = nt.nodes.new('ShaderNodeTexCoord')
    gr = nt.nodes.new('ShaderNodeTexGradient')
    gr.gradient_type = 'LINEAR'
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['UV'], sep.inputs['Vector'])
    ramp_n = nt.nodes.new('ShaderNodeValToRGB')
    ramp_n.color_ramp.elements[0].color = (0.35, 0.55, 1.0, 1)
    ramp_n.color_ramp.elements[1].color = (0.85, 0.9, 1.0, 1)
    nt.links.new(sep.outputs['Y'], ramp_n.inputs['Fac'])
    nt.links.new(ramp_n.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 2.5
    return m


TORSO = ('spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'neck01', 'neck02', 'neck03', 'head',
         'clavicle.L', 'clavicle.R', 'shoulder01.L', 'shoulder01.R')


def combine(*fns):
    fns = [f for f in fns if f]
    if not fns:
        return None
    def g(fr):
        q = Quaternion()
        for f in fns:
            q = f(fr) @ q
        return q
    return g


def posture_extra(fwd=12.0, head_up=16.0, extra=None):
    """Tip the whole torso forward about the lumbar (to sit against a bus backrest), lift the head."""
    ex = dict(extra or {})
    rf = (lambda f: Quaternion((1, 0, 0), math.radians(fwd))) if fwd else None
    out = {}
    for b in TORSO:
        out[b] = combine(rf, ex.pop(b, None)) if b != 'head' else combine(
            rf, lambda f: Quaternion((1, 0, 0), math.radians(-head_up)), ex.pop(b, None))
    out.update(ex)
    return {k: v for k, v in out.items() if v}


def seated(ch, seat, frames, base='114_05', base_frame=16, upper=None, upper_start=0, upper_speed=1.0,
           upper_bones=None, facing=180, extra=None, fingers='relaxed', live_base=False, feet=True,
           yaw_add=0.0, fwd=12.0, head_up=0.0, level=-4.0, posture=False):
    """Seat a character: legs/hips from a real seated mocap frame, optional upper body from another take."""
    ch.place((sets.SEATS[seat][0], sets.SEATS[seat][1], sets.BUS_FLOOR), facing)
    if not upper or posture:
        extra = posture_extra(fwd, head_up, extra)
    layers = [rt.Layer(clip(base), start=base_frame, hold=not live_base, lock_xy=True)]
    if upper:
        layers.append(rt.Layer(clip(upper), start=upper_start, speed=upper_speed,
                               bones=upper_bones or rt.UPPER, root=False, yaw_add=yaw_add))
    ch.motion(frames, layers, extra=extra, fingers=fingers)
    if level is not None:
        th = gaze_pitch(ch, frames[0]) - level
        corr = lambda w: (lambda f: Quaternion((1, 0, 0), math.radians(th * w)))
        extra = dict(extra or {})          # level first (inner), so a later twist turns a level head
        extra['head'] = combine(corr(1.0), extra.get('head'))
        for nb in ('neck01', 'neck02', 'neck03'):
            extra[nb] = combine(corr(0.4), extra.get(nb))
        ch.motion(frames, layers, extra=extra, fingers=fingers)
    seat_fit(ch, seat, frame=frames[0], facing=1 if facing == 180 else -1)
    if feet:
        plant_feet(ch, sets.BUS_FLOOR, frame=frames[0])


def gaze_pitch(ch, frame):
    """Pitch (deg) of the face's forward direction at frame (negative = looking down)."""
    bpy.context.scene.frame_set(frame)
    pb = ch.arm.pose.bones['head']
    rest = ch.arm.data.bones['head'].matrix_local.to_3x3()
    f_local = rest.inverted() @ Vector((0, -1, 0))
    fw = (ch.arm.matrix_world.to_3x3() @ pb.matrix.to_3x3() @ f_local).normalized()
    return math.degrees(math.asin(max(-1, min(1, fw.z))))


def axis_rot(axis, deg_fn):
    """extra-rotation factory: armature-space rotation about axis, angle(frame) in degrees."""
    ax = Vector(axis).normalized()
    return lambda f: Quaternion(ax, math.radians(deg_fn(f)))


def ramp(f, a, b, v0, v1):
    if f <= a:
        return v0
    if f >= b:
        return v1
    t = (f - a) / (b - a)
    t = t * t * (3 - 2 * t)
    return v0 + (v1 - v0) * t


SCREAM = dict(jawOpen=0.9, mouthStretchLeft=0.55, mouthStretchRight=0.55, eyeSquintLeft=0.9, eyeSquintRight=0.9,
              eyeBlinkLeft=0.75, eyeBlinkRight=0.75, browInnerUp=0.9, browDownLeft=0.3, browDownRight=0.3,
              noseSneerLeft=0.6, noseSneerRight=0.6, mouthFrownLeft=0.6, mouthFrownRight=0.6,
              cheekSquintLeft=0.7, cheekSquintRight=0.7, mouthLowerDownLeft=0.5, mouthLowerDownRight=0.5,
              mouthUpperUpLeft=0.4, mouthUpperUpRight=0.4)


def scream_keys(ch, f0, f1, seed=3, period=(20, 34)):
    """Toddler wailing: long screams with short gasps."""
    rnd = random.Random(seed)
    f = f0
    while f < f1:
        ln = rnd.randint(*period)
        g = dict(SCREAM)
        k = rnd.uniform(0.85, 1.0)
        g = {kk: v * k for kk, v in g.items()}
        ch.face(f, **g)
        ch.face(f + ln - 4, **{**g, 'jawOpen': g['jawOpen'] * 0.95})
        gasp = dict(g, jawOpen=0.35, mouthStretchLeft=0.2, mouthStretchRight=0.2, eyeBlinkLeft=0.4, eyeBlinkRight=0.4)
        ch.face(f + ln, **gasp)
        f += ln + 3


def dim_bus(sc, light_scale=0.4, world_scale=0.5):
    for o in bpy.data.objects:
        if o.name.startswith('ceil_') and o.type == 'LIGHT':
            o.data.energy *= light_scale
    w = sc.world
    if w and w.use_nodes:
        for nd in w.node_tree.nodes:
            if nd.type == 'BACKGROUND':
                nd.inputs['Strength'].default_value *= world_scale


def bus_lights_key(sc, energy_scale=1.0):
    for o in bpy.data.objects:
        if o.name.startswith('ceil_') and o.type == 'LIGHT':
            o.data.energy *= energy_scale


def extras_on_bus(specs, frames):
    """specs: [(char, seat, upper_clip, upper_start, extra_kwargs)]"""
    out = []
    for name, seat, up, us, kw in specs:
        c = Char(name, subdiv=0)
        seated(c, seat, frames, upper=up, upper_start=us, **kw)
        c.blinks(frames[0], frames[1], seed=hash(name) % 100)
        out.append(c)
    return out


def clear_near_camera(cam, max_dist=0.8, names=('ferros', 'int1'), grid=(36, 64), radius=0.07, frame=1, only=None):
    """Remove the parts of grab poles (etc.) that would sit right in front of the lens."""
    import bmesh
    sc = bpy.context.scene
    sc.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    mw = cam.matrix_world
    origin = mw.translation
    cd = cam.data
    th = cd.sensor_height / 2 / cd.lens
    tw = th * sc.render.resolution_x / sc.render.resolution_y
    hits = {}
    for i in range(grid[0] + 1):
        for j in range(grid[1] + 1):
            x = (i / grid[0] * 2 - 1) * tw * 1.05
            y = (j / grid[1] * 2 - 1) * th * 1.05
            d = (mw.to_3x3() @ Vector((x, y, -1))).normalized()
            hit, loc, nor, idx, ob, _ = sc.ray_cast(dg, origin, d, distance=max_dist)
            if hit and any(n in ob.name for n in names) and (only is None or only(loc)):
                hits.setdefault(ob.name, []).append(loc.copy())
    for name, pts in hits.items():
        o = bpy.data.objects[name]
        bm = bmesh.new()
        bm.from_mesh(o.data)
        omw = o.matrix_world
        kill = [f for f in bm.faces if min(((omw @ f.calc_center_median()) - p).length for p in pts) < radius]
        if kill:
            bmesh.ops.delete(bm, geom=kill, context='FACES')
            bm.to_mesh(o.data)
        bm.free()
        print('cleared', name, len(kill), 'faces near camera')


WINCE = dict(eyeSquintLeft=0.55, eyeSquintRight=0.75, browDownLeft=0.45, browDownRight=0.55,
             mouthStretchLeft=0.4, mouthStretchRight=0.55, cheekSquintRight=0.45, noseSneerRight=0.35,
             mouthFrownLeft=0.3, mouthFrownRight=0.35, mouthPressLeft=0.3, mouthPressRight=0.3,
             eyeBlinkRight=0.25, browInnerUp=0.0)
ANNOYED = dict(browDownLeft=0.5, browDownRight=0.5, eyeSquintLeft=0.35, eyeSquintRight=0.35,
               mouthPressLeft=0.4, mouthPressRight=0.4, mouthFrownLeft=0.25, mouthFrownRight=0.25, noseSneerLeft=0.15)


def look_yaw(ch, target, frame=1, limit=70.0):
    """Yaw (deg, about the armature's up axis) that turns a character's face toward a world point."""
    bpy.context.scene.frame_set(frame)
    h = ch.arm.matrix_world @ ch.arm.pose.bones['head'].head
    d = ch.arm.matrix_world.to_3x3().inverted() @ (Vector(target) - h)
    th = math.degrees(math.atan2(d.x, -d.y))
    return max(-limit, min(limit, th))


def turn_head(yaw, f0=1, f1=8, start=0.0, w_head=0.6, w_neck=0.4, extra=None):
    """extra rotations that turn head+neck by yaw degrees (eased between f0 and f1)."""
    ex = dict(extra or {})
    ang = lambda f: ramp(f, f0, f1, start, yaw)
    ex['head'] = combine(ex.get('head'), axis_rot((0, 0, 1), lambda f: ang(f) * w_head))
    ex['neck02'] = combine(ex.get('neck02'), axis_rot((0, 0, 1), lambda f: ang(f) * w_neck))
    return ex


def hero_on_bus(F, lean=9.0, face=None, sub=1, extra=None, **kw):
    """The hero in his aisle seat (L1), leaning away from the noise behind him."""
    hero = Char('hero', subdiv=sub)
    ex = {'head': axis_rot((0, 1, 0), lambda f: lean), 'neck02': axis_rot((0, 1, 0), lambda f: lean * 0.5)}
    for k, v in (extra or {}).items():
        ex[k] = combine(ex.get(k), v)
    seated(hero, 'L1', F, base_frame=16, live_base=True, extra=ex, **kw)
    if face:
        hero.face(1, **face)
    return hero


def baby_on_lap(F, seed=3, sub=1, clip_start=60):
    """Toddler standing on mom's lap, hands on the hero's seatback, screaming."""
    back_low, back_hi, top, rear = seat_back('L1')
    baby = Char('baby', subdiv=sub)
    BX = -0.50
    baby.place((BX, rear - 0.10, sets.SEAT_TOP + 0.16), 180)
    fwd = lambda f: 34 + 4 * math.sin(f * 0.5)
    baby.motion(F, [rt.Layer(clip('80_45'), start=clip_start, lock_xy=True)],
                extra={'spine03': axis_rot((1, 0, 0), lambda f: fwd(f) * 0.5),
                       'spine01': axis_rot((1, 0, 0), lambda f: fwd(f) * 0.5),
                       'head': axis_rot((1, 0, 0), lambda f: -26 + 6 * math.sin(f * 0.9))},
                fingers='soft')
    for s, dx in (('L', 0.10), ('R', -0.10)):
        ik_hand(baby, s, (BX + dx, rear + 0.02, top + 0.02), hand_dir=(0, 1, -0.3), palm=(0, 0, -1))
    scream_keys(baby, 1, F[1], seed=seed)
    return baby


def parents_on_bus(F, sub=1, mom_start=230, dad_start=110, mom_hold=None):
    """Mom (aisle) and dad (window) behind the hero, both on their phones."""
    mom = Char('mom', subdiv=sub)
    seated(mom, 'L2', F, upper='79_37', upper_start=mom_start, upper_bones=rt.UPPER - rt.ARM_R)
    if mom_hold is not None:       # right hand steadies the baby
        ik_hand(mom, 'R', mom_hold, hand_dir=(0.3, 0.6, 0.4), palm=(1, 0, 0))
    phone_for(mom, 'L', frame=1)
    dad = Char('dad', subdiv=sub)
    seated(dad, 'L2w', F, upper='79_37', upper_start=dad_start, upper_speed=0.6)
    phone_for(dad, 'L', frame=1)
    for c, sd in ((mom, 11), (dad, 12)):
        c.blinks(F[0], F[1], seed=sd)
    return mom, dad


_HP_LOCAL = {}


def headphones_for(ch, F, t_on=None, blend=7, size=0.205):
    """Headphones held in both hands, carried onto the head (t_on = frame they sit on the ears)."""
    root, objs = lib.objv(HEADPHONE_UID, f'{ch.name}_headphones', size=size, size_axis=0)
    dims = Vector(root['dims'])
    sc = bpy.context.scene
    pb = ch.arm.pose.bones
    A = ch.arm.matrix_world
    # head top above the ear centre, from the mesh (hair included), measured once at frame 1
    sc.frame_set(F[0])
    pts = [p for p in eval_points(ch, parts=('body', 'hair', 'ponytail', 'short', 'braid', 'afro'))]
    def head_frame():
        el = A @ pb['eye.L'].head
        er = A @ pb['eye.R'].head
        hm = A @ pb['head'].matrix
        up = (hm.to_3x3() @ Vector((0, 1, 0))).normalized()
        left = (el - er).normalized()
        fwd = up.cross(left).normalized()
        left = fwd.cross(up).normalized()
        ear = (el + er) / 2 - fwd * 0.085 - up * 0.025
        return ear, left, up, fwd
    ear, left, up, fwd = head_frame()
    near = [p for p in pts if (p - ear).length < 0.22]
    top = max((p - ear).dot(up) for p in near) if near else 0.12
    def basis(x, z, o):
        y = z.cross(x).normalized()
        z = x.cross(y).normalized()
        M = Matrix((x, y, z)).transposed().to_4x4()
        M.translation = o
        return M
    keys = []
    for f in range(F[0], F[1] + 1):
        sc.frame_set(f)
        ear, left, up, fwd = head_frame()
        on_head = basis(left, up, ear + up * (top + 0.010 - dims.z))
        cl, dl, nl = hand_frame(ch, 'L')
        cr, dr, nr = hand_frame(ch, 'R')
        x = (cl - cr).normalized()
        zz = Vector((0, 0, 1)) - x * x.dot(Vector((0, 0, 1)))
        in_hands = basis(x, zz.normalized(), (cl + cr) / 2 - zz.normalized() * dims.z * 0.30)
        if t_on is None or f <= t_on - blend:
            M = in_hands
        elif f >= t_on:
            M = on_head
        else:
            w = ramp(f, t_on - blend, t_on, 0.0, 1.0)
            l1, r1, _ = in_hands.decompose()
            l2, r2, _ = on_head.decompose()
            M = Matrix.Translation(l1.lerp(l2, w)) @ r1.slerp(r2, w).to_matrix().to_4x4()
        keys.append((f, M))
    root.rotation_mode = 'QUATERNION'
    s = root.scale.copy()
    prev = None
    for f, M in keys:
        l, r, _ = M.decompose()
        if prev is not None and prev.dot(r) < 0:
            r = -r
        prev = r
        root.location = l
        root.rotation_quaternion = r
        root.scale = s
        root.keyframe_insert('location', frame=f)
        root.keyframe_insert('rotation_quaternion', frame=f)
    for fc in lib.fcurves_of(root):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    return root


def passenger(name, seat, F, sub=0, face=None, look=None, look_from=1, look_to=8, seed=0, **kw):
    c = Char(name, subdiv=sub)
    ex = kw.pop('extra', None)
    if look is not None:
        c.place((sets.SEATS[seat][0], sets.SEATS[seat][1], sets.BUS_FLOOR), 180)
        bpy.context.view_layer.update()
        ex = turn_head(look_yaw(c, look) if not isinstance(look, (int, float)) else look,
                       look_from, look_to, extra=ex)
    seated(c, seat, F, extra=ex, live_base=kw.pop('live_base', True), base_frame=kw.pop('base_frame', 16 + seed * 7), **kw)
    if face:
        c.face(1, **face)
    c.blinks(F[0], F[1], seed=seed + 20)
    return c


SPINE_TWIST = (('spine01', 0.06), ('spine02', 0.13), ('spine03', 0.2), ('spine04', 0.27), ('spine05', 0.35),
               ('neck01', 0.5), ('neck02', 0.65), ('neck03', 0.8), ('head', 1.0))
ARM_BONES = lambda s: [b for b in rt.ARM_L.union(rt.ARM_R) if b.endswith('.' + s)]


def twist_extra(total, f0, f1, arm_r=0.6, arm_l=0.3, extra=None, head_pitch=0.0):
    """Turn the upper body around in the seat by `total` degrees (negative = to the character's right).
    The twist accumulates up the spine; the arms swing with the chest so the hands follow."""
    ex = dict(extra or {})
    ang = lambda f: ramp(f, f0, f1, 0.0, total)
    for b, w in SPINE_TWIST:
        ex[b] = combine(ex.get(b), axis_rot((0, 0, 1), lambda f, w=w: ang(f) * w))
    if head_pitch:
        ex['head'] = combine(ex.get('head'), axis_rot((1, 0, 0), lambda f: ramp(f, f0, f1, 0.0, head_pitch)))
    for side, w in (('R', arm_r), ('L', arm_l)):
        for b in ARM_BONES(side):
            ex[b] = combine(ex.get(b), axis_rot((0, 0, 1), lambda f, w=w: ang(f) * w))
    return ex


SMILE_STIFF = dict(mouthSmileLeft=0.85, mouthSmileRight=0.85, cheekSquintLeft=0.35, cheekSquintRight=0.35,
                   mouthStretchLeft=0.3, mouthStretchRight=0.3, eyeWideLeft=0.45, eyeWideRight=0.45,
                   browInnerUp=0.45, browOuterUpLeft=0.35, browOuterUpRight=0.35, mouthDimpleLeft=0.3,
                   mouthDimpleRight=0.3, jawOpen=0.04, eyeSquintLeft=0.0, eyeSquintRight=0.0, browDownLeft=0.0,
                   browDownRight=0.0, noseSneerRight=0.0, mouthFrownLeft=0.0, mouthFrownRight=0.0,
                   mouthPressLeft=0.0, mouthPressRight=0.0, eyeBlinkRight=0.0, eyeBlinkLeft=0.0)
GLARE = dict(eyeSquintLeft=0.7, eyeSquintRight=0.7, browDownLeft=0.75, browDownRight=0.75, eyeBlinkLeft=0.25,
             eyeBlinkRight=0.25, mouthPressLeft=0.45, mouthPressRight=0.45, mouthFrownLeft=0.3, mouthFrownRight=0.3,
             noseSneerLeft=0.25, noseSneerRight=0.25, mouthSmileLeft=0.0, mouthSmileRight=0.0, eyeWideLeft=0.0,
             eyeWideRight=0.0, browInnerUp=0.0, browOuterUpLeft=0.0, browOuterUpRight=0.0, cheekSquintLeft=0.0,
             cheekSquintRight=0.0, mouthStretchLeft=0.0, mouthStretchRight=0.0, mouthDimpleLeft=0.0, mouthDimpleRight=0.0)


def hero_closeup_lights(sc, eye, key=16, rim=30, fill=10):
    dim_bus(sc, 0.35, 0.45)
    light('AREA', 'key', eye + Vector((-0.45, 0.75, 0.45)), key, kelvin(3800), size=0.5, target=eye)
    light('AREA', 'rim', eye + Vector((0.55, -0.7, 0.55)), rim, kelvin(5600), size=0.35, target=eye)
    light('AREA', 'window_fill', (-1.15, -3.9, 2.25), fill, (0.5, 0.65, 1.0), size=0.8, target=eye)


# ---------------------------------------------------------------- street helpers
STROLLER_UID = 'b8bc996da0834f19a7e8c001bbe60bb8'   # "Stroller" by mikkoh, CC-BY (handle at local +Y)


def append_collections(blend, names):
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c in names]
    for c in dst.collections:
        bpy.context.scene.collection.children.link(c)
    return dst.collections


def append_bus():
    """Bring the bus (with its interior lights) into the current scene; returns its root (move it to drive)."""
    append_collections(f'{lib.SETS}/bus.blend', ('BUS', 'BUS_lights'))
    sets.fix_bus_materials([o for o in bpy.data.objects if o.name.startswith('bus_')])
    root = bpy.data.objects['BUS_root']
    bpy.context.view_layer.update()
    for o in bpy.data.collections['BUS_lights'].objects:
        mw = o.matrix_world.copy()
        o.parent = root
        o.matrix_parent_inverse = root.matrix_world.inverted()
    return root


def open_street(sky=0.35):
    sc = open_set('street')
    return sc


def ground_motion(ch, F, layers, end_at=None, start_at=None, rot_z=180.0, z=0.0, **kw):
    """Apply (root-moving) mocap and slide the character so it starts or ends at a given xy."""
    ch.place((0, 0, z), rot_z)
    ch.motion(F, layers, **kw)
    sc = bpy.context.scene
    fr = F[1] if end_at is not None else F[0]
    sc.frame_set(fr)
    r = ch.arm.matrix_world @ ch.arm.pose.bones['root'].head
    want = end_at if end_at is not None else start_at
    if want is not None:
        ch.arm.location += Vector((want[0] - r.x, want[1] - r.y, 0))
    bpy.context.view_layer.update()


def stroller_for(ch, F, ahead=0.80, z=0.0, smooth=12, hands=True, still=False):
    """A stroller that rolls in front of a walking character; his hands stay on the handle (IK)."""
    sc = bpy.context.scene
    r, objs = lib.objv(STROLLER_UID, f'{ch.name}_stroller', size=1.04, size_axis=2)
    frames = list(range(F[0], F[1] + 1))
    pos, fwd = [], []
    for f in frames:
        sc.frame_set(f)
        hip = ch.arm.matrix_world @ ch.arm.pose.bones['root'].head
        fw = ch.arm.matrix_world.to_3x3() @ Vector((0, -1, 0))
        fw.z = 0
        pos.append(hip.copy())
        fwd.append(fw.normalized())
    def avg(seq, i):
        # centred window; odd reflection at the ends keeps a straight walk straight, so the stroller
        # neither leads nor lags the hips near the first/last frame (a one-sided window did, by ~15 cm)
        v, last = Vector((0, 0, 0)), len(seq) - 1
        for j in range(i - smooth, i + smooth + 1):
            if j < 0:
                v += 2 * seq[0] - seq[min(last, -j)]
            elif j > last:
                v += 2 * seq[last] - seq[max(0, 2 * last - j)]
            else:
                v += seq[j]
        return v / (2 * smooth + 1)
    r.rotation_mode = 'XYZ'
    for i, f in enumerate(frames):
        p = avg(pos, i) if not still else pos[0]
        fw = avg(fwd, i).normalized() if not still else fwd[0]
        th = math.atan2(fw.x, -fw.y)
        r.location = (p.x + fw.x * ahead, p.y + fw.y * ahead, z)
        r.rotation_euler = (0, 0, th)
        r.keyframe_insert('location', frame=f)
        r.keyframe_insert('rotation_euler', frame=f)
    sc.frame_set(F[0])
    bpy.context.view_layer.update()
    if hands:
        for side, dx in (('L', 0.17), ('R', -0.17)):
            e = empty(f'{ch.name}_handle_{side}', r.matrix_world @ (Vector((dx, 0.43, 1.0)) / r.scale.x))
            lib.parent_keep(e, r)
            pb = ch.arm.pose.bones[f'lowerarm02.{side}']
            c = pb.constraints.new('IK')
            c.target = e
            c.chain_count = 4
            c.use_tail = True
            c.use_stretch = False
    return r


# ---------------------------------------------------------------- shots
def shot01():
    """'If a baby keeps crying' - hero CU on the bus, baby screams over the seatback by his ear."""
    sc = open_set('bus')
    n = SHOTS['01'][1]
    F = (1, n + 10)
    for st in ('L0', 'L0w'):
        sets.cut_seat(st, back=0.62, front=0.40, half_w=0.30, z1=2.6)
    back_low, back_hi, top, rear = seat_back('L1')
    print('L1 backrest', back_low, back_hi, 'top', top, 'rear', rear)
    # hero: seated, winces and leans away from the noise
    hero = Char('hero', subdiv=1)
    lean = lambda f: ramp(f, 6, 16, 0, 9)
    seated(hero, 'L1', F, base_frame=16, live_base=True,
           extra={'head': axis_rot((0, 1, 0), lean), 'neck02': axis_rot((0, 1, 0), lambda g: lean(g) * 0.5)})
    hero.face_seq([(1, dict(browInnerUp=0.15)), (7, dict(eyeSquintLeft=0, eyeSquintRight=0, browDownLeft=0, browDownRight=0)),
                   (12, dict(eyeSquintLeft=0.55, eyeSquintRight=0.75, browDownLeft=0.45, browDownRight=0.55,
                             mouthStretchLeft=0.4, mouthStretchRight=0.55, cheekSquintRight=0.45, noseSneerRight=0.35,
                             mouthFrownLeft=0.3, mouthFrownRight=0.35, mouthPressLeft=0.3, mouthPressRight=0.3,
                             eyeBlinkRight=0.25, browInnerUp=0.0))])
    hero.blinks(1, 7, seed=4)
    look = empty('hero_look', hero.head_point(frame=1, up=0.045) + Vector((0.0, 1.0, 0.0)))
    hero.eyes_at(look)
    # mom behind with the baby standing on her lap
    mom = Char('mom', subdiv=1)
    seated(mom, 'L2', F, upper='79_37', upper_start=230, upper_bones=rt.UPPER - rt.ARM_R)
    phone_for(mom, 'L', frame=1)
    dad = Char('dad', subdiv=1)
    seated(dad, 'L2w', F, upper='79_37', upper_start=110, upper_speed=0.6)
    phone_for(dad, 'L', frame=1)
    baby = Char('baby', subdiv=1)
    by = back_low  # placeholder until baby staging below
    BX = -0.50
    baby.place((BX, rear - 0.10, sets.SEAT_TOP + 0.16), 180)
    fwd = lambda f: 34 + 4 * math.sin(f * 0.5)
    baby.motion(F, [rt.Layer(clip('80_45'), start=60, lock_xy=True)],
                extra={'spine03': axis_rot((1, 0, 0), lambda f: fwd(f) * 0.5),
                       'spine01': axis_rot((1, 0, 0), lambda f: fwd(f) * 0.5),
                       'head': axis_rot((1, 0, 0), lambda f: -26 + 6 * math.sin(f * 0.9))},
                fingers='soft')
    for s, dx in (('L', 0.10), ('R', -0.10)):
        ik_hand(baby, s, (BX + dx, rear + 0.02, top + 0.02), hand_dir=(0, 1, -0.3), palm=(0, 0, -1))
    scream_keys(baby, 1, F[1])
    # camera: frontal, wide lens close, push-in from soft focus
    eye = hero.head_point(frame=1, up=0.045)
    tgt = eye + Vector((0.03, 0, -0.05))
    cam = camera(eye + Vector((0, 0.56, 0.0)), tgt, lens=24, fstop=2.2, focus=0.56)
    cam_keys(cam, [(1, eye + Vector((0.0, 0.56, 0.01)), tgt, None),
                   (n, eye + Vector((0.0, 0.42, 0.0)), tgt, None)])
    cam.data.dof.focus_distance = 0.22
    cam.data.dof.keyframe_insert('focus_distance', frame=1)
    cam.data.dof.focus_distance = 0.52
    cam.data.dof.keyframe_insert('focus_distance', frame=9)
    cam.data.dof.focus_distance = 0.42
    cam.data.dof.keyframe_insert('focus_distance', frame=n)
    lib.handheld(cam, seed=1)
    # face light: soft warm key above-left of camera, cool window fill, rim from behind
    dim_bus(sc, 0.35, 0.45)
    light('AREA', 'key', eye + Vector((-0.45, 0.75, 0.45)), 16, kelvin(3800), size=0.5, target=eye)
    light('AREA', 'rim', eye + Vector((0.55, -0.7, 0.55)), 30, kelvin(5600), size=0.35, target=eye)
    light('AREA', 'window_fill', (-1.15, -3.9, 2.25), 10, (0.5, 0.65, 1.0), size=0.8, target=eye)
    lib.compositor_bloom(sc)
    sc.view_settings.exposure = -0.45
    sc.frame_start, sc.frame_end = 1, n
    return sc


def shot02():
    """'on the bus' - high wide down the aisle: the family behind the hero, the baby wailing, passengers glaring."""
    sc = open_set('bus')
    n = SHOTS['02'][1]
    F = (1, n + 6)
    hero = hero_on_bus(F, face=WINCE, sub=0)
    hero.blinks(1, n, seed=5)
    baby = baby_on_lap(F, seed=4, sub=0, clip_start=95)
    babyhead = empty('baby_head', baby.head_point(frame=1, up=0.05))
    mom, dad = parents_on_bus(F, sub=0, mom_start=200, dad_start=131)
    passenger('p4', 'Lback', F, face=ANNOYED, look=babyhead.location, look_from=1, look_to=10, seed=5)
    cam = camera((0.30, -3.45, 2.45), (-0.66, -4.62, 1.78), lens=21, fstop=4.0, focus=1.45)
    cam_keys(cam, [(1, Vector((0.32, -3.42, 2.47)), Vector((-0.66, -4.62, 1.78)), None),
                   (n, Vector((0.26, -3.50, 2.43)), Vector((-0.68, -4.64, 1.77)), None)])
    lib.handheld(cam, seed=2, strength=0.003)
    dim_bus(sc, 0.55, 0.5)
    light('AREA', 'fill', (0.3, -3.2, 2.7), 18, kelvin(4200), size=1.0, target=(-0.6, -4.5, 1.9))
    lib.compositor_bloom(sc)
    sc.view_settings.exposure = -0.45
    sc.frame_start, sc.frame_end = 1, n
    return sc


def shot03():
    """'most people just put their headphones on' - three passengers pull headphones on in unison."""
    sc = open_set('bus')
    n = SHOTS['03'][1]
    F = (1, n + 6)
    on = round(lf('03', 3.38))           # 'headphones'
    for name, seat, off, sd in (('p5', 'R6', 0, 1), ('p2', 'R5', 2, 2), ('p3', 'R4', 1, 3)):
        c = Char(name, subdiv=1)
        seated(c, seat, F, upper='80_35', upper_start=195 - on - off, upper_bones=rt.UPPER, fingers='hold',
               live_base=True, base_frame=16 + sd * 7)
        c.face_seq([(1, ANNOYED), (on + off + 4, dict(ANNOYED, browDownLeft=0.2, browDownRight=0.2, eyeSquintLeft=0.1,
                                                         eyeSquintRight=0.1, mouthPressLeft=0.2, mouthPressRight=0.2)),
                    (on + off + 12, dict(eyeBlinkLeft=0.55, eyeBlinkRight=0.55))])
        headphones_for(c, F, t_on=on + off)
    cam = camera((0.0, 0.35, 2.2), (0.69, -1.2, 1.98), lens=22, fstop=4.0, focus=1.45)
    cam_keys(cam, [(1, Vector((-0.01, 0.38, 2.21)), Vector((0.69, -1.2, 1.98)), None),
                   (n, Vector((0.06, 0.24, 2.18)), Vector((0.69, -1.22, 1.98)), None)])
    for fr in (1, n):     # grab poles in the aisle between the lens and the passengers
        clear_near_camera(cam, frame=fr, max_dist=1.5, only=lambda p: abs(p.x) < 0.6)
    lib.handheld(cam, seed=3, strength=0.003)
    dim_bus(sc, 0.55, 0.5)
    light('AREA', 'fill', (0.0, 0.2, 2.6), 14, kelvin(4200), size=0.8, target=(0.7, -1.2, 1.95))
    lib.compositor_bloom(sc)
    sc.view_settings.exposure = -0.45
    sc.frame_start, sc.frame_end = 1, n
    return sc


def shot04():
    """'But you're way too nice' (B&W) - hero CU, a stiff polite smile spreads; the baby screams behind."""
    sc = open_set('bus')
    n = SHOTS['04'][1]
    F = (1, n + 6)
    for st in ('L0', 'L0w'):
        sets.cut_seat(st, back=0.62, front=0.40, half_w=0.30, z1=2.6)
    hero = hero_on_bus(F, lean=2.0, sub=1)
    t_nice = lf('04', 5.66)
    hero.face_seq([(1, dict(WINCE, eyeSquintLeft=0.3, eyeSquintRight=0.4, browDownLeft=0.25, browDownRight=0.3)),
                   (8, dict(WINCE, eyeSquintLeft=0.1, eyeSquintRight=0.15, browDownLeft=0.05, browDownRight=0.1,
                            mouthStretchLeft=0.2, mouthStretchRight=0.25, eyeBlinkRight=0.0)),
                   (round(t_nice) - 6, dict(SMILE_STIFF, mouthSmileLeft=0.45, mouthSmileRight=0.4)),
                   (round(t_nice) + 4, SMILE_STIFF),
                   (n + 6, dict(SMILE_STIFF, mouthSmileLeft=0.9, mouthSmileRight=0.9))])
    hero.blinks(1, 12, seed=7)
    look = empty('hero_look', hero.head_point(frame=1, up=0.045) + Vector((0.05, 1.0, 0.02)))
    hero.eyes_at(look)
    baby_on_lap(F, seed=6, sub=1, clip_start=196)
    parents_on_bus(F, sub=1, mom_start=150, dad_start=60)
    eye = hero.head_point(frame=1, up=0.045)
    eyes = hero.eyes_point(frame=1)
    tgt = eye + Vector((0.0, 0, -0.04))
    c0, c1 = eye + Vector((0.03, 0.52, -0.02)), eye + Vector((0.02, 0.43, -0.02))
    cam = camera(c0, tgt, lens=28, fstop=2.2, focus=(eyes - c0).length)
    cam_keys(cam, [(1, c0, tgt, None), (n, c1, tgt, None)])
    cam.data.dof.focus_distance = (eyes - c0).length
    cam.data.dof.keyframe_insert('focus_distance', frame=1)
    cam.data.dof.focus_distance = (eyes - c1).length
    cam.data.dof.keyframe_insert('focus_distance', frame=n)
    lib.handheld(cam, seed=4, strength=0.002)
    hero_closeup_lights(sc, eye)
    lib.compositor_bloom(sc)
    sc.view_settings.exposure = -0.3
    sc.frame_start, sc.frame_end = 1, n
    return sc


def shot05():
    """'so you smile at it' (B&W) - he twists round in his seat, grins and waves at the screaming baby."""
    sc = open_set('bus')
    n = SHOTS['05'][1]
    F = (1, n + 6)
    t_smile = lf('05', 6.64)
    ex = twist_extra(-135.0, 1, round(t_smile) + 2, arm_r=0.45)
    hero = Char('hero', subdiv=1)
    seated(hero, 'L1', F, base_frame=16, live_base=True, upper='141_16', upper_start=8, upper_bones=rt.ARM_R,
           extra=ex, posture=True, fingers='open', level=2.0)
    hero.face_seq([(1, dict(SMILE_STIFF, mouthSmileLeft=0.6, mouthSmileRight=0.6)),
                   (round(t_smile), dict(SMILE_STIFF, mouthSmileLeft=1.0, mouthSmileRight=1.0, jawOpen=0.12,
                                         eyeWideLeft=0.55, eyeWideRight=0.55))])
    baby = baby_on_lap(F, seed=8, sub=1, clip_start=236)
    babyface = empty('baby_face', baby.head_point(frame=1, up=0.05))
    hero.eyes_at(babyface)
    for f in range(round(t_smile), F[1], 6):        # screams even harder at the grin
        baby.face(f, jawOpen=1.0, mouthStretchLeft=0.7, mouthStretchRight=0.7, eyeBlinkLeft=0.95, eyeBlinkRight=0.95)
    parents_on_bus(F, sub=1, mom_start=190, dad_start=84)
    hp = hero.head_point(frame=n, up=0.03)
    cam = camera((0.35, -4.05, 2.12), hp + Vector((0.05, -0.18, -0.05)), lens=24, fstop=2.8, focus=1.0)
    cam_keys(cam, [(1, Vector((0.36, -4.00, 2.12)), hp + Vector((0.05, -0.20, -0.05)), None),
                   (n, Vector((0.30, -4.10, 2.10)), hp + Vector((0.05, -0.18, -0.05)), None)])
    lib.handheld(cam, seed=5, strength=0.003)
    clear_near_camera(cam, frame=1, max_dist=1.2, only=lambda p: abs(p.x) < 0.5)
    dim_bus(sc, 0.45, 0.45)
    light('AREA', 'key', (0.25, -3.8, 2.6), 20, kelvin(4000), size=0.6, target=hp)
    light('AREA', 'window_fill', (-1.15, -4.2, 2.25), 10, (0.5, 0.65, 1.0), size=0.8, target=hp)
    lib.compositor_bloom(sc)
    sc.view_settings.exposure = -0.3
    sc.frame_start, sc.frame_end = 1, n
    return sc


def shot08():
    """'stops' (B&W) - extreme close-up of the frozen grin; streetlights sweep past; an eye twitches, the smile dies."""
    sc = open_set('bus')
    n = SHOTS['08'][1]
    F = (1, n + 6)
    for st in ('L0', 'L0w'):
        sets.cut_seat(st, back=0.62, front=0.40, half_w=0.30, z1=2.6)
    hero = hero_on_bus(F, lean=1.0, sub=1)
    # wide, unblinking eyes: the whites have to show or the twitch does not read (they went black in B&W)
    frozen = dict(SMILE_STIFF, mouthSmileLeft=0.95, mouthSmileRight=0.95, eyeWideLeft=0.85, eyeWideRight=0.85,
                  cheekSquintLeft=0.2, cheekSquintRight=0.2)
    hero.face_seq([(1, frozen), (9, frozen),
                   (11, dict(frozen, eyeSquintLeft=0.55, cheekSquintLeft=0.6, eyeWideLeft=0.2)), (13, frozen),
                   (16, dict(frozen, eyeSquintLeft=0.6, cheekSquintLeft=0.65, eyeWideLeft=0.15, mouthSmileLeft=0.75)),
                   (18, frozen),
                   (22, dict(frozen, mouthSmileLeft=0.7, mouthSmileRight=0.65)),
                   (30, dict(SMILE_STIFF, mouthSmileLeft=0.0, mouthSmileRight=0.0, mouthStretchLeft=0.05,
                             mouthStretchRight=0.05, cheekSquintLeft=0.0, cheekSquintRight=0.0, eyeWideLeft=0.15,
                             eyeWideRight=0.15, browInnerUp=0.1, browOuterUpLeft=0.0, browOuterUpRight=0.0,
                             mouthDimpleLeft=0.0, mouthDimpleRight=0.0, mouthFrownLeft=0.35, mouthFrownRight=0.35,
                             mouthPressLeft=0.25, mouthPressRight=0.25)),
                   (n + 6, dict(mouthFrownLeft=0.4, mouthFrownRight=0.4, eyeWideLeft=0.1, eyeWideRight=0.1))])
    look = empty('hero_look', hero.head_point(frame=1, up=0.045) + Vector((0.0, 1.0, 0.0)))
    hero.eyes_at(look)
    eye = hero.head_point(frame=1, up=0.045)
    eyes = hero.eyes_point(frame=1)
    tgt = eyes + Vector((0.0, 0, -0.03))
    c0, c1 = eyes + Vector((0.0, 0.30, -0.005)), eyes + Vector((0.0, 0.27, -0.005))
    cam = camera(c0, tgt, lens=40, fstop=2.8, focus=0.30)
    cam_keys(cam, [(1, c0, tgt, None), (n, c1, tgt, None)])
    cam.data.dof.focus_distance = 0.30
    cam.data.dof.keyframe_insert('focus_distance', frame=1)
    cam.data.dof.focus_distance = 0.27
    cam.data.dof.keyframe_insert('focus_distance', frame=n)
    lib.handheld(cam, seed=6, strength=0.0012, rot_strength=0.0012)
    hero_closeup_lights(sc, eye, key=10, rim=22, fill=6)
    # eye light: a small soft source just above the lens fills the sockets and puts catchlights in the eyes
    light('AREA', 'eye_light', eyes + Vector((0.0, 0.42, 0.05)), 0.45, kelvin(5200), size=0.12, target=eyes)
    # streetlights passing outside the window: a hard light sweeping front-to-back across his face
    for i, f0 in enumerate((-6, 12, 30)):
        sl = light('SPOT', f'street_{i}', (-1.05, -2.6, 2.5), 0, kelvin(4200), size=0.05, spot_deg=60, blend=0.4,
                   target=eye)
        for f, y, e in ((f0, -2.6, 0), (f0 + 5, -3.5, 260), (f0 + 10, -4.4, 260), (f0 + 15, -5.3, 0)):
            sl.location = (-1.05, y, 2.5)
            sl.rotation_euler = (eye - sl.location).to_track_quat('-Z', 'Y').to_euler()
            sl.keyframe_insert('location', frame=f)
            sl.keyframe_insert('rotation_euler', frame=f)
            sl.data.energy = e
            sl.data.keyframe_insert('energy', frame=f)
    lib.compositor_bloom(sc)
    sc.view_settings.exposure = -0.3
    sc.frame_start, sc.frame_end = 1, n
    return sc


def shot09():
    """'Then you decide it's the parents' fault' - over his shoulder: dad scrolls, mom chats, the baby wails; his eyes narrow."""
    sc = open_set('bus')
    n = SHOTS['09'][1]
    F = (1, n + 6)
    ex = twist_extra(-135.0, -6, 0)
    hero = Char('hero', subdiv=1)
    seated(hero, 'L1', F, base_frame=16, live_base=True, extra=ex, level=-2.0)
    t_fault = lf('09', 12.24)
    hero.face_seq([(1, dict(SMILE_STIFF, mouthSmileLeft=0.2, mouthSmileRight=0.2)),
                   (round(lf('09', 11.24)), dict(GLARE, eyeSquintLeft=0.3, eyeSquintRight=0.3, browDownLeft=0.4,
                                                 browDownRight=0.4)),
                   (round(t_fault), GLARE),
                   (n + 6, dict(GLARE, eyeSquintLeft=0.8, eyeSquintRight=0.8))])
    baby = baby_on_lap(F, seed=9, sub=1, clip_start=372)
    mom, dad = parents_on_bus(F, sub=1, mom_start=40, dad_start=150)
    momface = empty('mom_face', mom.head_point(frame=1, up=0.05))
    hero.eyes_at(momface)
    hp = hero.head_point(frame=1, up=0.06)
    cam = camera(hp + Vector((0.22, 0.28, 0.12)), (-0.82, -4.85, 1.98), lens=26, fstop=2.8, focus=1.0)
    cam_keys(cam, [(1, hp + Vector((0.24, 0.30, 0.12)), Vector((-0.82, -4.85, 1.98)), None),
                   (n, hp + Vector((0.19, 0.22, 0.10)), Vector((-0.82, -4.86, 1.98)), None)])
    lib.handheld(cam, seed=7, strength=0.002)
    clear_near_camera(cam, frame=1, max_dist=1.0, only=lambda p: abs(p.x) < 0.5)
    dim_bus(sc, 0.4, 0.45)
    light('AREA', 'key', (-0.2, -4.3, 2.7), 18, kelvin(3800), size=0.6, target=(-0.8, -4.8, 1.95))
    light('AREA', 'rim', hp + Vector((0.4, 0.5, 0.4)), 14, kelvin(5600), size=0.4, target=hp)
    lib.compositor_bloom(sc)
    sc.view_settings.exposure = -0.45
    sc.frame_start, sc.frame_end = 1, n
    return sc


def shot10():
    """'so when they get off' - the bus pulls away from the stop: the family... and him, right behind them."""
    sc = open_street()
    n = SHOTS['10'][1]
    F = (1, n + 6)
    Z = sets.WALK_Z
    bus = append_bus()
    # bus already rolling off (front = +Y), accelerating out of frame
    for f in range(F[0], F[1] + 1, 2):
        t = (f - 1) / lib.FPS
        bus.location = (1.75, 3.0 + 5.0 * t + 1.6 * t * t, 0.0)
        bus.keyframe_insert('location', frame=f)
    dad = Char('dad', subdiv=0)
    ground_motion(dad, F, [rt.Layer(clip('142_15'), start=20, lock_xy=True)], start_at=(3.85, -0.65), z=Z, rot_z=180)
    stroller_for(dad, F, z=Z, still=True)
    mom = Char('mom', subdiv=0)
    ground_motion(mom, F, [rt.Layer(clip('79_37'), start=120, lock_xy=True)], start_at=(4.3, 1.0), z=Z, rot_z=150)
    phone_for(mom, 'L', frame=1)
    hero = Char('hero', subdiv=0)
    ground_motion(hero, F, [rt.Layer(clip('142_15'), start=41, hold=True, lock_xy=True)], start_at=(3.9, -1.2),
                  z=Z, rot_z=180)
    hero.face(1, **dict(SMILE_STIFF, mouthSmileLeft=1.0, mouthSmileRight=1.0))
    for c, sd in ((dad, 31), (mom, 32)):
        c.blinks(F[0], F[1], seed=sd)
    cam = camera((-3.0, -2.4, 1.25), (4.0, -0.15, 1.15), lens=48, fstop=4.0, focus=7.4)
    cam_keys(cam, [(1, Vector((-3.0, -2.4, 1.25)), Vector((4.0, -0.05, 1.18)), None),
                   (n, Vector((-2.85, -2.2, 1.24)), Vector((4.0, -0.2, 1.12)), None)])
    lib.handheld(cam, seed=10, strength=0.004)
    light('AREA', 'shelter_light', (4.9, 0.0, Z + 2.35), 60, kelvin(4500), size=1.2, size_y=0.3, rot=(0, 0, 90))
    lib.compositor_bloom(sc, threshold=0.8, mix=-0.6)
    sc.view_settings.exposure = 0.4
    sc.frame_start, sc.frame_end = 1, n
    return sc


def shot11():
    """'you follow them home' - the family walks home; he creeps after them and flattens against a lamppost."""
    sc = open_street()
    n = SHOTS['11'][1]
    F = (1, n + 6)
    Z = sets.WALK_Z
    dad = Char('dad', subdiv=0)
    ground_motion(dad, F, [rt.Layer(clip('07_04'), start=10)], start_at=(4.0, 9.4), z=Z, rot_z=180)
    stroller_for(dad, F, z=Z, ahead=0.76)
    mom = Char('mom', subdiv=0)
    ground_motion(mom, F, [rt.Layer(clip('08_04'), start=30)], start_at=(3.45, 10.0), z=Z, rot_z=180)
    hero = Char('hero', subdiv=0)
    # hunched, creeping walk (armature-space tilt per bone: upper spine leans 30 deg, head stays up)
    creep = {b: axis_rot((1, 0, 0), lambda f, w=w: w) for b, w in (('spine01', 14), ('spine02', 24), ('spine03', 32),
                                                                    ('spine04', 38), ('spine05', 42), ('neck01', 34),
                                                                    ('neck02', 24), ('neck03', 14), ('head', -4))}
    ground_motion(hero, F, [rt.Layer(clip('07_04'), start=40)], end_at=(4.75, 6.9), z=Z, rot_z=180, extra=creep)
    hero.face(1, **dict(SMILE_STIFF, mouthSmileLeft=0.7, mouthSmileRight=0.7, eyeWideLeft=0.6, eyeWideRight=0.6))
    for c, sd in ((dad, 41), (mom, 42)):
        c.blinks(F[0], F[1], seed=sd)
    hp = hero.head_point(frame=n)
    cam = camera((4.2, 1.6, 1.0), (4.6, 10.0, 1.1), lens=30, fstop=4.0, focus=4.4)
    cam_keys(cam, [(1, Vector((4.15, 1.5, 0.95)), Vector((4.45, 10.0, 1.1)), None),
                   (n, Vector((4.25, 2.6, 1.0)), Vector((4.6, 10.0, 1.15)), None)])
    lib.handheld(cam, seed=11, strength=0.004)
    lib.compositor_bloom(sc, threshold=0.8, mix=-0.6)
    sc.view_settings.exposure = 0.4
    sc.frame_start, sc.frame_end = 1, n
    return sc


def bus_exterior(F, street_y0, speed=0.0, hero_face=None, look_at=None):
    """Bus set + the night street around it (bus in the lane by the left sidewalk); hero in the window seat."""
    sc = open_set('bus')
    append_collections(f'{lib.SETS}/street.blend', ('STREET',))
    st = bpy.data.objects['STREET_root']
    st.location = (2.2, street_y0, 0)
    if speed:
        for f in (F[0], F[1]):
            st.location = (2.2, street_y0 - (f - F[0]) * speed / lib.FPS, 0)
            st.keyframe_insert('location', frame=f)
        for fc in lib.fcurves_of(st):
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
    lib.world_hdri(f'{lib.PH}/narrow_moonlit_road/narrow_moonlit_road_2k.hdr', strength=0.3, rot_z=math.radians(120))
    hero = Char('hero', subdiv=1)
    ex = None
    if look_at is not None:          # he stares out of the window, straight at us
        hero.place((sets.SEATS['L1w'][0], sets.SEATS['L1w'][1], sets.BUS_FLOOR), 180)
        bpy.context.view_layer.update()
        ex = turn_head(look_yaw(hero, look_at), -10, 0)
    seated(hero, 'L1w', F, base_frame=16, live_base=True, extra=ex)
    hero.face(1, **(hero_face or dict(SMILE_STIFF, mouthSmileLeft=0.95, mouthSmileRight=0.95)))
    look = empty('hero_look', Vector(look_at) if look_at is not None else
                 hero.head_point(frame=1, up=0.045) + Vector((0.0, 1.0, 0.0)))
    hero.eyes_at(look)
    baby_on_lap(F, seed=12, sub=0, clip_start=300)
    parents_on_bus(F, sub=0, mom_start=100, dad_start=200)
    eyes = hero.eyes_point(frame=1)
    light('AREA', 'face_key', eyes + Vector((-0.12, 0.55, 0.25)), 22, kelvin(4000), size=0.35, target=eyes)
    return sc, hero, eyes


def shot06():
    """'the whole ride' (B&W) - tracking outside the moving bus: the frozen grin in the window, the baby still wailing."""
    n = SHOTS['06'][1]
    F = (1, n + 6)
    sc, hero, eyes = bus_exterior(F, street_y0=-0.35 + 19 * 0.2, speed=6.0, look_at=(-2.5, -3.3, 2.15))
    cam = camera((-2.5, -3.3, 2.15), eyes + Vector((0.0, -0.3, -0.06)), lens=30, fstop=4.0, focus=1.85)
    cam_keys(cam, [(1, Vector((-2.5, -3.25, 2.15)), eyes + Vector((0.0, -0.28, -0.06)), None),
                   (n, Vector((-2.42, -3.45, 2.13)), eyes + Vector((0.0, -0.32, -0.06)), None)])
    lib.handheld(cam, seed=13, strength=0.006, rot_strength=0.003, scale=12)
    lib.compositor_bloom(sc, threshold=0.8, mix=-0.6)
    sc.view_settings.exposure = 0.3
    sc.frame_start, sc.frame_end = 1, n
    return sc


def shot07():
    """'all 40' (B&W) - the bus waits at another stop; the grin hasn't moved."""
    n = SHOTS['07'][1]
    F = (1, n + 6)
    sc, hero, eyes = bus_exterior(F, street_y0=9.0, look_at=(-4.3, -1.9, 1.65))
    r, objs = lib.objv(sets.SHELTER, 'shelter_L', loc=(-2.75, -6.2, sets.WALK_Z), rot=(0, 0, -90))
    light('AREA', 'shelter_light', (-2.75, -6.2, sets.WALK_Z + 2.3), 40, kelvin(4500), size=1.2, size_y=0.3, rot=(0, 0, 90))
    cam = camera((-4.3, -1.9, 1.65), eyes + Vector((0.0, -0.75, -0.2)), lens=38, fstop=5.6, focus=4.2)
    cam_keys(cam, [(1, Vector((-4.3, -1.9, 1.65)), eyes + Vector((0.0, -0.75, -0.2)), None),
                   (n, Vector((-4.15, -2.05, 1.66)), eyes + Vector((0.0, -0.7, -0.18)), None)])
    lib.handheld(cam, seed=14, strength=0.002)
    lib.compositor_bloom(sc, threshold=0.8, mix=-0.6)
    sc.view_settings.exposure = 0.3
    sc.frame_start, sc.frame_end = 1, n
    return sc


# ---------------------------------------------------------------- nursery helpers
MATTRESS = 0.301            # mattress top (crib scaled 1.15)
RAIL = 0.865                # top of the side / end panels
STAND_TOP = 0.551           # nightstand at the crib's foot end
CRIB_X = (1.28, 1.98)       # mattress extents
CRIB_Y = (-0.526, 1.026)
END_Y = -0.548              # foot-end panel
SIDE_X = 1.261              # room-side panel
CRIB_C = Vector((1.63, 0.25, 0.0))
TIRED = dict(eyeBlinkLeft=0.45, eyeBlinkRight=0.45, browInnerUp=0.55, mouthFrownLeft=0.35, mouthFrownRight=0.35,
             jawOpen=0.06, mouthSmileLeft=0.0, mouthSmileRight=0.0, eyeWideLeft=0.0, eyeWideRight=0.0)
CREEPY = dict(SMILE_STIFF, mouthSmileLeft=1.0, mouthSmileRight=1.0, eyeWideLeft=0.8, eyeWideRight=0.8,
              browInnerUp=0.15, browOuterUpLeft=0.6, browOuterUpRight=0.6, jawOpen=0.0)
ASLEEP = dict(eyeBlinkLeft=1.0, eyeBlinkRight=1.0, mouthPucker=0.55, mouthFunnel=0.25, jawOpen=0.08,
              mouthSmileLeft=0.15, mouthSmileRight=0.15, browInnerUp=0.0, eyeWideLeft=0.0, eyeWideRight=0.0)


def open_nursery(shot, hall=0.0):
    sc = open_set('nursery')
    mob = bpy.data.objects['mobile']          # keeps turning across the cuts (angle from the global frame)
    g0, n = SHOTS[shot]
    mob.rotation_mode = 'XYZ'
    for f in (-12, n + 12):
        mob.rotation_euler.z = 0.35 * (g0 + f) / lib.FPS
        mob.keyframe_insert('rotation_euler', index=2, frame=f)
    for fc in lib.fcurves_of(mob):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    bpy.data.objects['hall_light'].data.energy = hall
    return sc


def door_keys(keys, interp='BEZIER'):
    """keys: [(frame, degrees)] ; positive swings the door into the room."""
    h = bpy.data.objects['door_hinge']
    h.rotation_mode = 'XYZ'
    for f, d in keys:
        h.rotation_euler.z = math.radians(d)
        h.keyframe_insert('rotation_euler', index=2, frame=f)
    for fc in lib.fcurves_of(h):
        for kp in fc.keyframe_points:
            kp.interpolation = interp


def focus_keys(cam, keys):
    for f, d in keys:
        cam.data.dof.focus_distance = d
        cam.data.dof.keyframe_insert('focus_distance', frame=f)


def face_frame(ch, frame=None):
    """Eyes midpoint, face-forward and face-up vectors (world)."""
    if frame is not None:
        bpy.context.scene.frame_set(frame)
    pb = ch.arm.pose.bones['head']
    rest = ch.arm.data.bones['head'].matrix_local.to_3x3()
    R = ch.arm.matrix_world.to_3x3().normalized() @ pb.matrix.to_3x3() @ rest.inverted()
    return ch.eyes_point(), (R @ Vector((0, -1, 0))).normalized(), (R @ Vector((0, 0, 1))).normalized()


def limb_rot(bones, axis, deg_fn, extra=None):
    """Same armature-space rotation on every bone of a limb = the limb swings rigidly about its root joint."""
    ex = dict(extra or {})
    for b in bones:
        ex[b] = combine(ex.get(b), axis_rot(axis, deg_fn))
    return ex


def leg_bones(side, parts=('upperleg', 'lowerleg', 'foot', 'toe')):
    return [b for b in rt.ALL if b.endswith('.' + side) and any(p in b for p in parts)]


def arm_bones(side, parts=('upperarm', 'lowerarm', 'wrist')):
    return [b for b in rt.ALL if b.endswith('.' + side) and any(p in b for p in parts)]


def lay_in_crib(ch, rot, center, sink=0.035):
    """Rotate a posed character to lie down and rest the body on the mattress, centred at `center` (xy)."""
    ch.arm.rotation_mode = 'XYZ'
    ch.arm.rotation_euler = rot.to_euler('XYZ')
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    pts = eval_points(ch)
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ch.arm.location += Vector((center[0] - (lo.x + hi.x) / 2, center[1] - (lo.y + hi.y) / 2, MATTRESS - sink - lo.z))
    bpy.context.view_layer.update()
    return lo, hi


def foot_ik(ch, side, frames, path, influence=None):
    """IK a foot along a world path {frame: ankle position}."""
    t = empty(f'{ch.name}_footik_{side}', path[frames[0]])
    for f in frames:
        t.location = path[f]
        t.keyframe_insert('location', frame=f)
    pb = ch.arm.pose.bones[f'lowerleg02.{side}']
    c = pb.constraints.new('IK')
    c.target = t
    c.chain_count = 4
    c.use_tail = True
    c.use_stretch = False
    return t


def smooth01(f, a, b):
    if f <= a:
        return 0.0
    if f >= b:
        return 1.0
    t = (f - a) / (b - a)
    return t * t * (3 - 2 * t)


def nursery_fill(name, loc, target, energy, color=(0.55, 0.66, 1.0), size=0.6):
    return light('AREA', name, loc, energy, color, size=size, target=target)


# ---------------------------------------------------------------- nursery shots
def shot12():
    """'And 3am' - the alarm clock reads 3:00 ... focus racks to the window: his grinning head rises outside."""
    sc = open_nursery('12')
    n = SHOTS['12'][1]
    F = (1, n + 6)
    wx, wy = sets.WINDOW['x'], sets.ROOM['y1']
    cam_pos = Vector((0.02, 1.0, 0.70))
    face = Vector((wx + 0.26, wy + 0.18, 1.12))            # peeks through the open sash, between the sheers
    hero = Char('hero', subdiv=1)
    tilt = {'head': axis_rot((0, 1, 0), lambda f: ramp(f, 16, 30, 0.0, -12.0)),
            'neck02': axis_rot((0, 1, 0), lambda f: ramp(f, 16, 30, 0.0, -5.0))}
    ground_motion(hero, F, [rt.Layer(clip('142_15'), start=41, hold=True, lock_xy=True)],
                  start_at=(face.x, face.y + 0.1), rot_z=0.0, extra=tilt)
    e0 = hero.eyes_point(frame=1)
    hero.arm.location += Vector((face.x - e0.x, face.y - e0.y, 0.0))
    z0 = hero.arm.location.z
    z_lo, z_hi = z0 + (0.60 - e0.z), z0 + (face.z - e0.z)
    for f, z in ((1, z_lo), (5, z_lo), (24, z_hi), (n + 6, z_hi + 0.012)):
        hero.arm.location.z = z
        hero.arm.keyframe_insert('location', index=2, frame=f)
    hero.face(1, **CREEPY)
    hero.eyes_at(empty('hero_look', cam_pos))
    # the clock: face turned to the lens, one tick of the second hand
    clk = bpy.data.objects['alarm_clock']
    d = (cam_pos - clk.matrix_world.translation)
    clk.rotation_euler.z = math.atan2(d.x, -d.y)
    sec = next(o for o in clk.children_recursive if 'second' in o.name)
    sec.rotation_mode = 'XYZ'
    m0 = sec.matrix_basis.copy()
    sec.keyframe_insert('rotation_euler', frame=12)
    sec.matrix_basis = m0 @ Matrix.Rotation(math.radians(6), 4, 'Y')
    sec.keyframe_insert('rotation_euler', frame=14)
    bpy.context.view_layer.update()
    clock_c = clk.matrix_world @ Vector((0, 0, 0.0658))
    cam = camera(cam_pos, Vector((0.56, 2.0, 1.0)), lens=30, fstop=1.8)
    cam_keys(cam, [(1, cam_pos, Vector((0.54, 2.0, 0.98)), None),
                   (n, cam_pos + Vector((0.02, 0.05, 0.01)), Vector((0.58, 2.0, 1.02)), None)])
    bpy.data.objects['window_glow'].data.energy = 8.0
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.3
    d_clock, d_face = (clock_c - cam_pos).length, (face - cam_pos).length
    focus_keys(cam, [(1, d_clock), (9, d_clock), (21, d_face), (n, d_face)])
    lib.handheld(cam, seed=21, strength=0.0015, rot_strength=0.0012)
    # creepy under-light on his face from the room, a little warm light on the clock dial
    nursery_fill('face_under', (wx - 0.05, wy - 0.55, 0.85), face, 10, size=0.3)
    light('AREA', 'clock_light', cam_pos + Vector((-0.12, 0.10, 0.25)), 1.2, kelvin(3200), size=0.15,
          target=clock_c)
    lib.compositor_bloom(sc, threshold=0.85, mix=-0.7)
    sc.view_settings.exposure = 0.2
    sc.frame_start, sc.frame_end = 1, n
    return sc


def shot13():
    """'sneak into the nursery' - from inside the crib, through the bars: the door creaks open, he tiptoes in."""
    sc = open_nursery('13', hall=30.0)
    n = SHOTS['13'][1]
    F = (1, n + 6)
    door_keys([(1, 6), (17, 80), (n + 6, 86)])
    cam_pos = Vector((1.37, -0.22, 0.62))
    hero = Char('hero', subdiv=1)
    L = rt.Layer(clip('139_29'), start=45, speed=1.5)
    ground_motion(hero, F, [L], start_at=(-1.35, -2.85), rot_z=150.0)
    yaw = look_yaw(hero, cam_pos, frame=n)
    ground_motion(hero, F, [L], start_at=(-1.35, -2.85), rot_z=150.0,
                  extra=turn_head(yaw, 10, 30, w_head=1.0, w_neck=0.45))
    hero.face(1, **dict(CREEPY, mouthSmileLeft=0.8, mouthSmileRight=0.8, eyeWideLeft=0.6, eyeWideRight=0.6))
    hero.eyes_at(empty('hero_look', cam_pos))
    door_c = Vector((-1.05, -2.0, 0.98))
    cam = camera(cam_pos, door_c, lens=24, fstop=2.8)
    cam_keys(cam, [(1, cam_pos, door_c, None), (n, cam_pos + Vector((0.0, 0.02, 0.0)), door_c + Vector((0.15, 0.25, 0.0)), None)])
    focus_keys(cam, [(f, (hero.eyes_point(frame=f) - cam_pos).length) for f in (1, 16, 31, n)])
    lib.handheld(cam, seed=22, strength=0.002, rot_strength=0.0015)
    nursery_fill('face_fill', (0.1, -1.1, 1.75), door_c + Vector((0, 0.6, 0.35)), 22, size=0.8)
    lib.compositor_bloom(sc, threshold=0.85, mix=-0.7)
    sc.view_settings.exposure = 0.25
    sc.frame_start, sc.frame_end = 1, n
    return sc


def shot14():
    """'climb into the crib' - from the nightstand at its foot he high-steps over the end rail, into the crib."""
    sc = open_nursery('14')
    n = SHOTS['14'][1]
    F = (1, n + 6)
    frames = list(range(F[0], F[1] + 1))
    hero = Char('hero', subdiv=1)
    L = rt.Layer(clip('113_22'), start=48, speed=1.15)
    ground_motion(hero, F, [L], rot_z=180.0)                # baseline: feet planted on z = 0
    def ankle(side, f):
        sc.frame_set(f)
        return hero.arm.matrix_world @ hero.arm.pose.bones[f'foot.{side}'].head
    A = {s: {f: ankle(s, f) for f in frames} for s in ('L', 'R')}
    fpk = max(frames[:30], key=lambda f: A['L'][f].z)
    shift = Vector((CRIB_C.x - A['L'][fpk].x, END_Y - A['L'][fpk].y, 0.0))
    hero.arm.location += shift
    for s in A:
        for f in frames:
            A[s][f] = A[s][f] + shift
    floor_ank = min(min(A[s][f].z for f in frames) for s in A)
    def air(s, near):
        up = [f for f in frames if A[s][f].z > floor_ank + 0.03]
        a = b = near
        while a - 1 in up:
            a -= 1
        while b + 1 in up:
            b += 1
        return a, b
    aL, bL = air('L', fpk)
    fpr = max([f for f in frames if f > bL], key=lambda f: A['R'][f].z)
    aR, bR = air('R', fpr)
    print(f'STEPS14 L air {aL}-{bL} peak {fpk} | R air {aR}-{bR} peak {fpr}')
    surf = lambda f, a, b: STAND_TOP + (MATTRESS - STAND_TOP) * smooth01(f, a, b)
    for s, (a, b, pk) in (('L', (aL, bL, fpk)), ('R', (aR, bR, fpr))):
        need = RAIL + 0.04 + floor_ank
        lift = max(0.0, need - (surf(pk, a, b) + A[s][pk].z)) + 0.02
        path = {f: A[s][f] + Vector((0, 0, surf(f, a, b) + (lift * math.sin(math.pi * (f - a) / max(1, b - a)) ** 2
                                                          if a <= f <= b else 0.0))) for f in frames}
        foot_ik(hero, s, frames, path)
    z0 = hero.arm.location.z
    for f in frames:
        hero.arm.location.z = z0 + STAND_TOP + (MATTRESS - STAND_TOP) * smooth01(f, bL - 4, bL + 6)
        hero.arm.keyframe_insert('location', index=2, frame=f)
    # hands on the end rail for balance, let go as he steps in
    for side, dx in (('L', -0.22), ('R', 0.22)):
        t = ik_hand(hero, side, (CRIB_C.x + dx, END_Y - 0.02, RAIL + 0.05))
        c = hero.arm.pose.bones[f'lowerarm02.{side}'].constraints[-1]
        for f, v in ((1, 1.0), (bL - 3, 1.0), (bL + 5, 0.0)):
            c.influence = v
            c.keyframe_insert('influence', frame=f)
    hero.face(1, **dict(CREEPY, mouthSmileLeft=0.9, mouthSmileRight=0.9, eyeWideLeft=0.5, eyeWideRight=0.5))
    cam_pos = Vector((0.52, 0.95, 1.55))          # under the mobile, off its line
    tgt = Vector((1.63, -0.52, 1.0))
    cam = camera(cam_pos, tgt, lens=25, fstop=4.0)
    cam_keys(cam, [(1, cam_pos, tgt, None), (n, cam_pos + Vector((0.03, -0.06, -0.02)), tgt + Vector((0, 0.2, -0.05)), None)])
    focus_keys(cam, [(f, (hero.eyes_point(frame=f) - cam_pos).length) for f in (1, n)])
    lib.handheld(cam, seed=23, strength=0.002, rot_strength=0.0015)
    nursery_fill('face_fill', (0.9, 0.6, 1.9), Vector((1.63, -0.7, 1.5)), 18, size=0.7)
    lib.compositor_bloom(sc, threshold=0.85, mix=-0.7)
    sc.view_settings.exposure = 0.25
    sc.frame_start, sc.frame_end = 1, n
    return sc


def tantrum_extras(seed=5, period=8.0):
    """On his back, legs up: kicking legs, fists beating the mattress, head thrown back."""
    ex = {}
    for side, ph in (('L', 0.0), ('R', math.pi)):
        osc = lambda f, ph=ph, k=1.0: math.sin(2 * math.pi * f / period + ph)
        ex = limb_rot(leg_bones(side), (1, 0, 0), lambda f, o=osc: -8.0 + 10.0 * o(f), ex)
        ex = limb_rot(leg_bones(side, ('lowerleg', 'foot', 'toe')), (1, 0, 0),
                      lambda f, o=osc: -25.0 - 22.0 * o(f), ex)
        ex = limb_rot(arm_bones(side), (1, 0, 0), lambda f, o=osc: -55.0 - 35.0 * o(f + 2), ex)
        ex = limb_rot(arm_bones(side, ('lowerarm', 'wrist')), (1, 0, 0), lambda f, o=osc: -25.0, ex)
    return ex


def shot15():
    """'and cry' - through the bars: on his back in the crib, legs kicking, fists pounding, wailing."""
    sc = open_nursery('15')
    n = SHOTS['15'][1]
    F = (1, n + 6)
    hero = Char('hero', subdiv=1)
    ex = tantrum_extras()
    ex['head'] = combine(ex.get('head'), axis_rot((1, 0, 0), lambda f: -6.0 + 5.0 * math.sin(f * 0.9)),
                         axis_rot((0, 0, 1), lambda f: 9.0 * math.sin(f * 0.45)))
    hero.place((0, 0, 0), 0.0)
    hero.motion(F, [rt.Layer(clip('114_05'), start=16, hold=True, lock_xy=True)], extra=ex, fingers='fist', ground=False)
    lay_in_crib(hero, Matrix.Rotation(math.radians(-90), 3, 'X'), (CRIB_C.x, CRIB_C.y + 0.08))
    scream_keys(hero, 1, n + 6, seed=15, period=(9, 14))
    eyes, fwd, up = face_frame(hero, 1)
    # overhead, inside the rails: the wailing face at the top of frame, fists and knees flailing below
    cam_pos = Vector((CRIB_C.x - 0.03, eyes.y - 0.12, eyes.z + 0.62))
    tgt = Vector((CRIB_C.x - 0.03, eyes.y - 0.06, eyes.z - 0.2))
    cam = camera(cam_pos, tgt, lens=22, fstop=2.8)
    cam_keys(cam, [(1, cam_pos, tgt, None), (n, cam_pos + Vector((0.0, 0.02, -0.06)), tgt, None)])
    focus_keys(cam, [(1, (eyes - cam_pos).length), (n, (eyes - cam_pos).length - 0.06)])
    lib.handheld(cam, seed=24, strength=0.003, rot_strength=0.002, scale=14)
    nursery_fill('face_key', eyes + Vector((-0.45, 0.25, 0.7)), eyes, 14, size=0.5)
    light('AREA', 'warm_rim', eyes + Vector((0.45, 0.45, 0.35)), 5, kelvin(2800), size=0.3, target=eyes)
    lib.compositor_bloom(sc, threshold=0.85, mix=-0.7)
    sc.view_settings.exposure = 0.2
    sc.frame_start, sc.frame_end = 1, n
    return sc


def shot16():
    """'until they' - the door bursts open on a blaze of hall light: two exhausted zombies in pyjama-hour daze."""
    sc = open_nursery('16', hall=420.0)
    n = SHOTS['16'][1]
    F = (1, n + 6)
    door_keys([(1, 0), (2, 0), (5, 98), (7, 90), (9, 95), (12, 92), (n + 6, 92)])
    mom = Char('mom', subdiv=1)
    ground_motion(mom, F, [rt.Layer(clip('07_04'), start=30, speed=0.8)], start_at=(-0.98, -2.72), rot_z=180.0)
    dad = Char('dad', subdiv=1)
    ground_motion(dad, F, [rt.Layer(clip('141_13'), start=18, lock_xy=True)], start_at=(-1.36, -3.05), rot_z=185.0)
    mom.face(1, **TIRED)
    mom.face(n, **dict(TIRED, eyeBlinkLeft=0.55, eyeBlinkRight=0.55))
    dad.face_seq([(1, dict(TIRED, jawOpen=0.2)), (8, dict(TIRED, jawOpen=0.85, eyeBlinkLeft=0.9, eyeBlinkRight=0.9,
                                                        mouthFunnel=0.3)),
                  (n + 6, dict(TIRED, jawOpen=0.9, eyeBlinkLeft=1.0, eyeBlinkRight=1.0, mouthFunnel=0.35))])
    cam_pos = Vector((-0.94, -0.25, 1.05))
    door_c = Vector((-1.1, -2.0, 1.30))
    cam = camera(cam_pos, door_c, lens=30, fstop=3.2)
    cam_keys(cam, [(1, cam_pos, door_c, None), (n, cam_pos + Vector((0.0, -0.06, 0.0)), door_c + Vector((0.03, 0.0, 0.0)), None)])
    focus_keys(cam, [(f, (mom.eyes_point(frame=f) - cam_pos).length) for f in (1, n)])
    lib.handheld(cam, seed=25, strength=0.003, rot_strength=0.002)
    nursery_fill('face_fill', (-0.55, -1.0, 1.8), door_c + Vector((0, -0.4, 0.25)), 26, size=0.9)
    lib.compositor_bloom(sc, threshold=0.8, mix=-0.55)
    sc.view_settings.exposure = 0.2
    sc.frame_start, sc.frame_end = 1, n
    return sc


def fetal_extras():
    curl = (('spine01', 6), ('spine02', 10), ('spine03', 14), ('spine04', 16), ('spine05', 16), ('neck01', 12),
            ('neck02', 8), ('neck03', 4), ('head', 0))
    ex = {b: axis_rot((1, 0, 0), lambda f, w=w: w) for b, w in curl}
    breathe = lambda f: 1.4 * math.sin(2 * math.pi * f / 75.0)
    ex['spine05'] = combine(ex['spine05'], axis_rot((1, 0, 0), breathe))
    for side in ('L', 'R'):
        ex = limb_rot(leg_bones(side), (1, 0, 0), lambda f: -28.0, ex)
        ex = limb_rot(leg_bones(side, ('lowerleg', 'foot', 'toe')), (1, 0, 0), lambda f: 32.0, ex)
    ex = limb_rot(arm_bones('R'), (1, 0, 0), lambda f: -75.0, ex)
    return ex


def shot17():
    """'rock me to sleep' - mom rocks the crib, dad dozes on his feet; he sleeps curled up, sucking his thumb."""
    sc = open_nursery('17')
    n = SHOTS['17'][1]
    F = (1, n + 6)
    crib = bpy.data.objects['crib']
    crib.rotation_mode = 'XYZ'
    rock = lambda f: 1.6 * math.sin(2 * math.pi * (f - 1) / 44.0)
    for f in range(F[0] - 8, F[1] + 4, 2):
        crib.rotation_euler.y = math.radians(rock(f))
        crib.keyframe_insert('rotation_euler', index=1, frame=f)
    sc.frame_set(1)
    hero = Char('hero', subdiv=1)
    hero.place((0, 0, 0), 0.0)
    # head turned to his left = face tipped up toward the camera above the rail (he lies on his right side)
    hero.motion(F, [rt.Layer(clip('114_05'), start=16, hold=True, lock_xy=True)],
                extra=turn_head(40.0, 1, 2, start=40.0, w_head=0.6, w_neck=0.4, extra=fetal_extras()),
                fingers={'L': 'thumbsuck', 'R': 'relaxed'}, ground=False)
    R = Matrix.Rotation(math.radians(-90), 3, 'Y') @ Matrix.Rotation(math.radians(-90), 3, 'X')
    lay_in_crib(hero, R, (CRIB_C.x + 0.04, CRIB_C.y + 0.12))
    hero.face(1, **ASLEEP)
    eyes, fwd, up = face_frame(hero, 1)
    mouth = eyes + fwd * 0.03 - up * 0.075
    side = fwd.cross(up).normalized()
    t = ik_hand(hero, 'L', mouth + fwd * 0.05 - up * 0.07 + side * 0.02)
    # walk the wrist target until the thumb tip actually reaches his lips (IK solves the wrist, not the thumb)
    want = mouth + fwd * 0.004
    for _ in range(6):
        sc.frame_set(1)
        tip = hero.arm.matrix_world @ hero.arm.pose.bones['finger1-3.L'].tail
        t.location += (want - tip) * 0.9
    sc.frame_set(1)
    tip = hero.arm.matrix_world @ hero.arm.pose.bones['finger1-3.L'].tail
    print(f'THUMB residual {(want - tip).length * 100:.1f} cm')
    lib.parent_keep(t, crib)
    lib.parent_keep(hero.arm, crib)
    # mom rocks the crib from the room side; dad dozes standing at the head end
    mom = Char('mom', subdiv=1)
    sway = {b: axis_rot((1, 0, 0), lambda f, w=w: 3.0 + w * rock(f)) for b, w in (('spine02', 1.2), ('spine04', 1.5))}
    ground_motion(mom, F, [rt.Layer(clip('142_15'), start=30, hold=True, lock_xy=True)], start_at=(0.92, -0.40),
                  rot_z=90.0, extra=sway)
    for s, dy in (('L', 0.20), ('R', -0.20)):
        tm = ik_hand(mom, s, (SIDE_X - 0.02, -0.40 + dy, RAIL + 0.04))
        lib.parent_keep(tm, crib)
    mom.face(1, **dict(TIRED, eyeBlinkLeft=0.75, eyeBlinkRight=0.75, mouthSmileLeft=0.2, mouthSmileRight=0.2,
                       mouthFrownLeft=0.0, mouthFrownRight=0.0))
    dad = Char('dad', subdiv=1)
    nod = lambda f: ramp(f, 1, 34, 6.0, 30.0) if f < 36 else ramp(f, 36, 41, 30.0, 4.0)
    ground_motion(dad, F, [rt.Layer(clip('142_15'), start=30, hold=True, lock_xy=True)], start_at=(1.62, 1.30),
                  rot_z=0.0, extra={'head': axis_rot((1, 0, 0), nod),
                                    'neck02': axis_rot((1, 0, 0), lambda f: nod(f) * 0.5)})
    dad.face(1, **dict(TIRED, eyeBlinkLeft=1.0, eyeBlinkRight=1.0, jawOpen=0.25))
    dad.face(37, **dict(TIRED, eyeBlinkLeft=0.5, eyeBlinkRight=0.5, jawOpen=0.05, browInnerUp=0.8))
    dad.face(44, **dict(TIRED, eyeBlinkLeft=1.0, eyeBlinkRight=1.0, jawOpen=0.2))
    # wide on the three of them, then a push over the rail onto his sleeping face
    c0, t0 = Vector((-0.50, 0.30, 1.92)), Vector((1.45, 0.28, 0.72))
    c1, t1 = eyes + Vector((-0.62, 0.12, 1.58)), eyes + Vector((0.0, -0.02, 0.0))   # steep enough to clear the rail
    dc = c1 - c0
    cam = camera(c0, t0, lens=22, fstop=3.5)
    cam_keys(cam, [(1, c0, t0, 22), (8, c0 + dc * 0.02, t0, 22), (n, c1, t1, 50)])
    focus_keys(cam, [(1, (eyes - c0).length), (n, (eyes - c0 - dc).length)])
    lib.handheld(cam, seed=26, strength=0.0015, rot_strength=0.001)
    light('AREA', 'warm_key', eyes + Vector((-0.6, -0.5, 0.8)), 10, kelvin(2900), size=0.6, target=eyes)
    lib.compositor_bloom(sc, threshold=0.85, mix=-0.7)
    sc.view_settings.exposure = 0.2
    sc.frame_start, sc.frame_end = 1, n
    return sc


# ---------------------------------------------------------------- main
def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    shot, mode = a[0], a[1]
    sc = globals()[f'shot{shot}']()
    n = SHOTS[shot][1]
    out = f'{lib.RENDER}/shot{shot}'
    if mode == 'save':
        bpy.ops.wm.save_as_mainfile(filepath=f'/opt/work/scenes/shot{shot}.blend')
        return
    if mode == 'stills':
        pct = int(a[2]) if len(a) > 2 else 75
        sc.render.resolution_percentage = pct
        lib.render_frames(sc, f'/opt/work/stills/shot{shot}_{pct}', [1, (n + 1) // 2, n], skip_existing=False)
    elif mode == 'frames':
        f0, f1, st = int(a[2]), int(a[3]), int(a[4])
        pct = int(a[5]) if len(a) > 5 else 50
        sc.render.resolution_percentage = pct
        if len(a) > 6:
            sc.cycles.samples = int(a[6])
        lib.render_frames(sc, f'/opt/work/tests/shot{shot}_{pct}', range(f0, f1 + 1, st), skip_existing=False)
    elif mode == 'all':
        pct = int(a[2]) if len(a) > 2 else 75
        sc.render.resolution_percentage = pct
        lib.render_frames(sc, out, range(1, n + 1))


if __name__ == '__main__':
    main()
