# Render "the perfect photo": sh24's set seen by the phone on the tripod at the snap (720 x 1280, many samples).
# Usage: blender -b --python ep26/render_photo.py -- <out.png> [samples]
import bpy, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "scripts")]
import lib, shots

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
SPP = int(argv[1]) if len(argv) > 1 else 48
lib.reset(samples=SPP)
shots.PHOTO_MODE[0] = True
n = shots.SHOTS["sh24"]()
lib.set_frames(n)
sc = bpy.context.scene
cam, f = shots.PHOTO_CAM[0], shots.PHOTO_CAM[1]
sc.camera = cam
sc.frame_set(f)
sc.render.resolution_percentage = 100
sc.eevee.taa_render_samples = SPP
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("PHOTO_DONE", OUT)
