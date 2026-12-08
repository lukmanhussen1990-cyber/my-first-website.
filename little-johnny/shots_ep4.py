"""Ep. 4 (Factors of Production) shots:  python shots_ep4.py [shot ...] [preview|blend]"""
import sys, os, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from shots import *
import shots as _shots
from shots_ep2 import dog_mouth, dog_look, dog_glasses, hide
from sets_ep4 import *

R = math.radians
ROOT = os.path.dirname(os.path.abspath(__file__))


def project(points):
    """world points -> normalized screen coords (x right, y down) for label overlays"""
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    bpy.context.view_layer.update()
    out = {}
    for k, p in points.items():
        if isinstance(p, str):
            p = bpy.data.objects[p].matrix_world.translation
        v = world_to_camera_view(sc, sc.camera, Vector(p))
        out[k] = [round(v.x, 4), round(1 - v.y, 4)]
    return out


def save_data(name, data):
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    json.dump(data, open(os.path.join(ROOT, "data", f"{name}.json"), "w"), indent=1)


def board_rect():
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    bpy.context.view_layer.update()
    board = bpy.data.objects["BD_board"]
    pts = [world_to_camera_view(sc, sc.camera, board.matrix_world @ Vector(v)) for v in board.bound_box]
    xs, ys = [p.x for p in pts], [p.y for p in pts]
    return {"x0": min(xs), "x1": max(xs), "y0": 1 - max(ys), "y1": 1 - min(ys)}


BOB = dict(fur="#F7F3EA", snout="#FFFFFF", patch="#8B5A2B", ears="floppy", ear_col="#8B5A2B", eye_patch=True)


# ============================================================ shots
def ep4_school():
    build_school_exterior()
    make_tree("Tree1", (-3.4, 2.4, 0), 1.5)
    make_fountain((3.2, 2.2, 0))
    J = make_johnny((0.35, -1.0, 0), rot_z=R(180))
    walk_pose(J, 0.25)
    bp = empty("Backpack", (0, 0.3, 0.86), J["body"])
    box("BP_bag", (0.5, 0.26, 0.56), material=mat("BP_blue", "#2B59C3", 0.5), parent=bp, bevel=0.09, outline=0.01)
    box("BP_pocket", (0.34, 0.06, 0.22), material=mat("BP_blue2", "#1D3F91", 0.5), parent=bp, loc=(0, 0.14, -0.12), bevel=0.04)
    H = dog_head("BobPeek_", bp, (0, 0.02, 0.4), BOB["fur"], BOB["snout"], BOB["patch"], BOB["ears"], BOB["ear_col"], True)
    H["head"].rotation_euler.z = R(180)
    H["head"].scale = (0.78,) * 3
    dog_mouth(H, "smile")
    c = cam_at((1.9, -4.7, 1.25), (0.45, -0.6, 1.45), lens=35)
    cam_fill(c, 220)
    return 1, lambda i: None


def _teacher_scene():
    build_classroom4()
    make_computer((2.55, -0.75, 0.89), rot_z=R(-10))
    M = make_man("Dime", (-0.95, -0.4, 0), rot_z=R(22), outfit="teacher")
    M["arms"]["R"].rotation_euler = (R(-20), R(-145), 0)
    cyl("Pointer", 0.016, 1.0, r2=0.01, material=mat("D_wood", "#B07945"), parent=M["arms"]["R"], loc=(0, 0, -1.02), outline=0.006)
    sphere("PointerTip", 0.022, material=mat("J_white", "#FFFFFF"), parent=M["arms"]["R"], loc=(0, 0, -1.52))
    set_mouth(M["mouths"], "grin")
    area("ClassKey", (-1.0, -3.5, 4.0), (0, 0.5, 1.8), energy=650, size=5, color="#FFF4E6")
    return M


def ep4_teacher():
    _teacher_scene()
    cam_at((0.0, -4.45, 2.2), (0.0, 0.5, 2.62), lens=28)
    save_data("ep4_board", board_rect())
    return 1, lambda i: None


