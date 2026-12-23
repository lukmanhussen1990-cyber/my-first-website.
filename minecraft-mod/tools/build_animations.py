"""Writes the bodyguard's animations. Every pose is solved so both hands really sit on the carbine.

Bones: hips > torso > mount > rig > arms + gun. `mount` and `neck` cancel the turn of the body in each stance, so `rig`
(arms and carbine together) and `head` can follow the target exactly.
"""
import json
import math
import sys

import numpy as np

from build_bodyguard import GUN, LEFT, RIGHT, skeleton
from modelkit import Pose, euler, nearest_euler, rot_matrix as turn, unit

PREFIX = 'animation.scpguard.bodyguard.'
MAG = np.array((0, -2.7, -1.42))           # middle of the magazine, in carbine space
MAG_PIVOT = np.array((0, -0.6, -1.3))
GUARD = np.array((0, 0.55, -5.0))          # middle of the left hand's grip on the handguard
LEFT_PALM = np.eye(3)
SHOULDER = 0.36                            # how much of the arm's swing the jacket's shoulder follows
MAG_PALM = turn(0, 90, 0) @ turn(90, 0, 0)  # same hand shape, turned to wrap around the magazine from his left


# --------------------------------------------------------------------------- rotations in between
def rotvec(m):
    angle = math.acos(max(-1.0, min(1.0, (np.trace(m) - 1) / 2)))
    if angle < 1e-6: return np.zeros(3)
    axis = np.array((m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]))
    return axis / (2 * math.sin(angle)) * angle


def from_rotvec(v):
    angle = np.linalg.norm(v)
    if angle < 1e-9: return np.eye(3)
    x, y, z = v / angle
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(angle) * k + (1 - math.cos(angle)) * k @ k


def between(a, b, t):
    """Eased step between two (position, rotation) pairs."""
    t = t * t * (3 - 2 * t)
    return a[0] * (1 - t) + b[0] * t, a[1] @ from_rotvec(rotvec(a[1].T @ b[1]) * t)


# --------------------------------------------------------------------------- stances
def upright(pose):
    m, _ = pose.world('torso')
    pose.rot['mount'] = euler(m.T)
    pose.rot['neck'] = euler(m.T)


def hold(pose, gun_at, gun_turn, right_pole, left_pole, left=(GUARD, LEFT_PALM)):
    """Puts the carbine at `gun_at` (posed model space) with both hands on it; `left` = where the left hand grips, in
    carbine space. Returns the largest miss (units) and how far each wrist is bent (degrees)."""
    rig, rig_t = pose.world('rig')
    body, body_t = pose.world('torso')
    gun_at, gun_turn = np.asarray(gun_at, float), np.asarray(gun_turn, float)
    pose.rot['gun'] = euler(rig.T @ gun_turn)
    pose.pos['gun'] = tuple(rig.T @ (gun_at - rig_t) - pose.model.bones['gun'][0])
    miss, bend = 0, []
    grips = (('r', RIGHT, np.zeros(3), np.eye(3), right_pole), ('l', LEFT, *left, left_pole))
    for side, hand, centre, extra, pole in grips:
        shoulder = pose.model.bones[f'arm_{side}'][0]                       # keep the arm in the jacket's shoulder
        pose.pos[f'arm_{side}'] = tuple(rig.T @ (body @ shoulder + body_t - rig_t) - shoulder)
        start = GUARD if side == 'l' else np.zeros(3)
        wrist = gun_at + gun_turn @ (centre + extra @ (hand.wrist - start))
        hand_turn = gun_turn @ extra @ hand.turn
        miss = max(miss, pose.reach(f'arm_{side}', f'forearm_{side}', f'hand_{side}', hand.rest, wrist, hand_turn, pole))
        # the shoulder of the jacket follows part of the arm's swing
        down = np.array((0.0, -1.0, 0.0))
        arm = body.T @ pose.world(f'arm_{side}')[0] @ down
        axis = np.cross(down, arm)
        angle = math.atan2(np.linalg.norm(axis), down @ arm)
        pose.rot[f'pad_{side}'] = euler(from_rotvec(unit(axis) * angle * SHOULDER))
        fore = pose.world(f'forearm_{side}')[0][:, 1]
        bend.append(math.degrees(math.acos(max(-1, min(1, fore @ hand_turn[:, 1])))))
    return miss, bend


