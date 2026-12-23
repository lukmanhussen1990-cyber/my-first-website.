"""Small toolkit that builds Bedrock .geo.json models together with painted textures.

Every cube face gets its own area in the texture. Colours are painted from the 3D position
of each pixel, so cloth, leather and metal run smoothly from one cube to the next, and soft
shadows (ambient occlusion) are baked in from the real shape of the model.

Coordinates are the ones used in Bedrock files: the model faces -z and its right side is -x.
"""
import json
import math

import numpy as np
from PIL import Image

FACES = ("north", "south", "east", "west", "up", "down")
NORMALS = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0),
           "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


# --------------------------------------------------------------------------- noise
def _hash(ix, iy, iz, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263
         + iz.astype(np.int64) * 2147483647 + int(seed) * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFFFF) / float(0xFFFFFF)


def noise3(p, freq=1.0, seed=0):
    """Smooth value noise in 0..1 for an (..., 3) array of points."""
    q = np.asarray(p, dtype=np.float64) * np.asarray(freq, dtype=np.float64)
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (np.where(dx, f[..., 0], 1 - f[..., 0])
                     * np.where(dy, f[..., 1], 1 - f[..., 1])
                     * np.where(dz, f[..., 2], 1 - f[..., 2]))
                out = out + w * _hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed)
    return out


