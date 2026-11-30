"""Shot definitions for Episode 21 "Til Death Do Us Larry" (feat. Semi Genius): you're sick of Larry and Dale, so you
decide to marry Semi Genius (100K followers, thinks he's the smartest man alive). A church and a massive bodyguard;
"This plan is fuck-proof. Except... I forgot the rings."; Larry buys the bodyguard with a dental plan; you dive out of
the window and floor it - Dale wrote your car's firmware and it drives you back; the butcher smuggles you out - Larry
does his taxes, so you're dumped at your mom's, where Dale waits; a graveyard at midnight and an old minister; "I DO!";
the license was hacked - you married Larry, who steps out from behind a tombstone in his wedding dress while Dale
cries into a camcorder. Dale is still your stepdad.
Semi Genius is built in code (semi_genius.py, from ref/semi_genius.jpg) at the user's request; everything else is the
usual pipeline: the existing character files (you, Larry, Dale, the bodyguard, the butcher, the old man), sets and
props from earlier episodes (church and wedding dress 14, family car 6, truck 9, Mom's house and STEPDAD apron 11,
Dale's server room 2, the street 19), scene objects made here (graveyard, truck interior, camcorder, decals)."""
import bpy, math, os, random, sys, importlib.util
from mathutils import Vector, Euler, Matrix
import lib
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


ep20 = _load("ep20shots", "ep20")         # newest episode (its chain: 19, 18, 17, ... 1)
ep19, ep18, ep17, ep16, ep15, ep14 = ep20.ep19, ep20.ep18, ep20.ep17, ep20.ep16, ep20.ep15, ep20.ep14
ep13, ep12, ep11, ep9, ep7, ep6, ep4, ep2, ep1 = (ep20.ep13, ep20.ep12, ep20.ep11, ep20.ep9, ep20.ep7, ep20.ep6,
                                                   ep20.ep4, ep20.ep2, ep20.ep1)
from ep2shots import (SMILE, SMUG, CREEPY, CREEPY_ENJOY, UNEASY, DETERMINED, SHOCK, DEADPAN, SERENE, TADA, face,
                      blink, look_at, hand_ik, src, pose, settle, on_bone)  # noqa: E402
STERN, RAGE, SLEEP = ep1.STERN, ep1.RAGE, ep1.SLEEP
GRIN, SAD, SCREAM, GROSSED = ep6.GRIN, ep7.SAD, ep9.SCREAM, ep12.GROSSED
load_char, closeup, face_light = ep9.load_char, ep9.closeup, ep9.face_light
look_keys = ep12.look_keys
rocker, glue, rock, hold, head = ep13.rocker, ep13.glue, ep13.rock, ep13.hold, ep13.head
dale_char, idle, tears, sob = ep15.dale_char, ep15.idle, ep15.tears, ep15.sob
BEAM, WINK, WIDE, SNUG = ep17.BEAM, ep17.WINK, ep17.WIDE, ep17.SNUG
LOVE = ep18.LOVE
reik, hide, hearts = ep18.reik, ep18.hide, ep18.hearts
vis, shards, WIN_HIT = ep14.vis, ep14.shards, ep14.WIN_HIT
D21 = os.path.join(lib.SCRATCH, "ep21", "decals")
D11 = ep11.D11

sys.path.insert(0, _HERE)
from semi_genius import SemiGenius, phone, HIPS_Z  # noqa: E402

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
SCREEN_BLUE = (0.6, 0.8, 1.0)
SQUINT = dict(DEADPAN, eyeSquintLeft=0.9, eyeSquintRight=0.9, browDownLeft=0.8, browDownRight=0.8)


def fwd(rz):
    """Facing vector of a character turned rz degrees (0 = facing -Y)."""
    a = math.radians(rz)
    return Vector((math.sin(a), -math.cos(a), 0.0))


def left_of(rz):
    f = fwd(rz)
    return Vector((-f.y, f.x, 0.0))


def front_cam(ch_head, rz, dist, side=0.0, dz=0.0):
    return ch_head + fwd(rz) * dist + left_of(rz) * side + Vector((0, 0, dz))


# ============================================================================ cast
def you_char(loc=(0, 0, 0), rot_z=0.0, sd=True):
    """You, in your shirt and tie (the existing 'you' file)."""
    return load_char("you", loc, rot_z=rot_z, subdiv=sd, tag="you")


def semi(loc=(0, 0, 0), rot_z=0.0, n=120, idle_on=True, name="semi"):
    sg = SemiGenius(loc, rot_z=rot_z, name=name)
    if idle_on:
        sg.idle(n)
    else:
        sg.blink([b for b in range(30, n, 55)])
    return sg


def larry_plain(loc=(0, 0, 0), rot_z=0.0, sd=True):
    return ep14.larry_char(loc, rot_z=rot_z, sd=sd, dress=False)


def larry_bride(loc=(0, 0, 0), rot_z=0.0, sd=True):
    return ep14.larry_char(loc, rot_z=rot_z, sd=sd, dress=True)


def bodyguard(loc=(0, 0, 0), rot_z=0.0, sd=True):
    bg = load_char("bodyguard", loc, rot_z=rot_z, subdiv=sd, tag="bodyguard")
    bg.rig.scale = (1.12, 1.12, 1.12)
    return bg


def minister(loc=(0, 0, 0), rot_z=0.0, sd=True):
    """The old minister: the old man in a costume - his tee tinted black, a long black robe from the waist down (a prop,
    like episode 14's wedding skirt) and a white collar tab (episode 14's priest collar)."""
    m = load_char("you_old", loc, rot_z=rot_z, subdiv=sd, tag="minister")
    blackm = mat_flat("robe21", (0.018, 0.018, 0.022), rough=0.8)
    m.set_color("t-shirt", (0.018, 0.018, 0.022))
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.38, radius2=0.2, depth=1.0, location=(0, 0, 0))
    rb = bpy.context.object; rb.name = "robe21"; rb.data.materials.append(blackm); bpy.ops.object.shade_smooth()
    on_bone(m, rb, "Hips", (0.0, -0.42, 0.0), rot=(-90, 0, 0))
    col = box("collar21", (0.05, 0.012, 0.035), (0, 0, 0), mat_flat("collar21m", (1, 1, 1), rough=0.4))
    on_bone(m, col, "Neck1", (0.0, 0.02, 0.065), rot=(-90, 0, 0))
    return m


def camcorder(name="camcorder"):
    """A little camcorder, lens toward -Y, origin at the middle of the body."""
    root = empty(name)
    dark = mat_flat("cam21", (0.08, 0.08, 0.09), rough=0.4)
    box(f"{name}_body", (0.1, 0.2, 0.11), (0, 0, 0), dark, bevel=0.01).parent = root
    cylinder(f"{name}_lens", 0.035, 0.08, (0, -0.13, 0.01), mat_flat("camlens21", (0.02, 0.02, 0.03), metal=0.6, rough=0.15),
             rot=(90, 0, 0), verts=16).parent = root
    box(f"{name}_screen", (0.012, 0.09, 0.06), (0.06, 0.02, 0.01), mat_flat("camscr21", (0.1, 0.2, 0.3), emit=(0.3, 0.5, 0.8), emit_strength=1.0)).parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.01, location=(0.03, -0.08, 0.06))
    rl = bpy.context.object; rl.data.materials.append(mat_flat("camrec21", (1, 0.1, 0.1), emit=(1, 0.1, 0.1), emit_strength=3)); rl.parent = root
    return root


def darken(mat_name, k):
    """Multiply a material's base colour by k (a too-bright set piece under this episode's lights)."""
    m = bpy.data.materials.get(mat_name)
    if not m or not m.use_nodes:
        return
    nt = m.node_tree
    b = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)
    if b is None:
        return
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    mix.inputs[7].default_value = (k, k, k * 1.08, 1)
    if b.inputs["Base Color"].links:
        nt.links.new(b.inputs["Base Color"].links[0].from_socket, mix.inputs[6])
    else:
        mix.inputs[6].default_value = b.inputs["Base Color"].default_value
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])


def card(name, img, w, loc, rot=(90, 0, 0), emit=0.0):
    return decal(name, f"{D21}/{img}", w, loc, rot=rot, emit=emit, rough=1.0)


def dragged(ch, n, start, rot_z, v, lean=-14.0, wobble=3.0):
    """Someone being towed along: a standing pose leaning back about the floor, slid along its heading at speed v."""
    ch.rig.location = Vector(start); ch.rig.rotation_euler = (0, 0, math.radians(rot_z))
    ch.hold("137_28", 3700)
    piv = rocker(ch, at="floor")
    rock(piv, [(f, lean + wobble * math.sin(f * 0.45)) for f in range(1, n + 1, 3)])
    yaw = bpy.data.objects[f"yaw_{ch.name}"]
    p0 = yaw.location.copy()
    key_loc(yaw, 1, p0, interp="LINEAR"); key_loc(yaw, n, p0 + fwd(rot_z) * v * (n - 1), interp="LINEAR")
    return piv


