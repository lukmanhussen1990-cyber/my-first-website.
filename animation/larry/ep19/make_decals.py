"""Episode 19 in-world graphics (Pillow). Usage: python3 make_decals.py <out_dir>"""
import os, sys, random
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
FK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FI = "/usr/share/fonts/opentype/inter/Inter-BlackItalic.otf"
FS = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
rnd = random.Random(19)


def font(p, s):
    return ImageFont.truetype(p, s)


def ctext(d, xy, text, f, fill):
    d.text(xy, text, font=f, fill=fill, anchor="mm")


def heart(d, cx, cy, s, fill):
    r = s * 0.3
    d.ellipse((cx - 2 * r, cy - r * 1.6, cx, cy + r * 0.4), fill=fill)
    d.ellipse((cx, cy - r * 1.6, cx + 2 * r, cy + r * 0.4), fill=fill)
    d.polygon([(cx - 1.95 * r, cy - 0.35 * r), (cx + 1.95 * r, cy - 0.35 * r), (cx, cy + 2.0 * r)], fill=fill)


# 1. Parcel side: cardboard with a shipping label TO: YOU <3 / FROM: DALE, stamps and a FRAGILE stamp
W = H = 900
im = Image.new("RGB", (W, H), (176, 128, 78))
d = ImageDraw.Draw(im)
for k in range(2500):                                                    # cardboard fibre speckle
    x, y = rnd.randint(0, W - 1), rnd.randint(0, H - 1)
    d.point((x, y), fill=rnd.choice(((160, 114, 66), (190, 142, 90), (150, 106, 60))))
d.rectangle((0, 400, W, 470), fill=(196, 160, 110))                       # packing tape
d.rectangle((90, 120, 690, 560), fill=(250, 250, 246), outline=(60, 60, 60), width=6)
d.text((120, 150), "TO:", font=font(FB, 60), fill=(40, 40, 40))
d.text((260, 135), "YOU", font=font(FK, 110), fill=(20, 20, 20))
heart(d, 610, 200, 110, (225, 30, 80))
d.line((120, 300, 660, 300), fill=(150, 150, 150), width=4)
d.text((120, 330), "FROM:", font=font(FB, 60), fill=(40, 40, 40))
d.text((330, 315), "DALE", font=font(FK, 110), fill=(20, 20, 20))
d.text((120, 470), "HANDLE WITH LOVE", font=font(FB, 46), fill=(225, 30, 80))
for k, (x, y, c) in enumerate(((720, 120, (60, 120, 210)), (720, 300, (230, 160, 40)))):   # stamps
    d.rectangle((x, y, x + 140, y + 160), fill=(250, 250, 246))
    d.rectangle((x + 12, y + 12, x + 128, y + 148), fill=c)
    heart(d, x + 70, y + 72, 70, (255, 255, 255))
im2 = Image.new("RGBA", (520, 150), (0, 0, 0, 0))
d2 = ImageDraw.Draw(im2)
d2.rectangle((6, 6, 513, 143), outline=(205, 25, 30, 255), width=12)
ctext(d2, (260, 77), "FRAGILE", font(FK, 100), (205, 25, 30, 255))
im2 = im2.rotate(-12, expand=True, resample=Image.BICUBIC)
im.paste(im2, (300, 640), im2)
im.save(f"{OUT}/parcel_side.png")

# 2. Plain cardboard (other faces and flaps)
im = Image.new("RGB", (512, 512), (176, 128, 78))
d = ImageDraw.Draw(im)
for k in range(1500):
    x, y = rnd.randint(0, 511), rnd.randint(0, 511)
    d.point((x, y), fill=rnd.choice(((160, 114, 66), (190, 142, 90), (150, 106, 60))))
im.save(f"{OUT}/cardboard.png")

# 3. Pizza box lid
W = H = 800
im = Image.new("RGB", (W, H), (248, 246, 240))
d = ImageDraw.Draw(im)
d.rectangle((20, 20, W - 21, H - 21), outline=(200, 30, 35), width=16)
ctext(d, (W // 2, 300), "PIZZA", font(FK, 210), (200, 30, 35))
ctext(d, (W // 2, 470), "HOT & FRESH", font(FB, 70), (40, 120, 50))
heart(d, W // 2, 620, 120, (200, 30, 35))
im.save(f"{OUT}/pizza_lid.png")

# 4. Delivery receipt on the clipboard
W, H = 600, 800
im = Image.new("RGB", (W, H), (252, 252, 250))
d = ImageDraw.Draw(im)
ctext(d, (W // 2, 90), "DELIVERY", font(FK, 80), (30, 30, 30))
for k, y in enumerate(range(200, 560, 70)):
    d.line((60, y, W - 60, y), fill=(170, 170, 170), width=4)
d.text((60, 600), "SIGN HERE:", font=font(FB, 46), fill=(30, 30, 30))
d.line((60, 720, W - 60, 720), fill=(30, 30, 30), width=5)
d.text((70, 650), "X", font=font(FK, 60), fill=(200, 30, 35))
im.save(f"{OUT}/receipt.png")

# 5. House siding (tileable): horizontal lap boards, 10 boards per 2 m tile, a shadow line under each board
for nm, base in (("siding_grey", (196, 199, 204)), ("siding_cream", (232, 226, 205)), ("siding_blue", (176, 196, 218)),
                 ("siding_white", (236, 237, 238))):
    im = Image.new("RGB", (1024, 1024), base)
    d = ImageDraw.Draw(im)
    bh = 1024 // 10
    for k in range(10):
        y0 = k * bh
        for j in range(bh):                                              # each board darkens toward its bottom edge
            f = 0.94 + 0.06 * (1 - j / bh)
            d.line((0, y0 + j, 1023, y0 + j), fill=tuple(int(c * f) for c in base))
        d.rectangle((0, y0 + bh - 7, 1023, y0 + bh - 1), fill=tuple(int(c * 0.55) for c in base))
    im.save(f"{OUT}/{nm}.png")

# 6. Roof shingles (tileable): staggered dark grey tabs
im = Image.new("RGB", (1024, 1024), (70, 72, 78))
d = ImageDraw.Draw(im)
rh, tw = 64, 128
for r in range(1024 // rh):
    off = (tw // 2) * (r % 2)
    for x in range(-tw, 1024 + tw, tw):
        g = rnd.randint(-10, 10)
        d.rectangle((x + off + 2, r * rh + 2, x + off + tw - 3, r * rh + rh - 3), fill=(78 + g, 80 + g, 87 + g))
    d.line((0, r * rh + rh - 2, 1023, r * rh + rh - 2), fill=(38, 39, 43), width=4)
im.save(f"{OUT}/shingles.png")
im.rotate(90).save(f"{OUT}/shingles_r.png")          # rows along U, for the roof slabs

print("ep19 decals ->", OUT)
