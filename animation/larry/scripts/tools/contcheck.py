# Continuity check across cuts without rendering: builds shot A, reads its last frame, builds shot B, reads its first
# frame, and prints for every character in both how far things jump at the cut: hips, hands and feet (metres), head
# direction (yaw/pitch, degrees) and the props whose names they share (sweater05 ~ sweater04: trailing digits are
# ignored). Big jumps between shots that continue the same moment are continuity errors (a cut to another time or
# place is fine).
# Usage: xvfb-run -a $B -b --python scripts/tools/contcheck.py -- ep25 sh04:sh05 sh09:sh10 ...
import bpy, sys, os, re, math
from mathutils import Vector
args = sys.argv[sys.argv.index("--") + 1:]
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", args[0])
sys.path[:0] = [L, os.path.join(L, "..", "scripts")]
os.environ["MODE"] = "fast"
import lib, shots
BONES = ("Hips", "LeftHand", "RightHand", "LeftFoot", "RightFoot")
CACHE = {}


def state(name, last):
    key = (name, last)
    if key in CACHE:
        return CACHE[key]
    lib.reset(samples=1)
    if hasattr(shots, "nb"):
        shots.nb._CACHE.clear()
    n = shots.SHOTS[name]()
    sc = bpy.context.scene
    out = {}
    for f, tag in ((n, True), (1, False)):
        sc.frame_set(f); bpy.context.view_layer.update()
        rigs = {}
        for r in [o for o in bpy.data.objects if o.type == "ARMATURE"]:
            pb = r.pose.bones
            b = {k: (r.matrix_world @ pb[k].head) for k in BONES if k in pb}
            hm = r.matrix_world @ pb["Head"].matrix
            fw = (hm.to_3x3() @ Vector((0, 0, 1))).normalized()
            yaw = math.degrees(math.atan2(fw.y, fw.x)); pitch = math.degrees(math.asin(max(-1, min(1, fw.z))))
            rigs[r.name] = (b, yaw, pitch)
        props = {}
        for o in bpy.data.objects:
            m = re.fullmatch(r"([a-z]+?)\d*", o.name)
            if m and o.type in ("MESH", "EMPTY", "CURVE") and o.parent is None:
                props[m.group(1)] = (o.matrix_world.translation.copy(), not o.hide_render)
        out[tag] = (rigs, props)
    CACHE[(name, True)] = out[True]; CACHE[(name, False)] = out[False]
    return CACHE[key]


for spec in args[1:]:
    a, b = spec.split(":")
    ra, pa = state(a, True)
    rb, pb_ = state(b, False)
    for rn in sorted(set(ra) & set(rb)):
        (ba, ya, pia), (bb, yb, pib) = ra[rn], rb[rn]
        dy = (yb - ya + 180) % 360 - 180
        js = " ".join(f"{k.replace('Left', 'L').replace('Right', 'R')}={(bb[k] - ba[k]).length:.2f}" for k in BONES if k in ba and k in bb)
        print(f"CONT {a}>{b} {rn}: {js} | head yaw {ya:+.0f}>{yb:+.0f} (d{dy:+.0f}) pitch {pia:+.0f}>{pib:+.0f} (d{pib - pia:+.0f})")
    for k in sorted(set(pa) & set(pb_)):
        (la, va), (lb, vb) = pa[k], pb_[k]
        if (lb - la).length > 0.05 or va != vb:
            print(f"PROP {a}>{b} {k}: moved {(lb - la).length:.2f} m, shown {va}>{vb}")
    only_a = sorted(k for k in set(pa) - set(pb_) if pa[k][1]); only_b = sorted(k for k in set(pb_) - set(pa) if pb_[k][1])
    print(f"ONLY {a}>{b}: end of {a} only {only_a} | start of {b} only {only_b}")
