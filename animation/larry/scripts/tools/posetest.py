# Pose test: try variants of a shot's tuning knobs (module-level dicts in shots.py, e.g. ep25 FOLD) and see each
# from three sides. Per variant it rebuilds the shot and renders stills at 35%: the shot camera, then a 3/4 front
# view and a side view of one character alone (the set hidden). It also prints where that character's elbows,
# wrists and hand tips are relative to each shoulder (out = toward that arm's own side, fwd, up; metres).
# Usage: xvfb-run -a $B -b --python scripts/tools/posetest.py -- ep25 <outdir> sh09 21 '{"a": {}, "f": {"FOLD": {"elbow": [0.2, 0.9]}}}'
#        POSE_RIG=you_ref picks the character (default: the first armature).
import bpy, sys, os, json
from mathutils import Vector
args = sys.argv[sys.argv.index("--") + 1:]
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", args[0])
sys.path[:0] = [L, os.path.join(L, "..", "scripts")]
import lib, shots
out, shot, frame, tests = args[1], args[2], int(args[3]), json.loads(args[4])
base = {k: dict(v) for k, v in vars(shots).items() if k.isupper() and isinstance(v, dict)}
os.makedirs(out, exist_ok=True)
for tag, over in tests.items():
    lib.reset(samples=2)
    if hasattr(shots, "nb"):
        shots.nb._CACHE.clear()
    for k, v in base.items():
        setattr(shots, k, dict(v, **over.get(k, {})))
    shots.SHOTS[shot]()
    sc = bpy.context.scene
    sc.frame_set(frame); bpy.context.view_layer.update()
    rigs = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    rig = next((o for o in rigs if o.name == os.environ.get("POSE_RIG")), rigs[0])
    M = rig.matrix_world.to_3x3()
    F = M @ Vector((0, -1, 0)); F.z = 0; F.normalize()
    Rt = M @ Vector((-1, 0, 0)); Rt.z = 0; Rt.normalize()
    W = lambda b, t=False: rig.matrix_world @ (rig.pose.bones[b].tail if t else rig.pose.bones[b].head)
    for side, sg in (("Left", 1), ("Right", -1)):
        sh = W(f"{side}Arm")
        rel = lambda v: f"(out {(v - sh).dot(-Rt * sg):+.2f} fwd {(v - sh).dot(F):+.2f} up {(v - sh).z:+.2f})"
        print(f"POSE {shot} {tag} {rig.name} {side}: elbow {rel(W(f'{side}ForeArm'))} wrist "
              f"{rel(W(f'{side}ForeArm', True))} handtip {rel(W(f'{side}Hand', True))}")
    sc.render.resolution_percentage = 35
    sc.eevee.taa_render_samples = 2
    sc.render.filepath = os.path.join(out, f"{shot}_{tag}_cam.png")
    bpy.ops.render.render(write_still=True)
    own = {o.name for o in bpy.data.objects if o.type == "MESH" and (o.parent == rig or any(
        m.type == "ARMATURE" and m.object == rig for m in o.modifiers))}
    hidden = [o for o in bpy.data.objects if o.type == "MESH" and o.name not in own and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    sp = W("Spine1"); cam = sc.camera
    for vname, loc in (("q", sp + F * 1.5 + Rt * 0.8 + Vector((0, 0, 0.15))), ("side", sp + Rt * 1.6 + F * 0.15 + Vector((0, 0, 0.1)))):
        cd = bpy.data.cameras.new("pt_" + vname); co = bpy.data.objects.new("pt_" + vname, cd)
        sc.collection.objects.link(co); cd.lens = 45; co.location = loc
        co.rotation_euler = (sp + Vector((0, 0, -0.05)) - loc).to_track_quat("-Z", "Y").to_euler()
        sc.camera = co
        sc.render.filepath = os.path.join(out, f"{shot}_{tag}_{vname}.png")
        bpy.ops.render.render(write_still=True)
    sc.camera = cam
    for o in hidden:
        o.hide_render = False
print("POSETEST_DONE")
