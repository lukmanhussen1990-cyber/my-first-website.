"""Writes SCP-096's animations: standing, shuffling, screaming behind its hands, hunting, crying on the floor."""
import json
import math
import sys

import numpy as np

import build_scp096
from modelkit import Pose, nearest_euler, rot_matrix

PALM_R, PALM_L = np.array((3.45, 8.7, 0.0)), np.array((-3.45, 8.7, 0.0))      # inner side of the hand
THIGH, SHIN, ANKLE = 9.3, 8.8, 1.3
R = rot_matrix


def pitch(m):
    return math.degrees(math.atan2(m[2][1], m[1][1]))


def stand(pose, right=(0.0, 0.0, 0.0), left=(0.0, 0.0, 0.0)):
    """Bends the legs so that each foot is at (height, distance behind the body, foot pitch)."""
    m, t = pose.world('hips')
    for side, (up, back, tilt) in (('r', right), ('l', left)):
        hip = m @ pose.model.bones[f'leg_{side}'][0] + t
        ankle = np.array((up + ANKLE, back + 0.2))
        dy, dz = hip[1] - ankle[0], hip[2] - ankle[1]
        d = min(math.hypot(dy, dz), (THIGH + SHIN) * 0.9995)
        aim = math.atan2(dz, dy)
        thigh = aim + math.acos(max(-1, min(1, (THIGH ** 2 + d ** 2 - SHIN ** 2) / (2 * THIGH * d))))
        shin = aim - math.acos(max(-1, min(1, (SHIN ** 2 + d ** 2 - THIGH ** 2) / (2 * SHIN * d))))
        thigh, shin = math.degrees(thigh), math.degrees(shin)
        sx = 1 if side == 'r' else -1
        old = pose.rot.get(f'leg_{side}', (0, 0, 0))
        pose.rot[f'leg_{side}'] = (thigh - pitch(m), old[1], old[2])
        pose.rot[f'shin_{side}'] = (shin - thigh, 0, 0)
        pose.rot[f'foot_{side}'] = (tilt - shin, 0, 0)
    return pose


def body(model, y=0.0, z=0.0, hips=0, spine=0, chest=0, neck=0, head=0, turn=0, roll=0, jaw=0):
    """Leans are in degrees, positive = forwards."""
    p = Pose(model)
    p.set('root', None, (0, y, z)).set('hips', (-hips, 0, 0))
    p.set('spine', (-spine, turn * 0.4, roll * 0.5)).set('chest', (-chest, turn * 0.6, roll * 0.5))
    p.set('neck', (-neck, 0, 0)).set('head', (-head, 0, 0))
    p.set('jaw', (-20 * jaw, 0, 0), (0, -1.95 * jaw, -0.2 * jaw))          # jaw: 0 shut .. 1 unhinged
    return p


def lean(pose, bone):
    return pitch(pose.world(bone)[0])


def hang(pose, forward=0, out=5, elbow=12, curl=10):
    """Arms dangling straight down whatever the body does. forward/elbow may be (right, left) pairs."""
    pair = lambda v: v if isinstance(v, tuple) else (v, v)
    tilt = lean(pose, 'chest')
    for side, s, i in (('r', 1, 0), ('l', -1, 1)):
        pose.set(f'arm_{side}', (-tilt + pair(forward)[i], 0, pair(out)[i] * s))
        pose.set(f'forearm_{side}', (pair(elbow)[i], 0, 0))
        pose.set(f'hand_{side}', (4, 0, 0)).set(f'fingers_{side}', (0, 0, -pair(curl)[i] * s))
    return pose


def cover_face(pose, spread=1.05, height=35.2, gap=3.45):
    """Both palms flat on the face, fingers up over the eyes."""
    m, _ = pose.world('head')
    miss = 0
    for side, s, palm in (('r', 1, PALM_R), ('l', -1, PALM_L)):
        flat = np.array(((0, 0, -s), (0, -1, 0), (-s, 0, 0)), float)        # palm on the face, fingers up
        turn = m @ R(8, 0, 13 * s) @ flat
        target = pose.point('head', (spread * s, height, -gap))
        chest, t = pose.world('chest')
        pole = chest @ np.array((9.0 * s, 20.0, -9.0)) + t
        miss = max(miss, pose.reach(f'arm_{side}', f'forearm_{side}', f'hand_{side}', palm, target, turn, pole))
        pose.set(f'fingers_{side}', (0, 0, -6 * s))
    if miss > 0.3: print('  hands miss the face by %.2f' % miss)
    return pose


