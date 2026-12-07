"""Effects composited over a shot's rendered frames (Pillow + numpy, system Python): black and white ("gray": the
Smooch "what you could do" shots); from episode 28 the phone camera's overlay and flash and the ultrasound look.
Usage: python3 post_fx.py <shot_post.json>        (written by render_shot.py from shots.POST)
       python3 post_fx.py --one <src.png> <out.png>  (the clinic monitor's still: one baby, landscape)"""
import glob, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FS = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"


def _font(sz):
    try:
        return ImageFont.truetype(FS, sz)
    except OSError:
        return ImageFont.load_default()


def ultra(im, U, frame, apex=(0.5, 0.075), half=26.0, r0=0.07, r1=0.86, ui=True):
    """The ultrasound look over a rendered frame: grey levels (bright tissue, dark fluid), speckle, depth falloff,
    the scan fan (apex at the top), a dark monitor around it, readouts, a depth scale and the A/B labels."""
    W, H = im.size
    rng = np.random.default_rng(int(U.get("seed", 27)) * 1000 + frame)
    g = np.asarray(im.convert("L"), dtype=np.float32) / 255.0
    lo, hi, gam = U.get("levels", (0.05, 0.55, 0.9))
    g = np.clip((g - lo) / (hi - lo), 0, 1) ** gam
    sc = max(1.0, W / 360.0)
    ch, cw = int(H / (2.2 * sc)) + 1, int(W / (2.2 * sc)) + 1          # (speckle blobs ~2 px at preview size)
    sp = rng.rayleigh(0.75, (ch, cw)).astype(np.float32)
    sp = np.asarray(Image.fromarray(np.uint8(np.clip(sp / 3.0 * 255, 0, 255))).resize((W, H), Image.BILINEAR),
                    np.float32) / 255.0 * 3.0
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ax, ay = W * apex[0], H * apex[1]
    dx, dy = xx - ax, yy - ay
    r = np.sqrt(dx * dx + dy * dy) / H
    ang = np.degrees(np.arctan2(dx, dy))
    wob = 0.012 * np.sin(np.radians(ang) * 7.0 + 1.3) + 0.008 * np.sin(np.radians(ang) * 13.0)
    band = (0.75 * np.exp(-((r - r0 - 0.035) / 0.022) ** 2)            # (the skin layers under the probe, and the
            + 0.8 * np.exp(-((r - (r1 - 0.075) - wob) / 0.03) ** 2))   # womb's wall at the bottom of the fan)
    g = np.maximum(g, band)
    g = g * (0.5 + 0.5 * sp)
    fine = np.abs(rng.normal(0, 1, (H, W)).astype(np.float32))
    g = g + 0.04 * fine * np.where(g < 0.12, 1.0, 0.3)               # (faint grain in the dark fluid)
    feather = 0.6 * sc / H
    mask = (np.clip((half - np.abs(ang)) / 0.8, 0, 1) * np.clip((r - r0) / max(feather, 1e-4), 0, 1)
            * np.clip((r1 - r) / max(feather, 1e-4), 0, 1))
    gain = 1.08 - 0.5 * np.clip((r - r0) / (r1 - r0), 0, 1)           # (the far field fades)
    g = np.clip(g * gain, 0, 1) * mask
    base = Image.fromarray(np.uint8(g * 255)).filter(ImageFilter.GaussianBlur(0.55 * sc))
    a = np.asarray(base, np.float32)
    rgb = np.stack([a * 0.95 + 6 * (1 - mask), a * 0.97 + 7 * (1 - mask), a + 10 * (1 - mask)], -1)   # (cool grey, the
    out = Image.fromarray(np.uint8(np.clip(rgb, 0, 255)))                                              # screen's dark)
    if not ui:
        return out
    d = ImageDraw.Draw(out)
    fs = max(9, int(W * 0.034))
    f, fb = _font(fs), _font(int(fs * 1.5))
    col = (205, 212, 220)
    x0, y0 = int(W * 0.045), int(H * 0.02)
    for k, t in enumerate(("OB", "2D  B-MODE")):
        d.text((x0, y0 + k * int(fs * 1.3)), t, font=f, fill=col)
    for k, t in enumerate(("FR 28", "D 14.0 cm", "G 62")):
        tw = d.textlength(t, font=f)
        d.text((W - x0 - tw, y0 + k * int(fs * 1.3)), t, font=f, fill=col)
    th = math.radians(half)                                            # depth scale along the fan's right edge
    for k in range(15):
        rr = r0 + (r1 - r0) * k / 14.0
        px, py = ax + math.sin(th) * rr * H, ay + math.cos(th) * rr * H
        ln = (0.012 if k % 2 else 0.022) * W
        if px + ln + 2 < W:
            d.line((px + 3, py, px + 3 + ln, py), fill=col, width=max(1, int(sc * 0.7)))
            if k % 4 == 0 and px + ln + 6 + fs < W:
                d.text((px + 6 + ln, py - fs * 0.55), str(k), font=f, fill=col)
    pl = (ax - math.sin(th) * 0.45 * H, ay + math.cos(th) * 0.45 * H)   # the focus marker on the left edge
    s_ = fs * 0.5
    d.polygon([(pl[0] - 4 - s_, pl[1] - s_ * 0.7), (pl[0] - 4, pl[1]), (pl[0] - 4 - s_, pl[1] + s_ * 0.7)], fill=col)
    for lab, lx, ly in U.get("labels", []):
        px, py = lx * W, ly * H
        tw = d.textlength(lab, font=fb)
        d.text((px - tw / 2, py - fs * 1.6), lab, font=fb, fill=(240, 244, 250), stroke_width=max(1, int(sc)),
               stroke_fill=(0, 0, 0))
    return out


def one(src, dst):
    """The clinic monitor's still (one baby): a landscape crop of a raw sh26 frame, scanned."""
    im = Image.open(src).convert("RGB")
    W, H = im.size
    ch = int(W * 840 / 1240)
    y0 = max(0, int(H * 0.42 - ch / 2))
    im = im.crop((0, y0, W, y0 + ch)).resize((1240, 840), Image.LANCZOS)
    ultra(im, {"seed": 4}, 1, apex=(0.5, 0.04), half=38.0, r0=0.06, r1=0.93).save(dst)
    print("ULTRA_ONE", dst)


if __name__ == "__main__":
    if sys.argv[1] == "--one":
        one(sys.argv[2], sys.argv[3])
        raise SystemExit(0)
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
    U = P.get("ultra")
    G = P.get("gray")
    f_lo, f_hi = P.get("range", (1, 99999))          # (only this run's frames: a chunked render must not stack it)
    for pth in pngs:
        f = frame_of(pth)
        if not f_lo <= f <= f_hi:
            continue
        im = Image.open(pth).convert("RGBA")
        if U:
            im = ultra(im.convert("RGB"), U, f).convert("RGBA")
        if G:                                        # black and white (the "what you could do" shots), a bit more contrast
            g = np.asarray(im.convert("L"), dtype=np.float32) / 255.0
            g = Image.fromarray(np.uint8(np.clip((g - 0.02) / 0.9, 0, 1) ** 0.95 * 255))
            im = Image.merge("RGBA", (g, g, g, im.getchannel("A")))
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
