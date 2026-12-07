# Build and render one "Smooch" shot (same modes as the Larry series render_shot.py).
# Usage: blender -b --python smooch/render_shot.py -- <shot> <outdir> [preview|motion|draft|fast|full|blend] [samples] [f0] [f1]
import bpy, sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "larry", "scripts")]   # this folder first: its cuts.py/shots.py win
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
for _o in bpy.data.objects:                         # jittered soft shadows: without, a shadowed light's penumbras are
    if _o.type == "LIGHT" and _o.data.use_shadow:   # grainy at these sample counts (same render time)
        _o.data.use_shadow_jitter = True
if NAME in getattr(shots, "TWO_D", {}):            # a flat phone-screen shot: the frames come from the screen images
    import json, subprocess, cuts                  # (Pillow, system Python), not from a render
    os.makedirs(OUTD, exist_ok=True)
    L = cuts.DESIGN.get(NAME, n)
    frames = sorted({1, max(1, L // 2), L}) if MODE == "preview" else list(range(F0 or 1, (F1 or n) + 1))
    pj = os.path.join(OUTD, f"{NAME}_screen.json")
    json.dump({"name": NAME, "mode": MODE, "outd": OUTD, "n": n, "frames": frames, **shots.TWO_D[NAME]}, open(pj, "w"))
    r = subprocess.run(["python3", os.path.join(HERE, "screen_fx.py"), pj], capture_output=True, text=True)
    print(r.stdout, r.stderr)
    if r.returncode:
        raise SystemExit("screen_fx failed")
    print(f"SHOT_DONE {NAME} frames={n} secs=0.0")
    raise SystemExit(0)
sc = bpy.context.scene
tl = os.environ.get("TEXLIM", "OFF")                 # optional texture cap (it did NOT cut the ~9 GB of a render
if tl != "OFF":                                      # with subdivided characters: use SUBDIV=0 for that)
    bpy.context.preferences.system.gl_texture_limit = f"CLAMP_{tl}"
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
if post and MODE not in ("blend", "motion") and not os.environ.get("NO_POST"):   # (NO_POST=1: the raw render)     # the phone's overlay and flash, over the rendered frames (Pillow:
    import json, subprocess                      # system Python, outside Blender)
    pj = os.path.join(OUTD, f"{NAME}_post.json")
    rng = (1, 99999) if MODE == "preview" else (sc.frame_start, end if MODE in ("fast", "full") else sc.frame_end)
    json.dump({"name": NAME, "mode": MODE, "outd": OUTD, "range": rng, **post}, open(pj, "w"))
    r = subprocess.run(["python3", os.path.join(os.path.dirname(os.path.abspath(__file__)), "post_fx.py"), pj],
                       capture_output=True, text=True)
    print(r.stdout, r.stderr)
    if r.returncode:
        raise SystemExit("post_fx failed")
print(f"SHOT_DONE {NAME} frames={n} secs={time.time() - t0:.1f}")
