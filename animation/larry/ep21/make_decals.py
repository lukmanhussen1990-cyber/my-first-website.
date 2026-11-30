"""Episode 21 in-world graphics (Pillow). Usage: python3 make_decals.py <out_dir>
The phone's profile picture is the user's Semi Genius image (ref/semi_genius.jpg)."""
import os, sys, random
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
FK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FI = "/usr/share/fonts/opentype/inter/Inter-BlackItalic.otf"
FD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
rnd = random.Random(21)


def font(p, s):
    return ImageFont.truetype(p, s)


def ctext(d, xy, text, f, fill):
    d.text(xy, text, font=f, fill=fill, anchor="mm")


def heart(d, cx, cy, s, fill):
    r = s * 0.3
    d.ellipse((cx - 2 * r, cy - r * 1.6, cx, cy + r * 0.4), fill=fill)
    d.ellipse((cx, cy - r * 1.6, cx + 2 * r, cy + r * 0.4), fill=fill)
    d.polygon([(cx - 1.95 * r, cy - 0.35 * r), (cx + 1.95 * r, cy - 0.35 * r), (cx, cy + 2.0 * r)], fill=fill)


# 1. Phone: Semi Genius's profile, 100K followers
im = Image.new("RGB", (540, 1100), (250, 250, 252))
d = ImageDraw.Draw(im)
d.rectangle((0, 0, 540, 90), fill=(255, 255, 255))
ctext(d, (270, 50), "semi.genius", font(FB, 40), (20, 20, 20))
try:
    av = Image.open(os.path.join(HERE, "..", "ref", "semi_genius.jpg")).convert("RGB").resize((260, 260))
    m = Image.new("L", (260, 260), 0); ImageDraw.Draw(m).ellipse((0, 0, 259, 259), fill=255)
    ring = Image.new("RGB", (280, 280), (230, 60, 120)); rm = Image.new("L", (280, 280), 0)
    ImageDraw.Draw(rm).ellipse((0, 0, 279, 279), fill=255)
    im.paste(ring, (130, 120), rm); im.paste(av, (140, 130), m)
except FileNotFoundError:
    d.ellipse((140, 130, 400, 390), fill=(240, 110, 60))
ctext(d, (270, 450), "SEMI GENIUS", font(FK, 58), (20, 20, 20))
ctext(d, (270, 570), "100K", font(FK, 150), (20, 20, 20))
ctext(d, (270, 670), "followers", font(FB, 56), (110, 110, 120))
d.rounded_rectangle((70, 760, 470, 850), 20, fill=(0, 149, 246))
ctext(d, (270, 805), "Follow", font(FB, 48), (255, 255, 255))
ctext(d, (270, 940), "smartest man alive", font(FI, 40), (90, 90, 100))
im.save(f"{OUT}/phone_profile.png")

# 2. Dental plan brochure
im = Image.new("RGB", (700, 900), (240, 248, 255))
d = ImageDraw.Draw(im)
d.rectangle((0, 0, 700, 170), fill=(20, 110, 200))
ctext(d, (350, 90), "DENTAL PLAN", font(FK, 90), (255, 255, 255))
d.rounded_rectangle((250, 260, 450, 520), 70, fill=(255, 255, 255), outline=(150, 180, 210), width=10)
d.polygon([(260, 480), (300, 640), (340, 520)], fill=(255, 255, 255)); d.polygon([(440, 480), (400, 640), (360, 520)], fill=(255, 255, 255))
ctext(d, (350, 720), "FULL COVERAGE", font(FB, 64), (20, 110, 200))
ctext(d, (350, 810), "Ask Larry from Accounting", font(FB, 38), (90, 100, 120))
im.save(f"{OUT}/dental_plan.png")

# 3. Butcher's truck side panel
im = Image.new("RGB", (2000, 600), (245, 245, 240))
d = ImageDraw.Draw(im)
d.rectangle((0, 0, 2000, 600), outline=(190, 20, 25), width=30)
ctext(d, (1000, 230), "BIG TONY'S", font(FK, 210), (190, 20, 25))
ctext(d, (1000, 450), "FRESH MEATS", font(FK, 150), (40, 40, 40))
im.save(f"{OUT}/tonys_meats.png")

# 4. Tax return folder
im = Image.new("RGB", (600, 800), (235, 215, 160))
d = ImageDraw.Draw(im)
ctext(d, (300, 160), "TAX", font(FK, 150), (60, 50, 30))
ctext(d, (300, 320), "RETURN", font(FK, 120), (60, 50, 30))
ctext(d, (300, 560), "Prepared by", font(FB, 48), (90, 80, 60))
ctext(d, (300, 640), "LARRY", font(FK, 90), (170, 30, 30))
im.save(f"{OUT}/tax_return.png")

# 5. Dale's monitors
for nm, lines in (("screen_car", ["> CAR FIRMWARE v6.9", "> DESTINATION: CHURCH", "> DOORS: LOCKED", "> SELF-DRIVE: ON", "> RESISTANCE: FUTILE"]),
                  ("screen_clerk", ["COUNTY CLERK DATABASE", "MARRIAGE LICENSE #1337", "SPOUSE 2: SEMI GENIUS", "  -> LARRY   [SAVED]", "ACCESS GRANTED ;)"])):
    im = Image.new("RGB", (1280, 720), (5, 12, 8))
    d = ImageDraw.Draw(im)
    for i, ln in enumerate(lines):
        d.text((70, 90 + i * 115), ln, font=font(FM, 70), fill=(60, 255, 120) if i != 3 else (255, 220, 60))
    im.save(f"{OUT}/{nm}.png")

# 6. The marriage license
im = Image.new("RGB", (900, 1150), (250, 246, 232))
d = ImageDraw.Draw(im)
d.rectangle((20, 20, 879, 1129), outline=(160, 120, 40), width=14)
ctext(d, (450, 130), "MARRIAGE", font(FK, 110), (60, 45, 20))
ctext(d, (450, 250), "LICENSE", font(FK, 110), (60, 45, 20))
d.text((90, 400), "SPOUSE 1:", font=font(FB, 52), fill=(80, 70, 50))
ctext(d, (450, 500), "YOU", font(FK, 100), (30, 30, 30))
d.text((90, 640), "SPOUSE 2:", font=font(FB, 52), fill=(80, 70, 50))
ctext(d, (450, 735), "SEMI GENIUS", font(FK, 86), (60, 60, 60))
d.line((150, 760, 760, 705), fill=(200, 20, 25), width=16)
ctext(d, (450, 880), "LARRY", font(FK, 150), (200, 20, 25))
heart(d, 730, 870, 90, (220, 30, 70))
im.save(f"{OUT}/license.png")

# 7. Little "IQ" sign for the wet brick
im = Image.new("RGB", (400, 260), (250, 250, 250))
d = ImageDraw.Draw(im)
d.rectangle((8, 8, 391, 251), outline=(30, 30, 30), width=10)
ctext(d, (200, 130), "IQ", font(FK, 170), (30, 30, 30))
im.save(f"{OUT}/iq_sign.png")

print("ep21 decals ->", OUT)
