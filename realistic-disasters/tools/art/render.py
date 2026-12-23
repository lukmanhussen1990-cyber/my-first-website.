"""A small software renderer to look at the models before they go into the game (light and texture like in the game)."""
import numpy as np
from PIL import Image


def look(yaw=35, pitch=20, dist=40, target=(0, 8, 0), fov=40):
    """Camera that looks at the target. yaw 0 = from the front (north side)."""
    y, p = np.radians(yaw), np.radians(pitch)
    d = np.array([np.sin(y) * np.cos(p), np.sin(p), -np.cos(y) * np.cos(p)])
    eye = np.array(target, float) + d * dist
    f = -d
    # File space is mirrored in x, so "right" is mirrored, too.
    r = -np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r)
    u = -np.cross(r, f)
    return eye, r, u / np.linalg.norm(u), f, 1 / np.tan(np.radians(fov) / 2)


class Scene:
    def __init__(self, size=(640, 480), cam=None, sky=("#7f9cc0", "#c9d6e2"), ss=2, light=1.0):
        self.w, self.h = size[0] * ss, size[1] * ss
        self.ss, self.cam, self.light = ss, cam or look(), light
        c = [np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)], float) / 255 for s in sky]
        t = np.linspace(0, 1, self.h)[:, None, None]
        self.img = np.broadcast_to(c[0] * (1 - t) + c[1] * t, (self.h, self.w, 3)).copy()
        self.z = np.full((self.h, self.w), np.inf)
        self.later = []

    def quad(self, corners, tex, uv, normal=None, two_sided=True, glow=None, blend=False, tint=(1, 1, 1), lit=True, add=False, alpha=1.0, cut=0.5):
        """corners: top left, top right, bottom right, bottom left. uv: (x, y, w, h) in texels."""
        eye, r, u, f, k = self.cam
        P = np.asarray(corners, float) - eye
        x, y, z = P @ r, P @ u, P @ f
        if (z < 0.05).all():
            return
        if (z < 0.05).any():
            return self.split(corners, tex, uv, normal, two_sided, glow, blend, tint, lit, add, alpha, cut)
        s = self.h / 2
        sx, sy = self.w / 2 + x / z * k * s, self.h / 2 - y / z * k * s
        area = (sx[1] - sx[0]) * (sy[3] - sy[0]) - (sx[3] - sx[0]) * (sy[1] - sy[0])
        front = area > 0
        if abs(area) < 1e-9 or (not front and not two_sided):
            return
        x0, x1 = int(max(0, np.floor(sx.min()))), int(min(self.w, np.ceil(sx.max()) + 1))
        y0, y1 = int(max(0, np.floor(sy.min()))), int(min(self.h, np.ceil(sy.max()) + 1))
        if x0 >= x1 or y0 >= y1:
            return
        job = (z.mean(), (sx, sy, z, x0, x1, y0, y1), tex, uv, normal, glow, tint, lit, add, alpha, cut)
        if blend or add:
            self.later.append(job)
        else:
            self.fill(job, False)

    def split(self, corners, tex, uv, *rest):
        c = np.asarray(corners, float)
        mid = lambda a, b: (a + b) / 2
        m = [mid(c[0], c[1]), mid(c[1], c[2]), mid(c[2], c[3]), mid(c[3], c[0])]
        if max(np.linalg.norm(c[0] - c[1]), np.linalg.norm(c[0] - c[3])) < 0.5:
            return
        o = c.mean(0)
        x, y, w, h = uv
        for cc, q in (((c[0], m[0], o, m[3]), (x, y, w / 2, h / 2)), ((m[0], c[1], m[1], o), (x + w / 2, y, w / 2, h / 2)), ((o, m[1], c[2], m[2]), (x + w / 2, y + h / 2, w / 2, h / 2)), ((m[3], o, m[2], c[3]), (x, y + h / 2, w / 2, h / 2))):
            self.quad(cc, tex, q, *rest)

    def fill(self, job, blending):
        _, (sx, sy, z, x0, x1, y0, y1), tex, uv, normal, glow, tint, lit, add, alpha, cut = job
        X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        done = np.zeros(X.shape, bool)
        for tri in ((0, 1, 2), (0, 2, 3)):
            a, b, c = tri
            den = (sy[b] - sy[c]) * (sx[a] - sx[c]) + (sx[c] - sx[b]) * (sy[a] - sy[c])
            if abs(den) < 1e-9:
                continue
            la = ((sy[b] - sy[c]) * (X - sx[c]) + (sx[c] - sx[b]) * (Y - sy[c])) / den
            lb = ((sy[c] - sy[a]) * (X - sx[c]) + (sx[a] - sx[c]) * (Y - sy[c])) / den
            lc = 1 - la - lb
            m = (la >= -1e-6) & (lb >= -1e-6) & (lc >= -1e-6) & ~done
            if not m.any():
                continue
            done |= m
            iz = la / z[a] + lb / z[b] + lc / z[c]
            zz = 1 / iz
            U, V = np.array([0, 1, 1, 0.0]), np.array([0, 0, 1, 1.0])
            uu = (la * U[a] / z[a] + lb * U[b] / z[b] + lc * U[c] / z[c]) * zz
            vv = (la * V[a] / z[a] + lb * V[b] / z[b] + lc * V[c] / z[c]) * zz
            H, W = tex.shape[:2]
            tx = np.clip(np.floor(uv[0] + uu * uv[2] - (1e-6 if uv[2] > 0 else -1e-6)), None, None).astype(int) % W
            ty = np.floor(uv[1] + vv * uv[3] - 1e-6).astype(int) % H
            sub = self.z[y0:y1, x0:x1]
            m &= zz < sub - 1e-7
            if not m.any():
                continue
            t = tex[ty[m], tx[m]]
            rgb, al = t[:, :3] * np.array(tint), t[:, 3] * alpha
            if lit and normal is not None:
                n = normal / (np.linalg.norm(normal) or 1)
                k = (0.725 + 0.275 * n[1] - 0.1 * n[0] ** 2 + 0.1 * n[2] ** 2) * self.light  # the light formula of the game for mobs
            else:
                k = 1.0
            if glow == "low":  # low alpha glows, alpha 0 is a hole
                g = 1 - al
                keep = al > 0.004
                rgb = rgb * (k + (1 - k) * g)[:, None]
                al = np.ones_like(al)
            elif blending:
                keep = al > 0.004
                rgb = rgb * k
            else:
                keep = al > cut
                rgb = rgb * k
                al = np.ones_like(al)
            iy, ix = np.nonzero(m)
            iy, ix, rgb, al, d = iy[keep], ix[keep], rgb[keep], al[keep], zz[m][keep]
            img = self.img[y0:y1, x0:x1]
            if add:
                img[iy, ix] = img[iy, ix] + rgb * al[:, None]
            else:
                img[iy, ix] = img[iy, ix] * (1 - al[:, None]) + rgb * al[:, None]
            if not blending:
                sub[iy, ix] = d

    def model(self, model, tex=None, pose=None, at=(0, 0, 0), yaw=0, scale=1.0, uv_shift=(0, 0), hide=(), **k):
        """Draws a model. The colours of the texture are used as they are; the renderer adds the light of the game."""
        tex = model.image if tex is None else tex
        ps = model.pose(pose)
        c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]) * scale
        for cube in model.cubes:
            if cube.bone in hide: continue
            m, off = model.place(cube, ps)
            m, o2 = R @ m, R @ off + np.array(at, float)
            for f in cube.faces:
                lo, hi = cube.o - cube.inflate, cube.o + cube.s + cube.inflate
                q = {"north": [(lo[0], hi[1], lo[2]), (hi[0], hi[1], lo[2]), (hi[0], lo[1], lo[2]), (lo[0], lo[1], lo[2])],
                     "south": [(hi[0], hi[1], hi[2]), (lo[0], hi[1], hi[2]), (lo[0], lo[1], hi[2]), (hi[0], lo[1], hi[2])],
                     "east": [(lo[0], hi[1], hi[2]), (lo[0], hi[1], lo[2]), (lo[0], lo[1], lo[2]), (lo[0], lo[1], hi[2])],
                     "west": [(hi[0], hi[1], lo[2]), (hi[0], hi[1], hi[2]), (hi[0], lo[1], hi[2]), (hi[0], lo[1], lo[2])],
                     "up": [(lo[0], hi[1], hi[2]), (hi[0], hi[1], hi[2]), (hi[0], hi[1], lo[2]), (lo[0], hi[1], lo[2])],
                     "down": [(lo[0], lo[1], lo[2]), (hi[0], lo[1], lo[2]), (hi[0], lo[1], hi[2]), (lo[0], lo[1], hi[2])]}[f]
                from model import NORMAL
                u = cube.uv[f]
                self.quad(np.array(q) @ m.T + o2, tex, (u[0] + uv_shift[0] * tex.shape[1], u[1] + uv_shift[1] * tex.shape[0], u[2], u[3]), normal=m @ np.array(NORMAL[f], float), **k)

    def ground(self, tex, size=4, y=0, tile=16.0):
        for i in range(-size, size):
            for j in range(-size, size):
                a, b = i * tile, j * tile
                self.quad([(a, y, b), (a + tile, y, b), (a + tile, y, b + tile), (a, y, b + tile)], tex, (0, 0, tex.shape[1], tex.shape[0]), normal=np.array([0, 1.0, 0]))

    def finish(self, path=None):
        self.later.sort(key=lambda j: -j[0])
        for j in self.later:
            self.fill(j, True)
        a = np.clip(self.img, 0, 1)
        im = Image.fromarray((a * 255).astype(np.uint8)).resize((self.w // self.ss, self.h // self.ss), Image.LANCZOS)
        if path:
            im.save(path)
        return im


def sheet(images, cols, path, pad=4):
    w, h = max(i.width for i in images), max(i.height for i in images)
    rows = (len(images) + cols - 1) // cols
    out = Image.new("RGB", (cols * (w + pad), rows * (h + pad)), "#202020")
    for n, i in enumerate(images):
        out.paste(i, ((n % cols) * (w + pad), (n // cols) * (h + pad)))
    out.save(path)
    return out