def ep4_land():
    build_school_exterior(path=False)
    make_tree("BigTree", (-1.15, 1.6, 0), 1.6)
    make_fountain((1.05, 0.2, 0))
    cam_at((0, -4.4, 1.3), (0, 0.6, 1.55), lens=30)
    save_data("ep4_land", project({"TREES": (-1.15, 1.6, 3.1), "WATER": (1.15, 0.2, 1.45), "GROUND": (0.2, -1.7, 0.05)}))
    return 1, lambda i: None


def ep4_labor():
    build_cafeteria()
    L = make_mom((-1.1, 1.2, 0), dress_col="#FFFFFF", hairnet=True)
    L["arms"]["R"].rotation_euler = (R(-62), R(18), 0)
    hand = [ch for ch in L["arms"]["R"].children if ch.name.startswith("M_hand_")][0]
    cyl("Ladle", 0.02, 0.7, material=mat("OV_steel", "#C8CDD3", 0.25, metal=0.85), parent=hand, loc=(0, 0, -0.3), outline=0.005)
    make_pot((-0.85, 0.45, 0.95))
    Jn = make_man("Janitor", (0.9, -0.9, 0), rot_z=R(-25), outfit="janitor")
    Jn["arms"]["R"].rotation_euler = (R(-50), R(20), 0)
    Jn["arms"]["L"].rotation_euler = (R(-38), R(-12), 0)
    make_mop(Jn["body"], (0.18, -0.48, 1.22), rot=(R(-22), R(14), 0))
    cyl("Bucket", 0.22, 0.4, r2=0.26, material=mat("BK_yellow", "#FFC93C", 0.4), loc=(1.65, -1.25, 0.2), outline=0.01)
    cyl("BucketWater", 0.24, 0.02, material=mat("FT_water", "#7FD0FF", 0.05, emit="#9FDCFF", strength=0.6, coat=1.0), loc=(1.65, -1.25, 0.38))
    set_mouth(Jn["mouths"], "grin")
    c = cam_at((0.0, -5.4, 1.6), (0.0, 0.2, 1.35), lens=30)
    cam_fill(c, 150)
    save_data("ep4_labor", project({"COOKING": (-1.1, 1.2, 2.55), "CLEANING": (0.9, -0.9, 2.65)}))
    return 1, lambda i: None


def ep4_oven():
    build_cafeteria()
    make_pot((-0.85, 0.45, 0.95))
    c = cam_at((2.6, -0.95, 1.05), (2.6, 1.85, 0.62), lens=40)
    cam_fill(c, 120)
    save_data("ep4_oven", project({"OVEN": (2.6, 1.45, 1.2)}))
    return 1, lambda i: None


def ep4_computer():
    _teacher_scene()
    c = cam_at((2.38, -2.55, 1.45), (2.5, -0.75, 1.22), lens=42)
    cam_fill(c, 120)
    save_data("ep4_computer", project({"COMPUTER": (2.55, -0.75, 1.42)}))
    return 1, lambda i: None


def ep4_bus():
    build_school_exterior()
    make_tree("Tree1", (-5.5, 2.4, 0), 1.5)
    make_bus((-0.4, -2.6, 0))
    c = cam_at((0.4, -11.2, 1.55), (0.0, -1.5, 1.7), lens=28)
    cam_fill(c, 200)
    save_data("ep4_bus", project({"SCHOOL BUS": (-0.4, -2.6, 2.35)}))
    return 1, lambda i: None


def ep4_johnny_up():
    build_classroom4()
    for k, (x, y) in enumerate([(-0.55, -1.6), (0.75, -1.6), (-1.85, -1.6), (2.05, -1.6), (-1.2, -3.4), (0.1, -3.4), (1.4, -3.4)]):
        make_student_desk((x, y, 0), rot_z=R(180), name=f"SDesk{k}")
    J = make_johnny((-0.55, -2.3, 0), rot_z=R(180))
    J["arms"]["R"].rotation_euler = (0, R(-168), 0)
    set_mouth(J["mouths"], "grin")
    for b in J["brows"].values():
        b.location.z += 0.04
    B = make_dog("Bob", (0.75, -2.32, 0.47), rot_z=R(180))
    dog_glasses(B)
    dog_mouth(B, "smile")
    c = cam_at((0.1, 0.95, 1.6), (0.1, -2.3, 1.2), lens=26)
    area("Key", (0.5, 0.6, 3.5), (0, -2.3, 1.0), energy=600, size=4, color="#FFF4E6")
    return 1, lambda i: None


