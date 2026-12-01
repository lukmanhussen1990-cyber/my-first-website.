"""Episode 22 in-world graphics (Pillow). Usage: python3 make_decals.py <out_dir>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
FK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def font(p, s):
    return ImageFont.truetype(p, s)


def ctext(d, xy, text, f, fill):
    d.text(xy, text, font=f, fill=fill, anchor="mm")


# 1. FOR SALE sign on a stake (lawn)
im = Image.new("RGB", (800, 560), (250, 250, 248))
d = ImageDraw.Draw(im)
d.rectangle((0, 0, 799, 559), outline=(200, 20, 25), width=28)
ctext(d, (400, 170), "FOR SALE", font(FK, 150), (200, 20, 25))
ctext(d, (400, 390), "$50", font(FK, 210), (30, 30, 30))
im.save(f"{OUT}/for_sale.png")

# 2. price tag for the brand new bike
im = Image.new("RGB", (420, 560), (255, 214, 40))
d = ImageDraw.Draw(im)
d.ellipse((180, 30, 240, 90), fill=(60, 50, 10))
ctext(d, (210, 200), "NEW!", font(FK, 120), (200, 20, 25))
ctext(d, (210, 380), "$499", font(FK, 130), (30, 30, 30))
im.save(f"{OUT}/price_tag.png")

# 3. BIKE SHOP wall sign
im = Image.new("RGB", (1600, 420), (25, 110, 200))
d = ImageDraw.Draw(im)
d.rectangle((14, 14, 1585, 405), outline=(255, 255, 255), width=16)
ctext(d, (800, 215), "BIKE SHOP", font(FK, 250), (255, 255, 255))
im.save(f"{OUT}/bike_shop.png")

# 4. digital clock, 3:00 AM
im = Image.new("RGB", (700, 300), (8, 8, 10))
d = ImageDraw.Draw(im)
ctext(d, (330, 150), "3:00", font(FM, 220), (255, 40, 30))
ctext(d, (620, 205), "AM", font(FB, 70), (255, 40, 30))
im.save(f"{OUT}/clock_3am.png")

print("ep22 decals ->", OUT)