def report(name, result):
    print(f'{name:10s} hands miss by {result[0]:.2f}, wrists bent {result[1][0]:.0f} / {result[1][1]:.0f} degrees')


def low_ready(model):
    """Carbine across the chest, muzzle down and to his left."""
    p = Pose(model)
    p.set('torso', (0, -8, 0))
    p.set('leg_r', (0, -9, 3)).set('leg_l', (0, 9, -3))
    upright(p)
    report('ready', hold(p, (2.3, 19.4, -4.9), turn(0, 40, 0) @ turn(-32, 0, 0), (9, 15, 4), (-9, 14, -1)))
    return p


def on_guard(model):
    """Told to stay: feet apart, carbine hanging lower."""
    p = Pose(model)
    p.set('torso', (1, 0, 0))
    p.set('leg_r', (0, -14, 5)).set('leg_l', (0, 14, -5))
    p.set('foot_r', (0, 0, -5)).set('foot_l', (0, 0, 5))
    upright(p)
    report('stay', hold(p, (2.3, 18.2, -4.4), turn(0, 48, 0) @ turn(-42, 0, 0), (10, 15, 3), (-10, 14, 0)))
    return p


SIGHT = np.array((0, 2.62, 0))              # middle of the optic, in carbine space
EYE = np.array((1.06, 28.94, -2.6))         # right eye behind the glasses, rest pose
CANT = 7                                    # the top of the carbine leans towards the face


def plant(pose, side, at, yaw):
    """Stands a foot flat on the ground: ankle above (x, z), toes turned by `yaw`."""
    ankle = np.array(pose.model.bones[f'foot_{side}'][0], float)
    knee = np.array((at[0], 8.0, at[1] - 12.0))                              # knees point forward
    return pose.reach(f'leg_{side}', f'shin_{side}', f'foot_{side}', ankle, np.array((at[0], ankle[1], at[1])), turn(0, yaw, 0), knee)


def aiming(model):
    """Shooting stance: left foot forward, stock in the shoulder, cheek on the stock, eye behind the sight."""
    p = Pose(model)
    p.set('hips', (0, -14, 0), (0, -0.65, 0)).set('torso', (-6, -14, 0))
    upright(p)
    p.set('neck', None, (0.35, -0.75, -1.10))
    p.set('head', (-3, 0, -14))
    slip = max(plant(p, 'r', (2.3, 2.75), -26), plant(p, 'l', (-1.7, -3.0), 3))
    p.set('coat_l', (9, 0, 0)).set('coat_r', (-6, 0, 0))
    p.set('finger_r', (0, 24, 0))
    m, t = p.world('head')
    eye, cant = m @ EYE + t, turn(0, 0, CANT)
    gun_at = eye - cant @ SIGHT
    gun_at[2] = -6.0
    report('aim', hold(p, gun_at, cant, (9, 11, 2), (-6, 12, -7)))
    print(f'           eye {eye.round(2)}, carbine {gun_at.round(2)}, feet miss by {slip:.2f}')
    return p


def behind_sight(aim):
    """How the neck has to move with pitch and sideways turn so the eye stays on the line of the sight. The carbine turns
    around the shoulders and the head around the neck, so without this the eye would drift off. Returns a (3 terms x 3
    axes) table for sin(pitch), 1 - cos(pitch) and sin(turn), in file space."""
    m, t = aim.world('head')
    eye = m @ EYE + t
    shoulders, shift = aim.point('rig', aim.model.bones['rig'][0]), aim.pos['neck']
    rows, wanted = [], []
    for pitch in (-40, -20, 0, 20, 40):
        for yaw in (-27, 0, 27):
            p = Pose(aim.model, aim)
            add = lambda bone, x, y: p.set(bone, np.add(p.rot.get(bone, (0, 0, 0)), (-x, -y, 0)), p.pos.get(bone))
            add('neck', 0.4 * pitch, 0)
            add('head', 0.6 * pitch, yaw)
            m, t = p.world('head')
            goal = shoulders + turn(-pitch, -yaw, 0) @ (eye - shoulders)
            need = p.world('torso')[0].T @ (goal - (m @ EYE + t))
            rows.append((math.sin(math.radians(pitch)), 1 - math.cos(math.radians(pitch)), math.sin(math.radians(yaw))))
            wanted.append(Pose.file_pos(need))
    table, *_ = np.linalg.lstsq(np.array(rows), np.array(wanted, float), rcond=None)
    off = np.abs(np.array(rows) @ table - np.array(wanted)).max()
    print(f'           the eye strays at most {off:.2f} from the sight when he aims up, down or sideways')
    return table


