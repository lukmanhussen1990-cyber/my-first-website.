"""Shot definitions for Episode 28 "Dave": you're done with Dale. He knocks on your door: "Meet my twin brother...
Dave." Dave looks exactly like Dale, except with a mustache. You lock the door, slide down it and cry. That night your
window slowly opens: Dale and Dave sneak in like thieves, tiptoeing in black masks, and slide in on each side of you -
spooning. You call the police; at the sirens they dive out of the window and run. But they'll be back. You can't take
it anymore: you grab a gun and put it to your head - then two pairs of arms wrap around you. Dale takes the gun, Dave
squeezes you tight. "Don't do it, buddy... who else are we gonna spoon?"
Same pipeline as before (imports episode 27 -> 26 -> ...). Dave is the recipe variant dale_ref_dave (the same Dale
with a black moustache, a yellow polo and cream trousers). Costumes and props are scene objects built here: the thief
masks and beanies are designed flat with smooth outlines and wrapped onto each character's own face and scalp (draped,
then skinned from the skin under them, the mask with the face's shape keys, so it moves with the expressions); the
pistol is built from boxes. The sneak is CMU 120_09 ("Mickey sneaking walk")."""
import bpy, bmesh, json, math, os, random, re, sys, importlib.util
from mathutils import Vector, Euler, Matrix
import lib
from lib import (empty, mat_flat, mat_tex, box, plane, decal, cylinder, world_color, sun, area, point, Cam, key_loc,
                 key_rot, key_scale)
import cuts

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "world"))
import neighborhood as nb  # noqa: E402
import rooms, living, cast, family as fam  # noqa: E402


