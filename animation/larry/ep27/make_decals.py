"""Episode 27 in-world graphics (Pillow, outside Blender). Usage: python3 make_decals.py <out_dir>
nursery_wall.png (stars and a moon over the crib), clinic_poster.png, house_number.png, sold.png (realtor sign),
box_dale.png / box_kitchen.png / box_baby.png (marker labels on moving boxes), daycare_sign.png, abc_banner.png,
puzzle_mat.png (foam floor tiles, one image = 2 x 2 tiles), court_seal.png, nameplate.png ("JUDGE DALE").
Generic look, no real brands or seals. Fonts: Inter (OFL), Montserrat (OFL)."""
import math, os, random, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
FB = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FS = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
MB = "/opt/fonts/Montserrat-ExtraBold.ttf"
MK = "/opt/fonts/Montserrat-Black.ttf"


def font(p, s):
    try:
        return ImageFont.truetype(p, s)
    except OSError:
        return ImageFont.truetype(FB, s)


def centered(d, cx, y, txt, f, fill, stroke=0, sfill=None):
    tw = d.textlength(txt, font=f)
    d.text((cx - tw / 2, y), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)


def star(d, cx, cy, r, fill, k=5, inner=0.45, rot=-90):
    pts = []
    for i in range(2 * k):
        a = math.radians(rot + i * 180 / k)
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def nursery_wall():
    im = Image.new("RGBA", (1600, 700), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((620, 60, 980, 420), fill=(255, 226, 120, 255))                        # a crescent moon
    d.ellipse((720, 20, 1080, 380), fill=(0, 0, 0, 0))
    r = random.Random(3)
    cols = [(255, 214, 90, 255), (255, 255, 255, 255), (150, 200, 255, 255), (255, 170, 190, 255)]
    for k in range(16):
        x, y = r.uniform(60, 1540), r.uniform(60, 640)
        if 560 < x < 1100 and y < 460:
            continue
        star(d, x, y, r.uniform(22, 48), cols[k % 4], rot=r.uniform(-110, -70))
    im.save(os.path.join(OUT, "nursery_wall.png"))


def clinic_poster():
    im = Image.new("RGB", (600, 800), (250, 247, 240)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 599, 130), fill=(64, 150, 160))
    centered(d, 300, 30, "HEALTHY", font(MB, 52), (255, 255, 255))
    d.ellipse((150, 200, 450, 500), fill=(255, 210, 200))
    d.ellipse((215, 250, 385, 420), fill=(250, 180, 170))                            # (an abstract mum-and-baby circle)
    for k, (x, y) in enumerate(((210, 560), (330, 600))):                           # baby footprints
        d.ellipse((x, y, x + 60, y + 100), fill=(64, 150, 160))
        for j in range(5):
            d.ellipse((x + 4 + j * 11, y - 22 + abs(j - 2) * 4, x + 14 + j * 11, y - 10 + abs(j - 2) * 4), fill=(64, 150, 160))
    centered(d, 300, 720, "BABY CARE", font(FB, 40), (64, 150, 160))
    im.save(os.path.join(OUT, "clinic_poster.png"))


