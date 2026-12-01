"""Shot definitions for Episode 22 "Get Off My Bike": all you want is to ride your bike, but every time you open the
garage Dale's on it (ringing your bell, wearing your helmet). You lock it - he picks the lock with his teeth; you chain
it to a tree - he rides off with the tree; you hide it in the attic - he rides it down the stairs, through the kitchen
and through your breakfast; you sell it - the buyer pulls off his mask: Dale; you buy a brand new bike - Dale's
already on it in the shop. You give up and walk; Dale rides past ringing the bell. 3 AM: the bike is yours, nobody's on
it, you pedal - it feels heavy: Dale welded on a second seat, and Larry's in the basket.
Same pipeline as episodes 1-21 (imports the newest episode, 21 -> 20 -> ...). Cast: you (you_casual), Dale, Larry.
The bike (with its bell, basket and the welded second seat), the helmet, lock, chain, ski mask, the garage, attic,
stairs, kitchen and bike shop are scene objects made here; the street is episode 19's. Riders pedal with a per-frame
pose: both legs solved onto the pedals (two-bone IK in the bike's side plane) and baked like a mocap clip."""
import bpy, bmesh, math, os, random, sys, tempfile, importlib.util
from mathutils import Vector, Euler, Matrix
import lib, mocap
from lib import (empty, mat_flat, mat_tex, box, plane, decal, cylinder, model, world_color,
                 sun, area, point, Cam, key_loc, key_rot, key_scale)
from cuts import CUTS

_HERE = os.path.dirname(os.path.abspath(__file__))


def _load(modname, folder):
    spec = importlib.util.spec_from_file_location(modname, os.path.join(_HERE, "..", folder, "shots.py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[modname] = m
    spec.loader.exec_module(m)
    return m


ep21 = _load("ep21shots", "ep21")         # newest episode (its chain: 20, 19, 18, ... 1)
ep20, ep19, ep18, ep17, ep16, ep15, ep14 = ep21.ep20, ep21.ep19, ep21.ep18, ep21.ep17, ep21.ep16, ep21.ep15, ep21.ep14
ep13, ep12, ep11, ep9, ep7, ep6, ep4, ep2, ep1 = (ep21.ep13, ep21.ep12, ep21.ep11, ep21.ep9, ep21.ep7, ep21.ep6,
                                                   ep21.ep4, ep21.ep2, ep21.ep1)
from ep2shots import (SMILE, SMUG, CREEPY, CREEPY_ENJOY, UNEASY, DETERMINED, SHOCK, DEADPAN, SERENE, TADA, face,
                      blink, look_at, hand_ik, src, pose, settle, on_bone)  # noqa: E402
STERN, RAGE = ep1.STERN, ep1.RAGE
GRIN, SAD, SCREAM, GROSSED = ep6.GRIN, ep7.SAD, ep9.SCREAM, ep12.GROSSED
load_char, closeup, face_light = ep9.load_char, ep9.closeup, ep9.face_light
look_keys = ep12.look_keys
rocker, glue, rock, hold, head = ep13.rocker, ep13.glue, ep13.rock, ep13.hold, ep13.head
dale_char, idle, tears, sob = ep15.dale_char, ep15.idle, ep15.tears, ep15.sob
BEAM, WINK, WIDE, SNUG = ep17.BEAM, ep17.WINK, ep17.WIDE, ep17.SNUG
LOVE = ep18.LOVE
reik, hide, hearts = ep18.reik, ep18.hide, ep18.hearts
vis, splat_on = ep14.vis, ep14.splat_on
fwd, left_of, front_cam, darken = ep21.fwd, ep21.left_of, ep21.front_cam, ep21.darken
D22 = os.path.join(lib.SCRATCH, "ep22", "decals")
D19 = ep19.D19

SHOTS = {}


def shot(fn):
    SHOTS[fn.__name__] = fn
    return fn


def frames_of(name):
    for i, (n, t) in enumerate(CUTS[:-1]):
        if n == name:
            return round(CUTS[i + 1][1] * lib.FPS) - round(t * lib.FPS)
    raise KeyError(name)


NIGHT = (0.75, 0.82, 1.0)
WARM = (1.0, 0.82, 0.6)
ANNOYED = ep14.ANNOYED
STRAIN = {"browDownLeft": 0.9, "browDownRight": 0.9, "eyeSquintLeft": 0.8, "eyeSquintRight": 0.8,
          "mouthStretchLeft": 0.8, "mouthStretchRight": 0.8, "jawOpen": 0.12, "noseSneerLeft": 0.5, "noseSneerRight": 0.5}
BITE = {"mouthStretchLeft": 1.0, "mouthStretchRight": 1.0, "mouthUpperUpLeft": 0.8, "mouthUpperUpRight": 0.8,
        "mouthLowerDownLeft": 0.7, "mouthLowerDownRight": 0.7, "jawOpen": 0.18, "eyeSquintLeft": 0.6, "eyeSquintRight": 0.6}
WHEE = dict(BEAM, jawOpen=0.55)


def you_char(loc=(0, 0, 0), rot_z=0.0, sd=True):
    return load_char("you_casual", loc, rot_z=rot_z, subdiv=sd, tag="you")


def larry_char(loc=(0, 0, 0), rot_z=0.0, sd=True):
    return ep14.larry_char(loc, rot_z=rot_z, sd=sd, dress=False)


# ============================================================================ the bike
R_W = 0.34                     # wheel radius (tyre)
GEAR = 2.4                     # wheel turns per crank turn
CRANK = 0.17
RA, FA = Vector((-0.53, 0, R_W)), Vector((0.53, 0, R_W))
BB = Vector((-0.06, 0, 0.29))
ST = Vector((-0.24, 0, 0.82))  # top of the seat tube
SADDLE = Vector((-0.27, 0, 0.93))   # saddle top
HT_BOT, HT_TOP = Vector((0.40, 0, 0.66)), Vector((0.36, 0, 0.80))
GRIPS = {"Left": Vector((0.17, 0.27, 1.03)), "Right": Vector((0.17, -0.27, 1.03))}   # rider faces +X: left is +Y
BELL = Vector((0.24, -0.19, 1.035))
SADDLE2 = Vector((-0.8, 0, 0.99))   # the welded second seat
BASKET = Vector((0.78, 0, 0.74))    # big basket: centre of its floor


def tube(name, p0, p1, r, mat, parent, verts=10):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    c = cylinder(name, r, d.length, (p0 + p1) / 2, mat, verts=verts)
    c.rotation_mode = "QUATERNION"
    c.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    c.parent = parent
    return c


def pedal_pos(theta, side):
    """Pedal axle in bike space (x forward, z up) for crank angle theta; the left arm points forward at theta 0 and
    the crank turns forwards (+Y rotation: the front pedal goes down)."""
    a = theta + (0.0 if side == "Left" else math.pi)
    return Vector((BB.x + CRANK * math.cos(a), 0.0, BB.z - CRANK * math.sin(a)))


class Bike:
    """A bicycle facing +X, origin on the ground midway between the tyres. Parts hang off self.root; wheels, crank
    and pedals are keyed by move()/park(); self.theta[f-1] is the crank angle at frame f (for the riders)."""

    def __init__(self, name="bike", color=(0.6, 0.03, 0.03), basket=False, tandem=False, stand=True, bell=True):
        self.name = name
        self.root = root = empty(name)
        paint = ep6.paint(f"{name}_paint", color, metal=0.35, rough=0.3)
        black = mat_flat("bk_black", (0.02, 0.02, 0.022), rough=0.7)
        steel = mat_flat("bk_steel", (0.62, 0.63, 0.65), metal=0.9, rough=0.3)
        tyre = mat_flat("bk_tyre", (0.03, 0.03, 0.03), rough=0.85)
        # frame
        tube(f"{name}_top", ST + Vector((0.01, 0, -0.03)), HT_TOP, 0.022, paint, root)
        tube(f"{name}_down", BB, HT_BOT, 0.026, paint, root)
        tube(f"{name}_seat", BB, ST, 0.022, paint, root)
        tube(f"{name}_head", HT_BOT + Vector((0.01, 0, -0.03)), HT_TOP + Vector((-0.005, 0, 0.03)), 0.028, paint, root)
        for s in (1, -1):
            tube(f"{name}_cs{s}", BB, RA + Vector((0, s * 0.06, 0)), 0.013, paint, root)
            tube(f"{name}_ss{s}", ST + Vector((0.0, 0, -0.03)), RA + Vector((0, s * 0.06, 0)), 0.012, paint, root)
            tube(f"{name}_fork{s}", HT_BOT + Vector((0, s * 0.03, 0)), FA + Vector((0, s * 0.05, 0)), 0.014, paint, root)
        tube(f"{name}_post", ST, SADDLE + Vector((0.0, 0, -0.04)), 0.014, steel, root)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1.0, location=(0, 0, 0))
        sd = bpy.context.object; sd.name = f"{name}_saddle"; sd.scale = (0.14, 0.085, 0.035)
        sd.location = SADDLE + Vector((0, 0, -0.02)); sd.data.materials.append(black); bpy.ops.object.shade_smooth()
        sd.parent = root
        # stem and cruiser bars swept back to the grips
        stem = HT_TOP + Vector((-0.01, 0, 0.17))
        tube(f"{name}_stem", HT_TOP, stem, 0.016, steel, root)
        for side, g in GRIPS.items():
            s = 1 if side == "Left" else -1
            mid = Vector((0.31, s * 0.2, 1.0))
            tube(f"{name}_bar{side}a", stem, mid, 0.012, steel, root)
            tube(f"{name}_bar{side}b", mid, g + Vector((0.03, 0, 0)), 0.012, steel, root)
            tube(f"{name}_grip{side}", g + Vector((0.05, 0, 0)), g + Vector((-0.06, s * 0.0, 0)), 0.018, black, root)
        if bell:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=7, radius=0.026, location=(0, 0, 0))
            b = bpy.context.object; b.name = f"{name}_bell"; b.scale = (1, 1, 0.7); b.location = BELL
            b.data.materials.append(mat_flat("bk_bell", (0.85, 0.82, 0.55), metal=1.0, rough=0.2)); b.parent = root
        # wheels
        self.wheels = []
        for nm, ax in (("rear", RA), ("front", FA)):
            w = empty(f"{name}_wheel_{nm}", ax); w.parent = root; w.rotation_mode = "XYZ"
            for k, (rr, mr, m) in enumerate(((R_W - 0.03, 0.03, tyre), (R_W - 0.055, 0.011, steel))):
                bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=mr, major_segments=40, minor_segments=8,
                                                 location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
                t = bpy.context.object; t.name = f"{name}_{nm}_ring{k}"; t.data.materials.append(m); t.parent = w
            cylinder(f"{name}_{nm}_hub", 0.03, 0.11, (0, 0, 0), steel, rot=(90, 0, 0), verts=12).parent = w
            for k in range(12):
                a = math.radians(k * 30)
                sp = box(f"{name}_{nm}_spoke{k}", (0.004, 0.004, R_W - 0.06), (0, 0, 0), steel)
                sp.location = (math.sin(a) * (R_W - 0.06) / 2, (0.02 if k % 2 else -0.02), math.cos(a) * (R_W - 0.06) / 2)
                sp.rotation_euler = (0, a, 0); sp.parent = w
            self.wheels.append(w)
        # drivetrain
        self.crank = cr = empty(f"{name}_crank", BB); cr.parent = root; cr.rotation_mode = "XYZ"
        bpy.ops.mesh.primitive_torus_add(major_radius=0.1, minor_radius=0.008, major_segments=32, minor_segments=6,
                                         location=(0, -0.08, 0), rotation=(math.pi / 2, 0, 0))
        ring = bpy.context.object; ring.data.materials.append(steel); ring.parent = cr
        self.pedals = {}
        for side, y in (("Left", 0.095), ("Right", -0.095)):
            a0 = 0.0 if side == "Left" else math.pi
            arm_end = Vector((CRANK * math.cos(a0), y, -CRANK * math.sin(a0)))
            tube(f"{name}_arm{side}", Vector((0, y, 0)), arm_end, 0.011, steel, cr)
            pe = empty(f"{name}_pedal{side}", arm_end); pe.parent = cr; pe.rotation_mode = "XYZ"
            box(f"{name}_pedalbox{side}", (0.1, 0.07, 0.022), (0, (0.04 if side == "Left" else -0.04), 0), black).parent = pe
            self.pedals[side] = pe
        bpy.ops.mesh.primitive_torus_add(major_radius=0.04, minor_radius=0.006, major_segments=20, minor_segments=6,
                                         location=RA + Vector((0, -0.08, 0)), rotation=(math.pi / 2, 0, 0))
        cog = bpy.context.object; cog.data.materials.append(steel); cog.parent = root
        for dz in (0.095, -0.095):
            p0 = BB + Vector((0, -0.08, dz)); p1 = RA + Vector((0, -0.08, dz * 0.42))
            tube(f"{name}_chain{dz}", p0, p1, 0.005, black, root, verts=6)
        if stand:
            tube(f"{name}_stand", BB + Vector((-0.06, 0.07, -0.02)), Vector((-0.2, 0.2, 0.0)), 0.009, steel, root, verts=6)
        if basket:
            self._basket(root)
        if tandem:
            self._tandem(root, paint, black, steel)
        self.theta = None

    def _basket(self, root):
        wick = mat_flat("bk_wicker", (0.5, 0.32, 0.13), rough=0.9)
        c = BASKET
        w, d, h = 0.74, 0.72, 0.46
        for nm, sz, lc in (("floor", (w, d, 0.03), (0, 0, 0.0)), ("front", (0.03, d, h), (w / 2, 0, h / 2)),
                           ("back", (0.03, d, h), (-w / 2, 0, h / 2)), ("l", (w, 0.03, h), (0, d / 2, h / 2)),
                           ("r", (w, 0.03, h), (0, -d / 2, h / 2))):
            box(f"{self.name}_bskt_{nm}", sz, c + Vector(lc), wick, bevel=0.01).parent = root
        steel = mat_flat("bk_steel", (0.62, 0.63, 0.65), metal=0.9, rough=0.3)
        bpy.ops.mesh.primitive_torus_add(major_radius=d / 2, minor_radius=0.018, major_segments=32, minor_segments=6,
                                         location=c + Vector((0, 0, h)), rotation=(0, math.pi / 2, 0))
        hd_ = bpy.context.object
        bm = bmesh.new(); bm.from_mesh(hd_.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(1, 0, 0),
                               clear_outer=True)
        bm.to_mesh(hd_.data); bm.free()
        hd_.data.materials.append(wick); hd_.parent = root
        tube(f"{self.name}_bskt_strut", FA, c + Vector((0, 0, 0.0)), 0.012, steel, root)
        tube(f"{self.name}_bskt_arm", HT_TOP + Vector((0.0, 0, 0.1)), c + Vector((-w / 2, 0, 0.3)), 0.012, steel, root)

    def _tandem(self, root, paint, black, steel):
        """Dale's work: a second saddle on a post welded to the back, struts to the rear axle, foot pegs, weld beads."""
        base = Vector((-0.64, 0, 0.5))
        tube(f"{self.name}_t_post", base, SADDLE2 + Vector((0, 0, -0.04)), 0.02, steel, root)
        for s in (1, -1):
            tube(f"{self.name}_t_strut{s}", RA + Vector((0, s * 0.06, 0)), base, 0.014, steel, root)
            tube(f"{self.name}_t_brace{s}", ST + Vector((0, s * 0.03, -0.05)), base + Vector((0, 0, 0.2)), 0.012, steel, root)
            cylinder(f"{self.name}_t_peg{s}", 0.014, 0.12, RA + Vector((0, s * 0.13, 0.02)), black, rot=(90, 0, 0), verts=8).parent = root
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1.0, location=(0, 0, 0))
        sd = bpy.context.object; sd.name = f"{self.name}_saddle2"; sd.scale = (0.14, 0.09, 0.035)
        sd.location = SADDLE2 + Vector((0, 0, -0.02)); sd.data.materials.append(black); bpy.ops.object.shade_smooth()
        sd.parent = root
        weld = mat_flat("bk_weld", (1.0, 0.55, 0.15), emit=(1.0, 0.45, 0.1), emit_strength=1.5, rough=0.4)
        for p in (base, base + Vector((0, 0, 0.2)), RA + Vector((0, 0.06, 0)), RA + Vector((0, -0.06, 0))):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.022, location=p)
            bpy.context.object.data.materials.append(weld); bpy.context.object.parent = root

    # ---------------------------------------------------------------- motion
    def _key_drivetrain(self, f, dist):
        wa = dist / R_W
        th = wa / GEAR
        for w in self.wheels:
            w.rotation_euler = (0, wa, 0); w.keyframe_insert("rotation_euler", frame=f)
        self.crank.rotation_euler = (0, th, 0); self.crank.keyframe_insert("rotation_euler", frame=f)
        for pe in self.pedals.values():
            pe.rotation_euler = (0, -th, 0); pe.keyframe_insert("rotation_euler", frame=f)
        return th

    def move(self, n, path, theta0=0.0):
        """path(f) -> (x, y, z, yaw_deg, pitch_deg). Keys the root every frame (linear) and spins wheels and crank
        with the distance travelled."""
        rt = self.root
        rt.rotation_mode = "XYZ"
        dist, prev, self.theta = theta0 * R_W * GEAR, None, []
        for f in range(1, n + 1):
            x, y, z, yaw, pitch = path(f)
            p = Vector((x, y, z))
            if prev is not None:
                fwdv = Euler((0, math.radians(pitch), math.radians(yaw))).to_matrix() @ Vector((1, 0, 0))
                dist += (p - prev).dot(fwdv)
            prev = p
            key_loc(rt, f, p, interp="LINEAR")
            key_rot(rt, f, (0, pitch, yaw), interp="LINEAR")
            self.theta.append(self._key_drivetrain(f, dist))

    def park(self, n, loc=(0, 0, 0), yaw=0.0, theta=0.6):
        rt = self.root
        rt.location = Vector(loc); rt.rotation_euler = (0, 0, math.radians(yaw))
        self.theta = [self._key_drivetrain(1, theta * R_W * GEAR)] * n

    def world(self, p, f=1):
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
        return self.root.matrix_world @ Vector(p)


