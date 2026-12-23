"""Animations: body curves of the worms become keyframes for every segment; plus a small Molang calculator for previews."""
import math, re
import numpy as np


def euler(m):
    """Rotation matrix in file space -> angles as the game wants them."""
    f = np.diag([-1.0, 1, 1])
    r = f @ m @ f
    b = math.asin(max(-1, min(1, -r[2, 0])))
    a, c = math.atan2(r[2, 1], r[2, 2]), math.atan2(r[1, 0], r[0, 0])
    return np.array([-math.degrees(a), -math.degrees(b), math.degrees(c)])


def frame(pitch, yaw, roll=0.0):
    """Matrix that turns "looking to the north" into a direction. pitch > 0 = up, yaw > 0 = towards +x."""
    p, y, r = (math.radians(v) for v in (pitch, yaw, roll))
    f = np.array([math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)])
    u = np.array([-math.sin(y) * math.sin(p), math.cos(p), math.cos(y) * math.sin(p)])
    s = np.cross(f, u)
    if r:
        u, s = u * math.cos(r) + s * math.sin(r), s * math.cos(r) - u * math.sin(r)
    return np.stack([s, u, -f], 1), f


class Spine:
    """The middle line of a worm. s = 0 at the tip of the head, growing towards the tail."""

    def __init__(self, length, parts, center):
        """parts: {bone: place on the line}, center: function s -> rest position of the middle line."""
        self.length, self.parts, self.center = length, parts, center

    def curve(self, pitch, yaw, anchor, at, roll=None, step=0.5):
        """Bends the body: angles for every place, one anchored point. Returns s -> (position, matrix)."""
        n = int(self.length / step) + 1
        s = np.linspace(-6, self.length + 6, n + 24)
        P, Y = np.array([pitch(x) for x in s], float), np.array([yaw(x) for x in s], float)
        R = np.array([roll(x) if roll else 0.0 for x in s], float)
        pr, yr = np.radians(P), np.radians(Y)
        f = np.stack([np.sin(yr) * np.cos(pr), np.sin(pr), -np.cos(yr) * np.cos(pr)], 1)
        ds = s[1] - s[0]
        run = np.concatenate([[np.zeros(3)], np.cumsum((f[1:] + f[:-1]) / 2 * ds, 0)])
        zero = np.array([np.interp(anchor, s, run[:, k]) for k in range(3)])
        pos = np.array(at, float) - (run - zero)

        def get(x):
            p = np.array([np.interp(x, s, pos[:, k]) for k in range(3)])
            return p, frame(np.interp(x, s, P), np.interp(x, s, Y), np.interp(x, s, R))[0]
        return get

    def pose(self, get):
        """Offsets and angles for all bones."""
        out = {}
        for bone, x in self.parts.items():
            p, m = get(x)
            out[bone] = {"position": p - self.center(x), "rotation": euler(m)}
        return out


def film(spine, length, shape, fps=10, loop=False, extra=None):
    """Samples shape(t) -> curve into keyframes. extra(t) -> more channels {bone: {channel: value}}."""
    n = max(2, int(round(length * fps)))
    times = [round(length * i / n, 4) for i in range(n + 1)]
    bones = {}
    for i, t in enumerate(times):
        ps = spine.pose(shape(0.0 if loop and i == n else t))
        for b, c in (extra(0.0 if loop and i == n else t) if extra else {}).items():
            ps.setdefault(b, {}).update(c)
        for b, c in ps.items():
            for ch, v in c.items():
                v = np.array(v, float)
                keys = bones.setdefault(b, {}).setdefault(ch, [])
                if ch == "rotation" and keys:
                    v = v + 360 * np.round((keys[-1][1] - v) / 360)
                keys.append((t, v))
    return {"length": length, "loop": loop, "bones": bones}


