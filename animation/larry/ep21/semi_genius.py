"""Semi Genius, built in code (the user's request): the low-poly mascot from ref/semi_genius.jpg - faceted tan head,
brown bowl cut, black slit eyes, a box nose, a flat mouth, a long neck, a blue blocky shirt - plus his half-lit light
bulb. No MakeHuman, no armature: blocks on a hierarchy of pivots, animated by keying the pivots.
Facing -Y (like every character in the series); his left is +X."""
import bpy, bmesh, math, random
from mathutils import Vector
import lib
from lib import empty, mat_flat, key_loc, key_rot, key_scale

SKIN = (0.88, 0.69, 0.52)
HAIR = (0.36, 0.21, 0.12)
SHIRT = (0.16, 0.48, 0.86)
PANTS = (0.16, 0.18, 0.27)
SHOES = (0.2, 0.12, 0.07)


def _flat(o):
    for p in o.data.polygons:
        p.use_smooth = False


def _block(name, size, loc, mat, parent, bevel=0.0):
    b = lib.box(name, size, loc, mat, bevel=bevel)
    if bevel:
        b.modifiers["bevel"].segments = 1
    b.parent = parent
    _flat(b)
    return b


def _ico(name, r, loc, mat, parent, sub=2, scale=(1, 1, 1), keep_above=None):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=(0, 0, 0))
    o = bpy.context.object; o.name = name
    if keep_above is not None:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < keep_above], context="VERTS")
        bm.to_mesh(o.data); bm.free()
    o.scale = scale
    o.data.materials.append(mat); _flat(o)
    o.parent = parent; o.location = loc
    return o


