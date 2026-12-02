import sys, os
from PIL import Image, ImageDraw
d = sys.argv[1]; out = sys.argv[2]
files = sorted(f for f in os.listdir(d) if f.endswith(".png"))
W, H, cols = 270, 480, 7
rows = (len(files) + cols - 1) // cols
sheet = Image.new("RGB", (cols * W, rows * (H + 18)), "white")
dr = ImageDraw.Draw(sheet)
for k, f in enumerate(files):
    im = Image.open(os.path.join(d, f)).convert("RGB").resize((W, H))
    x, y = (k % cols) * W, (k // cols) * (H + 18)
    sheet.paste(im, (x, y + 18)); dr.text((x + 4, y + 3), f[:-4], fill="black")
sheet.save(out); print(len(files), sheet.size)
