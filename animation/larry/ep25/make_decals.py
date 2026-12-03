"""Episode 25 in-world graphics (Pillow, outside Blender). Usage: python3 make_decals.py <out_dir> <photos_dir>
The girlfriend's photos are renders of the existing `wife` character (episode 6; ep25 render: photos/gf_*.png), your
photo a render of you_ref. Handwriting: Permanent Marker (Apache 2.0) and Caveat Bold (OFL) from Google Fonts, kept
in $LARRY_WORK/fonts.
poster_missing.png - the MISSING poster you hold up; phone_gf.png - her phone's lock screen (her selfie, ringing);
nb_cover.png - DALE'S NOTEBOOK (top secret); nb_schedule / nb_address / nb_drawing / nb_mission / nb_fill*.png - the
pages; portrait_you.png - your framed photo on Dale's wall (lipstick heart); card_yes / card_no - the vote cards."""
import os, sys, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

OUT, PH = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
LW = os.environ.get("LARRY_WORK", os.path.expanduser("~/larry_work"))
FK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
MB = "/opt/fonts/Montserrat-Black.ttf"
PM = os.path.join(LW, "fonts", "PermanentMarker-Regular.ttf")
CV = os.path.join(LW, "fonts", "Caveat-Bold.ttf")
RED, INK, BLUE_INK, PENCIL = (210, 30, 35), (28, 28, 36), (30, 50, 140), (70, 70, 78)


def font(p, s):
    return ImageFont.truetype(p, s)


def crop_fill(im, w, h, cy=0.42):
    """Scale and crop to w x h (centre horizontally, cy = vertical focus)."""
    s = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * s + 0.5), int(im.height * s + 0.5)), Image.LANCZOS)
    x0 = (im.width - w) // 2
    y0 = int(min(max(0, im.height * cy - h / 2), im.height - h))
    return im.crop((x0, y0, x0 + w, y0 + h))


def paper(w, h, seed=0, lines=True, tint=(250, 248, 240)):
    """Notebook paper: warm white with a little grain, blue rules and a red margin."""
    r = random.Random(seed)
    im = Image.new("RGB", (w, h), tint)
    px = im.load()
    for _ in range(w * h // 30):
        x, y = r.randrange(w), r.randrange(h)
        v = r.randint(-7, 3)
        c = px[x, y]; px[x, y] = (c[0] + v, c[1] + v, c[2] + v)
    d = ImageDraw.Draw(im)
    if lines:
        for y in range(int(h * 0.13), h - 20, int(h * 0.045)):
            d.line([(0, y), (w, y)], fill=(150, 185, 225), width=3)
        d.line([(int(w * 0.12), 0), (int(w * 0.12), h)], fill=(235, 120, 120), width=4)
    return im


def marker_text(d, xy, text, f, fill, anchor="la", jitter=0, seed=0, angle=0.0, im=None):
    """Text with a slight hand-drawn wobble: each letter nudged up or down a little."""
    if not jitter:
        d.text(xy, text, font=f, fill=fill, anchor=anchor)
        return
    r = random.Random(seed)
    x, y = xy
    total = d.textlength(text, font=f)
    if anchor[0] == "m":
        x -= total / 2
    for ch in text:
        d.text((x, y + r.uniform(-jitter, jitter)), ch, font=f, fill=fill, anchor="l" + anchor[1])
        x += d.textlength(ch, font=f)


def wobbly_line(d, pts, fill, width, seed=0, amp=2.0, steps=8):
    r = random.Random(seed)
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for k in range(steps):
            t = k / steps
            out.append((x0 + (x1 - x0) * t + r.uniform(-amp, amp), y0 + (y1 - y0) * t + r.uniform(-amp, amp)))
    out.append(pts[-1])
    d.line(out, fill=fill, width=width, joint="curve")


def heart(d, cx, cy, s, fill, outline=None, width=0):
    pts = []
    for k in range(60):
        t = 2 * math.pi * k / 60
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s / 32, cy - y * s / 32))
    d.polygon(pts, fill=fill, outline=outline)
    if outline and width:
        d.line(pts + [pts[0]], fill=outline, width=width)


def tape(im, box, angle, seed=0):
    """A strip of translucent tape."""
    x0, y0, x1, y1 = box
    t = Image.new("RGBA", (x1 - x0, y1 - y0), (240, 235, 200, 150))
    t = t.rotate(angle, expand=True, resample=Image.BICUBIC)
    im.paste(t, (x0, y0), t)


