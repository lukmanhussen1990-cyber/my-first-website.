"""Retarget CMU motion capture (skeleton GLB with CMU joint names) onto the
MPFB 'default' rig of a MakeHuman character.

Method (world-space rotation deltas):
  * every CMU joint's rotation since its T-pose rest is measured in world space;
  * the MakeHuman rest (an A-pose) is re-aimed into the CMU rest pose, limb by
    limb, using two reference directions per limb so twist matches too;
  * each target bone gets  W = yaw @ delta_src @ T_ref ;
  * the hip position is scaled by leg length and the feet are kept on the floor
    while the actor's feet are planted.
Layers let one clip drive some bones and another clip the rest (e.g. seated
legs from one take, arm gesture from another).

    import retarget as rt
    sit = rt.Clip('/opt/assets/mocap/skel/114_05-sitting-in-chair_skeleton.glb')
    phones = rt.Clip('/opt/assets/mocap/skel/80_35-putting-on-headphones_skeleton.glb')
    rt.apply(arm, (1, 64), [rt.Layer(sit, start=400, hold=True),
                            rt.Layer(phones, start=150, bones=rt.UPPER)])
"""
import bpy
import math
import os
from mathutils import Matrix, Quaternion, Vector

SIDES = (('L', 'l'), ('R', 'r'))


def _make_map():
    m = [('root', 'root', None, 0.0),
         ('spine05', 'lowerback', None, 0.0), ('spine04', 'lowerback', 'upperback', 0.5),
         ('spine03', 'upperback', None, 0.0), ('spine02', 'upperback', 'thorax', 0.5),
         ('spine01', 'thorax', None, 0.0),
         ('neck01', 'lowerneck', None, 0.0), ('neck02', 'lowerneck', 'upperneck', 0.5),
         ('neck03', 'upperneck', None, 0.0), ('head', 'head', None, 0.0)]
    for s, c in SIDES:
        m += [(f'clavicle.{s}', f'{c}clavicle', None, 0.0), (f'shoulder01.{s}', f'{c}clavicle', None, 0.0),
              (f'upperarm01.{s}', f'{c}humerus', None, 0.0), (f'upperarm02.{s}', f'{c}humerus', None, 0.0),
              (f'lowerarm01.{s}', f'{c}radius', None, 0.0), (f'lowerarm02.{s}', f'{c}radius', 'TWIST', 0.5),
              (f'wrist.{s}', f'{c}hand', None, 0.0),
              (f'upperleg01.{s}', f'{c}femur', None, 0.0), (f'upperleg02.{s}', f'{c}femur', None, 0.0),
              (f'lowerleg01.{s}', f'{c}tibia', None, 0.0), (f'lowerleg02.{s}', f'{c}tibia', None, 0.0),
              (f'foot.{s}', f'{c}foot', None, 0.0)]
    return m


MAP = _make_map()
ALL = {t for t, *_ in MAP}
ROOT = {'root'}
SPINE = {'spine05', 'spine04', 'spine03', 'spine02', 'spine01'}
NECK = {'neck01', 'neck02', 'neck03', 'head'}
ARM_L = {t for t in ALL if t.endswith('.L') and any(k in t for k in ('clavicle', 'shoulder', 'arm', 'wrist'))}
ARM_R = {t for t in ALL if t.endswith('.R') and any(k in t for k in ('clavicle', 'shoulder', 'arm', 'wrist'))}
LEGS = {t for t in ALL if any(k in t for k in ('upperleg', 'lowerleg', 'foot'))}
UPPER = SPINE | NECK | ARM_L | ARM_R
ARMS = ARM_L | ARM_R


