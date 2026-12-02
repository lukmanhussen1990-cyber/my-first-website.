"""Episode 23 in-world graphics (Pillow). Usage: python3 make_decals.py <out_dir>
Run make_portrait.py first (the photos of you on Larry and Dale's wall are made from its renders)."""
import os, sys, shutil, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
FK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
SCRATCH = os.environ.get("LARRY_WORK", os.path.expanduser("~/larry_work"))


def font(p, s):
    return ImageFont.truetype(p, s)


def ctext(d, xy, text, f, fill):
    d.text(xy, text, font=f, fill=fill, anchor="mm")


def heart(d, cx, cy, s, fill):
    """A filled heart centred at (cx, cy), about 2s wide."""
    pts = []
    for k in range(120):
        t = 2 * math.pi * k / 120
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s / 16, cy - y * s / 16))
    d.polygon(pts, fill=fill)


# 1. photos of you, framed like polaroids, with hand-drawn hearts (Larry and Dale's wall)
r = random.Random(3)
for k in range(1, 5):
    src = os.path.join(OUT, f"photo_you{k}.png")
    if not os.path.exists(src):
        continue
    ph = Image.open(src).convert("RGB").resize((540, 720))
    im = Image.new("RGB", (600, 880), (250, 248, 244))
    im.paste(ph, (30, 30))
    d = ImageDraw.Draw(im)
    for j in range(3):
        heart(d, r.randint(70, 530), r.randint(780, 850), r.randint(16, 26), (220, 30, 60))
    if k == 2:
        heart(d, 470, 120, 46, (230, 40, 80))
    im.save(os.path.join(OUT, f"framed_you{k}.png"))

# 2. heart garland over their bed (transparent background)
im = Image.new("RGBA", (1800, 360), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
pts = [(int(60 + i * 1680 / 40), int(60 + 150 * math.sin(math.pi * i / 40))) for i in range(41)]
d.line(pts, fill=(250, 245, 240, 255), width=6)
for i in range(1, 40, 4):
    x, y = pts[i]
    heart(d, x, y + 70, 54, (225, 25, 70, 255) if (i // 4) % 2 == 0 else (255, 120, 170, 255))
im.save(os.path.join(OUT, "banner.png"))

# 3. hotel painting (soft abstract landscape in a gold frame)
im = Image.new("RGB", (1100, 760), (190, 150, 70))
d = ImageDraw.Draw(im)
d.rectangle((50, 50, 1049, 709), fill=(200, 220, 235))
for y in range(50, 710):
    t = (y - 50) / 660
    d.line((50, y, 1049, y), fill=(int(240 - 60 * t), int(200 - 40 * t), int(170 + 40 * t)))
d.ellipse((700, 160, 860, 320), fill=(250, 235, 190))
for i, (c, h) in enumerate((((90, 120, 110), 420), ((70, 100, 95), 500), ((55, 80, 80), 590))):
    pts = [(50, 709)] + [(x, int(h - 60 * math.sin(x / (120 + i * 40)) - 30 * math.cos(x / 70))) for x in range(50, 1050, 20)] + [(1049, 709)]
    d.polygon(pts, fill=c)
d.rectangle((50, 50, 1049, 709), outline=(150, 115, 45), width=10)
im.save(os.path.join(OUT, "painting.png"))

# 4. Zzz card (transparent)
im = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
for dx, dy in ((-6, 0), (6, 0), (0, -6), (0, 6), (-5, -5), (5, 5), (-5, 5), (5, -5)):
    ctext(d, (200 + dx, 200 + dy), "Z", font(FK, 330), (20, 30, 70, 255))
ctext(d, (200, 200), "Z", font(FK, 330), (255, 255, 255, 255))
im.save(os.path.join(OUT, "zzz.png"))

# 5. sticky note on the wall: DAY 3 (and the days crossed off)
im = Image.new("RGB", (600, 600), (255, 236, 90))
d = ImageDraw.Draw(im)
ctext(d, (300, 200), "DAY", font(FK, 150), (40, 40, 40))
ctext(d, (300, 400), "3", font(FK, 260), (200, 20, 25))
im = im.rotate(4, expand=True, fillcolor=(0, 0, 0))
im.save(os.path.join(OUT, "day3.png"))

# 6. coffee mug logo
im = Image.new("RGB", (512, 256), (245, 245, 242))
d = ImageDraw.Draw(im)
ctext(d, (256, 128), "COFFEE", font(FK, 96), (120, 60, 30))
im.save(os.path.join(OUT, "mug_logo.png"))

# 7. DO NOT DISTURB hanger (episode 9's), copied for the hotel door
h9 = os.path.join(SCRATCH, "ep9", "decals", "hanger_dnd.png")
if os.path.exists(h9):
    shutil.copy(h9, os.path.join(OUT, "hanger_dnd.png"))

# 8. price tag on the tiny single bed
im = Image.new("RGB", (420, 520), (255, 214, 40))
d = ImageDraw.Draw(im)
d.ellipse((180, 26, 240, 86), fill=(60, 50, 10))
ctext(d, (210, 210), "SINGLE", font(FK, 84), (30, 30, 30))
ctext(d, (210, 360), "BED", font(FK, 120), (200, 20, 25))
im.save(os.path.join(OUT, "tag_single.png"))
print("decals ->", OUT)