def fbm(p, freq=1.0, octaves=4, seed=0):
    total, amp, norm = 0, 1.0, 0
    f = np.asarray(freq, dtype=np.float64)
    for o in range(octaves):
        total = total + amp * noise3(p, f, seed + o * 17)
        norm += amp
        amp *= 0.5
        f = f * 2.03
    return total / norm


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t)
    if t.ndim == 2:
        t = t[..., None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def rgb(hexstr):
    h = hexstr.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255.0


# --------------------------------------------------------------------------- maths
def rot_matrix(file_rot):
    """Bedrock file rotation (degrees) to a matrix in the right-handed preview space."""
    x, y, z = (math.radians(v) for v in (-file_rot[0], -file_rot[1], file_rot[2]))
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return rz @ ry @ rx


def flip(p):
    return np.array([-p[0], p[1], p[2]], dtype=np.float64)


class Face:
    """Everything a painter needs to know about one cube face."""

    def __init__(self, cube, name, w, h):
        self.cube, self.name, self.w, self.h = cube, name, w, h
        s, t = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
        self.s, self.t = s, t
        o, sz, inf = np.array(cube.origin, float), np.array(cube.size, float), cube.inflate
        x0, x1 = -(o[0] + sz[0]) - inf, -o[0] + inf
        y0, y1 = o[1] - inf, o[1] + sz[1] + inf
        z0, z1 = o[2] - inf, o[2] + sz[2] + inf
        L = lambda a, b, k: a + (b - a) * k
        c = lambda v: np.full_like(s, v)
        if name == "north":
            P = (L(x1, x0, s), L(y1, y0, t), c(z0)); W, H = x1 - x0, y1 - y0
        elif name == "south":
            P = (L(x0, x1, s), L(y1, y0, t), c(z1)); W, H = x1 - x0, y1 - y0
        elif name == "east":
            P = (c(x1), L(y1, y0, t), L(z1, z0, s)); W, H = z1 - z0, y1 - y0
        elif name == "west":
            P = (c(x0), L(y1, y0, t), L(z0, z1, s)); W, H = z1 - z0, y1 - y0
        elif name == "up":
            P = (L(x1, x0, s), c(y1), L(z1, z0, t)); W, H = x1 - x0, z1 - z0
        else:
            P = (L(x1, x0, s), c(y0), L(z0, z1, t)); W, H = x1 - x0, z1 - z0
        self.P = np.stack(P, axis=-1)          # position in cube space, preview axes
        self.W, self.H = W, H                  # size in model units
        self.edge = np.minimum(np.minimum(s, 1 - s) * W, np.minimum(t, 1 - t) * H)
        self.top, self.bottom = t * H, (1 - t) * H
        self.left, self.right = s * W, (1 - s) * W
        self.side = name in ("north", "south", "east", "west")
        self.ao = np.ones_like(s)


class Cube:
    def __init__(self, origin, size, mat, density=None, inflate=0.0, rotation=None, pivot=None,
                 skip=(), mats=None, decal=None, ao=1.0, share=None, tag=None, ghost=False):
        self.origin, self.size, self.mat = list(origin), list(size), mat
        self.density, self.inflate = density, inflate
        self.rotation, self.pivot = rotation, pivot
        self.skip, self.mats, self.decal = set(skip), mats or {}, decal or {}
        self.ao_strength, self.share = ao, share
        self.tag, self.ghost = tag, ghost
        self.uv, self.mirrored = {}, False


class Bone:
    def __init__(self, name, parent=None, pivot=(0, 0, 0), rotation=None, extra=None):
        self.name, self.parent, self.pivot = name, parent, list(pivot)
        self.rotation, self.extra, self.cubes = rotation, extra or {}, []


class Model:
    def __init__(self, identifier, density=6, bounds=(3, 3, (0, 1.2, 0))):
        self.identifier, self.density, self.bounds = identifier, density, bounds
        self.bones, self.order = {}, []
        self.size = (16, 16)

    def bone(self, name, parent=None, pivot=(0, 0, 0), rotation=None, **extra):
        b = Bone(name, parent, pivot, rotation, extra)
        self.bones[name] = b
        self.order.append(name)
        return b

    def cube(self, bone, origin, size, mat, **kw):
        c = Cube(origin, size, mat, **kw)
        self.bones[bone].cubes.append(c)
        return c

    def mirror(self, pairs):
        """Create the left-side copy of right-side bones. The copy reuses the same texture."""
        swap = lambda n: n.replace("right", "left").replace("Right", "Left") if n else n
        for name in pairs:
            src = self.bones[name]
            parent = swap(src.parent)
            if parent not in self.bones:
                parent = src.parent
            r = src.rotation
            dst = self.bone(swap(name), parent, (-src.pivot[0], src.pivot[1], src.pivot[2]),
                            [r[0], -r[1], -r[2]] if r else None, **src.extra)
            for c in src.cubes:
                m = Cube((-(c.origin[0] + c.size[0]), c.origin[1], c.origin[2]), c.size, c.mat,
                         density=c.density, inflate=c.inflate, skip=c.skip, share=c, tag=c.tag,
                         ghost=c.ghost)
                if c.rotation:
                    m.rotation = [c.rotation[0], -c.rotation[1], -c.rotation[2]]
                    m.pivot = [-c.pivot[0], c.pivot[1], c.pivot[2]]
                m.mirrored = True
                dst.cubes.append(m)

    # ------------------------------------------------------------------ rest pose
    def bone_matrix(self, name):
        m = np.eye(4)
        chain = []
        while name:
            chain.append(self.bones[name])
            name = self.bones[name].parent
        for b in reversed(chain):
            if b.rotation:
                m = m @ about(rot_matrix(b.rotation), flip(b.pivot))
        return m

    def cube_matrix(self, bone, c):
        m = self.bone_matrix(bone)
        if c.rotation:
            m = m @ about(rot_matrix(c.rotation), flip(c.pivot))
        return m

    # ------------------------------------------------------------------ texture
    def paint(self, width, height, ao_dist=5.0, ao_rays=36, gutter=1):
        jobs = []
        for bn in self.order:
            for c in self.bones[bn].cubes:
                if c.share or c.ghost:
                    continue
                d = c.density or self.density
                for fn in FACES:
                    if fn in c.skip:
                        continue
                    o, s, i = c.origin, c.size, 2 * c.inflate
                    dims = {"north": (s[0], s[1]), "south": (s[0], s[1]), "east": (s[2], s[1]),
                            "west": (s[2], s[1]), "up": (s[0], s[2]), "down": (s[0], s[2])}[fn]
                    w = max(1, int(round((dims[0] + i) * d)))
                    h = max(1, int(round((dims[1] + i) * d)))
                    jobs.append((bn, c, Face(c, fn, w, h)))
        jobs.sort(key=lambda j: (-j[2].h, -j[2].w))
        x = y = row = 0
        for bn, c, f in jobs:
            if x + f.w > width:
                x, y, row = 0, y + row + gutter, 0
            if y + f.h > height:
                raise SystemExit(f"{self.identifier}: texture {width}x{height} is too small "
                                 f"(needs more than {y + f.h})")
            f.x, f.y = x, y
            c.uv[f.name] = (x, y, f.w, f.h)
            x += f.w + gutter
            row = max(row, f.h)
        self.size = (width, height)
        self.used = y + row

        boxes = []
        for bn in self.order:
            for c in self.bones[bn].cubes:
                m = self.cube_matrix(bn, c)
                o, s, i = np.array(c.origin, float), np.array(c.size, float), c.inflate
                lo = np.array([-(o[0] + s[0]) - i, o[1] - i, o[2] - i])
                hi = np.array([-o[0] + i, o[1] + s[1] + i, o[2] + s[2] + i])
                inv = np.linalg.inv(m)
                boxes.append((inv, lo, hi, c))

        dirs = hemisphere(ao_rays)
        img = np.zeros((height, width, 4))
        for bn, c, f in jobs:
            m = self.cube_matrix(bn, c)
            f.ao = self._occlusion(f, m, boxes, dirs, ao_dist)
            mat = c.mats.get(f.name, c.mat)
            col, alpha = as_rgba(mat(f))
            shade = 1 - (1 - f.ao) * c.ao_strength
            glow = alpha < 0.999
            shade = np.where(glow, 1.0, shade)
            col = col * shade[..., None]
            if f.name in c.decal:
                col, alpha = c.decal[f.name](f, col, alpha)
            block = np.dstack([np.clip(col, 0, 1), np.clip(alpha, 0, 1)])
            img[f.y:f.y + f.h, f.x:f.x + f.w] = block
        self.image = Image.fromarray((img * 255 + 0.5).astype(np.uint8), "RGBA")
        return self.image

    def _occlusion(self, f, m, boxes, dirs, dist):
        pts = f.P.reshape(-1, 3)
        pts = pts @ m[:3, :3].T + m[:3, 3]
        n = m[:3, :3] @ np.array(NORMALS[f.name], float)
        up = np.array([0, 1, 0]) if abs(n[1]) < 0.9 else np.array([1, 0, 0])
        t1 = np.cross(up, n); t1 /= np.linalg.norm(t1)
        t2 = np.cross(n, t1)
        ray = dirs[:, :1] * t1 + dirs[:, 1:2] * t2 + dirs[:, 2:] * n
        start = pts + n * 0.04
        occ = np.zeros((len(pts), len(ray)))
        for inv, lo, hi, _ in boxes:
            o = start @ inv[:3, :3].T + inv[:3, 3]
            near = np.maximum(np.maximum(lo - o, o - hi), 0)
            if np.min(np.sum(near ** 2, axis=1)) > dist * dist:
                continue
            d = ray @ inv[:3, :3].T
            with np.errstate(divide="ignore", invalid="ignore"):
                a = (lo[None, None] - o[:, None]) / d[None]
                b = (hi[None, None] - o[:, None]) / d[None]
            tn = np.nanmax(np.minimum(a, b), axis=2)
            tf = np.nanmin(np.maximum(a, b), axis=2)
            hit = (tf >= np.maximum(tn, 0)) & (tn < dist) & (tn > -0.02)
            occ = np.maximum(occ, np.where(hit, 1 - np.clip(tn, 0, dist) / dist, 0))
        ao = 1 - occ.mean(axis=1)
        return np.clip(ao, 0, 1).reshape(f.h, f.w) ** 1.15

    # ------------------------------------------------------------------ export
    def to_json(self, identifier=None, tag=None):
        r = lambda v: round(float(v), 4)
        bones = []
        for name in self.order:
            b = self.bones[name]
            j = {"name": b.name}
            if b.parent:
                j["parent"] = b.parent
            j["pivot"] = [r(v) for v in b.pivot]
            if b.rotation:
                j["rotation"] = [r(v) for v in b.rotation]
            cubes = []
            for c in b.cubes:
                if c.ghost or (tag and c.tag != tag):
                    continue
                cj = {"origin": [r(v) for v in c.origin], "size": [r(v) for v in c.size]}
                if c.inflate:
                    cj["inflate"] = r(c.inflate)
                if c.rotation:
                    cj["pivot"] = [r(v) for v in c.pivot]
                    cj["rotation"] = [r(v) for v in c.rotation]
                uv, src = {}, (c.share or c)
                for fn in FACES:
                    sn = {"east": "west", "west": "east"}.get(fn, fn) if c.mirrored else fn
                    if sn not in src.uv:
                        continue
                    x, y, w, h = src.uv[sn]
                    uv[fn] = ({"uv": [x + w, y], "uv_size": [-w, h]} if c.mirrored
                              else {"uv": [x, y], "uv_size": [w, h]})
                cj["uv"] = uv
                cubes.append(cj)
            if cubes:
                j["cubes"] = cubes
            j.update(b.extra)
            bones.append(j)
        w, h, off = self.bounds
        return {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": identifier or self.identifier, "texture_width": self.size[0],
                            "texture_height": self.size[1], "visible_bounds_width": w,
                            "visible_bounds_height": h, "visible_bounds_offset": list(off)},
            "bones": bones}]}

    def save(self, geo_path, png_path=None, parts=None):
        geo_path.parent.mkdir(parents=True, exist_ok=True)
        data = self.to_json()
        if parts:
            data["minecraft:geometry"] = [self.to_json(i, t)["minecraft:geometry"][0] for t, i in parts.items()]
        geo_path.write_text(json.dumps(data, indent=1))
        if png_path:
            png_path.parent.mkdir(parents=True, exist_ok=True)
            self.image.save(png_path, optimize=True)


def about(rot, pivot):
    m = np.eye(4)
    m[:3, :3] = rot
    m[:3, 3] = pivot - rot @ pivot
    return m


def hemisphere(n):
    """Cosine-weighted directions around +z, evenly spread."""
    i = np.arange(n) + 0.5
    r = np.sqrt(i / n)
    a = i * math.pi * (3 - math.sqrt(5))
    return np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(np.maximum(0, 1 - r * r))], axis=1)


def as_rgba(v):
    if isinstance(v, tuple):
        return v
    return v, np.ones(v.shape[:2])