def _load(modname, folder):
    spec = importlib.util.spec_from_file_location(modname, os.path.join(_HERE, "..", folder, "shots.py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[modname] = m
    spec.loader.exec_module(m)
    return m


ep27 = _load("ep27shots", "ep27")         # newest episode (its chain: 26, 25, ... 1)
ep26, ep25, ep24, ep23, ep2, ep1 = ep27.ep26, ep27.ep25, ep27.ep24, ep27.ep23, ep27.ep2, ep27.ep1
_OWN = {"SHOTS", "FREEZE", "POST", "TWO_D", "shot", "test", "BREATH", "NO_BLINK", "frames_of", "at", "dc", "vo_words",
        "say", "cuts", "lib", "bpy", "bmesh", "json", "math", "os", "random", "re", "sys", "importlib", "Vector", "Euler",
        "Matrix", "nb", "rooms", "living", "cast", "fam", "ep27", "ep26", "ep25", "ep24", "ep23", "ep2", "ep1"}
for _k in dir(ep27):                       # every helper, face and set name of episode 27 (and what it imported)
    if not _k.startswith("__") and _k not in _OWN and not re.fullmatch(r"sh\d+|t_\w+", _k):
        globals()[_k] = getattr(ep27, _k)
_update, _low_z, _body_rest = ep24._update, ep27._low_z, ep27._body_rest
SLEEPY, BLISS, DEAD_INSIDE = ep23.SLEEPY, ep23.BLISS, ep23.DEAD_INSIDE
lie, place, lie_side, lie_back, arm_ik = ep23.lie, ep23.place, ep23.lie_side, ep23.lie_back, ep23.arm_ik
duvet_over, hide_flat_duvet, duvet_z, bounce = ep23.duvet_over, ep23.hide_flat_duvet, ep23.duvet_z, ep23.bounce
love, BED_YH, over, head = ep23.love, ep23.BED_YH, ep23.over, ep23.head
SIDE_PX, SIDE_NX, CURL, LONG, BACK_ROT = ep23.SIDE_PX, ep23.SIDE_NX, ep23.CURL, ep23.LONG, ep23.BACK
on_bone = ep2.on_bone
ep9, ep15 = ep23.ep9, ep23.ep15
SLEEP, closeup, hide = ep23.SLEEP, ep23.closeup, ep23.hide
your_room, you_in_bed, spoon3, pops, HEART = ep23.your_room, ep23.you_in_bed, ep23.spoon3, ep23.pops, ep23.HEART
sob, fountain, tears = ep15.sob, ep15.tears, ep24.tears
loop_move, RUN = ep9.loop_move, ep9.RUN
SQUAT, CROUCH = ep2.SQUAT, ep25.CROUCH
WINCE = {"eyeBlinkLeft": 1.0, "eyeBlinkRight": 1.0, "eyeSquintLeft": 0.8, "eyeSquintRight": 0.8, "browDownLeft": 0.75,
         "browDownRight": 0.75, "mouthFrownLeft": 0.6, "mouthFrownRight": 0.6, "mouthPressLeft": 0.5,
         "mouthPressRight": 0.5, "noseSneerLeft": 0.45, "noseSneerRight": 0.45, "cheekSquintLeft": 0.4,
         "cheekSquintRight": 0.4}
SQUISH = {"eyeWideLeft": 1.0, "eyeWideRight": 1.0, "cheekPuff": 0.9, "mouthFunnel": 0.35, "mouthPucker": 0.4,
          "browInnerUp": 0.8, "browOuterUpLeft": 0.6, "browOuterUpRight": 0.6}
D28 = os.path.join(lib.SCRATCH, "ep28", "decals")
D23 = ep23.D23

SHOTS = {}
FREEZE = {}                 # shot -> frame held to the end (render_shot.py)
POST = {}                   # shot -> post effects composited onto the rendered frames (post_fx.py)
TWO_D = {}


def shot(fn):
    """Register a shot (keyed to and rendered at its real length on the voiceover); every character breathes and
    blinks."""
    def run():
        _current[0] = fn.__name__
        fn()
        n = cuts.render_len(fn.__name__)
        for r in [o for o in bpy.data.objects if o.type == "ARMATURE"]:
            breathe(r, n, *BREATH.get(r.name, {}).get(fn.__name__, CALM), seed=f"{r.name}{fn.__name__}")
            if (fn.__name__, r.name) not in NO_BLINK:
                auto_blink(r, n, seed=f"{r.name}{fn.__name__}")
        return n
    run.__name__, run.__doc__ = fn.__name__, fn.__doc__
    SHOTS[fn.__name__] = run
    return run


def test(n):
    """A test setup (not in the cut list): rendered like a shot of n frames."""
    def deco(fn):
        def run():
            _current[0] = fn.__name__
            fn()
            return n
        run.__name__ = fn.__name__
        SHOTS[fn.__name__] = run
        return run
    return deco


_current = [""]
CALM, UPSET, PANT = (3.6, 0.5), (2.2, 0.8), (1.1, 1.6)
BREATH = {}
NO_BLINK = set()


def frames_of(name):
    return cuts.frames_of(name)


def at(name, t):
    """The shot frame at which voiceover time t (seconds) falls."""
    return cuts.t_of(name, t)


def dc(name):
    return os.path.join(D28, name)


_WORDS = []


def vo_words():
    if not _WORDS:
        _WORDS.extend(json.load(open(os.path.join(lib.SCRATCH, "ep28", "words.json"))))
    return _WORDS


def say(ch, sh, t0, t1, amp=1.0, rest=0.03):
    """Mouth the words the voiceover speaks between t0 and t1 (ep27's say, on this episode's transcript)."""
    keys = {}
    for w in vo_words():
        if not (t0 - 0.02 <= w["s"] <= t1):
            continue
        txt = re.sub(r"[^a-z]", "", w["w"].lower())
        vg = re.findall(r"[aeiouy]+", txt) or ["a"]
        d = max(0.06, (w["e"] - w["s"]) / len(vg))
        for k, v in enumerate(vg):
            a = w["s"] + k * d
            fo, fc = at(sh, a + d * 0.4), at(sh, a + d * 0.95)
            op = amp * (0.38 if v[0] in "ao" else 0.28)
            fun = 0.5 if v[0] in "ou" else 0.0
            keys[fo] = max(keys.get(fo, (0.0, 0.0)), (op, fun))
            keys.setdefault(fc, (rest, 0.0))
    if not keys:
        return
    f0 = min(keys) - 2
    ch.expr(max(1, f0), {"jawOpen": rest, "mouthFunnel": 0.0})
    for f in sorted(keys):
        op, fun = keys[f]
        ch.expr(f, {"jawOpen": op, "mouthFunnel": fun})
    ch.expr(max(keys) + 2, {"jawOpen": rest, "mouthFunnel": 0.0})


# ============================================================================ cast
def you(loc=(0, 0, 0), rot_z=0.0):
    """The main guy by day (white tee, jeans, sneakers)."""
    return cast.you(loc, rot_z=rot_z)


def you_pj(loc=(0, 0, 0), rot_z=0.0):
    """The main guy at night (white tee, pale-blue pyjama trousers, barefoot)."""
    return cast.you_pj(loc, rot_z=rot_z)


def dale(loc=(0, 0, 0), rot_z=0.0, thief=False):
    """Dale (dark jacket, jeans, cornrows); thief: a black mask and a black beanie."""
    ch = cast.dale(loc, rot_z=rot_z)
    if thief:
        thief_kit(ch)
    return ch


def dave(loc=(0, 0, 0), rot_z=0.0, thief=False):
    """Dave, Dale's twin brother: the same Dale with a black moustache, a yellow polo and cream trousers."""
    ch = cast.load("dale_ref_dave", loc, rot_z=rot_z, tag="dave")
    if thief:
        thief_kit(ch)
    return ch


# ---------------------------------------------------------------------------- the thief kit (mask + beanie)
FACE_KEYS = ("mouth", "jaw", "eye", "brow", "cheek", "nose", "tongue")


def _head_verts(ch):
    """Boolean array: body vertices whose strongest bone is the head."""
    import numpy as np
    body = ch.body
    names = {g.index: g.name for g in body.vertex_groups}
    hd = np.zeros(len(body.data.vertices), bool)
    for v in body.data.vertices:
        bg = [g for g in v.groups if names[g.group] in ch.rig.data.bones]
        if bg and names[max(bg, key=lambda g: g.weight).group] == "Head":
            hd[v.index] = True
    return hd


def _eyes_rest(ch):
    """The two eyeball centres on the rest shape (left = +x side of the rig, which faces -Y), from the eyes mesh."""
    import numpy as np
    eo = next(o for o in ch.meshes if any(k in o.name.lower() for k in ("high-poly", "low-poly", ".eyes")))
    co = _body_rest(eo)
    return [Vector(co[co[:, 0] < 0].mean(axis=0)), Vector(co[co[:, 0] > 0].mean(axis=0))]


def _knit_mat(key, rgb):
    def mk():
        m = bpy.data.materials.new(f"ep28_{key}"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1.0)
        b.inputs["Roughness"].default_value = 0.92
        tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type = "BANDS"; wv.bands_direction = "X"; wv.inputs["Scale"].default_value = 70.0
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
        bm_ = nt.nodes.new("ShaderNodeBump"); bm_.inputs["Strength"].default_value = 0.25
        nt.links.new(wv.outputs["Fac"], bm_.inputs["Height"]); nt.links.new(bm_.outputs["Normal"], b.inputs["Normal"])
        return m
    return nb._mat(key, mk)


class _Skin:
    """The body's rest surface (phenotype mixed in) for fitting costume pieces: ray casts and nearest points, with
    the bone weights and face shape-key offsets of the triangle under any point (so a piece built on the skin
    can follow the body exactly like the skin does)."""

    def __init__(self, ch):
        import numpy as np
        from mathutils.bvhtree import BVHTree
        body = ch.body
        self.ch, self.co = ch, _body_rest(body)
        self.tris = []
        for p in body.data.polygons:
            vs = list(p.vertices)
            for k in range(1, len(vs) - 1):
                self.tris.append((vs[0], vs[k], vs[k + 1]))
        self.bvh = BVHTree.FromPolygons([tuple(v) for v in self.co], self.tris)
        pts, polys = [tuple(v) for v in self.co], [tuple(t) for t in self.tris]
        for o in ch.meshes:
            if any(k in o.name.lower() for k in ("high-poly", "low-poly", ".eyes")):
                c2 = _body_rest(o); base = len(pts)
                pts += [tuple(v) for v in c2]
                polys += [tuple(base + i for i in p.vertices) for p in o.data.polygons]
        self.bvh_ray = BVHTree.FromPolygons(pts, polys)
        names = {g.index: g.name for g in body.vertex_groups}
        bones = {b.name for b in ch.rig.data.bones}
        self.w = [{names[g.group]: g.weight for g in v.groups if names[g.group] in bones and g.weight > 0}
                  for v in body.data.vertices]
        self.keys = {}
        skd = body.data.shape_keys
        if skd:
            nv = len(body.data.vertices)
            ref = np.empty(nv * 3, np.float32); skd.reference_key.data.foreach_get("co", ref); ref = ref.reshape(-1, 3)
            for kb in skd.key_blocks:
                if kb != skd.reference_key and kb.name.startswith(FACE_KEYS):
                    kc = np.empty(nv * 3, np.float32); kb.data.foreach_get("co", kc)
                    d = kc.reshape(-1, 3) - ref
                    if np.abs(d).max() > 1e-6:
                        self.keys[kb.name] = d

    def ray(self, origin, direction):
        loc, nrm, i, _ = self.bvh_ray.ray_cast(Vector(origin), Vector(direction).normalized(), 2.0)
        return (loc, nrm) if loc is not None else (None, None)

    def bary(self, p):
        from mathutils.geometry import barycentric_transform
        loc, nrm, i, _ = self.bvh.find_nearest(Vector(p))
        tri = self.tris[i]
        a, b, c = (Vector(self.co[j]) for j in tri)
        w = barycentric_transform(loc, a, b, c, Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
        return tri, (w.x, w.y, w.z)

    def build(self, name, verts, faces, mat, thick=0.002, subsurf=1, keys=None):
        """A skinned object from verts (rig-local rest coordinates, already set off the skin) and faces: each vertex
        takes the weights and face shape keys of the nearest skin triangle (barycentric)."""
        import numpy as np
        ch = self.ch
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in verts], [], faces)
        me.update()
        ob = bpy.data.objects.new(name, me)
        for c in ch.body.users_collection:
            c.objects.link(ob)
        ob.parent = ch.rig
        ob.matrix_parent_inverse = ch.body.matrix_parent_inverse.copy()
        bw = [self.bary(v) for v in verts]
        groups = {}
        for k, (tri, w) in enumerate(bw):
            acc = {}
            for j, wj in zip(tri, w):
                for g, gw in self.w[j].items():
                    acc[g] = acc.get(g, 0.0) + wj * gw
            for g, gw in acc.items():
                if gw > 1e-4:
                    if g not in groups:
                        groups[g] = ob.vertex_groups.new(name=g)
                    groups[g].add([k], gw, "REPLACE")
        use = {k: d for k, d in self.keys.items() if keys is None or k.startswith(tuple(keys))}
        if use:
            ob.shape_key_add(name="Basis", from_mix=False)
            V = np.array([tuple(v) for v in verts], np.float32)
            T = np.array([t for t, _ in bw]); W = np.array([w for _, w in bw], np.float32)
            for kn, d in use.items():
                dv = (d[T] * W[:, :, None]).sum(axis=1)
                if np.abs(dv).max() < 1e-6:
                    continue
                nk = ob.shape_key_add(name=kn, from_mix=False)
                nk.data.foreach_set("co", (V + dv).astype(np.float32).ravel())
        for p in me.polygons:
            p.use_smooth = True
        am = ob.modifiers.new("Armature", "ARMATURE"); am.object = ch.rig
        if thick:
            so = ob.modifiers.new("thick", "SOLIDIFY"); so.thickness = thick; so.offset = 1.0
        if subsurf:
            ob.modifiers.new("smooth", "SUBSURF").levels = subsurf
        ob.data.materials.append(mat)
        ch.objs.append(ob); ch.meshes.append(ob)
        return ob


def _close_blur(G, win=5, sigma=1.5, wrap_x=False):
    """Drape a 2-D radius field (rows x cols): a morphological closing (max then min over win x win cells) bridges
    hollows narrower than the window without lifting slopes, then a Gaussian blur smooths it."""
    import numpy as np
    from numpy.lib.stride_tricks import sliding_window_view as swv
    pad = win // 2

    def filt(A, fn):
        A2 = np.pad(A, ((pad, pad), (0, 0)), mode="edge")
        A2 = np.pad(A2, ((0, 0), (pad, pad)), mode="wrap" if wrap_x else "edge")
        return fn(swv(A2, (win, win)), axis=(2, 3))
    C = filt(filt(G, np.max), np.min)
    rr = int(math.ceil(3 * sigma))
    k = np.exp(-0.5 * (np.arange(-rr, rr + 1) / sigma) ** 2); k /= k.sum()
    C = np.pad(C, ((0, 0), (rr, rr)), mode="wrap" if wrap_x else "edge")
    C = np.apply_along_axis(lambda v: np.convolve(v, k, mode="valid"), 1, C)
    C = np.pad(C, ((rr, rr), (0, 0)), mode="edge")
    C = np.apply_along_axis(lambda v: np.convolve(v, k, mode="valid"), 0, C)
    return C


def _bilinear(G, x0, z0, st, x, z):
    import numpy as np
    fx = min(max((x - x0) / st, 0.0), G.shape[1] - 1.001); fz = min(max((z - z0) / st, 0.0), G.shape[0] - 1.001)
    i, j = int(fx), int(fz); tx, tz = fx - i, fz - j
    return float(G[j, i] * (1 - tx) * (1 - tz) + G[j, i + 1] * tx * (1 - tz) + G[j + 1, i] * (1 - tx) * tz
                 + G[j + 1, i + 1] * tx * tz)


def _smooth_r(r, nbrs, floor, it=10, lam=0.5, cap=None):
    """Laplacian-smooth a radius field over a mesh graph, never letting it sink under `floor` (the skin) nor rise
    more than `cap` above it, so a piece drapes over hollows like cloth instead of following every crease."""
    import numpy as np
    r = r.copy()
    ceil = np.where(floor > 0, floor + (cap if cap is not None else 1e9), 1e9)
    for _ in range(it):
        avg = np.array([r[n].mean() if len(n) else r[i] for i, n in enumerate(nbrs)])
        r = np.minimum(np.maximum(r + lam * (avg - r), floor), ceil)
    return r


def _nbrs(nv, faces):
    import numpy as np
    nb_ = [set() for _ in range(nv)]
    for f in faces:
        for k in range(len(f)):
            a_, b_ = f[k], f[(k + 1) % len(f)]
            nb_[a_].add(b_); nb_[b_].add(a_)
    return [np.array(sorted(n), int) for n in nb_]


def _smoothstep(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def _mask_mesh(sk, ez, ey, ex, cy_axis):
    """A domino mask: designed flat in (u, z) - u = arc length round the head at eye level - with a smooth
    outline (a band over the eyes, a notch over the nose, wings sweeping up to rounded tips at the temples) and two
    oval eye holes, triangulated (constrained Delaunay, ~1.5 mm), then wrapped onto the face by horizontal rays
    toward the head's vertical axis and draped (smoothed, never under the skin), 3.5 mm off it."""
    import numpy as np
    from mathutils.geometry import delaunay_2d_cdt
    from mathutils.kdtree import KDTree
    R = cy_axis - ey
    ue = R * math.atan2(ex, R)
    W = 0.066

    def z_hi(u):
        return ez + 0.023 + 0.012 * min(1.0, max(0.0, (abs(u) - 0.02) / (W - 0.02))) ** 1.6

    def z_lo(u):
        a_ = abs(u)
        notch = 0.017 * (1 - _smoothstep(0.008, 0.026, a_))
        wing = 0.040 * min(1.0, max(0.0, (a_ - 0.045) / (W - 0.045))) ** 2
        return ez - 0.022 + notch + wing
    c_w, h_w = (z_hi(W) + z_lo(W)) / 2, (z_hi(W) - z_lo(W)) / 2
    st = 0.0015
    outline = []
    n_e = int(2 * W / st)
    outline += [(-W + 2 * W * i / n_e, z_lo(-W + 2 * W * i / n_e)) for i in range(n_e)]
    n_c = max(8, int(math.pi * h_w / st))
    outline += [(W + h_w * math.cos(a_), c_w + h_w * math.sin(a_))
                for a_ in [-math.pi / 2 + math.pi * k / n_c for k in range(n_c)]]
    outline += [(W - 2 * W * i / n_e, z_hi(W - 2 * W * i / n_e)) for i in range(n_e)]
    outline += [(-W + h_w * math.cos(a_), c_w + h_w * math.sin(a_))
                for a_ in [math.pi / 2 + math.pi * k / n_c for k in range(n_c)]]
    HA, HB, HZ = 0.019, 0.0132, ez + 0.001
    n_h = 72
    holes = [[(sx * ue + HA * math.cos(2 * math.pi * k / n_h), HZ + HB * math.sin(2 * math.pi * k / n_h))
              for k in range(n_h)] for sx in (-1, 1)]

    def inside(u, z):
        if abs(u) <= W:
            ok = z_lo(u) < z < z_hi(u)
        else:
            ok = (abs(u) - W) ** 2 + (z - c_w) ** 2 < h_w ** 2
        return ok and all(((u - sx * ue) / HA) ** 2 + ((z - HZ) / HB) ** 2 > 1 for sx in (-1, 1))
    bnd = outline + holes[0] + holes[1]
    kd = KDTree(len(bnd))
    for k, (u, z) in enumerate(bnd):
        kd.insert((u, z, 0.0), k)
    kd.balance()
    pts = []
    zs = np.arange(ez - 0.03, ez + 0.05, st)
    for u in np.arange(-W - h_w, W + h_w, st):
        for z in zs:
            if inside(u, z) and kd.find((u, z, 0.0))[2] > 0.8 * st:
                pts.append((float(u), float(z)))
    verts2 = [Vector(p) for p in bnd + pts]
    no, nh = len(outline), n_h
    loops = [list(range(no)), list(range(no, no + nh)), list(range(no + nh, no + 2 * nh))]
    edges = [(lp[k], lp[(k + 1) % len(lp)]) for lp in loops for k in range(len(lp))]
    vo, eo, fo = delaunay_2d_cdt(verts2, edges, loops, 2, 1e-7)[:3]
    used = sorted({v for f in fo for v in f}); rm = {v: k for k, v in enumerate(used)}
    uv = [vo[v] for v in used]; faces = [tuple(rm[v] for v in f) for f in fo]
    # wrap: a radius grid from horizontal rays toward the axis (0, cy_axis), draped, then sampled per vertex
    u0, z0 = -W - h_w - 0.012, ez - 0.04
    us = np.arange(u0, W + h_w + 0.012, st); zg = np.arange(z0, ez + 0.06, st)
    G = np.full((len(zg), len(us)), np.nan)
    for jz, z in enumerate(zg):
        for iu, u in enumerate(us):
            th = u / R
            d = Vector((math.sin(th), -math.cos(th), 0.0)); axis = Vector((0.0, cy_axis, float(z)))
            p, n = sk.ray(axis + d * 0.3, -d)
            if p is not None:
                G[jz, iu] = (p - axis).dot(d)
    G = np.where(np.isnan(G), np.nanmedian(G), G)
    G = _close_blur(G, win=5, sigma=1.5)
    dirs, verts = [], []
    for q in uv:
        th = q.x / R
        d = Vector((math.sin(th), -math.cos(th), 0.0)); dirs.append(d)
        verts.append(tuple(Vector((0.0, cy_axis, q.y)) + d * (_bilinear(G, u0, z0, st, q.x, q.y) + 0.003)))
    # (wind the triangles to face out)
    out = []
    for f in faces:
        a_, b_, c_ = (Vector(verts[i]) for i in f)
        nrm = (b_ - a_).cross(c_ - a_)
        out.append(f if nrm.dot(dirs[f[0]]) > 0 else tuple(reversed(f)))
    return verts, out


def _beanie_mesh(sk, ez, cen):
    """A knit beanie pulled down to just above the mask: rings of rays from the head centre, the bottom ring on a
    smooth edge line (low on the forehead, up over the ears, down at the nape), draped over the scalp, with a
    turned-up cuff (a slightly thicker band with a soft fold) and the rim tucked in against the skin."""
    import numpy as np
    NU, NV = 72, 28

    def zedge(th):
        return ez + 0.0135 + 0.041 * math.cos(th) - 0.0145 * math.cos(2 * th)

    def dirv(th, al):
        return Vector((math.cos(al) * math.sin(th), -math.cos(al) * math.cos(th), math.sin(al)))

    def hit(th, al):
        d = dirv(th, al)
        p, n = sk.ray(cen + d * 0.35, -d)
        return d, p
    al_e = []
    for i in range(NU):
        th = 2 * math.pi * i / NU
        lo, hi = -0.6, 1.45
        for _ in range(28):
            mid = (lo + hi) / 2
            d, p = hit(th, mid)
            if p is None or p.z > zedge(th):
                hi = mid
            else:
                lo = mid
        al_e.append((lo + hi) / 2)
    grid = []                                            # (i, j) -> (direction, hit radius)
    for j in range(NV):
        for i in range(NU):
            th = 2 * math.pi * i / NU
            al = al_e[i] + (math.pi / 2 - al_e[i]) * j / NV
            d, p = hit(th, al)
            grid.append((d, (p - cen).dot(d) if p is not None else np.nan))
    d, p = hit(0.0, math.pi / 2)
    grid.append((Vector((0, 0, 1)), (p - cen).z if p is not None else np.nan))
    nv = len(grid); pole = nv - 1
    faces = []
    for j in range(NV - 1):
        for i in range(NU):
            i2 = (i + 1) % NU
            faces.append((i + j * NU, i + (j + 1) * NU, i2 + (j + 1) * NU, i2 + j * NU))
    for i in range(NU):
        faces.append(((NV - 1) * NU + i, pole, (NV - 1) * NU + (i + 1) % NU))
    rh = np.array([g[1] for g in grid], float)
    rh = np.where(np.isnan(rh), np.nanmedian(rh), rh)
    Gr = _close_blur(rh[:-1].reshape(NV, NU), win=5, sigma=1.5, wrap_x=True)
    r = np.concatenate([Gr.ravel(), [max(rh[-1], float(Gr[-1].mean()))]])
    # arc length up each column from the edge -> offsets (rim tucked in, cuff, crown)
    offs = np.zeros(nv)
    for i in range(NU):
        s_acc, prev = 0.0, None
        for j in range(NV):
            k = i + j * NU
            q = cen + grid[k][0] * r[k]
            if prev is not None:
                s_acc += (q - prev).length
            prev = q
            rim = _smoothstep(0.0, 0.006, s_acc)
            cuff = 0.0035 * (1 - _smoothstep(0.03, 0.036, s_acc))
            dome = 0.012 * _smoothstep(0.4, 1.0, j / NV)
            offs[k] = 0.0015 + (0.007 - 0.0015 + cuff) * rim + dome
    offs[pole] = 0.019
    verts = [tuple(cen + g[0] * (rk + ok)) for g, rk, ok in zip(grid, r, offs)]
    return verts, faces


def thief_kit(ch, mask=True, beanie=True):
    """A burglar's black domino mask and a black knit beanie (the cornrows hidden under it): smooth-edged pieces
    designed flat and wrapped onto this character's own face and scalp, then skinned from the skin under them -
    the mask also takes the brow, cheek, nose, mouth and squint shape keys (not blinks or eye looks), so it moves
    with the expressions; the beanie rides the head rigidly."""
    import numpy as np
    sk = _Skin(ch)
    co = sk.co
    el, er = _eyes_rest(ch)
    ez = (el.z + er.z) / 2; ey = (el.y + er.y) / 2; ex = abs(er.x - el.x) / 2
    hd = _head_verts(ch)
    band = hd & (np.abs(co[:, 2] - ez) < 0.02)
    cy_axis = float((co[band, 1].min() + co[band, 1].max()) / 2)
    out = {}
    if mask:
        v, f = _mask_mesh(sk, ez, ey, ex, cy_axis)
        out["mask"] = sk.build(f"{ch.name}.mask", v, f,
                               nb._mat("thiefmask", lambda: mat_flat("ep28_mask", (0.012, 0.012, 0.014), rough=0.55)),
                               thick=0.0018, subsurf=0, keys=("brow", "cheek", "nose", "mouth", "jaw", "eyeSquint"))
    if beanie:
        for o in ch.meshes:                                          # (the cornrows under the hat)
            if "braided" in o.name.lower():
                o.hide_render = True; o.hide_viewport = True
        Y = co[:, 1]
        y_f, y_b = float(Y[hd].min()), float(Y[hd].max())
        cen = Vector((0.0, (y_f + y_b) / 2 + 0.01, ez - 0.01))
        v, f = _beanie_mesh(sk, ez, cen)
        out["beanie"] = sk.build(f"{ch.name}.beanie", v, f, _knit_mat("beanie", (0.028, 0.028, 0.032)),
                                 thick=0.002, subsurf=1, keys=())
    return out


# ---------------------------------------------------------------------------- props
def pistol(name="pistol"):
    """A black semi-automatic pistol built from boxes: barrel along +Y, slide on top (+Z); the origin is in the
    middle of the grip (where the hand's hollow goes)."""
    root = empty(name)
    gun = nb._mat("gunmetal", lambda: mat_flat("ep28_gunmetal", (0.03, 0.03, 0.034), metal=0.75, rough=0.3))
    blk = nb._mat("gungrip", lambda: mat_flat("ep28_gungrip", (0.016, 0.016, 0.018), rough=0.75))
    hole = nb._mat("gunhole", lambda: mat_flat("ep28_gunhole", (0.0, 0.0, 0.0), rough=1.0))
    parts = [box(f"{name}_slide", (0.027, 0.182, 0.033), (0, 0.052, 0.074), gun, bevel=0.004),
             box(f"{name}_frame", (0.025, 0.125, 0.02), (0, 0.078, 0.048), gun, bevel=0.003),
             box(f"{name}_grip", (0.029, 0.047, 0.115), (0, -0.006, 0.004), blk, rot=(-16, 0, 0), bevel=0.005),
             box(f"{name}_guard_b", (0.009, 0.052, 0.006), (0, 0.054, 0.012), gun, bevel=0.002),
             box(f"{name}_guard_f", (0.009, 0.006, 0.036), (0, 0.079, 0.028), gun, bevel=0.002),
             box(f"{name}_trigger", (0.006, 0.006, 0.02), (0, 0.047, 0.029), gun, rot=(12, 0, 0)),
             box(f"{name}_sight_f", (0.004, 0.006, 0.006), (0, 0.135, 0.093), gun),
             box(f"{name}_sight_r", (0.016, 0.008, 0.007), (0, -0.032, 0.093), gun),
             cylinder(f"{name}_muzzle", 0.0052, 0.004, (0, 0.1435, 0.075), hole, rot=(90, 0, 0), verts=16)]
    for p in parts:
        p.parent = root
    return root


def fist(ch, side, f):
    """The middle of a closed fist (where a held handle passes through it): between the knuckle-base and the curled
    first finger joint, at frame f (episode 26's hollow() also averages in the thumb tip, which sits high)."""
    _update(f)
    mw = ch.rig.matrix_world; pb = ch.rig.pose.bones
    return (mw @ pb[f"{side}FingerBase"].head) * 0.4 + (mw @ pb[f"{side}HandFinger1"].tail) * 0.6


def hold_gun(ch, gun, side, f, barrel, up, name=None, at=None):
    """Put the gun in the hand as the hand is posed at frame f (curled round a grip), the barrel along `barrel`
    and the slide toward `up` (world directions), and glue it to the hand from then on (Child Of on the hand bone,
    set at frame f)."""
    _update(f)
    p = fist(ch, side, f) if at is None else Vector(at)
    b = Vector(barrel).normalized(); u = (Vector(up) - b * Vector(up).dot(b)).normalized()
    r = b.cross(u)
    gun.matrix_world = Matrix.Translation(p) @ Matrix((r, b, u)).transposed().to_4x4()
    _update(f)
    c = gun.constraints.new("CHILD_OF"); c.target = ch.rig; c.subtarget = f"{side}Hand"
    c.inverse_matrix = (ch.rig.matrix_world @ ch.rig.pose.bones[f"{side}Hand"].matrix).inverted()
    return c


def tremble(obj, f0, f1, amp=0.004, freq=0.7, seed=1):
    """A shaky hand: noise on an object's location between f0 and f1 (it needs location keys or gets one)."""
    if not obj.animation_data or not obj.animation_data.action:
        obj.keyframe_insert("location", frame=max(1, f0))
    act = obj.animation_data.action
    for i in range(3):
        fc = act.fcurves.find("location", index=i) or act.fcurves.new("location", index=i)
        if not fc.keyframe_points:
            fc.keyframe_points.insert(max(1, f0), obj.location[i])
        md = fc.modifiers.new("NOISE")
        md.scale = 1.0 / max(freq, 0.01); md.strength = amp; md.phase = seed * 7 + i * 13
        md.use_restricted_range = True
        md.frame_start, md.frame_end = f0, f1
        md.blend_in, md.blend_out = 2, 2


def temple_dirs(ch, f):
    """At frame f: (temple point, barrel direction, up) for the pistol held to the right temple, muzzle just
    touching (it is never fired: the twins stop you)."""
    _update(f)
    F, Rt = fwd_of(ch), right_of(ch)
    hd = ch.world("Head")
    temple = hd + Vector((0, 0, 0.08)) + F * 0.04 + Rt * 0.083
    barrel = (-Rt * 0.82 - F * 0.57).normalized()                     # (the gun angled in from the front)
    return temple, barrel, Vector((0, 0, 1))


def temple_grip(ch, f, side="Right", name="temple"):
    """The right hand up at the temple holding the pistol: an IK target solved (3 passes) so the hand's hollow sits
    on the pistol grip whose muzzle touches the temple; the hand turned to grip (knuckles along the barrel, thumb
    up). Returns (target empty, IK constraint, hand-rotation constraint, barrel, up)."""
    temple, barrel, up = temple_dirs(ch, f)
    grip_p = temple + right_of(ch) * 0.006 - barrel * 0.1435 - up * 0.075
    _update(f)
    sh = ch.world(f"{side}Arm")
    t = empty(f"{name}_{ch.name}_{side}", tuple(grip_p + right_of(ch) * 0.07 - up * 0.03))
    pe = empty(f"{name}_{ch.name}_{side}_pole", tuple(sh + right_of(ch) * 0.45 + fwd_of(ch) * 0.15 - up * 0.3))
    ik = ch.ik(f"{side}ForeArm", t, chain=2, pole=pe); ik.pole_angle = math.radians(-90)
    fingers(ch, side, [(1, 72, 35)])
    hand_frame(ch, side, f, barrel - up * 0.35, up + barrel * 0.2, ch.rig, f"{name}_rot_{ch.name}_{side}")
    rc = ch.rig.pose.bones[f"{side}Hand"].constraints[-1]
    want = grip_p + up * 0.035 - barrel * 0.008                      # (the fist sits round the top of the grip)
    for _ in range(4):
        err = want - fist(ch, side, f)
        t.location += err
    return t, ik, rc, barrel, up, grip_p


YOU_HUG = Vector((0.5, -0.55, 0.0))           # you standing in front of the foot of your bed, facing the room
HUG_D, ROT_D = Vector((-0.08, 0.32, 0.0)), 8.0      # Dale pressed up behind you, a little to your right (the gun side)
HUG_V, ROT_V = Vector((0.34, 0.06, 0.0)), -90.0     # Dave pressed against your left side, turned in to you
LEAN_D = merge(STAND, {"lowerback": {"rx": 10}, "lowerneck": {"rx": 18}, "upperneck": {"rx": 12}})
LEAN_V = merge(STAND, {"lowerback": {"rx": 8}, "lowerneck": {"rx": 14}, "upperneck": {"rx": 8, "ry": 40}})
# (they are a head and more taller than you: Dale leans over you from behind, chin on your head; Dave leans in from
# your left, his face turned out to the camera - upperneck ry + turns this rig's head to its left)


def hug_cast(lean=True):
    """You (standing, arms hanging) and the masked twins wrapped round you: Dale behind, Dave at your left."""
    y = you_pj(tuple(YOU_HUG), rot_z=0.0); pose(y, STAND, base=RELAX); floor_feet(y)
    d = dale(tuple(YOU_HUG + HUG_D), rot_z=ROT_D, thief=True); pose(d, LEAN_D if lean else STAND, base=RELAX); floor_feet(d)
    v = dave(tuple(YOU_HUG + HUG_V), rot_z=ROT_V, thief=True); pose(v, LEAN_V if lean else STAND, base=RELAX); floor_feet(v)
    return y, d, v


def hug_points(y):
    """Where the twins' hands go (world, frame 1), with the poles that steer their elbows: Dale's left over your
    left shoulder onto your right chest, his right (free until the gun is gone) over your right shoulder onto your
    left chest; Dave's left across you, under your arm, to your right side, his right on your left shoulder blade."""
    _update()
    sp = y.world("Spine1")
    F, L = fwd_of(y), -right_of(y)
    shl, shr = y.world("LeftArm"), y.world("RightArm")
    up = Vector((0, 0, 1))
    return {("d", "Left"): (sp + F * 0.13 - L * 0.12 + up * 0.15, shl + up * 0.35 + L * 0.12),
            ("d", "Right"): (sp + F * 0.17 + L * 0.06 + up * 0.06, shr + up * 0.35 - L * 0.12),
            ("v", "Left"): (sp + F * 0.18 - L * 0.13 - up * 0.03, sp + F * 0.4 + L * 0.35 - up * 0.2),
            ("v", "Right"): (shl - F * 0.14 + L * 0.03 - up * 0.08, shl - F * 0.4 + L * 0.3 + up * 0.05)}
    # (Dave's right hand lies ON your back: 8 cm behind the shoulder it sat inside you and his fingertips came out
    # through the front of your T-shirt as brown dots)


def dale_side(y):
    """While the gun is up, Dale's right hand on your right side, under your raised arm: (target, pole)."""
    _update()
    sp = y.world("Spine1")
    F, L = fwd_of(y), -right_of(y)
    up = Vector((0, 0, 1))
    return sp - L * 0.17 + F * 0.02 - up * 0.08, y.world("RightArm") - F * 0.3 - L * 0.25 - up * 0.2


def hug_arms(y, d, v, keys=None, only=None, name="hug"):
    """The twins' arms round you (IK, influence keyed by keys = [(frame, influence)])."""
    pts = hug_points(y)
    out = {}
    for (who, side), (p, pole) in pts.items():
        if only and (who, side) not in only:
            continue
        ch = d if who == "d" else v
        t, c = key_target(ch, side, f"{name}_{who}", [(1, p)], pole=pole)
        for f, val in (keys or []):
            c.influence = val; c.keyframe_insert("influence", frame=max(1, f))
        fingers(ch, side, [(1, 28, 12)])
        out[(who, side)] = (t, c)
    return out


# ============================================================================ tests
def _lineup_set():
    world_color((0.6, 0.62, 0.66), 0.9)
    sun(energy=3.0, rot=(55, 0, -30))
    plane("floor", (20, 20), (0, 0, 0), mat_flat("tfloor", (0.5, 0.5, 0.5), rough=0.9))


@test(3)
def t_cast():
    """Lineup: you, Dale, Dave, and both in the thief kit."""
    _lineup_set()
    y = you((-1.4, 0, 0)); pose(y, STAND); floor_feet(y)
    d = dale((-0.55, 0, 0)); pose(d, STAND); floor_feet(d); face(d, 1, CREEPY_SMILE)
    v = dave((0.3, 0, 0)); pose(v, STAND); floor_feet(v); face(v, 1, CREEPY_SMILE)
    dt = dale((1.15, 0, 0), thief=True); pose(dt, STAND); floor_feet(dt); face(dt, 1, GRIN)
    vt = dave((2.0, 0, 0), thief=True); pose(vt, STAND); floor_feet(vt); face(vt, 1, GRIN)
    cam = Cam(lens=30, loc=(0.3, -6.6, 1.2), target=(0.3, 0, 0.95))
    face_light(cam, energy=20, size=2.0)


@test(6)
def t_faces():
    """The thief kit close up: Dale front (grin), Dave front (creepy smile), Dave three-quarter (shock), Dale
    three-quarter (bliss, eyes shut), both from behind, both from low down."""
    _lineup_set()
    dt = dale((-0.3, 0, 0), thief=True); pose(dt, STAND); floor_feet(dt)
    vt = dave((0.3, 0, 0), thief=True); pose(vt, STAND); floor_feet(vt)
    for ch in (dt, vt):
        face(ch, 1, GRIN); face(ch, 2, CREEPY_SMILE); face(ch, 3, dict(SHOCK)); face(ch, 4, BLISS)
        face(ch, 5, CREEPY_SMILE); face(ch, 6, GRIN)
    _update()
    hd, hv = dt.world("Head"), vt.world("Head")
    views = {1: (hd + Vector((0, -0.62, 0.03)), hd + Vector((0, 0, 0.0))),
             2: (hv + Vector((0, -0.62, 0.03)), hv + Vector((0, 0, 0.0))),
             3: (hv + Vector((0.5, -0.4, 0.04)), hv + Vector((0, 0, 0.0))),
             4: (hd + Vector((-0.5, -0.4, 0.04)), hd + Vector((0, 0, 0.0))),
             5: ((hd + hv) / 2 + Vector((0.35, 1.3, 0.2)), (hd + hv) / 2 + Vector((0, 0, -0.02))),
             6: ((hd + hv) / 2 + Vector((0.1, -1.0, -0.45)), (hd + hv) / 2 + Vector((0, 0, 0.0)))}
    cam = Cam(lens=50, loc=tuple(views[1][0]), target=tuple(views[1][1]))
    cam.key(1, loc=tuple(views[1][0]), target=tuple(views[1][1]))
    for f in range(2, 7):
        cut_cam(cam, f, tuple(views[f][0]), tuple(views[f][1]))
    face_light(cam, energy=15, size=1.5)


@test(4)
def t_gun():
    """The pistol held to the right temple (never fired): front, three-quarter right, close, and from the right."""
    _lineup_set()
    y = you_pj((0, 0, 0)); pose(y, STAND, base=RELAX); floor_feet(y)
    t, ik, rc, barrel, up, gp = temple_grip(y, 1)
    g = pistol()
    hold_gun(y, g, "Right", 1, barrel, up, at=gp)
    face(y, 1, WINCE)
    _update()
    hd = y.world("Head")
    views = {1: (hd + Vector((0.0, -1.3, -0.05)), hd + Vector((0, 0, -0.1))),
             2: (hd + Vector((-0.9, -0.95, 0.0)), hd + Vector((0, 0, -0.05))),
             3: (hd + Vector((-0.25, -0.55, 0.05)), hd + Vector((-0.08, 0, 0.05))),
             4: (hd + Vector((-1.1, 0.0, 0.05)), hd + Vector((-0.05, 0, 0.0)))}
    cam = Cam(lens=40, loc=tuple(views[1][0]), target=tuple(views[1][1]))
    cam.key(1, loc=tuple(views[1][0]), target=tuple(views[1][1]))
    for f in range(2, 5):
        cut_cam(cam, f, tuple(views[f][0]), tuple(views[f][1]))
    face_light(cam, energy=15, size=1.5)


@test(4)
def t_hug():
    """The standing group hug: with the gun up (front, three-quarter right), then the full hug once the gun is gone
    (front, close)."""
    room(window_open=(1, 2)); window_wide()
    y, d, v = hug_cast()
    t, ik, rc, barrel, up, gp = temple_grip(y, 1)
    g = pistol(); hold_gun(y, g, "Right", 1, barrel, up, at=gp)
    hide_keys(g, [(1, False), (3, True)])
    for o in g.children:
        hide_keys(o, [(1, False), (3, True)])
    for cc in (ik, rc):
        cc.influence = 1.0; cc.keyframe_insert("influence", frame=2)
        cc.influence = 0.0; cc.keyframe_insert("influence", frame=3)
    arms = hug_arms(y, d, v)
    c = arms[("d", "Right")][1]
    c.influence = 0.0; c.keyframe_insert("influence", frame=2)
    c.influence = 1.0; c.keyframe_insert("influence", frame=3)
    p, pole = dale_side(y)
    t2, c2 = key_target(d, "Right", "side", [(1, p)], pole=pole)
    c2.influence = 1.0; c2.keyframe_insert("influence", frame=2)
    c2.influence = 0.0; c2.keyframe_insert("influence", frame=3)
    face(y, 1, WINCE); face(y, 3, DEAD_INSIDE); face(d, 1, BLISS); face(v, 1, BLISS)
    _update()
    hd = y.world("Head")
    views = {1: (hd + Vector((0.0, -1.6, -0.12)), hd + Vector((0, 0, -0.2))),
             2: (hd + Vector((-0.8, -1.2, 0.0)), hd + Vector((0, 0, -0.15))),
             3: (hd + Vector((0.0, -1.6, -0.12)), hd + Vector((0, 0, -0.2))),
             4: (hd + Vector((0.05, -0.85, 0.08)), hd + Vector((0, 0, 0.06)))}
    cam = Cam(lens=30, loc=tuple(views[1][0]), target=tuple(views[1][1]))
    cam.key(1, loc=tuple(views[1][0]), target=tuple(views[1][1]))
    for f in range(2, 5):
        cut_cam(cam, f, tuple(views[f][0]), tuple(views[f][1]))
    face_light(cam, energy=12, size=1.5)


@test(60)
def t_sneak():
    """The cartoon sneak (CMU 120_09, 'Mickey sneaking walk') on thief Dale and Dave, from the side."""
    _lineup_set()
    n = 60
    d = dale((-1.2, 0, 0), rot_z=90, thief=True)
    d.clip("120_09", **ep2.src(n, 120, speed=1.0, in_place=False))
    v = dave((-1.9, 0.5, 0), rot_z=90, thief=True)
    v.clip("120_09", **ep2.src(n, 200, speed=1.0, in_place=False))
    face(d, 1, GRIN); face(v, 1, GRIN)
    cam = Cam(lens=30, loc=(-0.6, -5.5, 1.1), target=(-0.6, 0, 0.9))
    cam.key(1, loc=(-0.6, -5.5, 1.1))
    face_light(cam, energy=20, size=2.0)


# ============================================================================ helpers for the shots
DALE_PORCH = Vector((-0.18, -0.8, 0.0))      # Dale on your porch (front_door: doorway at the origin, outside is -y)
DAVE_PORCH = Vector((0.42, -0.84, 0.0))      # Dave beside him (on his right: your left as you look out)
YOU_IN = Vector((0.08, 0.5, 0.0))           # you inside, just behind the doorway (episode 27's YOU_DOOR)
RELAX = ("137_28", 3700)                    # base frame with the arms hanging (the default 137_41 has hands on hips)
TL = merge(STAND, {"lowerneck": {"rz": 12}, "upperneck": {"rz": 8}})
TR = merge(STAND, {"lowerneck": {"rz": -12}, "upperneck": {"rz": -8}})
SITK = merge(STAND, {"root": {"rx": 6}, "lfemur": {"rx": -122, "ry": -10, "rz": -16}, "rfemur": {"rx": -122, "ry": 10, "rz": 16},
                     "ltibia": {"rx": 148}, "rtibia": {"rx": 148}, "lowerneck": {"rx": 8}})
# (sitting on the floor, back to the door, knees drawn up)


def door_set(open_keys=None, angle=None):
    """Your front door (episode 27's): shut, open at a fixed angle, or keyed [(frame, degrees)] (linear)."""
    info = fam.front_door(D27)
    hg = info["hinge"]
    if angle is not None:
        hg.rotation_euler.z = math.radians(angle)
    if open_keys:
        for f, a in open_keys:
            key_obj(hg, f, rot=(0, 0, a))
        for fc in hg.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    return info


def door_point(local, deg):
    """World position of a point on the door (hinge-local) with the door open `deg` degrees."""
    a = math.radians(deg)
    hx, hy = -0.96 / 2 + 0.02, 0.16 - 0.03
    return Vector((hx + local[0] * math.cos(a) - local[1] * math.sin(a),
                   hy + local[0] * math.sin(a) + local[1] * math.cos(a), local[2]))


def deadbolt(hinge, f_turn=None):
    """A brass thumb-turn on the inside of the door, above the knob; its lever turns a quarter at f_turn."""
    brass = nb._mat("brass", lambda: mat_flat("nb_brass", (0.8, 0.62, 0.25), metal=1.0, rough=0.25))
    plate = cylinder("db_plate", 0.03, 0.012, (0.84, 0.006, 1.3), brass, rot=(90, 0, 0), verts=24)
    plate.parent = hinge
    piv = empty("db_pivot", (0.84, 0.014, 1.3)); piv.parent = hinge
    lev = box("db_lever", (0.014, 0.018, 0.052), (0, 0.009, 0), brass, bevel=0.004)
    lev.parent = piv
    if f_turn:
        key_obj(piv, 1, rot=(0, 0, 0)); key_obj(piv, f_turn, rot=(0, 0, 0)); key_obj(piv, f_turn + 3, rot=(0, 90, 0))
    return piv


def hands_on_hips(ch, f=1, name="hips"):
    _update(f)
    F, Rt = fwd_of(ch), right_of(ch)
    hp = ch.world("Hips")
    for side, s in (("Left", -1), ("Right", 1)):
        sh = ch.world(f"{side}Arm")
        key_target(ch, side, f"{name}{side}", [(1, hp + Rt * (s * 0.21) + F * 0.03 + Vector((0, 0, 0.07)))],
                   pole=sh + Rt * (s * 0.5) - F * 0.3 + Vector((0, 0, -0.2)))
        fingers(ch, side, [(1, 25, 10)])


def wave(ch, side, f0, n, every=3, name="wave"):
    """A raised hand waving hello, fingers wiggling (episode 27's babysitter wave), up from f0."""
    _update(f0)
    F, Rt = fwd_of(ch), right_of(ch)
    s = 1 if side == "Right" else -1
    sh = ch.world(f"{side}Arm"); hd = ch.world("Head")
    low = sh + Rt * (s * 0.1) + Vector((0, 0, -0.52))
    base = hd + Rt * (s * 0.25) + F * 0.2 + Vector((0, 0, -0.07))
    keys = [(1, low), (max(2, f0), low)]
    for k, f in enumerate(range(f0 + 5, n + 1, every * 2)):
        keys.append((f, base + Rt * (s * (0.035 if k % 2 else -0.02))))
    key_target(ch, side, name, keys, pole=sh + Rt * (s * 0.45) + Vector((0, 0, -0.35)))
    fingers(ch, side, [(1, 8, 10)] + [(f, 55 if k % 2 else 8, 10) for k, f in enumerate(range(f0 + 5, n + 1, every))])


def porch_light(name, p):
    point(name, (p.x - 0.1, p.y + 0.6, 1.9), energy=32, color=(1.0, 0.93, 0.82), radius=0.25)


def stand_at(ch, xy, f=1):
    """Feet on the floor, hips over xy (at frame f; call before any location keys)."""
    _update(f)
    hp = ch.world("Hips")
    ch.rig.location.x += xy[0] - hp.x; ch.rig.location.y += xy[1] - hp.y
    floor_feet(ch, f)
    return ch.rig.location.copy()


def sit_at(ch, xy, f, z=0.0):
    """The butt on the floor, hips over xy, in the pose at frame f (call before any location keys); if that would put
    the feet through the floor, up just enough to stand them on it."""
    _update(f)
    hp = ch.world("Hips")
    ch.rig.location.x += xy[0] - hp.x; ch.rig.location.y += xy[1] - hp.y
    _update(f)
    ch.rig.location.z += z + 0.004 - _low_z(ch, ch.world("Hips") - Vector((0, 0, 0.08)), 0.2)
    _update(f)
    feet = min(ch.world(b, tail=True).z for b in ("LeftToeBase", "RightToeBase", "LeftFoot", "RightFoot"))
    if feet < z + 0.02:
        ch.rig.location.z += z + 0.02 - feet
        _update(f)
    return ch.rig.location.copy()


# ============================================================================ SHOTS: the front door (day)
@shot
def sh01():
    """You're fucking done with Dale. Done. - your hallway, the front door shut behind you: hands on your hips, you
    glare into the lens, fed up; on the second "Done." a hard nod."""
    n = frames_of("sh01")
    door_set(angle=0)
    y = you((0.02, 0.66, 0.0), rot_z=180.0)
    nod = at("sh01", 2.1)
    NOD = merge(STAND, {"lowerneck": {"rx": 16}, "upperneck": {"rx": 10}})
    pose_seq(y, [(1, STAND), (nod - 2, STAND), (nod + 2, NOD), (nod + 8, STAND), (n, STAND)], n)
    floor_feet(y)
    face(y, 1, ANNOYED); face(y, at("sh01", 0.6), dict(ANNOYED, browDownLeft=0.85, browDownRight=0.85))
    face(y, nod, dict(ANNOYED, browDownLeft=1.0, browDownRight=1.0, mouthPressLeft=0.75, mouthPressRight=0.75))
    _update()
    hd = y.world("Head")
    c0, c1 = Vector((0.3, 2.35, 1.62)), Vector((0.24, 2.0, 1.6))
    tg = hd + Vector((0.0, 0.0, -0.2))
    cam = Cam(lens=35, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    look_keys(y, cam_eye(cam), [(1, 0.85), (nod - 3, 0.85), (nod, 0.3), (nod + 9, 0.85)])
    face_light(cam, energy=14, size=1.2, color=(1.0, 0.92, 0.82))
    return n


@shot
def sh02():
    """Then he knocks on your door and says, - knock knock, the door rattles; from behind you: you open it - Dale on
    the porch, a huge grin, waving."""
    n = frames_of("sh02")
    k1, k2 = at("sh02", 3.22), at("sh02", 3.52)
    fo = at("sh02", 3.95)
    keys = [(1, 0)]
    for k in (k1, k2):
        keys += [(k, 0), (k + 1, 1.3), (k + 2, -0.4), (k + 3, 0)]
    keys += [(fo, 0), (fo + 1, 70), (fo + 2, 90), (fo + 4, 96)]
    info = door_set(open_keys=keys)
    y = you(tuple(YOU_IN), rot_z=0.0)
    pose(y, STAND, base=RELAX); floor_feet(y)
    knob = door_point((0.84, 0.02, 1.0), 0)
    grip(y, "Left", knob, keys=[(1, 0.0), (k2 + 3, 0.0), (fo - 2, 1.0), (fo + 1, 1.0), (fo + 5, 0.0)], name="knob2")
    fingers(y, "Left", [(1, 10, 5), (fo - 3, 10, 5), (fo - 1, 60, 30), (fo + 3, 60, 30), (fo + 7, 15, 5)])
    face(y, 1, {}); face(y, k1 + 1, dict(UNEASY)); face(y, fo + 3, DREAD)
    d = dale(tuple(DALE_PORCH), rot_z=180.0)
    pose(d, STAND); floor_feet(d)
    wave(d, "Right", fo - 6, n, name="w2")
    face(d, 1, GRIN_WIDE)
    _update()
    hd = d.world("Head")
    c0, c1 = Vector((0.55, 1.85, 1.66)), Vector((0.5, 1.7, 1.66))
    tg = Vector((0.0, -0.6, 1.42))
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    look_keys(d, empty("look_d2", y.world("Head") + Vector((0, 0, 0.08))), [(1, 0.8)])
    porch_light("porch2", DALE_PORCH)
    face_light(cam, energy=10, size=1.2, color=(1.0, 0.92, 0.82))
    return n


@shot
def sh03():
    """"Meet my twin brother... Dave." - from inside, past your shoulder: Dale on the porch says it, grinning; on "Dave"
    he sweeps his arm out and Dave pops into the doorway beside him - the same face, a black moustache - same grin."""
    n = frames_of("sh03")
    door_set(angle=96)
    fd = at("sh03", 6.38)
    d = dale(tuple(DALE_PORCH), rot_z=180.0)
    pose(d, STAND); floor_feet(d)
    say(d, "sh03", 4.94, 6.9)
    face(d, 1, GRIN_WIDE)
    _update()
    F, Rt = fwd_of(d), right_of(d)
    sh = d.world("RightArm")
    low = sh + Rt * 0.1 + Vector((0, 0, -0.52))
    out = sh + Rt * 0.3 + F * 0.36 + Vector((0, 0, -0.22))
    key_target(d, "Right", "tada3", [(1, low), (fd - 5, low), (fd + 1, out), (n, out + Vector((0, 0, 0.01)))],
               pole=sh + Rt * 0.3 + Vector((0, 0, -0.5)) - F * 0.2)
    fingers(d, "Right", [(1, 10, 5), (fd - 4, 10, 5), (fd + 1, 2, -10)])
    v = dave(tuple(DAVE_PORCH), rot_z=180.0)
    pose(v, STAND)
    p1 = stand_at(v, DAVE_PORCH.xy)
    p0 = p1 + Vector((0.85, 0.05, 0.0))
    key_loc(v.rig, 1, p0); key_loc(v.rig, fd - 4, p0); key_loc(v.rig, fd + 2, p1 - Vector((0.03, 0, 0)))
    key_loc(v.rig, fd + 5, p1)
    face(v, 1, GRIN_WIDE); face(v, fd + 6, CREEPY_SMILE)
    _update()
    mid = d.world("Head") + (DAVE_PORCH - DALE_PORCH) / 2
    c0, c1 = Vector((0.1, 1.0, 1.64)), Vector((0.1, 0.8, 1.64))        # your eyes, just inside
    tg = mid + Vector((0.0, 0.0, -0.12))
    cam = Cam(lens=27, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    look_keys(d, cam_eye(cam), [(1, 0.85)])
    look_keys(v, cam_eye(cam), [(1, 0.0), (fd, 0.0), (fd + 4, 0.85)])
    porch_light("porch3", DALE_PORCH); porch_light("porch3b", DAVE_PORCH)
    face_light(cam, energy=12, size=1.2, color=(1.0, 0.92, 0.82))
    return n


@shot
def sh04():
    """Dave looks exactly like Dale. - the two of them on your porch, side by side, close: the same face, the same
    creepy smile; their heads tilt together, one way, then the other, and they blink at the same moment."""
    n = frames_of("sh04")
    door_set(angle=96)
    t1, t2 = at("sh04", 7.84), at("sh04", 9.08)
    seq = [(1, STAND), (t1 - 3, STAND), (t1 + 4, TL), (t2 - 4, TL), (t2 + 4, TR), (n, TR)]
    d = dale(tuple(DALE_PORCH), rot_z=180.0); pose_seq(d, seq, n); floor_feet(d)
    v = dave(tuple(DAVE_PORCH), rot_z=180.0); pose_seq(v, seq, n); floor_feet(v)
    for ch in (d, v):
        face(ch, 1, CREEPY_SMILE)
        NO_BLINK.add(("sh04", ch.rig.name))
        blink(ch, [int(n * 0.45)])
    _update()
    mid = (d.world("Head") + v.world("Head")) / 2
    c0, c1 = mid + Vector((-0.02, 1.95, 0.0)), mid + Vector((-0.02, 1.7, 0.0))
    tg = mid + Vector((0.0, 0.0, -0.12))
    cam = Cam(lens=26, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    look_keys(d, cam_eye(cam), [(1, 0.85)]); look_keys(v, cam_eye(cam), [(1, 0.85)])
    porch_light("porch4", DALE_PORCH); porch_light("porch4b", DAVE_PORCH)
    face_light(cam, energy=14, size=1.2, color=(1.0, 0.92, 0.82))
    return n


@shot
def sh05():
    """Except with a mustache. - close on Dave: he wiggles his moustache and waggles his eyebrows, twice."""
    n = frames_of("sh05")
    door_set(angle=96)
    v = dave(tuple(DAVE_PORCH), rot_z=180.0); pose(v, STAND); floor_feet(v)
    d = dale(tuple(DALE_PORCH), rot_z=180.0); pose(d, STAND); floor_feet(d)
    face(d, 1, CREEPY_SMILE)
    base = dict(CREEPY_SMILE)
    face(v, 1, base)
    t0 = at("sh05", 10.2)
    for k, f in enumerate(range(t0, n - 3, 3)):
        w = dict(base, mouthLeft=0.55, noseSneerLeft=0.45, mouthShrugUpper=0.4) if k % 2 == 0 else \
            dict(base, mouthRight=0.55, noseSneerRight=0.45, mouthShrugUpper=0.4)
        if k in (1, 2, 5, 6):
            w.update(browInnerUp=0.95, browOuterUpLeft=0.9, browOuterUpRight=0.9)
        face(v, f, w)
    face(v, n - 1, base)
    _update()
    hv = v.world("Head")
    c0, c1 = hv + Vector((0.0, 0.6, 0.07)), hv + Vector((0.0, 0.48, 0.07))
    tg = hv + Vector((0.0, 0.0, 0.05))
    cam = Cam(lens=35, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    look_keys(v, cam_eye(cam), [(1, 0.9)])
    look_keys(d, empty("look_d5", hv + Vector((0, 0, 0.05))), [(1, 0.5)])
    porch_light("porch5", DAVE_PORCH)
    face_light(cam, energy=14, size=1.0, color=(1.0, 0.92, 0.82))
    return n


@shot
def sh06():
    """Now there's two of these motherfuckers. - from behind the two of them on the porch: they wave at you in perfect
    sync; between their heads, you in the doorway - your face falls, one eye twitches."""
    n = frames_of("sh06")
    door_set(angle=96)
    tm = at("sh06", 12.3)
    sx = Vector((-0.2, 0.0, 0.0))                                           # (Dave's waving hand clears the jamb)
    d = dale(tuple(DALE_PORCH + sx), rot_z=180.0); pose(d, STAND); floor_feet(d)
    v = dave(tuple(DAVE_PORCH + sx), rot_z=180.0); pose(v, STAND); floor_feet(v)
    wave(d, "Left", 2, n, name="w6"); wave(v, "Right", 2, n, name="w6")         # (the outer hands: mirror twins)
    face(d, 1, CREEPY_SMILE); face(v, 1, CREEPY_SMILE)
    y = you(tuple(YOU_IN), rot_z=0.0); pose(y, STAND, base=RELAX); floor_feet(y)
    face(y, 1, DREAD); face(y, tm, dict(DREAD, mouthFrownLeft=0.9, mouthFrownRight=0.9))
    for k, f in enumerate(range(tm + 3, n, 3)):
        face(y, f, dict(DREAD, mouthFrownLeft=0.9, mouthFrownRight=0.9, eyeSquintLeft=0.9 if k % 2 == 0 else 0.1,
                        cheekSquintLeft=0.6 if k % 2 == 0 else 0.0))
    _update()
    hy = y.world("Head")
    mid = d.world("Head") + (DAVE_PORCH - DALE_PORCH) / 2
    a0, a1 = Vector((0.14, 1.02, 1.62)), Vector((0.14, 0.9, 1.62))          # your view of them waving (wide: both hands)
    ta = mid + Vector((0.0, 0.0, -0.1))
    hide_keys(y.rig, [(1, True), (tm, False)])                               # (you're the camera until the cut)
    b0, b1 = hy + Vector((0.02, -0.72, 0.03)), hy + Vector((0.02, -0.6, 0.03))  # then your face
    tb = hy + Vector((0.0, 0.0, 0.0))
    cam = Cam(lens=19, loc=tuple(a0), target=tuple(ta))
    cam.key(1, loc=tuple(a0), target=tuple(ta)); cam.key(tm - 1, loc=tuple(a1), target=tuple(ta))
    cut_cam(cam, tm, tuple(b0), tuple(tb), lens=38)
    cam.key(n, loc=tuple(b1), target=tuple(tb))
    look_keys(d, cam_eye(cam), [(1, 0.85)]); look_keys(v, cam_eye(cam), [(1, 0.85)])
    look_keys(y, empty("look_y6", mid + Vector((0, 0, 0.0))), [(1, 0.6)])
    porch_light("porch6", DALE_PORCH); porch_light("porch6b", DAVE_PORCH)
    point("hall6", (0.1, 1.0, 1.9), energy=40, color=(1.0, 0.9, 0.78), radius=0.2)
    face_light(cam, energy=10, size=1.2, color=(1.0, 0.92, 0.82))
    return n


@shot
def sh07():
    """You lock the door, - slam: you shove the door shut and snap the deadbolt over."""
    n = frames_of("sh07")
    keys = [(1, 28), (3, 18), (4, 6), (5, 0)]
    info = door_set(open_keys=keys)
    fl = at("sh07", 13.7)
    deadbolt(info["hinge"], f_turn=fl + 3)
    y = you((0.64, 0.44, 0.0), rot_z=-48.0); pose(y, STAND, base=RELAX); floor_feet(y)
    _update()
    Rt = right_of(y)
    sh = y.world("RightArm")

    def on_door(local, a, off=0.055):
        r = math.radians(a)
        return door_point(local, a) + Vector((-math.sin(r), math.cos(r), 0.0)) * off
    push = [(f, on_door((0.86, 0.0, 1.12), a)) for f, a in keys]
    bolt = on_door((0.84, 0.0, 1.3), 0, off=0.075)
    low = sh + Rt * 0.08 + Vector((0, 0, -0.52))
    key_target(y, "Right", "lock7", push + [(fl, bolt), (fl + 7, bolt), (fl + 12, low)],
               pole=sh + Rt * 0.4 + Vector((0, 0, -0.35)))
    fingers(y, "Right", [(1, 5, 0), (fl - 1, 5, 0), (fl + 1, 45, 30), (fl + 7, 45, 30), (fl + 10, 10, 5)])
    face(y, 1, dict(DREAD, browDownLeft=0.6, browDownRight=0.6)); face(y, fl + 6, dict(DREAD))
    c0, c1 = Vector((0.0, 1.3, 1.52)), Vector((0.02, 1.18, 1.5))
    tg = Vector((0.4, 0.18, 1.2))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    cam.shake(4, 9, amp=0.012, freq=0.8, seed=7)
    face_light(cam, energy=12, size=1.2, color=(1.0, 0.92, 0.82))
    return n


@shot
def sh08():
    """slide down the wall... - your back against the door, you slide slowly down it to the floor."""
    n = frames_of("sh08")
    door_set(angle=0)
    y = you((0.0, 0.3, 0.0), rot_z=180.0)
    fs = n - 6
    pose_seq(y, [(1, STAND), (4, STAND), (fs, SITK), (n, SITK)], n, base=RELAX)
    p1 = stand_at(y, (0.0, 0.27), f=1)
    p2 = sit_at(y, (0.0, 0.3), fs)
    key_loc(y.rig, 1, p1); key_loc(y.rig, 4, p1); key_loc(y.rig, fs, p2)
    face(y, 1, DREAD); face(y, int(n * 0.5), dict(SAD)); face(y, n - 4, dict(CRY, jawOpen=0.1))
    c0, c1 = Vector((0.28, 2.0, 1.45)), Vector((0.24, 1.6, 0.98))
    t0, t1 = Vector((0.0, 0.32, 1.3)), Vector((0.0, 0.34, 0.66))
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(t0))
    cam.key(1, loc=tuple(c0), target=tuple(t0)); cam.key(4, loc=tuple(c0), target=tuple(t0))
    cam.key(n, loc=tuple(c1), target=tuple(t1))
    face_light(cam, energy=12, size=1.2, color=(1.0, 0.92, 0.82))
    return n


@shot
def sh09():
    """and cry your fucking eyes out. - on the floor against the door, arms round your knees: you wail, head thrown
    back, fountains of tears."""
    n = frames_of("sh09")
    door_set(angle=0)
    y = you((0.0, 0.3, 0.0), rot_z=180.0)
    wl = at("sh09", 16.72)
    BACKH = merge(SITK, {"lowerneck": {"rx": -18}, "upperneck": {"rx": -10}})
    seq = [(1, SITK), (wl - 4, SITK), (wl + 2, BACKH)]
    for k, f in enumerate(range(wl + 6, n + 1, 6)):
        seq.append((f, merge(BACKH, {"lowerneck": {"rx": -18 + (5 if k % 2 else -3)}})))
    pose_seq(y, seq, n, base=RELAX)
    sit_at(y, (0.0, 0.3), 1)
    _update()
    F, Rt = fwd_of(y), right_of(y)
    for side, s, bone in (("Left", -1, "LeftLeg"), ("Right", 1, "RightLeg")):
        k = y.world(bone)
        key_target(y, side, f"knee9{side}", [(1, k + F * 0.1 + Rt * (-s * 0.04) + Vector((0, 0, -0.07)))],
                   pole=y.world(f"{side}Arm") + Rt * (s * 0.4) + Vector((0, 0, -0.3)))
        fingers(y, side, [(1, 35, 20)])
    sob(y, 1, n, every=4)
    fountain(y, n, drops=5, life=11, seed=3)
    _update()
    hd = y.world("Head")
    c0, c1 = hd + Vector((0.32, 1.05, 0.02)), hd + Vector((0.26, 0.8, 0.02))
    tg = hd + Vector((0.0, 0.0, -0.12))
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    face_light(cam, energy=12, size=1.2, color=(1.0, 0.92, 0.82))
    return n


# ============================================================================ helpers for the night
twitch, snore, hand_ik = ep23.twitch, ep23.snore, ep23.hand_ik
WIN_C = Vector((rooms.W / 2, (rooms.WIN[0] + rooms.WIN[1]) / 2, (rooms.WIN[2] + rooms.WIN[3]) / 2))  # window middle
SILL = rooms.WIN[2] + 0.005                  # top of the windowsill
SILL_X = rooms.W / 2 - 0.08                  # standing/crouching on the sill (its box spans x 2.03-2.27)
SQ = merge(STAND, SQUAT)
SQ_L = merge(SQ, {"lowerneck": {"rz": 24}, "upperneck": {"rz": 18}})
SQ_R = merge(SQ, {"lowerneck": {"rz": -24}, "upperneck": {"rz": -18}})
SUSPICIOUS = {"eyeSquintLeft": 0.85, "eyeSquintRight": 0.85, "browDownLeft": 0.85, "browDownRight": 0.85,
              "mouthPressLeft": 0.5, "mouthPressRight": 0.5, "mouthFrownLeft": 0.35, "mouthFrownRight": 0.35,
              "cheekSquintLeft": 0.35, "cheekSquintRight": 0.35}
MOON = (0.55, 0.65, 1.0)


def room(**kw):
    """Your bedroom at night (episode 23's): the lamp on, the long pillow."""
    closeup()
    return your_room(pillow="long", **kw)


def window_wide():
    """The window wide open: both sashes out of the way (hidden), so nobody climbing through clips them."""
    for nm in ("rm_sash0", "rm_sash1"):
        o = bpy.data.objects.get(nm)
        if o is not None:
            for c in [o] + list(o.children_recursive):
                c.hide_render = True; c.hide_viewport = True


def moonlight(name="moon"):
    """Cold moonlight in through the window (lights whoever is at the window from behind)."""
    return area(name, (WIN_C.x + 1.5, WIN_C.y - 0.3, 2.3), (WIN_C.x - 0.6, WIN_C.y, 1.0), energy=70, size=1.2,
                color=MOON)


def sirens(n, red, blue, f0=1, every=4, energy=500.0, size=1.5, name="siren"):
    """Police lights taking turns, red then blue, `every` frames each from f0 (dark before). red/blue = (loc, aim)."""
    lights = [area(f"{name}_r", red[0], red[1], energy=0.0, size=size, color=(1.0, 0.06, 0.04)),
              area(f"{name}_b", blue[0], blue[1], energy=0.0, size=size, color=(0.08, 0.22, 1.0))]
    for i, L in enumerate(lights):
        L.data.energy = 0.0; L.data.keyframe_insert("energy", frame=1)
        for k, f in enumerate(range(f0, n + 1, every)):
            L.data.energy = energy if k % 2 == i else 0.0
            L.data.keyframe_insert("energy", frame=f)
        for fc in L.data.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
    return lights


def window_sirens(n, f0=1, every=4, energy=650.0, name="wsiren"):
    """The police outside your window: red and blue washing in through it."""
    return sirens(n, ((WIN_C.x + 2.2, WIN_C.y - 1.2, 1.1), (WIN_C.x - 1.5, WIN_C.y + 0.6, 1.2)),
                  ((WIN_C.x + 2.2, WIN_C.y + 0.8, 1.1), (WIN_C.x - 1.5, WIN_C.y - 0.4, 1.2)),
                  f0=f0, every=every, energy=energy, name=name)


def paws(ch, name="paws"):
    """Sneaky thief hands: both raised in front of the chest, wrists limp (glued to the rig, so they ride along)."""
    _update()
    F, Rt = fwd_of(ch), right_of(ch)
    sp = ch.world("Spine1")
    for side, s in (("Left", -1), ("Right", 1)):
        arm_ik(ch, side, sp + F * 0.32 + Rt * (s * 0.14) + Vector((0, 0, -0.1)), name=f"{name}_{ch.name}_{side}",
               parent=ch.rig)
        fingers(ch, side, [(1, 62, 25)])


def on_sill(ch, f=1):
    """Crouched on the windowsill: the feet (not the rig origin) over the sill's middle, soles on its top."""
    _update(f)
    fx = sum(ch.world(b, tail=True).x for b in ("LeftToeBase", "RightToeBase", "LeftFoot", "RightFoot")) / 4
    ch.rig.location.x += (rooms.W / 2 - 0.05) - fx
    floor_feet(ch, f, SILL)


def spoon_trio(info):
    """Episode 23's spoon with the masked twins: Dale behind you, Dave face to face, both arms over you."""
    return spoon3(info, (lambda: dale(thief=True), you_pj, lambda: dave(thief=True)), (+1, +1, -1),
                  hug=(True, False, True))


def hop(ch, keys):
    """Key the rig through [(frame, location)] (a hop: give the middle key some height)."""
    for f, p in keys:
        key_loc(ch.rig, max(1, f), tuple(p))


# ============================================================================ SHOTS: that night
@shot
def sh10():
    """That night, - your house under the moon, the street asleep; your bedroom window still glowing."""
    n = frames_of("sh10")
    nb.street(night=True, grass_density=1500, lit=())
    glow = mat_flat("ep28_bedglow", (1.0, 0.78, 0.45), emit=(1.0, 0.76, 0.42), emit_strength=2.2)
    plane("bedglow10", (1.18, 1.43), (2.88, nb.HOUSE_Y - 0.016, 1.2 + 0.725), glow, rot=(90, 0, 0))
    mm = mat_flat("ep28_moon", (1.0, 1.0, 0.95), emit=(1.0, 0.97, 0.88), emit_strength=6.0)
    cylinder("moon10", 1.4, 0.05, (-9.5, 38.0, 24.0), mm, rot=(90, 0, 0), verts=48)
    c0, c1 = Vector((2.6, -7.6, 1.45)), Vector((2.35, -6.7, 1.5))
    tg = Vector((1.0, 4.0, 3.0))
    cam = Cam(lens=24, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    return n


@shot
def sh11():
    """you finally lie down in bed. - your room, the lamp on: you flop onto the made bed, arms out, a huge sigh of
    relief; your eyes close."""
    n = frames_of("sh11")
    info = room()
    bc, top = info["bed"], info["mattress_top"]
    y = lie_back(you_pj(), bc.x, bc.y + BED_YH - 0.04, top + 0.1)
    hd = head(y)
    sp = y.world("Spine1")
    arm_ik(y, "Right", (sp.x - 0.6, sp.y + 0.14, top + 0.16), name="flop_r", parent=y.rig)   # on your back: right is -X
    arm_ik(y, "Left", (sp.x + 0.6, sp.y + 0.14, top + 0.16), name="flop_l", parent=y.rig)
    fl = at("sh11", 20.22)
    bounce(y, fl, drop=1.3, side=0.0)                                  # (from above the frame: back-flop onto the bed)
    face(y, 1, EXHAUSTED); face(y, fl, dict(RELIEF, jawOpen=0.3, mouthFunnel=0.35, mouthSmileLeft=0.2,
                                            mouthSmileRight=0.2))
    face(y, fl + 10, RELIEF); face(y, fl + 18, SLEEPY); face(y, n - 5, SLEEP)
    NO_BLINK.add(("sh11", y.name))
    c0, c1 = hd + Vector((1.2, -0.62, 0.82)), hd + Vector((1.06, -0.55, 0.74))
    tg = hd + Vector((-0.06, -0.3, -0.1))
    cam = Cam(lens=28, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    face_light(cam, energy=9, size=1.3, color=(1.0, 0.88, 0.74))
    return n


@shot
def sh12():
    """Then your window slowly opens. - asleep in bed, your eyes snap open on "window"; cut to the window from the
    pillow: the sash slides up... slowly... and two masked heads rise over the sill."""
    n = frames_of("sh12")
    fo, tc = at("sh12", 22.2), at("sh12", 22.6)
    fw0, fw1 = tc + 2, at("sh12", 24.0)
    info = room(window_open=(fw0, fw1))
    y = you_in_bed(info)
    face(y, 1, SLEEP); face(y, fo, WIDE); face(y, fo + 5, dict(WIDE, browInnerUp=0.9, mouthFrownLeft=0.4,
                                                              mouthFrownRight=0.4))
    look_keys(y, empty("look_win12", tuple(WIN_C)), [(1, 0.0), (fo, 0.0), (fo + 3, 0.85)])
    fr = at("sh12", 23.85)
    heads = []
    for mk, dy, f_up, nm in ((dale, -0.52, fr, "d"), (dave, -0.13, fr + 5, "v")):   # (both inside the opening as seen from the room)
        ch = mk((WIN_C.x + 0.8, WIN_C.y + dy, 0.0), rot_z=-90.0, thief=True)       # (squat knees clear the wall)
        pose(ch, SQ, base=RELAX); floor_feet(ch)
        p = ch.rig.location.copy()
        hop(ch, [(1, p - Vector((0, 0, 0.5))), (f_up, p - Vector((0, 0, 0.5))), (f_up + 9, p)])
        face(ch, 1, CREEPY_SMILE)
        heads.append(ch)
    hd = head(y)
    a0, a1 = hd + Vector((0.36, -0.52, 0.34)), hd + Vector((0.3, -0.44, 0.3))
    ta = hd + Vector((0.0, 0.0, -0.02))
    b0, b1 = Vector((0.9, 1.15, 1.42)), Vector((1.05, 0.9, 1.38))
    tb = Vector((WIN_C.x, WIN_C.y, 1.12))
    cam = Cam(lens=40, loc=tuple(a0), target=tuple(ta))
    cam.key(1, loc=tuple(a0), target=tuple(ta)); cam.key(tc - 1, loc=tuple(a1), target=tuple(ta))
    cut_cam(cam, tc, tuple(b0), tuple(tb), lens=30)
    cam.key(n, loc=tuple(b1), target=tuple(tb))
    for ch in heads:
        look_keys(ch, empty(f"look12_{ch.name}", tuple(b1)), [(1, 0.8)])
    moonlight("moon12")
    face_light(cam, energy=8, size=1.2, color=(1.0, 0.88, 0.74))
    return n


@shot
def sh13():
    """Dale and Dave sneak in like thieves, - from the bed: Dale, crouched on your windowsill, glances round and hops
    down into a crouch on your floor; Dave pops up onto the sill behind him."""
    n = frames_of("sh13")
    info = room(window_open=(1, 2))
    window_wide()
    fh = at("sh13", 24.95)
    d = dale((SILL_X, WIN_C.y - 0.16, 0.0), rot_z=-90.0, thief=True)
    pose_seq(d, [(1, SQ), (5, SQ_L), (11, SQ_R), (fh - 1, SQ), (fh + 14, SQ), (fh + 20, SQ_L), (fh + 28, SQ_R),
                 (n, SQ)], n, base=RELAX)
    on_sill(d)
    paws(d, "paws13")
    p0 = d.rig.location.copy()
    land = Vector((1.6, WIN_C.y - 0.12, p0.z - SILL))
    hop(d, [(1, p0), (fh, p0), (fh + 4, (p0 + land) / 2 + Vector((0, 0, 0.16))), (fh + 8, land - Vector((0, 0, 0.05))),
            (fh + 11, land + Vector((0, 0, 0.015))), (fh + 14, land)])
    fv = at("sh13", 25.85)
    v = dave((SILL_X, WIN_C.y + 0.2, 0.0), rot_z=-90.0, thief=True)
    pose_seq(v, [(1, SQ), (fv + 10, SQ), (fv + 16, SQ_R), (n, SQ_L)], n, base=RELAX)
    on_sill(v)
    paws(v, "paws13")
    q = v.rig.location.copy()
    below = q + Vector((0.55, 0.0, -SILL - 0.55))
    hop(v, [(1, below), (fv, below), (fv + 5, q + Vector((0.18, 0, 0.12))), (fv + 9, q - Vector((0, 0, 0.03))),
            (fv + 12, q)])
    face(d, 1, GRIN); face(v, 1, CREEPY_SMILE)
    cam = Cam(lens=22, loc=(0.55, 1.35, 1.22), target=(1.8, -0.45, 0.95))
    cam.key(1, loc=(0.55, 1.35, 1.22)); cam.key(n, loc=(0.62, 1.2, 1.18))
    look_keys(d, empty("look13_d", (0.4, 2.0, 0.8)), [(1, 0.0), (fh + 10, 0.0), (fh + 16, 0.6)])
    moonlight("moon13")
    face_light(cam, energy=22, size=1.4, color=(1.0, 0.88, 0.74))
    return n


@shot
def sh14():
    """tiptoeing in black masks - low, from across the room: the two of them tiptoe past the foot of your bed in a
    cartoon sneak, masks on; in the bed behind them, you peek over the duvet."""
    n = frames_of("sh14")
    info = room(window_open=(1, 2))
    window_wide()
    y = you_in_bed(info)
    face(y, 1, dict(WIDE, browInnerUp=0.9))
    look_keys(y, empty("look14_y", (1.2, -0.3, 0.8)), [(1, 0.7)])
    d = dale((1.6, -0.65, 0.0), rot_z=-90.0, thief=True)
    d.clip("120_09", **ep2.src(n, 150, speed=1.0, in_place=False))
    v = dave((2.12, -0.06, 0.0), rot_z=-90.0, thief=True)
    v.clip("120_09", **ep2.src(n, 230, speed=1.0, in_place=False))
    face(d, 1, GRIN); face(v, 1, CREEPY_SMILE)
    c0, c1 = Vector((1.05, -2.28, 1.0)), Vector((0.85, -2.2, 1.0))
    tg0, tg1 = Vector((1.15, -0.2, 0.78)), Vector((0.9, -0.2, 0.78))
    cam = Cam(lens=20, loc=tuple(c0), target=tuple(tg0))
    cam.key(1, loc=tuple(c0), target=tuple(tg0)); cam.key(n, loc=tuple(c1), target=tuple(tg1))
    moonlight("moon14")
    face_light(cam, energy=9, size=1.3, color=(1.0, 0.88, 0.74))
    return n


@shot
def sh15():
    """and slide in on each side of you, - from above the bed: you under the duvet, eyes wide; Dale slides in from
    one side, Dave from the other, and they snuggle right up, arms over you."""
    n = frames_of("sh15")
    info = room(window_open=(1, 2))
    window_wide()
    bc, top = info["bed"], info["mattress_top"]
    y = you_in_bed(info)
    sp = y.world("Spine1")
    zt = duvet_z(bc.x - 0.45, sp.y) - 0.01
    fd, fv = at("sh15", 29.3), at("sh15", 30.4)
    d = lie_side(dale(thief=True), bc.x - 0.38, bc.y + BED_YH + 0.02, zt, facing=+1, curl=LONG)
    v = lie_side(dave(thief=True), bc.x + 0.39, bc.y + BED_YH + 0.05, zt, facing=-1, curl=LONG)
    for ch, f_in, s in ((d, fd, -1), (v, fv, 1)):
        p = ch.rig.location.copy()
        out = p + Vector((s * 1.25, 0, 0.0))
        key_loc(ch.rig, 1, out); key_loc(ch.rig, f_in - 10, out); key_loc(ch.rig, f_in, p)
    arm_ik(d, "Right", sp + Vector((0.06, 0.02, 0.17)), keys=[(fd + 2, 0.0), (fd + 9, 1.0)])
    arm_ik(v, "Left", sp + Vector((-0.04, 0.07, 0.19)), keys=[(fv + 2, 0.0), (fv + 9, 1.0)])
    face(y, 1, dict(WIDE, browInnerUp=0.9)); face(y, fd - 1, SHOCK); face(y, fv + 10, DEAD_INSIDE)
    face(d, 1, GRIN); face(d, fd + 6, BLISS); face(v, 1, GRIN); face(v, fv + 6, BLISS)
    look_keys(y, empty("look15_d", head(y) + Vector((-0.5, 0.1, 0.25))),
              [(1, 0.0), (fd - 3, 0.0), (fd + 1, 0.7), (fv - 3, 0.7), (fv + 2, 0.0)])
    cam = over(n, (bc.x, bc.y + 0.5, top), height=2.1, back=0.55, lens=22, drift=0.1)
    face_light(cam, energy=10, size=1.4, color=(1.0, 0.9, 0.8))
    return n


@shot
def sh16():
    """spooning. - straight down on the bed: Dale spooning you from behind, Dave face to face, both in their masks,
    blissed out, hearts popping; you squashed in the middle."""
    n = frames_of("sh16")
    info = room(window_open=(1, 2))
    window_wide()
    bc, top = info["bed"], info["mattress_top"]
    d, y, v = spoon_trio(info)
    for ch, dx in ((d, 0.015), (v, -0.015)):                          # a slow squeeze
        p = ch.rig.location.copy()
        key_loc(ch.rig, 1, p); key_loc(ch.rig, n, p + Vector((dx, 0, 0)))
    face(y, 1, DEAD_INSIDE); face(d, 1, BLISS); face(v, 1, BLISS)
    sp = y.world("Spine1")
    cam = over(n, (bc.x, sp.y + 0.36, top), height=1.75, back=0.34, lens=29)
    face_light(cam, energy=10, size=1.2, color=(1.0, 0.9, 0.8))
    love(cam, d, n, f0=2, seed=1); love(cam, v, n, f0=4, seed=2)
    return n


@shot
def sh17():
    """What the fuck? - close on your face, squashed between two masked faces: your eyes pop open... and you scream."""
    n = frames_of("sh17")
    info = room(window_open=(1, 2))
    window_wide()
    d, y, v = spoon_trio(info)
    fs = at("sh17", 32.88)
    face(y, 1, DEAD_INSIDE); face(y, 4, dict(WIDE, browInnerUp=1.0))
    face(y, fs - 3, dict(WIDE, browInnerUp=1.0, jawOpen=0.25)); face(y, fs, SCREAM)
    NO_BLINK.add(("sh17", y.name))
    face(d, 1, BLISS); face(v, 1, BLISS)
    for ch, dx in ((d, 0.012), (v, -0.012)):                          # still squeezing
        p = ch.rig.location.copy()
        key_loc(ch.rig, 1, p); key_loc(ch.rig, n, p + Vector((dx, 0, 0)))
    hd = head(y)
    c0, c1 = hd + Vector((0.12, -0.42, 0.62)), hd + Vector((0.11, -0.36, 0.54))
    tg = hd + Vector((0.08, 0.06, 0.0))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    cam.shake(fs, n, amp=0.012, freq=0.8, seed=17)
    face_light(cam, energy=10, size=1.2, color=(1.0, 0.9, 0.8))
    return n


def text_obj(name, body, size, loc, mat, parent=None, align="CENTER"):
    """A flat text label (lying in its parent's XY plane)."""
    bpy.ops.object.text_add(location=(0, 0, 0))
    o = bpy.context.object; o.name = name
    o.data.body = body; o.data.size = size; o.data.align_x = align; o.data.align_y = "CENTER"
    o.data.materials.append(mat)
    if parent is not None:
        o.parent = parent
    o.location = Vector(loc)
    return o


def phone_911(name, f_digits, f_call):
    """Your phone, screen lit: 9... 1... 1 typed in at f_digits, then CALLING with a green button at f_call."""
    root = living.phone(name)
    scr = mat_flat("ep28_screen", (0.03, 0.05, 0.1), emit=(0.05, 0.08, 0.18), emit_strength=1.2)
    plane(f"{name}_scr", (0.067, 0.143), (0, 0, 0.0086), scr).parent = root
    wt = mat_flat("ep28_scrtext", (1, 1, 1), emit=(1, 1, 1), emit_strength=2.5)
    gr = mat_flat("ep28_callgreen", (0.1, 0.8, 0.25), emit=(0.1, 0.9, 0.3), emit_strength=2.0)
    for k, body in enumerate(("9", "91", "911")):
        t = text_obj(f"{name}_d{k}", body, 0.026, (0, 0.03, 0.0092), wt, parent=root)
        f_on = f_digits[k]; f_off = f_digits[k + 1] if k < 2 else f_call
        hide_keys(t, [(1, True), (f_on, False)] + ([(f_off, True)] if f_off else []))
    t = text_obj(f"{name}_call", "CALLING\n911", 0.012, (0, 0.035, 0.0092), wt, parent=root)
    hide_keys(t, [(1, True), (f_call, False)])
    b = cylinder(f"{name}_btn", 0.009, 0.002, (0, -0.045, 0.0095), gr, verts=24); b.parent = root
    hide_keys(b, [(1, True), (f_digits[2] + 2, False)])
    return root


def surface_z(x, y, z_from=3.0, skip=()):
    """Height of the first surface straight below (x, y) (ray cast down the evaluated scene; objects whose names
    start with any of `skip` are looked through)."""
    _update()
    dg = bpy.context.evaluated_depsgraph_get()
    o = Vector((x, y, z_from))
    for _ in range(12):
        hit, loc, nrm, idx, obj, mw = bpy.context.scene.ray_cast(dg, o, Vector((0, 0, -1)))
        if not hit:
            return 0.0
        if not any(obj.name.startswith(k) for k in skip):
            print("SURFACE", obj.name, round(loc.z, 3))
            return loc.z
        o = loc - Vector((0, 0, 0.001))
    return o.z


@shot
def sh18():
    """You call the police, - close on your phone, sneaked out onto the pillow above your head in the dark: the
    screen lights up; 9... 1... 1... CALLING. (An insert: the three of you are squashed together just below.)"""
    n = frames_of("sh18")
    info = room(window_open=(1, 2))
    window_wide()
    d, y, v = spoon_trio(info)
    hd = head(y)
    fc = at("sh18", 34.4)
    ph = phone_911("phone18", (3, 7, 11), fc)
    px, py = hd.x, hd.y + 0.19
    ph.location = (px, py, surface_z(px, py, skip=("phone18",)) + 0.004)
    ph.rotation_euler = (math.radians(-5), 0, math.radians(7))
    point("screenglow18", tuple(Vector(ph.location) + Vector((0, 0, 0.05))), energy=1.5, color=(0.6, 0.72, 1.0),
          radius=0.04)
    face(y, 1, dict(WIDE, browInnerUp=0.9)); face(d, 1, BLISS); face(v, 1, BLISS)
    p = Vector(ph.location)
    c0, c1 = p + Vector((0.0, -0.09, 0.3)), p + Vector((0.0, -0.075, 0.25))
    tg = p + Vector((0.0, 0.005, 0.0))
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    face_light(cam, energy=2, size=1.0, color=(1.0, 0.9, 0.8))
    return n


@shot
def sh19():
    """sirens. - red and blue light floods the bedroom: Dale's and Dave's eyes snap open."""
    n = frames_of("sh19")
    info = room(window_open=(1, 2))
    window_wide()
    bc, top = info["bed"], info["mattress_top"]
    d, y, v = spoon_trio(info)
    window_sirens(n, f0=1, every=3)
    for ch in (d, v):
        face(ch, 1, BLISS); face(ch, 4, dict(SHOCK, eyeWideLeft=1.0, eyeWideRight=1.0, jawOpen=0.45))
    face(y, 1, dict(WIDE, browInnerUp=0.9))
    sp = y.world("Spine1")
    cam = over(n, (bc.x, sp.y + 0.36, top), height=1.85, back=0.4, lens=27)
    face_light(cam, energy=8, size=1.2, color=(1.0, 0.9, 0.8))
    return n


def dive(ch, f0, y0, z0, name):
    """A superman dive out of the window: body flat, head first along +X, belly down, arms straight out in front;
    the head crosses the window at f0 + 5 and the feet are out by f0 + 10 (keyed rig, held out of shot before f0)."""
    pose(ch, merge(STAND, {"lowerneck": {"rx": -25}, "upperneck": {"rx": -15}}), base=RELAX)
    ch.rig.rotation_mode = "XYZ"
    ch.rig.rotation_euler = (math.radians(90), 0.0, math.radians(90))
    ch.rig.location = (0.0, y0, z0)
    _update()
    off = ch.world("Head") - ch.rig.location
    for side, s in (("Left", 1), ("Right", -1)):                     # (belly down, head +X: the left hand is at +Y)
        arm_ik(ch, side, ch.world("Head") + Vector((0.42, s * 0.17, -0.02)), name=f"{name}_{ch.name}_{side}",
               parent=ch.rig)
        fingers(ch, side, [(1, 5, 5)])
    xs = [(1, -0.2, z0), (f0, -0.2, z0), (f0 + 7, WIN_C.x, z0 + 0.12), (f0 + 13, WIN_C.x + 2.2, z0 - 0.1),
          (f0 + 19, WIN_C.x + 4.4, z0 - 0.6)]
    for f, hx, z in xs:
        key_loc(ch.rig, f, (hx - off.x, y0, z), interp="LINEAR")


@shot
def sh20():
    """They dive out the window - flashing red and blue: Dale, then Dave, launch past you head first and fly out
    through the open window into the night."""
    n = frames_of("sh20")
    info = room(window_open=(1, 2))
    window_wide()
    window_sirens(n, f0=1, every=3)
    d = dale(thief=True); dive(d, 1, WIN_C.y - 0.12, 1.12, "dive20")
    v = dave(thief=True); dive(v, 8, WIN_C.y + 0.14, 1.2, "dive20")
    for ch in (d, v):
        face(ch, 1, dict(SHOCK, jawOpen=0.6, eyeWideLeft=1.0, eyeWideRight=1.0))
    cam = Cam(lens=18, loc=(1.0, -2.15, 1.3), target=(1.55, -0.3, 1.25))
    cam.key(1, loc=(1.0, -2.15, 1.3)); cam.key(n, loc=(1.1, -2.05, 1.3))
    moonlight("moon20")
    face_light(cam, energy=8, size=1.2, color=(1.0, 0.9, 0.8))
    return n


@shot
def sh21():
    """and run, - out on the night street, in the red and blue: the two of them sprint off across the front lawns, still
    in their masks."""
    n = frames_of("sh21")
    nb.street(night=True, grass_density=1500, lit=())
    d = dale(thief=True); loop_move(d, n, *RUN, 16, (1.9, -0.1, 0), -90)
    v = dave(thief=True); loop_move(v, n, *RUN, 16, (2.8, 0.6, 0), -90, phase=6)
    face(d, 1, dict(SHOCK, jawOpen=0.5)); face(v, 1, dict(SHOCK, jawOpen=0.5))
    sirens(n, ((6.0, -4.2, 1.6), (0.5, 0.4, 1.0)), ((6.0, -5.4, 1.6), (0.5, 0.4, 1.0)), every=3, energy=900.0,
           size=2.0, name="cops21")
    c0, c1 = Vector((0.9, -3.3, 1.1)), Vector((0.45, -3.3, 1.1))
    tg0, tg1 = Vector((1.0, 0.4, 0.95)), Vector((0.3, 0.4, 0.95))
    cam = Cam(lens=24, loc=tuple(c0), target=tuple(tg0))
    cam.key(1, loc=tuple(c0), target=tuple(tg0)); cam.key(n, loc=tuple(c1), target=tuple(tg1))
    face_light(cam, energy=10, size=1.5)
    return n


BEDSIT = merge(STAND, {"root": {"rx": 16}, "lfemur": {"rx": -92, "ry": -8, "rz": -12},
                       "rfemur": {"rx": -92, "ry": 8, "rz": 12}, "ltibia": {"rx": 70}, "rtibia": {"rx": 70},
                       "lowerneck": {"rx": -8}, "upperneck": {"rx": -6}})
# (on the edge of the bed, leaning in, feet on the floor: thighs ~15 degrees down, shins near upright)


def sit_edge(ch, xy, rot_z, ov=BEDSIT, seq=None, n=None):
    """Sitting on the edge of the bed: hips over xy, the feet on the floor (the mattress gives under you)."""
    ch.rig.rotation_euler = (0, 0, math.radians(rot_z))
    if seq:
        pose_seq(ch, seq, n, base=RELAX)
    else:
        pose(ch, ov, base=RELAX)
    stand_at(ch, xy)
    return ch


@shot
def sh22():
    """but you know those bastards will be back. - you sit on the edge of the bed, staring at the open window as the
    red and blue fades; your eyes narrow. Slow push in."""
    n = frames_of("sh22")
    info = room(window_open=(1, 2))
    window_wide()
    bc, top = info["bed"], info["mattress_top"]
    y = sit_edge(you_pj(), (bc.x + 0.72, bc.y - 0.42), 58.0)
    _update()
    F, Rt = fwd_of(y), right_of(y)
    for side, s, bone in (("Left", -1, "LeftLeg"), ("Right", 1, "RightLeg")):   # forearms on the knees, hands hanging
        k = y.world(bone)
        key_target(y, side, f"knee22{side}", [(1, k + F * 0.12 + Rt * (-s * 0.06) + Vector((0, 0, -0.02)))],
                   pole=y.world(f"{side}Arm") + Rt * (s * 0.35) + Vector((0, 0, -0.45)))
        fingers(y, side, [(1, 30, 15)])
    fb = at("sh22", 38.68)
    face(y, 1, dict(DREAD)); face(y, fb, dict(SUSPICIOUS, eyeSquintLeft=0.5, eyeSquintRight=0.5))
    face(y, fb + 14, SUSPICIOUS); face(y, n - 8, dict(SUSPICIOUS, noseSneerLeft=0.4, noseSneerRight=0.4))
    look_keys(y, empty("look22", tuple(WIN_C + Vector((0, 0, -0.25)))), [(1, 0.85)])
    ls = window_sirens(n, f0=1, every=4, energy=500.0)
    for L in ls:                                                       # the police drive off: fade out
        fc = L.data.animation_data.action.fcurves[0]
        for kp in fc.keyframe_points:
            kp.co.y *= max(0.0, 1.0 - kp.co.x / (n * 0.8))
    moonlight("moon22")
    _update()
    hd = y.world("Head")
    c0, c1 = hd + F * 0.95 + Rt * 0.12 + Vector((0, 0, 0.04)), hd + F * 0.55 + Rt * 0.06 + Vector((0, 0, 0.03))
    tg = hd + Vector((0, 0, -0.03))
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    face_light(cam, energy=10, size=1.2, color=(1.0, 0.9, 0.8))
    return n


# ============================================================================ SHOTS: the gun (never fired)
def bone_empty(ch, bone, p, name, f=1):
    """An empty at p riding on a bone (Child Of, set at frame f): an IK target that follows the head, say."""
    _update(f)
    e = empty(name, tuple(p))
    c = e.constraints.new("CHILD_OF"); c.target = ch.rig; c.subtarget = bone
    c.inverse_matrix = (ch.rig.matrix_world @ ch.rig.pose.bones[bone].matrix).inverted()
    return e


def seed_of(name):
    """A stable seed from a name (hash() of a str changes from run to run: chunks of one shot must agree)."""
    return sum(ord(c) * (i + 1) for i, c in enumerate(name)) % 997


HEADDOWN = merge(BEDSIT, {"lowerback": {"rx": 12}, "upperback": {"rx": 10}, "thorax": {"rx": 6},
                          "lowerneck": {"rx": 24}, "upperneck": {"rx": 14}})
# (bent over on the edge of the bed: the bend in the back, so the legs keep the sitting pose)


@shot
def sh23():
    """You can't fucking take it anymore. - bent over on the edge of the bed, head in your hands, rocking and
    sobbing; on "fucking" you shake your head in your hands. Low, from the front."""
    n = frames_of("sh23")
    info = room(window_open=(1, 2))
    window_wide()
    bc = info["bed"]
    ff = at("sh23", 40.82)

    def H(lb, ry=0.0):
        return merge(HEADDOWN, {"lowerback": {"rx": lb}, "lowerneck": {"ry": ry}})
    seq = [(1, H(9)), (10, H(16)), (ff - 1, H(11)), (ff + 3, H(11, 16)), (ff + 7, H(11, -16)), (ff + 11, H(11, 13)),
           (ff + 15, H(11, -9)), (ff + 19, H(12, 0)), (ff + 26, H(17)), (n, H(10))]
    seq = [(f, p) for f, p in seq if f <= n]
    y = sit_edge(you_pj(), (bc.x + 0.72, bc.y - 0.42), 58.0, seq=seq, n=n)
    _update()
    F, Rt = fwd_of(y), right_of(y)
    hd = y.world("Head")
    hup = (y.world("Head", tail=True) - hd).normalized()
    hfw = (F - hup * F.dot(hup)).normalized()
    ey = eye(y)
    for side, s in (("Left", -1), ("Right", 1)):                       # your face buried in your hands
        e = bone_empty(y, "Head", ey + hfw * 0.045 - hup * 0.085 + Rt * (s * 0.035), f"headhand23_{side}")
        pe = empty(f"headhand23_{side}_pole", tuple(y.world(f"{side}Arm") + Rt * (s * 0.12) + F * 0.35
                                                     - Vector((0, 0, 0.6))))
        y.ik(f"{side}ForeArm", e, chain=2, pole=pe)
        fingers(y, side, [(1, 18, 10)])
        hand_frame(y, side, 1, hup, Rt * s + hfw * 0.2, e, f"headhand23_{side}_rot")
    sob(y, 1, n, every=5)
    tears(y, n, drops=3, life=12, seed=23)
    _update()
    hd = y.world("Head")
    c0 = hd + F * 0.73 + Rt * 0.61 + Vector((0, 0, -0.22))             # (three-quarter, from your right: clear
    c1 = hd + F * 0.64 + Rt * 0.53 + Vector((0, 0, -0.2))              # of the window and its curtains)
    tg = hd + F * 0.04 + Vector((0, 0, -0.1))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    moonlight("moon23")
    face_light(cam, energy=10, size=1.2, color=(1.0, 0.9, 0.8))
    return n


def pov_eyes(y):
    _update()
    return y.world("Head") + Vector((0, 0, 0.09))


def pov_hand(y):
    """Where your right wrist holds the pistol up in front of your eyes (world, frame 1)."""
    F, Rt = fwd_of(y), right_of(y)
    return pov_eyes(y) + F * 0.36 + Rt * 0.1 - Vector((0, 0, 0.27))


def pov_barrel(y):
    return (fwd_of(y) - right_of(y) * 0.3 - Vector((0, 0, 0.25))).normalized()


def pov_cam(y, look_down=0.3, lens=24):
    """Your eyes: a camera just in front of your face, looking a little down."""
    F = fwd_of(y)
    eyes = pov_eyes(y) + F * 0.15
    tg = eyes + F * 1.0 - Vector((0, 0, look_down))
    cam = Cam(lens=lens, loc=tuple(eyes), target=tuple(tg))
    cam.key(1, loc=tuple(eyes), target=tuple(tg))
    return cam, eyes, tg


def pov_body():
    """You, standing where the twins will hug you (arms hanging)."""
    y = you_pj(tuple(YOU_HUG), rot_z=0.0); pose(y, STAND, base=RELAX); floor_feet(y)
    return y


def eye_mask(cam, keys, name="lids", dist=0.05):
    """Your eyes squeezing shut, from inside: a black mask just in front of the lens with an almond-shaped hole
    that narrows; keys = [(frame, closed 0..1)] (0 = the hole clears the frame)."""
    N = 64
    ring = [(math.cos(2 * math.pi * i / N), math.sin(2 * math.pi * i / N)) for i in range(N)]
    verts = [(x, y, 0.0) for x, y in ring] + [(x * 1000.0, y * 1000.0, 0.0) for x, y in ring]
    faces = [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new("ep28_lid"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0, 0, 0, 1); b.inputs["Roughness"].default_value = 1.0
    b.inputs["Specular IOR Level"].default_value = 0.0
    o.data.materials.append(m)
    o.parent = cam.cam
    o.location = (0.0, 0.0, -dist)
    half_w = dist * 0.5 * cam.cam.data.sensor_width * (1080 / 1920) / cam.cam.data.lens
    for f, c in keys:
        o.scale = (half_w * 1.2, max(0.0015, 0.075 * (dist / 0.05) * (1.0 - c)), 1.0)
        o.keyframe_insert("scale", frame=max(1, f))
    return o


@shot
def sh24():
    """You grab a gun and - YOUR EYES: your trembling right hand comes up into view holding a black pistol."""
    n = frames_of("sh24")
    room(window_open=(1, 2))
    window_wide()
    y = pov_body()
    F, Rt = fwd_of(y), right_of(y)
    sh = y.world("RightArm")
    hp = pov_hand(y)
    low = hp + Rt * 0.05 - F * 0.12 + Vector((0, 0, -0.45))
    fg = at("sh24", 42.5)
    t, c = key_target(y, "Right", "pov24", [(1, low), (fg - 2, low), (fg + 8, hp)],
                      pole=sh + Rt * 0.4 + Vector((0, 0, -0.45)))
    tremble(t, fg + 8, n, amp=0.005, freq=0.7, seed=24)
    fingers(y, "Right", [(1, 72, 35)])
    barrel, up = pov_barrel(y), Vector((0, 0, 1))
    hand_frame(y, "Right", fg + 8, barrel - up * 0.35, up + barrel * 0.2, y.rig, "pov24_rot")
    g = pistol("gun24")
    hold_gun(y, g, "Right", fg + 8, barrel, up, at=fist(y, "Right", fg + 8) - up * 0.035 + barrel * 0.008)
    face(y, 1, DREAD)
    cam, eyes, tg = pov_cam(y)
    cam.key(n, loc=tuple(eyes + Vector((0, 0, -0.01))), target=tuple(tg + Rt * 0.04))
    cam.shake(fg + 6, n, amp=0.005, freq=0.6, seed=24)
    moonlight("moon24")
    face_light(cam, energy=4, size=1.2, color=(1.0, 0.9, 0.8))
    return n


@shot
def sh25():
    """put it to your head. - YOUR EYES: the gun turns and swings up out of sight to your temple; the room shakes;
    your eyes squeeze shut. (It is never fired.)"""
    n = frames_of("sh25")
    room(window_open=(1, 2))
    window_wide()
    y = pov_body()
    F, Rt = fwd_of(y), right_of(y)
    hp = pov_hand(y)
    fh = at("sh25", 44.2)
    tt, ik, rc, barrel, up, gp = temple_grip(y, fh, name="temple25")
    temple_p = tt.location.copy()
    for f, p in ((1, hp), (4, hp), (fh, temple_p)):
        key_obj(tt, f, tuple(p))
    tremble(tt, 1, n, amp=0.004, freq=0.7, seed=25)
    pb, z = pov_barrel(y), Vector((0, 0, 1))                          # (the hand starts turned as in sh24)
    hand_frame(y, "Right", 1, pb - z * 0.35, z + pb * 0.2, y.rig, "pov25_rot")
    fc = y.rig.pose.bones["RightHand"].constraints[-1]
    for f, v in ((1, 1.0), (4, 1.0), (fh - 3, 0.0)):
        fc.influence = v; fc.keyframe_insert("influence", frame=f)
    g = pistol("gun25")
    hold_gun(y, g, "Right", fh, barrel, up, at=gp)
    cam, eyes, tg = pov_cam(y)
    cam.key(fh, loc=tuple(eyes), target=tuple(tg + Rt * 0.06 + Vector((0, 0, 0.05))))
    cam.key(n, loc=tuple(eyes), target=tuple(tg + Rt * 0.04 + Vector((0, 0, 0.02))))
    cam.shake(fh - 2, n, amp=0.012, freq=0.7, seed=25)
    eye_mask(cam, [(1, 0.0), (fh - 3, 0.0), (fh + 5, 0.75), (fh + 11, 0.65), (n, 0.9)])
    moonlight("moon25")
    face_light(cam, energy=4, size=1.2, color=(1.0, 0.9, 0.8))
    return n


def gun_up(y, n, name="temple"):
    """You holding the pistol to your right temple, trembling. Returns (gun, IK target, IK constraint,
    hand-rotation constraint, the gun's Child Of)."""
    tt, ik, rc, barrel, up, gp = temple_grip(y, 1, name=name)
    tremble(tt, 1, n, amp=0.003, freq=0.7, seed=seed_of(name))
    g = pistol(f"gun_{name}")
    c = hold_gun(y, g, "Right", 1, barrel, up, at=gp)
    return g, tt, ik, rc, c


@shot
def sh26():
    """Then two pairs of arms wrap around you. - you stand there, eyes squeezed shut, the gun to your temple,
    shaking; the masked twins swoop in, Dale behind you and Dave at your side, and wrap their arms round you. Your
    eyes pop open."""
    n = frames_of("sh26")
    room(window_open=(1, 2))
    window_wide()
    y, d, v = hug_cast()
    gun_up(y, n, name="t26")
    fw = at("sh26", 46.78)
    for ch, off, f_in in ((d, Vector((-1.25, 0.45, 0.0)), at("sh26", 45.4)), (v, Vector((1.1, 0.0, 0.0)), at("sh26", 45.75))):
        p = ch.rig.location.copy()
        key_loc(ch.rig, 1, p + off); key_loc(ch.rig, f_in, p + off); key_loc(ch.rig, f_in + 12, p)
    keys = [(1, 0.0), (fw - 6, 0.0), (fw + 6, 1.0)]
    arms = hug_arms(y, d, v, keys=keys, only=[("d", "Left"), ("v", "Left"), ("v", "Right")])
    t, c = arms[("d", "Left")]                                         # (Dale's left comes over your shoulder)
    p_chest = t.location.copy()
    lift = y.world("LeftArm") + Vector((0, 0, 0.28))
    key_obj(t, 1, tuple(lift)); key_obj(t, fw - 6, tuple(lift)); key_obj(t, fw + 5, tuple(p_chest))
    sp, pole = dale_side(y)
    t2, c2 = key_target(d, "Right", "side26", [(1, sp)], pole=pole)
    for f, val in keys:
        c2.influence = val; c2.keyframe_insert("influence", frame=max(1, f))
    fingers(d, "Right", [(1, 28, 12)])
    face(y, 1, WINCE); face(y, fw + 4, dict(WINCE, eyeBlinkLeft=0.5, eyeBlinkRight=0.5))
    face(y, fw + 10, dict(WIDE, browInnerUp=0.9))
    face(y, n - 10, dict(WIDE, browInnerUp=0.6, mouthFrownLeft=0.3, mouthFrownRight=0.3))
    NO_BLINK.add(("sh26", y.name))
    face(d, 1, GRIN); face(d, fw + 4, BLISS); face(v, 1, GRIN); face(v, fw + 6, BLISS)
    _update()
    hd = y.world("Head")
    c0, c1 = hd + Vector((0.0, -1.6, -0.12)), hd + Vector((0.0, -1.35, -0.1))
    tg = hd + Vector((0.0, 0.0, -0.2))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    cam.shake(1, fw, amp=0.003, freq=0.6, seed=26)
    moonlight("moon26")
    face_light(cam, energy=12, size=1.4, color=(1.0, 0.9, 0.8))
    return n


@shot
def sh27():
    """Dale takes the gun. - closer, from your right: Dale's free hand comes up from your side, closes over the
    pistol, eases it away from your head and turns it down out of sight; your arm drops."""
    n = frames_of("sh27")
    room(window_open=(1, 2))
    window_wide()
    y, d, v = hug_cast()
    g, tt, ik, rc, gc = gun_up(y, n, name="t27")
    hug_arms(y, d, v, only=[("d", "Left"), ("v", "Left"), ("v", "Right")])
    fg = at("sh27", 48.8)                                               # Dale's hand closes on the gun
    _update(fg)
    gm = g.matrix_world.copy()
    gr, gb, gu = (gm.to_3x3().col[i].normalized() for i in range(3))   # the gun's right, barrel, up (world)
    F, L = fwd_of(y), -right_of(y)
    up = Vector((0, 0, 1))
    side_p, _pole = dale_side(y)
    sh = d.world("RightArm")
    grab = gm @ Vector((-0.055, 0.03, 0.1))                             # (wrist on the far side of the gun, just over
                                                                        # the slide: his fingers curl over toward us)
    away = sh - F * 0.05 - L * 0.12 + up * -0.55
    t, c = key_target(d, "Right", "take27", [(1, side_p), (3, side_p), (fg, grab), (fg + 3, grab - up * 0.01),
                                            (fg + 17, away)],
                      pole=sh - F * 0.25 - L * 0.3 - up * 0.3)
    fingers(d, "Right", [(1, 28, 12), (fg - 4, 8, 4), (fg, 70, 40)])
    o = hand_frame(d, "Right", fg, gr - gu * 0.4, gb, d.rig, "take27_rot")    # palm over the slide, fingers round it
    hc = d.rig.pose.bones["RightHand"].constraints[-1]
    for f, val in ((1, 0.0), (fg - 6, 0.0), (fg - 1, 1.0)):
        hc.influence = val; hc.keyframe_insert("influence", frame=f)
    want = gm @ Vector((0.0, 0.05, 0.074))                              # his fist closes round the middle of the slide
    for _ in range(4):
        grab = grab + (want - fist(d, "Right", fg))
        key_obj(t, fg, tuple(grab)); key_obj(t, fg + 3, tuple(grab - up * 0.01))
    q0 = o.rotation_quaternion.copy()                                   # then the hand turns the muzzle to the floor
    R = gb.rotation_difference(Vector((0, 0, -1)))
    P = o.parent.matrix_world.to_quaternion()
    q1 = P.inverted() @ R @ P @ q0
    for f, q in ((fg + 3, q0), (fg + 15, q1)):
        o.rotation_quaternion = q; o.keyframe_insert("rotation_quaternion", frame=f)
    _update(fg)
    d_hand = d.rig.matrix_world @ d.rig.pose.bones["RightHand"].matrix
    c2 = g.constraints.new("CHILD_OF"); c2.target = d.rig; c2.subtarget = "RightHand"
    c2.inverse_matrix = d_hand.inverted() @ gm @ g.matrix_basis.inverted()
    for cc, a, b in ((gc, 1.0, 0.0), (c2, 0.0, 1.0)):
        cc.influence = a; cc.keyframe_insert("influence", frame=max(1, fg - 1))
        cc.influence = b; cc.keyframe_insert("influence", frame=fg)
    for fcv in g.animation_data.action.fcurves:
        for kp in fcv.keyframe_points:
            kp.interpolation = "CONSTANT"
    for cc in (ik, rc):                                                  # your arm drops back down
        cc.influence = 1.0; cc.keyframe_insert("influence", frame=fg + 2)
        cc.influence = 0.0; cc.keyframe_insert("influence", frame=fg + 14)
    face(y, 1, dict(WIDE, browInnerUp=0.6)); face(y, fg + 6, STUNNED)
    face(d, 1, BLISS); face(d, fg - 6, dict(GRIN, eyeBlinkLeft=0.6, eyeBlinkRight=0.6)); face(v, 1, BLISS)
    _update(1)                                                         # side-on to the gun, from your front-left:
    g1 = g.matrix_world.copy()                                         # Dale's hand comes from behind it, his
    gr1 = g1.to_3x3().col[0].normalized()                              # fingers curling over toward us
    hd = y.world("Head")
    tg = g1.translation * 0.6 + hd * 0.4 + Vector((0, 0, -0.02))
    c0, c1 = tg + gr1 * 1.2 + Vector((0, 0, 0.08)), tg + gr1 * 1.05 + Vector((0, 0, 0.07))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    moonlight("moon27")
    face_light(cam, energy=12, size=1.3, color=(1.0, 0.9, 0.8))
    return n


@shot
def sh28():
    """Dave squeezes you tight. - close on your face between the two masked heads: Dave hugs tighter and tighter;
    your cheeks puff, eyes bulging."""
    n = frames_of("sh28")
    room(window_open=(1, 2))
    window_wide()
    y, d, v = hug_cast()
    f1, f2 = at("sh28", 50.0), at("sh28", 50.8)
    p = v.rig.location.copy()
    tw = YOU_HUG - p; tw.z = 0; tw.normalize()
    hug_arms(y, d, v)
    for f, k in ((1, 0.0), (f1, 0.0), (f1 + 4, 0.03), (f2, 0.035), (f2 + 4, 0.06), (n, 0.065)):
        key_loc(v.rig, f, p + tw * k)
    face(y, 1, dict(WIDE, browInnerUp=0.5)); face(y, f1 + 2, dict(SQUISH, cheekPuff=0.5)); face(y, f2 + 2, SQUISH)
    NO_BLINK.add(("sh28", y.name))
    face(d, 1, BLISS); face(v, 1, BLISS); face(v, f2, dict(BLISS, mouthSmileLeft=1.0, mouthSmileRight=1.0))
    _update()
    hd = y.world("Head")
    c0, c1 = hd + Vector((0.05, -0.85, 0.08)), hd + Vector((0.05, -0.72, 0.07))
    tg = hd + Vector((0.0, 0.0, 0.02))
    cam = Cam(lens=34, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    cam.shake(f2, f2 + 6, amp=0.006, freq=0.8, seed=28)
    moonlight("moon28")
    face_light(cam, energy=12, size=1.3, color=(1.0, 0.9, 0.8))
    return n


@shot
def sh29():
    """Don't do it, buddy. - close on Dale, cheek pressed to the top of your head, murmuring it."""
    n = frames_of("sh29")
    room(window_open=(1, 2))
    window_wide()
    y, d, v = hug_cast()
    hug_arms(y, d, v)
    say(d, "sh29", 51.7, 52.5)
    face(v, 1, BLISS); face(y, 1, DEAD_INSIDE)
    _update()
    hdd, hy = d.world("Head"), y.world("Head")
    mid = hdd * 0.6 + hy * 0.4
    c0, c1 = mid + Vector((0.1, -0.78, -0.02)), mid + Vector((0.08, -0.66, -0.02))
    tg = mid + Vector((0.0, 0.0, 0.0))
    cam = Cam(lens=36, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    moonlight("moon29")
    face_light(cam, energy=12, size=1.3, color=(1.0, 0.9, 0.8))
    return n


@shot
def sh30():
    """Who else are we gonna spoon? - all three in the hug: Dave asks it, beaming; hearts pop round the twins; you
    stare dead-eyed into the lens. Hold."""
    n = frames_of("sh30")
    room(window_open=(1, 2))
    window_wide()
    y, d, v = hug_cast()
    hug_arms(y, d, v)
    say(v, "sh30", 53.2, 54.3)
    face(d, 1, BLISS); face(y, 1, DEAD_INSIDE)
    NO_BLINK.add(("sh30", y.name))
    _update()
    hd = y.world("Head")
    c0, c1 = hd + Vector((0.0, -1.25, -0.04)), hd + Vector((0.0, -0.95, -0.02))
    tg = hd + Vector((0.0, 0.0, 0.02))
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(tg))
    cam.key(1, loc=tuple(c0), target=tuple(tg)); cam.key(n, loc=tuple(c1), target=tuple(tg))
    look_keys(y, cam_eye(cam), [(1, 0.9)])
    love(cam, d, n, f0=at("sh30", 53.9), seed=5); love(cam, v, n, f0=at("sh30", 54.0), seed=6)
    moonlight("moon30")
    face_light(cam, energy=12, size=1.3, color=(1.0, 0.9, 0.8))
    return n