def line_path(p0, p1, f0, f1, yaw=None, z=0.0, ease=False):
    """Straight ride from p0 (at f0) to p1 (at f1), parked before/after; yaw from the direction unless given."""
    p0, p1 = Vector((p0[0], p0[1], z)), Vector((p1[0], p1[1], z))
    yw = math.degrees(math.atan2(p1.y - p0.y, p1.x - p0.x)) if yaw is None else yaw

    def path(f):
        u = min(1.0, max(0.0, (f - f0) / max(1, f1 - f0)))
        if ease:
            u = u * u * (3 - 2 * u)
        q = p0.lerp(p1, u)
        return (q.x, q.y, q.z, yw, 0.0)
    return path


# ============================================================================ riders
RIDE_BASE = ("137_41", 4200)


def _amc_frame(skel, base, over):
    f = {k: list(v) for k, v in base.items()}
    f["root"] = f["root"][:3] + [0.0, 0.0, 0.0]
    for bone, vals in over.items():
        dofs = skel["bones"][bone]["dof"]
        cur = f.get(bone, [0.0] * len(dofs))
        for k, v in vals.items():
            cur[dofs.index(k)] = v
        f[bone] = cur
    return f


def _bake(ch, frames, name):
    clip, fr = RIDE_BASE
    asf = f"{lib.CMU}/{clip.split('_')[0]}.asf"
    skel = mocap.parse_asf(asf)
    base = mocap.parse_amc(f"{lib.CMU}/{clip}.amc")[fr]
    p = os.path.join(tempfile.gettempdir(), name + ".amc")
    with open(p, "w") as fh:
        fh.write(":FULLY-SPECIFIED\n:DEGREES\n")
        for i, over in enumerate(frames):
            fh.write(f"{i + 1}\n")
            f = _amc_frame(skel, base, over)
            for b in skel["order"]:
                if b in f:
                    fh.write(b + " " + " ".join(f"{v:.4f}" for v in f[b]) + "\n")
    act = mocap.retarget(ch.rig, asf, p, name, step=1, in_place=True, face=False)
    ch.rig.animation_data_create()
    ch.rig.animation_data.action = act
    return act


def _leg_ik(hip, ankle, l1, l2):
    """Two-bone solve in the side plane (x forward, z up): thigh angle from straight down (+ forward) and knee bend."""
    v = ankle - hip
    d = min(max(v.length, abs(l1 - l2) + 1e-3), 0.995 * (l1 + l2))
    phi = math.atan2(v.x, -v.z)
    a1 = math.acos(max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    kb = math.pi - math.acos(max(-1.0, min(1.0, (l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2))))
    return phi + a1, kb


def mount(ch, bike, n, seat="front", lean=18.0, hands="grips", feet="pedals"):
    """Seat a character on the bike (facing +X in bike space) and parent it to the bike root. feet="pedals": the
    legs follow the crank every frame; "pegs": passenger legs on the foot pegs; "fold": knees up (basket)."""
    sad = SADDLE if seat == "front" else SADDLE2
    ch.rig.parent = bike.root
    ch.rig.location = (sad.x - 0.03, 0.0, 0.0)
    ch.rig.rotation_euler = (0, 0, math.radians(90))
    neck = {"lowerneck": {"rx": 18 - lean * 0.5}, "upperneck": {"rx": 16 - lean * 0.45}}
    back = {"lowerback": {"rx": lean * 0.6}, "upperback": {"rx": lean * 0.4}}
    pose(ch, dict(ep2.SIT, **neck, **back))
    settle(ch, "Hips", bike.root.matrix_world.translation.z + sad.z + 0.1)
    bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
    inv = bike.root.matrix_world.inverted()
    hipL = inv @ ch.world("LeftUpLeg"); hipR = inv @ ch.world("RightUpLeg")
    l1 = ch.rig.data.bones["LeftUpLeg"].length * ch.rig.scale.z
    l2 = ch.rig.data.bones["LeftLeg"].length * ch.rig.scale.z
    frames = []
    th = bike.theta or [0.6] * n
    for f in range(n):
        over = dict(neck, **back)
        for side, hip in (("Left", hipL), ("Right", hipR)):
            s = side[0].lower()
            if feet == "pedals":
                p = pedal_pos(th[min(f, len(th) - 1)], side)
                ankle = Vector((p.x - 0.07, 0, p.z + 0.075))
            elif feet == "pegs":
                ankle = Vector((RA.x + 0.05, 0, RA.z + 0.02))
            else:                                                     # fold: knees up, feet in front of the hips
                ankle = Vector((hip.x + 0.3, 0, hip.z - 0.12))
            a, k = _leg_ik(Vector((hip.x, 0, hip.z)), ankle, l1, l2)
            over[f"{s}femur"] = {"rx": -math.degrees(a)}
            over[f"{s}tibia"] = {"rx": math.degrees(k)}
        frames.append(over)
    _bake(ch, frames, f"{ch.name}_{bike.name}_ride")
    settle(ch, "Hips", bike.root.matrix_world.translation.z + sad.z + 0.1)
    if hands == "grips":
        for side, g in GRIPS.items():
            t = empty(f"grip_{ch.name}_{side}", g); t.parent = bike.root
            hand_ik(ch, side, t)
    return ch


# ============================================================================ props
def helmet(ch, color=(0.95, 0.72, 0.05), name="helmet"):
    m = mat_flat(f"{name}_m", color, rough=0.35)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.125, location=(0, 0, 0))
    h = bpy.context.object; h.name = name
    bm = bmesh.new(); bm.from_mesh(h.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, -0.01, 0), plane_no=(0, 1, 0),
                           clear_inner=True)
    bm.to_mesh(h.data); bm.free()
    h.scale = (0.98, 1.0, 1.12); h.data.materials.append(m); bpy.ops.object.shade_smooth()
    dark = mat_flat(f"{name}_vent", (0.04, 0.04, 0.05), rough=0.6)
    for k, x in enumerate((-0.045, 0.0, 0.045)):
        v = box(f"{name}_vent{k}", (0.016, 0.02, 0.17), (x, 0.125, 0.0), dark); v.parent = h
    on_bone(ch, h, "Head", (0.0, 0.085, -0.005), rot=(0, 0, 0))
    return h