def _align_specs():
    """target bone -> ((tgt_from, tgt_to), (src_from, src_to), secondary-kind)."""
    a = {}
    for s, c in SIDES:
        cl = ((f'clavicle.{s}', f'upperarm01.{s}'), (f'{c}clavicle', f'{c}humerus'), None)
        up = ((f'upperarm01.{s}', f'lowerarm01.{s}'), (f'{c}humerus', f'{c}radius'), 'elbow')
        lo = ((f'lowerarm01.{s}', f'wrist.{s}'), (f'{c}radius', f'{c}wrist'), 'hand')
        hd = ((f'wrist.{s}', f'finger3-1.{s}'), (f'{c}hand', f'{c}fingers'), 'hand')
        th = ((f'upperleg01.{s}', f'lowerleg01.{s}'), (f'{c}femur', f'{c}tibia'), 'back')
        sh = ((f'lowerleg01.{s}', f'foot.{s}'), (f'{c}tibia', f'{c}foot'), 'back')
        ft = ((f'foot.{s}', f'toe3-1.{s}'), (f'{c}foot', f'{c}toes'), 'up')
        a.update({f'clavicle.{s}': cl, f'shoulder01.{s}': cl, f'upperarm01.{s}': up, f'upperarm02.{s}': up,
                  f'lowerarm01.{s}': lo, f'lowerarm02.{s}': lo, f'wrist.{s}': hd,
                  f'upperleg01.{s}': th, f'upperleg02.{s}': th, f'lowerleg01.{s}': sh, f'lowerleg02.{s}': sh,
                  f'foot.{s}': ft})
    return a


ALIGN = _align_specs()


# ---------------------------------------------------------------- utilities
def action_fcurves(act):
    out = []
    try:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    except AttributeError:
        pass
    return out or list(act.fcurves)


def new_action(obj, name):
    """Empty action assigned to obj; returns an object with .fcurves.new()."""
    act = bpy.data.actions.new(name)
    obj.animation_data_create()
    try:
        slot = act.slots.new(id_type='OBJECT', name=obj.name)
        layer = act.layers.new('Layer')
        strip = layer.strips.new(type='KEYFRAME')
        cb = strip.channelbag(slot, ensure=True)
        obj.animation_data.action = act
        obj.animation_data.action_slot = slot
        return act, cb
    except (AttributeError, TypeError):
        obj.animation_data.action = act
        return act, act


def write_curve(cb, path, idx, frames, values, interp=1):
    fc = cb.fcurves.new(path, index=idx)
    n = len(frames)
    fc.keyframe_points.add(n)
    co = [0.0] * (2 * n)
    co[0::2] = frames
    co[1::2] = values
    fc.keyframe_points.foreach_set('co', co)
    fc.keyframe_points.foreach_set('interpolation', [interp] * n)
    fc.update()
    return fc


def hierarchy(bones):
    order, todo = [], [b for b in bones if b.parent is None]
    while todo:
        b = todo.pop(0)
        order.append(b.name)
        todo.extend(b.children)
    return order


def frame_from(primary, secondary):
    y = primary.normalized()
    x = secondary - y * secondary.dot(y)
    if x.length < 1e-6:
        x = Vector((1, 0, 0)) if abs(y.x) < 0.9 else Vector((0, 0, 1))
        x = x - y * x.dot(y)
    x.normalize()
    z = x.cross(y)
    m = Matrix((x, y, z)).transposed()   # columns x, y, z
    return m


def twist_about(q, axis, frac):
    """Twist part of rotation q about unit axis, scaled by frac."""
    r = Vector((q.x, q.y, q.z))
    p = axis * r.dot(axis)
    tw = Quaternion((q.w, p.x, p.y, p.z))
    if tw.magnitude < 1e-9:
        return Quaternion()
    tw.normalize()
    if tw.w < 0:
        tw.negate()
    ang = 2.0 * math.acos(max(-1.0, min(1.0, tw.w)))
    ax = Vector((tw.x, tw.y, tw.z))
    if ax.length < 1e-9:
        return Quaternion()
    return Quaternion(ax.normalized(), ang * frac)


def yaw_quat(angle):
    return Quaternion((0, 0, 1), angle)


