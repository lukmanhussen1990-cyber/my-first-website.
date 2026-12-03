# Framing check without rendering: prints where each character's head, hips and feet land in the frame
# (x 0..1 left-right, y 0..1 bottom-top, depth in m; "!OUT" = off the frame) at the first, middle and last frame.
# Usage: xvfb-run -a $B -b --python scripts/tools/fcheck.py -- ep24 sh13 [sh15 ...]
# (FC_OBJS=sweater,phone also prints where objects whose names start with those land; FC_BONES=RightHand adds bones.)
# The portrait frame is narrow (about +-21 degrees across at lens 26): run this before previewing a re-staged shot.
import bpy, sys, os
args = sys.argv[sys.argv.index("--") + 1:]
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", args[0])
sys.path[:0] = [L, os.path.join(L, "..", "scripts")]
os.environ["MODE"] = "fast"
import lib, shots
from bpy_extras.object_utils import world_to_camera_view
for name in args[1:]:
    lib.reset(samples=1)
    if hasattr(shots, "nb"):
        shots.nb._CACHE.clear()                     # cached materials of the previous shot are freed by reset()
    n = shots.SHOTS[name]()
    sc = bpy.context.scene
    rigs = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    for f in sorted({1, n // 2, n}):
        sc.frame_set(f); bpy.context.view_layer.update()
        out = []
        for r in rigs:
            for b in ("Head", "Hips", "LeftFoot") + tuple(x for x in os.environ.get("FC_BONES", "").split(",") if x):
                p = r.matrix_world @ r.pose.bones[b].head
                v = world_to_camera_view(sc, sc.camera, p)
                ok = "" if (0 <= v.x <= 1 and 0 <= v.y <= 1) else "!OUT"
                out.append(f"{r.name[:6]}.{b[:4]}=({v.x:.2f},{v.y:.2f},{v.z:.1f}){ok}")
        print(f"FC {name} f{f}: " + "  ".join(out))
        objs = [o for o in bpy.data.objects if any(o.name.startswith(k) for k in os.environ.get("FC_OBJS", "").split(",") if k)]
        if objs:                                    # FC_OBJS=sweater,gfphone: where props land too (their origins)
            po = []
            for o in objs:
                v = world_to_camera_view(sc, sc.camera, o.matrix_world.translation)
                ok = "" if (0 <= v.x <= 1 and 0 <= v.y <= 1 and v.z > 0) else "!OUT"
                po.append(f"{o.name[:14]}=({v.x:.2f},{v.y:.2f},{v.z:.2f}){ok}")
            print(f"FO {name} f{f}: " + "  ".join(po))
