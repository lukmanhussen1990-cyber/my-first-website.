# Portraits of the main guy for the photos on Larry and Dale's bedroom wall (Episode 23).
# Usage: blender -b --python ep23/make_portrait.py -- <out_dir>
# Writes photo_you1..4.png (600x800): head and shoulders, different looks (smile, asleep, eating, candid side view).
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "scripts"), os.path.join(HERE, "..", "world")]
import lib, cast
from lib import Cam, area, point

OUT = sys.argv[sys.argv.index("--") + 1]
os.makedirs(OUT, exist_ok=True)
SMILE = {"mouthSmileLeft": 0.75, "mouthSmileRight": 0.75, "cheekSquintLeft": 0.35, "cheekSquintRight": 0.35}
ASLEEP = {"eyeBlinkLeft": 1.0, "eyeBlinkRight": 1.0, "mouthSmileLeft": 0.2, "mouthSmileRight": 0.2}
CHEW = {"jawOpen": 0.3, "mouthFunnel": 0.3}
LOOKS = [("photo_you1", SMILE, (0.0, -0.75, 0.04), (0.92, 0.82, 0.86)),
         ("photo_you2", ASLEEP, (0.12, -0.7, 0.1), (0.62, 0.76, 0.98)),
         ("photo_you3", CHEW, (-0.25, -0.68, 0.02), (0.98, 0.9, 0.7)),
         ("photo_you4", {}, (0.62, -0.42, 0.0), (0.75, 0.9, 0.75))]
for name, expr, off, bg in LOOKS:
    lib.reset(samples=8)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 600, 800
    lib.world_color(bg, 1.0)
    lib.plane("bg", (6, 6), (0, 1.2, 1.5), lib.mat_flat("bgm", bg, rough=1.0), rot=(90, 0, 0))
    you = cast.you((0, 0, 0), subdiv=True)
    you.hold("137_28", 3700)
    keys = {k: 0.0 for k in ("jawOpen", "mouthFunnel", "eyeBlinkLeft", "eyeBlinkRight", "mouthSmileLeft",
                             "mouthSmileRight", "cheekSquintLeft", "cheekSquintRight")}
    keys.update(expr)
    you.expr(1, keys)
    sc.frame_set(1); bpy.context.view_layer.update()
    hd = you.world("Head")
    c = Cam(lens=60, loc=(hd.x + off[0], hd.y + off[1], hd.z + off[2] + 0.02), target=(hd.x, hd.y, hd.z - 0.02))
    area("key", (hd.x + 0.6, hd.y - 0.8, hd.z + 0.5), (hd.x, hd.y, hd.z), energy=60, size=1.0, color=(1.0, 0.95, 0.9))
    area("fill", (hd.x - 0.8, hd.y - 0.6, hd.z + 0.1), (hd.x, hd.y, hd.z), energy=25, size=1.5, color=(0.9, 0.95, 1.0))
    lib.set_frames(1)
    sc.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
print("PORTRAITS_DONE")