# ---------------------------------------------------------------- source clip
class Clip:
    """A CMU skeleton GLB sampled to world-space joint rotations per frame."""

    def __init__(self, path, fps=30, smooth=1):
        sc = bpy.context.scene
        old = (sc.render.fps, sc.render.fps_base)
        sc.render.fps, sc.render.fps_base = fps, 1.0
        before_o, before_a = set(bpy.data.objects), set(bpy.data.actions)
        bpy.ops.import_scene.gltf(filepath=path)
        new = [o for o in bpy.data.objects if o not in before_o]
        arm = [o for o in new if o.type == 'ARMATURE'][0]
        act = arm.animation_data.action
        self.name = os.path.basename(path).replace('_skeleton.glb', '')
        mw = arm.matrix_world.copy()
        bones = arm.data.bones
        self.order = hierarchy(bones)
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in bones}
        rel = {}
        for b in bones:
            rel[b.name] = (b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local.copy()
        curves = {}
        for fc in action_fcurves(act):
            dp = fc.data_path
            if not dp.startswith('pose.bones["'):
                continue
            bn = dp.split('"')[1]
            prop = dp.rsplit('.', 1)[1]
            curves[(bn, prop, fc.array_index)] = fc
        fr = act.frame_range
        self.f0, self.f1 = int(math.floor(fr[0])), int(math.ceil(fr[1]))
        self.rest_rot = {b.name: (mw @ b.matrix_local).to_quaternion() for b in bones}
        self.rest_pos = {b.name: (mw @ b.matrix_local).translation.copy() for b in bones}
        self.rot = {n: [] for n in self.order}
        self.pos = {n: [] for n in self.order}
        for f in range(self.f0, self.f1 + 1):
            M = {}
            for n in self.order:
                def cv(prop, i, d):
                    c = curves.get((n, prop, i))
                    return c.evaluate(f) if c else d
                loc = Vector((cv('location', 0, 0), cv('location', 1, 0), cv('location', 2, 0)))
                q = Quaternion((cv('rotation_quaternion', 0, 1), cv('rotation_quaternion', 1, 0),
                                cv('rotation_quaternion', 2, 0), cv('rotation_quaternion', 3, 0)))
                q.normalize()
                basis = Matrix.Translation(loc) @ q.to_matrix().to_4x4()
                p = self.parent[n]
                M[n] = (M[p] @ rel[n] @ basis) if p else (rel[n] @ basis)
                W = mw @ M[n]
                self.rot[n].append(W.to_quaternion())
                self.pos[n].append(W.translation.copy())
        for o in new:
            bpy.data.objects.remove(o, do_unlink=True)
        for a in set(bpy.data.actions) - before_a:
            bpy.data.actions.remove(a)
        sc.render.fps, sc.render.fps_base = old
        if smooth:
            self._smooth(smooth)
        # contact reference: lowest foot point distribution
        lows = [min(self.pos[b][i].z for b in ('lfoot', 'rfoot', 'ltoes', 'rtoes')) for i in range(self.nframes)]
        s = sorted(lows)
        self.floor = s[max(0, int(len(s) * 0.05))]
        self.lows = lows
        self.leg = ((self.rest_pos['lfemur'] - self.rest_pos['ltibia']).length +
                    (self.rest_pos['ltibia'] - self.rest_pos['lfoot']).length)

    @property
    def nframes(self):
        return self.f1 - self.f0 + 1

    def _smooth(self, r):
        for n in self.order:
            src = self.rot[n]
            out = []
            for i in range(len(src)):
                acc = Quaternion((0, 0, 0, 0))
                ref = src[i]
                for j in range(max(0, i - r), min(len(src), i + r + 1)):
                    q = src[j]
                    w = 1.0 if j == i else 0.5
                    if ref.dot(q) < 0:
                        q = -q
                    acc = Quaternion((acc.w + w * q.w, acc.x + w * q.x, acc.y + w * q.y, acc.z + w * q.z))
                acc.normalize()
                out.append(acc)
            self.rot[n] = out

    def _idx(self, f):
        x = min(max(f, self.f0), self.f1) - self.f0
        i0 = int(math.floor(x))
        i1 = min(i0 + 1, self.nframes - 1)
        return i0, i1, x - i0

    def q(self, bone, f):
        i0, i1, t = self._idx(f)
        a, b = self.rot[bone][i0], self.rot[bone][i1]
        return a.slerp(b, t) if t > 1e-6 else a.copy()

    def p(self, bone, f):
        i0, i1, t = self._idx(f)
        return self.pos[bone][i0].lerp(self.pos[bone][i1], t)

    def delta(self, bone, f):
        return self.q(bone, f) @ self.rest_rot[bone].inverted()

    def low(self, f):
        i0, i1, t = self._idx(f)
        return self.lows[i0] * (1 - t) + self.lows[i1] * t

    def heading(self, f):
        """Yaw angle (rad) that turns the actor at frame f to face -Y."""
        fwd = self.delta('root', f) @ Vector((0, -1, 0))
        a = math.atan2(fwd.y, fwd.x)
        return -math.pi / 2 - a


class Layer:
    def __init__(self, clip, start=None, speed=1.0, bones=None, hold=False, yaw='auto', yaw_add=0.0,
                 root=True, lock_xy=False):
        self.clip = clip
        self.start = clip.f0 if start is None else start
        self.speed = speed
        self.bones = ALL if bones is None else set(bones)
        self.hold = hold
        self.root = root            # may drive the hip position
        self.lock_xy = lock_xy
        yaw0 = clip.heading(self.start) if yaw == 'auto' else (yaw or 0.0)
        self.yaw = yaw_quat(yaw0 + yaw_add)

    def sf(self, tf, f0):
        return self.start if self.hold else self.start + (tf - f0) * self.speed


# ---------------------------------------------------------------- target
class Target:
    def __init__(self, arm):
        self.arm = arm
        bones = arm.data.bones
        self.order = hierarchy(bones)
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in bones}
        self.rest = {b.name: b.matrix_local.copy() for b in bones}
        self.rel = {b.name: ((b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local.copy())
                    for b in bones}
        self.head = {b.name: b.head_local.copy() for b in bones}
        self.leg = ((self.head['upperleg01.L'] - self.head['lowerleg01.L']).length +
                    (self.head['lowerleg01.L'] - self.head['foot.L']).length)
        self._tref = {}
        for pb in arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'

    def secondary(self, kind, bone, side_tgt):
        H = self.head
        s = bone.rsplit('.', 1)[-1] if '.' in bone else 'L'
        if kind == 'elbow':
            up = H[f'lowerarm01.{s}'] - H[f'upperarm01.{s}']
            fo = H[f'wrist.{s}'] - H[f'lowerarm01.{s}']
            return fo - up.normalized() * fo.dot(up.normalized())
        if kind == 'hand':
            return H[f'finger2-1.{s}'] - H[f'finger5-1.{s}']
        if kind == 'back':
            return Vector((0, 1, 0))
        if kind == 'up':
            return Vector((0, 0, 1))
        return None

    def tref(self, clip):
        key = clip.name
        if key in self._tref:
            return self._tref[key]
        T = {}
        for t, *_ in MAP:
            rest_q = self.rest[t].to_quaternion()
            spec = ALIGN.get(t)
            if not spec:
                T[t] = rest_q
                continue
            (ta, tb), (sa, sb), kind = spec
            tdir = self.head[tb] - self.head[ta]
            sdir = clip.rest_pos[sb] - clip.rest_pos[sa]
            if kind is None:
                R = tdir.rotation_difference(sdir)
            else:
                tsec = self.secondary(kind, t, True)
                c = 'l' if t.endswith('.L') else 'r'
                if kind == 'elbow':
                    ssec = Vector((0, -1, 0))
                elif kind == 'hand':
                    ssec = clip.rest_pos[f'{c}thumb_end'] - clip.rest_pos[f'{c}thumb']
                else:
                    ssec = tsec
                R = (frame_from(sdir, ssec) @ frame_from(tdir, tsec).transposed()).to_quaternion()
            T[t] = R @ rest_q
        self._tref[key] = T
        return T


# ---------------------------------------------------------------- hands
FINGER_PRESETS = {
    # per finger (index..pinky): (seg1, seg2, seg3) curl degrees ; thumb (seg1, seg2, seg3)
    'open': ([(0, 0, 0)] * 4, (0, 0, 0)),
    'relaxed': ([(10, 14, 8), (14, 18, 10), (18, 22, 12), (22, 26, 14)], (4, 8, 8)),
    'soft': ([(22, 30, 18), (26, 34, 20), (30, 38, 22), (34, 40, 24)], (8, 14, 12)),
    'hold': ([(38, 48, 26), (44, 52, 28), (48, 56, 30), (52, 58, 30)], (14, 22, 18)),
    'fist': ([(72, 96, 62), (76, 98, 64), (80, 98, 64), (84, 96, 62)], (24, 36, 30)),
    'point': ([(4, 4, 2), (78, 98, 64), (82, 98, 64), (86, 96, 62)], (24, 36, 30)),
    'thumbsuck': ([(46, 60, 32), (60, 80, 44), (70, 90, 52), (76, 92, 54)], (-10, 6, 4)),
}


def finger_bases(tgt, side, preset):
    """Local basis quaternions for finger bones of one hand for a preset."""
    H = tgt.head
    s = side
    hand_dir = (H[f'finger3-1.{s}'] - H[f'wrist.{s}']).normalized()
    thumb_side = (H[f'finger2-1.{s}'] - H[f'finger5-1.{s}']).normalized()
    palm = hand_dir.cross(thumb_side) if s == 'L' else thumb_side.cross(hand_dir)
    palm.normalize()
    fingers, thumb = FINGER_PRESETS[preset]
    out = {}
    for fi, curls in zip((2, 3, 4, 5), fingers):
        for seg, ang in zip((1, 2, 3), curls):
            b = f'finger{fi}-{seg}.{s}'
            if b not in tgt.rest:
                continue
            tail = f'finger{fi}-{seg + 1}.{s}' if seg < 3 else None
            d = (H[tail] - H[b]) if tail else (H[b] - H[f'finger{fi}-{seg - 1}.{s}'])
            axis = d.normalized().cross(palm).normalized()
            rq = tgt.rest[b].to_quaternion()
            wq = Quaternion(axis, math.radians(ang))
            out[b] = rq.inverted() @ wq @ rq
    # thumb curls across the palm toward the pinky side
    for seg, ang in zip((1, 2, 3), thumb):
        b = f'finger1-{seg}.{s}'
        if b not in tgt.rest:
            continue
        tail = f'finger1-{seg + 1}.{s}' if seg < 3 else None
        d = (H[tail] - H[b]) if tail else (H[b] - H[f'finger1-{seg - 1}.{s}'])
        axis = d.normalized().cross(palm).normalized()
        rq = tgt.rest[b].to_quaternion()
        out[b] = rq.inverted() @ Quaternion(axis, math.radians(ang)) @ rq
    return out


# ---------------------------------------------------------------- main
def apply(arm, frames, layers, fingers='relaxed', ground=True, extra=None, root_offset=(0, 0, 0),
          name=None, ground_mode='contact'):
    """Bake retargeted motion on arm for target frames [f0, f1].

    layers: list of Layer, later layers override earlier ones for their bones.
    fingers: preset name, or {'L': preset_or_[(frame, preset)...], 'R': ...}.
    extra: {bone: fn(frame) -> Quaternion} extra world rotation (armature space) applied on top.
    root_offset: added to the hip position (armature space).
    ground: keep planted feet on z=0 ('contact') or only apply one global offset ('global').
    """
    assert arm.matrix_world.is_identity or True
    tgt = Target(arm)
    f0, f1 = frames
    tfs = list(range(f0, f1 + 1))
    extra = extra or {}
    owner = {}
    for t, *_ in MAP:
        for L in layers:
            if t in L.bones:
                owner[t] = L
    root_layer = None
    for L in layers:
        if L.root and 'root' in L.bones:
            root_layer = L
    if root_layer is None:
        root_layer = layers[0]
    rl = root_layer
    k = tgt.leg / rl.clip.leg
    trefs = {id(L): tgt.tref(L.clip) for L in layers}
    rest_root = tgt.head['root']
    root_off = Vector(root_offset)
    mapped = [m for m in MAP if m[0] in owner]
    mapped_names = {m[0] for m in mapped}
    feet_pts = [('foot.L', 'toe3-1.L'), ('foot.R', 'toe3-1.R')]
    rest_low = {b: tgt.head[b].z for pair in feet_pts for b in pair}
    res_rot = {t: [] for t in mapped_names}
    res_root_M = []
    lows, contacts = [], []
    for tf in tfs:
        W = {}
        for t, sa, sb, w in mapped:
            L = owner[t]
            sf = L.sf(tf, f0)
            c = L.clip
            D = c.delta(sa, sf)
            if sb == 'TWIST':
                side = 'l' if t.endswith('.L') else 'r'
                Dh = c.delta(f'{side}hand', sf)
                axis = (D @ (c.rest_pos[f'{side}wrist'] - c.rest_pos[f'{side}radius'])).normalized()
                D = twist_about(Dh @ D.inverted(), axis, w) @ D
            elif sb:
                D = D.slerp(c.delta(sb, sf), w)
            q = L.yaw @ D @ trefs[id(L)][t]
            if t in extra:
                q = extra[t](tf) @ q
            W[t] = q
        # hip position from the root layer
        sf = rl.sf(tf, f0)
        c = rl.clip
        d = (c.p('root', sf) - c.p('root', rl.start)) * k
        d = rl.yaw @ d
        pos = Vector((rest_root.x + (0 if rl.lock_xy else d.x),
                      rest_root.y + (0 if rl.lock_xy else d.y),
                      rest_root.z + (c.p('root', sf).z - c.rest_pos['root'].z) * k)) + root_off
        # forward kinematics
        M = {}
        for n in tgt.order:
            p = tgt.parent[n]
            base = (M[p] @ tgt.rel[n]) if p else tgt.rest[n]
            if n in W:
                Mb = Matrix.Translation(pos if n == 'root' else base.translation) @ W[n].to_matrix().to_4x4()
                res_rot[n].append((base.inverted() @ Mb).to_quaternion())
                if n == 'root':
                    res_root_M.append(Mb)
            else:
                Mb = base
                if n == 'root':
                    res_root_M.append(Mb)
            M[n] = Mb
        low = min(M[b].translation.z - rest_low[b] for pair in feet_pts for b in pair)
        lows.append(low)
        contacts.append(max(0.0, min(1.0, 1.0 - (c.low(sf) - c.floor) / 0.05)))
    # ground offsets
    offs = [0.0] * len(tfs)
    if ground:
        cl = [-lw for lw, ct in zip(lows, contacts) if ct > 0.5]
        g = sorted(cl)[len(cl) // 2] if cl else -min(lows)
        if ground_mode == 'contact':
            raw = [ct * (-lw) + (1 - ct) * g for lw, ct in zip(lows, contacts)]
            r = 3
            offs = [sum(raw[max(0, i - r):i + r + 1]) / len(raw[max(0, i - r):i + r + 1]) for i in range(len(raw))]
        else:
            offs = [g] * len(tfs)
    # write action
    act, cb = new_action(arm, name or f'{arm.name}_{layers[-1].clip.name}')
    for t in mapped_names:
        qs = res_rot[t]
        for i in range(1, len(qs)):
            if qs[i].dot(qs[i - 1]) < 0:
                qs[i].negate()
        path = f'pose.bones["{t}"].rotation_quaternion'
        for ci in range(4):
            write_curve(cb, path, ci, tfs, [q[ci] for q in qs])
    # root location (bone-local) with ground offset
    rest_inv = tgt.rest['root'].inverted()
    locs = []
    for Mb, dz in zip(res_root_M, offs):
        Mb = Mb.copy()
        Mb.translation.z += dz
        locs.append((rest_inv @ Mb).translation)
    for ci in range(3):
        write_curve(cb, 'pose.bones["root"].location', ci, tfs, [l[ci] for l in locs])
    # fingers
    set_fingers(arm, tgt, fingers, cb, f0)
    return act


def set_fingers(arm, tgt, fingers, cb, f0):
    if isinstance(fingers, str):
        fingers = {'L': fingers, 'R': fingers}
    for side in ('L', 'R'):
        spec = fingers.get(side, 'relaxed')
        keys = [(f0, spec)] if isinstance(spec, str) else list(spec)
        per_bone = {}
        for fr, preset in keys:
            for b, q in finger_bases(tgt, side, preset).items():
                per_bone.setdefault(b, []).append((fr, q))
        for b, kq in per_bone.items():
            path = f'pose.bones["{b}"].rotation_quaternion'
            frs = [fr for fr, _ in kq]
            for ci in range(4):
                write_curve(cb, path, ci, frs, [q[ci] for _, q in kq], interp=2)


def pose_static(arm, layer_specs, frame=1, **kw):
    """Convenience: bake a single-frame pose."""
    return apply(arm, (frame, frame), layer_specs, **kw)
