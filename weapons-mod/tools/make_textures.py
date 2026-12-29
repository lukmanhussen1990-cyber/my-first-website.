#!/usr/bin/env python3
"""Draws every texture of the Arsenal add-on from hand-made character grids.

Run with no arguments:  python3 make_textures.py
Each icon is 16 rows of 16 characters plus a palette; '.' is transparent.
Edit a grid or a colour, run again, and the PNG files are rewritten.
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
RP = ROOT / "resource_packs" / "arsenal_rp"
BP = ROOT / "behavior_packs" / "arsenal_bp"
ITEMS = RP / "textures" / "items" / "arsenal"
PARTICLES = RP / "textures" / "particle"

# name -> (palette, grid)
ICONS = {}

# Realistic steel longsword: fullered blade, bronze crossguard, leather grip.
ICONS["longsword"] = ({
    "K": "2b3240",                                              # steel outline
    "H": "f1f6fa", "L": "c3ced8", "M": "98a5b2", "F": "6d7a88",  # steel, F = fuller
    "O": "45260f", "B": "e8b052", "b": "b0732e",                 # bronze
    "N": "24130f", "l": "7d4531", "g": "4d2820",                 # leather
}, """
.............KKK
............KHLK
...........KHLMK
..........KHFMK.
.........KHFMK..
..OO....KHFMK...
..OBO..KHFMK....
..ObBOKHFMK.....
...ObBHFMK......
....ObBMK.......
...NlgbBO.......
..NllNObBO......
.NlgN..ObBO.....
OBbO....OOO.....
ObbO............
.OO.............
""")

# Katana: thin blade that curves up and over, small round guard, long grip.
ICONS["katana"] = ({
    "K": "262d3b",
    "E": "f7fbff", "S": "a9b7c6",
    "D": "3d2a14", "G": "dba63c", "g": "96682a",
    "B": "17151c", "b": "3f3a48", "R": "c42a33", "r": "7f151f",
}, """
............KKKK
..........KKEEEK
.........KEESSK.
........KESSKK..
.......KESKK....
.......KESK.....
....DDKESK......
....DGGESK......
.....DGgD.......
....BRrGgD......
...BbRBDD.......
..BRrB..........
.BbRB...........
BRrB............
DGD.............
DD..............
""")

# Battle axe: two crescent blades joined by a steel socket on a wooden haft.
ICONS["battle_axe"] = ({
    "K": "1f252f",
    "H": "dbe4eb", "L": "97a4b1", "M": "626e7b", "D": "434c58",
    "N": "2f1c0f", "l": "b07a45", "d": "7c502a",
}, """
.....KKKK....NN.
....KHHHLK..NldN
...KHHLLK..NldN.
..KHHLLMK.NldN..
..KHLLMMDKldN...
..KHLKKMLMDK..K.
..KLK..LMDDMKKLK
...K..NldKDMMLHK
.....NldN.KMLLHK
....NldN..KLLHHK
...NldN..KLLHHK.
..NldN..KLHHHK..
.NldN....KKKK...
NldN............
NdN.............
.N..............
""")

# War hammer: one heavy square block of iron, grooved near both faces.
ICONS["war_hammer"] = ({
    "K": "22262e",
    "H": "d6dde2", "L": "a9b2b9", "M": "7b848d", "D": "59626b", "X": "3a414b",
    "N": "2a170c", "l": "a4683a", "d": "6b4022", "w": "cc9c60",
}, """
.......KK.......
......KHLK..NN..
.....KHLMXKNldN.
....KHLMXLMKdN..
...KHLMXLMMMK...
....KMXLMMMDDK..
.....KLMMMDDXLK.
......KMMDDXLMDK
.....NlKDDXLMDK.
....NldNKXLMDK..
...NwlN..KMDK...
..NldN....KK....
.NwlN...........
NldN............
NdN.............
.N..............
""")

# Spear: thin shaft corner to corner, leaf-shaped tip, red cloth tie.
ICONS["spear"] = ({
    "K": "2a3140",
    "H": "eef4f8", "L": "b9c5d0", "M": "8592a0", "D": "66727f",
    "N": "3a2212", "l": "b98049", "d": "8a5a30",
    "k": "4a0d12", "R": "d2323a", "r": "931c25",
}, """
..............KK
............KKHK
..........KKHLK.
.........KHHMDK.
.........KHMDK..
.........KMDDK..
.......kRrKKK...
.......krRk.....
......NlNkRk....
.....NdN..krk...
....NlN....k....
...NlN..........
..NdN...........
.NlN............
NlN.............
NN..............
""")

# Dagger: short wide blade with a poisoned edge.
ICONS["dagger"] = ({
    "K": "27313a",
    "g": "7ccf4c", "G": "c9f59a", "L": "dbe5ea", "M": "a3b0ba", "F": "71808c",
    "O": "1d1a20", "B": "b0a68c", "b": "716852",
    "p": "54495f", "P": "332c3e",
}, """
................
................
...........KKK..
..........KKGK..
........KKGLK...
.......KgLFMK...
......KgLFMK....
..OO.KgLFMMK....
..OBOKLFMMK.....
...OBOFMMK......
....ObOKK.......
..OpPObO........
.OpPO.ObO.......
OBbO...O........
ObO.............
.O..............
""")

# Flintlock pistol: walnut grip, brass guard, steel barrel, cocked hammer.
ICONS["flintlock"] = ({
    "K": "262a33",
    "H": "d3dbe2", "M": "8c98a4", "D": "5b6672",
    "O": "2b160b", "w": "a8683a", "W": "754322", "x": "532d16",
    "G": "ecc25a", "g": "a87a2c", "o": "4a3010",
    "F": "f4ead2",
}, """
.............KK.
............KHMK
...........KHMK.
..KKK.....KHMgo.
..KMFK...KHMwO..
..KMK...KHMwO...
...KMKKKHMwO....
....KDMHMwO.....
....OKHMwWo.....
...OwwDwWOGo....
..OwwWWOg.Go....
..OwWWOgGGo.....
..OwWxOooo......
.OwwWxO.........
.OGGgO..........
..OOO...........
""")

# Musket balls: three lead balls in a little pile.
ICONS["musket_ball"] = ({
    "K": "23262f",
    "W": "eef1f4", "H": "b4bbc4", "M": "858d98", "D": "5f6671", "X": "454b55",
}, """
................
................
......KKK.......
.....KHMMK......
....KHWHMDK.....
....KHHMMDK.....
....KMMMDXK.....
...KKKDDXKKK....
..KHMMKKKHMMK...
.KHWHMDKHWHMDK..
.KHHMMDKHHMMDK..
.KMMMDXKMMMDXK..
..KDDXK.KDDXK...
...KKK...KKK....
................
................
""")

# Inferno staff: charred wood, gold claw, burning orb.
ICONS["inferno_staff"] = ({
    "N": "1d1113", "c": "5c4640", "d": "3a2828", "e": "ff7a1a",
    "O": "5a2c08", "G": "f6c64a", "g": "b97a1e",
    "R": "a8240c", "r": "e8500f", "o": "ff9a1f", "y": "ffd84a", "W": "fffbd0",
}, """
...........R...R
..........RrR.rR
......OO..RrorrR
.....OGGORrooorR
.....OGO.RoyyorR
.....OGO.RoWWyoR
.....OgGORGyyorR
......OgGGRrorR.
.....NdOgGGRRR..
....NcdNOgGOOGO.
...NceN..OgggGO.
..NcdN....OOOO..
.NedN...........
NcdN............
NdN.............
.N..............
""")

# Storm blade: a bolt of lightning on a winged silver guard.
ICONS["storm_blade"] = ({
    "K": "1c2a5e",
    "W": "f0ffff", "C": "7fe6fb", "B": "35a4e4", "P": "9a5cf5",
    "T": "30374f", "S": "ccd6e2", "s": "8592a8",
    "N": "1b1833", "v": "6a55a6", "n": "3f3170",
}, """
..............KK
...........K.KWK
..........KWKWCK
..........KWCPBK
.......K.KWPPBK.
..T...KWKKWPKK..
.TST..KWCWPBK...
.TSSTKWPPPBK....
..TsSKWPBKK.....
...TsSWBK.......
....TPSTT.......
..NvnTsST.......
.NvnN.TsST......
NvnN...TSST.....
TSsT....TT......
.TT.............
""")


# Particle sheets: 8x8, colour plus alpha, meant for additive blending.
SPRITES = {}

SPRITES["arsenal_ember"] = ({
    "a": ("ff5a10", 60), "b": ("ff6e14", 120), "c": ("ff8a1e", 190),
    "d": ("ffb030", 235), "e": ("ffdc64", 255), "f": ("fffbe0", 255),
}, """
..abba..
.bcddcb.
acdeedca
bdeffedb
bdeffedb
acdeedca
.bcddcb.
..abba..
""")

SPRITES["arsenal_spark"] = ({
    "a": ("3cb4ff", 90), "b": ("50c8ff", 150), "c": ("8ce6ff", 220),
    "d": ("c8f8ff", 255), "W": ("ffffff", 255),
}, """
...b....
...c....
..adda..
..dWWdcb
bcdWWd..
..adda..
....c...
....b...
""")

SPRITES["arsenal_smoke"] = ({
    "a": ("b4b6bc", 50), "b": ("c0c2c8", 95), "c": ("cccfd4", 145),
    "d": ("dadce0", 190), "e": ("ebedf0", 220),
}, """
..abba..
.bcddcba
adeedccb
bdeeddcb
bceddcca
acddcdcb
.bccbcba
..aabba.
""")


def rgba(hexcode, alpha=255):
    return tuple(int(hexcode[i:i + 2], 16) for i in (0, 2, 4)) + (alpha,)


def paint(palette, grid, size=16):
    """Turn a character grid into an RGBA image, one character per pixel."""
    rows = grid.strip("\n").split("\n")
    if len(rows) != size or any(len(row) != size for row in rows):
        raise ValueError(f"grid must be {size}x{size}, got rows {[len(r) for r in rows]}")
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                colour = palette[ch]
                img.putpixel((x, y), rgba(*colour) if isinstance(colour, tuple) else rgba(colour))
    return img


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(round(p + (q - p) * t) for p, q in zip(a, b))


def pack_background():
    """Dark vignette with a cold glow top left and a warm glow top right."""
    cells = 32
    bayer = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)
    img = Image.new("RGB", (cells, cells))
    for y in range(cells):
        for x in range(cells):
            # ordered dither, so the glow steps look like pixel art
            nudge = (bayer[(y % 4) * 4 + x % 4] / 16 - 0.5) / 7

            def glow(cx, cy, radius):
                d = ((x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2) ** 0.5 / radius
                return max(0, round((1 - d + nudge) * 7)) / 7

            colour = mix((13, 11, 22), (50, 42, 74), glow(16, 16, 21))
            colour = mix(colour, (38, 110, 170), glow(6, 11, 12) * 0.75)
            colour = mix(colour, (190, 74, 22), glow(26, 11, 12) * 0.75)
            ring = ((x + 0.5 - 16) ** 2 + (y + 0.5 - 16) ** 2) ** 0.5
            if 12 <= ring < 13 or 10 <= ring < 10.7 and (x + y) % 3 == 0:
                colour = mix(colour, (150, 128, 190), 0.3)      # faint rune circle
            edge = min(x, y, cells - 1 - x, cells - 1 - y)
            if edge == 0:
                colour = (150, 118, 62) if x + y < cells else (96, 70, 34)
            img.putpixel((x, y), colour)
    return img.resize((256, 256), Image.NEAREST).convert("RGBA")


def pack_icon(icons, sprites):
    canvas = pack_background()

    def place(img, scale, x, y, rim=None):
        big = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
        if rim:  # drop shadow, then a thin coloured rim so dark outlines stay readable
            solid = Image.new("RGBA", big.size, (0, 0, 0, 0))
            shade = solid.copy()
            shade.paste((4, 3, 10, 150), mask=big.getchannel("A"))
            canvas.alpha_composite(shade, (x + 8, y + 8))
            solid.paste(rim + (255,), mask=big.getchannel("A"))
            for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
                canvas.alpha_composite(solid, (x + dx, y + dy))
        canvas.alpha_composite(big, (x, y))

    for name, scale, x, y in (
        ("arsenal_ember", 3, 188, 24), ("arsenal_ember", 2, 146, 36), ("arsenal_ember", 2, 220, 184),
        ("arsenal_spark", 3, 48, 20), ("arsenal_spark", 2, 88, 40), ("arsenal_spark", 2, 22, 160),
    ):
        place(sprites[name], scale, x, y)
    # crossed at the grips, so both heads stay clear of each other
    place(icons["inferno_staff"], 10, 87, 60, rim=(196, 104, 44))
    place(icons["storm_blade"].transpose(Image.FLIP_LEFT_RIGHT), 10, 9, 48, rim=(86, 150, 206))
    return canvas


def main():
    for folder in (ITEMS, PARTICLES, BP):
        folder.mkdir(parents=True, exist_ok=True)
    icons = {name: paint(*art) for name, art in ICONS.items()}
    sprites = {name: paint(*art, size=8) for name, art in SPRITES.items()}
    cover = pack_icon(icons, sprites)
    files = {ITEMS / f"{name}.png": img for name, img in icons.items()}
    files.update({PARTICLES / f"{name}.png": img for name, img in sprites.items()})
    files.update({RP / "pack_icon.png": cover, BP / "pack_icon.png": cover})
    for path, img in files.items():
        img.save(path)
        print(path.relative_to(ROOT))


if __name__ == "__main__":
    main()
