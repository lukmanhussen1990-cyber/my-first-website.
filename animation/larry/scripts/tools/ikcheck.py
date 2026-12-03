# No-render check, per shot and frame: the camera's distance to the nearest bone (inside a body?), IK reach errors
# (wrist to its weighted target: more than ~0.02 at full weight = the hand floats off its prop), and where heads,
# hands and props land in the frame. Usage:
#   xvfb-run -a $B -b --python scripts/tools/ikcheck.py -- ep25 sh19:1,8,20 sh20      (frames default to first/mid/last)
#   NC_OBJS=nbk,card prints where objects whose names start with those land.
import bpy, sys, os
from mathutils import Vector
_args = sys.argv[sys.argv.index("--") + 1:]
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", _args[0])
sys.path[:0] = [L, os.path.join(L, "..", "scripts")]
import lib, shots
from bpy_extras.object_utils import world_to_camera_view as w2c
OBJS = [k for k in os.environ.get("NC_OBJS", "").split(",") if k]
for arg in _args[1:]:
    name, _, fr = arg.partition(":")
    lib.reset(samples=1)
    if hasattr(shots, "nb"):
        shots.nb._CACHE.clear()
    n = shots.SHOTS[name]()
    sc = bpy.context.scene
    frames = [int(x) for x in fr.split(",")] if fr else [1, n // 2, n]
    rigs = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    print(f"== {name} n={n} rigs={[r.name for r in rigs]}")
    for f in frames:
        sc.frame_set(f); bpy.context.view_layer.update()
        cam = sc.camera; cp = cam.matrix_world.translation
        def fc(p):
            v = w2c(sc, cam, p); return f"({v.x:.2f},{v.y:.2f},{v.z:.2f})" + ("" if 0 <= v.x <= 1 and 0 <= v.y <= 1 and v.z > 0 else "!OUT")
        line = [f"f{f} cam=({cp.x:.2f},{cp.y:.2f},{cp.z:.2f}) lens={cam.data.lens:.0f}"]
        for r in rigs:
            dmin, bmin = 9, ""
            for pb in r.pose.bones:
                for p in (pb.head, pb.tail):
                    d = ((r.matrix_world @ p) - cp).length
                    if d < dmin:
                        dmin, bmin = d, pb.name
            hd = r.matrix_world @ r.pose.bones["Head"].head
            rh = r.matrix_world @ r.pose.bones["RightHand"].head; lh = r.matrix_world @ r.pose.bones["LeftHand"].head; rs = r.matrix_world @ r.pose.bones["RightArm"].head
            el = (r.matrix_world @ r.pose.bones["RightForeArm"].head) - rs
            hz = (r.matrix_world @ r.pose.bones["Hips"].head).z; kz = min((r.matrix_world @ r.pose.bones[b].head).z for b in ("LeftLeg", "RightLeg")); kx = (r.matrix_world @ r.pose.bones["LeftLeg"].head).x
            line.append(f"\n   {r.name[:8]} near={dmin:.2f}({bmin}) head={fc(hd)} z{hd.z:.2f} RH={fc(rh)} LH={fc(lh)} hdW=({hd.x:.2f},{hd.y:.2f}) hipZ={hz:.2f} kneeZ={kz:.2f} kneeX={kx:.2f} RshW=({rs.x:.2f},{rs.y:.2f},{rs.z:.2f}) elb=({el.x:.2f},{el.y:.2f},{el.z:.2f})")
            for side in ("Right", "Left"):
                pb = r.pose.bones[f"{side}ForeArm"]
                wr = r.matrix_world @ pb.tail
                acc, wsum = Vector(), 0.0
                for c in pb.constraints:
                    if c.type == "IK" and c.target and c.influence > 0.01:
                        acc += c.target.matrix_world.translation * c.influence; wsum += c.influence
                if wsum > 0:
                    t = acc / wsum
                    line.append(f" {side[0]}ik_err={(wr - t).length:.3f}(w{wsum:.2f})")
        for o in bpy.data.objects:
            if any(o.name.startswith(k) for k in OBJS):
                line.append(f"\n   {o.name[:16]}={fc(o.matrix_world.translation)}")
        print(" ".join(line))