def padlock(name="padlock"):
    root = empty(name)
    brass = mat_flat("lock_brass", (0.8, 0.6, 0.2), metal=1.0, rough=0.25)
    steel = mat_flat("lock_steel", (0.7, 0.71, 0.73), metal=1.0, rough=0.2)
    box(f"{name}_body", (0.075, 0.035, 0.065), (0, 0, 0), brass, bevel=0.008).parent = root
    sh = empty(f"{name}_shackle", (0.025, 0, 0.032)); sh.parent = root; sh.rotation_mode = "XYZ"
    bpy.ops.mesh.primitive_torus_add(major_radius=0.025, minor_radius=0.006, major_segments=20, minor_segments=6,
                                     location=(-0.025, 0, 0.0), rotation=(math.pi / 2, 0, 0))
    t = bpy.context.object
    bm = bmesh.new(); bm.from_mesh(t.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, 1),
                           clear_inner=True)
    bm.to_mesh(t.data); bm.free()
    t.data.materials.append(steel); t.parent = sh
    return root, sh


def chain(name, pts, link=0.045, sag=0.0):
    """Chain links along a polyline (list of points), alternating orientation; optional sag on each span."""
    steel = mat_flat("chain_steel", (0.55, 0.56, 0.58), metal=1.0, rough=0.3)
    root = empty(name)
    k = 0
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b)
        L = (b - a).length
        cnt = max(1, int(L / link))
        for i in range(cnt):
            u = (i + 0.5) / cnt
            p = a.lerp(b, u) + Vector((0, 0, -sag * 4 * u * (1 - u)))
            d = (b - a).normalized()
            bpy.ops.mesh.primitive_torus_add(major_radius=link * 0.42, minor_radius=link * 0.12, major_segments=12,
                                             minor_segments=5, location=p)
            o = bpy.context.object; o.name = f"{name}_{k}"; o.data.materials.append(steel); o.parent = root
            o.rotation_mode = "QUATERNION"
            q = Vector((1, 0, 0)).rotation_difference(d)
            o.rotation_quaternion = q @ Euler((math.radians(90) if k % 2 else 0.0, 0, 0)).to_quaternion() @ \
                Euler((math.radians(90), 0, 0)).to_quaternion()
            k += 1
    return root


def ski_mask(ch, name="skimask"):
    """Black balaclava in two parts (above / below the eye band) on the head bone; returns (cap, chin)."""
    knit = mat_flat("knit", (0.025, 0.025, 0.03), rough=0.95)
    bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
    M = ch.rig.matrix_world @ ch.rig.pose.bones["Head"].matrix
    eye = M.inverted() @ ep6.eye_point(ch)
    c = Vector((0.0, eye.y + 0.01, eye.z - 0.075))                         # head centre (bone space)
    parts = []
    for nm, keep_above, cut in (("cap", True, eye.y + 0.022 - c.y), ("chin", False, eye.y - 0.025 - c.y)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=0.112, location=(0, 0, 0))
        o = bpy.context.object; o.name = f"{name}_{nm}"
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, cut, 0),
                               plane_no=(0, 1, 0), clear_inner=keep_above, clear_outer=not keep_above)
        bm.to_mesh(o.data); bm.free()
        o.scale = (1.0, 1.18, 1.08); o.data.materials.append(knit); bpy.ops.object.shade_smooth()
        on_bone(ch, o, "Head", tuple(c), rot=(0, 0, 0))
        parts.append(o)
    return parts


def flashlight(name="flashlight"):
    root = empty(name)
    m = mat_flat("flash_body", (0.08, 0.08, 0.09), metal=0.5, rough=0.35)
    cylinder(f"{name}_body", 0.02, 0.18, (0, 0.0, 0), m, rot=(90, 0, 0), verts=12).parent = root
    cylinder(f"{name}_head", 0.03, 0.05, (0, -0.1, 0), m, rot=(90, 0, 0), verts=12).parent = root
    lens = mat_flat("flash_lens", (1, 1, 0.9), emit=(1, 0.95, 0.8), emit_strength=4)
    cylinder(f"{name}_lens", 0.027, 0.004, (0, -0.126, 0), lens, rot=(90, 0, 0), verts=12).parent = root
    return root


# ============================================================================ sets
GX0, GX1, GY0, GY1, GH = 3.75, 6.85, 3.6, 8.3, 2.6          # garage interior, right of your house
GDOOR = (4.05, 6.55, 2.2)                                    # door opening x0, x1, height
GC = Vector(((GX0 + GX1) / 2, (GY0 + GY1) / 2, 0))


def garage(door=None, night=False, bulb=True, clock=False):
    """Your garage beside the house on episode 19's street (the driveway leads to it): grey siding, a flat roof, a
    tilt-up door (door: None = closed, "open", or (f0, f1) opening), concrete floor, workbench, pegboard with tools,
    shelves, a hanging bulb. Returns the door hinge."""
    side = ep19.mat_repeat("garage_siding", f"{D19}/siding_grey.png", rough=0.75)
    inner = mat_tex("garage_inner", "painted_plaster_wall", scale=1.0, tint=(0.78, 0.78, 0.75))
    T = 0.12
    for nm, sz, lc in (("L", (T, GY1 - GY0 + 2 * T, GH), (GX0 - T / 2, GC.y, GH / 2)),
                       ("R", (T, GY1 - GY0 + 2 * T, GH), (GX1 + T / 2, GC.y, GH / 2)),
                       ("B", (GX1 - GX0, T, GH), (GC.x, GY1 + T / 2, GH / 2)),
                       ("FL", (GDOOR[0] - GX0 + T, T, GH), ((GX0 - T + GDOOR[0]) / 2, GY0 - T / 2, GH / 2)),
                       ("FR", (GX1 + T - GDOOR[1], T, GH), ((GDOOR[1] + GX1 + T) / 2, GY0 - T / 2, GH / 2)),
                       ("FT", (GDOOR[1] - GDOOR[0], T, GH - GDOOR[2]), (GC.x, GY0 - T / 2, (GH + GDOOR[2]) / 2))):
        box(f"gar_{nm}", sz, lc, side, uv_scale=0.5)
    for nm, sz, lc, rot in (("iL", (GY1 - GY0, GH), (GX0 + 0.002, GC.y, GH / 2), (90, 0, 90)),
                            ("iR", (GY1 - GY0, GH), (GX1 - 0.002, GC.y, GH / 2), (90, 0, -90)),
                            ("iB", (GX1 - GX0, GH), (GC.x, GY1 - 0.002, GH / 2), (90, 0, 0))):
        plane(f"gar_{nm}", sz, lc, inner, rot=rot, uv_scale=0.5)
    box("gar_roof", (GX1 - GX0 + 0.5, GY1 - GY0 + 0.6, 0.16), (GC.x, GC.y, GH + 0.08), mat_flat("gar_roofm", (0.18, 0.18, 0.2), rough=0.8))
    plane("gar_ceil", (GX1 - GX0, GY1 - GY0), (GC.x, GC.y, GH - 0.002), inner, rot=(180, 0, 0))
    plane("gar_floor", (GX1 - GX0, GY1 - GY0 + 0.2), (GC.x, GC.y - 0.1, 0.016),
          mat_tex("gar_floorm", "concrete_floor_02", scale=1.0, tint=(0.62, 0.62, 0.62)), uv_scale=0.6)
    # tilt-up door
    hinge = empty("gar_hinge", (GC.x, GY0 - 0.07, GDOOR[2])); hinge.rotation_mode = "XYZ"
    dm = mat_flat("gar_door", (0.88, 0.88, 0.86), rough=0.5)
    pnl = box("gar_door", (GDOOR[1] - GDOOR[0] - 0.02, 0.05, GDOOR[2] - 0.02), (0, 0, -GDOOR[2] / 2), dm, bevel=0.01)
    pnl.parent = hinge
    for k in range(1, 4):
        box(f"gar_groove{k}", (GDOOR[1] - GDOOR[0] - 0.1, 0.055, 0.02), (0, 0, -GDOOR[2] * k / 4), mat_flat("gar_groovem", (0.6, 0.6, 0.6))).parent = hinge
    box("gar_handle", (0.22, 0.07, 0.03), (0, -0.03, -GDOOR[2] + 0.18), mat_flat("gar_handlem", (0.15, 0.15, 0.16), metal=0.6)).parent = hinge
    if door == "open":
        hinge.rotation_euler = (math.radians(90), 0, 0)
    elif isinstance(door, tuple):
        f0, f1 = door
        for f, a in ((1, 0), (f0, 0), (f1, 90)):
            hinge.rotation_euler = (math.radians(a), 0, 0); hinge.keyframe_insert("rotation_euler", frame=f)
    # workshop bits
    wood = mat_flat("gar_wood", (0.42, 0.27, 0.13), rough=0.6)
    box("gar_bench", (1.8, 0.6, 0.06), (GC.x + 0.2, GY1 - 0.32, 0.9), wood)
    for dx in (-0.82, 0.82):
        box(f"gar_benchleg{dx}", (0.06, 0.5, 0.88), (GC.x + 0.2 + dx, GY1 - 0.32, 0.44), wood)
    box("gar_peg", (1.7, 0.02, 0.9), (GC.x + 0.2, GY1 - 0.012, 1.55), mat_flat("gar_pegm", (0.55, 0.42, 0.26), rough=0.8))
    tool = mat_flat("gar_tool", (0.12, 0.12, 0.13), metal=0.6, rough=0.4)
    red = mat_flat("gar_toolred", (0.7, 0.08, 0.06), rough=0.5)
    for k, (dx, sz, m) in enumerate(((-0.6, (0.04, 0.02, 0.32), red), (-0.35, (0.03, 0.02, 0.26), tool),
                                     (-0.1, (0.18, 0.02, 0.05), tool), (0.2, (0.05, 0.02, 0.3), red),
                                     (0.5, (0.22, 0.02, 0.12), tool), (0.75, (0.03, 0.02, 0.22), tool))):
        box(f"gar_toolshape{k}", sz, (GC.x + 0.2 + dx, GY1 - 0.03, 1.6), m)
    for k, z in enumerate((0.6, 1.2, 1.8)):
        box(f"gar_shelf{k}", (0.4, 1.6, 0.03), (GX0 + 0.22, GY0 + 1.6, z), wood)
    r = random.Random(22)
    for k in range(9):
        z = (0.6, 1.2, 1.8)[k % 3] + 0.015
        if k % 2:
            cylinder(f"gar_can{k}", 0.08, 0.2, (GX0 + 0.22, GY0 + 1.0 + r.uniform(0, 1.2), z + 0.1),
                     mat_flat(f"gar_canm{k % 3}", [(0.75, 0.75, 0.78), (0.2, 0.35, 0.7), (0.8, 0.6, 0.1)][k % 3], metal=0.5), verts=14)
        else:
            box(f"gar_box{k}", (0.32, 0.36, 0.26), (GX0 + 0.22, GY0 + 1.0 + r.uniform(0, 1.2), z + 0.13),
                mat_flat("gar_cardboard", (0.55, 0.4, 0.22), rough=0.9))
    # hanging bulb
    cylinder("gar_cord", 0.004, 0.35, (GC.x, GC.y, GH - 0.175), mat_flat("gar_cordm", (0.02, 0.02, 0.02)), verts=6)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(GC.x, GC.y, GH - 0.39))
    bl = bpy.context.object
    if bulb and not night:
        bl.data.materials.append(mat_flat("gar_bulbon", (1, 0.95, 0.8), emit=(1.0, 0.9, 0.7), emit_strength=6))
        point("gar_bulblight", (GC.x, GC.y, GH - 0.45), energy=90, color=WARM, radius=0.1, shadow=True)
        area("gar_fill", (GC.x, GY0 + 0.6, GH - 0.15), (GC.x, GY0 + 1.6, 0.8), energy=120, size=1.5, color=(1.0, 0.95, 0.9))
    else:
        bl.data.materials.append(mat_flat("gar_bulboff", (0.6, 0.6, 0.55), rough=0.2))
    if clock:
        decal("gar_clock", f"{D22}/clock_3am.png", 0.42, (GX1 - 0.006, GY0 + 1.4, 1.7), rot=(90, 0, -90), emit=2.5)
        point("gar_clockglow", (GX1 - 0.3, GY0 + 1.4, 1.7), energy=4, color=(1.0, 0.2, 0.15), radius=0.05)
    # the street tree that stood where the garage is
    for o in bpy.data.objects:
        if o.instance_type == "COLLECTION" and (o.location.xy - Vector((6.2, 7.5))).length < 0.3:
            o.hide_render = True; o.hide_viewport = True
    return hinge


