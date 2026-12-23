"""Builds entity and block models: bones, cubes, a texture atlas with one patch per face, and light that is baked into it."""
import json, math, os
import numpy as np
from PIL import Image

FACES = ("north", "south", "east", "west", "up", "down")
# Direction of every face in the numbers of the file. The game mirrors x, so "east" is the side with the smaller x.
NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (-1, 0, 0), "west": (1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


def rot(r):
    """Rotation matrix in file space: first x, then y, then z."""
    x, y, z = (math.radians(v) for v in r)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    # The view space is mirrored in x: M = F * Rz(z) * Ry(-y) * Rx(-x) * F with F = diag(-1, 1, 1).
    rx = np.array([[1, 0, 0], [0, cx, sx], [0, -sx, cx]])
    ry = np.array([[cy, 0, -sy], [0, 1, 0], [sy, 0, cy]])
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    f = np.diag([-1.0, 1, 1])
    return f @ rz @ ry @ rx @ f


class Cube:
    def __init__(self, bone, origin, size, paint, inflate=0.0, rotation=None, pivot=None, faces=FACES, density=1.0, tag=None, shade=True, coarse=None, share=None):
        """coarse: {face: (factor across, factor down)} for faces of which little can be seen. share: cubes with the same key use the same patch."""
        self.bone, self.o, self.s = bone, np.array(origin, float), np.array(size, float)
        self.coarse, self.share, self.copy = coarse or {}, share, False
        self.paint, self.inflate, self.rotation, self.density, self.tag, self.shade = paint, inflate, rotation, density, tag, shade
        self.pivot = np.array(pivot, float) if pivot is not None else self.o + self.s / 2
        x, y, z = self.s
        flat = {"north": x * y, "south": x * y, "east": z * y, "west": z * y, "up": x * z, "down": x * z}
        self.faces = [f for f in faces if flat[f] > 1e-6]
        self.uv = {}

    def dims(self, face):
        x, y, z = self.s
        w, h = {"north": (x, y), "south": (x, y), "east": (z, y), "west": (z, y), "up": (x, z), "down": (x, z)}[face]
        a, b = self.coarse.get(face, (1, 1))
        return max(1, int(round(w * self.density * a))), max(1, int(round(h * self.density * b)))

    def points(self, face):
        """Positions of the texels of a face, rows from top to bottom, in file space without rotation."""
        nu, nv = self.dims(face)
        u, v = np.meshgrid((np.arange(nu) + 0.5) / nu, (np.arange(nv) + 0.5) / nv)
        lo, hi = self.o - self.inflate, self.o + self.s + self.inflate
        L = lambda a, b, t: a + (b - a) * t
        if face == "north": p = (L(lo[0], hi[0], u), L(hi[1], lo[1], v), np.full_like(u, lo[2]))
        elif face == "south": p = (L(hi[0], lo[0], u), L(hi[1], lo[1], v), np.full_like(u, hi[2]))
        elif face == "east": p = (np.full_like(u, lo[0]), L(hi[1], lo[1], v), L(hi[2], lo[2], u))
        elif face == "west": p = (np.full_like(u, hi[0]), L(hi[1], lo[1], v), L(lo[2], hi[2], u))
        elif face == "up": p = (L(lo[0], hi[0], u), np.full_like(u, hi[1]), L(hi[2], lo[2], v))
        else: p = (L(lo[0], hi[0], u), np.full_like(u, lo[1]), L(lo[2], hi[2], v))
        return np.stack(p, -1), u, v


class Model:
    def __init__(self, name, texture=(64, 64), bounds=(2, 2, (0, 1, 0)), density=1.0):
        self.name, self.tw, self.th, self.bounds, self.density = name, texture[0], texture[1], bounds, density
        self.bones, self.cubes = {}, []

    def bone(self, name, pivot=(0, 0, 0), parent=None, rotation=None, **more):
        self.bones[name] = {"name": name, "pivot": np.array(pivot, float), "parent": parent, "rotation": rotation, "more": more}
        return name

    def cube(self, bone, origin, size, paint, density=None, **k):
        c = Cube(bone, origin, size, paint, density=density or self.density, **k)
        self.cubes.append(c)
        return c

    def box(self, bone, center, size, paint, **k):
        c, s = np.array(center, float), np.array(size, float)
        return self.cube(bone, c - s / 2, s, paint, **k)

    # ------------------------------------------------------------ geometry
    def pose(self, extra=None):
        """Matrix (3x3) and offset of every bone. "extra" gives rotation, position and scale from an animation."""
        out = {}

        def get(name):
            if name in out:
                return out[name]
            b = self.bones[name]
            e = (extra or {}).get(name, {})
            r = np.array(b["rotation"] or (0, 0, 0), float) + np.array(e.get("rotation", (0, 0, 0)), float)
            s = np.array(e.get("scale", (1, 1, 1)), float)
            t = np.array(e.get("position", (0, 0, 0)), float)
            m = rot(r) @ np.diag(s)
            p = b["pivot"]
            off = p + t - m @ p
            if b["parent"]:
                pm, po = get(b["parent"])
                m, off = pm @ m, pm @ off + po
            out[name] = (m, off)
            return out[name]
        for n in self.bones:
            get(n)
        return out

    def place(self, cube, pose):
        m, off = pose[cube.bone]
        if cube.rotation is not None:
            r = rot(cube.rotation)
            return m @ r, m @ (cube.pivot - r @ cube.pivot) + off
        return m, off

    # ------------------------------------------------------------ texture
    def pack(self, gap=1):
        first = {}
        for c in self.cubes:
            c.copy = c.share is not None and first.setdefault(c.share, c) is not c
        faces = [(c, f, *c.dims(f)) for c in self.cubes if not c.copy for f in c.faces]
        faces.sort(key=lambda q: (-q[3], -q[2]))
        x = y = row = 0
        for c, f, w, h in faces:
            if x + w + gap > self.tw:
                x, y, row = 0, y + row, 0
            if y + h + gap > self.th + gap:
                raise SystemExit(f"{self.name}: texture {self.tw}x{self.th} is full ({sum((a[2] + gap) * (a[3] + gap) for a in faces)} texels needed)")
            c.uv[f] = (x, y, w, h)
            x += w + gap
            row = max(row, h + gap)
        self.used = (y + row) / self.th
        for c in self.cubes:
            if c.copy:
                c.uv = first[c.share].uv
                c.faces = [f for f in c.faces if f in c.uv]

    def bake(self, light=True, rays=24, reach=6.0, strength=0.75, seed=1, share=1):
        """Paints every face. Corners and folds get darker (ambient occlusion), undersides too."""
        self.pack()
        rng = np.random.default_rng(seed)
        pose = self.pose()
        solid = [c for c in self.cubes if c.shade]
        M, O, L, H = [], [], [], []
        for c in solid:
            m, off = self.place(c, pose)
            i = np.linalg.pinv(m)
            M.append(i); O.append(-i @ off); L.append(c.o - c.inflate); H.append(c.o + c.s + c.inflate)
        M, O, L, H = map(np.array, (M, O, L, H)) if solid else (None,) * 4
        img = np.zeros((self.th, self.tw, 4))
        dirs = rng.normal(size=(rays, 3))
        dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
        for c in self.cubes:
            if c.copy:
                continue
            m, off = self.place(c, pose)
            for f in c.faces:
                p, u, v = c.points(f)
                n = m @ np.array(NORMAL[f], float)
                n /= np.linalg.norm(n) or 1
                w = p @ m.T + off
                ctx = {"face": f, "u": u, "v": v, "n": n, "cube": c, "w": w, "model": self}
                col = np.asarray(c.paint(p, ctx), float)
                if col.shape[-1] == 3:
                    col = np.concatenate([col, np.ones(col.shape[:-1] + (1,))], -1)
                if light and c.shade and strength > 0:
                    d = dirs + n * 1.02
                    d /= np.linalg.norm(d, axis=1, keepdims=True)
                    start = (w + n * 0.06).reshape(-1, 3)
                    hit = np.zeros((len(start), len(d)))
                    ctr = start.mean(0)
                    rad = np.linalg.norm(start - ctr, axis=1).max() + reach
                    for k in range(len(solid)):
                        cc = (L[k] + H[k]) / 2
                        near = np.linalg.norm(M[k] @ ctr + O[k] - cc) - np.linalg.norm(H[k] - L[k]) / 2
                        if near > rad * 1.05:
                            continue
                        s, r = start @ M[k].T + O[k], d @ M[k].T
                        r = np.where(np.abs(r) < 1e-9, 1e-9, r)
                        t1, t2 = (L[k] - s)[:, None, :] / r[None], (H[k] - s)[:, None, :] / r[None]
                        a, b = np.minimum(t1, t2).max(-1), np.maximum(t1, t2).min(-1)
                        ok = (b > np.maximum(a, 0)) & (a < reach)
                        hit = np.maximum(hit, np.where(ok, 1 - np.maximum(a, 0) / reach, 0))
                    ao = 1 - strength * hit.mean(1).reshape(u.shape)
                    glow = 1 - np.clip((1 - col[..., 3]) * 1.6, 0, 1) if ctx.get("emissive", True) else 1
                    sky = 0.88 + 0.12 * n[1]
                    k = 1 - (1 - ao * sky) * glow
                    # Shadows are a little cooler and richer than the light.
                    col[..., :3] = col[..., :3] ** (1 + (1 - k)[..., None] * 0.35) * k[..., None]
                x, y, nu, nv = c.uv[f]
                img[y:y + nv, x:x + nu] = np.clip(col, 0, 1)
                # The gap repeats the edge so that nothing shines through.
                if x + nu < self.tw: img[y:y + nv, x + nu] = img[y:y + nv, x + nu - 1]
                if y + nv < self.th: img[y + nv, x:min(x + nu + 1, self.tw)] = img[y + nv - 1, x:min(x + nu + 1, self.tw)]
        self.image = img
        return img

    def repaint(self, fn):
        """A second texture for the same model, for example with a glowing gut: fn(colours) on the finished picture."""
        return fn(self.image.copy())

    # ------------------------------------------------------------ files
    def geometry(self):
        r = lambda v: [round(float(x), 4) + 0.0 for x in v]
        bones = []
        for b in self.bones.values():
            o = {"name": b["name"], "pivot": r(b["pivot"])}
            if b["parent"]: o["parent"] = b["parent"]
            if b["rotation"]: o["rotation"] = r(b["rotation"])
            o.update(b["more"])
            cubes = []
            for c in self.cubes:
                if c.bone != b["name"]: continue
                q = {"origin": r(c.o), "size": r(c.s)}
                if c.inflate: q["inflate"] = round(c.inflate, 4)
                if c.rotation is not None: q["pivot"], q["rotation"] = r(c.pivot), r(c.rotation)
                q["uv"] = {f: {"uv": [c.uv[f][0], c.uv[f][1]], "uv_size": [c.uv[f][2], c.uv[f][3]]} for f in c.faces}
                cubes.append(q)
            if cubes: o["cubes"] = cubes
            bones.append(o)
        w, h, off = self.bounds
        return {"description": {"identifier": f"geometry.rdp.{self.name}", "texture_width": self.tw, "texture_height": self.th, "visible_bounds_width": w, "visible_bounds_height": h, "visible_bounds_offset": list(off)}, "bones": bones}


def save_png(path, img, mode="RGBA"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    a = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    if a.ndim == 3 and a.shape[2] == 3:
        a = np.concatenate([a, np.full(a.shape[:2] + (1,), 255, np.uint8)], 2)
    Image.fromarray(a, "RGBA").save(path, optimize=True)


def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
