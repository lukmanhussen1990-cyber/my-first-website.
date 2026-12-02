"""Render a shot:  python shots.py <shot> [preview]"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Quaternion, Vector
from sets import *
import lib as _lib, sets as _sets

R = math.radians
ROOT = os.path.dirname(os.path.abspath(__file__))


def cam_at(loc, target, lens=35, roll=0.0, dof=None):
    c = camera(loc, target, lens)
    if roll:
        q = c.rotation_euler.to_quaternion() @ Quaternion((0, 0, 1), R(roll))
        c.rotation_euler = q.to_euler()
    if dof:
        c.data.dof.use_dof = True
        c.data.dof.focus_distance = dof[0]
        c.data.dof.aperture_fstop = dof[1]
    return c


def move_cam(c, loc, target):
    c.location = loc
    look_at(c, target)


def cam_fill(c, energy=220, color="#E3EEFF", off=(-1.2, 0.4, 0.6), size=3):
    l = bpy.data.lights.new("CamFill", "AREA")
    l.energy, l.size, l.color = energy, size, hexc(color)
    ob = bpy.data.objects.new("CamFill", l)
    col().objects.link(ob)
    ob.parent = c
    ob.location = off
    return ob


def spot(name, loc, target, energy=500, size_deg=45, color="#FFFFFF", blend=0.4):
    l = bpy.data.lights.new(name, "SPOT")
    l.energy, l.color = energy, hexc(color)
    l.spot_size, l.spot_blend = R(size_deg), blend
    ob = bpy.data.objects.new(name, l)
    col().objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    return ob


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


# ============================================================ shots
def a1_walk():
    build_street()
    J = make_johnny((0, -1.2, 0), rot_z=R(90))
    c = cam_at((1.9, -2.55, 0.95), (-1.3, -1.2, 1.1), lens=35)
    cam_fill(c)

    def pose(i):
        t = i / 12
        J["root"].location.x = -2.6 + 1.0 * t
        walk_pose(J, t / 0.6)
        J["head"].rotation_euler.z = R(-12)
    return 22, pose


def b1_side():
    build_street()
    J = make_johnny((0, -1.2, 0), rot_z=R(90))
    set_eyes(J, "closed")
    c = cam_at((0, -6.4, 1.2), (0, 0, 1.55), lens=30)
    cam_fill(c, 260)

    def pose(i):
        t = i / 12
        x = 0.0 + 1.0 * t
        J["root"].location.x = x
        walk_pose(J, t / 0.6)
        J["head"].rotation_euler.x = R(-6)
        move_cam(c, (x + 0.2, -6.4, 1.2), (x + 0.2, 0, 1.55))
    return 36, pose


def b2_spot():
    build_street()
    J = make_johnny((3.0, -1.2, 0), rot_z=R(90))
    c = cam_at((5.35, -2.55, 1.45), (3.3, -1.2, 1.4), lens=40)
    cam_fill(c, 200)
    base_brow = {k: b.location.z for k, b in J["brows"].items()}

    def pose(i):
        if i < 4:
            J["root"].location.x = 3.0 + 0.08 * i
            walk_pose(J, i / 7, amp=1 - i / 4)
            set_eyes(J, "closed")
            set_mouth(J["mouths"], "smile")
        else:
            k = ease((i - 4) / 2)
            J["root"].location.x = 3.32
            walk_pose(J, 0, amp=0)
            set_eyes(J, "open")
            set_mouth(J["mouths"], "oh")
            J["head"].rotation_euler.z = R(-28) * k
            J["head"].rotation_euler.x = R(-8) * k
            for kk, b in J["brows"].items():
                b.location.z = base_brow[kk] + 0.06 * k
            look(J, -0.025 * k, 0.01 * k, 1 + 0.4 * k)
            J["body"].location.z = 0.12 * math.sin(math.pi * min(1, (i - 4) / 4))
            J["arms"]["L"].rotation_euler = (R(-20) * k, R(18 + 40 * k), 0)
            J["arms"]["R"].rotation_euler = (R(-20) * k, R(-18 - 40 * k), 0)
    return 16, pose


def b3_cafe():
    build_street()
    J = make_johnny((8.55, -2.9, 0), rot_z=R(180))
    J["arms"]["R"].rotation_euler = (0, R(-65), 0)
    J["arms"]["L"].rotation_euler = (0, R(65), 0)
    J["head"].rotation_euler.x = R(-14)
    c = cam_at((9.15, -6.8, 1.05), (9.4, 0, 2.25), lens=28)
    cam_fill(c, 260)
    return 1, lambda i: None


def c1_shake():
    build_void()
    gold = mat("S_gold", "#E8B64C", 0.25, metal=1.0)
    cyl("Ped", 0.62, 0.36, r2=0.56, material=gold, loc=(0, 0, 0.18), outline=0.012)
    cyl("PedTop", 0.5, 0.04, material=mat("PedVel", "#B8174F", 0.7), loc=(0, 0, 0.37))
    sh = make_milkshake((0, 0, 0.38), scale=1.0)
    rays = god_rays((0, 1.4, 1.0), n=16, length=7, color="#FFE9B0", strength=2.2)
    sps = [sparkle(f"Sp{i}", p, s) for i, (p, s) in enumerate(
        [((-0.75, -0.3, 1.5), 0.12), ((0.8, -0.2, 1.25), 0.1), ((-0.6, -0.5, 0.75), 0.07), ((0.65, -0.4, 1.85), 0.08),
         ((0.15, -0.6, 2.0), 0.06), ((-0.95, 0, 1.05), 0.06)])]
    c = cam_at((0, -3.3, 1.35), (0, 0, 0.98), lens=50)
    area("Key", (-2, -2.5, 3), (0, 0, 1.0), energy=400, size=3, color="#FFF4E6")
    area("RimP", (2.2, 1.2, 2.2), (0, 0, 1.0), energy=300, size=2, color="#FF7AC6")
    area("RimC", (-2.2, 1.2, 1.6), (0, 0, 1.0), energy=250, size=2, color="#7AE8FF")

    def pose(i):
        sh.rotation_euler.z = math.tau * i / 36
        rays.rotation_euler.y = 0.015 * i
        for k, s in enumerate(sps):
            v = 0.55 + 0.45 * math.sin(math.tau * (i / 9 + k * 0.37))
            s.scale = (v * [0.12, 0.1, 0.07, 0.08, 0.06, 0.06][k],) * 3
            s.rotation_euler.y = 0.2 * i
    return 36, pose


def c2_67():
    build_void(top="#22D3EE", bottom="#7C3AED", light="#E0F7FF")
    J = make_johnny((0, 0, 0))
    set_mouth(J["mouths"], "grin")
    for b in J["brows"].values():
        b.location.z += 0.05
    god_rays((0, 1.6, 1.4), n=14, length=7, color="#FFFFFF", strength=1.2)
    c = cam_at((0, -3.6, 1.2), (0, 0, 1.15), lens=42)
    area("Key", (-2, -3, 3), (0, 0, 1.2), energy=450, size=3, color="#FFF4E6")
    area("Rim", (1.8, 1.5, 2.5), (0, 0, 1.3), energy=300, size=2, color="#FF7AC6")

    def pose(i):
        ph = math.sin(math.pi * i / 2 + math.pi / 4)
        J["arms"]["L"].rotation_euler = (R(-78 + 30 * ph), R(-12), 0)
        J["arms"]["R"].rotation_euler = (R(-78 - 30 * ph), R(12), 0)
        J["head"].rotation_euler.z = R(9 * ph)
        J["head"].rotation_euler.y = R(-5 * ph)
        J["body"].location.z = 0.03 * abs(ph)
    return 8, pose


def d1_bill():
    build_street()
    J = make_johnny((8.4, -2.0, 0))
    J["arms"]["R"].rotation_euler = (R(-65), R(25), 0)
    J["arms"]["L"].rotation_euler = (R(-65), R(-25), 0)
    make_bill(parent=J["body"], loc=(0, -0.37, 0.8), rot=(R(-12), 0, 0))
    look(J, 0, -0.04)
    worried_brows(J)
    set_mouth(J["mouths"], "oh")
    add_sweat(J, 2)
    c = cam_at((8.4, -3.95, 1.5), (8.4, -2.0, 1.2), lens=42, dof=(2.0, 2.8))
    cam_fill(c, 200)
    return 1, lambda i: None


def d2_flash():
    build_kitchen()
    M = make_mom((0.75, 0.25, 0), rot_z=R(-55))
    J = make_johnny((-0.7, -0.35, 0), rot_z=R(60))
    M["arms"]["R"].rotation_euler = (R(-75), R(0), 0)
    hand = [ch for ch in M["arms"]["R"].children if ch.name.startswith("M_hand_")][0]
    make_bill(parent=hand, loc=(0, -0.02, -0.16), rot=(R(90), 0, R(90)))
    J["arms"]["L"].rotation_euler = (R(-80), R(-10), 0)
    set_mouth(J["mouths"], "grin")
    look(M, -0.01, -0.02)
    c = cam_at((0, -3.5, 1.3), (0, 0.1, 1.2), lens=32)
    area("KitchenKey", (-1.5, -3, 3.5), (0, 0, 1.2), energy=500, size=4, color="#FFF1DC")
    area("WinLight", (1.8, 1.8, 2.2), (0, -1, 1.2), energy=150, size=2, color="#D9F3FF")
    return 1, lambda i: None


def d3_chair():
    build_kitchen()
    dining, chairs = make_table_chairs((0, 1.4, 0))
    dining.rotation_euler.z = R(180)
    make_note((0, 0.72, 0.97), "brb\ngetting milk", rot=(R(75), 0, 0), s=1.1)
    bpy.data.worlds["World"].node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25
    spot("ChairSpot", (0, 0.9, 3.6), (0, 1.2, 0.8), energy=900, size_deg=38, color="#FFE7C2", blend=0.5)
    c = cam_at((0, -1.15, 1.3), (0, 0.95, 0.98), lens=38)
    cam_fill(c, 60)
    return 1, lambda i: None


def _fork_common():
    build_fork()
    make_signpost((0, 0.9, 0))
    make_milkshake((-1.75, 1.7, 0), scale=0.38)
    make_milk((1.75, 1.7, 0), s=0.85, face="happy")
    J = make_johnny((0, -0.5, 0))
    add_sweat(J, 3)
    return J


def e1_fork():
    J = _fork_common()
    worried_brows(J)
    set_mouth(J["mouths"], "oh")
    c = cam_at((0, -4.6, 1.3), (0, 0.6, 1.75), lens=30)
    cam_fill(c, 220)
    return 1, lambda i: None


def e2_left():
    J = _fork_common()
    J["head"].rotation_euler.z = R(-32)
    look(J, -0.035, 0.005)
    set_mouth(J["mouths"], "grin")
    for b in J["brows"].values():
        b.location.z += 0.04
    c = cam_at((-0.3, -3.1, 1.55), (-0.15, -0.5, 1.75), lens=42)
    cam_fill(c, 200)
    return 1, lambda i: None


def e3_right():
    J = _fork_common()
    J["head"].rotation_euler.z = R(32)
    look(J, 0.035, 0.0)
    worried_brows(J, 24)
    set_mouth(J["mouths"], "oh")
    c = cam_at((0.3, -3.1, 1.55), (0.15, -0.5, 1.75), lens=42)
    cam_fill(c, 200)
    return 1, lambda i: None


def _class(lines, arm, mouth):
    board = build_classroom(lines)
    board.location = (0, 1.05, 2.75)
    J = make_johnny((-0.85, -0.5, 0), rot_z=R(15))
    add_glasses(J)
    J["arms"]["R"].rotation_euler = arm
    cyl("Pointer", 0.016, 0.9, r2=0.01, material=mat("D_wood", "#B07945"), parent=J["arms"]["R"], loc=(0, 0, -0.82), outline=0.006)
    sphere("PointerTip", 0.02, material=mat("J_white", "#FFFFFF"), parent=J["arms"]["R"], loc=(0, 0, -1.27))
    J["brows"]["L"].location.z += 0.05
    set_mouth(J["mouths"], mouth)
    c = cam_at((0.0, -4.7, 1.6), (0.0, 0.5, 1.95), lens=33)
    area("ClassKey", (-1.0, -3.5, 4.0), (0, 0.5, 1.6), energy=600, size=5, color="#FFF4E6")
    return J


def f1_board():
    _class([("TRADE-OFF", 0.5, 0.45, "y"), ("you can't have everything", 0.18, -0.2, "w"),
            ("so you have to CHOOSE", 0.18, -0.55, "w")], (R(-20), R(-140), 0), "smile")
    return 1, lambda i: None


def f2_board2():
    J = _class([("OPPORTUNITY", 0.36, 0.62, "y"), ("COST", 0.42, 0.12, "y"), ("= the next best thing", 0.17, -0.35, "w"),
                ("you GIVE UP", 0.17, -0.62, "w")], (R(-15), R(-150), 0), "grin")
    J["head"].rotation_euler.z = R(-10)
    return 1, lambda i: None


def g1_slurp():
    build_street()
    J = make_johnny((8.6, -2.2, 0))
    sh = make_milkshake((0, -0.31, 0.57), scale=0.45, parent=J["body"])
    sh.rotation_euler.z = R(-108.4)
    J["arms"]["R"].rotation_euler = (R(-45), R(35), 0)
    J["arms"]["L"].rotation_euler = (R(-45), R(-35), 0)
    set_eyes(J, "closed")
    set_mouth(J["mouths"], "oh")
    for b in J["brows"].values():
        b.location.z += 0.03
    sps = [sparkle(f"Sp{i}", p, s, parent=J["root"]) for i, (p, s) in enumerate(
        [((-0.65, -0.3, 1.9), 0.09), ((0.7, -0.3, 1.7), 0.08), ((-0.55, -0.4, 1.1), 0.06), ((0.6, -0.4, 2.2), 0.06)])]
    c = cam_at((8.6, -4.5, 1.45), (8.6, -2.2, 1.3), lens=40, dof=(2.35, 2.8))
    cam_fill(c, 220)

    def pose(i):
        p = math.tau * i / 16
        J["root"].rotation_euler.z = R(6 * math.sin(p))
        J["body"].location.z = 0.02 * math.sin(2 * p)
        J["head"].rotation_euler.y = R(5 * math.sin(p))
        for k, s in enumerate(sps):
            v = 0.5 + 0.5 * math.sin(p * 2 + k)
            s.scale = (v * [0.09, 0.08, 0.06, 0.06][k],) * 3
    return 16, pose


def g2_milk():
    build_street(night=True)
    make_milk((5.0, -1.6, 0), s=1.6, face="sad", rot_z=R(-8))
    spot("MilkSpot", (5.0, -1.9, 3.4), (5.0, -1.6, 0.3), energy=700, size_deg=35, color="#FFE2A8", blend=0.6)
    c = cam_at((5.15, -3.65, 0.6), (5.0, -1.6, 0.55), lens=40)
    cam_fill(c, 30, color="#8899FF")
    return 1, lambda i: None


def h1_mom_door():
    wallm = mat("H_wall", "#2A1A22", 0.8)
    box("H_wallL", (4, 0.3, 4), material=wallm, loc=(-2.8, 1.0, 2))
    box("H_wallR", (4, 0.3, 4), material=wallm, loc=(2.8, 1.0, 2))
    box("H_wallT", (1.6, 0.3, 1.1), material=wallm, loc=(0, 1.0, 3.45))
    box("H_floor", (12, 12, 0.1), material=mat("H_floorM", "#1A1014", 0.7), loc=(0, 0, -0.05))
    box("H_glow", (3, 0.05, 4), material=mat("H_glowM", "#FF5A1F", 0.5, emit="#FF4A12", strength=9), loc=(0, 3.0, 2))
    box("H_door", (1.5, 0.08, 2.85), material=mat("C_trim", "#5C3A21"), loc=(-0.9, 0.2, 1.45),
        rot=(0, 0, R(-75)), bevel=0.02)
    M = make_mom((0, 1.3, 0), silhouette=True, slipper=True)
    M["arms"]["R"].rotation_euler = (R(-10), R(-155), 0)
    M["arms"]["L"].rotation_euler = (R(-20), R(40), 0)
    setup_world(top="#120306", bottom="#2A0508", light="#300A0A", light_strength=0.15)
    area("Backlight", (0, 2.6, 2.2), (0, -2, 1.5), energy=900, size=2.5, color="#FF3B1F")
    c = cam_at((0.2, -4.0, 0.65), (0, 1.0, 1.8), lens=28, roll=-4)
    return 1, lambda i: None


def h2_mom_close():
    M = make_mom((0, 0, 0), slipper=True)
    angry_brows(M, 30)
    set_mouth(M["mouths"], "yell")
    look(M, 0, 0, 0.75)
    M["arms"]["R"].rotation_euler = (R(-25), R(-150), 0)
    M["arms"]["L"].rotation_euler = (R(-70), R(-20), 0)
    setup_world(top="#3A0610", bottom="#120208", light="#401018", light_strength=0.3)
    area("Under", (0.3, -1.8, 0.8), (0, 0, 2.0), energy=90, size=1.5, color="#FF6A3D")
    area("Key", (-1.2, -2.2, 3.0), (0, 0, 2.0), energy=260, size=2, color="#FFE8D6")
    area("RimR", (1.6, 1.5, 2.8), (0, 0, 2.0), energy=260, size=1.5, color="#FF2A2A")
    area("RimL", (-1.6, 1.2, 2.5), (0, 0, 2.0), energy=150, size=1.5, color="#FF8A3D")
    cam_at((0.3, -2.3, 2.05), (0, 0, 1.95), lens=36, roll=9)
    return 1, lambda i: None


def h3_boom():
    build_street()
    J = make_johnny((8.6, -2.2, 0))
    set_mouth(J["mouths"], "oh")
    look(J, 0, 0, 0.6)
    worried_brows(J, 25, 0.05)
    J["arms"]["R"].rotation_euler = (0, R(-140), 0)
    J["arms"]["L"].rotation_euler = (0, R(140), 0)
    cen = Vector((8.9, -1.4, 0.4))
    yel = [fireball(f"FBy{i}", (0, 0, 0), 1, color="#FFC400", strength=4) for i in range(3)]
    ora = [fireball(f"FBo{i}", (0, 0, 0), 1, color="#FF6A00", strength=3) for i in range(5)]
    red = [fireball(f"FBr{i}", (0, 0, 0), 1, color="#D41C0A", strength=2) for i in range(5)]
    smoke = [sphere(f"Smk{i}", 1, material=mat("Smoke", "#5E5A5C", 0.9), seg=20, rings=10, outline=0.03) for i in range(6)]
    import random
    rnd = random.Random(7)
    offs = {ob.name: Vector((rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.4), rnd.uniform(0, 1.2))) for ob in yel + ora + red + smoke}
    c = cam_at((8.95, -8.2, 1.3), (9.2, 0, 2.4), lens=26)
    cam_fill(c, 260)
    boom = area("BoomLight", (8.9, -3.5, 1.5), (8.9, 0, 1.5), energy=0, size=4, color="#FF9A3D")

    def pose(i):
        t = i / 14
        g = 0.0 if i == 0 else ease(i / 6)
        for k, ob in enumerate(yel):
            ob.location = cen + offs[ob.name] * 0.6 * g
            ob.scale = (max(0.001, (0.8 + 0.3 * k) * g * (1.2 - 0.6 * t)),) * 3
        for k, ob in enumerate(ora):
            ob.location = cen + offs[ob.name] * 1.4 * g
            ob.scale = (max(0.001, (0.9 + 0.2 * k) * g * (1.1 - 0.3 * t)),) * 3
        for k, ob in enumerate(red):
            ob.location = cen + offs[ob.name] * 2.0 * g + Vector((0, 0, 0.6 * t))
            ob.scale = (max(0.001, (0.8 + 0.15 * k) * g),) * 3
        for k, ob in enumerate(smoke):
            gs = ease((i - 3) / 10)
            ob.location = cen + offs[ob.name] * 2.6 * gs + Vector((0, 0.8, 1.2 + 2.0 * t))
            ob.scale = (max(0.001, (1.0 + 0.25 * k) * gs),) * 3
        boom.data.energy = 0 if i == 0 else 2500 * max(0.0, 1 - (i - 1) / 10)
        # Johnny launched into the sky, spinning
        J["root"].location = (8.6 - 1.2 * t, -2.2 - 1.2 * t, 0 + 7.0 * t - 2.0 * t * t)
        J["root"].rotation_euler = (R(-200 * t), R(140 * t), R(60 * t))
    return 15, pose


SHOTS = {f.__name__: f for f in [a1_walk, b1_side, b2_spot, b3_cafe, c1_shake, c2_67, d1_bill, d2_flash, d3_chair,
                                 e1_fork, e2_left, e3_right, f1_board, f2_board2, g1_slurp, g2_milk, h1_mom_door,
                                 h2_mom_close, h3_boom]}


def save_blend(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        bpy.ops.file.pack_all()
    except Exception as ex:
        print("pack_all failed:", ex)
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    print("SAVED", path, flush=True)


def run(name, preview=False, blend=False, shots=None, scene_dir="scenes/ep1"):
    shots = shots or SHOTS
    reset()
    _lib._mats.clear()
    _sets._mats_cache.clear()
    n, pose = shots[name]()
    if blend:
        render_setup(res=(1080, 1920), samples=64)
        bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, max(0, n - 1)
        pose(min(n - 1, n // 2))
        save_blend(os.path.join(ROOT, scene_dir, f"{name}.blend"))
        return
    if preview:
        s = render_setup(res=(270, 480), samples=6)
        out = os.path.join(ROOT, os.environ.get("PREVDIR", "previews"))
        frames = sorted({0, n - 1})
    else:
        s = render_setup(res=(720, 1280), samples=int(os.environ.get("SAMPLES", 20)))
        out = os.path.join(ROOT, "renders", name)
        frames = range(n)
    s.render.use_persistent_data = True
    os.makedirs(out, exist_ok=True)
    for i in frames:
        fn = os.path.join(out, f"{name}_{i:04d}.png" if preview else f"{i:04d}.png")
        if not preview and os.path.exists(fn):
            continue
        pose(i)
        bpy.context.view_layer.update()
        s.render.filepath = fn
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"DONE {name} {i}/{n} {time.time() - t:.1f}s", flush=True)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    prev = "preview" in args
    bl = "blend" in args
    names = [a for a in args if a not in ("preview", "blend")] or list(SHOTS)
    for nm in names:
        run(nm, prev, bl)
