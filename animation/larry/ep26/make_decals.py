"""Episode 26 in-world graphics (Pillow, outside Blender). Usage: python3 make_decals.py <out_dir> [photo.png]
ui_camera.png - a generic phone camera-app overlay (720 x 1280, transparent): top bar, PHOTO mode, shutter button,
thumbnail and flip buttons, corner guides. With the perfect photo (a render of sh24's set from the tripod phone):
screen_photo.png - the photo in her gallery; crop_0..crop_N.png - the crop tool sliding in from the left until you
are gone; post.png - the posted photo with its caption "Me and my bestie, Dale" and hearts. Generic app look, no real
brand. Fonts: Inter (OFL), Montserrat (OFL)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1]
PHOTO = sys.argv[2] if len(sys.argv) > 2 else None
PHOTO_ND = sys.argv[3] if len(sys.argv) > 3 else None      # the same view before Dale rises
PHOTO_EMPTY = sys.argv[4] if len(sys.argv) > 4 else None   # and with nobody there yet (you're setting the timer)
os.makedirs(OUT, exist_ok=True)
FB = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FS = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
FR = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"
MB = "/opt/fonts/Montserrat-ExtraBold.ttf"
W, H = 720, 1280


def font(p, s):
    try:
        return ImageFont.truetype(p, s)
    except OSError:
        return ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", s)


def shadowed(layer, blur=3, alpha=110):
    """A soft dark shadow under white UI so it reads over bright sky and sand."""
    a = layer.split()[3]
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v * alpha // 255))
    out = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    out.alpha_composite(sh, (0, 2)); out.alpha_composite(layer)
    return out


def ui_camera():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    wh = (255, 255, 255, 235)
    # top bar: flash (lightning), timer, settings dots
    d.polygon([(60, 52), (46, 78), (58, 78), (52, 100), (72, 70), (60, 70), (66, 52)], fill=wh)
    d.ellipse((340, 56, 380, 96), outline=wh, width=4); d.line((360, 64, 360, 77), fill=wh, width=4)
    d.line((360, 77, 370, 84), fill=wh, width=4)
    for k in range(3):
        d.ellipse((646 + 0, 58 + k * 14, 656, 68 + k * 14), fill=wh)
    # corner guides
    g = (255, 255, 255, 150)
    for (x, y, sx, sy) in ((40, 150, 1, 1), (680, 150, -1, 1), (40, 1010, 1, -1), (680, 1010, -1, -1)):
        d.line((x, y, x + sx * 46, y), fill=g, width=4); d.line((x, y, x, y + sy * 46), fill=g, width=4)
    # mode strip
    f = font(FS, 26); fb = font(FB, 27)
    for txt, x, col in (("VIDEO", 205, (255, 255, 255, 170)), ("PHOTO", 360, (255, 214, 60, 255)), ("PORTRAIT", 520, (255, 255, 255, 170))):
        tw = d.textlength(txt, font=fb if txt == "PHOTO" else f)
        d.text((x - tw / 2, 1060), txt, font=fb if txt == "PHOTO" else f, fill=col)
    # shutter, thumbnail, flip
    cx, cy = 360, 1165
    d.ellipse((cx - 62, cy - 62, cx + 62, cy + 62), outline=(255, 255, 255, 250), width=8)
    d.ellipse((cx - 49, cy - 49, cx + 49, cy + 49), fill=(255, 255, 255, 245))
    d.rounded_rectangle((92, cy - 36, 164, cy + 36), radius=12, outline=wh, width=4, fill=(40, 40, 46, 120))
    fx = 595
    d.ellipse((fx - 38, cy - 38, fx + 38, cy + 38), fill=(40, 40, 46, 120))
    d.arc((fx - 22, cy - 22, fx + 22, cy + 22), 200, 340, fill=wh, width=5)
    d.arc((fx - 22, cy - 22, fx + 22, cy + 22), 20, 160, fill=wh, width=5)
    d.polygon([(fx + 22, cy - 4), (fx + 14, cy - 14), (fx + 30, cy - 14)], fill=wh)
    d.polygon([(fx - 22, cy + 4), (fx - 14, cy + 14), (fx - 30, cy + 14)], fill=wh)
    shadowed(im).save(os.path.join(OUT, "ui_camera.png"))


def round_corners(im, r):
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=r, fill=255)
    out = im.convert("RGBA"); out.putalpha(m); return out


def heart(d, cx, cy, s, fill):
    d.ellipse((cx - s, cy - s * 0.6, cx, cy + s * 0.4), fill=fill)
    d.ellipse((cx, cy - s * 0.6, cx + s, cy + s * 0.4), fill=fill)
    d.polygon([(cx - s * 0.97, cy), (cx + s * 0.97, cy), (cx, cy + s * 1.05)], fill=fill)


def status_bar(d, dark=False):
    col = (20, 20, 24) if dark else (255, 255, 255)
    d.text((44, 26), "9:41", font=font(FB, 26), fill=col)
    for k in range(4):
        d.rectangle((560 + k * 12, 46 - k * 6, 568 + k * 12, 50), fill=col)
    d.rounded_rectangle((620, 30, 668, 52), radius=6, outline=col, width=3)
    d.rectangle((624, 34, 656, 48), fill=col)


def screens(photo):
    ph = Image.open(photo).convert("RGB")
    # gallery view: black, the photo fitted to the width
    g = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(g)
    pw = W; phh = int(ph.height * W / ph.width)
    p = ph.resize((pw, phh), Image.LANCZOS)
    y0 = (H - phh) // 2 - 20
    g.paste(p, (0, y0))
    status_bar(d)
    d.text((44, 90), "<", font=font(FB, 40), fill=(255, 255, 255))
    d.text((W / 2 - 60, 96), "Today", font=font(FB, 30), fill=(255, 255, 255))
    for k, x in enumerate((90, 270, 450, 630)):
        d.ellipse((x - 20, 1180, x + 20, 1220), outline=(255, 255, 255), width=4)
    g.save(os.path.join(OUT, "screen_photo.png"))
    # crop tool: the frame's left edge slides right until you're gone (the photo: you on the left, her centre-right)
    steps = 12
    for k in range(steps + 1):
        t = k / steps
        t = t * t * (3 - 2 * t)
        im = Image.new("RGB", (W, H), (12, 12, 14)); d = ImageDraw.Draw(im)
        im.paste(p, (0, y0))
        x0 = int(4 + t * (W * 0.47)); x1 = W - 4
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        od.rectangle((0, y0, x0, y0 + phh), fill=(0, 0, 0, 165))
        im = Image.alpha_composite(im.convert("RGBA"), ov); d = ImageDraw.Draw(im)
        d.rectangle((x0, y0, x1, y0 + phh), outline=(255, 255, 255), width=3)
        for a in (1, 2):                                                     # rule of thirds
            xx = x0 + (x1 - x0) * a // 3; yy = y0 + phh * a // 3
            d.line((xx, y0, xx, y0 + phh), fill=(255, 255, 255, 120), width=1)
            d.line((x0, yy, x1, yy), fill=(255, 255, 255, 120), width=1)
        for (cx, cy, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y0 + phh, 1, -1), (x1, y0 + phh, -1, -1)):
            d.line((cx, cy, cx + sx * 40, cy), fill=(255, 255, 255), width=8)
            d.line((cx, cy, cx, cy + sy * 40), fill=(255, 255, 255), width=8)
        status_bar(d)
        d.text((40, 1150), "Cancel", font=font(FS, 30), fill=(255, 255, 255))
        d.text((W / 2 - 34, 1150), "Crop", font=font(FB, 30), fill=(255, 214, 60))
        dw = d.textlength("Done", font=font(FB, 30))
        d.text((W - 40 - dw, 1150), "Done", font=font(FB, 30), fill=(255, 214, 60))
        im.convert("RGB").save(os.path.join(OUT, f"crop_{k:02d}.png"))
    # the post: a generic photo app (white), her avatar and name, the cropped photo, hearts, the caption
    cx0 = int(W * 0.47)
    crop = ph.crop((int(cx0 * ph.width / W), 0, ph.width, ph.height))
    cw = W; chh = int(crop.height * cw / crop.width)
    chh = min(chh, 820)
    c = crop.resize((cw, int(crop.height * cw / crop.width)), Image.LANCZOS)
    top = (c.height - chh) // 2
    c = c.crop((0, top, cw, top + chh))
    im = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(im)
    status_bar(d, dark=True)
    d.text((W / 2 - 52, 84), "Posts", font=font(FB, 32), fill=(20, 20, 24))
    d.line((0, 140, W, 140), fill=(230, 230, 232), width=2)
    av = c.resize((80, int(80 * c.height / c.width))).crop((0, 0, 80, 80))
    av = round_corners(av, 40)
    im.paste(av, (28, 158), av)
    d.text((124, 168), "jiwoo.daily", font=font(FB, 28), fill=(20, 20, 24))
    d.text((124, 202), "Paradise island", font=font(FR, 22), fill=(110, 110, 118))
    for k in range(3):
        d.ellipse((646, 190 + 0, 654, 198), fill=(20, 20, 24)); break
    d.ellipse((634, 190, 642, 198), fill=(20, 20, 24)); d.ellipse((658, 190, 666, 198), fill=(20, 20, 24))
    yph = 256
    im.paste(c, (0, yph))
    yb = yph + chh + 22
    heart(d, 62, yb + 18, 22, (235, 40, 70))
    d.ellipse((112, yb - 2, 152, yb + 38), outline=(20, 20, 24), width=4)
    d.polygon([(186, yb + 2), (226, yb + 18), (186, yb + 34), (194, yb + 18)], outline=(20, 20, 24), fill=None)
    d.text((28, yb + 56), "2,481 likes", font=font(FB, 26), fill=(20, 20, 24))
    d.text((28, yb + 96), "jiwoo.daily", font=font(FB, 28), fill=(20, 20, 24))
    tx = 28 + d.textlength("jiwoo.daily ", font=font(FB, 28))
    d.text((tx, yb + 96), "Me and my bestie, Dale", font=font(FR, 28), fill=(20, 20, 24))
    d.text((28, yb + 136), "\U0001F334" if False else "#bestie  #islandlife", font=font(FS, 25), fill=(40, 90, 170))
    d.text((28, yb + 176), "View all 312 comments", font=font(FR, 24), fill=(130, 130, 138))
    im.save(os.path.join(OUT, "post.png"))


def live_screens(photo, tag=""):
    """The tripod phone's screen: the live view (the photo's framing) under the camera UI - with the 3 s timer lit
    (screen_live.png), then the countdown 3 / 2 / 1 big in the middle; and the flash (all white)."""
    ph = Image.open(photo).convert("RGB").resize((W, H), Image.LANCZOS).convert("RGBA")
    ui = Image.open(os.path.join(OUT, "ui_camera.png")).convert("RGBA")
    base = ph.copy(); base.alpha_composite(ui)
    d = ImageDraw.Draw(base)
    yel = (255, 214, 60, 255)
    d.ellipse((340, 56, 380, 96), outline=yel, width=5); d.line((360, 64, 360, 77), fill=yel, width=5)
    d.line((360, 77, 370, 84), fill=yel, width=5)
    d.text((392, 58), "3s", font=font(FB, 30), fill=yel)
    base.convert("RGB").save(os.path.join(OUT, f"screen_live{tag}.png"))
    for k in (3, 2, 1):
        im = base.copy()
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        f = font(MB, 300); tw = ld.textlength(str(k), font=f)
        ld.text((W / 2 - tw / 2, H / 2 - 210), str(k), font=f, fill=(255, 255, 255, 235))
        im.alpha_composite(shadowed(lay, blur=6, alpha=140))
        im.convert("RGB").save(os.path.join(OUT, f"screen_live{tag}_{k}.png"))
    Image.new("RGB", (W, H), (255, 255, 255)).save(os.path.join(OUT, "screen_white.png"))


ui_camera()
if PHOTO:
    live_screens(PHOTO)
    screens(PHOTO)
for ph_, tag_ in ((PHOTO_ND, "_nd"), (PHOTO_EMPTY, "_empty")):
    if ph_:
        live_screens(ph_, tag_)
print("DECALS_DONE", OUT)
