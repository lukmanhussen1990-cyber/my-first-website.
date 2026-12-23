"""Item icons and pack pictures, made from renders of the add-on's own 3D models (tools/art)."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

import materials as M
from make_models import core_plate
from voxel import Model, rgb

HERE = Path(__file__).resolve().parent
RP = HERE.parent / "resource_pack"
ROCK = (384, 64, 32, 32)          # one rubble chunk on the effects sheet (make_effects.py)
ICONS = {"power_gloves": 64, "hero_hair": 64, "hero_jacket": 64, "hero_pants": 64, "hero_boots": 64,
         "handbook": 64, "max_portrait": 64}


def handbook():
    """The handbook only needs an icon, so its model stays in tools/art."""
    m = Model("geometry.wallop.handbook", density=10, bounds=(2, 2, (0, 0.5, 0)))
    m.bone("book")
    C = m.cube
    cover = M.leather(M.NAVY * 1.25, M.NAVY_D, worn=0.5)

    def pages(f):
        lines = 0.5 + 0.5 * np.sin((f.s * f.W if f.side and f.W < 6 else f.t * f.H if not f.side else f.s * f.W) * 13)
        return rgb("#efe5cc") * (0.80 + 0.20 * lines)[..., None]
    C("book", (-5, 0, 2.0), (10, 13, 0.8), cover)
    C("book", (-5, 0, -2.0), (10, 13, 0.8), cover)
    C("book", (4.3, 0, -1.6), (1.1, 13, 4.0), M.leather(M.ORANGE * 0.85, M.ORANGE * 0.35, worn=0.6))
    C("book", (-4.5, 0.5, -1.2), (8.8, 12, 3.2), pages)
    C("book", (-2.2, 4.6, -2.45), (4.6, 4.6, 0.5), M.metal(), mats={"north": core_plate(2.0)})
    for x in (-5.15, 3.0):
        for y in (-0.15, 11.4):
            C("book", (x, y, -2.25), (1.75, 1.75, 0.6), M.metal(M.BRASS, M.BRASS * 0.45, rgb("#f0d79a")))
    C("book", (-5.6, 5.4, -1.5), (1.0, 2.6, 4.0), M.metal(M.BRASS, M.BRASS * 0.45, rgb("#f0d79a")))
    m.paint(512, 512)
    m.save(HERE / "art/handbook.geo.json", HERE / "art/handbook_texture.png")


def outline(im, size):
    """Shrink with a thin dark rim so the icon reads well on any hotbar slot."""
    box = im.getbbox()
    im = im.crop(box)
    pad = max(im.size) * 0.06
    side = int(max(im.size) + pad * 2)
    sq = Image.new("RGBA", (side, side))
    sq.alpha_composite(im, ((side - im.width) // 2, (side - im.height) // 2))
    k = side / size
    a = sq.getchannel("A").filter(ImageFilter.GaussianBlur(k * 0.55)).point(lambda v: min(255, int(v * 2.6)))
    rim = Image.new("RGBA", sq.size, (12, 16, 26, 255))
    rim.putalpha(a)
    rim.alpha_composite(sq)
    out = rim.resize((size, size), Image.LANCZOS)
    px = np.asarray(out).copy()
    px[..., 3] = np.where(px[..., 3] < 24, 0, np.where(px[..., 3] > 225, 255, px[..., 3]))
    return Image.fromarray(px, "RGBA")


def pack_icon(size=256):
    """Max throwing his big punch in front of a shock wave."""
    n = size * 2
    y, x = np.mgrid[0:n, 0:n] / n
    cx, cy = 0.86, 0.40                                          # the fist
    d, ang = np.hypot(x - cx, y - cy), np.arctan2(y - cy, x - cx)
    r = np.random.default_rng(5)
    rays = sum(np.clip(np.cos(ang * k + p), 0, 1) ** 14 for k, p in zip((5, 7, 11, 13), r.uniform(0, 6.28, 4)))
    k = np.clip(1.15 - d * 1.05, 0, 1)[..., None]
    base = np.array([14, 26, 48]) * (1 - k) + np.array([26, 128, 150]) * k
    base = base + np.clip(rays * 0.5, 0, 1)[..., None] * k * np.array([70, 120, 120])
    base += (np.exp(-(d / 0.16) ** 2) * 1.0)[..., None] * np.array([190, 215, 215])
    for rad, w, a in ((0.30, 0.012, 0.85), (0.50, 0.016, 0.5), (0.74, 0.02, 0.28)):
        wob = rad + 0.008 * np.sin(ang * 9 + rad * 20)
        base += (np.exp(-((d - wob) / w) ** 2) * a)[..., None] * np.array([120, 215, 230])
    base *= (1 - 0.45 * np.clip(np.hypot(x - 0.5, y - 0.5) - 0.35, 0, 1))[..., None]
    im = Image.fromarray(np.uint8(np.clip(base, 0, 255)), "RGB").convert("RGBA")
    sheet = Image.open(RP / "textures/particle/wallop_fx.png").convert("RGBA")
    rx, ry, rw, rh = ROCK
    rock = sheet.crop((rx, ry, rx + rw, ry + rh))
    for px, py, s, a in ((0.10, 0.16, 0.13, 20), (0.36, 0.08, 0.08, 75), (0.90, 0.80, 0.15, 140), (0.60, 0.90, 0.08, 200), (0.93, 0.13, 0.09, 260)):
        c = rock.resize((int(n * s),) * 2, Image.LANCZOS).rotate(a, resample=Image.BICUBIC)
        c = Image.merge("RGBA", (*Image.eval(Image.merge("RGB", c.split()[:3]), lambda v: int(v * 0.62)).split(), c.getchannel("A")))
        im.alpha_composite(c, (int(px * n - c.width / 2), int(py * n - c.height / 2)))
    hero = Image.open(HERE / "art/max_hero.png").convert("RGBA")
    hero = hero.crop(hero.getbbox())
    hero = hero.resize((int(n * 0.95), int(n * 0.95 * hero.height / hero.width)), Image.LANCZOS)
    pad = Image.new("RGBA", (hero.width + 24, hero.height + 24))
    pad.paste(hero, (12, 12))
    hero = pad
    rim = Image.new("RGBA", hero.size, (8, 14, 28, 255))
    rim.putalpha(hero.getchannel("A").filter(ImageFilter.GaussianBlur(n / 130)).point(lambda v: min(255, int(v * 1.7))))
    at = ((n - hero.width) // 2, int(n * 0.52 - hero.height / 2))
    base_im = Image.new("RGBA", (n, n))
    base_im.paste(rim, at)
    im.alpha_composite(base_im)
    layer = Image.new("RGBA", (n, n))
    layer.paste(hero, at)
    im.alpha_composite(layer)
    im = im.convert("RGB").resize((size, size), Image.LANCZOS)
    for pack in ("resource_pack", "behavior_pack"):
        im.save(HERE.parent / pack / "pack_icon.png", optimize=True)


def icons():
    d = RP / "textures/items/wallop"
    d.mkdir(parents=True, exist_ok=True)
    for name, size in ICONS.items():
        outline(Image.open(HERE / f"art/{name}.png").convert("RGBA"), size).save(d / f"{name}.png", optimize=True)


if __name__ == "__main__":
    if "book" in sys.argv:
        handbook()
    else:
        icons()
        pack_icon()
    print("done")
