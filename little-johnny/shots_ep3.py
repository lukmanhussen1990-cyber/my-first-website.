"""Ep. 3 (Supply & Demand) shots:  python shots_ep3.py [shot ...] [preview|blend]"""
import sys, os, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from shots import *
import shots as _shots
from shots_ep2 import dog_mouth, dog_look, dog_glasses, sad_brows, hide
from sets_ep3 import *

R = math.radians
ROOT = os.path.dirname(os.path.abspath(__file__))
STAND = (8.0, -1.75, 0)


def heat_world():
    setup_world(top="#FF9A3D", bottom="#FFE08A", light="#FFE3C2", light_strength=0.8)
    sun(3.6, rot=(60, 0, -30), color="#FFD9A0")


def stand_scene(price="50¢", full=True, heat=False, dusk=False, with_stand=True):
    make_street(extent=70)
    make_town_bg(((-9.0, 4.4, 5.5, 1.0), (-4.6, 4.0, 6.5, 1.0), (-0.2, 4.4, 5.0, 1.0), (4.4, 4.0, 6.0, 1.0),
                  (14.8, 4.4, 5.2, 1.0), (19.2, 4.0, 6.4, 1.0), (-13.4, 4.2, 6.0, 1.0)))
    cafe, sign = make_cafe((STREET_CAFE_X, 1.0, 0))
    sign.location.x = -0.4
    make_milkshake((STREET_CAFE_X + 2.35, 1.25, 3.95), scale=1.5)
    for i, x in enumerate([-6.8, -10.5, 17.0]):
        make_tree(f"Tree{i}", (x, -2.2, 0), 1.0)
    st = make_stand(STAND, price=price, full=full) if with_stand else None
    if dusk:
        setup_world(top="#4F6BD8", bottom="#FFB088", light="#FFD9C2", light_strength=0.6)
        sun(2.4, rot=(78, 0, -60), color="#FFC48A")
    elif heat:
        heat_world()
    else:
        setup_world()
        sun(3.2, rot=(55, 0, -30))
    return st


def johnny_behind_stand(mouth="grin"):
    J = make_johnny((STAND[0], STAND[1] + 0.7, 0))
    set_mouth(J["mouths"], mouth)
    return J


# ============================================================ shots
def ep3_stand():
    stand_scene("50¢")
    J = johnny_behind_stand("grin")
    J["arms"]["R"].rotation_euler = (R(-150), R(-10), 0)      # waving
    J["head"].rotation_euler.z = R(-6)
    B = make_dog("Bob", (STAND[0] + 1.3, STAND[1] - 0.35, 0), rot_z=R(-25))
    wag(B, 0.1)
    c = cam_at((STAND[0] + 0.4, -6.5, 1.35), (STAND[0] + 0.4, -1.3, 1.15), lens=32)
    cam_fill(c, 240)
    return 1, lambda i: None


def ep3_sun():
    stand_scene("50¢", heat=True, with_stand=False)
    make_sun_char((8.9, 12.0, 16.0), s=3.4)
    c = cam_at((8.9, -6.2, 0.9), (8.9, 8.0, 10.2), lens=26)
    return 1, lambda i: None


def ep3_melt():
    make_street(extent=70)
    make_town_bg(((-0.2, 4.4, 5.0, 1.0), (4.4, 4.0, 6.0, 1.0), (8.8, 4.4, 5.5, 1.0)))
    make_thermometer((3.55, 0.95, 1.7), burst=True)
    for k, (br, x, y, rz) in enumerate([("golden", 3.6, -0.9, 10), ("dalmatian", 4.65, -1.45, -12), ("pug", 5.6, -0.95, 20)]):
        D = make_melted_dog(f"Mlt{k}", (x, y, 0), br, R(rz))
        dog_sweat(D, 2)
    heat_world()
    c = cam_at((4.6, -4.4, 1.0), (4.6, -0.2, 0.95), lens=26)
    cam_fill(c, 160, color="#FFE0C0")
    return 1, lambda i: None


def ep3_line():
    stand_scene("50¢", heat=True)
    J = johnny_behind_stand("oh")
    worried_brows(J)
    add_sweat(J, 2)
    breeds = ["golden", "pug", "husky", "dalmatian", "black", "fluffy", "chihuahua", "golden", "husky", "pug", "dalmatian",
              "black", "golden", "fluffy", "husky", "chihuahua", "golden"]
    for k, br in enumerate(breeds):
        x = STAND[0] - 1.35 - k * 0.82
        D = make_dog(f"Ln{k}", (x, STAND[1] - 0.05, 0), R(90 + (k % 3 - 1) * 6), br, tag=None)
        dog_mouth(D, "smile")
        dog_sweat(D, 2)
    c = cam_at((9.7, -4.7, 1.5), (7.4, -1.6, 1.0), lens=32)
    cam_fill(c, 220, color="#FFE2CC")

    def pose(i):
        u = i / 35
        k = u * u * (3 - 2 * u)
        loc = Vector((9.7, -4.7, 1.5)).lerp(Vector((0.6, -7.2, 4.2)), k)
        tgt = Vector((7.4, -1.6, 1.0)).lerp(Vector((4.0, -1.7, 0.4)), k)
        move_cam(c, tuple(loc), tuple(tgt))
    return 36, pose