class SemiGenius:
    def __init__(self, loc=(0, 0, 0), rot_z=0.0, name="semi"):
        self.name = name
        skin = mat_flat("sg_skin", SKIN, rough=0.75)
        hair = mat_flat("sg_hair", HAIR, rough=0.8)
        shirt = mat_flat("sg_shirt", SHIRT, rough=0.7)
        pants = mat_flat("sg_pants", PANTS, rough=0.8)
        shoes = mat_flat("sg_shoes", SHOES, rough=0.6)
        black = mat_flat("sg_black", (0.01, 0.01, 0.01), rough=0.4)
        self.root = root = empty(name)
        self.hips = h = empty(f"{name}_hips"); h.parent = root; h.location = (0, 0, 0.82)
        _block(f"{name}_pelvis", (0.4, 0.24, 0.16), (0, 0, 0.02), pants, h, bevel=0.02)
        self.leg, self.knee = {}, {}
        for side, sx in (("L", 1), ("R", -1)):
            lp = empty(f"{name}_leg{side}"); lp.parent = h; lp.location = (sx * 0.1, 0, -0.02)
            _block(f"{name}_thigh{side}", (0.16, 0.18, 0.42), (0, 0, -0.21), pants, lp, bevel=0.015)
            kp = empty(f"{name}_knee{side}"); kp.parent = lp; kp.location = (0, 0, -0.41)
            _block(f"{name}_shin{side}", (0.14, 0.16, 0.36), (0, 0, -0.18), pants, kp, bevel=0.015)
            _block(f"{name}_shoe{side}", (0.15, 0.27, 0.08), (0, -0.05, -0.36), shoes, kp, bevel=0.02)
            self.leg[side], self.knee[side] = lp, kp
        self.torso = t = empty(f"{name}_torso"); t.parent = h; t.location = (0, 0, 0.08)
        _block(f"{name}_shirt", (0.46, 0.27, 0.5), (0, 0, 0.25), shirt, t, bevel=0.035)
        for side, sx in (("L", 1), ("R", -1)):
            s = _block(f"{name}_shoulder{side}", (0.16, 0.28, 0.09), (sx * 0.2, 0, 0.47), shirt, t, bevel=0.02)
            s.rotation_euler = (0, math.radians(sx * 22), 0)
        self.head = hd = empty(f"{name}_head"); hd.parent = t; hd.location = (0, 0, 0.5)
        lib.cylinder(f"{name}_neck", 0.055, 0.17, (0, 0, 0.07), skin, verts=8).parent = hd
        _flat(bpy.data.objects[f"{name}_neck"])
        hc = Vector((0, 0, 0.33))                                         # head centre
        _ico(f"{name}_skull", 0.165, hc, skin, hd, scale=(1.0, 0.95, 1.06))
        _ico(f"{name}_hair", 0.176, hc + Vector((0, 0.008, 0.012)), hair, hd, scale=(1.03, 1.0, 1.06), keep_above=0.03)
        self.eyes = []
        for sx in (1, -1):
            e = _block(f"{name}_eye{sx}", (0.034, 0.012, 0.056), hc + Vector((sx * 0.062, -0.158, -0.012)), black, hd)
            self.eyes.append(e)
        _block(f"{name}_nose", (0.045, 0.06, 0.055), hc + Vector((0.0, -0.172, -0.055)), skin, hd)
        self.mouth = _block(f"{name}_mouth", (0.075, 0.012, 0.016), hc + Vector((0.0, -0.152, -0.112)), black, hd)
        self.arm, self.elbow, self.hand = {}, {}, {}
        for side, sx in (("L", 1), ("R", -1)):
            ap = empty(f"{name}_arm{side}"); ap.parent = t; ap.location = (sx * 0.285, 0, 0.43)
            _block(f"{name}_sleeve{side}", (0.13, 0.14, 0.2), (0, 0, -0.08), shirt, ap, bevel=0.02)
            ep = empty(f"{name}_elbow{side}"); ep.parent = ap; ep.location = (0, 0, -0.2)
            _block(f"{name}_forearm{side}", (0.09, 0.09, 0.28), (0, 0, -0.14), skin, ep, bevel=0.01)
            hp = empty(f"{name}_hand{side}"); hp.parent = ep; hp.location = (0, 0, -0.3)
            _block(f"{name}_palm{side}", (0.1, 0.06, 0.11), (0, 0, -0.03), skin, hp, bevel=0.01)
            self.arm[side], self.elbow[side], self.hand[side] = ap, ep, hp
        self._bulb(hd, hc)
        root.location = loc; root.rotation_euler = (0, 0, math.radians(rot_z))
        for p in (h, t, hd, *self.leg.values(), *self.knee.values(), *self.arm.values(), *self.elbow.values()):
            p.rotation_mode = "XYZ"

    def _bulb(self, hd, hc):
        """His trademark light bulb, floating above-right of his head: half white (lights up), half grey."""
        name = self.name
        self.bulb = b = empty(f"{name}_bulb"); b.parent = hd; b.location = hc + Vector((0.24, 0.0, 0.33))
        self.bulb_glow = mat_flat("sg_bulbwhite", (0.97, 0.97, 0.95), rough=0.4, emit=(1.0, 0.97, 0.8), emit_strength=0.0)
        grey = mat_flat("sg_bulbgrey", (0.45, 0.47, 0.5), rough=0.45)
        metal = mat_flat("sg_bulbmetal", (0.72, 0.73, 0.75), metal=0.6, rough=0.35)
        dark = mat_flat("sg_bulbtip", (0.15, 0.15, 0.17), rough=0.5)
        for half, mat in (("w", self.bulb_glow), ("g", grey)):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.1, location=(0, 0, 0))
            o = bpy.context.object; o.name = f"{name}_bulb{half}"
            bm = bmesh.new(); bm.from_mesh(o.data)
            kill = [v for v in bm.verts if (v.co.x > 0.002 if half == "w" else v.co.x < -0.002)]
            bmesh.ops.delete(bm, geom=kill, context="VERTS"); bm.to_mesh(o.data); bm.free()
            o.scale = (1.0, 1.0, 1.12); o.data.materials.append(mat); _flat(o); o.parent = b
        for k, (r, z) in enumerate(((0.06, -0.12), (0.055, -0.155), (0.05, -0.185))):
            c = lib.cylinder(f"{name}_bulbbase{k}", r, 0.035, (0, 0, z), metal, verts=10); c.parent = b; _flat(c)
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.035, depth=0.04, location=(0, 0, -0.22), rotation=(math.pi, 0, 0))
        tip = bpy.context.object; tip.data.materials.append(dark); tip.parent = b
        white = mat_flat("sg_rays", (1.0, 1.0, 1.0), emit=(1.0, 1.0, 1.0), emit_strength=0.4)
        self.rays = empty(f"{name}_rays"); self.rays.parent = b
        for k, ang in enumerate((110, 150, 190)):
            a = math.radians(ang)
            r = lib.box(f"{name}_ray{k}", (0.11, 0.025, 0.035), (0.2 * math.cos(a), 0, 0.2 * math.sin(a) + 0.03), white)
            r.rotation_euler = (0, -a, 0); r.parent = self.rays
        self.light(1, False)

    # ------------------------------------------------------------------ animation helpers
    def rot(self, pivot, frame, deg, interp="BEZIER"):
        key_rot(pivot, frame, deg, interp=interp)

    def light(self, frame, on):
        nd = self.bulb_glow.node_tree.nodes["Principled BSDF"]
        nd.inputs["Emission Strength"].default_value = 2.2 if on else 0.0
        nd.inputs["Emission Strength"].keyframe_insert("default_value", frame=frame)
        key_scale(self.rays, frame, 1.0 if on else 0.0, interp="CONSTANT")

    def blink(self, frames):
        for f in frames:
            for e in self.eyes:
                for df, s in ((-1, 1.0), (1, 0.1), (3, 1.0)):
                    key_scale(e, max(1, f + df), (1.0, 1.0, s))

    def talk(self, f0, f1, every=3):
        for i, f in enumerate(range(f0, f1 + 1, every)):
            key_scale(self.mouth, f, (1.0, 1.0, 3.6 if i % 2 == 0 else 1.0))
        key_scale(self.mouth, f1 + every, (1.0, 1.0, 1.0))

    def idle(self, n, seed=1):
        r = random.Random(seed)
        for f in range(1, n + 1, 24):
            self.rot(self.torso, f, (r.uniform(-1.5, 1.5), r.uniform(-2.0, 2.0), 0))
            self.rot(self.head, f, (r.uniform(-3, 3), r.uniform(-3, 3), r.uniform(-6, 6)))
        self.blink([b for b in range(r.randint(20, 40), n, 60)])

    def walk(self, n, start, yaw, speed=0.06, period=16, run=False, f0=1):
        """Walk (or run) along the facing `yaw` (0 = -Y) from `start`, keying legs, arms and a little bob."""
        sw, kn, ar = (40, 70, 45) if run else (25, 30, 20)
        d = Vector((math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0))
        self.root.rotation_euler = (0, 0, math.radians(yaw))
        for f in range(1, n + 2, 2):
            t = max(0, f - f0)
            ph = 2 * math.pi * t / period if f >= f0 else 0.0
            s = math.sin(ph)
            self.rot(self.leg["L"], f, (-sw * s, 0, 0)); self.rot(self.leg["R"], f, (sw * s, 0, 0))
            self.rot(self.knee["L"], f, (kn * max(0, math.sin(ph + 1.2)), 0, 0))
            self.rot(self.knee["R"], f, (kn * max(0, math.sin(ph + 1.2 + math.pi)), 0, 0))
            self.rot(self.arm["L"], f, (ar * s, 0, 0)); self.rot(self.arm["R"], f, (-ar * s, 0, 0))
            self.rot(self.elbow["L"], f, (-25 if run else -10, 0, 0)); self.rot(self.elbow["R"], f, (-25 if run else -10, 0, 0))
            bob = abs(math.cos(ph)) * (0.05 if run else 0.025)
            key_loc(self.root, f, Vector(start) + d * speed * t + Vector((0, 0, bob)), interp="LINEAR")
            if run:
                self.rot(self.torso, f, (12, 0, 0))

    def arms_down(self, f):
        for side in ("L", "R"):
            self.rot(self.arm[side], f, (0, 0, 0)); self.rot(self.elbow[side], f, (0, 0, 0))

    def phone_up(self, f, side="R"):
        """Phone held up in front of his face (selfie / showing the screen)."""
        self.rot(self.arm[side], f, (-75, 10 if side == "R" else -10, 0)); self.rot(self.elbow[side], f, (-65, 0, 0))

    def show_phone(self, f, side="R"):
        """Arm out toward us, phone screen facing the camera."""
        self.rot(self.arm[side], f, (-80, 15 if side == "R" else -15, 0)); self.rot(self.elbow[side], f, (-15, 0, 0))

    def head_tap(self, f, side="R"):
        """Finger to his temple: pure intellect."""
        self.rot(self.arm[side], f, (-40, 55 if side == "R" else -55, 0)); self.rot(self.elbow[side], f, (-125, 0, 0))

    def pat_pockets(self, f0, f1):
        for i, f in enumerate(range(f0, f1 + 1, 4)):
            for side, sx in (("L", 1), ("R", -1)):
                self.rot(self.arm[side], f, (-12 if i % 2 else 8, -sx * 12, 0))
                self.rot(self.elbow[side], f, (-35 if i % 2 else -15, 0, 0))

    def handshake(self, f):
        self.rot(self.arm["R"], f, (-55, 0, 0)); self.rot(self.elbow["R"], f, (-20, 0, 0))


def phone(name="sgphone", screen=None):
    """Phone with a lit screen, modelled flat (screen toward -Y when the hand points down)."""
    root = empty(name)
    lib.box(f"{name}_body", (0.08, 0.012, 0.16), (0, 0, 0), mat_flat("sgphonebody", (0.06, 0.06, 0.07), rough=0.3), bevel=0.006).parent = root
    if screen:
        lib.decal(f"{name}_screen", screen, 0.072, (0, -0.0065, 0), rot=(90, 0, 0), emit=1.0).parent = root
    return root
