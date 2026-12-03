# What fills the frame, without rendering: casts a grid of rays through the camera frame (default 24 x 42) and
# prints, per frame, the share of the image covered by each character, by a prop (an object and its children, named
# with FC_PROPS, default "nbk"), and by everything else - e.g. to prove an over-the-shoulder shot of a page is not
# blocked by the reader's arm.
# Usage: xvfb-run -a $B -b --python scripts/tools/framecov.py -- ep25 sh19:1,20,45 [sh20 ...]
import bpy, sys, os
from mathutils import Vector
args = sys.argv[sys.argv.index("--") + 1:]
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", args[0])
sys.path[:0] = [L, os.path.join(L, "..", "scripts")]
os.environ["MODE"] = "fast"
import lib, shots
PROPS = os.environ.get("FC_PROPS", "nbk").split(",")
if os.environ.get("PAGE_DIR"):                       # (try another page camera direction)
    shots.PAGE_DIR = tuple(float(x) for x in os.environ["PAGE_DIR"].split(","))
if os.environ.get("PAGE_TY"):
    shots.PAGE_TY = float(os.environ["PAGE_TY"])
GX, GY = 24, 42


def ray(sc, dg, a, d, dist=50.0):
    while dist > 0:
        hit, loc, nrm, fi, ob, m2 = sc.ray_cast(dg, a, d, distance=dist)
        if not hit or (ob.visible_camera and not ob.hide_render):
            return ob if hit else None
        step = (loc - a).length + 1e-4
        a = loc + d * 1e-4; dist -= step
    return None


def owner(ob, rigs):
    o = ob
    while o is not None:
        if o.name in PROPS:
            return o.name
        if o.type == "ARMATURE":
            return o.name
        o = o.parent
    for m in ob.modifiers:
        if m.type == "ARMATURE" and m.object is not None:
            return m.object.name
    return "other"


for spec in args[1:]:
    name, _, fr = spec.partition(":")
    lib.reset(samples=1)
    if hasattr(shots, "nb"):
        shots.nb._CACHE.clear()
    n = shots.SHOTS[name]()
    sc = bpy.context.scene
    frames = [int(x) if x != "n" else n for x in fr.split(",")] if fr else sorted({1, n // 2, n})
    rigs = {o.name for o in bpy.data.objects if o.type == "ARMATURE"}
    for f in frames:
        sc.frame_set(f); bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        cam = sc.camera
        tr, br, bl, tl = cam.data.view_frame(scene=sc)
        M = cam.matrix_world; R = M.to_3x3(); o = M.translation
        cnt = {}
        for j in range(GY):
            for i in range(GX):
                u, v = (i + 0.5) / GX, (j + 0.5) / GY
                p = tl + (tr - tl) * u + (bl - tl) * v
                ob = ray(sc, dg, o, (R @ p).normalized())
                k = owner(ob, rigs) if ob else "none"
                cnt[k] = cnt.get(k, 0) + 1
        tot = GX * GY
        print(f"COV {name} f{f}: " + "  ".join(f"{k}={100 * c / tot:.0f}%" for k, c in sorted(cnt.items(), key=lambda kv: -kv[1])))
