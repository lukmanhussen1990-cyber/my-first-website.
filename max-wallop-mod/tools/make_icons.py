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


def icons():
    d = RP / "textures/items/wallop"
    d.mkdir(parents=True, exist_ok=True)
    for name, size in ICONS.items():
        outline(Image.open(HERE / f"art/{name}.png").convert("RGBA"), size).save(d / f"{name}.png", optimize=True)


if __name__ == "__main__":
    handbook() if "book" in sys.argv else icons()
    print("done")