def street(night=False):
    ep19.suburb(night=night)



def attic():
    """Your attic: plank floor, a pitched roof with rafters, a round window in the gable, boxes and an old trunk."""
    world_color((0.05, 0.04, 0.03), 0.3)
    planks = mat_tex("att_planks", "wood_floor", scale=1.0, tint=(0.62, 0.48, 0.36))
    plane("att_floor", (6.2, 7.2), (0, 0, 0), planks, uv_scale=0.6)
    roofw = mat_tex("att_roof", "wood_floor", scale=1.0, tint=(0.45, 0.33, 0.24))
    ang = math.degrees(math.atan2(2.2, 3.0))
    for s_ in (1, -1):
        plane(f"att_roof{s_}", (3.75, 7.2), (s_ * 1.5, 0, 1.4), roofw, rot=(0, s_ * ang, 0), uv_scale=0.6)
        for k in range(9):
            y = -3.2 + k * 0.8
            b = box(f"att_rafter{s_}{k}", (3.72, 0.08, 0.12), (s_ * 1.5, y, 1.37), mat_flat("att_beam", (0.28, 0.18, 0.1), rough=0.8))
            b.rotation_euler = (0, math.radians(s_ * ang), 0)
    box("att_ridge", (0.12, 7.2, 0.14), (0, 0, 2.47), mat_flat("att_beam", (0.28, 0.18, 0.1), rough=0.8))
    box("att_gable", (6.2, 0.15, 2.7), (0, 3.6, 1.35), mat_tex("att_gablem", "wood_floor", scale=1.0, tint=(0.5, 0.38, 0.28)), uv_scale=0.6)
    box("att_gable2", (6.2, 0.15, 2.7), (0, -3.6, 1.35), mat_tex("att_gablem2", "wood_floor", scale=1.0, tint=(0.5, 0.38, 0.28)), uv_scale=0.6)
    sky = mat_flat("att_window", (1, 0.95, 0.85), emit=(1.0, 0.9, 0.7), emit_strength=4.0)
    cylinder("att_win", 0.38, 0.02, (0, 3.52, 1.5), sky, rot=(90, 0, 0), verts=28)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.4, minor_radius=0.04, location=(0, 3.51, 1.5), rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(mat_flat("att_beam", (0.28, 0.18, 0.1)))
    area("att_sun", (0, 3.3, 1.6), (0.6, 0.0, 0.3), energy=260, size=0.8, color=(1.0, 0.85, 0.6), shadow=True)
    area("att_fill", (0.5, -2.5, 2.0), (0.5, 1.0, 0.6), energy=110, size=2.0, color=(0.9, 0.85, 0.8))
    plane("att_hatch", (0.8, 0.8), (-1.3, -2.2, 0.004), mat_flat("att_hatchm", (0.02, 0.02, 0.02)))
    card = mat_flat("att_card", (0.55, 0.4, 0.22), rough=0.9)
    r = random.Random(7)
    for k, (x, y, z, sz) in enumerate(((-1.6, 1.8, 0.2, 0.4), (-1.1, 2.3, 0.18, 0.36), (-1.6, 1.8, 0.6, 0.34),
                                        (1.9, -1.0, 0.2, 0.4), (2.2, -0.4, 0.17, 0.34), (-2.0, -0.6, 0.22, 0.44))):
        box(f"att_box{k}", (sz, sz * 0.9, sz), (x, y, z), card, rot=(0, 0, r.uniform(-15, 15)))
    box("att_trunk", (0.9, 0.5, 0.5), (-1.9, 0.6, 0.25), mat_flat("att_trunkm", (0.25, 0.12, 0.06), rough=0.5), bevel=0.03)


STEP_RISE, STEP_RUN, NSTEPS = 0.18, 0.27, 12
STAIR_TOP = (NSTEPS * STEP_RUN, NSTEPS * STEP_RISE)          # (y, z) of the top edge


def stairs():
    """A staircase in your hallway climbing toward +Y, walls either side, a banister, a lamp at the top."""
    world_color((0.08, 0.07, 0.06), 0.3)
    wood = mat_tex("st_wood", "wood_floor", scale=1.0, tint=(0.7, 0.52, 0.38))
    plane("st_floor", (3, 6), (0, -3.0, 0), wood, uv_scale=0.6)
    for k in range(NSTEPS):
        h = STEP_RISE * (k + 1)
        box(f"st_step{k}", (1.5, STEP_RUN, h), (0, STEP_RUN * (k + 0.5), h / 2), wood, uv_scale=0.5)
    box("st_landing", (1.5, 2.8, STAIR_TOP[1]), (0, STAIR_TOP[0] + 1.4, STAIR_TOP[1] / 2), wood, uv_scale=0.5)
    wall = mat_tex("st_wall", "painted_plaster_wall", scale=1.0, tint=(0.95, 0.85, 0.7))
    for s_ in (-1, 1):
        box(f"st_wall{s_}", (0.15, 12.0, 5.0), (s_ * 0.83, 0.5, 2.5), wall, uv_scale=0.5)
    box("st_endwall", (1.8, 0.15, 3.0), (0, 6.4, STAIR_TOP[1] + 1.5), wall, uv_scale=0.5)
    plane("st_ceil", (1.8, 12), (0, 0.5, 4.6), mat_flat("st_ceilm", (0.85, 0.8, 0.72)), rot=(180, 0, 0))
    rail = mat_flat("st_rail", (0.3, 0.17, 0.08), rough=0.4)
    for k in range(0, NSTEPS + 1, 2):
        y = STEP_RUN * k + 0.13; z = STEP_RISE * k
        cylinder(f"st_post{k}", 0.02, 0.85, (0.62, y, z + 0.42), rail, verts=8)
    tube("st_handrail", (0.62, 0.13, 0.9), (0.62, STAIR_TOP[0] + 0.13, STAIR_TOP[1] + 0.9), 0.03, rail, None)
    area("st_top", (0, STAIR_TOP[0] + 1.2, 4.3), (0, STAIR_TOP[0] - 0.5, 1.5), energy=260, size=1.2, color=WARM, shadow=True)
    area("st_fill", (0, -2.8, 2.6), (0, 1.5, 1.2), energy=120, size=1.5, color=(1.0, 0.92, 0.85))


def stair_z(y):
    """Height of the stair nosing line (where a bike's tyres touch) at y."""
    return max(0.0, min(STAIR_TOP[1], y * STEP_RISE / STEP_RUN))


TABLE = Vector((0.0, 0.25, 0.75))


def kitchen():
    """Your kitchen in the morning: tiled floor, cabinets and counter along the back wall, fridge, a sunny window,
    a round table laid with your breakfast (cereal bowl, toast, juice)."""
    world_color((0.5, 0.48, 0.45), 0.4)
    plane("kit_floor", (7, 6), (0, 0, 0), mat_tex("kit_floorm", "floor_tiles_02", scale=1.0, tint=(0.95, 0.92, 0.88)), uv_scale=0.6)
    wall = mat_tex("kit_wall", "painted_plaster_wall", scale=1.0, tint=(1.0, 0.92, 0.72))
    box("kit_back", (7, 0.2, 3), (0, 2.3, 1.5), wall, uv_scale=0.5)
    box("kit_left", (0.2, 6, 3), (-3.3, 0, 1.5), wall, uv_scale=0.5)
    box("kit_right", (0.2, 6, 3), (3.3, 0, 1.5), wall, uv_scale=0.5)
    plane("kit_ceil", (7, 6), (0, 0, 2.9), mat_flat("kit_ceilm", (0.95, 0.93, 0.9)), rot=(180, 0, 0))
    cab = mat_flat("kit_cab", (0.86, 0.86, 0.83), rough=0.45)
    top = mat_flat("kit_top", (0.15, 0.15, 0.17), rough=0.3)
    box("kit_base", (4.6, 0.62, 0.9), (-0.6, 1.88, 0.45), cab, bevel=0.01)
    box("kit_counter", (4.66, 0.66, 0.04), (-0.6, 1.86, 0.92), top)
    box("kit_upper", (4.6, 0.35, 0.7), (-0.6, 2.02, 1.95), cab, bevel=0.01)
    box("kit_fridge", (0.85, 0.72, 1.95), (2.55, 1.84, 0.975), mat_flat("kit_fridgem", (0.82, 0.83, 0.85), metal=0.5, rough=0.25), bevel=0.02)
    box("kit_stove", (0.7, 0.6, 0.03), (0.4, 1.86, 0.955), mat_flat("kit_stovem", (0.05, 0.05, 0.06), rough=0.3))
    sky = mat_flat("kit_sky", (1, 1, 1), emit=(1.0, 0.95, 0.85), emit_strength=3.0)
    plane("kit_window", (1.3, 0.75), (-1.2, 2.19, 1.4), sky, rot=(90, 0, 0))
    for nm, sz, lc in (("t", (1.4, 0.06, 0.06), (-1.2, 2.17, 1.79)), ("b", (1.4, 0.06, 0.06), (-1.2, 2.17, 1.01)),
                       ("l", (0.06, 0.06, 0.82), (-1.9, 2.17, 1.4)), ("r", (0.06, 0.06, 0.82), (-0.5, 2.17, 1.4))):
        box(f"kit_wf{nm}", sz, lc, cab)
    area("kit_sun", (-1.2, 1.8, 1.6), (0.0, -0.5, 0.6), energy=260, size=1.2, color=(1.0, 0.9, 0.75), shadow=True)
    area("kit_fill", (0.5, -2.6, 2.4), (0, 0.8, 0.9), energy=200, size=2.5, color=(1.0, 0.97, 0.92))
    wood = mat_flat("kit_table", (0.45, 0.28, 0.14), rough=0.4)
    cylinder("kit_tabletop", 0.5, 0.04, (TABLE.x, TABLE.y, TABLE.z - 0.02), wood, verts=36)
    cylinder("kit_tableleg", 0.05, TABLE.z - 0.04, (TABLE.x, TABLE.y, (TABLE.z - 0.04) / 2), wood, verts=12)
    cylinder("kit_tablebase", 0.3, 0.03, (TABLE.x, TABLE.y, 0.015), wood, verts=24)


def breakfast(name="bf"):
    """Cereal bowl (with milk and cereal), toast on a plate, orange juice - on the table. Returns the bowl root."""
    white = mat_flat("bf_white", (0.96, 0.96, 0.97), rough=0.2)
    bowl = empty(f"{name}_bowl", (TABLE.x - 0.02, TABLE.y - 0.25, TABLE.z))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.08, location=(0, 0, 0))
    b = bpy.context.object; b.name = f"{name}_bowlmesh"
    bm = bmesh.new(); bm.from_mesh(b.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_outer=True)
    bm.to_mesh(b.data); bm.free()
    b.location = (0, 0, 0.075); b.data.materials.append(white); bpy.ops.object.shade_smooth(); b.parent = bowl
    cylinder(f"{name}_milk", 0.07, 0.004, (0, 0, 0.06), mat_flat("bf_milk", (0.98, 0.98, 0.95), rough=0.15), verts=20).parent = bowl
    cer = mat_flat("bf_cereal", (0.85, 0.55, 0.15), rough=0.7)
    flakes = []
    r = random.Random(3)
    for k in range(10):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.012, location=(r.uniform(-0.045, 0.045), r.uniform(-0.045, 0.045), 0.066))
        fl = bpy.context.object; fl.data.materials.append(cer); fl.parent = bowl; flakes.append(fl)
    plate = mat_flat("bf_plate", (0.95, 0.95, 0.96), rough=0.2)
    cylinder(f"{name}_plate", 0.11, 0.012, (TABLE.x + 0.24, TABLE.y - 0.12, TABLE.z + 0.006), plate, verts=24)
    box(f"{name}_toast", (0.1, 0.1, 0.018), (TABLE.x + 0.24, TABLE.y - 0.12, TABLE.z + 0.022), mat_flat("bf_toast", (0.6, 0.35, 0.12), rough=0.8), bevel=0.01)
    cylinder(f"{name}_juice", 0.035, 0.12, (TABLE.x - 0.25, TABLE.y - 0.1, TABLE.z + 0.06),
             mat_flat("bf_juice", (1.0, 0.55, 0.05), rough=0.1, alpha=0.85), verts=16)
    return bowl, flakes