def house_number():
    im = Image.new("RGBA", (300, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    centered(d, 150, 10, "27", font(MK, 150), (196, 156, 70, 255), stroke=3, sfill=(120, 90, 40, 255))
    im.save(os.path.join(OUT, "house_number.png"))


def sold():
    im = Image.new("RGB", (600, 420), (196, 26, 32)); d = ImageDraw.Draw(im)
    d.rectangle((16, 16, 583, 403), outline=(255, 255, 255), width=8)
    centered(d, 300, 110, "SOLD", font(MK, 190), (255, 255, 255))
    im.save(os.path.join(OUT, "sold.png"))


def marker(name, txt, heart=False):
    im = Image.new("RGBA", (600, 260), (244, 239, 226, 255)); d = ImageDraw.Draw(im)   # (a paper label: the box decal
    d.rectangle((0, 0, 599, 259), outline=(205, 198, 182, 255), width=6)                # has no alpha)
    f = font(MK, 150 if len(txt) <= 5 else 104)
    tw = d.textlength(txt, font=f)
    x = 300 - tw / 2 - (40 if heart else 0)
    d.text((x, 40), txt, font=f, fill=(25, 25, 28, 235))
    if heart:                                                                       # a hand-drawn heart after the name
        hx, hy = x + tw + 28, 110
        d.ellipse((hx, hy, hx + 44, hy + 44), fill=(220, 30, 60, 235)); d.ellipse((hx + 36, hy, hx + 80, hy + 44), fill=(220, 30, 60, 235))
        d.polygon([(hx + 2, hy + 30), (hx + 78, hy + 30), (hx + 40, hy + 92)], fill=(220, 30, 60, 235))
    im.save(os.path.join(OUT, name))


def daycare_sign():
    im = Image.new("RGBA", (1400, 360), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, 1390, 350), radius=60, fill=(255, 255, 255, 255), outline=(70, 140, 230, 255), width=12)
    cols = [(232, 64, 60), (250, 170, 30), (60, 180, 90), (60, 130, 230), (180, 90, 210)]
    f = font(MK, 120); x = 120
    for k, ch in enumerate("LITTLE STARS"):
        d.text((x, 40), ch, font=f, fill=cols[k % 5]); x += d.textlength(ch, font=f) + 4
    centered(d, 700, 210, "DAYCARE", font(MB, 96), (70, 140, 230))
    star(d, 70, 90, 40, (255, 205, 60)); star(d, 1330, 90, 40, (255, 205, 60))
    im.save(os.path.join(OUT, "daycare_sign.png"))


def abc_banner():
    im = Image.new("RGBA", (2300, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cols = [(232, 64, 60), (250, 170, 30), (60, 180, 90), (60, 130, 230), (180, 90, 210), (240, 110, 160), (40, 190, 200)]
    d.line((0, 30, 2300, 30), fill=(120, 90, 60, 255), width=6)
    f = font(MK, 150)
    for k, ch in enumerate("ABCDEFG"):
        x0 = 40 + k * 320
        d.polygon([(x0, 30), (x0 + 260, 30), (x0 + 130, 290)], fill=cols[k] + (255,))
        centered(d, x0 + 130, 40, ch, f, (255, 255, 255, 255))
    im.save(os.path.join(OUT, "abc_banner.png"))


def puzzle_mat():
    S = 512
    im = Image.new("RGB", (S, S)); d = ImageDraw.Draw(im)
    cols = [(240, 120, 110), (110, 170, 240), (130, 205, 130), (250, 210, 100)]
    for i in range(2):
        for j in range(2):
            d.rectangle((i * S // 2, j * S // 2, (i + 1) * S // 2 - 1, (j + 1) * S // 2 - 1), fill=cols[(i + 2 * j) % 4])
    for i in range(3):                                                              # the seams, with jigsaw tabs
        x = i * S // 2
        d.line((x, 0, x, S), fill=(60, 60, 70), width=3); d.line((0, x, S, x), fill=(60, 60, 70), width=3)
    for i in (0, 1):
        for j in (0, 1):
            cx, cy = i * S // 2 + S // 4, j * S // 2
            d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), outline=(60, 60, 70), width=3)
            cx, cy = i * S // 2, j * S // 2 + S // 4
            d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), outline=(60, 60, 70), width=3)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    im.save(os.path.join(OUT, "puzzle_mat.png"))


def court_seal():
    S = 900
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    gold, dark = (200, 160, 70, 255), (120, 90, 40, 255)
    d.ellipse((10, 10, S - 10, S - 10), fill=gold, outline=dark, width=14)
    d.ellipse((150, 150, S - 150, S - 150), fill=(230, 200, 120, 255), outline=dark, width=8)
    # scales of justice
    cx, cy = S // 2, S // 2
    d.rectangle((cx - 10, cy - 190, cx + 10, cy + 170), fill=dark)
    d.rectangle((cx - 170, cy - 170, cx + 170, cy - 150), fill=dark)
    d.rectangle((cx - 90, cy + 160, cx + 90, cy + 185), fill=dark)
    for sx in (-1, 1):
        px = cx + sx * 160
        d.line((px, cy - 160, px - 70, cy + 20), fill=dark, width=6); d.line((px, cy - 160, px + 70, cy + 20), fill=dark, width=6)
        d.chord((px - 90, cy - 40, px + 90, cy + 70), 0, 180, fill=dark)
    f = font(MB, 74)
    txt = "FAMILY COURT"
    R = S / 2 - 80
    total = sum(d.textlength(c, font=f) for c in txt) + 8 * (len(txt) - 1)
    ang = -90 - math.degrees(total / R) / 2
    for c in txt:                                                                   # lettering round the top
        w = d.textlength(c, font=f)
        a = math.radians(ang + math.degrees((w / 2) / R))
        x, y = cx + R * math.cos(a), cy + R * math.sin(a)
        L = Image.new("RGBA", (120, 120), (0, 0, 0, 0)); ImageDraw.Draw(L).text((60 - w / 2, 18), c, font=f, fill=dark)
        L = L.rotate(-math.degrees(a) - 90, resample=Image.BICUBIC)
        im.alpha_composite(L, (int(x - 60), int(y - 60)))
        ang += math.degrees((w + 8) / R)
    for sx in (-1, 1):
        star(d, cx + sx * 300, cy + 250, 34, dark)
    im.save(os.path.join(OUT, "court_seal.png"))


def nameplate():
    im = Image.new("RGB", (900, 200), (40, 26, 14)); d = ImageDraw.Draw(im)
    d.rectangle((14, 14, 885, 185), fill=(206, 168, 80), outline=(140, 105, 45), width=6)
    centered(d, 450, 40, "JUDGE DALE", font(MB, 108), (60, 40, 18))
    im.save(os.path.join(OUT, "nameplate.png"))


def flashloop_screen():
    """The sponsor end tag's phone screen: the sponsor's name and the promo code, plain text in our fonts (no logo),
    dark on a bright screen so it reads on the dark ultrasound frame. Outside the rounded screen: the glass black."""
    W, H = 1080, 2340
    g = Image.linear_gradient("L").resize((W, H))
    bg = Image.composite(Image.new("RGB", (W, H), (234, 234, 240)), Image.new("RGB", (W, H), (253, 253, 255)), g)
    im = Image.new("RGB", (W, H), (4, 4, 5))
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, W - 1, H - 1), radius=150, fill=255)
    im.paste(bg, (0, 0), m)
    d = ImageDraw.Draw(im)
    ink = (20, 20, 22)
    d.rounded_rectangle((W / 2 - 165, 42, W / 2 + 165, 138), radius=48, fill=(4, 4, 5))       # the camera cut-out
    d.text((112, 62), "9:41", font=font(FS, 54), fill=ink)                                   # the status bar
    d.rounded_rectangle((W - 196, 74, W - 112, 116), radius=12, outline=ink, width=5)
    d.rounded_rectangle((W - 188, 82, W - 136, 108), radius=6, fill=ink)
    d.rounded_rectangle((W - 106, 87, W - 99, 103), radius=3, fill=ink)
    for k in range(4):
        x = W - 330 + k * 26
        d.rounded_rectangle((x, 110 - 12 - k * 8, x + 17, 112), radius=4, fill=ink)
    f = font(MK, 200)
    s = 200 * 940 / d.textlength("Flashloop", font=f)                                       # the name, ~87 % wide
    f = font(MK, int(s))
    x0, y0, x1, y1 = d.textbbox((0, 0), "Flashloop", font=f)
    d.text(((W - (x1 - x0)) / 2 - x0, 900 - (y1 + y0) / 2), "Flashloop", font=f, fill=ink)
    red = (240, 43, 43)
    d.rounded_rectangle((95, 1150, W - 95, 1610), radius=120, fill=red)                     # the code, on a red card
    centered(d, W / 2, 1202, "code", font(MB, 92), (255, 255, 255))
    fk = font(MK, 200)
    s = 200 * 780 / d.textlength("THEODD", font=fk)
    fk = font(MK, int(s))
    x0, y0, x1, y1 = d.textbbox((0, 0), "THEODD", font=fk)
    d.text(((W - (x1 - x0)) / 2 - x0, 1440 - (y1 + y0) / 2), "THEODD", font=fk, fill=(255, 255, 255))
    d.rounded_rectangle((W / 2 - 150, H - 52, W / 2 + 150, H - 38), radius=7, fill=(30, 30, 34))   # home bar
    im.save(os.path.join(OUT, "flashloop_screen.png"))


def cta_screens():
    """The CTA phone's screen for its two renders (shots.ctaphone / ctaphonem): all black (the glass: its sheen
    only), and the screen's rounded shape in white on black (the mask screen_fx.py draws the app into)."""
    W, H = 1080, 2340
    Image.new("RGB", (W, H), (0, 0, 0)).save(os.path.join(OUT, "cta_screen_black.png"))
    m = Image.new("L", (W * 2, H * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, W * 2 - 1, H * 2 - 1), radius=300, fill=255)
    m.resize((W, H), Image.LANCZOS).convert("RGB").save(os.path.join(OUT, "cta_screen_white.png"))


if __name__ == "__main__":
    nursery_wall(); clinic_poster(); house_number(); sold()
    marker("box_dale.png", "DALE", heart=True); marker("box_kitchen.png", "KITCHEN"); marker("box_baby.png", "BABY")
    daycare_sign(); abc_banner(); puzzle_mat(); court_seal(); nameplate(); flashloop_screen(); cta_screens()
    print("decals ->", OUT, sorted(os.listdir(OUT)))
