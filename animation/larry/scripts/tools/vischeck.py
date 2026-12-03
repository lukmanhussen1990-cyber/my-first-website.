# Visibility check without rendering: how much of a character the camera really sees, and what hides the rest.
# Samples up to 500 vertices of each of the character's meshes (body, clothes, hair, shoes) per frame and casts a
# ray from the camera to each: a vertex is "seen" when it is inside the frame and nothing else is in the way.
# Prints per frame the seen count / in-frame count, the image bbox of what is seen (x 0..1 left-right, y 0..1
# bottom-top) and the parts seen most (mesh:bone group (mean x, y)) - e.g. to prove someone hiding behind another
# character is really hidden, or that a face is not blocked by a prop.
# Usage: xvfb-run -a $B -b --python scripts/tools/vischeck.py -- ep25 sh26:1,30,60 dale_ref [you_ref ...]
import bpy, sys, os, random
from bpy_extras.object_utils import world_to_camera_view
args = sys.argv[sys.argv.index("--") + 1:]
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", args[0])
sys.path[:0] = [L, os.path.join(L, "..", "scripts")]
os.environ["MODE"] = "fast"
import lib, shots
if os.environ.get("PAGE_DIR"):                       # (try another page camera direction)
    shots.PAGE_DIR = tuple(float(x) for x in os.environ["PAGE_DIR"].split(","))
if os.environ.get("PAGE_TY"):
    shots.PAGE_TY = float(os.environ["PAGE_TY"])
spec, who = args[1], args[2:]
name, _, fr = spec.partition(":")
lib.reset(samples=1)
if hasattr(shots, "nb"):
    shots.nb._CACHE.clear()
n = shots.SHOTS[name]()
frames = [int(x) for x in fr.split(",")] if fr else sorted({1, n // 2, n})
sc = bpy.context.scene


def ray(dg, a, d, dist):
    """The first surface the camera can see along the ray (walls hidden from the camera only are passed through)."""
    while dist > 0:
        hit, loc, nrm, fi, ob, m2 = sc.ray_cast(dg, a, d, distance=dist)
        if not hit or (ob.visible_camera and not ob.hide_render):
            return hit, loc, ob
        step = (loc - a).length + 1e-4
        a = loc + d * 1e-4; dist -= step
    return False, None, None


for f in frames:
    sc.frame_set(f); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    cam = sc.camera.matrix_world.translation
    for rn in who:
        rig = bpy.data.objects[rn]
        meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and (o.parent == rig or any(
            m.type == "ARMATURE" and m.object == rig for m in o.modifiers))]
        own = {o.name for o in meshes}
        seen = tot = 0; xs, ys = [], []; parts = {}; blockers = {}
        rnd = random.Random(1)
        for o in meshes:
            ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = ev.matrix_world
            for i in rnd.sample(range(len(me.vertices)), min(len(me.vertices), 500)):
                p = mw @ me.vertices[i].co
                v = world_to_camera_view(sc, sc.camera, p)
                if not (0 <= v.x <= 1 and 0 <= v.y <= 1 and v.z > 0):
                    continue
                tot += 1
                d = p - cam
                hit, loc, ob = ray(dg, cam, d.normalized(), d.length + 0.02)
                if (not hit) or ob.name in own or (loc - cam).length > d.length - 0.01:
                    seen += 1; xs.append(v.x); ys.append(v.y)
                    gs = sorted(o.data.vertices[i].groups, key=lambda g: -g.weight) if i < len(o.data.vertices) else []
                    k = f"{o.name.split('.')[-1][:10]}:{o.vertex_groups[gs[0].group].name if gs else '-'}"
                    parts.setdefault(k, []).append((v.x, v.y))
                else:
                    blockers[ob.name] = blockers.get(ob.name, 0) + 1
            ev.to_mesh_clear()
        bb = f"x{min(xs):.2f}-{max(xs):.2f} y{min(ys):.2f}-{max(ys):.2f}" if xs else "-"
        top = sorted(parts.items(), key=lambda kv: -len(kv[1]))[:6]
        ps = " ".join(f"{k}={len(v)}({sum(a for a, _ in v) / len(v):.2f},{sum(b for _, b in v) / len(v):.2f})" for k, v in top)
        bl = " ".join(f"{k[:16]}={c}" for k, c in sorted(blockers.items(), key=lambda kv: -kv[1])[:3])
        print(f"VIS {name} f{f} {rn}: seen {seen}/{tot} {bb} | parts {ps} | hidden by {bl}")