# --------------------------------------------------------------------------- poses
def docile(model):
    p = body(model, y=-0.35, hips=3, spine=9, chest=12, neck=10, head=-4)
    hang(p, forward=(2, 4), out=(3, 4), elbow=(7, 10))
    return stand(p, (0, -0.8, 0), (0, 0.9, 0))


def sitting(model, rock=0.0, sob=0.0):
    p = body(model, y=-17.3, z=2.0, hips=6 + rock, spine=16 + sob, chest=16 + sob, neck=14, head=8)
    cover_face(p)
    p.set('leg_r', (0, -9, 0)).set('leg_l', (0, 9, 0))
    return stand(p, (0, -9.4, 0), (0, -8.6, 0))


def run_pose(model, phase):
    """One moment of the sprint. phase in 0..1, right foot lands at 0."""
    a = 2 * math.pi * phase
    bounce = -3.9 + 0.7 * math.cos(2 * a + 0.9)
    p = body(model, y=bounce, z=1.5, hips=22, spine=15 + 2 * math.sin(2 * a), chest=15, neck=-12, head=-33, turn=12 * math.cos(a), jaw=0.92 + 0.08 * math.cos(2 * a))
    tilt = lean(p, 'chest')
    for side, s, shift in (('r', 1, math.pi), ('l', -1, 0.0)):
        swing = math.cos(a + shift)
        p.set(f'arm_{side}', (-tilt + 30 + 52 * swing, 0, s * (14 + 4 * swing)))
        p.set(f'forearm_{side}', (46 + 24 * swing, 0, 0)).set(f'hand_{side}', (-14 - 16 * swing, 0, 0)).set(f'fingers_{side}', (0, 0, -26 * s))

    def foot(t):
        t %= 1.0
        if t < 0.38:                                  # on the ground, sliding back under the body
            k = t / 0.38
            return max(0.0, 2.2 * (k - 0.75) * 4 * 0.5), -8.5 + 19 * k, -max(0, k - 0.55) * 80
        k = (t - 0.38) / 0.62                         # swinging forward
        return 1.0 + 6.8 * math.sin(math.pi * k) ** 0.9 * (1 - 0.35 * k), 10.5 - 19 * (k * k * (3 - 2 * k)), -36 * (1 - k) + 10 * k
    return stand(p, foot(phase), foot(phase + 0.5))


def distress_keys(model):
    keys = [(0.0, docile(model))]
    p = body(model, y=-0.2, z=0.6, hips=-3, spine=-6, chest=-6, neck=2, head=6, jaw=0.08)
    hang(p, forward=26, out=16, elbow=62, curl=30); keys.append((0.35, stand(p, (0, -1.5, 0), (0, 1.8, 0))))
    for t, low, extra, roll in ((0.9, 1.2, 0, 0), (1.5, 1.8, 6, 4), (2.1, 2.4, 1, -4), (2.7, 3.2, 8, 5), (3.3, 4.0, 3, -5), (3.9, 5.0, 10, 4), (4.5, 6.2, 14, 0)):
        p = body(model, y=-low, z=1.0, hips=8 + extra * 0.3, spine=14 + extra * 0.5, chest=14 + extra * 0.5, neck=12, head=8, roll=roll, jaw=0.06)
        cover_face(p); keys.append((t, stand(p, (0, -1.6, 0), (0, 2.0, 0))))
    # tears the hands away and screams
    p = body(model, y=-1.6, z=1.0, hips=-4, spine=-8, chest=-8, neck=-6, head=-18, jaw=0.95)
    hang(p, forward=(-20, -14), out=34, elbow=36, curl=36); keys.append((4.85, stand(p, (0, -3.0, 0), (0, 3.2, 0))))
    p = body(model, y=-2.0, z=0.8, hips=2, spine=-4, chest=-4, neck=4, head=-24, turn=6, jaw=1.1)
    hang(p, forward=(-26, -20), out=40, elbow=42, curl=40); keys.append((5.45, stand(p, (0, -3.0, 0), (0, 3.2, 0))))
    p = run_pose(model, 0.0); keys.append((6.0, p))
    return keys