def ep4_boom():
    build_school_exterior()
    J = make_johnny((-0.4, -1.0, 0))
    set_mouth(J["mouths"], "oh")
    look(J, 0, 0, 0.6)
    worried_brows(J, 25, 0.05)
    B = make_dog("Bob", (0.6, -1.1, 0), rot_z=R(-10))
    dog_mouth(B, "oh")
    desk = make_student_desk((1.6, -0.2, 0), name="FlyDesk")
    cen = Vector((0, 5.2, 1.4))
    rnd = random.Random(9)
    yel = [fireball(f"FBy{i}", (0, 0, 0), 1, color="#FFC400", strength=4) for i in range(3)]
    ora = [fireball(f"FBo{i}", (0, 0, 0), 1, color="#FF6A00", strength=3) for i in range(6)]
    red = [fireball(f"FBr{i}", (0, 0, 0), 1, color="#D41C0A", strength=2) for i in range(6)]
    smoke = [sphere(f"Smk{i}", 1, material=mat("Smoke", "#5E5A5C", 0.9), seg=20, rings=10, outline=0.03) for i in range(7)]
    offs = {o.name: Vector((rnd.uniform(-2.5, 2.5), rnd.uniform(-1.5, 0.5), rnd.uniform(0, 2.5))) for o in yel + ora + red + smoke}
    c = cam_at((0.3, -8.8, 1.8), (0.0, 3.0, 2.8), lens=28)
    cam_fill(c, 240)
    boom = area("BoomLight", (0, 0, 3.0), (0, 5, 1.5), energy=0, size=6, color="#FF9A3D")

    def ease_(x):
        x = max(0.0, min(1.0, x))
        return 1 - (1 - x) ** 3

    def pose(i):
        t = i / 14
        g = 0.0 if i == 0 else ease_(i / 6)
        for k, ob in enumerate(yel):
            ob.location = cen + offs[ob.name] * 0.6 * g
            ob.scale = (max(0.001, (1.6 + 0.4 * k) * g * (1.2 - 0.5 * t)),) * 3
        for k, ob in enumerate(ora):
            ob.location = cen + offs[ob.name] * 1.3 * g
            ob.scale = (max(0.001, (1.5 + 0.3 * k) * g * (1.1 - 0.3 * t)),) * 3
        for k, ob in enumerate(red):
            ob.location = cen + offs[ob.name] * 1.8 * g + Vector((0, 0, 0.8 * t))
            ob.scale = (max(0.001, (1.3 + 0.2 * k) * g),) * 3
        for k, ob in enumerate(smoke):
            gs = ease_((i - 3) / 10)
            ob.location = cen + offs[ob.name] * 2.2 * gs + Vector((0, 0.5, 2.0 + 2.5 * t))
            ob.scale = (max(0.001, (1.6 + 0.3 * k) * gs),) * 3
        boom.data.energy = 0 if i == 0 else 3000 * max(0.0, 1 - (i - 1) / 10)
        J["root"].location = (-0.4 - 1.4 * t, -1.0 - 1.4 * t, 7.0 * t - 2.0 * t * t)
        J["root"].rotation_euler = (R(-200 * t), R(140 * t), R(60 * t))
        B["root"].location = (0.6 + 1.6 * t, -1.1 - 1.0 * t, 6.4 * t - 1.8 * t * t)
        B["root"].rotation_euler = (R(220 * t), R(-160 * t), R(-80 * t))
        desk.location = (1.6 + 2.2 * t, -0.2 - 1.5 * t, 5.0 * t - 1.6 * t * t)
        desk.rotation_euler = (R(300 * t), R(120 * t), 0)
    return 15, pose


SHOTS4 = {f.__name__: f for f in [ep4_school, ep4_teacher, ep4_land, ep4_labor, ep4_oven, ep4_computer, ep4_bus, ep4_johnny_up,
                                  ep4_boom]}

if __name__ == "__main__":
    args = sys.argv[1:]
    prev, bl = "preview" in args, "blend" in args
    names = [a for a in args if a not in ("preview", "blend")] or list(SHOTS4)
    for nm in names:
        run(nm, prev, bl, shots=SHOTS4, scene_dir="scenes/ep4")