def ep3_empty():
    stand_scene("50¢", full=False, heat=True)
    bpy.data.objects["Stand_pitcher"].hide_render = True
    for o in bpy.data.objects["Stand_pitcher"].children_recursive:
        o.hide_render = True
    J = johnny_behind_stand("oh")
    worried_brows(J, 26)
    add_sweat(J, 3)
    J["arms"]["R"].rotation_euler = (R(-20), R(-128), 0)
    J["arms"]["L"].rotation_euler = (0, R(60), 0)
    make_pitcher((0.66, -0.12, 1.62), parent=J["body"], full=False, s=1.0, name="EmptyPitcher", rot=(R(180), R(-15), 0))
    sphere("LastDrop", 0.028, material=mat("PT_juice", "#FFE45C"), parent=J["body"], loc=(0.7, -0.14, 1.06), scale=(0.8, 0.8, 1.3))
    for k, (br, x, rz) in enumerate([("husky", STAND[0] - 1.25, -60), ("golden", STAND[0] + 1.25, 60)]):
        D = make_dog(f"Ang{k}", (x, STAND[1] - 1.2, 0), R(rz + 180), br, tag=None)
        angry_dog_brows(D)
        dog_mouth(D, "oh")
    c = cam_at((STAND[0], -5.4, 1.35), (STAND[0], -1.1, 1.15), lens=34, dof=(4.3, 5.0))
    cam_fill(c, 200)
    return 1, lambda i: None


def ep3_price():
    stand_scene("$2", heat=True)
    J = johnny_behind_stand("grin")
    J["root"].location.x = STAND[0] + 0.35
    J["arms"]["R"].rotation_euler = (R(-60), R(-75), 0)       # pointing at the sign
    B = make_dog("Bob", (STAND[0] - 0.55, STAND[1] + 0.2, 0.81), rot_z=R(0))
    B["body"].rotation_euler.x = R(-30)
    B["body"].location.z = 0.05
    for k in ("FL", "FR"):
        B["legs"][k].rotation_euler.x = R(-55)
    lemon = make_lemon("SqLemon", (STAND[0] - 0.55, STAND[1] - 0.2, 0.9), s=1.5)
    drops = [sphere(f"Juice{i}", 0.02, material=mat("PT_juice", "#FFE45C"), loc=(0, 0, 0)) for i in range(4)]
    for k, (br, x, y) in enumerate([("husky", 6.75, -3.1), ("dalmatian", 9.35, -3.3)]):
        D = make_dog(f"Away{k}", (x, y, 0), R(-90 if k == 0 else 90), br, tag=None)
        dog_walk(D, 0.25 * k)
    c = cam_at((STAND[0], -5.6, 1.35), (STAND[0], -1.4, 1.1), lens=33)
    cam_fill(c, 220)
    base = lemon.location.copy()

    def pose(i):
        t = i / 8
        sq = 0.5 + 0.5 * math.cos(t * math.tau)          # 1 -> 0 -> 1
        lemon.scale = (1.3 * (1 + 0.35 * (1 - sq)), 1 + 0.35 * (1 - sq), 0.55 + 0.45 * sq)
        B["head"].rotation_euler.x = R(10 + 12 * (1 - sq))
        for k, d in enumerate(drops):
            a = k / 4 * math.tau + t * 2
            d.location = base + Vector((0.12 * math.cos(a) * (1 - sq), 0.12 * math.sin(a) * (1 - sq) - 0.05, 0.05 + 0.1 * (1 - sq)))
        wag(B, t, 4, 40)
    return 8, pose


def ep3_class():
    J = _shots._class([("SUPPLY & DEMAND", 0.34, 0.82, "y")], (R(-20), R(-150), 0), "smile")
    bpy.data.objects["Board"].location = (0, 1.05, 3.1)
    move_cam(bpy.context.scene.camera, (0.0, -4.9, 1.8), (0.0, 0.5, 2.25))
    B = make_dog("Bob", (0.62, -0.95, 0), rot_z=R(-18))
    dog_glasses(B)
    dog_mouth(B, "smile")
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    board = bpy.data.objects["BD_board"]
    pts = [world_to_camera_view(sc, sc.camera, board.matrix_world @ Vector(v)) for v in board.bound_box]
    xs, ys = [p.x for p in pts], [p.y for p in pts]
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    json.dump({"x0": min(xs), "x1": max(xs), "y0": 1 - max(ys), "y1": 1 - min(ys)},
              open(os.path.join(ROOT, "data", "ep3_board.json"), "w"), indent=1)
    return 1, lambda i: None