def pack(anim):
    """Finished animation for the file. Channels that never change become one value."""
    out = {"loop": anim["loop"]} if anim["loop"] else {}
    if anim["length"]:
        out["animation_length"] = round(anim["length"], 4)
    if anim.get("hold"):
        out["loop"] = "hold_on_last_frame"
    if anim.get("override"):
        out["override_previous_animation"] = True
    bones = {}
    r = lambda v: [round(float(x), 2) + 0.0 for x in v]
    for b, chans in anim["bones"].items():
        o = {}
        for ch, keys in chans.items():
            if not isinstance(keys, list) or (keys and isinstance(keys[0], str)) or (keys and isinstance(keys[0], (int, float))):
                o[ch] = keys
                continue
            vs = np.array([k[1] for k in keys])
            base = 1.0 if ch == "scale" else 0.0
            if np.abs(vs - base).max() < 0.004:
                continue
            if np.abs(vs - vs[0]).max() < 0.004:
                o[ch] = r(vs[0])
                continue
            thin = [keys[0]]
            for i in range(1, len(keys) - 1):  # leave out keys on a straight line
                (ta, a), (tb, c), (t, v) = thin[-1], keys[i + 1], keys[i]
                if np.abs(a + (c - a) * (t - ta) / (tb - ta) - v).max() > (0.003 if ch == "scale" else 0.06):
                    thin.append(keys[i])
            thin.append(keys[-1])
            o[ch] = {f"{t:g}": r(v) for t, v in thin}
        if o:
            bones[b] = o
    out["bones"] = bones
    return out


# ------------------------------------------------------------------ previews
def _call(name, a):
    d = math.radians
    return {"sin": lambda x: math.sin(d(x)), "cos": lambda x: math.cos(d(x)), "abs": abs, "min": min, "max": max, "pow": pow, "sqrt": math.sqrt, "exp": math.exp, "floor": math.floor,
            "clamp": lambda x, lo, hi: max(lo, min(hi, x)), "mod": lambda x, y: x % y, "lerp": lambda x, y, k: x + (y - x) * k, "random": lambda lo, hi: (lo + hi) / 2,
            "ceil": math.ceil, "round": round, "atan2": lambda y, x: math.degrees(math.atan2(y, x)), "hermite_blend": lambda t: 3 * t * t - 2 * t ** 3}[name](*a)


def molang(e, env):
    """Works out one Molang expression without "?" (the previews need no more)."""
    if isinstance(e, (int, float)):
        return float(e)
    py = re.sub(r"\bmath\.(\w+)\(", r"_m('\1',", e.lower()).replace("&&", " and ").replace("||", " or ").replace("!q", " not q")
    py = re.sub(r"\b(query|q)\.property\('(?:rdp:)?(\w+)'\)", r"_v['p.\2']", py)
    py = re.sub(r"\b(?:query|q)\.(\w+)", r"_v['q.\1']", py)
    py = re.sub(r"\b(?:variable|v)\.(\w+)", r"_v['v.\1']", py)
    return float(eval(py, {"_m": lambda n, *a: _call(n, a), "_v": env}))


def sample(anim, t, env=None):
    """Pose of an animation at one moment."""
    env = {"q.anim_time": t, "q.life_time": t, **(env or {})}
    if anim["loop"] and anim["length"]:
        t = t % anim["length"]
    t = min(t, anim["length"]) if anim["length"] else t
    out = {}
    for b, chans in anim["bones"].items():
        o = {}
        for ch, keys in chans.items():
            if isinstance(keys, (str, int, float)):
                o[ch] = np.array([molang(keys, env)] * 3)
            elif isinstance(keys[0], (str, int, float)):
                o[ch] = np.array([molang(k, env) for k in keys])
            else:
                ts = [k[0] for k in keys]
                i = max(0, min(len(ts) - 2, int(np.searchsorted(ts, t, "right")) - 1))
                k = (t - ts[i]) / (ts[i + 1] - ts[i])
                o[ch] = keys[i][1] + (keys[i + 1][1] - keys[i][1]) * max(0, min(1, k))
        out[b] = o
    return out


def add(*poses):
    """Several animations at the same time: angles and places add up, sizes multiply."""
    out = {}
    for p in poses:
        for b, c in p.items():
            o = out.setdefault(b, {"rotation": np.zeros(3), "position": np.zeros(3), "scale": np.ones(3)})
            o["rotation"] = o["rotation"] + c.get("rotation", 0)
            o["position"] = o["position"] + c.get("position", 0)
            o["scale"] = o["scale"] * c.get("scale", 1)
    return out
