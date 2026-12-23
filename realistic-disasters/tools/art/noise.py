"""Seamless noise and colour helpers. Everything works on numpy arrays."""
import numpy as np


def _hash(i, j, k, seed):
    n = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + k.astype(np.int64) * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 16)) * 2246822519) & 0xFFFFFFFF
    return ((n ^ (n >> 13)) & 0xFFFFFF) / 0xFFFFFF


def hash3(p, seed=0):
    p = np.floor(np.asarray(p, float)).astype(np.int64)
    return _hash(p[..., 0], p[..., 1], p[..., 2], seed)


def value(p, seed=0, period=None):
    """Value noise, 0 to 1. "period" makes it repeat (one number per axis, 0 = endless)."""
    p = np.asarray(p, float)
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                q = [i[..., 0] + a, i[..., 1] + b, i[..., 2] + c]
                if period is not None:
                    q = [np.mod(v, n) if n else v for v, n in zip(q, period)]
                w = (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
                out = out + w * _hash(q[0], q[1], q[2], seed)
    return out


def fbm(p, octaves=4, seed=0, gain=0.5, period=None):
    p = np.asarray(p, float)
    total, amp, norm = 0, 1.0, 0
    for o in range(octaves):
        total = total + amp * value(p * 2 ** o, seed + o * 17, None if period is None else [n * 2 ** o for n in period])
        norm += amp
        amp *= gain
    return total / norm


def cells(p, seed=0, period=None):
    """Worley noise: distance to the nearest point, distance to the border between two cells, random number of the cell."""
    p = np.asarray(p, float)
    i = np.floor(p).astype(np.int64)
    d1 = np.full(p.shape[:-1], 9.0)
    d2 = np.full(p.shape[:-1], 9.0)
    idn = np.zeros(p.shape[:-1])
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                q = np.stack([i[..., 0] + a, i[..., 1] + b, i[..., 2] + c], -1)
                w = q if period is None else np.stack([np.mod(q[..., n], period[n]) if period[n] else q[..., n] for n in range(3)], -1)
                o = np.stack([_hash(w[..., 0], w[..., 1], w[..., 2], seed + s) for s in (1, 2, 3)], -1)
                d = np.linalg.norm(q + o - p, axis=-1)
                r = _hash(w[..., 0], w[..., 1], w[..., 2], seed + 7)
                near = d < d1
                d2 = np.where(near, d1, np.minimum(d2, d))
                idn = np.where(near, r, idn)
                d1 = np.where(near, d, d1)
    return d1, d2 - d1, idn


def hexc(s):
    s = s.lstrip("#")
    return np.array([int(s[i:i + 2], 16) for i in range(0, 6, 2)], float) / 255


def ramp(t, colors, steps=0):
    """Colour from a list of hex colours, 0 to 1. "steps" cuts it into so many tones."""
    c = np.array([hexc(x) if isinstance(x, str) else x for x in colors], float)
    t = np.clip(np.asarray(t, float), 0, 1)
    if steps:
        t = np.round(t * (steps - 1)) / (steps - 1)
    x = t * (len(c) - 1)
    i = np.minimum(np.floor(x).astype(int), len(c) - 2)
    f = (x - i)[..., None]
    return c[i] * (1 - f) + c[i + 1] * f


def mix(a, b, k):
    k = np.asarray(k, float)
    if k.ndim < np.ndim(a) or k.ndim < np.ndim(b):
        k = k[..., None]
    return np.asarray(a) * (1 - k) + np.asarray(b) * k


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