def bike_shop():
    """A bike shop: wooden floor, BIKE SHOP sign, a sunny shop window, display bikes, a counter with the till and a
    white podium under a spotlight for the newest bike."""
    world_color((0.5, 0.5, 0.52), 0.4)
    plane("bs_floor", (10, 8), (0, 0.5, 0), mat_tex("bs_floorm", "wood_floor", scale=1.0, tint=(0.85, 0.7, 0.55)), uv_scale=0.6)
    wall = mat_tex("bs_wall", "painted_plaster_wall", scale=1.0, tint=(0.92, 0.94, 0.96))
    box("bs_back", (10, 0.2, 3.4), (0, 3.6, 1.7), wall, uv_scale=0.5)
    box("bs_left", (0.2, 8, 3.4), (-4.2, 0.5, 1.7), wall, uv_scale=0.5)
    box("bs_right", (0.2, 8, 3.4), (4.2, 0.5, 1.7), wall, uv_scale=0.5)
    plane("bs_ceil", (10, 8), (0, 0.5, 3.3), mat_flat("bs_ceilm", (0.95, 0.95, 0.95)), rot=(180, 0, 0))
    decal("bs_sign", f"{D22}/bike_shop.png", 2.4, (0, 3.49, 2.45), rot=(90, 0, 0), emit=0.3)
    sky = mat_flat("bs_sky", (1, 1, 1), emit=(1.0, 0.97, 0.9), emit_strength=3.0)
    plane("bs_window", (3.2, 1.8), (-4.09, 0.6, 1.45), sky, rot=(90, 0, 90))
    pod = mat_flat("bs_podium", (0.96, 0.96, 0.97), rough=0.25)
    cylinder("bs_podium", 1.0, 0.18, (0, 1.0, 0.09), pod, verts=48)
    box("bs_counter", (1.7, 0.65, 1.0), (-2.7, 2.5, 0.5), mat_flat("bs_counterm", (0.35, 0.22, 0.12), rough=0.5), bevel=0.02)
    model("CashRegister_01", (-2.8, 2.5, 1.0), rot_z=180)
    area("bs_ceil1", (0, 0.0, 3.2), (0, 0.5, 0), energy=500, size=3.0, color=(1.0, 0.98, 0.95))
    area("bs_win", (-3.8, 0.6, 1.6), (0, 0.6, 0.8), energy=300, size=2.0, color=(1.0, 0.95, 0.85), shadow=True)
    ep9.spot("bs_spot", (0.4, 0.2, 3.2), (0, 1.0, 0.4), energy=900, angle=40, blend=0.5, color=(1.0, 0.96, 0.9))
    for k, (x, y, c) in enumerate(((2.6, -0.3, (0.9, 0.7, 0.05)), (2.9, 1.0, (0.1, 0.3, 0.8)), (3.0, 2.3, (0.1, 0.55, 0.2)))):
        Bike(f"display{k}", color=c, bell=False).park(1, (x, y, 0), yaw=200)


def chained_tree_loc():
    for o in bpy.data.objects:
        if o.instance_type == "COLLECTION" and (o.location.xy - Vector((-4.9, 1.2))).length < 0.3:
            return o
    return None


def sit_in_basket(ch, bike):
    """Larry crammed into the big basket, facing forward, knees up."""
    ch.rig.parent = bike.root
    ch.rig.location = (BASKET.x - 0.16, 0.0, 0.0)
    ch.rig.rotation_euler = (0, 0, math.radians(90))
    pose(ch, {"lfemur": {"rx": -105, "rz": 14}, "rfemur": {"rx": -105, "rz": -14}, "ltibia": {"rx": 125},
              "rtibia": {"rx": 125}, "lowerneck": {"rx": 18}, "upperneck": {"rx": 16}})
    settle(ch, "Hips", bike.root.matrix_world.translation.z + BASKET.z + 0.13)
    return ch


def ride_cam_follow(cam, bike, local_cam, local_tgt):
    cam.cam.parent = bike.root; cam.tgt.parent = bike.root
    cam.cam.location = local_cam; cam.tgt.location = local_tgt


# ============================================================================ SHOTS: your bike, Dale on it
@shot
def sh01():
    """All you want is to ride your F***ING BIKE. - on the driveway, your garage behind you: so done with this."""
    n = frames_of("sh01")
    closeup()
    street()
    garage()
    you = you_char((5.3, 1.7, 0), rot_z=0)
    idle(you, n)
    face(you, 1, ANNOYED); blink(you, [30])
    cam = Cam(lens=30, loc=(5.75, -1.3, 1.55), target=(5.3, 1.7, 1.45))
    cam.key(1, loc=(5.75, -1.3, 1.55)); cam.key(n, loc=(5.7, -0.95, 1.53))
    face_light(cam, energy=14, size=1.2)
    return n


def dale_on_bike_in_garage(n, helmet_on=True, bell_hand=False):
    bike = Bike("bike")
    bike.park(n, (GC.x, 5.7, 0), yaw=-90)                                  # facing the door (-Y)
    dale = dale_char()
    mount(dale, bike, n, lean=10.0)
    if helmet_on:
        helmet(dale)
    if bell_hand:
        b = bike.world(BELL)
        t = empty("bell_thumb")
        for i, f in enumerate(range(1, n + 1, 3)):
            key_loc(t, f, b + Vector((0, 0.06, 0.02 + (0.025 if i % 2 else 0.0))))
        reik(dale, "Right", t)
    return bike, dale


@shot
def sh02():
    """But every time you open the garage, - you heave the garage door up..."""
    n = frames_of("sh02")
    closeup()
    street()
    hinge = garage(door=(8, 30))
    bike, dale = dale_on_bike_in_garage(n)
    face(dale, 1, CREEPY)
    you = you_char((GC.x, GY0 - 0.62, 0), rot_z=180)
    idle(you, n)
    handle_local = Vector((0, -0.06, -GDOOR[2] + 0.18))
    for side, dx in (("Left", -0.12), ("Right", 0.12)):                    # facing +Y: left is -X
        t = empty(f"door_{side}")
        for f in range(1, n + 1, 2):
            bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
            p = hinge.matrix_world @ (handle_local + Vector((dx, 0, 0)))
            p.z = min(p.z, 1.95); p.y = min(p.y, GY0 - 0.05)
            key_loc(t, f, p)
        hand_ik(you, side, t)
    face(you, 1, DETERMINED)
    cam = Cam(lens=28, loc=(6.2, 0.4, 1.5), target=(GC.x, GY0 + 1.0, 1.3))
    cam.key(1, loc=(6.2, 0.4, 1.5)); cam.key(n, loc=(6.1, 0.7, 1.48))
    face_light(cam, energy=12, size=1.2)
    return n


@shot
def sh03():
    """DALE'S on it, - there he is, sitting on your bike in your garage, wearing your helmet. Grinning."""
    n = frames_of("sh03")
    closeup()
    street()
    garage(door="open")
    bike, dale = dale_on_bike_in_garage(n)
    face(dale, 1, CREEPY); blink(dale, [16])
    cam = Cam(lens=32, loc=(5.45, 2.75, 1.5), target=(GC.x, 5.6, 1.25))
    cam.key(1, loc=(5.45, 2.75, 1.5)); cam.key(n, loc=(5.43, 3.05, 1.48))
    face_light(cam, energy=12, size=1.2)
    return n


@shot
def sh04():
    """ringing your bell, - ding ding ding: his thumb on your bell."""
    n = frames_of("sh04")
    closeup()
    street()
    garage(door="open")
    bike, dale = dale_on_bike_in_garage(n, bell_hand=True)
    face(dale, 1, CREEPY_ENJOY)
    cam = Cam(lens=30, loc=(4.85, 4.3, 1.7), target=(5.25, 5.5, 1.4))
    cam.key(1, loc=(4.85, 4.3, 1.7)); cam.key(n, loc=(4.9, 4.45, 1.68))
    face_light(cam, energy=10, size=1.0)
    return n


