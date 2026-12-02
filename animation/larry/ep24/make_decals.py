"""Episode 24 in-world graphics (Pillow, outside Blender). Usage: python3 make_decals.py <out_dir>
tally_yours.png - your bathroom's painted back wall covered in three years of tally marks (opaque, in the paint's
colour, so it is the wall itself and not a transparent decal); phone_dale.png - the incoming call; bidet_box.png -
the box the bidet came in; box_*.png - moving-box labels; sign_city.png - the highway sign into the new city."""
import os, sys, math, random
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
FK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
MB = "/opt/fonts/Montserrat-Black.ttf"
PAINT_YOURS = (0.62, 0.8, 0.72)            # world/bathroom.py STYLES["yours"]["paint"] (linear)
WALL_W, WALL_H = 2.8, 2.5 - 1.22 - 0.06    # bathroom W, and H - TILE_Z - a little


def srgb(c):
    return tuple(int(255 * (v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)) for v in c)


def font(p, s):
    return ImageFont.truetype(p, s)


# 1. tally marks: groups of five in black marker, row after row (about three years' worth)
ppm = 420
W_, H_ = int(WALL_W * ppm), int(WALL_H * ppm)
im = Image.new("RGB", (W_, H_), srgb(PAINT_YOURS)); d = ImageDraw.Draw(im)
r = random.Random(3)
lw = max(3, int(0.006 * ppm)); gh, gw = int(0.085 * ppm), int(0.075 * ppm)
ink = (20, 20, 26)
y = int(0.05 * ppm); groups = 0
while y + gh < H_ - int(0.04 * ppm):
    x = int(0.04 * ppm) + r.randint(0, int(0.03 * ppm))
    while x + gw < W_ - int(0.04 * ppm):
        cx = x - W_ / 2
        if not (-0.95 * ppm < cx < -0.5 * ppm and y > H_ - 0.85 * ppm) and not (-0.36 * ppm < cx < 0.36 * ppm and y + gh > H_ - 0.42 * ppm):
            sl = r.uniform(-0.12, 0.12)
            for k in range(4):
                xx = x + k * gw // 5 + r.randint(-2, 2)
                d.line([(xx, y + r.randint(0, 4)), (xx + int(sl * gh), y + gh - r.randint(0, 4))], fill=ink, width=lw)
            d.line([(x - gw // 10, int(y + gh * 0.8)), (int(x + gw * 0.85), int(y + gh * 0.15))], fill=ink, width=lw)
            groups += 1
        x += gw + int(0.03 * ppm) + r.randint(-4, 6)
    y += gh + int(0.04 * ppm) + r.randint(-3, 3)
im.save(os.path.join(OUT, "tally_yours.png"))
print("tally groups", groups, "=", groups * 5, "marks")

# 2. the phone's incoming call: DALE, a toilet-roll avatar, decline / accept
P = Image.new("RGB", (540, 1170), (0, 0, 0)); d = ImageDraw.Draw(P)
for yy in range(1170):
    t = yy / 1170
    d.line([(0, yy), (540, yy)], fill=(int(30 + 25 * t), int(36 + 20 * t), int(60 + 30 * t)))
d.text((270, 150), "incoming call", font=font(FB, 34), fill=(200, 205, 220), anchor="mm")
d.ellipse((150, 230, 390, 470), fill=(245, 245, 240))                     # avatar: a toilet roll
d.ellipse((200, 300, 340, 400), fill=(225, 225, 220)); d.ellipse((240, 325, 300, 375), fill=(150, 110, 70))
d.ellipse((255, 337, 285, 363), fill=(60, 45, 30))
d.text((270, 560), "DALE", font=font(MB, 120), fill=(255, 255, 255), anchor="mm")
d.text((270, 650), "mobile", font=font(FB, 34), fill=(190, 195, 210), anchor="mm")
for cx, col in ((140, (235, 60, 50)), (400, (60, 200, 90))):
    d.ellipse((cx - 62, 900, cx + 62, 1024), fill=col)
d.line([(115, 950), (165, 975)], fill=(255, 255, 255), width=14)       # handset glyphs (simple)
d.line([(375, 975), (425, 950)], fill=(255, 255, 255), width=14)
P.save(os.path.join(OUT, "phone_dale.png"))

# 3. the bidet's box
B = Image.new("RGB", (900, 600), (240, 240, 236)); d = ImageDraw.Draw(B)
d.rectangle((0, 0, 900, 110), fill=(30, 110, 200))
d.text((450, 58), "AQUA-JET", font=font(MB, 70), fill=(255, 255, 255), anchor="mm")
d.text((450, 250), "BIDET 3000", font=font(MB, 120), fill=(20, 60, 130), anchor="mm")
d.text((450, 360), "TURBO WASH  -  NO HANDS NEEDED", font=font(FB, 38), fill=(40, 40, 50), anchor="mm")
for k in range(5):                                                         # water drops
    cx, cy = 140 + k * 155, 480
    d.ellipse((cx - 28, cy - 18, cx + 28, cy + 38), fill=(70, 160, 240))
    d.polygon([(cx - 26, cy), (cx, cy - 50), (cx + 26, cy)], fill=(70, 160, 240))
B.save(os.path.join(OUT, "bidet_box.png"))

# 4. moving-box labels (black marker on cardboard)
for name, text in (("box_kitchen", "KITCHEN"), ("box_stuff", "STUFF"), ("box_secret", "DON'T TELL\nDALE")):
    L = Image.new("RGB", (600, 400), (196, 150, 98)); d = ImageDraw.Draw(L)
    d.multiline_text((300, 200), text, font=font(FK, 92 if "\n" not in text else 78), fill=(25, 22, 20), anchor="mm",
                     align="center", spacing=8)
    L.save(os.path.join(OUT, f"{name}.png"))

# 5. the highway sign into the new city
S = Image.new("RGB", (1200, 600), (0, 110, 70)); d = ImageDraw.Draw(S)
d.rounded_rectangle((18, 18, 1182, 582), radius=40, outline=(250, 250, 250), width=14)
d.text((600, 230), "NEW CITY", font=font(FK, 200), fill=(250, 250, 250), anchor="mm")
d.text((600, 450), "NEXT EXIT  →", font=font(FK, 110), fill=(250, 250, 250), anchor="mm")
S.save(os.path.join(OUT, "sign_city.png"))
print("decals ->", OUT)
