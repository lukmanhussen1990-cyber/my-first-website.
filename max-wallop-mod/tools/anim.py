"""Keyframe animation helper.

Poses are given per bone as `r` (Bedrock file rotation), `aim` (world direction a limb should
point in) or `cam` (first-person placement). Rotations are blended as quaternions and then
baked to plain keyframes, so the motion in the game is the motion seen in the previews.

World directions use: +x = the fighter's right, +y = up, -z = forward.
"""
import math

import numpy as np

from voxel import rot_matrix

DOWN = np.array([0.0, -1.0, 0.0])
EASE = {
    "lin": lambda t: t,
    "in": lambda t: t ** 2.4,
    "out": lambda t: 1 - (1 - t) ** 2.6,
    "io": lambda t: t * t * (3 - 2 * t),
    "snap": lambda t: 1 - (1 - t) ** 5,
    "back": lambda t: 1 + 2.4 * (t - 1) ** 3 + 1.4 * (t - 1) ** 2,
}


# ------------------------------------------------------------------ rotations
def quat(m):
    w = math.sqrt(max(0, 1 + m[0, 0] + m[1, 1] + m[2, 2])) / 2
    x = math.sqrt(max(0, 1 + m[0, 0] - m[1, 1] - m[2, 2])) / 2
    y = math.sqrt(max(0, 1 - m[0, 0] + m[1, 1] - m[2, 2])) / 2
    z = math.sqrt(max(0, 1 - m[0, 0] - m[1, 1] + m[2, 2])) / 2
    q = np.array([w, math.copysign(x, m[2, 1] - m[1, 2]), math.copysign(y, m[0, 2] - m[2, 0]),
                  math.copysign(z, m[1, 0] - m[0, 1])])
    return q / np.linalg.norm(q)


def matrix(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def slerp(a, b, t):
    d = float(np.dot(a, b))
    if d < 0:
        b, d = -b, -d
    if d > 0.9995:
        q = a + (b - a) * t
        return q / np.linalg.norm(q)
    th = math.acos(min(1, d))
    return (math.sin((1 - t) * th) * a + math.sin(t * th) * b) / math.sin(th)


def arc(a, b):
    """Shortest rotation that turns direction a into direction b."""
    a, b = np.asarray(a, float) / np.linalg.norm(a), np.asarray(b, float) / np.linalg.norm(b)
    c, d = np.cross(a, b), float(np.dot(a, b))
    if d < -0.9999:
        return axis_angle([1, 0, 0], 180)
    k = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]])
    return np.eye(3) + k + k @ k / (1 + d)


def axis_angle(axis, deg):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    a = math.radians(deg)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * k @ k


def to_file_euler(m, near=(0, 0, 0)):
    """Matrix to Bedrock file rotation, choosing the solution closest to `near`."""
    b = math.asin(max(-1, min(1, -m[2, 0])))
    a, c = math.atan2(m[2, 1], m[2, 2]), math.atan2(m[1, 0], m[0, 0])
    best = None
    for s in ((a, b, c), (a + math.pi, math.pi - b, c + math.pi)):
        e = [-math.degrees(s[0]), -math.degrees(s[1]), math.degrees(s[2])]
        e = [v + 360 * round((n - v) / 360) for v, n in zip(e, near)]
        cost = sum((v - n) ** 2 for v, n in zip(e, near))
        if best is None or cost < best[0]:
            best = (cost, e)
    return best[1]


# ------------------------------------------------------------------ first person
CAM_Y = 24.0
FP_BASE = {"right": ((13.5, -10.0, 12.0), (95.0, -45.0, 115.0))}
_R0 = rot_matrix(FP_BASE["right"][1])
FP_REST_DIR = _R0 @ DOWN                       # where the resting first-person hand points
SX = np.diag([-1.0, 1.0, 1.0])


def cam_pose(side, shoulder, fist, roll=0.0):
    """Place an arm in the first-person view.

    `shoulder` and `fist` are (right, up, forward) from the camera, in model pixels.
    Returns the file position offset and the rotation matrix for the arm bone.
    """
    s = np.array(shoulder, float)
    d = np.array(fist, float) - s
    if side == "left":                         # solve on the right side, then mirror
        s, d = s * [-1, 1, 1], d * [-1, 1, 1]
    direction = np.array([-d[0], d[1], d[2]]) / np.linalg.norm(d)
    r = axis_angle(direction, roll) @ arc(FP_REST_DIR, direction) @ _R0
    pos = (5.0 + s[0], CAM_Y + s[1] - 22.0, s[2])
    if side == "left":
        return (-pos[0], pos[1], pos[2]), SX @ r @ SX
    return pos, r


