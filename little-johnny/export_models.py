"""Build a character/prop line-up and save it as models/little_johnny_characters.blend.
usage: python export_models.py [render]   (render = also save models/character_sheet.png)"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from sets_ep2 import *
from shots import save_blend, cam_at

R = math.radians
ROOT = os.path.dirname(os.path.abspath(__file__))

reset()
box("Floor", (40, 20, 0.1), material=mat("SheetFloor", "#F3EFE7", 0.8), loc=(0, 3, -0.05))
box("Back", (40, 0.2, 12), material=mat("SheetBack", "#FFF8EE", 0.9), loc=(0, 4, 6))
setup_world(top="#FFFFFF", bottom="#F5F0E8", light="#FFFFFF", light_strength=0.9)
lab = mat("SheetLabel", "#3A3A44", 0.6)


def label(txt, x, y=-0.9):
    text(f"L_{txt}", txt, 0.16, lab, font=FONT_XBOLD, loc=(x, y, 0.01), rot=(0, 0, 0), extrude=0.005, bevel=0)


# characters (front row)
make_johnny((-6.0, 0, 0)); label("Little Johnny", -6.0)
make_mom((-4.4, 0, 0)); label("Mom", -4.4)
make_mom((-3.0, 0, 0), silhouette=True, slipper=True); label("Mom (angry)", -3.0)
make_dog("Bob", (-1.6, 0, 0)); label("Bob", -1.6)
for k, br in enumerate(["chihuahua", "pug", "fluffy", "husky", "dalmatian", "golden", "black"]):
    x = -0.4 + k * 0.95
    make_dog(f"Breed_{br}", (x, 0, 0), breed=br, tag=None)
    label(br, x)
make_scalper((6.6, 0.3, 0)); label("Shady dog", 6.6, -0.9)
# props (back row)
make_stenley((-5.5, 2.2, 0), s=1.6); label("Stenley", -5.5, 1.3)
make_milkshake((-4.2, 2.2, 0), scale=0.8); label("Milkshake", -4.2, 1.3)
make_milk((-3.0, 2.2, 0), s=1.0, face="sad"); label("Milk", -3.0, 1.3)
make_bill(loc=(-1.9, 2.2, 0.5), rot=(R(-10), 0, 0), s=1.5); label("$10 bill", -1.9, 1.3)
slip_parent = empty("SlipperHolder", (-0.8, 2.2, 0.1))
make_slipper(slip_parent, loc=(0, 0, 0), rot=(0, 0, 0)); label("Slipper", -0.8, 1.3)
make_card(empty("CardHolder", (0.3, 2.2, 0.4)), (0, 0, 0), rot=(R(-10), 0, 0)); label("Mom's card", 0.3, 1.3)
make_receipt(empty("ReceiptHolder", (1.3, 2.2, 1.0)), (0, 0, 0), length=0.9); label("Receipt", 1.3, 1.3)
make_toys((2.8, 2.3, 0.25)); label("Bob's toys", 2.8, 1.3)

sun(2.6, rot=(55, 0, -25))
area("SheetKey", (0, -8, 6), (0, 1, 0.8), energy=3000, size=10, color="#FFFFFF")
cam_at((0.3, -11.5, 3.2), (0.3, 1.0, 0.75), lens=40)
s = render_setup(res=(1920, 1080), samples=48)
save_blend(os.path.join(ROOT, "models", "little_johnny_characters.blend"))
if "render" in sys.argv:
    s.render.filepath = os.path.join(ROOT, "models", "character_sheet.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED sheet")