def wave(ch, n, side="Right", lift=0.1, out=0.32, every=6, f0=1, name=None):
    """A hand waving beside the head (head position from frame 1)."""
    rz = math.degrees(ch.rig.matrix_world.to_euler().z)
    hd = head(ch)
    sv = left_of(rz) * (out if side == "Left" else -out)
    w = empty(name or f"wave_{ch.name}")
    for i, f in enumerate(range(f0, n + 1, every)):
        key_loc(w, f, hd + sv * (1.25 if i % 2 else 0.9) + fwd(rz) * 0.1 + Vector((0, 0, lift)))
    hand_ik(ch, side, w)
    return w


def dive_matrix():
    """Head toward +X, face down: the orientation of a dive out of the right-hand window."""
    return Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))).to_euler("XYZ")


def car_with_us(n, sd=True, sg_light=True):
    """Your blue family car (episode 6), windows down: you at the wheel, Semi Genius in the passenger seat."""
    car = ep6.Car("family", "family", (0.08, 0.3, 0.72), windows_down=True)
    you = you_char(sd=sd)
    car.seat_char(you, 0, hands="wheel")
    x, y, ztop = car.seats[1]
    sg = semi((x + 0.02, y, 0), rot_z=90, n=n, idle_on=False)
    s = 0.84                                                              # a little smaller: his head clears the roof
    sg.root.scale = (s, s, s)
    sg.root.location = (x + 0.02, y, ztop + 0.06 - HIPS_Z * s)
    sg.root.parent = car.root
    for side in ("L", "R"):
        sg.rot(sg.leg[side], 1, (-85, 0, 0)); sg.rot(sg.knee[side], 1, (82, 0, 0))
    sg.rot(sg.torso, 1, (-8, 0, 0))
    sg.bulb.location = sg.hc + Vector((0.3, 0.0, 0.12))
    sg.light(1, sg_light)
    return car, you, sg


# ============================================================================ sets
def graveyard():
    """A graveyard at midnight: moonlit grass, rows of old headstones and crosses either side of a dirt path, the head
    stone you hide behind (centre, y 3.85), a tall tombstone Larry hides behind (1.95, 5.45), an iron fence with an open
    gate at y = -1.2, bare trees, moon and stars (episode 9's night sky)."""
    ep9.night_sky(moon_loc=(-26, 70, 30), stars=200, seed=21)
    sun(energy=0.9, rot=(55, 0, -140), color=(0.55, 0.65, 1.0))
    area("moonfill21", (-5, -6, 6), (0, 3, 1), energy=900, size=6, color=(0.45, 0.55, 1.0))
    area("backfill21", (3, 12, 5), (0, 3, 1), energy=500, size=6, color=(0.4, 0.5, 1.0))
    plane("gground", (80, 80), (0, 10, 0), mat_tex("gground21", "leafy_grass", scale=1.0, tint=(0.3, 0.4, 0.26)), uv_scale=0.4)
    plane("gpath", (1.7, 16), (0, 3.0, 0.006), mat_tex("gpath21", "coast_sand_01", scale=1.0, tint=(0.4, 0.35, 0.3)), uv_scale=0.6)
    stone = mat_tex("gstone21", "concrete_floor_02", scale=1.0, tint=(0.62, 0.62, 0.64))
    r = random.Random(21)
    for row, y in enumerate((2.0, 3.6, 6.4, 8.0, 9.6)):
        for col, x in enumerate((-4.3, -2.9, -1.6, 1.6, 2.95, 4.3)):
            if (row, col) in ((2, 3), (2, 4)):
                continue
            h = r.uniform(0.6, 1.0)
            rz = r.uniform(-8, 8)
            if r.random() < 0.3:
                box(f"cross{row}{col}a", (0.12, 0.12, h + 0.3), (x, y, (h + 0.3) / 2), stone, rot=(0, r.uniform(-6, 6), rz))
                box(f"cross{row}{col}b", (0.5, 0.12, 0.12), (x, y, h * 0.78), stone, rot=(0, 0, rz))
            else:
                box(f"stone{row}{col}", (0.55, 0.16, h), (x, y, h / 2), stone, rot=(r.uniform(-5, 5), r.uniform(-4, 4), rz), bevel=0.03)
                cylinder(f"stonetop{row}{col}", 0.275, 0.16, (x, y, h), stone, rot=(90, 0, rz), verts=20)
    for k, (x, y, h, cross) in enumerate(((-1.2, -0.4, 0.8, False), (1.4, -0.5, 0.9, True), (-2.1, 0.7, 0.7, False),
                                          (2.1, 0.75, 0.85, False))):           # graves near the gate
        rz = r.uniform(-8, 8)
        if cross:
            box(f"gcross{k}a", (0.12, 0.12, h + 0.3), (x, y, (h + 0.3) / 2), stone, rot=(0, 3, rz))
            box(f"gcross{k}b", (0.5, 0.12, 0.12), (x, y, h * 0.78), stone, rot=(0, 0, rz))
        else:
            box(f"gstone{k}", (0.55, 0.16, h), (x, y, h / 2), stone, rot=(r.uniform(-5, 5), 0, rz), bevel=0.03)
            cylinder(f"gstonetop{k}", 0.275, 0.16, (x, y, h), stone, rot=(90, 0, rz), verts=20)
    box("tomb_big", (1.35, 0.5, 2.15), (1.95, 5.45, 1.075), stone, bevel=0.04)
    box("tomb_cap", (1.55, 0.66, 0.18), (1.95, 5.45, 2.24), stone, bevel=0.03)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.5, depth=0.6, location=(1.95, 5.45, 2.63))
    bpy.context.object.data.materials.append(stone)
    box("head_stone", (0.9, 0.3, 1.2), (0.0, 3.85, 0.6), stone, bevel=0.04)
    cylinder("head_stone_top", 0.45, 0.3, (0.0, 3.85, 1.2), stone, rot=(90, 0, 0), verts=28)
    iron = mat_flat("iron21", (0.05, 0.05, 0.06), metal=0.7, rough=0.4)
    for k in range(-40, 41):
        x = k * 0.25
        if abs(x) < 1.0:
            continue
        cylinder(f"bar{k}", 0.015, 1.6, (x, -1.2, 0.8), iron, verts=6)
    for nm, z in (("top", 1.5), ("low", 0.3)):
        for s in (-1, 1):
            box(f"rail_{nm}{s}", (9.0, 0.04, 0.04), (s * 5.5, -1.2, z), iron)
    for s in (-1, 1):
        cylinder(f"gatepost{s}", 0.08, 2.1, (s * 1.05, -1.2, 1.05), stone, verts=12)
    ep6.tree_at((-6.5, 7.0, 0), k=0, s=1.1, rz=0.3); ep6.tree_at((6.0, 9.0, 0), k=1, s=1.0, rz=1.4)
    ep6.tree_at((-7.5, -4.0, 0), k=2, s=1.0, rz=2.0)
    point("lantern21", (-1.5, 4.8, 1.3), energy=45, color=WARM, radius=0.1, shadow=True)


SPOT = Vector((0.0, 4.6, 0.0))       # the graveyard "altar": just behind the head stone


def wedding_spot(n, sd=True, you_on=True, sg_on=True, mi_on=True):
    """Behind the head stone: the minister facing -Y, you and Semi Genius facing him (+Y)."""
    graveyard()
    out = {}
    if mi_on:
        mi = minister((SPOT.x, SPOT.y + 0.7, 0), rot_z=0, sd=sd)
        idle(mi, n); face(mi, 1, SQUINT)
        out["mi"] = mi
    if you_on:
        you = you_char((SPOT.x - 0.35, SPOT.y, 0), rot_z=180, sd=sd)
        idle(you, n)
        out["you"] = you
    if sg_on:
        out["sg"] = semi((SPOT.x + 0.45, SPOT.y, 0), rot_z=180, n=n)
    return out


def meat_truck(loc=(0.0, -5.2), yaw=0.0):
    """Episode 9's truck as Big Tony's meat truck: the body painted white, BIG TONY'S FRESH MEATS on both sides."""
    root, wheels = ep9.garbage_truck("meattruck")
    m = bpy.data.materials.get("gt_green")
    if m:
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.92, 0.92, 0.9, 1)
    hide("meattruck_panelR", "meattruck_panelL")
    for nm, y, rz in (("R", -1.268, 0), ("L", 1.268, 180)):
        card(f"meats{nm}", "tonys_meats.png", 4.1, (-0.2, y, 2.15), rot=(90, 0, rz)).parent = root
    root.location = (loc[0], loc[1], 0); root.rotation_euler = (0, 0, math.radians(yaw))
    return root, wheels


