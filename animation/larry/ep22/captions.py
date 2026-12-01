"""Episode 22 caption track (.ass). Times are whisper word timings refined against the voiceover energy.
Usage: python3 captions.py <out.ass>"""
import sys

OUT = sys.argv[1]
# (start, end, text, style): W white, Y yellow interjection, R red reveal/emphasis, L huge final line
C = [
    (0.00, 3.00, "All you want is to ride your F***ING BIKE.", "W"),
    (3.00, 4.85, "But every time you open the garage,", "W"),
    (4.85, 6.00, "DALE'S on it,", "R"),
    (6.00, 7.08, "ringing your BELL,", "Y"),
    (7.08, 8.40, "wearing your HELMET.", "Y"),
    (8.40, 9.68, "So you LOCK it.", "W"),
    (9.68, 11.20, "Dale picks the lock...", "W"),
    (11.20, 12.65, "with his TEETH.", "R"),
    (12.65, 14.12, "You chain it to a TREE.", "W"),
    (14.12, 16.00, "Dale rides off WITH THE TREE.", "R"),
    (16.00, 17.64, "You hide it in the ATTIC.", "W"),
    (17.64, 19.37, "Dale rides it DOWN THE STAIRS,", "R"),
    (19.37, 20.39, "through the KITCHEN,", "Y"),
    (20.39, 22.02, "right through your BREAKFAST.", "R"),
    (22.02, 23.20, "So you SELL it.", "W"),
    (23.20, 25.28, "The buyer pulls off his mask...", "W"),
    (25.28, 26.55, "It's DALE.", "R"),
    (26.55, 27.30, "FINE.", "Y"),
    (27.30, 29.05, "You buy a BRAND NEW bike.", "W"),
    (29.05, 31.96, "DALE'S already on it. Still in the SHOP.", "R"),
    (31.96, 34.00, "So you give up and WALK.", "W"),
    (34.00, 37.55, "Dale rides past you, ringing the bell, WAVING.", "R"),
    (37.55, 40.95, "Finally, at 3 AM, you sneak into the garage.", "W"),
    (40.95, 42.36, "The bike is YOURS.", "Y"),
    (42.36, 43.60, "NOBODY'S on it.", "Y"),
    (43.60, 44.90, "You start pedaling.", "W"),
    (44.90, 46.25, "It feels... HEAVY.", "R"),
    (46.25, 47.37, "You look back.", "W"),
    (47.37, 49.60, "DALE welded on a SECOND SEAT.", "R"),
    (49.60, 51.43, "And LARRY'S in the BASKET.", "R"),
    (51.43, 53.30, "Enjoy the ride, BUDDY!", "L"),
]

HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: W,Montserrat Black,86,&H00FFFFFF,&H00FFFFFF,&H00101010,&H8C000000,0,0,0,0,100,100,0,0,1,6,5,5,60,60,0,1
Style: Y,Montserrat Black,112,&H0021D6FF,&H0021D6FF,&H00000000,&H8C000000,0,0,0,0,100,100,0,0,1,8,6,5,60,60,0,1
Style: R,Montserrat Black,112,&H002D2DFF,&H002D2DFF,&H00FFFFFF,&H8C000000,0,0,0,0,100,100,0,0,1,7,6,5,60,60,0,1
Style: L,Montserrat Black,118,&H002D2DFF,&H002D2DFF,&H00FFFFFF,&HA0000000,0,0,0,0,100,100,0,0,1,9,8,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ts(t):
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


if __name__ == "__main__":
    for (a, b, _, _), (c, _, _, _) in zip(C, C[1:]):
        assert a < b <= c + 1e-6, (a, b, c)
    lines = [HEAD]
    for (a, b, text, st) in C:
        if st == "W":
            anim = r"{\pos(540,1150)\fscx78\fscy78\t(0,80,\fscx104\fscy104)\t(80,140,\fscx100\fscy100)}"
        elif st == "L":
            anim = r"{\pos(540,1130)\fscx40\fscy40\t(0,120,\fscx115\fscy115)\t(120,220,\fscx100\fscy100)}"
        else:
            anim = r"{\pos(540,1140)\fscx55\fscy55\t(0,100,\fscx112\fscy112)\t(100,180,\fscx100\fscy100)}"
        lines.append(f"Dialogue: 0,{ts(a)},{ts(b)},{st},,0,0,0,,{anim}{text}\n")
    open(OUT, "w").write("".join(lines))
    print("captions:", len(C), "->", OUT)