@shot
def sh05():
    """wearing your helmet. - close: Dale in your yellow helmet. A wink."""
    n = frames_of("sh05")
    closeup()
    street()
    garage(door="open")
    bike, dale = dale_on_bike_in_garage(n)
    face(dale, 1, GRIN); face(dale, 14, WINK); face(dale, 24, GRIN)
    hd = head(dale)
    c0 = front_cam(hd, 0, 0.95, side=0.12, dz=0.05); c1 = front_cam(hd, 0, 0.8, side=0.1, dz=0.04)
    cam = Cam(lens=34, loc=tuple(c0), target=tuple(hd + Vector((0, 0, 0.0))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=10, size=1.0)
    return n


# ============================================================================ SHOTS: the lock
LOCK_LOCAL = Vector((0.06, 0.0, 0.8))


def locked_bike(n, loc=(GC.x, 5.9, 0)):
    bike = Bike("bike")
    bike.park(n, loc, yaw=0)
    pts = [LOCK_LOCAL + Vector((0, 0.035, -0.05)), Vector((0.42, 0.04, 0.58)), Vector((0.62, 0.04, 0.44)),
           Vector((0.64, -0.04, 0.47)), Vector((0.44, -0.04, 0.6)), LOCK_LOCAL + Vector((0, -0.035, -0.05))]
    ch = chain("bikechain", pts, link=0.05)
    ch.parent = bike.root
    lk, sh = padlock()
    lk.parent = bike.root; lk.location = LOCK_LOCAL + Vector((0, 0, -0.08))
    return bike, ch, lk, sh


@shot
def sh06():
    """So you LOCK it. - a fat chain through the wheel, a padlock: click. Done."""
    n = frames_of("sh06")
    closeup()
    street()
    garage(door="open")
    bike, ch, lk, sh = locked_bike(n)
    you = you_char((GC.x + 0.05, 5.25, 0), rot_z=180)
    idle(you, n)
    lp = bike.world(LOCK_LOCAL)
    t = empty("lock_hand")
    key_loc(t, 1, lp + Vector((-0.05, -0.12, -0.02))); key_loc(t, 12, lp + Vector((-0.05, -0.12, -0.02)))
    key_loc(t, 20, lp + Vector((-0.15, -0.3, 0.12))); key_loc(t, n, lp + Vector((-0.15, -0.3, 0.12)))
    hand_ik(you, "Right", t)
    face(you, 1, DETERMINED); face(you, 18, SMUG)
    cam = Cam(lens=30, loc=(4.8, 7.45, 1.5), target=(GC.x + 0.05, 5.55, 1.0))
    cam.key(1, loc=(4.8, 7.45, 1.5)); cam.key(n, loc=(4.85, 7.3, 1.48))
    face_light(cam, energy=12, size=1.2)
    return n


def dale_at_lock(n, bite=False):
    bike, ch, lk, sh = locked_bike(n)
    lp = bike.world(LOCK_LOCAL)
    dale = dale_char((lp.x - 0.05, lp.y - 0.62, 0), rot_z=180)
    pose(dale, dict(ep2.SQUAT, lowerneck={"rx": 14}, upperneck={"rx": 10}))
    settle(dale, "LeftFoot", 0.08)
    look_at(dale, empty("lock_look", lp), 0.7)
    return bike, ch, lk, sh, dale, lp


@shot
def sh07():
    """Dale picks the lock... - crouched at your bike, fiddling with the padlock."""
    n = frames_of("sh07")
    closeup()
    street()
    garage(door="open")
    bike, ch, lk, sh, dale, lp = dale_at_lock(n)
    for side, dx in (("Left", -0.08), ("Right", 0.08)):                    # facing +Y: left is -X
        t = empty(f"pick_{side}")
        for i, f in enumerate(range(1, n + 1, 4)):
            key_loc(t, f, lp + Vector((dx + (0.015 if i % 2 else -0.01), -0.12, -0.1 + (0.01 if i % 2 else 0))))
        hand_ik(dale, side, t)
    helmet(dale)
    face(dale, 1, dict(CREEPY_ENJOY, eyeSquintLeft=0.6, eyeSquintRight=0.6))
    cam = Cam(lens=30, loc=(4.75, 7.3, 1.3), target=(lp.x - 0.05, lp.y - 0.45, 0.85))
    cam.key(1, loc=(4.75, 7.3, 1.3)); cam.key(n, loc=(4.8, 7.15, 1.28))
    face_light(cam, energy=12, size=1.2)
    return n


@shot
def sh08():
    """with his TEETH. - the padlock in his teeth: chomp... it springs open, the chain falls away."""
    n = frames_of("sh08")
    closeup()
    street()
    garage(door="open")
    bike, ch, lk, sh, dale, lp = dale_at_lock(n)
    helmet(dale)
    bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
    M = dale.rig.matrix_world @ dale.rig.pose.bones["Head"].matrix
    eye = M.inverted() @ ep6.eye_point(dale)
    mouth = eye + Vector((0, -0.085, 0.06))
    lk.parent = None
    on_bone(dale, lk, "Head", tuple(mouth), rot=(-90, 0, 0))
    pop = 20
    key_rot(sh, 1, (0, 0, 0)); key_rot(sh, pop - 1, (0, 0, 0)); key_rot(sh, pop + 2, (0, -50, 0))
    vis(ch, f_off=pop + 1)
    for side, dx in (("Left", -0.12), ("Right", 0.12)):
        hold(dale, side, lp + Vector((dx, -0.15, -0.12)), name=f"bite_{side}")
    face(dale, 1, BITE); face(dale, pop + 2, dict(CREEPY_ENJOY, jawOpen=0.3))
    hd = head(dale)
    c0 = Vector((lp.x + 0.82, lp.y - 0.36, hd.z - 0.02)); c1 = Vector((lp.x + 0.7, lp.y - 0.38, hd.z - 0.03))   # side on
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(Vector((lp.x - 0.02, lp.y - 0.5, hd.z - 0.06))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=10, size=1.0)
    return n


# ============================================================================ SHOTS: the tree
@shot
def sh09():
    """You chain it to a TREE. - on the front lawn: your bike against the tree, a chain round the trunk. Ha."""
    n = frames_of("sh09")
    closeup()
    street()
    tr = chained_tree_loc()
    tx, ty = (tr.location.x, tr.location.y) if tr else (-4.9, 1.2)
    bike = Bike("bike")
    bike.park(n, (tx + 0.42, ty - 0.1, 0), yaw=95)
    loop = [Vector((tx + 0.24 * math.cos(a), ty + 0.24 * math.sin(a), 0.62)) for a in
            [math.radians(d) for d in range(0, 361, 30)]]
    chain("treechain", loop, link=0.05)
    seat = bike.world(Vector((-0.1, 0, 0.6)))
    chain("treechain2", [Vector((tx + 0.24, ty, 0.62)), seat], link=0.05, sag=0.05)
    you = you_char((tx + 1.25, ty - 0.55, 0), rot_z=-114)
    idle(you, n)
    face(you, 1, SMUG)
    t = empty("pat_hand")
    key_loc(t, 1, seat + Vector((0.15, -0.12, 0.25))); key_loc(t, 14, seat + Vector((0.05, -0.05, 0.32)))
    key_loc(t, n, seat + Vector((0.05, -0.05, 0.32)))
    hand_ik(you, "Right", t)
    cam = Cam(lens=28, loc=(tx + 1.3, ty - 3.0, 1.45), target=(tx + 0.5, ty, 0.95))
    cam.key(1, loc=(tx + 1.3, ty - 3.0, 1.45)); cam.key(n, loc=(tx + 1.25, ty - 2.75, 1.43))
    face_light(cam, energy=14, size=1.2)
    return n


@shot
def sh10():
    """Dale rides off WITH THE TREE. - down the street on your bike, the whole tree dragging behind on the chain."""
    n = frames_of("sh10")
    closeup()
    street()
    tr = chained_tree_loc()
    if tr:
        tr.hide_render = True; tr.hide_viewport = True
    bike = Bike("bike")
    bike.move(n, line_path((-7.5, -4.7), (4.5, -4.7), 1, n))
    dale = dale_char()
    mount(dale, bike, n, lean=16.0)
    helmet(dale)
    face(dale, 1, WHEE)
    t = ep6.tree_at((0, 0, 0), k=0, s=0.75, rz=0)
    t.parent = bike.root; t.location = (-1.45, 0.0, 0.25); t.rotation_euler = (0, math.radians(-78), 0)
    chain("dragchain", [RA + Vector((-0.05, 0, 0)), Vector((-1.25, 0, 0.3))], link=0.05).parent = bike.root
    cam = Cam(lens=22, loc=(-1.0, 0.9, 1.7), target=(-9.0, -4.7, 1.0))
    cam.key(1, target=(-9.0, -4.7, 1.0), interp="LINEAR"); cam.key(n, target=(2.6, -4.7, 1.0), interp="LINEAR")
    face_light(cam, energy=10, size=1.2)
    return n


# ============================================================================ SHOTS: attic, stairs, kitchen
@shot
def sh11():
    """You hide it in the ATTIC. - up in the dusty attic you wall the bike in with boxes. Shh."""
    n = frames_of("sh11")
    closeup()
    attic()
    bike = Bike("bike")
    bike.park(n, (1.05, 1.5, 0), yaw=180)
    card = mat_flat("att_card", (0.55, 0.4, 0.22), rough=0.9)
    box("hide_box1", (0.45, 0.45, 0.45), (0.85, 0.75, 0.225), card, rot=(0, 0, 8))
    box("hide_box2", (0.42, 0.42, 0.4), (1.35, 0.8, 0.2), card, rot=(0, 0, -6))
    you = you_char((0.15, 0.25, 0), rot_z=60)
    idle(you, n)
    carried = box("hide_box3", (0.4, 0.4, 0.36), (0, 0, 0), card)
    p_hold = Vector((0.5, 0.45, 1.05)); p_put = Vector((1.05, 0.78, 0.63))
    for f, p in ((1, p_hold), (10, p_hold), (24, p_put), (n, p_put)):
        key_loc(carried, f, p)
    for side, dx in (("Left", 0.2), ("Right", -0.2)):
        t = empty(f"carry_{side}")
        for f, p in ((1, p_hold), (10, p_hold), (24, p_put), (26, p_put)):
            key_loc(t, f, p + Vector((dx * 0.5, dx * -0.85, -0.06)))
        key_loc(t, n, p_put + Vector((dx * 0.5, dx * -0.85, 0.15)))
        hand_ik(you, side, t)
    face(you, 1, DETERMINED); face(you, 26, SMUG)
    cam = Cam(lens=28, loc=(-0.5, -2.4, 1.45), target=(0.75, 0.9, 0.85))
    cam.key(1, loc=(-0.5, -2.4, 1.45)); cam.key(n, loc=(-0.4, -2.15, 1.43))
    face_light(cam, energy=10, size=1.2, color=WARM)
    return n


@shot
def sh12():
    """Dale rides it DOWN THE STAIRS, - bump-bump-bump down every step, straight at us."""
    n = frames_of("sh12")
    closeup()
    stairs()
    bike = Bike("bike", stand=False)
    bike.theta = [0.4] * n
    dale = dale_char()
    mount(dale, bike, n, lean=6.0)
    helmet(dale)
    face(dale, 1, WHEE)
    y0, y1 = STAIR_TOP[0] + 0.9, -1.6

    def path(f):
        u = (f - 1) / (n - 1)
        y = y0 + (y1 - y0) * u
        z = stair_z(y)
        on_slope = 0.3 < y < STAIR_TOP[0] - 0.3
        pitch = math.degrees(math.atan2(STEP_RISE, STEP_RUN)) if on_slope else (
            math.degrees(math.atan2(STEP_RISE, STEP_RUN)) * 0.5 if 0.0 < y < STAIR_TOP[0] else 0.0)
        if 0.0 < y < STAIR_TOP[0]:
            z += 0.035 * abs(math.sin(math.pi * y / STEP_RUN))
        return (0.0, y, z, -90.0, pitch)
    bike.move(n, path, theta0=0.4)
    cam = Cam(lens=26, loc=(0.25, -3.3, 0.85), target=(0.0, 1.5, 1.4))
    cam.key(1, target=(0.0, 3.0, 2.3)); cam.key(n, target=(0.0, -0.6, 1.0))
    face_light(cam, energy=12, size=1.2, color=WARM)
    return n


def you_at_breakfast(n):
    chair_piv, sz = ep2.chair((TABLE.x, TABLE.y + 0.55, 0), rot_z=0, seat_h=0.45, color=(0.5, 0.3, 0.15))
    you = you_char((TABLE.x, TABLE.y + 0.55, 0), rot_z=0)
    pose(you, dict(ep2.SIT, lowerneck={"rx": 18}, upperneck={"rx": 16}))
    settle(you, "Hips", sz + 0.1)
    return you


@shot
def sh13():
    """through the KITCHEN, - he barrels across your kitchen floor."""
    n = frames_of("sh13")
    closeup()
    kitchen()
    bowl, flakes = breakfast()
    you = you_at_breakfast(n)
    face(you, 1, SERENE)
    bike = Bike("bike", stand=False)
    bike.move(n, line_path((3.4, -0.95), (-3.6, -0.95), 1, n, yaw=180.0))
    dale = dale_char()
    mount(dale, bike, n, lean=16.0)
    helmet(dale)
    face(dale, 1, WHEE)
    cam = Cam(lens=26, loc=(0.4, -3.6, 1.6), target=(0.0, 0.3, 0.95))
    cam.key(1, loc=(0.4, -3.6, 1.6)); cam.key(n, loc=(0.35, -3.4, 1.58))
    face_light(cam, energy=12, size=1.2)
    return n


@shot
def sh14():
    """right through your BREAKFAST. - he rides straight over your table: cereal everywhere, milk in your face."""
    n = frames_of("sh14")
    closeup()
    kitchen()
    bowl, flakes = breakfast()
    you = you_at_breakfast(n)
    hit = 16
    spoon_hand = empty("spoon_hand")
    mp = head(you) + Vector((0.02, -0.12, -0.12))
    key_loc(spoon_hand, 1, mp + Vector((0.05, -0.1, -0.15))); key_loc(spoon_hand, 7, mp)
    key_loc(spoon_hand, hit, mp); key_loc(spoon_hand, hit + 4, mp + Vector((0.15, -0.05, 0.2)))
    hand_ik(you, "Right", spoon_hand)
    face(you, 1, SERENE); face(you, hit + 1, SHOCK)
    splat_on(you, f_on=hit + 1, n_head=6, n_body=4, seed=22)
    bike = Bike("bike", stand=False)
    z = TABLE.z + 0.02
    bike.move(n, line_path((2.8, TABLE.y - 0.3), (-3.2, TABLE.y - 0.3), 10, 24, yaw=180.0, z=z))
    dale = dale_char()
    mount(dale, bike, n, lean=12.0)
    helmet(dale)
    face(dale, 1, WHEE)
    b0 = bowl.location.copy()
    for f, p, rx in ((1, b0, 0), (hit, b0, 0), (hit + 6, b0 + Vector((-0.5, -0.4, 0.8)), 220), (n, b0 + Vector((-1.6, -0.9, -0.7)), 520)):
        key_loc(bowl, f, p); key_rot(bowl, f, (rx, rx * 0.4, 0))
    r = random.Random(14)
    for fl in flakes:
        fl.parent = None
        p0 = b0 + Vector((r.uniform(-0.04, 0.04), r.uniform(-0.04, 0.04), 0.066))
        v = Vector((r.uniform(-0.06, 0.04), r.uniform(-0.05, 0.03), r.uniform(0.04, 0.09)))
        for f in range(1, n + 1, 2):
            t = max(0, f - hit)
            key_loc(fl, f, p0 + v * t + Vector((0, 0, -0.004 * t * t)) if t else p0)
    cam = Cam(lens=30, loc=(0.25, TABLE.y - 1.9, 1.35), target=(0.0, TABLE.y + 0.3, 1.05))
    cam.key(1, loc=(0.25, TABLE.y - 1.9, 1.35)); cam.key(n, loc=(0.22, TABLE.y - 1.75, 1.34))
    face_light(cam, energy=10, size=1.0)
    return n


# ============================================================================ SHOTS: the sale
def sale_set(n):
    street()
    garage()
    bike = Bike("bike")
    bike.park(n, (5.3, 0.35, 0), yaw=-90)
    decal("forsale", f"{D22}/for_sale.png", 0.62, (4.45, 0.75, 0.85), rot=(90, 0, 10))
    cylinder("forsale_stake", 0.02, 0.9, (4.45, 0.77, 0.4), mat_flat("stake", (0.45, 0.3, 0.15)), verts=8)
    return bike


def masked_buyer(n, loc=(6.45, -0.1, 0), rot_z=-90):
    buyer = dale_char(loc, rot_z=rot_z)
    idle(buyer, n)
    cap, chin = ski_mask(buyer)
    return buyer, cap, chin


@shot
def sh15():
    """So you SELL it. - FOR SALE $50. A buyer in a ski mask hands you the cash."""
    n = frames_of("sh15")
    closeup()
    bike = sale_set(n)
    buyer, cap, chin = masked_buyer(n, loc=(6.05, -0.15, 0))
    you = you_char((4.55, -0.15, 0), rot_z=90)
    idle(you, n)
    cash = box("cash22", (0.16, 0.003, 0.07), (0, 0, 0), mat_flat("cash22", (0.35, 0.65, 0.35), rough=0.8))
    mid = Vector((5.3, -0.55, 1.05))
    tb = empty("buyer_cash")
    key_loc(tb, 1, mid + Vector((0.45, 0.0, -0.05))); key_loc(tb, 12, mid + Vector((0.08, 0, 0))); key_loc(tb, n, mid + Vector((0.08, 0, 0)))
    hand_ik(buyer, "Left", tb)                                                # facing -X: left is -Y
    cash.parent = tb; cash.location = (-0.05, 0, -0.03); cash.rotation_euler = (math.radians(90), 0, 0)
    ty = empty("you_cash")
    key_loc(ty, 1, mid + Vector((-0.45, 0, -0.1))); key_loc(ty, 12, mid + Vector((-0.08, 0, 0))); key_loc(ty, n, mid + Vector((-0.08, 0, 0)))
    hand_ik(you, "Right", ty)                                                 # facing +X: right is -Y
    face(you, 1, SMILE)
    cam = Cam(lens=28, loc=(5.3, -2.85, 1.5), target=(5.3, 0.0, 1.2))
    cam.key(1, loc=(5.3, -2.85, 1.5)); cam.key(n, loc=(5.3, -2.65, 1.48))
    face_light(cam, energy=14, size=1.2)
    return n


@shot
def sh16():
    """The buyer pulls off his mask... - slowly, the ski mask comes up..."""
    n = frames_of("sh16")
    closeup()
    sale_set(n)
    buyer, cap, chin = masked_buyer(n, loc=(5.8, -0.1, 0), rot_z=-60)
    f0, f1 = 14, 34
    for part in (cap, chin):
        l0 = part.location.copy()
        key_loc(part, 1, l0); key_loc(part, f0, l0); key_loc(part, f1, l0 + Vector((0.0, 0.32, 0.05)))
        key_loc(part, n, l0 + Vector((0.0, 0.34, 0.05)))
    hd = head(buyer)
    t = empty("mask_hand")
    key_loc(t, 1, hd + Vector((0.1, -0.1, -0.6))); key_loc(t, f0 - 4, hd + Vector((0.02, -0.08, 0.12)))
    key_loc(t, f1, hd + Vector((0.02, -0.08, 0.42))); key_loc(t, n, hd + Vector((0.02, -0.08, 0.44)))
    hand_ik(buyer, "Right", t)
    face(buyer, 1, DEADPAN); face(buyer, f1 - 4, CREEPY)
    c0 = front_cam(hd, -60, 1.05, side=0.15, dz=0.05); c1 = front_cam(hd, -60, 0.85, side=0.12, dz=0.04)
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(hd + Vector((0, 0, 0.04))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=12, size=1.0)
    return n


@shot
def sh17():
    """It's DALE. - of course it is. He waves the mask at you."""
    n = frames_of("sh17")
    closeup()
    sale_set(n)
    dale = dale_char((5.8, -0.1, 0), rot_z=-60)
    idle(dale, n)
    cap, chin = ski_mask(dale)
    hd = head(dale)
    for part in (cap, chin):
        part.location = part.location + Vector((0.0, 0.34, 0.05))
    t = empty("wave_mask")
    for i, f in enumerate(range(1, n + 1, 6)):
        key_loc(t, f, hd + Vector((0.02 + (0.06 if i % 2 else -0.03), -0.08, 0.44)))
    hand_ik(dale, "Right", t)
    face(dale, 1, CREEPY_ENJOY); face(dale, 16, WINK); face(dale, 24, CREEPY_ENJOY)
    c0 = front_cam(hd, -60, 0.85, side=0.1, dz=0.0); c1 = front_cam(hd, -60, 0.75, side=0.1, dz=0.0)
    cam = Cam(lens=34, loc=tuple(c0), target=tuple(hd + Vector((0, 0, 0.06))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=12, size=1.0)
    return n


@shot
def sh18():
    """FINE. - close on you. Fine."""
    n = frames_of("sh18")
    closeup()
    street()
    garage()
    you = you_char((4.4, 0.0, 0), rot_z=-30)
    idle(you, n)
    face(you, 1, ANNOYED); face(you, 6, RAGE)
    hy = head(you)
    c0 = front_cam(hy, -30, 0.75, side=0.0, dz=0.0)
    cam = Cam(lens=36, loc=tuple(c0), target=tuple(hy + Vector((0, 0, -0.03))))
    face_light(cam, energy=12, size=1.0)
    return n


# ============================================================================ SHOTS: the shop
@shot
def sh19():
    """You buy a BRAND NEW bike. - the bike shop: cash up, beaming, next to the shiniest bike on the podium."""
    n = frames_of("sh19")
    closeup()
    bike_shop()
    nb = Bike("newbike", color=(0.02, 0.5, 0.6))
    nb.park(n, (0.0, 1.0, 0.18), yaw=-25)
    you = you_char((-1.25, 0.55, 0), rot_z=-20)
    idle(you, n)
    face(you, 1, BEAM)
    cash = box("cash19", (0.16, 0.003, 0.07), (0, 0, 0), mat_flat("cash22", (0.35, 0.65, 0.35), rough=0.8))
    hy = head(you)
    t = empty("cash_up")
    for i, f in enumerate(range(1, n + 1, 8)):
        key_loc(t, f, hy + Vector((-0.28, -0.12, 0.28 + (0.04 if i % 2 else 0.0))))
    hand_ik(you, "Right", t)
    cash.parent = t; cash.location = (0, 0, 0.06); cash.rotation_euler = (math.radians(90), 0, 0)
    cam = Cam(lens=28, loc=(-0.55, -2.6, 1.55), target=(-0.75, 0.9, 1.15))
    cam.key(1, loc=(-0.55, -2.6, 1.55)); cam.key(n, loc=(-0.55, -2.35, 1.53))
    face_light(cam, energy=12, size=1.2)
    return n


@shot
def sh20():
    """DALE'S already on it. Still in the SHOP. - on the podium, on YOUR new bike, price tag still on. Ding ding."""
    n = frames_of("sh20")
    closeup()
    bike_shop()
    nb = Bike("newbike", color=(0.02, 0.5, 0.6))
    nb.park(n, (0.0, 1.0, 0.18), yaw=-25)
    dale = dale_char()
    mount(dale, nb, n, lean=10.0)
    b = nb.world(BELL)
    t = empty("bell20")
    for i, f in enumerate(range(1, n + 1, 3)):
        key_loc(t, f, b + Vector((0.03, 0.04, 0.03 + (0.025 if i % 2 else 0.0))))
    reik(dale, "Right", t)
    tag = decal("pricetag", f"{D22}/price_tag.png", 0.12, (0, 0, 0), rot=(90, 0, 0), emit=0.2)
    tag.parent = nb.root; tag.location = GRIPS["Left"] + Vector((0.02, 0.06, -0.14)); tag.rotation_euler = (math.radians(90), 0, math.radians(-90))
    face(dale, 1, CREEPY_ENJOY); blink(dale, [40])
    cam = Cam(lens=30, loc=(0.55, -2.2, 1.5), target=(0.0, 1.0, 1.25))
    cam.key(1, loc=(0.55, -2.2, 1.5)); cam.key(n, loc=(0.45, -1.6, 1.47))
    face_light(cam, energy=12, size=1.2)
    return n


# ============================================================================ SHOTS: you give up
SIDEWALK_Y = -2.15


@shot
def sh21():
    """So you give up and WALK. - down the sidewalk, shoulders slumped."""
    n = frames_of("sh21")
    closeup()
    street()
    you = you_char((1.6, SIDEWALK_Y, 0), rot_z=-90)
    you.clip("07_01", **src(n, 60, speed=0.7, in_place=False))
    face(you, 1, SAD)
    cam = Cam(lens=30, loc=(-2.6, SIDEWALK_Y + 0.35, 1.5), target=(1.0, SIDEWALK_Y, 1.3))
    cam.key(1, loc=(-2.6, SIDEWALK_Y + 0.35, 1.5)); cam.key(n, loc=(-2.4, SIDEWALK_Y + 0.35, 1.5))
    face_light(cam, energy=14, size=1.2)
    return n


@shot
def sh22():
    """Dale rides past you, ringing the bell, WAVING. - he cruises by on your bike: ding ding! Hi!"""
    n = frames_of("sh22")
    closeup()
    street()
    you = you_char((1.4, SIDEWALK_Y, 0), rot_z=-90)
    you.clip("07_01", **src(n, 60, speed=0.7, in_place=False))
    face(you, 1, SAD); face(you, 34, DEADPAN)
    bike = Bike("bike")
    bike.move(n, line_path((6.5, -3.55), (-5.5, -3.55), 1, n, yaw=180.0))
    dale = dale_char()
    mount(dale, bike, n, lean=14.0)
    helmet(dale)
    t = empty("bellwave")
    for i, f in enumerate(range(1, n + 1, 3)):
        if f < 40:
            p = BELL + Vector((0.03, 0.04, 0.03 + (0.025 if i % 2 else 0.0)))
        else:
            p = Vector((0.0, -0.32, 1.45 + (0.05 if i % 2 else 0.0)))
        key_loc(t, f, p)
    t.parent = bike.root
    reik(dale, "Right", t)
    look_keys(dale, empty("look_you22", (0.0, SIDEWALK_Y, 1.6)), [(1, 0.0), (20, 0.0), (32, 0.7), (60, 0.7), (75, 0.0)])
    face(dale, 1, GRIN); face(dale, 30, CREEPY_ENJOY)
    cam = Cam(lens=28, loc=(1.6, -7.6, 1.5), target=(1.2, -2.6, 1.15))
    cam.key(1, loc=(1.6, -7.6, 1.5), target=(1.2, -2.6, 1.15)); cam.key(n, loc=(-0.6, -7.6, 1.5), target=(-0.8, -2.6, 1.15))
    face_light(cam, energy=12, size=1.2)
    return n


# ============================================================================ SHOTS: 3 AM
def night_garage(door="open"):
    street(night=True)
    h = garage(door=door, night=True, clock=False)
    decal("gar_clock", f"{D22}/clock_3am.png", 0.46, (GX1 - 0.006, GY0 + 0.75, 1.85), rot=(90, 0, -90), emit=3.0)
    point("gar_clockglow", (GX1 - 0.3, GY0 + 0.75, 1.85), energy=5, color=(1.0, 0.2, 0.15), radius=0.05)
    return h


def flashlight_in(ch, aim, energy=900, name="flash"):
    fl = flashlight(name)
    on_bone(ch, fl, "RightHand", (0.0, 0.1, 0.03), rot=(0, 0, 0))
    sp = ep9.spot(f"{name}_beam", (0, 0, 0), (0, 0, 0), energy=energy, angle=32, blend=0.45, color=(1.0, 0.95, 0.85))
    sp.constraints.clear() if hasattr(sp, "constraints") else None
    bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
    sp.location = fl.matrix_world.translation
    tgt = empty(f"{name}_aim", aim)
    c = sp.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    cc = sp.constraints.new("COPY_LOCATION"); cc.target = fl
    return fl, sp, tgt


@shot
def sh23():
    """Finally, at 3 AM, you sneak into the garage. - 3:00 AM glows over the door; you tiptoe in with a flashlight."""
    n = frames_of("sh23")
    closeup()
    night_garage()
    bike = Bike("bike")
    bike.park(n, (GC.x + 0.2, 6.6, 0), yaw=200)
    you = you_char((GC.x - 0.3, GY0 - 1.3, 0), rot_z=180)
    you.clip("07_01", **src(n, 60, speed=0.5, in_place=False))
    fl, sp, tgt = flashlight_in(you, (GC.x + 0.2, 6.6, 0.6), energy=1500)
    face(you, 1, dict(UNEASY, eyeWideLeft=0.4, eyeWideRight=0.4))
    cam = Cam(lens=26, loc=(4.25, 8.0, 1.75), target=(5.65, 4.0, 1.3))
    cam.key(1, loc=(4.25, 8.0, 1.75)); cam.key(n, loc=(4.3, 7.8, 1.72))
    area("sneak_fill", (5.0, 6.6, 2.3), (5.0, 3.2, 1.0), energy=70, size=1.5, color=NIGHT)
    area("gar_moon", (GC.x, GY0 - 3.0, 3.0), (GC.x, GY0 + 2.0, 0.5), energy=320, size=3.0, color=NIGHT)
    face_light(cam, energy=16, size=1.2, color=NIGHT)
    return n


@shot
def sh24():
    """The bike is YOURS. - your bike, alone in the flashlight beam. It practically glows."""
    n = frames_of("sh24")
    closeup()
    night_garage()
    bike = Bike("bike")
    bike.park(n, (GC.x, 5.9, 0), yaw=0)
    ep9.spot("halo24", (GC.x, 5.9, GH - 0.1), (GC.x, 5.9, 0.0), energy=400, angle=50, blend=0.6, color=(1.0, 0.95, 0.85))
    ep9.spot("flash24", (GC.x - 1.2, 4.2, 1.2), (GC.x, 5.9, 0.7), energy=700, angle=26, blend=0.4, color=(1.0, 0.95, 0.85))
    cam = Cam(lens=32, loc=(GC.x - 0.35, 4.2, 1.15), target=(GC.x, 5.9, 0.75))
    cam.key(1, loc=(GC.x - 0.35, 4.2, 1.15)); cam.key(n, loc=(GC.x - 0.3, 4.5, 1.1))
    return n


@shot
def sh25():
    """NOBODY'S on it. - you check left, right, behind the bench... nobody. A slow smile."""
    n = frames_of("sh25")
    closeup()
    night_garage()
    bike = Bike("bike")
    bike.park(n, (GC.x, 5.9, 0), yaw=0)
    you = you_char((GC.x - 0.2, 5.15, 0), rot_z=180)
    idle(you, n)
    hy = head(you)
    lt = empty("look25", hy + Vector((-1.0, 0.6, 0.0)))
    for f, p in ((1, hy + Vector((-1.0, 0.6, 0))), (9, hy + Vector((-1.0, 0.6, 0))), (15, hy + Vector((1.0, 0.6, 0))),
                 (21, hy + Vector((1.0, 0.6, 0))), (26, hy + Vector((0.0, 1.0, -0.3)))):
        key_loc(lt, f, p)
    look_at(you, lt, 0.8)
    fl, sp, tgt = flashlight_in(you, (GC.x, 6.2, 0.5))
    face(you, 1, UNEASY); face(you, 22, SMILE)
    ep9.spot("halo25", (GC.x, 5.9, GH - 0.1), (GC.x, 5.9, 0.0), energy=250, angle=50, blend=0.6, color=(1.0, 0.95, 0.85))
    c0 = Vector((GC.x + 0.9, 3.95, 1.55))
    cam = Cam(lens=30, loc=tuple(c0), target=(GC.x - 0.1, 5.3, 1.35))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c0 + Vector((-0.05, 0.2, -0.01))))
    face_light(cam, energy=8, size=1.0, color=NIGHT)
    return n


