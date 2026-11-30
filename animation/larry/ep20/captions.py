"""Episode 20 caption track (.ass). Times are whisper word timings refined against the voiceover energy.
Usage: python3 captions.py <out.ass>"""
import sys

OUT = sys.argv[1]
# (start, end, text, style): W white, Y yellow interjection, R red reveal/emphasis, L huge final line
C = [
    (0.00, 1.20, "You are DALE.", "R"),
    (1.20, 2.65, "It's CHRISTMAS.", "Y"),
    (2.65, 3.85, "Snow is falling...", "W"),
    (3.85, 5.75, "And all you want for Christmas", "W"),
    (5.75, 7.40, "is to spend time with your BABY.", "W"),
    (7.40, 9.05, "But your baby HATES you.", "R"),
    (9.05, 10.50, "He won't open the door.", "W"),
    (10.50, 12.25, "He won't answer your calls.", "W"),
    (12.25, 14.15, "He even changed his NAME.", "R"),
    (14.15, 16.65, "So you write a letter to SANTA.", "W"),
    (16.65, 17.62, "\"Dear Santa,\"", "Y"),
    (17.62, 19.60, "\"I've been a very good boy.\"", "W"),
    (19.60, 21.95, "\"All I want for Christmas is my BABY.\"", "W"),
    (21.95, 23.80, "\"Love, DALE.\"", "Y"),
    (23.80, 25.50, "Santa reads your letter.", "W"),
    (25.50, 26.70, "Santa CRIES.", "R"),
    (26.70, 29.85, "He has never read anything so BEAUTIFUL.", "W"),
    (29.85, 31.90, "So Santa jumps in his sleigh,", "W"),
    (31.90, 33.85, "flies to your baby's house,", "W"),
    (33.85, 35.40, "slides down the chimney,", "W"),
    (35.40, 37.75, "and STUFFS your baby in his sack.", "R"),
    (37.75, 40.65, "Christmas morning: a big present under your tree,", "W"),
    (40.65, 42.30, "with a big RED BOW.", "Y"),
    (42.30, 43.30, "You open it.", "W"),
    (43.30, 44.50, "It's your BABY.", "R"),
    (44.50, 45.55, "SCREAMING!", "L"),
    (45.55, 46.90, "Thank you, Santa.", "W"),
    (46.90, 48.90, "BEST CHRISTMAS EVER!", "L"),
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