def truck_inside():
    """The cold back of the meat truck: white panels, a steel floor, hams hanging from a rail."""
    world_color((0.05, 0.06, 0.08), 0.3)
    wall = mat_flat("fridge21", (0.32, 0.36, 0.4), rough=0.6)
    plane("tr_floor", (5, 2.5), (0, 0, 0), mat_flat("trfloor21", (0.5, 0.52, 0.55), metal=0.6, rough=0.35))
    box("tr_left", (5, 0.06, 2.5), (0, 1.25, 1.25), wall)
    box("tr_right", (5, 0.06, 2.5), (0, -1.25, 1.25), wall)
    box("tr_front", (0.06, 2.5, 2.5), (2.5, 0, 1.25), wall)
    plane("tr_ceil", (5, 2.5), (0, 0, 2.5), wall, rot=(180, 0, 0))
    steel = mat_flat("trrail21", (0.6, 0.6, 0.62), metal=0.9, rough=0.3)
    meat = mat_flat("ham21", (0.42, 0.09, 0.07), rough=0.5)
    fat = mat_flat("hamfat21", (0.95, 0.88, 0.8), rough=0.6)
    for s in (-1, 1):
        box(f"rail21{s}", (4.6, 0.04, 0.04), (0, s * 0.85, 2.3), steel)
        for k, x in enumerate((-1.6, -0.5, 0.9, 1.9)):
            cylinder(f"hook{s}{k}", 0.008, 0.3, (x, s * 0.85, 2.15), steel, verts=6)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.2, location=(x, s * 0.85, 1.75))
            h = bpy.context.object; h.scale = (0.8, 0.8, 1.45); h.data.materials.append(meat); bpy.ops.object.shade_smooth()
            cylinder(f"hambone{s}{k}", 0.035, 0.14, (x, s * 0.85, 2.05), fat, verts=10)
    area("trlight", (0, 0, 2.45), (0, 0, 0), energy=90, size=1.2, color=(0.8, 0.9, 1.0), shadow=True)
    point("trdoor", (-3.2, 0, 1.6), energy=60, color=(1.0, 0.95, 0.85), radius=0.4)