# --------------------------------------------------------------------------- writing poses down
def as_bones(pose, reference=None):
    out = {}
    for bone in pose.model.bones:
        entry = {}
        if bone in pose.rot:
            rot = pose.rot[bone]
            if reference is not None and bone in reference.rot:
                rot = pose.rot[bone] = nearest_euler(rot, reference.rot[bone])
            if any(abs(v) > 0.01 for v in rot): entry['rotation'] = Pose.file_rot(rot)
        if bone in pose.pos and any(abs(v) > 0.001 for v in pose.pos[bone]):
            entry['position'] = Pose.file_pos(pose.pos[bone])
        if entry: out[bone] = entry
    return out


LEGS = ('hips', 'leg_r', 'leg_l', 'shin_r', 'shin_l', 'foot_r', 'foot_l', 'coat_r', 'coat_l')


def fade_legs(bones):
    """The stance of the legs gives way to the walk cycle as soon as he moves."""
    for bone in LEGS:
        for channel, value in bones.get(bone, {}).items():
            if (bone, channel) == ('hips', 'rotation'): continue
            bones[bone][channel] = [f'{v} * variable.still' if v else 0 for v in value]
    if 'hips' in bones and 'rotation' in bones['hips']:                       # turned hips, but the feet still walk straight ahead
        for bone in ('leg_r', 'leg_l'):
            plus(bones, bone, 'rotation', 0, f"{-bones['hips']['rotation'][1]} * variable.pace", 0)
    return bones


def plus(bones, bone, channel, *extra):
    """Adds Molang on top of a pose."""
    now = bones.setdefault(bone, {}).get(channel, [0, 0, 0])
    bones[bone][channel] = [v if not e else (e if not v else f'{v} + {e}') for v, e in zip(now, extra)]


def breathe(bones, depth=1.0, rate=95):
    wave = f'math.sin(query.life_time * {rate})'
    plus(bones, 'torso', 'rotation', f'{wave} * {-0.55 * depth:.2f}', 0, 0)
    plus(bones, 'mount', 'rotation', f'{wave} * {0.35 * depth:.2f}', 0, 0)
    plus(bones, 'neck', 'rotation', f'{wave} * {0.45 * depth:.2f}', 0, 0)
    plus(bones, 'rig', 'position', 0, f'math.sin(query.life_time * {rate} - 30) * {0.07 * depth:.3f}', 0)


# --------------------------------------------------------------------------- walking and running
THIGH, SHIN, HIP_Y, ANKLE_Y = 6.4, 6.4, 14.3, 1.5
TOE, HEEL = 4.3, -1.65                       # reach of the shoe in front of and behind the ankle


def curve(points, phase):
    """Smooth periodic curve through (phase, value) points."""
    pts = sorted(points)
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        if i == n - 1: x2 += 1
        p = phase if phase >= x1 else phase + 1
        if x1 <= p <= x2:
            x0, y0 = pts[i - 1]
            x3, y3 = pts[(i + 2) % n]
            if i == 0: x0 -= 1
            if i + 2 >= n: x3 += 1
            m1 = (y2 - y0) / (x2 - x0)
            m2 = (y3 - y1) / (x3 - x1)
            h = x2 - x1
            t = (p - x1) / h
            return ((2 * t ** 3 - 3 * t ** 2 + 1) * y1 + (t ** 3 - 2 * t ** 2 + t) * h * m1
                    + (-2 * t ** 3 + 3 * t ** 2) * y2 + (t ** 3 - t ** 2) * h * m2)
    raise ValueError(phase)


# phase 0 = the heel touches down. ahead: ankle in front of the hip; pitch: toes up; lift: sole above the ground
WALK = dict(
    ahead=[(0.0, 5.9), (0.15, 3.0), (0.30, 0.0), (0.45, -3.1), (0.58, -5.6), (0.68, -5.4), (0.80, -0.6), (0.90, 4.2), (0.96, 5.9)],
    pitch=[(0.0, 16), (0.08, 2), (0.15, 0), (0.33, 0), (0.45, -14), (0.58, -40), (0.68, -38), (0.80, -8), (0.90, 10), (0.96, 17)],
    lift=[(0.0, 0), (0.10, 0), (0.30, 0), (0.45, 0), (0.58, 0.0), (0.68, 0.9), (0.80, 1.1), (0.90, 0.8), (0.96, 0.25)], stance=0.58, bob=0.0)