# ------------------------------------------------------------------ rigs and clips
FLIP = np.array([-1.0, 1.0, 1.0])


class Rig:
    def __init__(self, bones, pivots, contact):
        """bones: {name: parent}, parents first. contact: {bone: points} that may touch the ground."""
        self.parent = dict(bones)
        self.pivot = {b: np.array(pivots[b], float) * FLIP for b in bones}
        self.contact = {b: np.array(pts, float) * FLIP for b, pts in contact.items()}


class Clip:
    def __init__(self, rig, length, fps=24):
        self.rig, self.length, self.fps = rig, length, fps
        self.keys = {b: [] for b in rig.parent}
        self.shake, self.planted = [], []

    def key(self, t, pose, ease="io"):
        for bone, v in pose.items():
            self.keys[bone].append((t, v, ease))
        return self

    def tremble(self, bone, t0, t1, amount, speed=31.0, axis=(1, 0.6, 0.4)):
        self.shake.append((bone, t0, t1, amount, speed, axis))
        return self

    def ground(self, t0=0.0, t1=None):
        """Keep the lowest foot (or fist) exactly on the floor between t0 and t1."""
        self.planted.append((t0, self.length if t1 is None else t1))
        return self

    def lowest(self, t):
        low = 1e9
        for bone, pts in self.rig.contact.items():
            pts = pts.T
            while bone:
                q, p = self.local(bone, t)
                piv = self.rig.pivot[bone][:, None]
                pts = piv + (p * FLIP)[:, None] + matrix(q) @ (pts - piv)
                bone = self.rig.parent[bone]
            low = min(low, pts[1].min())
        return low

    def lift(self, times):
        if not self.planted:
            return np.zeros(len(times))
        known = [(t, -self.lowest(t)) for t in times if any(a - 1e-6 <= t <= b + 1e-6 for a, b in self.planted)]
        return np.interp(times, [k[0] for k in known], [k[1] for k in known])

    def resolve(self):
        self.track = {}
        for bone in self.rig.parent:
            tr = []
            for t, v, ease in sorted(self.keys[bone], key=lambda k: k[0]):
                p = np.array(v.get("p", (0, 0, 0)), float)
                if "cam" in v:
                    side = "left" if bone.startswith("left") else "right"
                    pos, m = cam_pose(side, *v["cam"])
                    p = np.array(pos, float)
                elif "aim" in v:
                    a = v["aim"]
                    world = arc(DOWN, a[:3])
                    if len(a) > 3:
                        world = axis_angle(a[:3], a[3]) @ world
                    m = np.linalg.inv(self.world(self.rig.parent[bone], t)) @ world
                else:
                    m = rot_matrix(v.get("r", (0, 0, 0)))
                tr.append((t, quat(m), p, ease))
            self.track[bone] = tr
        return self

    def local(self, bone, t):
        tr = self.track.get(bone)
        if not tr:
            return np.array([1.0, 0, 0, 0]), np.zeros(3)
        if t <= tr[0][0]:
            q, p = tr[0][1], tr[0][2]
        elif t >= tr[-1][0]:
            q, p = tr[-1][1], tr[-1][2]
        else:
            i = next(i for i in range(len(tr)) if tr[i + 1][0] >= t)
            (t0, q0, p0, _), (t1, q1, p1, ease) = tr[i], tr[i + 1]
            u = EASE[ease]((t - t0) / (t1 - t0))
            q, p = slerp(q0, q1, u), p0 + (p1 - p0) * u
        for b, a0, a1, amt, spd, ax in self.shake:
            if b == bone and a0 <= t <= a1:
                k = amt * min(1, (t - a0) / (0.6 * (a1 - a0)))
                w = 2 * math.pi * spd * t
                r = (k * ax[0] * math.sin(w), k * ax[1] * math.sin(w * 0.83 + 1), k * ax[2] * math.sin(w * 1.21 + 2))
                q = quat(matrix(q) @ rot_matrix(r))
        return q, p

    def world(self, bone, t):
        m = np.eye(3)
        while bone:
            m = matrix(self.local(bone, t)[0]) @ m
            bone = self.rig.parent[bone]
        return m

    def bake(self):
        self.resolve()
        out = {}
        for bone, tr in self.track.items():
            if not tr:
                continue
            times = sorted({round(i / self.fps, 4) for i in range(int(self.length * self.fps) + 1)}
                           | {round(k[0], 4) for k in tr if k[0] <= self.length} | {round(self.length, 4)})
            prev, rot, pos = (0, 0, 0), [], []
            for t in times:
                q, p = self.local(bone, t)
                prev = to_file_euler(matrix(q), prev)
                rot.append(list(prev))
                pos.append(list(p))
            out[bone] = (times, np.array(rot), np.array(pos))
        if self.planted:
            times = sorted({round(i / self.fps, 4) for i in range(int(self.length * self.fps) + 1)}
                           | {t for v in out.values() for t in v[0]})
            old = out.get("root", ([0], np.zeros((1, 3)), np.zeros((1, 3))))
            rot = np.stack([np.interp(times, old[0], old[1][:, k]) for k in range(3)], axis=1)
            pos = np.stack([np.interp(times, old[0], old[2][:, k]) for k in range(3)], axis=1)
            pos[:, 1] += self.lift(times)
            out["root"] = (times, rot, pos)
        return out


