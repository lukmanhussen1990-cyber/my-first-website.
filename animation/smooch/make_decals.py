"""Smooch: the printed images the sets use (system Python + Pillow). Usage: python3 make_decals.py [outdir]
ticket.png  - the $15 cinema ticket stub (ADMIT ONE, the price big, screen / row / seat, a torn perforated edge)
credits.png - the film's end credits: white text on black, a tall strip that scrolls up the cinema screen
sign.png    - the cinema's lit sign for the night car park (CINEMA in white on red)"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.environ.get("LARRY_WORK", "/root/larry_work"), "smooch", "decals")
os.makedirs(OUT, exist_ok=True)
FB = "/opt/fonts/Montserrat-ExtraBold.ttf"
FK = "/opt/fonts/Montserrat-Black.ttf"
FR = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"


def font(path, sz):
    try:
        return ImageFont.truetype(path, sz)
    except OSError:
        return ImageFont.load_default()


def centered(d, y, text, f, fill, W):
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill)


# the ticket: cream card, red band, black print; 1200 x 520 (the prop is 0.15 x 0.065 m)
W, H = 1200, 520
im = Image.new("RGB", (W, H), (246, 236, 214))
d = ImageDraw.Draw(im)
d.rectangle((0, 0, W, 92), fill=(196, 28, 36))
centered(d, 14, "ADMIT ONE", font(FK, 64), (255, 246, 230), W - 260)
d.rectangle((W - 262, 0, W - 254, H), fill=(214, 200, 176))
for y in range(10, H, 34):                                   # the perforation
    d.ellipse((W - 268, y, W - 248, y + 16), fill=(176, 160, 136))
centered(d, 112, "$15.00", font(FK, 210), (24, 20, 18), W - 260)
centered(d, 352, "SCREEN 4  -  ROW E  -  SEAT 7", font(FB, 46), (40, 34, 30), W - 260)
centered(d, 420, "LOVE IN THE DARK   7:30 PM", font(FR, 40), (90, 80, 70), W - 260)
sf = font(FK, 50)
stub = Image.new("RGB", (H, 250), (246, 236, 214))
sd = ImageDraw.Draw(stub)
sd.text((40, 40), "ADMIT", font=sf, fill=(196, 28, 36)); sd.text((40, 110), "ONE", font=sf, fill=(196, 28, 36))
sd.text((300, 70), "$15", font=font(FK, 80), fill=(24, 20, 18))
im.paste(stub.rotate(90, expand=True), (W - 250, 0))
im.save(os.path.join(OUT, "ticket.png"))

# the credits: 1024 x 4096 strip (the screen shows a 1024 x ~430 window of it as it scrolls)
W, H = 1024, 4096
im = Image.new("RGB", (W, H), (0, 0, 0))
d = ImageDraw.Draw(im)
y = 520
centered(d, y, "LOVE IN THE DARK", font(FK, 70), (255, 255, 255), W); y += 170
roles = [("Directed by", "JORDAN WELLS"), ("Written by", "PAT MORENO   &   SAM OKAFOR"), ("Produced by", "RILEY CHEN"),
         ("Director of Photography", "ALEX KOVAC"), ("Edited by", "CASEY BRANDT"), ("Music by", "DREW HALVORSEN"),
         ("Production Designer", "MORGAN ADEYEMI"), ("Costume Designer", "TAYLOR VOSS"), ("Casting by", "JAMIE ORTIZ"),
         ("Sound Design", "QUINN MAREK"), ("Visual Effects", "ROBIN ASHFORD"), ("Gaffer", "LEE DUNMORE"),
         ("Key Grip", "SKYLER BIANCHI"), ("Script Supervisor", "AVERY LINDQVIST"), ("Stunt Coordinator", "DANA FROST"),
         ("Hair & Make-up", "PEYTON ROURKE"), ("Location Manager", "CAMERON YATES"), ("Catering", "THE HUNGRY TRUCK CO.")]
fr, fn = font(FR, 34), font(FB, 44)
for role, name in roles:
    centered(d, y, role, fr, (190, 190, 190), W); y += 50
    centered(d, y, name, fn, (255, 255, 255), W); y += 120
    if y > H - 300:
        break
im.save(os.path.join(OUT, "credits.png"))

# the sign over the cinema doors: red panel, white letters, a thin white border
W, H = 2048, 512
im = Image.new("RGB", (W, H), (150, 10, 18))
d = ImageDraw.Draw(im)
d.rectangle((14, 14, W - 15, H - 15), outline=(255, 240, 220), width=10)
centered(d, 70, "CINEMA", font(FK, 330), (255, 246, 232), W)
im.save(os.path.join(OUT, "sign.png"))
print("decals ->", OUT)