RUN = dict(
    ahead=[(0.0, 4.4), (0.12, 0.6), (0.24, -4.2), (0.36, -8.6), (0.50, -8.2), (0.64, -2.0), (0.78, 5.2), (0.88, 7.4), (0.95, 6.2)],
    pitch=[(0.0, 6), (0.08, 0), (0.20, -4), (0.36, -48), (0.50, -74), (0.64, -46), (0.78, -4), (0.88, 10), (0.95, 9)],
    lift=[(0.0, 0), (0.12, 0), (0.24, 0), (0.36, 0.2), (0.50, 4.6), (0.64, 5.2), (0.78, 3.4), (0.88, 1.9), (0.95, 0.7)], stance=0.34, bob=0.9)
STEPS = 24


def ankle_height(pitch, lift):
    """Height of the ankle joint when the lowest point of the shoe is `lift` above the ground."""
    a = math.radians(pitch)
    return lift + max(ANKLE_Y * math.cos(a) - TOE * math.sin(a), ANKLE_Y * math.cos(a) - HEEL * math.sin(a))


def gait(cycle):
    """Hip height and leg angles over one cycle (two steps)."""
    n = STEPS * 8
    foot = []
    for i in range(n):
        ph = i / n
        pitch = curve(cycle['pitch'], ph)
        lift = max(0.0, curve(cycle['lift'], ph))
        foot.append((curve(cycle['ahead'], ph), ankle_height(pitch, lift), pitch))
    room = [h + math.sqrt(max(0, 12.72 ** 2 - f ** 2)) - HIP_Y for f, h, _ in foot]
    reach = np.array([min(room[i], room[(i + n // 2) % n]) for i in range(n)])
    hip = np.minimum(reach, -0.12)
    if cycle['bob']:                                           # flight: the body rises between the steps
        t = np.arange(n) / n
        hip = np.minimum(reach, -0.9 + cycle['bob'] * np.cos(4 * np.pi * (t - 0.44)))
    kernel = np.hanning(int(n * 0.16) | 1); kernel /= kernel.sum()
    pad = len(kernel) // 2
    for _ in range(3):                                         # smooth, but never above what the legs can reach
        soft = np.convolve(np.concatenate([hip[-pad:], hip, hip[:pad]]), kernel, 'valid')
        hip = np.minimum(soft, reach)
    legs = []
    for i in range(n):
        f, h, pitch = foot[i]
        down = HIP_Y + hip[i] - h
        r = min(math.hypot(f, down), 12.79)
        knee = math.pi - math.acos((THIGH ** 2 + SHIN ** 2 - r * r) / (2 * THIGH * SHIN))
        swing = math.atan2(f, down) + math.acos(min(1, (THIGH ** 2 + r * r - SHIN ** 2) / (2 * THIGH * r)))
        swing, knee = math.degrees(swing), math.degrees(knee)
        legs.append((swing, -knee, pitch - swing + knee))
    return hip, legs, n


def flap(swing):
    """The coat follows the thigh, but only as far as its back can go before it would cut into the leg."""
    if swing < 0: return 0.45 * swing
    return 0.6 * min(swing, 28) + 0.16 * max(0, swing - 28)


def cycle_bones(cycle, lean, sway, twist):
    hip, legs, n = gait(cycle)
    keys = {}
    def key(bone, channel, t, value):
        keys.setdefault(bone, {}).setdefault(channel, {})[f'{t:.4f}'] = value
    for k in range(STEPS + 1):
        i = (k * 8) % n
        t = k / STEPS
        wave, double = math.sin(2 * math.pi * t), math.cos(4 * math.pi * (t - 0.05))
        side = math.cos(2 * math.pi * t)                        # +1: right foot in front
        key('hips', 'position', t, Pose.file_pos((0, hip[i], 0)))
        for s, shift in (('r', 0), ('l', n // 2)):
            swing, knee, ankle = legs[(i + shift) % n]
            key(f'leg_{s}', 'rotation', t, Pose.file_rot((swing, 0, 0)))
            key(f'shin_{s}', 'rotation', t, Pose.file_rot((knee, 0, 0)))
            key(f'foot_{s}', 'rotation', t, Pose.file_rot((ankle, 0, 0)))
            key(f'coat_{s}', 'rotation', t, Pose.file_rot((flap(swing), 0, 0)))
        # shoulders turn against the hips and lean into the run; the carbine and the head stay almost level
        key('torso', 'rotation', t, Pose.file_rot((-lean + 0.8 * double, -twist * side, sway * wave)))
        key('mount', 'rotation', t, Pose.file_rot((lean * 0.92 - 0.5 * double, twist * 0.55 * side, -sway * 0.6 * wave)))
        key('neck', 'rotation', t, Pose.file_rot((lean * 0.9 - 0.8 * double, twist * side, -sway * wave)))
        key('rig', 'position', t, Pose.file_pos((0.10 * sway * wave, 0.10 * double, 0)))
    return keys, hip, legs, n


# --------------------------------------------------------------------------- reload
RELOAD = 1.8
GONE = (0.45, 0.62)                         # the magazine is out of sight between dropping it and drawing the next


def reload_frames(model, aim):
    """Drops the magazine, takes a fresh one from the jacket, seats it, slaps the bolt catch, back on the handguard.
    The moments match the sound in build_sounds.py: out at 0.20-0.36 s, in at 0.985 s, bolt at 1.42 and 1.53 s."""
    guard = (GUARD, LEFT_PALM)
    on_mag = (MAG, MAG_PALM)
    pulled = (MAG + np.array((-1.3, -2.3, 0.9)), turn(0, 0, -20) @ MAG_PALM)
    seat = (MAG + np.array((-0.15, -1.35, 0.15)), MAG_PALM)
    slap_far = (np.array((-1.9, 0.1, -1.0)), turn(0, 0, -40))
    slap = (np.array((-0.98, 0.45, -0.75)), turn(0, 0, -52))
    y = unit((-0.25, 0.70, 0.66))                               # hand reaching down: forearm up and back, palm to the body
    z = unit(np.array((-1.0, 0, 0)) - y * (np.array((-1.0, 0, 0)) @ y))
    reach_down = np.stack([np.cross(y, z), y, z], axis=1)
    frames, last = [], aim
    base = Pose(model)
    for bone in LEGS:
        if bone in aim.rot: base.set(bone, aim.rot[bone], aim.pos.get(bone))
    base.set('torso', (-2, -5, 0))
    upright(base)
    base.set('head', (-13, 6, -4))
    rest_at, rest_turn = np.array((2.3, 23.6, -5.6)), turn(0, 12, 0) @ turn(8, 0, 0)
    work_at, work_turn = np.array((2.1, 22.9, -5.6)), turn(0, 16, 0) @ turn(15, 0, 0) @ turn(0, 0, -20)
    count = int(round(RELOAD / 0.05))
    worst, bends = 0, []
    for k in range(count + 1):
        t = k * 0.05
        p = Pose(model, base)
        ease = lambda a, b: min(1.0, max(0.0, (t - a) / (b - a)))
        tilt = ease(0.0, 0.20) * (1 - ease(1.50, 1.78))
        bump = lambda at, size: math.exp(-((t - at) / 0.035) ** 2) * size
        jolt = bump(0.99, 0.28) + bump(1.42, 0.06) + bump(1.53, 0.15)
        gun_at, gun_turn = between((rest_at, rest_turn), (work_at, work_turn), tilt)
        gun_at = gun_at + np.array((0, jolt, 0))
        # the magazine pouch under the jacket on his left hip, expressed in carbine space
        pouch = (gun_turn.T @ (np.array((-3.9, 14.6, -2.5)) - gun_at), gun_turn.T @ reach_down @ LEFT.turn.T)
        held = False
        if t <= 0.18: left = between(guard, on_mag, ease(0.02, 0.18))
        elif t <= 0.36: left, held = between(on_mag, pulled, ease(0.20, 0.36)), True
        elif t <= 0.62: left = between(pulled, pouch, ease(0.36, 0.62)); held = t <= GONE[0] + 0.001
        elif t <= 0.87: left, held = between(pouch, seat, ease(0.65, 0.87)), True
        elif t <= 1.03: left, held = between(seat, on_mag, ease(0.87, 0.985)), True
        elif t <= 1.32: left = between(on_mag, slap_far, ease(1.03, 1.25))
        elif t <= 1.46: left = between(slap_far, slap, ease(1.33, 1.42))
        else: left = between(slap, guard, ease(1.46, 1.70))
        miss, bend = hold(p, gun_at, gun_turn, (10, 15, 3), (-10, 12, -1), left)
        worst = max(worst, miss); bends.append(bend[1])
        if '-v' in sys.argv: print(f'  {t:.2f} miss {miss:.2f} wrists {bend[0]:.0f} {bend[1]:.0f}')
        # the magazine follows the hand while he holds it
        if held:
            m = left[1] @ MAG_PALM.T
            p.rot['mag'] = euler(m)
            p.pos['mag'] = tuple(left[0] + m @ (MAG_PIVOT - MAG) - MAG_PIVOT)
        for bone in list(p.rot):
            if bone in last.rot: p.rot[bone] = nearest_euler(p.rot[bone], last.rot[bone])
        frames.append((t, p))
        last = p
    print(f'{"reload":10s} hands miss by {worst:.2f}, left wrist bent up to {max(bends):.0f} degrees')
    return frames


def reload_bones(frames):
    keys = {}
    moving = set()
    for name in frames[0][1].model.bones:
        rots = [f[1].rot.get(name, (0, 0, 0)) for f in frames]
        poss = [f[1].pos.get(name, (0, 0, 0)) for f in frames]
        for channel, values, conv in (('rotation', rots, Pose.file_rot), ('position', poss, Pose.file_pos)):
            if max(max(abs(v) for v in value) for value in values) < 0.01: continue
            still = max(np.ptp(np.array(values), axis=0)) < 0.02
            keys.setdefault(name, {})[channel] = conv(values[0]) if still or name in LEGS else {f'{f[0]:.2f}': conv(v) for f, v in zip(frames, values)}
    off, on = GONE
    keys.setdefault('mag', {})['scale'] = {'0.0': 1, f'{off:.2f}': 1, f'{off + 0.01:.2f}': 0, f'{on:.2f}': 0, f'{on + 0.01:.2f}': 1}
    fade_legs(keys)
    return keys


# --------------------------------------------------------------------------- everything
def animations():
    model = skeleton()
    ready, stay, aim = low_ready(model), on_guard(model), aiming(model)
    x, y = 'query.target_x_rotation', 'query.target_y_rotation'
    out = {}

    bones = fade_legs(as_bones(ready))
    breathe(bones)
    out['ready'] = {'loop': True, 'bones': bones}

    bones = fade_legs(as_bones(stay, ready))
    breathe(bones, 1.2, 80)
    plus(bones, 'head', 'rotation', 0, 'math.sin(query.life_time * 24) * 13', 0)            # keeps scanning
    plus(bones, 'torso', 'rotation', 0, 'math.sin(query.life_time * 24 - 25) * 2.5', 0)
    out['stay'] = {'loop': True, 'bones': bones}

    bones = fade_legs(as_bones(aim, ready))
    breathe(bones, 0.45, 120)
    out['aim'] = {'loop': True, 'bones': bones}

    out['look'] = {'loop': True, 'bones': {
        'torso': {'rotation': [0, f'{y} * 0.2', 0]},
        'neck': {'rotation': [f'{x} * 0.4', 0, 0]},
        'head': {'rotation': [f'{x} * 0.6', f'{y} * 0.8', 0]}}}
    out['look_aim'] = {'loop': True, 'bones': {
        'torso': {'rotation': [0, f'{y} * 0.4', 0]},
        'rig': {'rotation': [x, f'{y} * 0.6', 0]},
        'neck': {'rotation': [f'{x} * 0.4', 0, 0], 'position': [
            f'math.sin({x}) * {a:.2f} + (1 - math.cos({x})) * {b:.2f} + math.sin({y} * 0.6) * {c:.2f}' for a, b, c in behind_sight(aim).T]},
        'head': {'rotation': [f'{x} * 0.6', f'{y} * 0.6', 0]}}}

    walk, hip_w, legs_w, n = cycle_bones(WALK, 1.5, 1.6, 4.0)
    run, hip_r, legs_r, _ = cycle_bones(RUN, 9.0, 2.4, 8.0)
    pace = 'variable.steps'
    out['walk'] = {'loop': True, 'animation_length': 1.0, 'anim_time_update': pace, 'bones': walk}
    out['run'] = {'loop': True, 'animation_length': 1.0, 'anim_time_update': pace, 'bones': run}

    kick = lambda *v: {'0.0': [round(a * 0.7, 3) for a in v], '0.02': list(v), '0.06': [round(a * 0.35, 3) for a in v], '0.12': [0, 0, 0]}
    out['fire'] = {'animation_length': 0.12, 'bones': {
        'rig': {'rotation': kick(-1.8, 0.35, 0), 'position': kick(0, 0.05, 0.42)},
        'torso': {'rotation': kick(-0.7, 0, 0)},
        'head': {'rotation': kick(-0.5, 0, 0.4), 'position': kick(0, 0, 0.12)},
        'finger_r': {'rotation': kick(0, -7, 0)}}}

    frames = reload_frames(model, aim)
    out['reload'] = {'loop': 'hold_on_last_frame', 'animation_length': RELOAD, 'bones': reload_bones(frames)}
    return {'format_version': '1.8.0', 'animations': {PREFIX + k: v for k, v in out.items()}}


def controller():
    reloading, staying = "query.property('scpguard:reloading')", "query.property('scpguard:staying')"
    alert = 'variable.alert > 0'
    state = lambda animations, blend, *transitions: {
        'animations': animations, 'transitions': [{k: v} for k, v in transitions], 'blend_transition': blend, 'blend_via_shortest_path': True}
    return {'format_version': '1.10.0', 'animation_controllers': {'controller.animation.scpguard.bodyguard.main': {
        'initial_state': 'ready',
        'states': {
            'ready': state(['ready', 'look'], 0.2, ('reload', reloading), ('aim', alert), ('stay', staying)),
            'stay': state(['stay', 'look'], 0.25, ('reload', reloading), ('aim', alert), ('ready', f'!{staying}')),
            'aim': state(['aim', 'look_aim'], 0.25, ('reload', reloading), ('stay', f'!({alert}) && {staying}'), ('ready', f'!({alert})')),
            'reload': state(['reload'], 0.15, ('aim', f'!{reloading} && {alert}'), ('ready', f'!{reloading}')),
        }}}}


def client_entity():
    short = ('ready', 'stay', 'aim', 'look', 'look_aim', 'walk', 'run', 'reload')
    return {'format_version': '1.10.0', 'minecraft:client_entity': {'description': {
        'identifier': 'scpguard:bodyguard',
        'materials': {'default': 'entity_alphatest'},
        'textures': {'default': 'textures/entity/scpguard/bodyguard'},
        'geometry': {'default': 'geometry.scpguard.bodyguard'},
        'spawn_egg': {'texture': 'scpguard_egg_bodyguard', 'texture_index': 0},
        'scripts': {
            'pre_animation': [
                'variable.pace = math.clamp(query.modified_move_speed * 2.2, 0, 1);',
                'variable.run = math.clamp((query.modified_move_speed - 0.55) * 2.9, 0, 1);',
                'variable.walk = variable.pace * (1 - variable.run);',
                'variable.still = 1 - variable.pace;',
                # cycles walked so far; the stride grows from 1.25 to 2.35 blocks between walking and running
                'variable.moved = query.modified_distance_moved - (variable.before ?? query.modified_distance_moved);',
                'variable.before = query.modified_distance_moved;',
                'variable.steps = (variable.steps ?? 0) + variable.moved * math.lerp(0.2, 0.106, variable.run);',
                'variable.alert = query.has_target ? 1.5 : math.max(0, (variable.alert ?? 0) - query.delta_time);',
            ],
            'animate': ['main', {'walk': 'variable.walk'}, {'run': 'variable.run'}],
        },
        'animations': {'main': 'controller.animation.scpguard.bodyguard.main', **{k: PREFIX + k for k in short}},
        'render_controllers': ['controller.render.scpguard.default'],
        'enable_attachables': False,
    }}}


def write(path, data):
    with open(path, 'w') as fh:
        json.dump(data, fh, indent=1)


if __name__ == '__main__':
    write(sys.argv[1], animations())
    if len(sys.argv) > 3:
        write(sys.argv[2], controller())
        write(sys.argv[3], client_entity())
