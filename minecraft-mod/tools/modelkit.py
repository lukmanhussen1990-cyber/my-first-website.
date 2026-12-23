"""Builds Bedrock entity models (geometry + painted texture) from a list of boxes.

Coordinates used here: 16 units = 1 block, +Y up, the mob looks towards -Z and its RIGHT side is +X.
(Bedrock files mirror X; `Model.save` takes care of that.)

Every texel is painted from its 3D position, so patterns run seamlessly across boxes, and soft
contact shadows are baked in by casting rays against the whole model.
"""
import json
import math

import numpy as np
from PIL import Image

FACES = ('north', 'south', 'east', 'west', 'up', 'down')
LOOSE = {'arm_r', 'arm_l', 'gun', 'loose'}      # parts that move away from the body: no baked shadow between them
NORMALS = {'north': (0, 0, -1), 'south': (0, 0, 1), 'east': (1, 0, 0), 'west': (-1, 0, 0), 'up': (0, 1, 0), 'down': (0, -1, 0)}


# --------------------------------------------------------------------------- rotations
def rot_matrix(rx, ry, rz):
    """Degrees, applied X then Y then Z (the order Bedrock and Blockbench use)."""
    a, b, c = (math.radians(v) for v in (rx, ry, rz))
    x = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return z @ y @ x


def euler(m):
    """Inverse of rot_matrix."""
    b = math.asin(max(-1.0, min(1.0, -m[2][0])))
    return tuple(math.degrees(v) for v in (math.atan2(m[2][1], m[2][2]), b, math.atan2(m[1][0], m[0][0])))


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) or 1)


def two_bone(shoulder, target, upper, lower, pole):
    """Bend a two-part limb (hanging along -Y at rest) so its end reaches `target`; the joint leans to `pole`.
    Returns the rotation matrices of both parts, in the parent's space."""
    shoulder, target = np.asarray(shoulder, float), np.asarray(target, float)
    line = target - shoulder
    d = min(np.linalg.norm(line), (upper + lower) * 0.9995)
    along = unit(line)
    side = np.asarray(pole, float) - shoulder
    side = unit(side - along * (side @ along))
    cos_a = (upper ** 2 + d ** 2 - lower ** 2) / (2 * upper * d)
    cos_a = max(-1.0, min(1.0, cos_a))
    elbow = shoulder + along * (upper * cos_a) + side * (upper * math.sqrt(1 - cos_a ** 2))
    d1, d2 = unit(elbow - shoulder), unit(shoulder + along * d - elbow)

    def frame(direction, bend):
        y = -direction
        z = -unit(bend - direction * (bend @ direction))
        return np.stack([np.cross(y, z), y, z], axis=1)

    bend = d2 - d1 * (d2 @ d1)
    if np.linalg.norm(bend) < 1e-6:
        bend = -side
    bend = unit(bend)
    first = frame(d1, bend)
    phi = math.atan2(d2 @ bend, d2 @ d1)
    second = first @ rot_matrix(math.degrees(phi), 0, 0)
    return first, second, elbow


# --------------------------------------------------------------------------- noise
_rng = np.random.RandomState(96)
_perm = np.concatenate([p := _rng.permutation(512), p])
_vals = _rng.rand(512)


def noise(p, scale=1.0, seed=0):
    """Smooth 3D value noise in 0..1. p: (..., 3)."""
    q = np.asarray(p, float) * scale + seed * 17.31 + 1000.0
    i = np.floor(q).astype(int)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = _vals[_perm[(_perm[(_perm[(i[..., 0] + dx) & 511] + i[..., 1] + dy) & 511] + i[..., 2] + dz) & 511]]
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + h * w
    return out


def fbm(p, scale=1.0, octaves=4, seed=0):
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        total = total + amp * noise(p, scale * 2 ** o, seed + o * 7)
        norm += amp
        amp *= 0.5
    return total / norm


def smooth(lo, hi, x):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def blob(dx, dy, rx, ry):
    """Soft elliptical spot, 1 in the middle."""
    return np.exp(-((dx / rx) ** 2 + (dy / ry) ** 2))


def polygon(x, y, points):
    """Signed distance to the outline of a polygon: positive inside, negative outside."""
    inside = np.zeros(np.shape(x), bool)
    best = np.full(np.shape(x), 1e9)
    for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        best = np.minimum(best, np.hypot(x - x0 - t * dx, y - y0 - t * dy))
        cross = ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / ((y1 - y0) or 1e-9) + x0)
        inside ^= cross
    return np.where(inside, best, -best)


def cut(rgb, keep):
    """Adds an alpha channel: texels where `keep` is false become holes."""
    return np.concatenate([rgb, np.where(keep, 255.0, 0.0)[..., None]], -1)


def mix(a, b, t):
    t = np.asarray(t)[..., None]
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