# --------------------------------------------------------------------------- writing
MAW = {'closed': [0.9, 0.02, 0.9], 'open': [1, 1, 1]}


def channels(keys, loop=False):
    """Turns [(time, pose), ...] into Bedrock bone channels."""
    out = {}
    model = keys[0][1].model
    for bone in model.bones:
        rot, pos, last = {}, {}, None
        for t, p in keys:
            r = p.rot.get(bone, (0, 0, 0))
            if last is not None: r = nearest_euler(r, last)
            last = r
            rot[t] = Pose.file_rot(r)
            pos[t] = Pose.file_pos(p.pos.get(bone, (0, 0, 0)))
        entry = {}
        for name, ch, eps in (('rotation', rot, 0.05), ('position', pos, 0.01)):
            values = list(ch.values())
            if all(abs(v) < eps for val in values for v in val): continue
            if all(abs(a - b) < eps for val in values for a, b in zip(val, values[0])):
                entry[name] = values[0]
            else:
                entry[name] = {('%.4f' % t).rstrip('0').rstrip('.') if t else '0.0': ({'post': v, 'lerp_mode': 'catmullrom'} if loop != 'linear' else v) for t, v in ch.items()}
        if entry: out[bone] = entry
    return out


def add(bones, bone, axis, expression, kind='rotation'):
    """Adds a Molang term to one axis (file coordinates: forward lean = +x)."""
    value = bones.setdefault(bone, {}).setdefault(kind, [0, 0, 0])
    i = 'xyz'.index(axis)
    value[i] = f'{value[i]} + {expression}' if value[i] else expression


