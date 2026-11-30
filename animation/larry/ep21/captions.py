"""Episode 21 caption track (.ass). Times are whisper word timings refined against the voiceover energy.
Usage: python3 captions.py <out.ass>"""
import sys

OUT = sys.argv[1]
# (start, end, text, style): W white, Y yellow interjection, R red reveal/emphasis, L huge final line
C = [
    (0.00, 3.40, "You're F***ING sick of LARRY and DALE.", "R"),
    (3.40, 5.90, "So you marry SEMI GENIUS.", "Y"),
    (5.90, 8.45, "100K FOLLOWERS.", "Y"),
    (8.45, 11.65, "Thinks he's the SMARTEST man alive...", "W"),
    (11.65, 14.05, "IQ of a WET BRICK.", "R"),
    (14.05, 15.30, "You book a church", "W"),
    (15.30, 18.85, "and hire a MASSIVE bodyguard.", "W"),
    (18.85, 19.95, "GENIUS!", "Y"),
    (19.95, 21.95, "Semi Genius nods...", "W"),
    (21.95, 24.35, "\"This plan is F***-PROOF.\"", "Y"),
    (24.35, 27.35, "\"EXCEPT... I forgot the rings.\"", "Y"),
    (27.35, 31.40, "Larry offers your bodyguard a DENTAL PLAN", "W"),
    (31.40, 33.80, "and now he's dragging YOU down the aisle.", "R"),
    (33.80, 36.40, "You dive out the WINDOW", "W"),
    (36.40, 38.25, "and floor it.", "W"),
    (38.25, 39.25, "GENIUS!", "Y"),
    (39.25, 41.85, "EXCEPT Dale wrote your car's firmware.", "R"),
    (41.85, 45.75, "It drives your A** straight back to the church.", "W"),
    (45.75, 49.75, "So you pay the BUTCHER to smuggle you out.", "W"),
    (49.75, 50.75, "GENIUS!", "Y"),
    (50.75, 52.95, "EXCEPT Larry does the butcher's TAXES.", "R"),
    (52.95, 55.00, "He dumps you at your MOM'S house,", "W"),
    (55.00, 57.00, "where DALE is waiting.", "R"),
    (57.00, 60.30, "So you sprint into a GRAVEYARD at midnight", "W"),
    (60.30, 63.30, "and drag an old minister behind a headstone.", "W"),
    (63.30, 64.90, "GENIUS!", "Y"),
    (64.90, 66.25, "Semi Genius smirks...", "W"),
    (66.25, 69.30, "\"Pure F***ING intellect.\"", "Y"),
    (69.30, 71.95, "\"EXCEPT... why are we in a graveyard?\"", "Y"),
    (71.95, 73.40, "You don't even answer.", "W"),
    (73.40, 75.35, "\"I DO!\"", "L"),
    (75.35, 77.25, "You're finally FREE!", "Y"),
    (77.25, 79.30, "Until the old man squints at the license...", "W"),
    (79.30, 82.12, "\"Weird name for an influencer.\"", "W"),
    (82.12, 83.82, "You rip the paper out of his hands.", "W"),
    (83.82, 85.62, "Dale hacked the county clerk", "R"),
    (85.62, 88.45, "and swapped the name with LARRY'S.", "R"),
    (88.45, 90.75, "\"F*** THIS, I'm OUT!\"", "Y"),
    (90.75, 94.45, "\"EXCEPT... I'm posting this!\"", "Y"),
    (94.45, 98.78, "LARRY steps out in a WEDDING DRESS,", "R"),
    (98.78, 101.22, "while Dale cries with a camcorder.", "W"),
    (101.22, 102.87, "Congratulations, DUMBA**!", "L"),
    (102.87, 105.35, "You married a 54-year-old ACCOUNTANT,", "W"),
    (105.35, 108.05, "and DALE is still your STEPDAD.", "R"),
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