# --------------------------------------------------------------------------- model
class Cube:
    def __init__(self, name, bone, origin, size, paint, rot, pivot, density, faces, ao, group):
        self.name, self.bone, self.paint, self.density, self.faces, self.ao, self.group = name, bone, paint, density, faces, ao, group
        self.origin, self.size = np.asarray(origin, float), np.asarray(size, float)
        self.rot = tuple(rot) if rot else None
        self.pivot = np.asarray(pivot if pivot is not None else self.origin + self.size / 2, float)
        self.matrix = rot_matrix(*self.rot) if self.rot else np.eye(3)
        self.uv = {}

    def to_model(self, p):
        return (p - self.pivot) @ self.matrix.T + self.pivot

    def face_size(self, face):
        w, h, d = self.size
        return {'north': (w, h), 'south': (w, h), 'east': (d, h), 'west': (d, h), 'up': (w, d), 'down': (w, d)}[face]

    def face_points(self, face, nu, nv):
        """3D position of every texel centre of a face (before the box's own rotation)."""
        u = (np.arange(nu) + 0.5) / nu
        v = (np.arange(nv) + 0.5) / nv
        u, v = np.meshgrid(u, v)
        (x, y, z), (w, h, d) = self.origin, self.size
        one = np.ones_like(u)
        if face == 'north':   p = (x + w * (1 - u), y + h * (1 - v), z * one)
        elif face == 'south': p = (x + w * u, y + h * (1 - v), (z + d) * one)
        elif face == 'east':  p = ((x + w) * one, y + h * (1 - v), z + d * (1 - u))
        elif face == 'west':  p = (x * one, y + h * (1 - v), z + d * u)
        elif face == 'up':    p = (x + w * (1 - u), (y + h) * one, z + d * (1 - v))
        else:                 p = (x + w * (1 - u), y * one, z + d * v)
        return np.stack(p, -1), u, v


class Face:
    """Everything a paint function may want to know about the face it is painting."""
    def __init__(self, cube, face, p, u, v):
        self.cube, self.face, self.p, self.u, self.v = cube, face, p, u, v
        self.x, self.y, self.z = p[..., 0], p[..., 1], p[..., 2]
        self.fw, self.fh = cube.face_size(face)
        # distance (in units) to the nearest edge of this face
        self.edge = np.minimum(np.minimum(u, 1 - u) * self.fw, np.minimum(v, 1 - v) * self.fh)