def night_ride(n, path, full=False, theta0=0.0):
    """You pedalling your bike out into the night. full=True: the real bike - Dale on the welded seat, Larry in the
    basket (the shots before the reveal frame you tight on the plain bike)."""
    street(night=True)
    garage(door="open", night=True)
    bike = Bike("bike", basket=full, tandem=full)
    bike.move(n, path, theta0=theta0)
    you = you_char()
    mount(you, bike, n, lean=18.0)
    out = {"bike": bike, "you": you}
    if full:
        dale = dale_char()
        mount(dale, bike, n, seat="rear", lean=20.0, hands=None, feet="pegs")
        bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
        inv = bike.root.matrix_world.inverted()
        for side, bone in (("Left", "LeftArm"), ("Right", "RightArm")):
            t = empty(f"dale_on_{side}"); t.parent = bike.root
            t.location = inv @ you.world(bone) + Vector((-0.05, 0, 0.04))
            hand_ik(dale, side, t)
        larry = larry_char()
        sit_in_basket(larry, bike)
        out.update(dale=dale, larry=larry)
    return out


def street_path(n, x0, x1, y=-4.7, yaw=None):
    return line_path((x0, y), (x1, y), 1, n, yaw=yaw)


@shot
def sh26():
    """You start pedaling. - out of the garage into the night, a big grin."""
    n = frames_of("sh26")
    closeup()
    o = night_ride(n, line_path((GC.x, 5.6), (GC.x, 2.2), 1, n, yaw=-90.0))
    face(o["you"], 1, BEAM)
    cam = Cam(lens=30, loc=(3.0, 2.0, 1.4), target=(GC.x, 3.4, 1.25))
    cam.key(1, loc=(3.0, 2.0, 1.4)); cam.key(n, loc=(3.1, 1.6, 1.4))
    face_light(cam, energy=10, size=1.2, color=NIGHT)
    return n