def dale_lair(n, screen):
    """Dale's server room (episode 2): Dale behind his monitors, typing, the middle screen showing what he's done."""
    ep2.it_set()
    card("scr21", screen, 0.46, (0.0, 0.727, 1.08), emit=1.4)
    box("kbd21", (0.45, 0.15, 0.02), (0, 0.95, 0.8), mat_flat("kbd21m", (0.05, 0.05, 0.06)))
    plane("deskmat21", (1.9, 0.9), (0, 0.625, 0.79), mat_flat("deskmat21m", (0.025, 0.025, 0.03), rough=0.9))    # glare off
    darken("metal_office_desk", 0.3)
    for nm, e in (("key", 110), ("rim", 200), ("monglow", 220)):
        lt = bpy.data.objects.get(nm)
        if lt and lt.type == "LIGHT":
            lt.data.energy = e
    area("hackglow21", (0.0, 0.98, 1.08), (0.0, 1.38, 1.62), energy=45, size=0.5, color=(0.35, 0.7, 1.0))
    dale = dale_char((0.0, 1.38, 0), rot_z=0)
    idle(dale, n)
    for side, dx in (("Left", 0.13), ("Right", -0.13)):                    # facing -Y: left is +X
        t = empty(f"type_{side}")
        for i, f in enumerate(range(1, n + 1, 3)):
            key_loc(t, f, (dx, 0.98, 0.85 + (0.025 if (i + (side == "Left")) % 2 else 0.0)))
        hand_ik(dale, side, t)
    face(dale, 1, CREEPY_ENJOY); blink(dale, [n // 2])
    return dale


# ============================================================================ SHOTS: the plan
@shot
def sh01():
    """You're F***ING sick of LARRY and DALE. - on your lawn: you, fuming; Larry and Dale right behind you, waving."""
    n = frames_of("sh01")
    closeup()
    ep19.suburb()
    you = you_char((0.9, 0.3, 0), rot_z=0)
    idle(you, n)
    face(you, 1, RAGE); blink(you, [40])
    lar = larry_plain((0.15, 1.6, 0), rot_z=10, sd=False)
    dal = dale_char((-0.65, 1.9, 0), rot_z=-10, sd=False)
    for ch in (lar, dal):
        idle(ch, n)
        wave(ch, n, side="Right")
        face(ch, 1, CREEPY)
    cam = Cam(lens=30, loc=(1.15, -2.6, 1.55), target=(0.35, 1.0, 1.3))
    cam.key(1, loc=(1.15, -2.6, 1.55)); cam.key(n, loc=(1.1, -2.3, 1.52))
    face_light(cam, energy=14, size=1.2)
    return n


@shot
def sh02():
    """So you marry Semi Genius. - on the lawn you shake hands with him: done deal."""
    n = frames_of("sh02")
    closeup()
    ep19.suburb()
    you = you_char((0.12, 0.4, 0), rot_z=90)
    idle(you, n)
    face(you, 1, SMILE)
    sg = semi((1.12, 0.4, 0), rot_z=-90, n=n)
    for i, f in enumerate(range(1, n + 1, 5)):
        sg.rot(sg.arm["R"], f, (-58 if i % 2 else -48, 0, 0)); sg.rot(sg.elbow["R"], f, (-22, 0, 0))
    sg.light(1, False); sg.light(14, True)
    grip = empty("shake02")
    on_bone_obj = sg.hand["R"]
    grip.parent = on_bone_obj; grip.location = (0, 0.0, -0.06)
    hand_ik(you, "Right", grip)                                               # facing +X: right is -Y
    cam = Cam(lens=32, loc=(0.62, -2.2, 1.5), target=(0.62, 0.4, 1.42))
    cam.key(1, loc=(0.62, -2.2, 1.5)); cam.key(n, loc=(0.62, -1.95, 1.48))
    face_light(cam, energy=14, size=1.2)
    return n


@shot
def sh03():
    """A guy with over 100K followers - Semi Genius shoves his phone at us: SEMI GENIUS, 100K followers."""
    n = frames_of("sh03")
    closeup()
    ep19.suburb()
    sg = semi((0.6, 0.6, 0), rot_z=0, n=n)
    sg.rot(sg.arm["R"], 1, (-100, 12, 0)); sg.rot(sg.elbow["R"], 1, (-8, 0, 0))     # phone up at us, beside his face
    ph = phone("ph03", f"{D21}/phone_profile.png"); ph.parent = sg.hand["R"]
    ph.location = (0, 0, -0.11); ph.rotation_euler = (math.radians(108), 0, 0)
    ph.scale = (1.5, 1.5, 1.5)
    sg.light(1, True)
    cam = Cam(lens=30, loc=(0.42, -0.62, 1.5), target=(0.45, 0.35, 1.5))
    cam.key(1, loc=(0.42, -0.62, 1.5)); cam.key(n, loc=(0.42, -0.5, 1.5))
    return n


@shot
def sh04():
    """who genuinely thinks he's the smartest man alive - one finger to the sky, chin up, bulb blazing."""
    n = frames_of("sh04")
    closeup()
    ep19.suburb()
    sg = semi((0.6, 0.6, 0), rot_z=10, n=n, idle_on=False)
    sg.rot(sg.arm["R"], 1, (0, 0, 0)); sg.rot(sg.arm["R"], 9, (-168, 8, 0)); sg.rot(sg.arm["R"], n, (-170, 8, 0))
    sg.rot(sg.head, 1, (0, 0, 0)); sg.rot(sg.head, 9, (-12, 0, 0)); sg.rot(sg.head, n, (-13, 0, 4))
    sg.rot(sg.torso, 1, (0, 0, 0)); sg.rot(sg.torso, 9, (-4, 0, 0))
    sg.light(1, False); sg.light(10, True)
    cam = Cam(lens=28, loc=(1.0, -1.7, 1.15), target=(0.6, 0.6, 1.6))
    cam.key(1, loc=(1.0, -1.7, 1.15)); cam.key(n, loc=(0.95, -1.5, 1.13))
    return n


@shot
def sh05():
    """IQ of a WET BRICK. - Semi Genius beside a dripping wet brick on a pedestal, labelled IQ; the bulb flickers out."""
    n = frames_of("sh05")
    closeup()
    ep19.suburb()
    PH = 1.25
    box("pedestal21", (0.36, 0.36, PH), (0.0, 0.6, PH / 2), mat_flat("pedestal21", (0.92, 0.92, 0.9), rough=0.6))
    box("brick21", (0.34, 0.16, 0.11), (0.0, 0.6, PH + 0.055), mat_tex("brick21", "brick_wall_02", scale=4.0), uv_scale=4.0)
    wet = mat_flat("water21", (0.5, 0.75, 1.0), rough=0.05, alpha=0.7)
    cylinder("puddle21", 0.17, 0.004, (0.0, 0.6, PH + 0.002), wet, verts=24)
    r = random.Random(5)
    for k in range(7):
        x = r.uniform(-0.1, 0.1); y = 0.6 + r.choice((-1, 1)) * 0.185
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012, location=(x, y, PH))
        d = bpy.context.object; d.data.materials.append(wet); d.scale = (1, 1, 1.6)
        f0 = 1 + k * 7
        key_loc(d, 1, (x, y, PH), interp="CONSTANT"); key_loc(d, f0, (x, y, PH), interp="LINEAR")
        key_loc(d, f0 + 12, (x, y, 0.01), interp="CONSTANT")
    card("iqsign21", "iq_sign.png", 0.3, (0.0, 0.415, PH - 0.3), rot=(90, 0, 0))
    sg = semi((0.6, 0.6, 0), rot_z=-15, n=n, idle_on=False)
    sg.rot(sg.head, 1, (0, 0, 0)); sg.rot(sg.head, 12, (6, 0, 22)); sg.rot(sg.head, n, (6, 0, 25))
    sg.rot(sg.arm["L"], 1, (0, 0, 0)); sg.rot(sg.arm["L"], 12, (-30, 0, 0)); sg.rot(sg.elbow["L"], 12, (-35, 0, 0))
    sg.light(1, True); sg.light(16, False); sg.light(19, True); sg.light(22, False)
    cam = Cam(lens=30, loc=(0.28, -1.35, 1.45), target=(0.3, 0.6, 1.38))
    cam.key(1, loc=(0.28, -1.35, 1.45)); cam.key(n, loc=(0.28, -1.2, 1.44))
    return n


# ============================================================================ SHOTS: the church
@shot
def sh06():
    """You book a church - flowers and candles: you and Semi Genius at the altar, hand in hand."""
    n = frames_of("sh06")
    closeup()
    ep14.church()
    you = you_char((-0.42, 1.5, 0), rot_z=90, sd=False)
    idle(you, n); face(you, 1, SMILE)
    sg = semi((0.42, 1.5, 0), rot_z=-90, n=n)
    cam = Cam(lens=30, loc=(0.25, -3.4, 1.65), target=(0.0, 1.5, 1.35))
    cam.key(1, loc=(0.25, -3.4, 1.65)); cam.key(n, loc=(0.22, -3.0, 1.62))
    return n


@shot
def sh07():
    """and hire a MASSIVE bodyguard. - at the church doors, arms folded: the biggest man you've ever seen."""
    n = frames_of("sh07")
    closeup()
    ep14.church()
    bg = bodyguard((0.0, -9.4, 0), rot_z=180)
    idle(bg, n)
    hp = bg.world("Hips", frame=1)
    for side, dx in (("Left", 0.05), ("Right", -0.05)):                    # facing +Y: left is -X
        hold(bg, side, hp + Vector((dx, 0.24, -0.08)), name=f"clasp_{side}")
    face(bg, 1, STERN)
    cam = Cam(lens=24, loc=(0.75, -7.4, 0.75), target=(0.12, -9.4, 1.7))
    cam.key(1, loc=(0.75, -7.4, 0.75)); cam.key(n, loc=(0.7, -7.65, 0.75))
    face_light(cam, energy=14, size=1.2)
    return n


def sg_church(n, idle_on=False):
    ep14.church()
    bpy.context.scene.view_settings.exposure = -0.7          # close under the altar light: flat colours wash out
    return semi((0.3, 1.5, 0), rot_z=0, n=n, idle_on=idle_on)


def sg_close_cam(n, sg, lens=34, dist=1.2, side=0.12, dz=0.05, push=0.15, light=None):
    hp = sg.head_world()
    rz = math.degrees(sg.root.rotation_euler.z)
    c0 = front_cam(hp, rz, dist, side, dz); c1 = front_cam(hp, rz, dist - push, side, dz)
    cam = Cam(lens=lens, loc=tuple(c0), target=tuple(hp + Vector((0, 0, -0.04))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    if light:
        face_light(cam, **light)
    return cam


@shot
def sh08():
    """GENIUS! - close on Semi Genius at the altar: his bulb lights up."""
    n = frames_of("sh08")
    sg = sg_church(n)
    sg.light(1, False); sg.light(5, True)
    sg.rot(sg.head, 1, (0, 0, 0)); sg.rot(sg.head, 6, (-8, 0, -8))
    sg_close_cam(n, sg, lens=34, dist=1.1)
    return n


@shot
def sh09():
    """Semi Genius nods... - slowly, wisely."""
    n = frames_of("sh09")
    sg = sg_church(n)
    for i, f in enumerate(range(1, n + 1, 11)):
        sg.rot(sg.head, f, (14 if i % 2 else 0, 0, 0))
    sg.light(1, True)
    sg_close_cam(n, sg, lens=32, dist=1.5)
    return n


@shot
def sh10():
    """"This plan is F***-PROOF." - chest out, chopping the air with his hand."""
    n = frames_of("sh10")
    sg = sg_church(n)
    sg.talk(2, n - 4)
    for i, f in enumerate(range(1, n + 1, 8)):
        sg.rot(sg.arm["R"], f, (-62 if i % 2 else -42, 12, 0)); sg.rot(sg.elbow["R"], f, (-55, 0, 0))
    sg.rot(sg.torso, 1, (-5, 0, 0)); sg.rot(sg.head, 1, (-6, 0, 0))
    sg.light(1, True)
    sg_close_cam(n, sg, lens=30, dist=1.7, side=0.2)
    return n


@shot
def sh11():
    """"EXCEPT... I forgot the rings." - he pats every pocket; the bulb flickers out."""
    n = frames_of("sh11")
    sg = sg_church(n)
    sg.talk(14, n - 6)
    sg.pat_pockets(8, n)
    sg.rot(sg.head, 1, (0, 0, 0)); sg.rot(sg.head, 10, (18, 0, 0)); sg.rot(sg.head, n, (20, 0, 6))
    sg.light(1, True); sg.light(10, False); sg.light(13, True); sg.light(16, False)
    sg_close_cam(n, sg, lens=30, dist=1.7, side=0.2)
    return n


@shot
def sh12():
    """Larry offers your bodyguard a DENTAL PLAN - by the doors: Larry holds out the brochure; the giant melts."""
    n = frames_of("sh12")
    closeup()
    ep14.church()
    bg = bodyguard((0.45, -8.9, 0), rot_z=-90)
    idle(bg, n)
    lar = larry_plain((-0.45, -8.9, 0), rot_z=90)
    idle(lar, n)
    br = card("dental21", "dental_plan.png", 0.3, (-0.02, -8.98, 1.28), rot=(90, 0, 135))
    hold(lar, "Right", (-0.1, -9.02, 1.12), name="larry_br")                # facing +X: right is -Y
    t = empty("bg_br")
    key_loc(t, 1, (0.3, -8.8, 1.0)); key_loc(t, 14, (0.08, -8.98, 1.12)); key_loc(t, n, (0.08, -8.98, 1.13))
    hand_ik(bg, "Left", t)                                                    # facing -X: left is -Y
    face(lar, 1, GRIN); face(bg, 1, STERN); face(bg, 16, BEAM)
    cam = Cam(lens=28, loc=(-0.05, -5.7, 1.5), target=(0.0, -8.9, 1.45))
    cam.key(1, loc=(-0.05, -5.7, 1.5)); cam.key(n, loc=(-0.05, -6.0, 1.5))
    face_light(cam, energy=12, size=1.2)
    return n


@shot
def sh13():
    """and now he's dragging YOU down the aisle. - the giant marches up the aisle towing you, heels digging in."""
    n = frames_of("sh13")
    closeup()
    ep14.church()
    bg = bodyguard((0.15, -8.2, 0), rot_z=180)
    bg.clip("07_01", **src(n, 60, speed=0.8, in_place=False))
    v = (bg.world("Hips", frame=n) - bg.world("Hips", frame=1)).length / (n - 1)
    face(bg, 1, BEAM)
    you = you_char()
    dragged(you, n, (-0.42, -8.75, 0), 180, v, lean=-15.0)
    grip = empty("grip13")
    on_bone(bg, grip, "LeftHand", (0.0, 0.08, 0.0), rot=(0, 0, 0))
    hand_ik(you, "Right", grip)
    face(you, 1, SCREAM)
    cam = Cam(lens=32, loc=(0.3, 0.9, 1.65), target=(-0.1, -5.5, 1.2))
    cam.key(1, loc=(0.3, 0.9, 1.65)); cam.key(n, loc=(0.3, 0.75, 1.65))
    face_light(cam, energy=12, size=1.2)
    return n


@shot
def sh14():
    """You dive out the WINDOW - you and Semi Genius fly headfirst through the stained glass."""
    n = frames_of("sh14")
    closeup()
    smash = 14
    ep14.church(doors_open=(0, 1), broken_window=smash)
    you = you_char()
    you.tpose()
    root = empty("dive_you", (2.1, -3.7, 1.5))
    you.rig.parent = root; you.rig.location = (0, 0, -1.0); you.rig.rotation_euler = (0, 0, 0)
    eu = dive_matrix()
    win = Vector(WIN_HIT)
    for f in range(1, smash + 3):
        u = (f - 1) / (smash - 1)
        p = Vector((2.1, -3.7, 1.5)).lerp(win + Vector((0.6, 0, 0.0)), u) + Vector((0, 0, 0.5 * 4 * u * (1 - u)))
        key_loc(root, f, p, interp="LINEAR")
        key_rot(root, f, (math.degrees(eu.x) + 25 * u, math.degrees(eu.y), math.degrees(eu.z)), interp="LINEAR")
    vis(root, f_off=smash + 2)
    face(you, 1, DETERMINED)
    sg = semi((0, 0, 0), rot_z=0, n=n, idle_on=False)
    for side in ("L", "R"):
        sg.rot(sg.arm[side], 1, (-172, 0, 0))
    s0, s_hit = 1, smash + 6
    for f in range(1, s_hit + 3):
        u = max(0.0, (f - s0) / (s_hit - s0))
        c = Vector((1.9, -3.0, 2.0)).lerp(win + Vector((0.5, 0.15, -0.15)), u) + Vector((0, 0, 0.4 * 4 * u * (1 - u)))
        key_loc(sg.root, f, c - Vector((0.95, 0, 0)), interp="LINEAR")
        key_rot(sg.root, f, (math.degrees(eu.x), math.degrees(eu.y), math.degrees(eu.z)), interp="LINEAR")
    vis(sg.root, f_off=s_hit + 2)
    sg.light(1, True)
    shards(WIN_HIT, (1, 0, 0.3), smash, n, count=40)
    shards(WIN_HIT, (-1, 0, 0.2), smash, n, count=16, seed=8, speed=0.08, name="shardin")
    cam = Cam(lens=26, loc=(0.4, -1.0, 2.0), target=(3.6, -3.6, 2.4))
    cam.key(1, loc=(0.4, -1.0, 2.0)); cam.key(n, loc=(0.6, -1.25, 2.05))
    cam.shake(smash, smash + 8, amp=0.03, freq=0.6)
    return n


# ============================================================================ SHOTS: the car
@shot
def sh15():
    """and floor it. - your car tearing down the street, you at the wheel, Semi Genius riding shotgun."""
    n = frames_of("sh15")
    closeup()
    ep19.suburb()
    car, you, sg = car_with_us(n)
    car.drive([(1, (-14.0, -4.9), 0), (n, (-14.0 + 0.45 * (n - 1), -4.9), 0)])
    face(you, 1, DETERMINED)
    cam = Cam(lens=26, loc=(0, 0, 0), target=(0, 0, 0))
    cam.cam.parent = car.root; cam.tgt.parent = car.root
    cam.cam.location = (2.0, 1.7, 1.58); cam.tgt.location = (-0.1, 0.0, 1.1)
    face_light(cam, energy=10, size=1.0)
    return n


@shot
def sh16():
    """GENIUS! - through the windscreen: you grinning at the wheel, his bulb blazing beside you."""
    n = frames_of("sh16")
    closeup()
    ep19.suburb()
    car, you, sg = car_with_us(n, sg_light=False)
    sg.light(4, True)
    car.drive([(1, (0.0, -4.9), 0), (n, (0.45 * (n - 1), -4.9), 0)])
    face(you, 1, BEAM)
    cam = Cam(lens=32, loc=(0, 0, 0), target=(0, 0, 0))
    cam.cam.parent = car.root; cam.tgt.parent = car.root
    cam.cam.location = (2.0, 0.05, 1.7); cam.tgt.location = (-0.2, 0.0, 1.18)
    face_light(cam, energy=10, size=1.0)
    return n


@shot
def sh17():
    """EXCEPT Dale wrote your car's firmware. - his dark server room: DESTINATION: CHURCH. Dale grins over the screens."""
    n = frames_of("sh17")
    closeup()
    dale_lair(n, "screen_car.png")
    cam = Cam(lens=30, loc=(0.2, -0.75, 1.22), target=(0.0, 1.0, 1.35))
    cam.key(1, loc=(0.2, -0.75, 1.22)); cam.key(n, loc=(0.15, -0.6, 1.22))
    return n


def uturn_keys(n, x0=-9.0, y0=-4.9, y1=-8.1, speed=0.32, every=2):
    """Straight along +X, a right-hand U-turn, straight back along -X; (frame, (x, y), yaw) at constant speed."""
    r = abs(y1 - y0) / 2
    xc, yc = 1.5, (y0 + y1) / 2
    l1 = xc - x0
    arc = math.pi * r
    keys = []
    for f in range(1, n + 1, every):
        s = speed * (f - 1)
        if s <= l1:
            keys.append((f, (x0 + s, y0), 0.0))
        elif s <= l1 + arc:
            a = (s - l1) / r
            keys.append((f, (xc + r * math.sin(a), yc + r * math.cos(a)), -math.degrees(a)))
        else:
            keys.append((f, (xc - (s - l1 - arc), y1), -180.0))
    return keys


@shot
def sh18():
    """It drives your A** straight back to the church. - your car swings a U-turn all by itself, you screaming."""
    n = frames_of("sh18")
    closeup()
    ep19.suburb()
    car, you, sg = car_with_us(n, sg_light=False)
    car.drive(uturn_keys(n, x0=-3.0, speed=0.22))
    face(you, 1, SCREAM)
    for side, dy in (("Left", 0.28), ("Right", -0.28)):                     # hands off the wheel, up in panic
        t = empty(f"panic_{side}"); t.parent = car.root
        t.location = (car.seats[0][0] + 0.2, car.seats[0][1] + dy, 1.45)
        reik(you, side, t)
    cam = Cam(lens=22, loc=(0.0, 2.2, 6.5), target=(0.6, -6.6, 0.4))
    cam.key(1, loc=(0.0, 2.2, 6.5), target=(0.6, -6.6, 0.4)); cam.key(40, target=(0.6, -6.6, 0.4))
    cam.key(n, loc=(-1.2, 2.0, 6.3), target=(-3.2, -7.2, 0.4))
    return n


# ============================================================================ SHOTS: the butcher
@shot
def sh19():
    """So you pay the BUTCHER to smuggle you out. - behind Big Tony's meat truck: cash changes hands."""
    n = frames_of("sh19")
    closeup()
    ep19.suburb()
    meat_truck((0.0, -5.2))
    bu = load_char("butcher", (-0.75, -3.3, 0), rot_z=-90, subdiv=True, tag="butcher")
    idle(bu, n)
    you = you_char((-1.6, -3.3, 0), rot_z=90)
    idle(you, n)
    cash = box("cash21", (0.16, 0.003, 0.07), (0, 0, 0), mat_flat("cash21", (0.35, 0.65, 0.35), rough=0.8))
    t = empty("cashhand")
    for f, p in ((1, (-1.4, -3.47, 1.0)), (12, (-1.21, -3.41, 1.08)), (n, (-1.21, -3.41, 1.08))):
        key_loc(t, f, p)
    hand_ik(you, "Right", t)                                                  # facing +X: right is -Y
    cash.parent = t; cash.location = (0.05, 0, -0.03); cash.rotation_euler = (math.radians(90), 0, 0)
    hold(bu, "Left", (-1.07, -3.41, 1.08), name="bu_take")                    # facing -X: left is -Y
    face(bu, 1, SMUG); face(you, 1, DETERMINED)
    sg = semi((-1.95, -2.7, 0), rot_z=40, n=n)
    cam = Cam(lens=24, loc=(-0.85, 0.5, 1.7), target=(-1.05, -3.5, 1.6))
    cam.key(1, loc=(-0.85, 0.5, 1.7)); cam.key(n, loc=(-0.85, 0.25, 1.68))
    face_light(cam, energy=12, size=1.2)
    return n


@shot
def sh20():
    """GENIUS! - hidden in the back of the meat truck among the hams: you and Semi Genius grinning, bulb on."""
    n = frames_of("sh20")
    closeup()
    truck_inside()
    you = you_char((0.4, 0.38, 0), rot_z=-90)
    idle(you, n); face(you, 1, BEAM)
    sg = semi((0.4, -0.42, 0), rot_z=-90, n=n)
    sg.light(1, False); sg.light(4, True)
    cam = Cam(lens=26, loc=(-2.4, -0.1, 1.55), target=(0.4, -0.02, 1.5))
    cam.key(1, loc=(-2.4, -0.1, 1.55)); cam.key(n, loc=(-2.2, -0.1, 1.55))
    face_light(cam, energy=10, size=1.0)
    return n


@shot
def sh21():
    """EXCEPT Larry does the butcher's TAXES. - by the truck: Larry hands Big Tony his tax return. Big Tony nods."""
    n = frames_of("sh21")
    closeup()
    ep19.suburb()
    meat_truck((0.0, -5.2))
    bu = load_char("butcher", (-0.75, -3.3, 0), rot_z=-90, subdiv=True, tag="butcher")
    idle(bu, n)
    lar = larry_plain((-1.6, -3.3, 0), rot_z=90)
    idle(lar, n)
    card("tax21", "tax_return.png", 0.2, (-1.18, -3.47, 1.15), rot=(90, 0, 160))
    hold(lar, "Right", (-1.29, -3.47, 1.06), name="lar_tax")
    hold(bu, "Left", (-1.07, -3.47, 1.08), name="bu_tax")
    look_at(bu, empty("bu_look21", (-1.18, -3.47, 1.2)), 0.5)
    face(lar, 1, GRIN); face(bu, 1, SMUG)
    cam = Cam(lens=24, loc=(-0.75, -0.55, 1.6), target=(-0.9, -3.4, 1.62))
    cam.key(1, loc=(-0.75, -0.55, 1.6)); cam.key(n, loc=(-0.75, -0.8, 1.58))
    face_light(cam, energy=12, size=1.2)
    return n


@shot
def sh22():
    """He dumps you at your MOM'S house, - the truck tips you both out, sailing onto Mom's lawn."""
    n = frames_of("sh22")
    closeup()
    ep11.moms_house()
    meat_truck((1.5, -5.4), yaw=180)
    you = you_char()
    ep17.flung(you, n, 3, n, (4.4, -4.0, 2.4), (2.2, 0.2, 1.2), height=1.2, spin=320.0)
    sg = semi((0, 0, 0), rot_z=0, n=n, idle_on=False)
    for side in ("L", "R"):
        sg.rot(sg.arm[side], 1, (-20, 0, 0)); sg.rot(sg.arm[side], 8, (-150, 0, 0))
        sg.rot(sg.leg[side], 8, (-40 if side == "L" else 20, 0, 0))
    for f in range(1, n + 1, 2):
        u = max(0.0, (f - 6) / (n - 6))
        p = Vector((4.8, -4.6, 1.0)).lerp(Vector((3.3, -0.4, 0.2)), u) + Vector((0, 0, 1.6 * 4 * u * (1 - u)))
        key_loc(sg.root, f, p); key_rot(sg.root, f, (u * 300, u * 40, 0))
    sg.light(1, True); sg.light(18, False)
    face(you, 1, SCREAM)
    cam = Cam(lens=24, loc=(7.6, -6.3, 2.1), target=(2.8, -0.6, 1.5))
    cam.key(1, loc=(7.6, -6.3, 2.1)); cam.key(n, loc=(7.4, -6.0, 2.1))
    return n


@shot
def sh23():
    """where DALE is waiting. - Mom's front door swings open: Dale in his STEPDAD apron, spatula, waving."""
    n = frames_of("sh23")
    closeup()
    h = ep11.moms_house()
    key_rot(h, 1, (0, 0, 0)); key_rot(h, 5, (0, 0, 0)); key_rot(h, 14, (0, 0, 75)); key_rot(h, n, (0, 0, 75))
    dale = ep11.stepdad((0.05, 3.9, 0))
    idle(dale, n)
    wave(dale, n, side="Left", f0=12)
    face(dale, 1, GRIN)
    cam = Cam(lens=32, loc=(0.4, 0.6, 1.55), target=(0.05, 3.9, 1.48))
    cam.key(1, loc=(0.4, 0.6, 1.55)); cam.key(n, loc=(0.35, 0.95, 1.54))
    face_light(cam, energy=12, size=1.2)
    return n


# ============================================================================ SHOTS: the graveyard
@shot
def sh24():
    """So you sprint into a GRAVEYARD at midnight - through the gate, past the headstones."""
    n = frames_of("sh24")
    closeup()
    graveyard()
    you = you_char()
    v = ep9.loop_move(you, n, *ep9.RUN, 16, (-0.45, -6.0, 0), 180)
    end_y = 0.6
    p0 = Vector((-0.45, end_y - v * (n - 1), 0)); p1 = Vector((-0.45, end_y, 0))
    key_loc(you.rig, 1, p0, interp="LINEAR"); key_loc(you.rig, n, p1, interp="LINEAR")
    sg = semi((0, 0, 0), rot_z=180, n=n, idle_on=False)
    sg.walk(n, (0.35, end_y - 1.0 - v * (n - 1), 0), 180, speed=v, period=14, run=True)
    sg.light(1, True)
    face(you, 1, DETERMINED)
    cam = Cam(lens=24, loc=(0.3, 2.8, 1.45), target=(-0.05, -1.5, 1.25))
    cam.key(1, loc=(0.3, 2.8, 1.45)); cam.key(n, loc=(0.3, 3.0, 1.5))
    face_light(cam, energy=30, size=1.2, color=NIGHT)
    return n


@shot
def sh25():
    """and drag an old minister behind a headstone. - you tow the bewildered old man by the wrist; Semi Genius follows."""
    n = frames_of("sh25")
    closeup()
    graveyard()
    you = you_char()
    v = ep9.loop_move(you, n, *ep9.TRUDGE, 40, (-0.8, 1.5, 0), 180)
    face(you, 1, DETERMINED)
    mi = minister()
    dragged(mi, n, (-1.02, 0.85, 0), 180, v, lean=-16.0)
    grip = empty("grip25")
    on_bone(you, grip, "LeftHand", (0.0, 0.08, 0.0), rot=(0, 0, 0))
    hand_ik(mi, "Right", grip)
    face(mi, 1, SHOCK)
    sg = semi((0, 0, 0), rot_z=180, n=n, idle_on=False)
    sg.walk(n, (-0.6, 0.0, 0), 180, speed=v, period=22)
    cam = Cam(lens=26, loc=(-3.3, 2.65, 1.5), target=(-0.9, 1.5, 1.15))         # from the side, between two rows
    cam.key(1, loc=(-3.3, 2.65, 1.5), target=(-0.9, 1.5, 1.15)); cam.key(n, loc=(-3.3, 2.75, 1.5), target=(-0.9, 2.9, 1.15))
    face_light(cam, energy=30, size=1.2, color=NIGHT)
    return n


@shot
def sh26():
    """GENIUS! - behind the head stone: you grinning, out of breath; Semi Genius's bulb lights up."""
    n = frames_of("sh26")
    closeup()
    o = wedding_spot(n, mi_on=False)
    you, sg = o["you"], o["sg"]
    face(you, 1, BEAM)
    sg.light(1, False); sg.light(6, True)
    cam = Cam(lens=30, loc=(0.25, SPOT.y + 2.2, 1.65), target=(0.05, SPOT.y, 1.55))
    cam.key(1, loc=(0.25, SPOT.y + 2.2, 1.65)); cam.key(n, loc=(0.24, SPOT.y + 2.0, 1.64))
    face_light(cam, energy=30, size=1.2, color=NIGHT)
    return n


NIGHT_LIGHT = dict(energy=30, size=1.0, color=NIGHT)


@shot
def sh27():
    """Semi Genius smirks... - close on him: one corner of his mouth goes up."""
    n = frames_of("sh27")
    o = wedding_spot(n, you_on=False, mi_on=False)
    sg = o["sg"]
    m0 = sg.mouth.location.copy()
    key_rot(sg.mouth, 1, (0, 0, 0)); key_rot(sg.mouth, 9, (0, 16, 0))
    key_loc(sg.mouth, 1, m0); key_loc(sg.mouth, 9, m0 + Vector((0.008, 0, 0.007)))
    sg.light(1, False); sg.light(8, True)
    sg_close_cam(n, sg, lens=34, dist=1.35, light=NIGHT_LIGHT)
    return n


@shot
def sh28():
    """"Pure F***ING intellect." - finger to his temple; the bulb blazes."""
    n = frames_of("sh28")
    o = wedding_spot(n, you_on=False, mi_on=False)
    sg = o["sg"]
    sg.rot(sg.arm["R"], 1, (0, 0, 0)); sg.rot(sg.elbow["R"], 1, (0, 0, 0)); sg.head_tap(9, "R")
    sg.talk(4, n - 10)
    sg.light(1, True)
    sg_close_cam(n, sg, lens=32, dist=1.4, light=NIGHT_LIGHT)
    return n


@shot
def sh29():
    """"EXCEPT... why are we in a graveyard?" - he looks round at the headstones; the bulb sputters out."""
    n = frames_of("sh29")
    graveyard()
    sg = semi((SPOT.x + 0.45, SPOT.y, 0), rot_z=180, n=n, idle_on=False)
    sg.talk(8, n - 6)
    for f, rz in ((1, 0), (14, 35), (30, -35), (46, 20), (n, 0)):
        sg.rot(sg.head, f, (0, 0, rz))
    for side, sx in (("L", 1), ("R", -1)):
        sg.rot(sg.arm[side], 1, (0, 0, 0)); sg.rot(sg.elbow[side], 1, (0, 0, 0))
        sg.rot(sg.arm[side], 16, (-20, -sx * 25, 0)); sg.rot(sg.elbow[side], 16, (-40, 0, 0))
    sg.light(1, True); sg.light(10, False); sg.light(14, True); sg.light(18, False)
    sg_close_cam(n, sg, lens=30, dist=1.7, light=NIGHT_LIGHT)
    return n


@shot
def sh30():
    """You don't even answer. - deadpan, you turn away from him to the minister."""
    n = frames_of("sh30")
    closeup()
    o = wedding_spot(n)
    you = o["you"]
    look_keys(you, empty("look_sg30", head(you) + Vector((0.9, 0.2, 0.0))), [(1, 0.75), (10, 0.75), (20, 0.0)])
    face(you, 1, DEADPAN)
    cam = Cam(lens=30, loc=(1.55, SPOT.y + 1.55, 1.6), target=(-0.05, SPOT.y, 1.45))
    cam.key(1, loc=(1.55, SPOT.y + 1.55, 1.6)); cam.key(n, loc=(1.45, SPOT.y + 1.45, 1.58))
    face_light(cam, energy=30, size=1.2, color=NIGHT)
    return n


@shot
def sh31():
    """"I DO!" - right in the minister's face, you scream it."""
    n = frames_of("sh31")
    closeup()
    o = wedding_spot(n, sg_on=False, mi_on=False)
    you = o["you"]
    face(you, 1, SCREAM)
    for f in range(1, n + 1, 3):
        you.expr(f, {"jawOpen": 1.0 if (f // 3) % 2 == 0 else 0.85})
    hy = head(you)
    c0 = front_cam(hy, 180, 1.0, side=-0.3, dz=0.05); c1 = front_cam(hy, 180, 0.8, side=-0.25, dz=0.03)
    cam = Cam(lens=34, loc=tuple(c0), target=tuple(hy + Vector((0, 0, -0.06))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    cam.shake(1, n, amp=0.015, freq=0.5)
    face_light(cam, energy=30, size=1.0, color=NIGHT)
    return n


@shot
def sh32():
    """You're finally FREE! - arms in the air, the happiest man in the graveyard."""
    n = frames_of("sh32")
    closeup()
    o = wedding_spot(n, mi_on=False)
    you, sg = o["you"], o["sg"]
    hy = head(you)
    for side, dx in (("Left", -0.3), ("Right", 0.3)):                       # facing +Y: left is -X
        t = empty(f"up_{side}")
        key_loc(t, 1, hy + Vector((dx * 0.7, 0.15, -0.55))); key_loc(t, 8, hy + Vector((dx, 0.05, 0.45)))
        key_loc(t, n, hy + Vector((dx * 1.05, 0.05, 0.5)))
        hand_ik(you, side, t)
    face(you, 1, BEAM)
    sg.light(1, True)
    cam = Cam(lens=28, loc=(0.3, SPOT.y + 2.7, 1.35), target=(0.0, SPOT.y, 1.45))
    cam.key(1, loc=(0.3, SPOT.y + 2.7, 1.35)); cam.key(n, loc=(0.28, SPOT.y + 2.5, 1.35))
    face_light(cam, energy=30, size=1.2, color=NIGHT)
    return n


def license_in_hands(ch, name="license21", w=0.2):
    """The license held up in both hands in front of the chest."""
    rz = math.degrees(ch.rig.rotation_euler.z)
    sp = ch.world("Spine1", frame=1)
    pos = sp + fwd(rz) * 0.34 + Vector((0, 0, 0.16))
    lic = card(name, "license.png", w, pos, rot=(80, 0, rz))
    sv = left_of(rz)
    hold(ch, "Left", pos + sv * 0.09 - Vector((0, 0, 0.05)), name=f"{name}_L")
    hold(ch, "Right", pos - sv * 0.09 - Vector((0, 0, 0.05)), name=f"{name}_R")
    return lic, pos


@shot
def sh33():
    """Until the old man squints at the license... - he holds it up close."""
    n = frames_of("sh33")
    closeup()
    o = wedding_spot(n, sg_on=False)
    mi = o["mi"]
    lic, pos = license_in_hands(mi)
    look_at(mi, empty("look_lic33", pos), 0.6)
    face(mi, 1, SQUINT)
    cam = Cam(lens=30, loc=(1.2, SPOT.y - 0.65, 1.55), target=(0.0, SPOT.y + 0.6, 1.42))
    cam.key(1, loc=(1.2, SPOT.y - 0.65, 1.55)); cam.key(n, loc=(1.12, SPOT.y - 0.5, 1.53))
    face_light(cam, energy=30, size=1.2, color=NIGHT)
    return n


@shot
def sh34():
    """"Weird name for an influencer." - close on the minister, squinting hard."""
    n = frames_of("sh34")
    closeup()
    o = wedding_spot(n, you_on=False, sg_on=False)
    mi = o["mi"]
    lic, pos = license_in_hands(mi)
    face(mi, 1, SQUINT)
    for f in range(4, n - 8, 4):
        mi.expr(f, {"jawOpen": 0.28 if (f // 4) % 2 else 0.05})
    hm = head(mi)
    c0 = front_cam(hm, 0, 0.95, side=-0.18, dz=0.0); c1 = front_cam(hm, 0, 0.8, side=-0.16, dz=-0.01)
    cam = Cam(lens=36, loc=tuple(c0), target=tuple(hm + Vector((0, 0, -0.1))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=30, size=1.0, color=NIGHT)
    return n


@shot
def sh35():
    """You rip the paper out of his hands. - snatch!"""
    n = frames_of("sh35")
    closeup()
    o = wedding_spot(n, sg_on=False)
    mi, you = o["mi"], o["you"]
    sp_m = mi.world("Spine1", frame=1); sp_y = you.world("Spine1", frame=1)
    p0 = sp_m + Vector((0, -0.34, 0.1)); p1 = sp_y + Vector((0.05, 0.32, 0.05))
    lic = card("license35", "license.png", 0.2, p0, rot=(80, 0, 0))
    key_loc(lic, 1, p0); key_loc(lic, 10, p0); key_loc(lic, 15, p1); key_loc(lic, n, p1)
    key_rot(lic, 1, (80, 0, 35)); key_rot(lic, 10, (80, 0, 35)); key_rot(lic, 15, (90, 0, 90)); key_rot(lic, n, (90, 0, 90))
    t = empty("snatch35")
    for f, p in ((1, sp_y + Vector((0.12, 0.28, -0.15))), (10, p0 + Vector((0.0, -0.03, -0.05))),
                 (15, p1 + Vector((0.0, 0.0, -0.05))), (n, p1 + Vector((0.0, 0.0, -0.05)))):
        key_loc(t, f, p)
    hand_ik(you, "Right", t)                                                  # facing +Y: right is +X
    for side in ("Left", "Right"):
        tm = empty(f"mi35_{side}")
        sv = left_of(0) * (0.09 if side == "Left" else -0.09)
        key_loc(tm, 1, p0 + sv - Vector((0, 0, 0.05))); key_loc(tm, 10, p0 + sv - Vector((0, 0, 0.05)))
        key_loc(tm, 16, p0 + sv * 1.6 - Vector((0, 0, 0.12)))
        hand_ik(mi, side, tm)
    face(you, 1, STERN); face(mi, 1, SQUINT); face(mi, 12, SHOCK)
    cam = Cam(lens=30, loc=(1.6, SPOT.y + 0.25, 1.5), target=(0.0, SPOT.y + 0.35, 1.35))
    cam.key(1, loc=(1.6, SPOT.y + 0.25, 1.5)); cam.key(n, loc=(1.5, SPOT.y + 0.25, 1.48))
    face_light(cam, energy=30, size=1.2, color=NIGHT)
    return n


@shot
def sh36():
    """Dale hacked the county clerk - back in the server room: COUNTY CLERK DATABASE... SPOUSE 2 -> LARRY."""
    n = frames_of("sh36")
    closeup()
    dale_lair(n, "screen_clerk.png")
    cam = Cam(lens=30, loc=(-0.2, -0.75, 1.22), target=(0.0, 1.0, 1.35))
    cam.key(1, loc=(-0.2, -0.75, 1.22)); cam.key(n, loc=(-0.15, -0.6, 1.22))
    return n


@shot
def sh37():
    """and swapped the name with LARRY'S. - the license, close: SEMI GENIUS crossed out. LARRY. With a heart."""
    n = frames_of("sh37")
    graveyard()
    card("license37", "license.png", 0.3, (0.0, 2.0, 1.3), rot=(90, 0, 0), emit=0.2)
    cam = Cam(lens=45, loc=(0.0, 1.32, 1.31), target=(0.0, 2.0, 1.28))
    cam.key(1, loc=(0.0, 1.32, 1.31)); cam.key(n, loc=(0.0, 1.5, 1.25))
    area("lickey37", (0.4, 1.2, 1.8), (0, 2.0, 1.3), energy=10, size=0.8, color=NIGHT)
    return n


@shot
def sh38():
    """"F*** THIS, I'm OUT!" - Semi Genius yells it at the minister, spins round and bolts off past the head stone."""
    n = frames_of("sh38")
    closeup()
    o = wedding_spot(n, sg_on=False, sd=False)
    sg = semi((0, 0, 0), rot_z=0, n=n, idle_on=False)
    start = (SPOT.x + 0.75, SPOT.y, 0)
    sg.walk(n, start, 0, speed=0.15, period=14, run=True, f0=22)
    key_rot(sg.root, 1, (0, 0, 180)); key_rot(sg.root, 16, (0, 0, 180)); key_rot(sg.root, 22, (0, 0, 0))
    sg.talk(1, 15)
    face(o["you"], 1, DEADPAN)
    cam = Cam(lens=28, loc=(0.95, SPOT.y + 1.55, 1.7), target=(0.75, SPOT.y, 1.5))      # clear of the tall tomb
    cam.key(1, loc=(0.95, SPOT.y + 1.55, 1.7), target=(0.75, SPOT.y, 1.5)); cam.key(18, target=(0.75, SPOT.y, 1.5))
    cam.key(n, loc=(0.95, SPOT.y + 1.4, 1.75), target=(0.75, 1.0, 1.15))
    face_light(cam, energy=30, size=1.2, color=NIGHT)
    return n


@shot
def sh39():
    """"EXCEPT... I'm posting this!" - by the gate he spins round, phone up, filming it all. Bulb on."""
    n = frames_of("sh39")
    graveyard()
    sg = semi((0.35, -0.3, 0), rot_z=180, n=n)
    sg.rot(sg.arm["R"], 1, (0, 0, 0)); sg.rot(sg.elbow["R"], 1, (0, 0, 0)); sg.phone_up(7, "R")
    ph = phone("ph39"); ph.parent = sg.hand["R"]; ph.location = (0, 0, -0.1); ph.rotation_euler = (math.radians(95), 0, 0)
    sg.talk(8, n - 8)
    sg.light(1, False); sg.light(12, True)
    sg_close_cam(n, sg, lens=30, dist=1.6, side=-0.25, light=NIGHT_LIGHT)
    return n


# ============================================================================ SHOTS: congratulations
@shot
def sh40():
    """LARRY steps out in a WEDDING DRESS, - from behind the tall tombstone: veil, bouquet, the biggest smile."""
    n = frames_of("sh40")
    closeup()
    graveyard()
    lar = larry_bride((2.05, 6.05, 0), rot_z=-20)
    idle(lar, n)
    for f, p in ((1, (2.05, 6.05)), (10, (2.05, 6.05)), (34, (0.95, 5.25)), (n, (0.9, 5.15))):
        key_loc(lar.rig, f, (p[0], p[1], 0))
    face(lar, 1, LOVE); blink(lar, [60])
    cam = Cam(lens=34, loc=(1.0, 2.25, 1.5), target=(1.3, 5.3, 1.35))
    cam.key(1, loc=(1.0, 2.25, 1.5)); cam.key(n, loc=(1.0, 2.55, 1.48))
    face_light(cam, energy=30, size=1.2, color=NIGHT)
    hearts(cam, Vector((0.9, 5.15, 2.0)), n, count=5, f0=36, seed=40, size=0.1, emit=0.3)
    return n


DALE_AT = Vector((-1.6, 3.3, 0.0))
DALE_RZ = 127.0                          # facing the couple at the spot


def dale_filming(n):
    dale = dale_char(tuple(DALE_AT), rot_z=DALE_RZ)
    idle(dale, n)
    hd = head(dale)
    f = fwd(DALE_RZ); sv = left_of(DALE_RZ)
    cc = camcorder()
    cc.location = hd + f * 0.24 + Vector((0, 0, -0.12)); cc.rotation_euler = (0, 0, math.radians(DALE_RZ))
    hold(dale, "Right", cc.location - sv * 0.07 - Vector((0, 0, 0.1)) - f * 0.07, name="cc_R")
    hold(dale, "Left", cc.location + sv * 0.04 - Vector((0, 0, 0.13)) - f * 0.02, name="cc_L")
    return dale, cc


@shot
def sh41():
    """while Dale cries with a camcorder. - Dale filming the happy couple, tears pouring."""
    n = frames_of("sh41")
    closeup()
    graveyard()
    dale, cc = dale_filming(n)
    sob(dale, 1, n)
    tears(dale, n)
    hd = head(dale)
    c0 = front_cam(hd, DALE_RZ, 1.1, side=-0.45, dz=0.0); c1 = front_cam(hd, DALE_RZ, 0.95, side=-0.4, dz=-0.01)
    cam = Cam(lens=32, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.15))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=30, size=1.0, color=NIGHT)
    return n


@shot
def sh42():
    """Congratulations, DUMBA**! - you, on your knees in the graveyard, staring at nothing."""
    n = frames_of("sh42")
    closeup()
    graveyard()
    you = you_char((SPOT.x - 0.35, SPOT.y, 0), rot_z=180)
    pose(you, ep14.KNEEL_LEVEL)
    knee = min(("LeftLeg", "RightLeg"), key=lambda b: you.world(b).z)
    settle(you, knee, 0.06)
    face(you, 1, dict(WIDE, jawOpen=0.3))
    hy = head(you)
    c0 = front_cam(hy, 180, 1.6, side=0.35, dz=0.5); c1 = front_cam(hy, 180, 1.35, side=0.3, dz=0.42)
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(hy + Vector((0, 0, -0.2))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=30, size=1.2, color=NIGHT)
    return n


@shot
def sh43():
    """You married a 54-year-old ACCOUNTANT, - Larry, in white, squeezes you tight. You are dead inside."""
    n = frames_of("sh43")
    closeup()
    graveyard()
    you = you_char((SPOT.x - 0.2, SPOT.y, 0), rot_z=180)
    idle(you, n)
    face(you, 1, DEADPAN)
    lar = larry_bride((SPOT.x - 0.6, SPOT.y + 0.02, 0), rot_z=153)          # at your left, turned in to you
    idle(lar, n)
    far = you.world("RightArm", frame=1)                                    # your right shoulder (+X)
    hold(lar, "Right", far + Vector((0.02, -0.03, 0.06)), name="hug43R")    # arm round your shoulders
    look_keys(lar, empty("look_you43", head(you)), [(1, 0.8)])
    face(lar, 1, SNUG)
    cam = Cam(lens=32, loc=(SPOT.x - 0.3, SPOT.y + 2.15, 1.5), target=(SPOT.x - 0.38, SPOT.y, 1.4))
    cam.key(1, loc=(SPOT.x - 0.3, SPOT.y + 2.15, 1.5)); cam.key(n, loc=(SPOT.x - 0.3, SPOT.y + 1.95, 1.48))
    face_light(cam, energy=30, size=1.2, color=NIGHT)
    hearts(cam, head(lar) + Vector((0, 0.05, 0.3)), n, count=6, f0=2, seed=43, size=0.1, emit=0.3)
    return n


@shot
def sh44():
    """and DALE is still your STEPDAD. - Dale lowers the camcorder: STEPDAD apron, a big wave, a wink."""
    n = frames_of("sh44")
    closeup()
    graveyard()
    rz = 0.0
    dale = dale_char((-1.05, 3.0, 0), rot_z=rz)
    idle(dale, n)
    ep2.chest_print(dale, f"{D11}/apron_stepdad.png", width=0.48, y=-0.04, z=0.31, name="apron21")
    wave(dale, n, side="Right", f0=1)
    hd = head(dale)
    f = fwd(rz); sv = left_of(rz)
    cc = camcorder("cc44")
    cc.location = hd + f * 0.25 + sv * 0.25 + Vector((0, 0, -0.62)); cc.rotation_euler = (0, 0, math.radians(rz))
    hold(dale, "Left", cc.location + Vector((0, 0, 0.07)) - f * 0.03, name="cc44L")
    face(dale, 1, GRIN); face(dale, 30, WINK); face(dale, 42, GRIN)
    c0 = front_cam(hd, rz, 1.65, side=-0.25, dz=-0.05); c1 = front_cam(hd, rz, 1.45, side=-0.22, dz=-0.06)
    cam = Cam(lens=30, loc=tuple(c0), target=tuple(hd + Vector((0, 0, -0.3))))
    cam.key(1, loc=tuple(c0)); cam.key(n, loc=tuple(c1))
    face_light(cam, energy=30, size=1.2, color=NIGHT)
    hearts(cam, hd + Vector((0, 0, 0.3)), n, count=5, f0=18, seed=44, size=0.1, emit=0.3)
    return n


# ============================================================================ look tests
@shot
def semitest():
    n = 24
    world_color((0.95, 0.42, 0.22), 1.0)
    plane("bg", (20, 20), (0, 0, 0), mat_flat("bgm", (0.95, 0.42, 0.22), rough=1.0))
    box("wall", (20, 0.1, 10), (0, 3.0, 5), mat_flat("wallm", (0.95, 0.42, 0.22), rough=1.0))
    sun(energy=3.0, rot=(50, 0, 30))
    area("key", (-1.5, -2.5, 2.5), (0, 0, 1.5), energy=200, size=2.0)
    sg = SemiGenius((0, 0, 0), rot_z=10)
    sg.idle(n)
    sg.light(1, False); sg.light(12, True)
    sg.talk(4, 20)
    Cam(lens=40, loc=(0.6, -2.4, 1.75), target=(0.05, 0, 1.45))
    return n