def build():
    model = build_scp096.skeleton()
    name = 'animation.scpguard.scp096.'
    anims = {}

    bones = channels([(0, docile(model))])
    breath = 'math.sin(query.life_time * 95)'
    add(bones, 'spine', 'x', f'{breath} * 1.2'); add(bones, 'chest', 'x', f'{breath} * 1.6')
    add(bones, 'spine', 'z', 'math.sin(query.life_time * 43) * 1.8')
    add(bones, 'neck', 'z', 'math.sin(query.life_time * 37 + 40) * 3.0')
    add(bones, 'arm_r', 'x', 'math.sin(query.life_time * 61) * 2.2'); add(bones, 'arm_l', 'x', 'math.sin(query.life_time * 57 + 90) * 2.2')
    bones['maw'] = {'scale': MAW['closed']}
    anims[name + 'docile'] = {'loop': True, 'bones': bones}

    # shuffling walk, added on top of the standing pose
    swing = 'math.cos(query.modified_distance_moved * 34) * math.min(1, query.modified_move_speed * 2.2)'
    lift = lambda sign: f'math.max(0, {sign}math.sin(query.modified_distance_moved * 34)) * math.min(1, query.modified_move_speed * 2.2)'
    walk = {}
    add(walk, 'leg_r', 'x', f'{swing} * -15'); add(walk, 'leg_l', 'x', f'{swing} * 15')
    add(walk, 'shin_r', 'x', f'{lift("")} * 24'); add(walk, 'shin_l', 'x', f'{lift("-")} * 24')
    add(walk, 'leg_r', 'x', f'{lift("")} * -10'); add(walk, 'leg_l', 'x', f'{lift("-")} * -10')
    add(walk, 'arm_r', 'x', f'{swing} * 7'); add(walk, 'arm_l', 'x', f'{swing} * -7')
    add(walk, 'spine', 'y', f'{swing} * 4'); add(walk, 'hips', 'z', f'{swing} * 1.5')
    anims[name + 'walk'] = {'loop': True, 'bones': walk}

    keys = distress_keys(model)
    bones = channels(keys)
    bones['maw'] = {'scale': {'0.0': MAW['closed'], '4.6': MAW['closed'], '4.85': MAW['open'], '6.0': MAW['open']}}
    anims[name + 'distress'] = {'animation_length': 6.0, 'loop': 'hold_on_last_frame', 'bones': bones}

    n, length = 12, 0.46
    keys = [(round(length * i / n, 4), run_pose(model, i / n)) for i in range(n + 1)]
    bones = channels(keys, loop='linear')
    bones['maw'] = {'scale': MAW['open']}
    anims[name + 'run'] = {'loop': True, 'animation_length': length,
                           'anim_time_update': 'query.anim_time + query.delta_time * math.clamp(query.modified_move_speed * 1.6, 0.25, 1.15)', 'bones': bones}

    # quick double slash, added on top of the run
    hit = 'math.sin(math.min(1, variable.attack_time * 1.6) * 180)'
    late = 'math.sin(math.clamp(variable.attack_time * 1.8 - 0.8, 0, 1) * 180)'
    slash = {}
    add(slash, 'arm_r', 'x', f'{hit} * -70'); add(slash, 'arm_r', 'z', f'{hit} * -24'); add(slash, 'forearm_r', 'x', f'{hit} * 28')
    add(slash, 'arm_l', 'x', f'{late} * -78'); add(slash, 'arm_l', 'z', f'{late} * 24'); add(slash, 'forearm_l', 'x', f'{late} * 28')
    add(slash, 'chest', 'y', f'{hit} * 18 - {late} * 18'); add(slash, 'jaw', 'x', f'{hit} * 6')
    anims[name + 'attack'] = {'loop': True, 'bones': slash}

    keys = [(0.0, sitting(model, 0, 0)), (0.5, sitting(model, 3, 3)), (0.8, sitting(model, 3, -1)), (1.1, sitting(model, 4, 4)), (1.5, sitting(model, 6, 0)),
            (2.4, sitting(model, 2, 2)), (2.7, sitting(model, 1, -1)), (3.2, sitting(model, 0, 0))]
    bones = channels(keys)
    bones['maw'] = {'scale': MAW['closed']}
    anims[name + 'crying'] = {'loop': True, 'animation_length': 3.2, 'bones': bones}

    # shivering while it screams and hunts
    shake = {}
    for bone, axis, speed, size in (('chest', 'z', 3100, 1.0), ('chest', 'x', 2500, 0.8), ('head', 'z', 3700, 1.6), ('head', 'y', 2900, 1.8), ('arm_r', 'x', 3300, 1.4), ('arm_l', 'x', 3500, 1.4), ('jaw', 'x', 2700, 1.5)):
        add(shake, bone, axis, f'math.sin(query.life_time * {speed}) * {size}')
    anims[name + 'shiver'] = {'loop': True, 'bones': shake}

    look = {}
    add(look, 'neck', 'y', 'math.clamp(query.target_y_rotation, -70, 70) * 0.35'); add(look, 'head', 'y', 'math.clamp(query.target_y_rotation, -70, 70) * 0.45')
    add(look, 'head', 'x', 'math.clamp(query.target_x_rotation, -45, 45) * 0.6')
    anims[name + 'look'] = {'loop': True, 'bones': look}
    return model, {'format_version': '1.8.0', 'animations': anims}


if __name__ == '__main__':
    model, data = build()
    with open(sys.argv[1], 'w') as fh:
        json.dump(data, fh, separators=(',', ':'))
    d = docile(model)
    face = d.point('head', (0, 35.8, -2.55))
    print('face in the standing pose: %.2f blocks up, %.2f forward; head top %.2f' % (face[1] / 16, -face[2] / 16, d.point('head', (0, 38.8, 0))[1] / 16))
    tops = [max(run_pose(model, i / 12).point('head', q)[1] for q in ((1.9, 38.8, 2), (1.9, 38.8, -2.5), (0, 38.8, 2.6))) / 16 for i in range(12)]
    print('running height %.2f to %.2f blocks' % (min(tops), max(tops)))