@shot
def sh27():
    """It feels... HEAVY. - close: you grind the pedals, red-faced."""
    n = frames_of("sh27")
    closeup()
    o = night_ride(n, street_path(n, 1.0, 1.0 + 0.04 * (n - 1), yaw=0.0))
    face(o["you"], 1, BEAM); face(o["you"], 8, STRAIN)
    cam = Cam(lens=34, loc=(0, 0, 0), target=(0, 0, 0))
    ride_cam_follow(cam, o["bike"], (0.75, 0.55, 1.62), (-0.2, 0.0, 1.55))
    face_light(cam, energy=10, size=1.0, color=NIGHT)
    return n


@shot
def sh28():
    """You look back. - over your shoulder, slowly..."""
    n = frames_of("sh28")
    closeup()
    o = night_ride(n, street_path(n, 1.0, 1.0 + 0.04 * (n - 1), yaw=0.0))
    you = o["you"]
    look_keys(you, empty("look_back28", (0.0, 0.0, 0.0)), [(1, 0.0), (6, 0.0), (16, 0.62)])
    lb = bpy.data.objects["look_back28"]; lb.parent = o["bike"].root; lb.location = (-0.35, 1.45, 1.62)
    face(you, 1, STRAIN); face(you, 10, UNEASY)
    cam = Cam(lens=34, loc=(0, 0, 0), target=(0, 0, 0))
    ride_cam_follow(cam, o["bike"], (0.55, 0.85, 1.62), (-0.25, 0.0, 1.55))
    face_light(cam, energy=10, size=1.0, color=NIGHT)
    return n


@shot
def sh29():
    """DALE welded on a SECOND SEAT. - there he is, right behind you, on his welded-on seat, hugging your shoulders."""
    n = frames_of("sh29")
    closeup()
    o = night_ride(n, street_path(n, 0.0, 0.04 * (n - 1), yaw=0.0), full=True)
    face(o["you"], 1, SHOCK)
    face(o["dale"], 1, CREEPY_ENJOY); blink(o["dale"], [30])
    look_keys(o["you"], empty("look29", (0, 0, 0)), [(1, 0.55)])
    lb = bpy.data.objects["look29"]; lb.parent = o["bike"].root; lb.location = (-0.5, 1.2, 1.7)
    face(o["larry"], 1, LOVE)
    cam = Cam(lens=30, loc=(0, 0, 0), target=(0, 0, 0))
    ride_cam_follow(cam, o["bike"], (-1.0, 2.0, 1.6), (-0.55, 0.0, 1.4))
    face_light(cam, energy=10, size=1.2, color=NIGHT)
    return n


@shot
def sh30():
    """And LARRY'S in the BASKET. - front view: Larry, crammed in the basket, waving. Hearts."""
    n = frames_of("sh30")
    closeup()
    o = night_ride(n, street_path(n, 0.0, 0.04 * (n - 1), yaw=0.0), full=True)
    larry = o["larry"]
    hd = head(larry)
    inv = o["bike"].root.matrix_world.inverted()
    t = empty("larry_wave"); t.parent = o["bike"].root
    hl = inv @ hd
    for i, f in enumerate(range(1, n + 1, 6)):
        key_loc(t, f, hl + Vector((0.12, -0.3 + (0.08 if i % 2 else -0.04), 0.12)))
    hand_ik(larry, "Right", t)
    face(larry, 1, LOVE); blink(larry, [26])
    face(o["you"], 1, DEADPAN); face(o["dale"], 1, CREEPY_ENJOY)
    cam = Cam(lens=30, loc=(0, 0, 0), target=(0, 0, 0))
    ride_cam_follow(cam, o["bike"], (2.6, -0.25, 1.55), (0.2, 0.0, 1.35))
    face_light(cam, energy=12, size=1.2, color=NIGHT)
    hearts(cam, hd + Vector((0.1, 0.0, 0.3)), n, count=6, f0=6, seed=30, size=0.1, emit=0.3)
    return n


@shot
def sh31():
    """Enjoy the ride, BUDDY! - wide: the three of you rolling down the moonlit street; Dale waves goodbye."""
    n = frames_of("sh31")
    closeup()
    o = night_ride(n, street_path(n, -3.2, 3.6, yaw=0.0), full=True)
    dale = o["dale"]
    t = empty("dale_bye"); t.parent = o["bike"].root
    for i, f in enumerate(range(1, n + 1, 6)):
        t.location = (-0.85, -0.38, 1.95 + (0.06 if i % 2 else 0.0)); t.keyframe_insert("location", frame=f)
    reik(dale, "Right", t)
    face(o["you"], 1, DEADPAN); face(o["larry"], 1, LOVE); face(dale, 1, CREEPY_ENJOY)
    cam = Cam(lens=26, loc=(0.2, -1.1, 1.5), target=(0.0, -4.7, 1.2))
    cam.key(1, target=(-1.5, -4.7, 1.2)); cam.key(n, target=(1.8, -4.7, 1.2))
    face_light(cam, energy=10, size=1.5, color=NIGHT)
    hearts(cam, Vector((0.0, -4.7, 2.3)), n, count=6, f0=4, seed=31, size=0.12, emit=0.3)
    return n


# ============================================================================ look tests
@shot
def biketest():
    n = 48
    street()
    garage(door="open")
    bike = Bike("bike")
    bike.move(n, line_path((2.0, -1.0), (6.0, -1.0), 1, n))
    dale = dale_char()
    mount(dale, bike, n)
    face(dale, 1, CREEPY)
    Cam(lens=32, loc=(4.0, -4.5, 1.3), target=(4.0, -1.0, 0.9))
    return n