def ep3_greed():
    stand_scene("$50")
    J = johnny_behind_stand("grin")
    dollar_eyes(J)
    J["brows"]["L"].rotation_euler.y = R(20)
    J["brows"]["R"].rotation_euler.y = R(-20)
    J["arms"]["R"].rotation_euler = (R(-140), R(4), 0)
    sg = empty("HandSign", (0.3, -0.38, 1.38), J["body"], rot=(R(-6), 0, R(-10)))
    box("HS_board", (0.42, 0.03, 0.3), material=mat("C_chalk", "#1F3A2E", 0.9), parent=sg, bevel=0.012, outline=0.006)
    text("HS_t", "$50", 0.16, mat("DL_green", "#2ECC71", 0.3, emit="#2ECC71", strength=1.2), font=FONT_BLACK, parent=sg,
         loc=(0, -0.02, -0.005), extrude=0.003, bevel=0)
    for i, p in enumerate([(-0.45, -0.5, 1.75), (0.6, -0.5, 1.75), (-0.5, -0.55, 1.2)]):
        sparkle(f"GSp{i}", p, 0.07, color="#FFE08A", parent=J["body"])
    c = cam_at((STAND[0] + 0.12, -4.15, 1.45), (STAND[0] + 0.12, -1.05, 1.35), lens=40)
    cam_fill(c, 200)
    return 1, lambda i: None


def ep3_surplus():
    st = stand_scene("$50", dusk=True)
    make_cup_mountain((STAND[0] - 0.45, STAND[1] - 0.05, 0.81), rows=5, s=1.0, name="Mtn")
    make_cup_mountain((STAND[0] - 1.45, STAND[1] - 0.2, 0.0), rows=5, s=1.4, name="MtnL")
    make_cup_mountain((STAND[0] + 1.5, STAND[1] - 0.25, 0.0), rows=4, s=1.4, name="MtnR")
    J = johnny_behind_stand("oh")
    sad = J
    worried_brows(J, 22)
    look(J, 0, -0.035)
    J["head"].rotation_euler.x = R(10)
    B = make_dog("Bob", (STAND[0] + 0.9, STAND[1] - 1.0, 0), rot_z=R(-20))
    dog_lie(B)
    dog_eyes(B, "bored")
    dog_mouth(B, "none")
    tw = sphere("Tumbleweed", 0.32, material=mat("TW_m", "#B08850", 0.9), loc=(STAND[0] - 0.9, STAND[1] - 1.6, 0.32), seg=14, rings=8)
    tw.modifiers.new("wire", "WIREFRAME").thickness = 0.03
    c = cam_at((STAND[0] + 0.1, -6.9, 1.5), (STAND[0] + 0.1, -1.4, 1.05), lens=31)
    cam_fill(c, 180, color="#FFD9C2")
    return 1, lambda i: None


def ep3_mom_door():
    n, pose = _shots.h1_mom_door()
    bpy.data.objects["M_arm_L"].rotation_euler = (R(-35), R(20), 0)
    make_lemon_bag(bpy.data.objects["M_hand_L"], (0, -0.04, -0.04), glow=True)
    return n, pose


def ep3_mom_close():
    n, pose = _shots.h2_mom_close()
    bpy.data.objects["M_arm_L"].rotation_euler = (R(-138), R(-7), 0)
    make_lemon_bag(bpy.data.objects["M_body"], (-0.4, -0.5, 2.0), rot=(R(-8), 0, R(10)))
    return n, pose


def ep3_boom():
    n, pose1 = _shots.h3_boom()
    make_stand((10.3, -2.8, 0), price="$50")
    B = make_dog("Bob", (9.3, -2.0, 0), rot_z=R(-10))
    dog_mouth(B, "oh")
    dog_look(B, 0, 0, 0.6)
    rnd = random.Random(5)
    lemons = [(make_lemon(f"FlyLem{i}", (0, 0, 0), s=1.6),
               Vector((rnd.uniform(-3, 3), rnd.uniform(-2.5, -0.5), rnd.uniform(3, 7))), rnd.uniform(0, 6)) for i in range(22)]
    cen = Vector((9.6, -2.3, 0.9))

    def pose(i):
        pose1(i)
        t = i / 14
        bpy.data.objects["Johnny"].location.x -= 0.4
        B["root"].location = (9.3 + 1.6 * t, -2.0 - 1.0 * t, 6.4 * t - 1.8 * t * t)
        B["root"].rotation_euler = (R(220 * t), R(-160 * t), R(-80 * t))
        for ob, v, spin in lemons:
            ob.location = cen + Vector((v.x * t, v.y * t, v.z * t - 4.0 * t * t)) * (0 if i == 0 else 1)
            ob.rotation_euler = (spin * t, spin * t * 0.7, 0)
    return n, pose


SHOTS3 = {f.__name__: f for f in [ep3_stand, ep3_sun, ep3_melt, ep3_line, ep3_empty, ep3_price, ep3_class, ep3_greed,
                                  ep3_surplus, ep3_mom_door, ep3_mom_close, ep3_boom]}

if __name__ == "__main__":
    args = sys.argv[1:]
    prev, bl = "preview" in args, "blend" in args
    names = [a for a in args if a not in ("preview", "blend")] or list(SHOTS3)
    for nm in names:
        run(nm, prev, bl, shots=SHOTS3, scene_dir="scenes/ep3")
