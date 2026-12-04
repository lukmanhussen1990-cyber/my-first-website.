"""Episode 27: the phone camera's overlay and flash, composited over a shot's rendered frames (Pillow, system Python).
Usage: python3 post_fx.py <shot_post.json>  (written by render_shot.py from shots.POST)."""
import glob, json, os, sys
from PIL import Image

P = json.load(open(sys.argv[1]))
name, mode, outd = P["name"], P["mode"], P["outd"]
if mode == "preview":
    pngs = sorted(glob.glob(os.path.join(outd, f"{name}_p*.png")))
    frame_of = lambda p: int(os.path.basename(p).rsplit("_p", 1)[1].split(".")[0])
else:
    pngs = sorted(glob.glob(os.path.join(outd, name, "f_*.png")))
    frame_of = lambda p: int(os.path.basename(p)[2:].split(".")[0])
ui = Image.open(P["ui"]).convert("RGBA") if P.get("ui") else None
fl = P.get("flash")
f_lo, f_hi = P.get("range", (1, 99999))          # (only this run's frames: a chunked render must not stack it)
for pth in pngs:
    f = frame_of(pth)
    if not f_lo <= f <= f_hi:
        continue
    im = Image.open(pth).convert("RGBA")
    if fl:
        f0, nw, fade = fl
        a = 0.0
        if f0 <= f < f0 + nw:
            a = 1.0
        elif f >= f0 + nw:
            a = max(0.0, 1.0 - (f - f0 - nw + 1) / (fade + 1))
        if a > 0:
            im = Image.blend(im, Image.new("RGBA", im.size, (255, 255, 255, 255)), a)
    if ui:
        im.alpha_composite(ui.resize(im.size, Image.LANCZOS))
    im.convert("RGB").save(pth)
print("POST_FX", name, len(pngs))
