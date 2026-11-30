"""Episode 20 in-world graphics (Pillow). Usage: python3 make_decals.py <out_dir>
The framed photo of "your baby" is cut from episode 17's rendered close-up of you (frames720/sh07)."""
import os, sys, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
FK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FI = "/usr/share/fonts/opentype/inter/Inter-BlackItalic.otf"
FD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W17 = os.path.join(os.path.dirname(os.path.abspath(OUT)), "..", "ep17", "frames720", "sh07", "f_0020.png")
rnd = random.Random(20)


def font(p, s):
    return ImageFont.truetype(p, s)


def ctext(d, xy, text, f, fill):
    d.text(xy, text, font=f, fill=fill, anchor="mm")


def hand(im, xy, text, f, fill, jitter=5, tilt=4.0, seed=1):
    r = random.Random(seed)
    d = ImageDraw.Draw(im)
    w = sum(d.textlength(c, font=f) for c in text)
    x = xy[0] - w / 2
    for c in text:
        cw = d.textlength(c, font=f)
        if c != " ":
            g = Image.new("RGBA", (int(cw * 2 + 40), int(f.size * 2)), (0, 0, 0, 0))
            ImageDraw.Draw(g).text((g.width / 2, g.height / 2), c, font=f, fill=fill, anchor="mm")
            g = g.rotate(r.uniform(-tilt, tilt), resample=Image.BICUBIC)
            im.alpha_composite(g, (int(x + cw / 2 - g.width / 2), int(xy[1] - g.height / 2 + r.uniform(-jitter, jitter))))
        x += cw


def heart(d, cx, cy, s, fill):
    r = s * 0.3
    d.ellipse((cx - 2 * r, cy - r * 1.6, cx, cy + r * 0.4), fill=fill)
    d.ellipse((cx, cy - r * 1.6, cx + 2 * r, cy + r * 0.4), fill=fill)
    d.polygon([(cx - 1.95 * r, cy - 0.35 * r), (cx + 1.95 * r, cy - 0.35 * r), (cx, cy + 2.0 * r)], fill=fill)


def holly(d, cx, cy, s):
    for dx, rot in ((-1, -1), (1, 1)):
        d.ellipse((cx + dx * s * 0.9 - s * 0.7, cy - s * 0.35, cx + dx * s * 0.9 + s * 0.7, cy + s * 0.35), fill=(30, 120, 50))
    for k, (dx, dy) in enumerate(((0, -0.15), (-0.28, 0.12), (0.28, 0.12))):
        d.ellipse((cx + dx * s - s * 0.22, cy + dy * s - s * 0.22, cx + dx * s + s * 0.22, cy + dy * s + s * 0.22), fill=(200, 20, 30))


