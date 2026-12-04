"""Episode 26: a flat phone-screen shot (the crop tool, the post) written straight from its screen images, with a
slow zoom/pan (Pillow, system Python). Usage: python3 screen_fx.py <shot_screen.json> (written by render_shot.py
from shots.TWO_D: seq = [[first frame, image], ...], zoom = [[frame, scale], ...], pan = [[frame, cx, cy], ...])."""
import json, os, sys
from PIL import Image

P = json.load(open(sys.argv[1]))
name, mode, outd = P["name"], P["mode"], P["outd"]
W, H = 720, 1280
seq = sorted(P["seq"])
cache = {}


def img_at(f):
    cur = seq[0][1]
    for f0, pth in seq:
        if f >= f0:
            cur = pth
    if cur not in cache:
        cache[cur] = Image.open(cur).convert("RGB").resize((W, H), Image.LANCZOS)
    return cache[cur]


def interp(keys, f):
    keys = sorted(keys)
    if f <= keys[0][0]:
        return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= f <= b[0]:
            t = (f - a[0]) / max(1, b[0] - a[0])
            t = t * t * (3 - 2 * t)
            return [x + (y - x) * t for x, y in zip(a[1:], b[1:])]
    return keys[-1][1:]


for f in P["frames"]:
    im = img_at(f)
    z, = interp(P.get("zoom", [[1, 1.0]]), f)
    cx, cy = interp(P.get("pan", [[1, 0.5, 0.5]]), f)
    if abs(z - 1.0) > 1e-4:
        cw, ch = W / z, H / z
        x0 = min(max(cx * W - cw / 2, 0.0), W - cw); y0 = min(max(cy * H - ch / 2, 0.0), H - ch)
        im = im.transform((W, H), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BICUBIC)
    if mode == "preview":
        im.save(os.path.join(outd, f"{name}_p{f:03d}.png"))
    else:
        os.makedirs(os.path.join(outd, name), exist_ok=True)
        im.save(os.path.join(outd, name, f"f_{f:04d}.png"))
print("SCREEN_FX", name, len(P["frames"]))