class Model:
    def __init__(self, identifier, texture=512, bounds=(3, 3, (0, 1.25, 0))):
        self.identifier, self.texture, self.bounds = identifier, texture, bounds
        self.bones, self.cubes, self.locators = {}, [], {}

    def bone(self, name, pivot, parent=None):
        self.bones[name] = (np.asarray(pivot, float), parent)
        return name

    def cube(self, bone, name, origin, size, paint, rot=None, pivot=None, density=8, faces=FACES, ao=1.0, group='body'):
        c = Cube(name, bone, origin, size, paint, rot, pivot, density, faces, ao, group)
        self.cubes.append(c)
        return c

    def mirror(self, bone, name, origin, size, paint, rot=None, pivot=None, **kw):
        """The same box on the other side of the body."""
        origin, size = list(origin), list(size)
        origin[0] = -origin[0] - size[0]
        if rot: rot = (rot[0], -rot[1], -rot[2])
        if pivot is not None: pivot = (-pivot[0], pivot[1], pivot[2])
        return self.cube(bone, name, origin, size, paint, rot, pivot, **kw)

    # -- texture atlas
    def _drop_hidden_faces(self):
        """Faces buried inside another box of the same bone can never be seen: leave them out."""
        for c in self.cubes:
            others = [o for o in self.cubes if o.bone == c.bone and o is not c]
            keep = []
            for f in c.faces:
                local, _, _ = c.face_points(f, 9, 9)
                normal = c.matrix @ np.array(NORMALS[f], float)
                p = c.to_model(local).reshape(-1, 3) + normal * 0.02
                buried = np.zeros(len(p), bool)
                for o in others:
                    q = (p - o.pivot) @ o.matrix + o.pivot
                    buried |= np.all((q > o.origin) & (q < o.origin + o.size), axis=1)
                if not buried.all():
                    keep.append(f)
            c.faces = tuple(keep)

    def _try_pack(self, scale):
        rects = []
        for c in self.cubes:
            for f in c.faces:
                w, h = c.face_size(f)
                rects.append((max(1, round(h * c.density * scale)), max(1, round(w * c.density * scale)), c, f))
        rects.sort(key=lambda r: (-r[0], -r[1]))
        n, out = self.texture, []
        sky = np.zeros(n, int)                      # height already used in every column
        for h, w, c, f in rects:
            W, H = w + 2, h + 2
            if W > n:
                return None
            tops = np.lib.stride_tricks.sliding_window_view(sky, W).max(axis=1)
            x = int(np.argmin(tops))
            y = int(tops[x])
            if y + H > n:
                return None
            sky[x:x + W] = y + H
            out.append((c, f, (x + 1, y + 1, w, h)))
        return out

    def _pack(self):
        """Fill the texture with the largest scale that fits."""
        self._drop_hidden_faces()
        lo, hi = 0.2, 4.0
        best = None
        for _ in range(12):
            mid = (lo + hi) / 2
            placed = self._try_pack(mid)
            if placed: lo, best = mid, placed
            else: hi = mid
        if not best:
            raise SystemExit(f'{self.identifier}: texture {self.texture}px is too small')
        self.scale = lo
        for c, f, uv in best:
            c.uv[f] = uv
        self.used = sum(uv[2] * uv[3] for _, _, uv in best) / self.texture ** 2

    def _occlusion(self, own, p, normal, rays, reach):
        """Share of open sky above each point (1 = open, 0 = buried)."""
        rng = np.random.RandomState(7)
        k = (np.arange(rays) + 0.5) / rays
        phi = np.arange(rays) * math.pi * (3 - math.sqrt(5))
        r = np.sqrt(k)
        local = np.stack([r * np.cos(phi), r * np.sin(phi), np.sqrt(1 - k)], -1)
        helper = np.array([1.0, 0, 0]) if abs(normal[0]) < 0.9 else np.array([0, 1.0, 0])
        t = unit(np.cross(helper, normal))
        basis = np.stack([t, np.cross(normal, t), normal])
        dirs = local @ basis
        shape = p.shape[:-1]
        pts = p.reshape(-1, 3) + normal * 0.03 + rng.uniform(-0.012, 0.012, (p.size // 3, 3))
        dark = np.zeros((len(pts), rays), np.float32)
        group = own.group
        for c in self.cubes:
            casts = getattr(c, 'casts', True)       # True, False, or the set of groups that get this box's shadow
            if c is own or not casts or (casts is not True and group not in casts):
                continue
            if c.group != group and (LOOSE & {c.group, group} or 'body' not in (c.group, group)):
                continue
            if c.size.min() <= 0:          # cut-out sheets cast no shadow
                continue
            o = (pts - c.pivot) @ c.matrix + c.pivot
            lo, hi = c.origin + 0.005, c.origin + c.size - 0.005
            near = np.all((o > lo - reach) & (o < hi + reach), axis=1)
            if not near.any():
                continue
            o = o[near][:, None, :]
            d = (dirs @ c.matrix)[None]
            with np.errstate(divide='ignore', invalid='ignore'):
                a, b = (lo - o) / d, (hi - o) / d
            t0 = np.nanmax(np.minimum(a, b), axis=2)
            t1 = np.nanmin(np.maximum(a, b), axis=2)
            hit = (t1 > np.maximum(t0, 0)) & (t0 < reach)
            strength = np.where(hit, 1 - np.clip(t0, 0, reach) / reach, 0).astype(np.float32)
            if c.bone != own.bone or getattr(self, 'soft_joins', False):         # buried in a neighbouring limb: only seen once the joint bends
                strength[np.all((o[:, 0] > lo) & (o[:, 0] < hi), axis=1)] = 0
            dark[near] = np.maximum(dark[near], strength)
        return 1 - dark.mean(axis=1).reshape(shape)

    def render(self, rays=40, reach=5.0, shade=0.75, floor=0.0):
        self._pack()
        n = self.texture
        image = np.zeros((n, n, 4), float)
        for c in self.cubes:
            for f in c.faces:
                x, y, w, h = c.uv[f]
                local, u, v = c.face_points(f, w, h)
                rgb = np.asarray(c.paint(Face(c, f, local, u, v)), float)
                alpha = np.full((h, w, 1), 255.0)
                if rgb.shape[-1] == 4:
                    rgb, alpha = rgb[..., :3], rgb[..., 3:]
                if c.ao and rays:
                    normal = c.matrix @ np.array(NORMALS[f], float)
                    open_sky = np.maximum(self._occlusion(c, c.to_model(local), normal, rays, reach), floor)
                    rgb = rgb * (1 - c.ao * shade * (1 - open_sky)[..., None])
                tile = np.concatenate([np.clip(rgb, 0, 255), alpha], -1)
                # one texel of padding so edges never bleed
                padded = np.pad(tile, ((1, 1), (1, 1), (0, 0)), 'edge')
                image[y - 1:y + h + 1, x - 1:x + w + 1] = padded
        self.image = Image.fromarray(np.rint(image).astype(np.uint8), 'RGBA')
        return self.image

    # -- files
    def geometry(self):
        r = lambda v: round(float(v), 4) + 0.0
        width, height, offset = self.bounds
        bones = []
        for name, (pivot, parent) in self.bones.items():
            bone = {'name': name}
            if parent: bone['parent'] = parent
            bone['pivot'] = [r(-pivot[0]), r(pivot[1]), r(pivot[2])]
            cubes = []
            for c in (c for c in self.cubes if c.bone == name):
                o, s = c.origin, c.size
                cube = {'origin': [r(-(o[0] + s[0])), r(o[1]), r(o[2])], 'size': [r(v) for v in s]}
                if c.rot:
                    cube['pivot'] = [r(-c.pivot[0]), r(c.pivot[1]), r(c.pivot[2])]
                    cube['rotation'] = [r(-c.rot[0]), r(-c.rot[1]), r(c.rot[2])]
                cube['uv'] = {f: {'uv': [c.uv[f][0], c.uv[f][1]], 'uv_size': [c.uv[f][2], c.uv[f][3]]} for f in c.faces}
                cubes.append(cube)
            if cubes: bone['cubes'] = cubes
            if name in self.locators:
                bone['locators'] = {k: [r(-v[0]), r(v[1]), r(v[2])] for k, v in self.locators[name].items()}
            bones.append(bone)
        return {'format_version': '1.12.0', 'minecraft:geometry': [{
            'description': {'identifier': self.identifier, 'texture_width': self.texture, 'texture_height': self.texture,
                            'visible_bounds_width': width, 'visible_bounds_height': height, 'visible_bounds_offset': list(offset)},
            'bones': bones}]}

    def save(self, geo_path, texture_path):
        with open(geo_path, 'w') as fh:
            json.dump(self.geometry(), fh, separators=(',', ':'))
        self.image.save(texture_path, optimize=True)


# --------------------------------------------------------------------------- posing (used to write animations)
class Pose:
    """Rotations (degrees) and offsets per bone, with helpers to put a hand on a point."""
    def __init__(self, model, base=None):
        self.model = model
        self.rot = dict(base.rot) if base else {}
        self.pos = dict(base.pos) if base else {}

    def set(self, bone, rot=None, pos=None):
        if rot is not None: self.rot[bone] = tuple(rot)
        if pos is not None: self.pos[bone] = tuple(pos)
        return self

    def world(self, bone):
        """(matrix, translation) that takes rest-pose model coordinates to posed model coordinates."""
        pivot, parent = self.model.bones[bone]
        m = rot_matrix(*self.rot.get(bone, (0, 0, 0)))
        t = pivot + np.asarray(self.pos.get(bone, (0, 0, 0)), float) - m @ pivot
        if parent:
            pm, pt = self.world(parent)
            return pm @ m, pm @ t + pt
        return m, t

    def point(self, bone, p):
        m, t = self.world(bone)
        return m @ np.asarray(p, float) + t

    def reach(self, upper, lower, hand, grip, target, target_rotation, pole):
        """Bend an arm so that `grip` (rest-pose point in the hand) lands on `target` with the given orientation.
        target / target_rotation / pole are in posed model space."""
        parent = self.model.bones[upper][1]
        pm, pt = self.world(parent)
        s, e, w = (self.model.bones[b][0] for b in (upper, lower, hand))
        hand_world = np.asarray(target_rotation, float)
        wrist = np.asarray(target, float) - hand_world @ (np.asarray(grip, float) - w)
        to_parent = lambda q: pm.T @ (np.asarray(q, float) - pt)
        first, second, _ = two_bone(s + np.asarray(self.pos.get(upper, (0, 0, 0)), float), to_parent(wrist), np.linalg.norm(e - s), np.linalg.norm(w - e), to_parent(pole))
        self.rot[upper] = euler(first)
        self.rot[lower] = euler(first.T @ second)
        self.rot[hand] = euler((pm @ second).T @ hand_world)
        reached = self.point(hand, grip)
        return float(np.linalg.norm(reached - target))

    @staticmethod
    def file_rot(rot):
        return [round(-rot[0], 2) + 0.0, round(-rot[1], 2) + 0.0, round(rot[2], 2) + 0.0]

    @staticmethod
    def file_pos(pos):
        return [round(-pos[0], 3) + 0.0, round(pos[1], 3) + 0.0, round(pos[2], 3) + 0.0]


def nearest_euler(rot, reference):
    """The same rotation written with angles closest to `reference`, so blends never spin the long way round."""
    best = None
    a, b, c = rot
    for x, y, z in ((a, b, c), (a + 180, 180 - b, c + 180)):
        cand = [v - 360 * round((v - r) / 360) for v, r in zip((x, y, z), reference)]
        score = sum((v - r) ** 2 for v, r in zip(cand, reference))
        if best is None or score < best[0]:
            best = (score, tuple(cand))
    return best[1]