# 1. Dale's letter to Santa: cream paper, red and green border, holly, hand-lettered
W, H = 900, 1200
im = Image.new("RGBA", (W, H), (255, 248, 230, 255))
d = ImageDraw.Draw(im)
for k in range(0, 2 * (W + H), 60):                                      # candy-cane border
    col = (200, 25, 35) if (k // 60) % 2 == 0 else (30, 120, 50)
    if k < W:
        d.rectangle((k, 0, k + 60, 26), fill=col); d.rectangle((W - k - 60, H - 27, W - k, H), fill=col)
    elif k < W + H:
        y = k - W; d.rectangle((W - 27, y, W, y + 60), fill=col); d.rectangle((0, H - y - 60, 26, H - y), fill=col)
holly(d, 120, 110, 60); holly(d, W - 120, 110, 60)
INK = (40, 30, 90, 255)
hand(im, (W / 2, 250), "Dear Santa,", font(FI, 96), INK, seed=2)
hand(im, (W / 2, 420), "I've been a very", font(FB, 72), INK, seed=3)
hand(im, (W / 2, 510), "GOOD BOY.", font(FK, 96), (200, 25, 35, 255), seed=4)
hand(im, (W / 2, 660), "All I want for", font(FB, 72), INK, seed=5)
hand(im, (W / 2, 750), "Christmas is", font(FB, 72), INK, seed=6)
hand(im, (W / 2, 860), "MY BABY", font(FK, 110), (200, 25, 35, 255), seed=7)
hand(im, (W / 2, 1010), "Love, Dale", font(FI, 84), INK, seed=8)
d = ImageDraw.Draw(im)
heart(d, 690, 1000, 70, (215, 25, 60))
im.save(f"{OUT}/letter_santa.png")

# 2. Framed photo of your baby (gold frame, a little heart in the corner)
try:
    ph = Image.open(W17).convert("RGB").crop((110, 210, 610, 830))
except FileNotFoundError:
    ph = Image.new("RGB", (500, 620), (150, 160, 180))
ph = ph.resize((400, 496))
fr = Image.new("RGB", (480, 576), (196, 150, 60))
d = ImageDraw.Draw(fr)
for k in range(10):
    c = 150 + k * 9
    d.rectangle((k * 2, k * 2, 479 - k * 2, 575 - k * 2), outline=(c, int(c * 0.78), int(c * 0.35)), width=2)
fr.paste(ph, (40, 40))
d = ImageDraw.Draw(fr)
heart(d, 412, 500, 70, (225, 30, 70))
fr.save(f"{OUT}/photo_baby.png")

# 3. Phone screens: Dale calling / call declined
for nm, title, sub, col in (("phone_call", "DALE", "is calling...", (30, 160, 70)), ("phone_declined", "CALL", "DECLINED", (210, 30, 40))):
    im = Image.new("RGB", (540, 1100), (18, 20, 28))
    d = ImageDraw.Draw(im)
    d.ellipse((170, 170, 370, 370), fill=(70, 80, 100))
    heart(d, 270, 265, 120, (230, 40, 80))
    ctext(d, (270, 470), title, font(FK, 96), (255, 255, 255))
    ctext(d, (270, 570), sub, font(FB, 56), col if nm == "phone_declined" else (200, 200, 210))
    if nm == "phone_call":
        d.ellipse((90, 860, 210, 980), fill=(210, 30, 40)); d.ellipse((330, 860, 450, 980), fill=(30, 170, 70))
    im.save(f"{OUT}/{nm}.png")

# 4. The mailbox name plate: the old name crossed out, a new one
im = Image.new("RGB", (900, 420), (250, 250, 246))
d = ImageDraw.Draw(im)
d.rectangle((8, 8, 891, 411), outline=(40, 40, 40), width=10)
ctext(d, (450, 120), "DALE'S BABY", font(FK, 104), (60, 60, 60))
d.line((70, 140, 830, 95), fill=(200, 20, 25), width=18)
d.line((80, 95, 820, 145), fill=(200, 20, 25), width=14)
hand(im.convert("RGBA"), (450, 300), "GO AWAY", font(FK, 130), (20, 20, 20, 255), seed=9)
im2 = im.convert("RGBA")
hand(im2, (450, 300), "GO AWAY", font(FK, 130), (20, 20, 20, 255), seed=9)
im2.convert("RGB").save(f"{OUT}/nameplate.png")

# 5. Gift tag
im = Image.new("RGBA", (500, 300), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
d.rounded_rectangle((10, 10, 489, 289), 30, fill=(250, 246, 232, 255), outline=(200, 160, 60, 255), width=8)
d.ellipse((30, 125, 70, 165), fill=(0, 0, 0, 0), outline=(200, 160, 60, 255), width=6)
d.text((110, 60), "TO: DALE", font=font(FK, 62), fill=(200, 25, 35, 255))
d.text((110, 160), "FROM: SANTA", font=font(FB, 52), fill=(30, 110, 50, 255))
heart(d, 440, 80, 50, (225, 30, 70))
im.save(f"{OUT}/gift_tag.png")

# 6. "LETTERS TO SANTA" mailbox sign
im = Image.new("RGB", (800, 300), (200, 25, 35))
d = ImageDraw.Draw(im)
d.rectangle((10, 10, 789, 289), outline=(255, 255, 255), width=10)
ctext(d, (400, 105), "LETTERS TO", font(FK, 84), (255, 255, 255))
ctext(d, (400, 205), "SANTA", font(FK, 110), (255, 240, 120))
im.save(f"{OUT}/santa_sign.png")

print("ep20 decals ->", OUT)
