"""Ep. 2 (Scarcity) shots:  python shots_ep2.py [shot ...] [preview|blend]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from shots import *            # ep1 helpers + ep1 shots (cam_at, cam_fill, spot, ease, move_cam, run, ...)
import shots as _shots
from sets_ep2 import *

R = math.radians


def hide(obs):
    for o in obs:
        for t in [o] + list(o.children_recursive):
            t.hide_render = t.hide_viewport = True


def dog_mouth(D, which):
    set_mouth(D["mouths"], which)
    if which != "smile":
        hide([D["tongue"]])


def dog_look(D, dx=0.0, dz=0.0, scale=1.0):
    for e, pup in D["eyes"].values():
        pup.location.x, pup.location.z = dx, dz
        pup.scale = (scale,) * 3


def dog_glasses(D):
    rim = mat("J_glassRim", "#1B1B1B", 0.3, coat=0.5)
    for sx in (-1, 1):
        pts = [(0.115 * sx + 0.11 * math.cos(a / 16 * math.tau), -0.33, 0.06 + 0.11 * math.sin(a / 16 * math.tau)) for a in range(17)]
        tube(f"{D['name']}_gl{sx}", pts, 0.013, rim, parent=D["head"])
    tube(f"{D['name']}_glBr", [(-0.01, -0.34, 0.08), (0.01, -0.34, 0.08)], 0.012, rim, parent=D["head"])


def sad_brows(D, deg=25):
    for side, sx in (("L", -1), ("R", 1)):
        b = bpy.data.objects[f"{D['name']}_brow_{side}"]
        b.rotation_euler.y = R(deg * sx)
        b.location.z += 0.02


def sit_in_bag(J):
    J["legs"]["L"].rotation_euler.x = R(-88)
    J["legs"]["R"].rotation_euler.x = R(-88)
    J["body"].location.z = -0.34
    sphere("SleepBag", 0.5, material=mat("SB_green", "#3E8E5E", 0.6), parent=J["root"], loc=(0, -0.3, 0.2),
           scale=(0.95, 1.25, 0.45), outline=0.012)
    sphere("SleepBagTop", 0.42, material=mat("SB_green", "#3E8E5E"), parent=J["root"], loc=(0, 0.02, 0.42),
           scale=(1.0, 0.8, 0.6), outline=0.012)


# ============================================================ shots
def ep2_bob_walk():
    build_town()
    B = make_dog("Bob", (0, -1.2, 0), rot_z=R(90))
    c = cam_at((1.5, -2.45, 0.62), (-1.5, -1.2, 0.62), lens=35)
    cam_fill(c)

    def pose(i):
        t = i / 12
        B["root"].location.x = -2.5 + 1.05 * t
        dog_walk(B, t / 0.45)
        wag(B, t, 3.5)
        B["head"].rotation_euler.z = R(-18)
    return 16, pose


def ep2_bob_bored():
    build_kitchen()
    make_toys((0.15, 0.25, 0.25))
    B = make_dog("Bob", (0.15, 0.1, 0.32), rot_z=R(-15))
    dog_lie(B)
    dog_eyes(B, "bored")
    dog_mouth(B, "none")
    dog_look(B, 0.0, -0.01)
    B["head"].rotation_euler = (R(8), R(-8), 0)
    thought_bubble((0.95, -0.3, 2.05), s=0.75)
    make_stenley((0.95, -0.45, 1.83), s=0.75, color="#F7A8C4")
    c = cam_at((0.1, -3.3, 1.25), (0.35, 0, 1.25), lens=33)
    area("Key", (-1.5, -3, 3.5), (0, 0, 1.0), energy=450, size=4, color="#FFF1DC")
    return 1, lambda i: None


def ep2_holy():
    build_void(top="#5CE1FF", bottom="#7C3AED", light="#E8F7FF")
    gold = mat("S_gold", "#E8B64C", 0.25, metal=1.0)
    cyl("Ped", 0.62, 0.36, r2=0.56, material=gold, loc=(0, 0, 0.18), outline=0.012)
    cyl("PedTop", 0.5, 0.04, material=mat("PedVel", "#B8174F", 0.7), loc=(0, 0, 0.37))
    cup = make_stenley((0, 0, 0.39), s=1.9, color="#F7A8C4")
    rays = god_rays((0, 1.4, 1.0), n=16, length=7, color="#FFFFFF", strength=1.8)
    sps = [sparkle(f"Sp{i}", p, s) for i, (p, s) in enumerate(
        [((-0.75, -0.3, 1.6), 0.12), ((0.8, -0.2, 1.3), 0.1), ((-0.6, -0.5, 0.75), 0.07), ((0.65, -0.4, 1.95), 0.08),
         ((0.15, -0.6, 2.1), 0.06), ((-0.95, 0, 1.1), 0.06)])]
    cam_at((0, -3.4, 1.4), (0, 0, 1.05), lens=50)
    area("Key", (-2, -2.5, 3), (0, 0, 1.0), energy=420, size=3, color="#FFF4E6")
    area("RimP", (2.2, 1.2, 2.2), (0, 0, 1.0), energy=300, size=2, color="#FF7AC6")
    area("RimC", (-2.2, 1.2, 1.6), (0, 0, 1.0), energy=250, size=2, color="#7AE8FF")

    def pose(i):
        cup.rotation_euler.z = math.tau * i / 24
        rays.rotation_euler.y = 0.02 * i
        for k, s in enumerate(sps):
            v = 0.55 + 0.45 * math.sin(math.tau * (i / 8 + k * 0.37))
            s.scale = (v * [0.12, 0.1, 0.07, 0.08, 0.06, 0.06][k],) * 3
    return 24, pose


def _park():
    build_park()
    crowd = [("golden", (-2.2, 2.6, 0), 15, CUP_COLS[1]), ("dalmatian", (1.9, 2.8, 0), -20, CUP_COLS[3]),
             ("husky", (-0.4, 3.4, 0), 5, CUP_COLS[2]), ("black", (2.9, 1.6, 0), -35, CUP_COLS[4]),
             ("golden", (-3.2, 1.2, 0), 30, CUP_COLS[5]), ("dalmatian", (0.6, 1.5, 0), 0, CUP_COLS[0]),
             ("husky", (3.6, 3.6, 0), -10, CUP_COLS[1]), ("black", (-1.4, 1.9, 0), 20, CUP_COLS[3])]
    for k, (br, loc, rz, col) in enumerate(crowd):
        dog_with_cup(f"Pk{k}", br, loc, R(rz), cup=col)
    chi = make_dog("Chi", (-0.95, -0.55, 0), R(-12), "chihuahua", tag=None)
    make_stenley((-0.45, -0.4, 0), s=1.25, color=CUP_COLS[4], rot_z=R(-15), name="ChiCup")
    pug = dog_with_cup("Pug", "pug", (0.7, -0.15, 0), R(-8), cup=CUP_COLS[0], eyes="open")
    fl = dog_with_cup("Fluffy", "fluffy", (-1.8, 0.4, 0), R(18), cup=CUP_COLS[0])
    return chi, pug, fl


def ep2_park_wide():
    _park()
    c = cam_at((0, -4.5, 1.55), (0, 1.2, 0.5), lens=30)
    cam_fill(c, 260)
    return 1, lambda i: None


def ep2_park_chi():
    chi, pug, fl = _park()
    dog_look(chi, 0.03, 0.035, 1.25)
    chi["head"].rotation_euler = (R(-22), 0, R(-25))
    dog_mouth(chi, "smile")
    c = cam_at((-0.6, -2.2, 0.45), (-0.72, -0.5, 0.6), lens=38, dof=(1.7, 2.8))
    cam_fill(c, 200)
    return 1, lambda i: None


def ep2_park_pug():
    chi, pug, fl = _park()
    pug["head"].rotation_euler.z = R(-6)
    c = cam_at((0.9, -1.85, 0.7), (0.7, -0.15, 0.62), lens=42, dof=(1.75, 2.8))
    cam_fill(c, 200)
    return 1, lambda i: None


def ep2_park_fluffy():
    chi, pug, fl = _park()
    c = cam_at((-1.45, -1.35, 0.72), (-1.8, 0.4, 0.62), lens=42, dof=(1.8, 2.8))
    cam_fill(c, 200)
    return 1, lambda i: None


def ep2_sad():
    build_park()
    for k, (br, loc, rz, col) in enumerate([("golden", (-1.6, 2.2, 0), 15, CUP_COLS[1]), ("dalmatian", (1.4, 2.4, 0), -20, CUP_COLS[3]),
                                            ("husky", (0.1, 3.1, 0), 5, CUP_COLS[2])]):
        dog_with_cup(f"Pk{k}", br, loc, R(rz), cup=col)
    chi = make_dog("Chi", (0, -0.2, 0), R(0), "chihuahua", tag=None)
    dog_look(chi, 0, -0.025)
    sad_brows(chi)
    dog_mouth(chi, "oh")
    sphere("Tear", 0.03, material=mat("J_sweat", "#8FD3FF", 0.05, coat=1.0), parent=chi["head"], loc=(0.17, -0.3, -0.04),
           scale=(0.8, 0.5, 1.4))
    sphere("Tear2", 0.025, material=mat("J_sweat", "#8FD3FF"), parent=chi["head"], loc=(-0.16, -0.3, -0.09), scale=(0.8, 0.5, 1.4))
    c = cam_at((0.05, -1.6, 0.45), (0, -0.2, 0.42), lens=40, dof=(1.45, 2.4))
    cam_fill(c, 120, color="#AFC4FF")
    return 1, lambda i: None


def ep2_store():
    build_store_interior()
    J = make_johnny((-0.6, -0.45, 0), rot_z=R(12))
    worried_brows(J, 24)
    set_mouth(J["mouths"], "oh")
    look(J, 0, 0, 0.65)
    add_sweat(J, 2)
    J["arms"]["L"].rotation_euler = (0, R(70), 0)
    J["arms"]["R"].rotation_euler = (0, R(-70), 0)
    B = make_dog("Bob", (0.55, -0.6, 0), rot_z=R(-14))
    dog_mouth(B, "oh")
    dog_look(B, 0, 0, 0.6)
    c = cam_at((0.05, -3.9, 1.3), (0.05, 1.0, 1.6), lens=30)
    cam_fill(c, 160)
    return 1, lambda i: None


def ep2_product():
    setup_world(top="#FFFFFF", bottom="#F2F2F2", light="#FFFFFF", light_strength=1.0)
    box("Floor", (20, 20, 0.1), material=mat("PR_floor", "#F7F7F7", 0.6), loc=(0, 0, -0.05))
    make_stenley((0, 0, 0), s=2.2, color="#F7A8C4", rot_z=R(-20))
    cam_at((0, -3.6, 1.0), (0, 0, 0.75), lens=55)
    area("Key", (-2, -2.5, 3), (0, 0, 0.8), energy=500, size=4)
    area("Fill", (2.5, -1.5, 1.5), (0, 0, 0.8), energy=200, size=3)
    return 1, lambda i: None


def ep2_queue():
    build_town(store=True, dawn=True)
    breeds = ["golden", "pug", "husky", "dalmatian", "black", "fluffy", "chihuahua", "golden", "husky", "pug", "dalmatian",
              "black", "golden", "fluffy", "husky"]
    xs = [7.5 - k * 0.82 for k in range(len(breeds))]
    for k, (br, x) in enumerate(zip(breeds, xs)):
        D = make_dog(f"Ln{k}", (x, -1.35, 0), R(90 + (k % 3 - 1) * 6), br, tag=None)
        dog_eyes(D, "open")
    J = make_johnny((xs[-1] - 1.15, -1.1, 0), rot_z=R(15))
    sit_in_bag(J)
    set_eyes(J, "closed")
    set_mouth(J["mouths"], "oh")
    B = make_dog("Bob", (xs[-1] - 0.45, -1.45, 0), rot_z=R(-20))
    dog_lie(B)
    dog_eyes(B, "closed")
    dog_mouth(B, "none")
    c = cam_at((8.8, -5.6, 2.3), (5.8, -1.3, 0.8), lens=32)
    cam_fill(c, 200, color="#FFE2CC")
    end_x = xs[-1] - 0.8

    def pose(i):
        u = i / 35
        k = u * u * (3 - 2 * u)          # slow, even dolly along the whole line
        x = 8.8 + (end_x + 0.3 - 8.8) * k
        tx = 5.8 + (end_x - 5.8) * k
        move_cam(c, (x, -5.6 + 1.3 * k, 2.3 - 1.05 * k), (tx, -1.3, 0.8 - 0.1 * k))
    return 36, pose


def ep2_class():
    J = _shots._class([("SCARCITY", 0.55, 0.45, "y"), ("limited resources", 0.2, -0.15, "w"),
                       ("+ unlimited wants", 0.2, -0.5, "w")], (R(-20), R(-140), 0), "smile")
    B = make_dog("Bob", (0.62, -0.95, 0), rot_z=R(-18))
    dog_glasses(B)
    dog_mouth(B, "smile")
    B["head"].rotation_euler = (R(-6), 0, R(10))
    return 1, lambda i: None


def ep2_factory():
    build_factory()
    cups = [make_stenley((0, 0, 0.68), s=0.9, color=CUP_COLS[k], name=f"BeltCup{k}") for k in range(3)]
    breeds = list(BREEDS)
    rnd = random.Random(11)
    k = 0
    for sx in (-1, 1):
        for row in range(3):
            for j in range(5):
                x = sx * (1.25 + row * 0.8 + rnd.uniform(-0.1, 0.1))
                y = -0.8 + j * 1.15 + row * 0.35 + rnd.uniform(-0.15, 0.15)
                D = make_dog(f"Fd{k}", (x, y, 0), rot_z=R(-90 * sx + rnd.uniform(-20, 20)), breed=breeds[k % len(breeds)], tag=None)
                dog_look(D, -0.03 * sx, 0, 1.2)
                if k % 4 == 0:
                    dog_mouth(D, "oh")
                k += 1
    for i, (x, y) in enumerate([(-2.4, 3.5), (2.6, 2.6)]):
        thought_bubble((x, y, 2.3), s=0.55)
        make_stenley((x + 0.05, y - 0.2, 2.1), s=0.55, color=CUP_COLS[i + 2], name=f"TBcup{i}")
    c = cam_at((0, -4.4, 1.9), (0, 3.8, 1.3), lens=30)
    cam_fill(c, 200)

    def pose(i):
        for k, cp in enumerate(cups):
            cp.location.y = 4.6 - 2.2 * k - 2.2 * (i / 12)
    return 12, pose


def ep2_alley():
    build_alley()
    make_scalper((0, 1.6, 0))
    spot("AlleySpot", (0.6, 0.4, 3.6), (0, 1.5, 1.2), energy=3200, size_deg=40, color="#FFD9A0", blend=0.5)
    area("Rim", (0, 3.6, 2.5), (0, 1.5, 1.5), energy=300, size=2, color="#7A5CFF")
    c = cam_at((0.15, -2.6, 0.95), (0, 1.4, 1.45), lens=30)
    cam_fill(c, 180, color="#B0A4FF")
    return 1, lambda i: None


def ep2_card():
    build_kitchen()
    bpy.data.worlds["World"].node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25
    J = make_johnny((0, -0.6, 0))
    J["arms"]["R"].rotation_euler = (R(-140), R(4), 0)
    make_card(J["body"], (0.3, -0.37, 1.33), rot=(R(-8), 0, R(-12)))
    sparkle("CardSp", (0.52, -0.5, 1.55), 0.08, parent=J["body"])
    set_mouth(J["mouths"], "grin")
    look(J, 0.035, 0.01)
    J["brows"]["R"].location.z += 0.05
    J["brows"]["L"].rotation_euler.y = R(20)
    add_sweat(J, 1)
    c = cam_at((0.1, -3.0, 1.45), (0.15, -0.6, 1.3), lens=40)
    area("Key", (-1.2, -2.0, 2.6), (0, -0.6, 1.4), energy=250, size=2, color="#FFE2B8")
    area("Rim", (1.4, 0.6, 2.4), (0, -0.6, 1.4), energy=300, size=1.5, color="#FFB347")
    return 1, lambda i: None


def ep2_present():
    build_kitchen()
    J = make_johnny((-0.55, -0.35, 0), rot_z=R(38))
    J["arms"]["R"].rotation_euler = (R(-70), R(20), 0)
    J["arms"]["L"].rotation_euler = (R(-70), R(-20), 0)
    make_stenley((0, -0.43, 0.6), s=0.72, color="#F7A8C4", parent=J["body"], name="GiftCup")
    for i, p in enumerate([(-0.3, -0.6, 1.35), (0.32, -0.6, 1.25), (0.0, -0.75, 1.55)]):
        sparkle(f"GiftSp{i}", p, 0.07, parent=J["body"])
    set_mouth(J["mouths"], "grin")
    B = make_dog("Bob", (0.62, -0.2, 0), rot_z=R(-55))
    dog_look(B, -0.02, 0.01, 1.45)
    dog_mouth(B, "oh")
    c = cam_at((0, -3.8, 1.2), (0, 0, 1.0), lens=32)
    area("KitchenKey", (-1.5, -3, 3.5), (0, 0, 1.2), energy=500, size=4, color="#FFF1DC")
    return 1, lambda i: None


def ep2_toilet():
    toilet = build_bathroom()
    B = make_dog("Bob", (0.4, 0.42, 0.0), rot_z=R(180))
    B["body"].rotation_euler.x = R(-38)
    B["body"].location.z = 0.12
    B["legs"]["FL"].rotation_euler.x = R(-40)
    B["legs"]["FR"].rotation_euler.x = R(-40)
    B["legs"]["BL"].rotation_euler.x = R(38)
    B["legs"]["BR"].rotation_euler.x = R(38)
    B["head"].rotation_euler.x = R(48)
    cup = make_stenley((-0.85, -0.55, 0), s=0.8, color="#F7A8C4", rot_z=R(40), name="Ignored")
    spot("CupSpot", (-0.85, -0.9, 2.6), (-0.85, -0.55, 0.3), energy=250, size_deg=25, color="#FFE7C2", blend=0.4)
    c = cam_at((-1.7, -1.5, 0.95), (0.25, 0.65, 0.55), lens=32)
    cam_fill(c, 60)
    bpy.context.scene.view_settings.exposure = -0.9

    def pose(i):
        t = i / 12
        wag(B, t, 4.0, 40)
        B["head"].rotation_euler.x = R(48 + 6 * math.sin(t * math.tau * 4))
    return 12, pose


def ep2_mom_door():
    n, pose = _shots.h1_mom_door()
    hand = bpy.data.objects["M_hand_L"]
    bpy.data.objects["M_arm_L"].rotation_euler = (R(-35), R(20), 0)
    make_receipt(hand, (0, -0.05, -0.02), rot=(R(30), 0, 0), length=1.25, glow=True)
    return n, pose


def ep2_mom_close():
    n, pose = _shots.h2_mom_close()
    bpy.data.objects["M_arm_L"].rotation_euler = (R(-138), R(-7), 0)
    make_receipt(bpy.data.objects["M_body"], (-0.39, -0.47, 1.98), rot=(R(-8), 0, R(8)), length=0.9)
    return n, pose


def ep2_boom():
    n, pose1 = _shots.h3_boom()
    B = make_dog("Bob", (9.3, -2.0, 0), rot_z=R(-10))
    dog_mouth(B, "oh")
    dog_look(B, 0, 0, 0.6)
    bpy.data.objects["Johnny"].location.x = 8.2

    def pose(i):
        pose1(i)
        t = i / 14
        J = bpy.data.objects["Johnny"]
        J.location.x -= 0.4
        B["root"].location = (9.3 + 1.6 * t, -2.0 - 1.0 * t, 6.4 * t - 1.8 * t * t)
        B["root"].rotation_euler = (R(220 * t), R(-160 * t), R(-80 * t))
        wag(B, t, 6, 50)
    return n, pose


SHOTS2 = {f.__name__: f for f in [ep2_bob_walk, ep2_bob_bored, ep2_holy, ep2_park_wide, ep2_park_chi, ep2_park_pug,
                                  ep2_park_fluffy, ep2_sad, ep2_store, ep2_product, ep2_queue, ep2_class, ep2_factory,
                                  ep2_alley, ep2_card, ep2_present, ep2_toilet, ep2_mom_door, ep2_mom_close, ep2_boom]}

if __name__ == "__main__":
    args = sys.argv[1:]
    prev, bl = "preview" in args, "blend" in args
    names = [a for a in args if a not in ("preview", "blend")] or list(SHOTS2)
    for nm in names:
        run(nm, prev, bl, shots=SHOTS2, scene_dir="scenes/ep2")
