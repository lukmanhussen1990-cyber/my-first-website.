"""Episode 27: a flat phone-screen shot (the crop tool, the post) written straight from its screen images, with a
slow zoom/pan (Pillow, system Python). Usage: python3 screen_fx.py <shot_screen.json> (written by render_shot.py
from shots.TWO_D: seq = [[first frame, image], ...], zoom = [[frame, scale], ...], pan = [[frame, cx, cy], ...];
or tag = {...}: the sponsor end tag, see tag())."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageFilter

P = json.load(open(sys.argv[1]))
name, mode, outd = P["name"], P["mode"], P["outd"]
W, H = 720, 1280
seq = sorted(P.get("seq", []))
cache = {}


def save(im, f):
    if mode == "preview":
        im.save(os.path.join(outd, f"{name}_p{f:03d}.png"))
    else:
        os.makedirs(os.path.join(outd, name), exist_ok=True)
        im.save(os.path.join(outd, name, f"f_{f:04d}.png"))


def tag(T):
    """The sponsor end tag: the story's last frame holds (upscaled exactly as scripts/tools/upscale.py does, so the
    cut can't be seen), then dims and softens while the phone still (shots.tagphone) slides up from below the frame,
    a little tilted, overshoots and settles (sub-pixel placement, premultiplied alpha, a soft shadow under it)."""
    bg0 = Image.open(T["bg"]).convert("RGB")
    if bg0.size != (W, H):
        bg0 = bg0.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.2, percent=55, threshold=2))
    ph = Image.open(T["phone"]).convert("RGBA")
    ph = ph.crop(ph.split()[3].getbbox())
    ph_h = int(round(T["h"] * H)); ph_w = int(round(ph.width * ph_h / ph.height))
    ph = ph.convert("RGBa").resize((ph_w, ph_h), Image.LANCZOS)
    pad = 40                                                       # (room for the shadow's blur)
    big = Image.new("RGBa", (ph_w + 2 * pad, ph_h + 2 * pad), (0, 0, 0, 0)); big.paste(ph, (pad, pad))
    sh = big.split()[3].filter(ImageFilter.GaussianBlur(13))
    c_in = (big.width / 2, big.height / 2)
    smooth = lambda t: t * t * (3 - 2 * t)
    clamp = lambda t: min(1.0, max(0.0, t))

    def back(t, k=0.5):                                            # ease-out with a small overshoot (~2 %)
        t -= 1.0
        return 1.0 + (k + 1) * t ** 3 + k * t ** 2

    dims = {}
    s0, s1 = T["slide"]; d0, d1 = T["dim"]
    y1 = T["cy"] * H; y0 = H + ph_h / 2 + pad + 10
    for f in P["frames"]:
        dm = round(smooth(clamp((f - d0) / max(1, d1 - d0))), 3)
        if dm not in dims:
            b = bg0.filter(ImageFilter.GaussianBlur(4.0 * dm)) if dm > 0 else bg0
            dims[dm] = np.asarray(b, np.float32) * (1.0 - 0.42 * dm)
        out = dims[dm].copy()
        t = clamp((f - s0) / max(1, s1 - s0))
        e = back(t) if t < 1 else 1.0
        cy = y0 + (y1 - y0) * e
        if cy - ph_h / 2 - pad < H:                                # (on screen at all)
            th = math.radians(7.0 * (1.0 - e))
            a, b_, d, e_ = math.cos(th), math.sin(th), -math.sin(th), math.cos(th)
            for img, off, kind in ((sh, (0.0, 16.0), "shadow"), (big, (0.0, 0.0), "phone")):
                cx_, cy_ = W / 2 + off[0], cy + off[1]
                data = (a, b_, c_in[0] - (a * cx_ + b_ * cy_), d, e_, c_in[1] - (d * cx_ + e_ * cy_))
                layer = np.asarray(img.transform((W, H), Image.AFFINE, data, resample=Image.BICUBIC), np.float32) / 255.0
                if kind == "shadow":
                    out *= (1.0 - 0.55 * layer)[..., None]
                else:
                    al = layer[..., 3:4]
                    out = out * (1.0 - al) + layer[..., :3] * 255.0
        save(Image.fromarray(np.uint8(np.clip(out + 0.5, 0, 255))), f)
    print("SCREEN_FX tag", name, len(P["frames"]))


if "tag" in P:
    tag(P["tag"])
    sys.exit(0)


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
    save(im, f)
print("SCREEN_FX", name, len(P["frames"]))
