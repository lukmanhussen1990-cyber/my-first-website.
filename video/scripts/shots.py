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


def seat_back(seat):
    """Front surface y of a seat's backrest (low and high) and its top z."""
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


def seated(ch, seat, frames, base='114_05', base_frame=380, upper=None, upper_start=0, upper_speed=1.0,
           upper_bones=None, facing=180, extra=None, fingers='relaxed', live_base=False, feet=True,
           yaw_add=0.0):
    """Seat a character: legs/hips from a real seated mocap frame, optional upper body from another take."""
    ch.place((sets.SEATS[seat][0], sets.SEATS[seat][1], sets.BUS_FLOOR), facing)
    layers = [rt.Layer(clip(base), start=base_frame, hold=not live_base)]
    if upper:
        layers.append(rt.Layer(clip(upper), start=upper_start, speed=upper_speed,
                               bones=upper_bones or rt.UPPER, root=False, yaw_add=yaw_add))
    ch.motion(frames, layers, extra=extra, fingers=fingers)
    seat_fit(ch, seat, frame=frames[0], facing=1 if facing == 180 else -1)
    if feet:
        plant_feet(ch, sets.BUS_FLOOR, frame=frames[0])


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


# ---------------------------------------------------------------- shots
def shot01():
    """'If a baby keeps crying' - hero CU on the bus, baby screams over the seatback by his ear."""
    sc = open_set('bus')
    n = SHOTS['01'][1]
    F = (1, n + 10)
    sets.cut_seat('L0')
    sets.cut_seat('L0w')
    back_low, back_hi, top, rear = seat_back('L1')
    print('L1 backrest', back_low, back_hi, 'top', top, 'rear', rear)
    # hero: seated, winces and leans away from the noise
    hero = Char('hero', subdiv=1)
    lean = lambda f: ramp(f, 6, 16, 0, 9)
    seated(hero, 'L1', F, base_frame=372, live_base=True,
           extra={'head': axis_rot((0, 1, 0), lean), 'neck02': axis_rot((0, 1, 0), lambda f: lean(f) * 0.5)})
    hero.face_seq([(1, dict(browInnerUp=0.15)), (7, dict(eyeSquintLeft=0, eyeSquintRight=0, browDownLeft=0, browDownRight=0)),
                   (12, dict(eyeSquintLeft=0.55, eyeSquintRight=0.75, browDownLeft=0.45, browDownRight=0.55,
                             mouthStretchLeft=0.25, mouthStretchRight=0.35, cheekSquintRight=0.4, noseSneerRight=0.25,
                             eyeBlinkRight=0.25, browInnerUp=0.0))])
    hero.blinks(1, 7, seed=4)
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
    baby.place((BX, rear - 0.17, sets.SEAT_TOP + 0.14), 180)
    fwd = lambda f: 26 + 4 * math.sin(f * 0.5)
    baby.motion(F, [rt.Layer(clip('80_45'), start=60)],
                extra={'spine03': axis_rot((1, 0, 0), lambda f: fwd(f) * 0.5),
                       'spine01': axis_rot((1, 0, 0), lambda f: fwd(f) * 0.5),
                       'head': axis_rot((1, 0, 0), lambda f: -18 + 6 * math.sin(f * 0.9))},
                fingers='soft')
    for s, dx in (('L', 0.10), ('R', -0.10)):
        ik_hand(baby, s, (BX + dx, rear + 0.02, top + 0.02), hand_dir=(0, 1, -0.3), palm=(0, 0, -1))
    scream_keys(baby, 1, F[1])
    # camera: frontal, wide lens close, push-in from soft focus
    eye = hero.head_point(frame=1, up=0.045)
    cam = camera(eye + Vector((0, 0.95, 0.02)), eye, lens=22, fstop=2.0, focus=0.95)
    cam_keys(cam, [(1, eye + Vector((0.0, 0.98, 0.03)), eye + Vector((0, 0, -0.02)), None),
                   (n, eye + Vector((0.0, 0.80, 0.02)), eye + Vector((0, 0, -0.02)), None)])
    cam.data.dof.focus_distance = 0.35
    cam.data.dof.keyframe_insert('focus_distance', frame=1)
    cam.data.dof.focus_distance = 0.92
    cam.data.dof.keyframe_insert('focus_distance', frame=9)
    cam.data.dof.focus_distance = 0.80
    cam.data.dof.keyframe_insert('focus_distance', frame=n)
    lib.handheld(cam, seed=1)
    # face light: soft warm key above-left of camera, cool window fill, rim from behind
    light('AREA', 'key', eye + Vector((-0.35, 0.9, 0.55)), 22, kelvin(4200), size=0.6, target=eye)
    light('AREA', 'rim', eye + Vector((0.45, -0.9, 0.6)), 28, kelvin(5200), size=0.4, target=eye)
    light('AREA', 'window_fill', (-1.15, -4.0, 2.2), 18, (0.55, 0.7, 1.0), size=0.8, target=eye)
    lib.compositor_bloom(sc)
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
        pct = int(a[2]) if len(a) > 2 else 50
        sc.render.resolution_percentage = pct
        lib.render_frames(sc, f'/opt/work/stills/shot{shot}_{pct}', [1, (n + 1) // 2, n], skip_existing=False)
    elif mode == 'frames':
        f0, f1, st = int(a[2]), int(a[3]), int(a[4])
        pct = int(a[5]) if len(a) > 5 else 50
        sc.render.resolution_percentage = pct
        if len(a) > 6:
            sc.eevee.taa_render_samples = int(a[6])
        lib.render_frames(sc, f'/opt/work/tests/shot{shot}_{pct}', range(f0, f1 + 1, st), skip_existing=False)
    elif mode == 'all':
        pct = int(a[2]) if len(a) > 2 else 100
        sc.render.resolution_percentage = pct
        lib.render_frames(sc, out, range(1, n + 1))


if __name__ == '__main__':
    main()