def photo_card(src, w, h, border=14, cy=0.42):
    p = crop_fill(Image.open(src).convert("RGB"), w, h, cy)
    card = Image.new("RGB", (w + 2 * border, h + 2 * border), (252, 252, 250))
    card.paste(p, (border, border))
    return card


GF_SMILE = os.path.join(PH, "gf_smile.png")
GF_SELFIE = os.path.join(PH, "gf_selfie.png")
YOU = os.path.join(PH, "you_photo.png")

# 1. the MISSING poster (letter size): huge red MISSING, her photo, a plea, tear-off tabs
W, H = 850, 1100
im = paper(W, H, seed=1, lines=False, tint=(250, 250, 246)); d = ImageDraw.Draw(im)
d.rectangle((18, 18, W - 18, H - 18), outline=(30, 30, 30), width=6)
d.text((W // 2, 120), "MISSING", font=font(MB, 168), fill=RED, anchor="mm")
ph = crop_fill(Image.open(GF_SMILE).convert("RGB"), 520, 500, cy=0.4)
im.paste(ph, ((W - 520) // 2, 220)); d.rectangle(((W - 520) // 2 - 4, 216, (W + 520) // 2 + 4, 724), outline=(20, 20, 20), width=8)
d.text((W // 2, 790), "HAVE YOU SEEN", font=font(MB, 66), fill=INK, anchor="mm")
d.text((W // 2, 862), "MY GIRLFRIEND?", font=font(MB, 66), fill=INK, anchor="mm")
d.text((W // 2, 925), "LAST SEEN 3 DAYS AGO", font=font(FB, 34), fill=(70, 70, 70), anchor="mm")
for k in range(8):                                                   # tear-off tabs with your number
    x0 = 40 + k * 96
    d.line([(x0, 965), (x0, H - 30)], fill=(120, 120, 120), width=2)
    t = Image.new("RGBA", (130, 40), (0, 0, 0, 0)); ImageDraw.Draw(t).text((65, 20), "CALL ME", font=font(FB, 24), fill=(40, 40, 40), anchor="mm")
    t = t.rotate(90, expand=True); im.paste(t, (x0 + 28, 975), t)
im.save(os.path.join(OUT, "poster_missing.png"))

# 2. her phone's lock screen: her selfie, the clock, and the incoming-call banner
P = crop_fill(Image.open(GF_SELFIE).convert("RGB"), 540, 1170, cy=0.38)
P = Image.eval(P, lambda v: int(v * 0.92))
d = ImageDraw.Draw(P, "RGBA")
d.text((270, 175), "3:47", font=font(FB, 150), fill=(255, 255, 255, 240), anchor="mm")
d.text((270, 270), "Thursday, December 3", font=font(FB, 30), fill=(255, 255, 255, 230), anchor="mm")
d.rounded_rectangle((30, 900, 510, 1040), radius=36, fill=(20, 20, 26, 190))
d.ellipse((52, 922, 148, 1018), fill=(60, 200, 90, 255))
d.text((100, 970), "☎", font=font("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 52), fill=(255, 255, 255, 255), anchor="mm")
d.text((170, 945), "Mom", font=font(FB, 40), fill=(255, 255, 255, 255), anchor="lm")
d.text((170, 995), "incoming call...", font=font(FB, 28), fill=(210, 210, 215, 255), anchor="lm")
P.save(os.path.join(OUT, "phone_gf.png"))

# 3. the notebook cover: pink, DALE'S NOTEBOOK, a TOP SECRET stamp, hearts and stars
W, H = 1000, 1300
im = Image.new("RGB", (W, H), (236, 120, 170)); d = ImageDraw.Draw(im)
r = random.Random(4)
for _ in range(W * H // 25):
    x, y = r.randrange(W), r.randrange(H); c = im.getpixel((x, y)); v = r.randint(-10, 6)
    im.putpixel((x, y), (c[0] + v, c[1] + v, c[2] + v))
d.rounded_rectangle((120, 180, W - 120, 560), radius=30, fill=(252, 250, 244), outline=(150, 40, 90), width=8)
marker_text(d, (W // 2, 300), "DALE'S", font(PM, 130), (40, 30, 60), anchor="mm", jitter=5, seed=1)
marker_text(d, (W // 2, 455), "NOTEBOOK", font(PM, 118), (40, 30, 60), anchor="mm", jitter=5, seed=2)
st = Image.new("RGBA", (760, 230), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
sd.rectangle((10, 10, 750, 220), outline=(200, 20, 30, 255), width=14)
sd.text((380, 118), "TOP SECRET", font=font(MB, 118), fill=(200, 20, 30, 255), anchor="mm")
st = st.rotate(-12, expand=True, resample=Image.BICUBIC); im.paste(st, (95, 650), st)
marker_text(d, (W // 2, 1080), "DO NOT READ!!!", font(PM, 86), (40, 30, 60), anchor="mm", jitter=6, seed=3)
for (x, y, s, c) in ((140, 1180, 90, (220, 30, 60)), (860, 1170, 110, (220, 30, 60)), (870, 120, 70, (255, 240, 120)),
                     (150, 110, 60, (255, 255, 255)), (820, 640, 60, (255, 255, 255))):
    heart(d, x, y, s, fill=c, outline=(120, 20, 60), width=4)
im.save(os.path.join(OUT, "nb_cover.png"))

# 4. page one: HER SCHEDULE - her photo taped on, circled in red; the day, minute by minute
im = paper(W, H, seed=11); d = ImageDraw.Draw(im)
marker_text(d, (160, 95), "HER SCHEDULE", font(PM, 104), INK, anchor="lm", jitter=4, seed=5)
wobbly_line(d, [(160, 160), (880, 168)], RED, 8, seed=1)
pc = photo_card(GF_SMILE, 250, 300, cy=0.36).rotate(6, expand=True, resample=Image.BICUBIC, fillcolor=(250, 248, 240))
im.paste(pc, (630, 960)); tape(im, (670, 945, 850, 995), 6)
d = ImageDraw.Draw(im)
for k in range(3):
    d.ellipse((600 - k * 3, 940 - k * 2, 920 + k * 2, 1290 + k * 3), outline=RED, width=5)
rows = [("7:00", "wakes up"), ("7:30", "coffee (oat latte)"), ("9:00", "work"), ("12:30", "lunch"),
        ("6:00", "gym"), ("8:00", "dinner with YOU"), ("11:00", "sleeps")]
f = font(CV, 72)
y0, step = int(H * 0.13), int(H * 0.045)
for k, (tm, what) in enumerate(rows):
    y = y0 + step * (3 + 2 * k) - 8
    d.text((150, y), tm, font=f, fill=BLUE_INK, anchor="ls")
    d.text((330, y), what, font=f, fill=BLUE_INK, anchor="ls")
yy = y0 + step * (3 + 2 * 5) - 30                                     # "YOU" in dinner with YOU: angry marks
d.text((800, yy + 10), "(ugh)", font=font(CV, 58), fill=RED, anchor="ls")
im.save(os.path.join(OUT, "nb_schedule.png"))

# 5. page two: HER ADDRESS - a hand-drawn map: DALE's house, a dotted path, HER house with a big red X
im = paper(W, H, seed=12); d = ImageDraw.Draw(im)
marker_text(d, (160, 95), "HER ADDRESS", font(PM, 104), INK, anchor="lm", jitter=4, seed=6)
wobbly_line(d, [(160, 160), (820, 166)], RED, 8, seed=2)
for (pts, s) in (([(130, 470), (900, 450)], 3), ([(130, 820), (900, 840)], 4), ([(430, 250), (450, 1150)], 5), ([(720, 250), (700, 1150)], 6)):
    wobbly_line(d, pts, PENCIL, 7, seed=s, amp=3)


def house_doodle(cx, cy, s, col, seed):
    wobbly_line(d, [(cx - s, cy), (cx - s, cy - s), (cx, cy - 1.7 * s), (cx + s, cy - s), (cx + s, cy), (cx - s, cy)], col, 7, seed=seed, amp=2)
    wobbly_line(d, [(cx - s * 0.25, cy), (cx - s * 0.25, cy - s * 0.6), (cx + s * 0.25, cy - s * 0.6), (cx + s * 0.25, cy)], col, 5, seed=seed + 1, amp=1.5)


house_doodle(260, 690, 70, INK, 20)
d.text((260, 760), "ME", font=font(PM, 52), fill=INK, anchor="mt")
heart(d, 260, 560, 46, fill=(230, 60, 90))
house_doodle(820, 1050, 70, INK, 22)
d.text((820, 1075), "HER", font=font(PM, 52), fill=INK, anchor="mt")
for k in range(3):
    o = k * 3
    d.line([(760 + o, 920 + o), (880 + o, 1040 + o)], fill=RED, width=14); d.line([(880 - o, 920 + o), (760 - o, 1040 + o)], fill=RED, width=14)
path = [(330, 640), (450, 640), (560, 650), (580, 760), (600, 880), (700, 900), (760, 950)]
for (x0, y0), (x1, y1) in zip(path, path[1:]):
    n = int(math.hypot(x1 - x0, y1 - y0) / 26)
    for k in range(n):
        if k % 2 == 0:
            t0, t1 = k / n, (k + 1) / n
            d.line([(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0), (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)], fill=RED, width=8)
d.text((150, 300), "42 Maple Street", font=font(CV, 80), fill=BLUE_INK, anchor="ls")
d.text((470, 1000), "8 min", font=font(CV, 64), fill=BLUE_INK, anchor="ls")
d.text((480, 1160), "bring snacks", font=font(CV, 60), fill=BLUE_INK, anchor="ls")
im.save(os.path.join(OUT, "nb_address.png"))

# 6. page three: the crayon drawing - you and Dale in bed, spooning, hearts all round, ME + YOU 4EVER
im = paper(W, H, seed=13); d = ImageDraw.Draw(im)
r = random.Random(9)


def crayon(pts, col, width, seed, amp=3.0, passes=3):
    for p in range(passes):
        wobbly_line(d, [(x + r.uniform(-2, 2), y + r.uniform(-2, 2)) for x, y in pts], col, width, seed=seed + p * 7, amp=amp)


def crayon_fill(poly, col, seed, step=9):
    """Scribble-fill a polygon like a kid with a crayon (diagonal strokes clipped to it)."""
    mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).polygon(poly, fill=255)
    layer = Image.new("RGB", im.size, col); sc = Image.new("L", im.size, 0); sd = ImageDraw.Draw(sc)
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    rr = random.Random(seed)
    for k in range(int(min(xs)) - 400, int(max(xs)) + 400, step):
        sd.line([(k + rr.uniform(-3, 3), max(ys) + 5), (k + 300 + rr.uniform(-3, 3), min(ys) - 5)], fill=rr.randint(170, 235), width=step - 2)
    from PIL import ImageChops
    m = ImageChops.multiply(mask, sc)
    im.paste(layer, (0, 0), m)


crayon_fill([(130, 780), (890, 780), (890, 960), (130, 960)], (90, 140, 230), 1)            # the blanket
crayon_fill([(110, 960), (910, 960), (910, 1015), (110, 1015)], (150, 95, 50), 2)            # bed frame
crayon_fill([(105, 600), (160, 600), (160, 1130), (105, 1130)], (150, 95, 50), 3)            # headboard
crayon_fill([(170, 640), (330, 640), (330, 780), (170, 780)], (250, 250, 250), 4)            # pillow
d = ImageDraw.Draw(im)
crayon([(110, 1015), (110, 1130)], (110, 70, 35), 9, 31); crayon([(910, 1015), (910, 1130)], (110, 70, 35), 9, 32)
# Dale behind (dark brown face, cornrows), you in front (light face, black hair) - Dale beaming, you not so much
d.ellipse((190, 540, 370, 720), fill=(95, 60, 40))
for k in range(5):
    crayon([(215 + k * 33, 548), (215 + k * 33, 610)], (20, 20, 20), 7, 41 + k, amp=1.5)
d.ellipse((236, 615, 256, 635), fill=(255, 255, 255)); d.ellipse((296, 615, 316, 635), fill=(255, 255, 255))
d.ellipse((242, 621, 252, 631), fill=(20, 20, 20)); d.ellipse((302, 621, 312, 631), fill=(20, 20, 20))
d.arc((230, 615, 330, 695), 20, 160, fill=(255, 235, 235), width=8)
d.ellipse((350, 590, 530, 770), fill=(250, 205, 175))
d.chord((350, 575, 530, 690), 180, 360, fill=(25, 20, 18))
d.ellipse((400, 680, 416, 696), fill=(20, 20, 20)); d.ellipse((460, 680, 476, 696), fill=(20, 20, 20))
d.arc((410, 708, 470, 748), 200, 340, fill=(150, 40, 40), width=7)
crayon([(330, 700), (420, 800), (560, 820)], (95, 60, 40), 18, 50)                          # Dale's arm round you
for k, (x, y, s) in enumerate(((640, 650, 80), (760, 560, 100), (850, 690, 64), (590, 520, 56), (880, 470, 70), (150, 500, 55))):
    heart(d, x, y, s, fill=(230, 50, 80))
d.ellipse((800, 140, 920, 260), fill=(255, 210, 40)); d.arc((830, 180, 890, 230), 20, 160, fill=(120, 80, 20), width=5)
for k in range(10):
    a = k * math.pi / 5
    crayon([(860 + 75 * math.cos(a), 200 + 75 * math.sin(a)), (860 + 105 * math.cos(a), 200 + 105 * math.sin(a))], (255, 190, 30), 7, 60 + k, amp=1.5)
marker_text(d, (480, 330), "ME + YOU", font(PM, 120), (230, 50, 80), anchor="mm", jitter=6, seed=8)
marker_text(d, (480, 450), "4EVER", font(PM, 96), (90, 140, 230), anchor="mm", jitter=6, seed=9)
d.text((150, 1180), "us. spooning.", font=font(CV, 64), fill=PENCIL, anchor="ls")
im.save(os.path.join(OUT, "nb_drawing.png"))

# 7. the last page: MISSION COMPLETE in big red marker, a huge tick, a smiley, hearts
im = paper(W, H, seed=14); d = ImageDraw.Draw(im)
marker_text(d, (W // 2, 330), "MISSION", font(PM, 190), RED, anchor="mm", jitter=7, seed=10)
marker_text(d, (W // 2, 560), "COMPLETE", font(PM, 170), RED, anchor="mm", jitter=7, seed=11)
for k in range(3):
    wobbly_line(d, [(270 + k * 4, 860), (400 + k * 4, 990), (720 + k * 3, 700)], (40, 160, 70), 26, seed=70 + k, amp=3)
d.ellipse((90, 950, 250, 1110), outline=INK, width=8)
d.ellipse((130, 995, 150, 1015), fill=INK); d.ellipse((190, 995, 210, 1015), fill=INK)
d.arc((120, 1000, 220, 1080), 20, 160, fill=INK, width=8)
for (x, y, s) in ((830, 960, 80), (880, 1100, 55), (760, 1130, 45)):
    heart(d, x, y, s, fill=(230, 50, 80))
d.text((W // 2, 760), "finally", font=font(CV, 80), fill=BLUE_INK, anchor="mm")
im.save(os.path.join(OUT, "nb_mission.png"))

# 8. filler pages (the riffle): doodles and lists
notes = [["Plan A", "be nice", "Plan B", "be nicer", "Plan C", "???"], ["practice spooning", "(pillow)", "(Larry)", "(pillow again)"],
         ["D + Y", "D + Y", "D + Y", "D + Y", "D + Y"], ["shopping:", "yarn", "more yarn", "high heels (size 6)", "snacks"],
         ["things she", "has that", "I don't:", "YOU"], ["day 1", "day 2", "day 3", "almost..."]]
for k, lines in enumerate(notes):
    im = paper(W, H, seed=20 + k); d = ImageDraw.Draw(im)
    y0, step = int(H * 0.13), int(H * 0.045)
    for j, t in enumerate(lines):
        d.text((150, y0 + step * (2 + 2 * j) - 8), t, font=font(CV, 74), fill=BLUE_INK if k % 2 else PENCIL, anchor="ls")
    rr = random.Random(k)
    for _ in range(3):
        heart(d, rr.randint(600, 900), rr.randint(700, 1200), rr.randint(40, 90), fill=(230, 50, 80))
    im.save(os.path.join(OUT, f"nb_fill{k}.png"))

# 9. your photo for Dale's wall, a red lipstick heart drawn over it
p = crop_fill(Image.open(YOU).convert("RGB"), 600, 760, cy=0.38)
d = ImageDraw.Draw(p)
pts = []
for k in range(80):
    t = 2 * math.pi * k / 80
    x = 16 * math.sin(t) ** 3; y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
    pts.append((300 + x * 15.5, 330 - y * 15.5))
d.line(pts + [pts[0]], fill=(200, 20, 50), width=16, joint="curve")
p.save(os.path.join(OUT, "portrait_you.png"))

# 10. the vote cards (the same green YES / red NO as episodes 15-16)
for name, txt, col in (("card_yes", "YES", (40, 170, 70)), ("card_no", "NO", (215, 40, 40))):
    c = Image.new("RGB", (800, 560), (250, 250, 248)); cd = ImageDraw.Draw(c)
    cd.rounded_rectangle((18, 18, 782, 542), radius=40, fill=col)
    cd.text((400, 285), txt, font=font(MB, 300), fill=(255, 255, 255), anchor="mm")
    c.save(os.path.join(OUT, f"{name}.png"))
print("decals ->", OUT)
