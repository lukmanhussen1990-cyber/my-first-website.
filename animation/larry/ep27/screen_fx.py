"""Episode 27: a flat phone-screen shot (the crop tool, the post) written straight from its screen images, with a
slow zoom/pan (Pillow, system Python). Usage: python3 screen_fx.py <shot_screen.json> (written by render_shot.py
from shots.TWO_D: seq = [[first frame, image], ...], zoom = [[frame, scale], ...], pan = [[frame, cx, cy], ...];
or cta = {...}: the sponsor CTA, see cta())."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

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


INTER = "/usr/share/fonts/opentype/inter/"
_fonts = {}


def fnt(face, size):
    k = (face, max(6, int(size)))
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(INTER + face, k[1])
    return _fonts[k]


def fit(face, text, width):
    """The font of `face` at which `text` is `width` wide."""
    x0, _, x1, _ = fnt(face, 100).getbbox(text)
    return fnt(face, 100 * width / max(1, x1 - x0))


smooth = lambda t: t * t * (3 - 2 * t)
clamp = lambda t: min(1.0, max(0.0, t))


def back(t, k=0.5):                                                # ease-out with a small overshoot (~2 %)
    t -= 1.0
    return 1.0 + (k + 1) * t ** 3 + k * t ** 2


class App:
    """Flashloop's Faceless Studio on the phone, as the sponsor's example shows it (dark), drawn at twice the
    screen's size and halved (smooth edges): the tabs, the title, the prompt card (an empty reference slot - no
    picture of ours goes in -, the prompt typing itself, Generate, the options), the progress bar, two version
    cards (rings counting up, then the options: the images Flashloop made for this, labelled), COMMENT A OR B and
    the code card. Nothing on it says Flashloop makes our episodes (the example's "Flashloop makes every episode
    here." line is left out)."""
    BG, DOT = (17, 19, 23), (33, 36, 42)
    CARD, EDGE = (27, 30, 35), (46, 50, 58)
    TXT, SUB, FAINT = (238, 240, 244), (152, 158, 168), (112, 118, 128)
    OR, YEL = (255, 112, 32), (255, 208, 64)

    def __init__(self, T, Ws, Hs):
        self.T, self.c = T, T["cues"]
        self.w, self.h = 2 * Ws, 2 * Hs
        self.cw = int(self.X(0.4425))                              # a version card (square)
        self.cards = [(self.X(0.045), self.Y(0.405)), (self.X(0.5125), self.Y(0.405))]
        self.fp = fnt("Inter-Medium.otf", self.F(0.034))           # the prompt
        self.lines = self.wrap(T["prompt"], self.fp, self.X(0.47))
        self.base = self._base()
        self.opts = [self._option(i) for i in range(2)]
        self.code = self._code()
        self.comment = self._comment()

    def X(self, fx):
        return fx * self.w

    def Y(self, fy):
        return fy * self.h

    def F(self, fs):
        return int(round(fs * self.w))

    @staticmethod
    def wrap(text, f, width):
        lines, cur = [], ""
        for w_ in text.split():
            t = (cur + " " + w_).strip()
            if cur and f.getlength(t) > width:
                lines.append(cur + " "); cur = w_
            else:
                cur = t
        return lines + [cur]

    def _base(self):
        im = Image.new("RGB", (self.w, self.h), self.BG)
        d = ImageDraw.Draw(im)
        step, r = self.X(0.045), self.X(0.0028)                    # the page's faint dot grid
        for y in np.arange(step / 2, self.h, step):
            for x in np.arange(step / 2, self.w, step):
                d.ellipse((x - r, y - r, x + r, y + r), fill=self.DOT)
        d.rounded_rectangle((self.X(0.36), self.Y(0.013), self.X(0.64), self.Y(0.040)), radius=self.Y(0.0135),
                            fill=(0, 0, 0))                        # the camera island, the status bar
        d.text((self.X(0.17), self.Y(0.0265)), "9:41", font=fnt("Inter-SemiBold.otf", self.F(0.040)), fill=self.TXT,
               anchor="mm")
        bx0, by0, bx1, by1 = self.X(0.785), self.Y(0.0205), self.X(0.858), self.Y(0.0325)
        d.rounded_rectangle((bx0, by0, bx1, by1), radius=self.X(0.009), outline=(200, 202, 208), width=3)
        d.rounded_rectangle((bx0 + 6, by0 + 6, bx0 + (bx1 - bx0) * 0.78, by1 - 6), radius=self.X(0.004), fill=self.TXT)
        d.rounded_rectangle((bx1 + 3, by0 + (by1 - by0) * 0.32, bx1 + 9, by1 - (by1 - by0) * 0.32), radius=2,
                            fill=(200, 202, 208))
        for k in range(4):
            x = self.X(0.680) + k * self.X(0.019)
            d.rounded_rectangle((x, self.Y(0.0325) - self.Y(0.0028) * (k + 1.6), x + self.X(0.012), self.Y(0.0325)),
                                radius=2, fill=self.TXT)
        x0, y0, x1, y1 = self.X(0.15), self.Y(0.060), self.X(0.85), self.Y(0.094)     # the tabs
        d.rounded_rectangle((x0, y0, x1, y1), radius=(y1 - y0) / 2, fill=(23, 25, 30), outline=self.EDGE, width=3)
        p, mid = self.Y(0.0045), (x0 + x1) / 2
        d.rounded_rectangle((mid + 2, y0 + p, x1 - p, y1 - p), radius=(y1 - y0) / 2 - p, fill=(46, 49, 56))
        d.text(((x0 + mid) / 2, (y0 + y1) / 2), "Generate in Claude", font=fnt("Inter-Medium.otf", self.F(0.031)),
               fill=self.SUB, anchor="mm")
        d.text(((mid + x1) / 2, (y0 + y1) / 2), "Generate here", font=fnt("Inter-Bold.otf", self.F(0.031)),
               fill=self.TXT, anchor="mm")
        ft = fit("Inter-ExtraBold.otf", "MAKE FACELESS SHORT VIDEOS", self.X(0.84))     # the title
        d.text((self.X(0.5), self.Y(0.128)), "MAKE FACELESS SHORT VIDEOS", font=ft, fill=self.TXT, anchor="mm")
        d.text((self.X(0.5), self.Y(0.160)), "WITH FLASHLOOP", font=ft, fill=(206, 209, 215), anchor="mm")
        d.rounded_rectangle((self.X(0.045), self.Y(0.188), self.X(0.955), self.Y(0.345)), radius=self.X(0.035),
                            fill=self.CARD, outline=self.EDGE, width=3)                  # the prompt card
        rx0, ry0, rx1, ry1 = self.X(0.08), self.Y(0.205), self.X(0.205), self.Y(0.270)
        d.rounded_rectangle((rx0, ry0, rx1, ry1), radius=self.X(0.02), fill=(33, 36, 42), outline=(62, 66, 75), width=3)
        d.text(((rx0 + rx1) / 2, (ry0 + ry1) / 2), "+", font=fnt("Inter-Medium.otf", self.F(0.07)), fill=self.SUB,
               anchor="mm")
        d.text(((rx0 + rx1) / 2, self.Y(0.284)), "Add reference", font=fnt("Inter-Medium.otf", self.F(0.022)),
               fill=self.FAINT, anchor="mm")
        fc, hc, y0 = fnt("Inter-SemiBold.otf", self.F(0.028)), self.Y(0.030), self.Y(0.298)     # the options
        x = self.X(0.24)
        d.ellipse((x, y0, x + hc, y0 + hc), fill=(35, 38, 44), outline=(58, 62, 70), width=3)
        d.text((x + hc / 2, y0 + hc / 2), "+", font=fc, fill=self.SUB, anchor="mm")
        x += hc + self.X(0.02)
        for label, hot in (("1m", 0), ("2 versions", 0), ("Cartoon", 1)):
            wl = d.textlength(label, font=fc) + 2 * self.X(0.03)
            d.rounded_rectangle((x, y0, x + wl, y0 + hc), radius=hc / 2, fill=(43, 37, 20) if hot else (35, 38, 44),
                                outline=self.YEL if hot else (58, 62, 70), width=3)
            d.text((x + wl / 2, y0 + hc / 2), label, font=fc, fill=self.YEL if hot else (215, 218, 224), anchor="mm")
            x += wl + self.X(0.02)
        return im

    def _option(self, i):
        """Version card i done: the option's image (made with Flashloop), rounded, an orange edge, its label."""
        cw = self.cw; r = self.X(0.03)
        src = Image.open(self.T["opts"][i]).convert("RGB")
        s = max(cw / src.width, cw / src.height)
        src = src.resize((int(src.width * s + 0.5), int(src.height * s + 0.5)), Image.LANCZOS)
        ox, oy = (src.width - cw) // 2, (src.height - cw) // 2
        src = src.crop((ox, oy, ox + cw, oy + cw))
        el = Image.new("RGBA", (cw, cw), (0, 0, 0, 0))
        mk = Image.new("L", (cw, cw), 0)
        ImageDraw.Draw(mk).rounded_rectangle((0, 0, cw - 1, cw - 1), radius=r, fill=255)
        el.paste(src, (0, 0), mk)
        d = ImageDraw.Draw(el)
        d.rounded_rectangle((0, 0, cw - 1, cw - 1), radius=r, outline=self.OR, width=int(self.X(0.008)))
        m, lh = self.X(0.025), self.Y(0.036)
        lx0, ly0, lx1, ly1 = m, cw - m - lh, cw - m, cw - m
        d.rounded_rectangle((lx0, ly0, lx1, ly1), radius=self.X(0.012), fill=self.YEL)
        f = min((fit("Inter-Black.otf", t, (lx1 - lx0) * 0.84) for t in self.T["labels"]), key=lambda q: q.size)
        f = fnt("Inter-Black.otf", min(f.size, self.F(0.045)))
        d.text(((lx0 + lx1) / 2, (ly0 + ly1) / 2), self.T["labels"][i], font=f, fill=(18, 18, 20), anchor="mm")
        return el

    def _comment(self):
        w, h = int(self.X(0.91)), int(self.Y(0.052))
        el = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(el)
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=self.X(0.022), fill=(255, 255, 255))
        d.text((w / 2, h / 2), "COMMENT A OR B", font=fit("Inter-Black.otf", "COMMENT A OR B", self.X(0.62)),
               fill=(14, 14, 16), anchor="mm")
        return el

    def _code(self):
        """FLASHLOOP.AI / FACELESS STUDIO / CODE: <code>: heavy italic, white and orange, on a black card with an
        orange edge."""
        w, h = int(self.X(0.94)), int(self.Y(0.23))
        el = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(el)
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=self.X(0.035), fill=(8, 8, 10), outline=self.OR,
                            width=int(self.X(0.011)))
        white = (255, 255, 255)
        rows = (([("FLASHLOOP", white), (".AI", self.OR)], self.X(0.82), 0.27),
                ([("/ FACELESS STUDIO", self.OR)], self.X(0.56), 0.505),
                ([("CODE: ", white), (self.T["code"], self.OR)], self.X(0.80), 0.74))
        for parts, width, cy in rows:
            text = "".join(t for t, _ in parts)
            f = fit("InterDisplay-BlackItalic.otf", text, width)
            x = (w - f.getlength(text)) / 2
            for t, col in parts:
                d.text((x, cy * h), t, font=f, fill=col, anchor="lm")
                x += f.getlength(t)
        return el

    @staticmethod
    def pop(im, el, cx, cy, s, a):
        if s != 1.0:
            el = el.resize((max(1, int(el.width * s)), max(1, int(el.height * s))), Image.BICUBIC)
        if a < 1.0:
            el = el.copy(); el.putalpha(el.getchannel("A").point(lambda v: int(v * a)))
        im.paste(el, (int(round(cx - el.width / 2)), int(round(cy - el.height / 2))), el)

    def frame(self, f):
        c = self.c
        im = self.base.copy(); d = ImageDraw.Draw(im)
        t0, t1 = c["type"], c["with"] - 2                           # the prompt types itself, then the cursor blinks
        k = int(round(len(self.T["prompt"]) * clamp((f - t0) / max(1, t1 - t0))))
        lh = self.fp.size * 1.36
        x0, y = self.X(0.235), self.Y(0.206)
        cx, cy = x0, y
        for ln in self.lines:
            part = ln[:max(0, k)]
            k -= len(ln)
            if part:
                d.text((x0, y), part, font=self.fp, fill=self.TXT)
                cx, cy = x0 + self.fp.getlength(part.rstrip()), y
            if k <= 0:
                break
            y += lh
        if f < c["with"] and (t0 <= f <= t1 + 1 or (f // 12) % 2 == 0):
            d.rectangle((cx + 4, cy + 2, cx + 8, cy + self.fp.size * 1.12), fill=self.TXT)
        s = 1.0 - 0.07 * math.sin(math.pi * clamp((f - c["with"]) / 6.0)) if f >= c["with"] else 1.0   # Generate
        bx0, by0, bx1, by1 = self.X(0.725), self.Y(0.205), self.X(0.925), self.Y(0.268)
        mx, my, hw, hh = (bx0 + bx1) / 2, (by0 + by1) / 2, (bx1 - bx0) / 2 * s, (by1 - by0) / 2 * s
        col = (255, 150, 90) if c["with"] <= f < c["with"] + 4 else self.OR
        d.rounded_rectangle((mx - hw, my - hh, mx + hw, my + hh), radius=self.X(0.022) * s, fill=col)
        d.text((mx, my - hh * 0.22), "Generate", font=fnt("Inter-Bold.otf", self.F(0.034) * s), fill=(255, 255, 255),
               anchor="mm")
        d.text((mx, my + hh * 0.52), "credits", font=fnt("Inter-SemiBold.otf", self.F(0.020) * s),
               fill=(255, 228, 208), anchor="mm")
        if f >= c["with"]:                                         # generating: the bar, two versions
            fa, fb = c["a"] - 2, c["b"] - 2
            p = smooth(clamp((f - c["with"]) / max(1, fb - c["with"])))
            gx0, gx1, gy0, gy1 = self.X(0.06), self.X(0.94), self.Y(0.370), self.Y(0.3765)
            d.rounded_rectangle((gx0, gy0, gx1, gy1), radius=(gy1 - gy0) / 2, fill=(40, 43, 50))
            if p > 0.01:
                d.rounded_rectangle((gx0, gy0, gx0 + (gx1 - gx0) * p, gy1), radius=(gy1 - gy0) / 2, fill=self.OR)
            d.text((self.X(0.5), self.Y(0.392)), "Generating 2 versions..." if f < fb else "Done. Pick one.",
                   font=fnt("Inter-Medium.otf", self.F(0.028)), fill=self.SUB, anchor="mm")
            for i, (fd, (qx, qy)) in enumerate(zip((fa, fb), self.cards)):
                mx, my = qx + self.cw / 2, qy + self.cw / 2
                if f < fd:
                    d.rounded_rectangle((qx, qy, qx + self.cw, qy + self.cw), radius=self.X(0.03), fill=self.CARD,
                                        outline=self.EDGE, width=3)
                    u = clamp((f - c["with"]) / max(1, fd - c["with"]))
                    pct = min(99, int(100 * (1 - (1 - u) ** 2)))
                    rr, wr = self.X(0.085), int(self.X(0.016))
                    d.ellipse((mx - rr, my - rr, mx + rr, my + rr), outline=(52, 55, 62), width=wr)
                    if pct > 0:
                        d.arc((mx - rr, my - rr, mx + rr, my + rr), -90, -90 + 3.6 * pct, fill=self.OR, width=wr)
                    d.text((mx, my), f"{pct}%", font=fnt("Inter-Black.otf", self.F(0.05)), fill=self.TXT, anchor="mm")
                else:
                    self.pop(im, self.opts[i], mx, my, 0.88 + 0.12 * back(clamp((f - fd) / 6.0)), 1.0)
        for el, fy, yc in ((self.code, c["code"], 0.715 + 0.115), (self.comment, c["comment"], 0.640 + 0.026)):
            if f >= fy:                                             # the code card, COMMENT A OR B: they pop in
                self.pop(im, el, self.X(0.5), self.Y(yc), 0.6 + 0.4 * back(clamp((f - fy) / 7.0)),
                         clamp((f - fy + 1) / 3.0))
        return im.reduce(2)


def blit_mul(out, a, x, y, k):
    h, w = a.shape; Ho, Wo = out.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(Wo, x + w), min(Ho, y + h)
    if x1 > x0 and y1 > y0:
        out[y0:y1, x0:x1] *= (1.0 - k * a[y0 - y:y1 - y, x0 - x:x1 - x])[..., None]


def blit_pm(out, L, x, y):
    h, w = L.shape[:2]; Ho, Wo = out.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(Wo, x + w), min(Ho, y + h)
    if x1 > x0 and y1 > y0:
        sub = L[y0 - y:y1 - y, x0 - x:x1 - x]
        out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1.0 - sub[..., 3:4] / 255.0) + sub[..., :3]


def cta(T):
    """The sponsor CTA, after Flashloop's example, at 1080x1920 (the app's small text stays sharp; upscale.py keeps
    frames this size as they are): the ultrasound's last frame - exactly as the video shows it, so the cut can't be
    seen - holds under the lead-in line with a slow push-in that starts at rest; the phone (shots.ctaphone,
    straight on) rises from below, a little tilted, overshoots and settles while the frame behind it dims and
    softens; the app (App) runs on its screen, keyed to the CTA take's words (T["cues"])."""
    W2, H2 = 1080, 1920
    n, cue = P["n"], T["cues"]
    b0 = Image.open(T["bg"]).convert("RGB")
    if b0.size != (720, 1280):
        b0 = b0.resize((720, 1280), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.2, percent=55, threshold=2))
    bg0 = b0.resize((W2, H2), Image.LANCZOS)
    zcx, zcy = T["zoom_c"]
    ph = Image.open(T["phone"]).convert("RGBA")
    mk = Image.open(T["mask"]).convert("L")
    bb = ph.getchannel("A").getbbox()
    ph, mk = ph.crop(bb), mk.crop(bb)
    PH = int(round(T["h"] * H2)); PW = int(round(ph.width * PH / ph.height))
    body = np.asarray(ph.convert("RGBa").resize((PW, PH), Image.LANCZOS), np.float32)
    m = np.asarray(mk.resize((PW, PH), Image.LANCZOS), np.float32) / 255.0
    m = np.clip(m / float(np.median(m[m > 0.5])), 0.0, 1.0)
    ys, xs = np.where(m > 0.5)
    sx0, sx1, sy0, sy1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
    rs = 150 / 1080 * (sx1 - sx0)              # the body clipped to a phone's rounded corners (the prop is a box with a
    ro, S = rs + sx0, 2                        # small bevel): the screen's corner radius (make_decals' 150 of 1080 px)
    cl = Image.new("L", (PW * S, PH * S), 0)   # plus the bezel; and a thin light edge all round
    ImageDraw.Draw(cl).rounded_rectangle((0, 0, PW * S - 1, PH * S - 1), radius=ro * S, fill=255)
    clip = np.asarray(cl.resize((PW, PH), Image.LANCZOS), np.float32)[..., None] / 255.0
    ed = Image.new("L", (PW * S, PH * S), 0)
    ImageDraw.Draw(ed).rounded_rectangle((2, 2, PW * S - 3, PH * S - 3), radius=ro * S - 2, outline=255, width=5)
    edge = np.asarray(ed.resize((PW, PH), Image.LANCZOS), np.float32)[..., None] / 255.0 * 0.6 * clip
    body *= clip
    body = body * (1.0 - edge) + np.concatenate([np.full((PH, PW, 3), 150.0, np.float32) * edge, 255.0 * edge], -1)
    app = App(T, sx1 - sx0, sy1 - sy0)
    pad = 60
    shb = Image.new("L", (PW + 2 * pad, PH + 2 * pad), 0)
    shb.paste(Image.fromarray(np.uint8(body[..., 3])), (pad, pad))
    shb = shb.filter(ImageFilter.GaussianBlur(20))
    sha = np.asarray(shb, np.float32) / 255.0
    y1 = T["cy"] * H2; y0 = H2 + PH / 2 + pad
    f_in, slide = cue["phone"], 10
    for f in P["frames"]:
        z = 1.0 + 0.05 * smooth(clamp((f - 1) / 30.0)) + 0.03 * clamp((f - 31) / max(1.0, n - 31.0))
        if z > 1.0 + 1e-6:
            cw, ch = W2 / z, H2 / z
            bx = min(max(zcx * W2 - cw / 2, 0.0), W2 - cw); by = min(max(zcy * H2 - ch / 2, 0.0), H2 - ch)
            bgf = bg0.transform((W2, H2), Image.EXTENT, (bx, by, bx + cw, by + ch), Image.BICUBIC)
        else:
            bgf = bg0
        dm = smooth(clamp((f - f_in) / 8.0))
        if dm > 0:
            bgf = bgf.filter(ImageFilter.GaussianBlur(7.0 * dm))
        out = np.asarray(bgf, np.float32) * (1.0 - 0.62 * dm)
        if f >= f_in:
            L = body.copy()
            scr = np.zeros((PH, PW, 3), np.float32)
            scr[sy0:sy1, sx0:sx1] = np.asarray(app.frame(f), np.float32)
            L[..., :3] = np.minimum(L[..., :3] + m[..., None] * scr, L[..., 3:4])   # (premultiplied; glass sheen on top)
            t = clamp((f - f_in) / slide)
            e = back(t) if t < 1 else 1.0
            cy = y0 + (y1 - y0) * e
            if t >= 1.0:                                           # settled: placed pixel-exact (no resampling)
                px, py = int(round(W2 / 2 - PW / 2)), int(round(cy - PH / 2))
                blit_mul(out, sha, px - pad, py - pad + 22, 0.45)
                blit_pm(out, L, px, py)
            else:
                big = Image.new("RGBa", (PW + 2 * pad, PH + 2 * pad), (0, 0, 0, 0))
                big.paste(Image.frombytes("RGBa", (PW, PH), np.uint8(np.clip(L + 0.5, 0, 255)).tobytes()), (pad, pad))
                th = math.radians(4.0 * (1.0 - e))
                a, b_, d, e_ = math.cos(th), math.sin(th), -math.sin(th), math.cos(th)
                c_in = (big.width / 2, big.height / 2)
                for img, off, kind in ((shb, 22.0, "shadow"), (big, 0.0, "phone")):
                    cx_, cy_ = W2 / 2, cy + off
                    data = (a, b_, c_in[0] - (a * cx_ + b_ * cy_), d, e_, c_in[1] - (d * cx_ + e_ * cy_))
                    lay = np.asarray(img.transform((W2, H2), Image.AFFINE, data, resample=Image.BICUBIC), np.float32)
                    if kind == "shadow":
                        out *= (1.0 - 0.45 * lay / 255.0)[..., None]
                    else:
                        out = out * (1.0 - lay[..., 3:4] / 255.0) + lay[..., :3]
        save(Image.fromarray(np.uint8(np.clip(out + 0.5, 0, 255))), f)
    print("SCREEN_FX cta", name, len(P["frames"]))


if "cta" in P:
    cta(P["cta"])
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
