# Build and render one Episode 26 shot (same modes as scripts/render_shot.py).
# Usage: blender -b --python ep26/render_shot.py -- <shot> <outdir> [preview|motion|draft|fast|full|blend] [samples] [f0] [f1]
import bpy, sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "scripts")]   # ep2 first: its cuts.py/shots.py win
import lib, shots

argv = sys.argv[sys.argv.index("--") + 1:]
NAME, OUTD = argv[0], argv[1]
MODE = argv[2] if len(argv) > 2 else "full"
SPP = int(argv[3]) if len(argv) > 3 else 6
F0 = int(argv[4]) if len(argv) > 4 else None   # optional sub-range (resume a partial render)
F1 = int(argv[5]) if len(argv) > 5 else None

lib.reset(samples=SPP)
n = shots.SHOTS[NAME]()
lib.set_frames(n)
sc = bpy.context.scene
os.makedirs(OUTD, exist_ok=True)
t0 = time.time()
if MODE == "preview":
    import cuts
    L = cuts.DESIGN.get(NAME, n)              # stills at the start, middle and end of the keyed (design) length
    sc.render.resolution_percentage = 50
    sc.eevee.taa_render_samples = min(SPP, 4)
    for f in sorted({1, max(1, L // 2), L}):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(OUTD, f"{NAME}_p{f:03d}.png")
        bpy.ops.render.render(write_still=True)
elif MODE == "motion":                      # motion check: every 3rd frame, small and fast (lag / pops / jitter)
    import cuts
    sc.frame_end = cuts.DESIGN.get(NAME, n)   # the keyed (design) length
    sc.render.resolution_percentage = 20
    sc.eevee.taa_render_samples = 1
    sc.frame_step = 3
    sc.render.filepath = os.path.join(OUTD, NAME, "m_")
    bpy.ops.render.render(animation=True)
elif MODE == "draft":                       # preview video: half size, every 2nd frame (held at assembly)
    sc.render.resolution_percentage = 50
    sc.eevee.taa_render_samples = SPP
    sc.frame_step = 2
    sc.render.filepath = os.path.join(OUTD, NAME, "f_")
    bpy.ops.render.render(animation=True)
elif MODE == "blend":
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTD, NAME + ".blend"))
else:
    if MODE == "fast":                       # draft-final: 75% resolution, 2 samples (upscaled at assembly)
        sc.render.resolution_percentage = 75
        sc.eevee.taa_render_samples = int(os.environ.get("FAST_SPP", "2"))
    sc.render.filepath = os.path.join(OUTD, NAME, "f_")
    if F0:
        sc.frame_start = F0
    if F1:
        sc.frame_end = F1
    fz = getattr(shots, "FREEZE", {}).get(NAME)          # a snap: render to the frozen frame, then copy it
    end = sc.frame_end
    if fz and fz < end:
        sc.frame_end = fz
    if sc.frame_start <= sc.frame_end:
        bpy.ops.render.render(animation=True)
    if fz and fz < end:
        import shutil
        src = os.path.join(OUTD, NAME, f"f_{fz:04d}.png")
        for f in range(max(fz + 1, sc.frame_start), end + 1):
            shutil.copyfile(src, os.path.join(OUTD, NAME, f"f_{f:04d}.png"))
post = getattr(shots, "POST", {}).get(NAME)
if post and MODE != "blend":                     # the phone's overlay and flash, over the rendered frames
    import glob
    from PIL import Image
    pngs = sorted(glob.glob(os.path.join(OUTD, f"{NAME}_p*.png"))) if MODE == "preview" else \
        sorted(glob.glob(os.path.join(OUTD, NAME, "f_*.png")))
    ui = Image.open(post["ui"]).convert("RGBA") if post.get("ui") else None
    fl = post.get("flash")
    for pth in pngs:
        f = int(pth.rsplit("_p" if MODE == "preview" else "f_", 1)[1].split(".")[0])
        im = Image.open(pth).convert("RGBA")
        if fl:
            f0, nw, fade = fl
            a = 1.0 if f0 <= f < f0 + nw else max(0.0, 1.0 - (f - f0 - nw + 1) / (fade + 1)) if f >= f0 + nw else 0.0
            if a > 0:
                im = Image.blend(im, Image.new("RGBA", im.size, (255, 255, 255, 255)), a)
        if ui:
            im.alpha_composite(ui.resize(im.size, Image.LANCZOS))
        im.convert("RGB").save(pth)
print(f"SHOT_DONE {NAME} frames={n} secs={time.time() - t0:.1f}")