def simplify(times, vals, tol):
    """Drop keyframes that a straight line between neighbours already covers."""
    keep = {0, len(times) - 1}

    def split(a, b):
        if b - a < 2:
            return
        k = (np.array(times[a + 1:b]) - times[a]) / (times[b] - times[a])
        line = vals[a] + (vals[b] - vals[a]) * k[:, None]
        err = np.abs(vals[a + 1:b] - line).max(axis=1)
        i = int(err.argmax())
        if err[i] > tol:
            keep.add(a + 1 + i)
            split(a, a + 1 + i)
            split(a + 1 + i, b)
    split(0, len(times) - 1)
    return sorted(keep)


def num(v, nd=2):
    v = round(float(v), nd)
    return 0.0 if v == 0 else v


def stamp(t):
    s = f"{t:.4f}".rstrip("0")
    return s + "0" if s.endswith(".") else s


def export(clip, loop=False):
    """Plain numeric animation (used for Max himself)."""
    bones = {}
    for bone, (times, rot, pos) in clip.bake().items():
        ch = {}
        for name, vals, tol in (("rotation", rot, 0.35), ("position", pos, 0.03)):
            if np.abs(vals).max() < 0.005:
                continue
            keep = simplify(times, vals, tol)
            if len(keep) == 2 and np.abs(vals[0] - vals[-1]).max() < 0.005:
                ch[name] = [num(v) for v in vals[0]]
            else:
                ch[name] = {stamp(times[i]): [num(v) for v in vals[i]] for i in keep}
        if ch:
            bones[bone] = ch
    return {"loop": loop, "animation_length": round(clip.length, 4), "bones": bones}


def export_player(third, first, length):
    """One clip for the player that works in both camera modes.

    `X - this` replaces whatever the game is doing with that bone (the vanilla idiom for an
    exact pose). In first person only the two arms are driven, using the camera placement.
    The head is only nudged, so the player keeps looking where they aim.
    """
    tp, fp = third.bake(), first.bake() if first else {}
    bones = {}
    for bone in sorted(set(tp) | set(fp)):
        a, b = tp.get(bone), fp.get(bone)
        ch = {}
        for idx, name, tol in ((1, "rotation", 0.8), (2, "position", 0.06)):
            times = (a or b)[0] if not (a and b) else sorted(set(a[0]) | set(b[0]))
            cols = []
            for src in (a, b):
                cols.append(None if src is None else np.stack(
                    [np.interp(times, src[0], src[idx][:, k]) for k in range(3)], axis=1))
            va, vb = cols
            stacked = np.concatenate([c for c in cols if c is not None], axis=1)
            keep = simplify(times, stacked, tol)
            flat = len(keep) == 2 and np.abs(stacked[0] - stacked[-1]).max() < 0.01
            if flat and np.abs(stacked).max() < 0.005 and name == "position" and bone not in ("root",):
                continue

            def cell(i, k):
                if bone == "head":
                    return f"v.is_first_person ? 0.0 : {num(va[i, k])}"
                x = f"{num(va[i, k])} - this" if va is not None else "0.0"
                y = f"{num(vb[i, k])} - this" if vb is not None else "0.0"
                return f"v.is_first_person ? ({y}) : ({x})"
            row = lambda i: [cell(i, k) for k in range(3)]
            ch[name] = row(0) if flat else {stamp(times[i]): row(i) for i in keep}
        bones[bone] = ch
    return {"loop": False, "animation_length": round(length, 4), "bones": bones}
