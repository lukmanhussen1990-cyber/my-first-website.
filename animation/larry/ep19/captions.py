"""Episode 19 caption track (.ass): one word at a time in the middle of the frame, like the reference shorts.
Times are whisper word timings moved onto the episode timeline (voice from 1.0 s, +0.8 s after "car.").
Usage: python3 captions.py <out.ass>"""
import sys

OUT = sys.argv[1]
# (start, end, word)
C = [
    (1.08, 1.22, "If"),
    (1.22, 1.36, "your"),
    (1.36, 1.78, "mailbox"),
    (1.78, 2.12, "starts"),
    (2.12, 2.52, "barking"),
    (2.52, 2.76, "at"),
    (2.76, 3.48, "night"),
    (3.48, 3.58, "most"),
    (3.58, 3.84, "people"),
    (3.84, 4.02, "will"),
    (4.02, 4.24, "feed"),
    (4.24, 4.34, "it"),
    (4.34, 4.46, "a"),
    (4.46, 5.42, "sandwich"),
    (5.42, 5.64, "This"),
    (5.64, 5.98, "is"),
    (5.98, 6.10, "a"),
    (6.10, 7.04, "mistake"),
    (7.10, 7.84, "Instead"),
    (7.84, 8.08, "race"),
    (8.08, 8.28, "a"),
    (8.28, 8.58, "garbage"),
    (8.58, 8.92, "truck"),
    (8.92, 9.08, "to"),
    (9.08, 9.20, "the"),
    (9.20, 10.00, "moon"),
    (10.00, 10.10, "If"),
    (10.10, 10.22, "the"),
    (10.22, 10.56, "mailman"),
    (10.56, 10.72, "is"),
    (10.72, 10.96, "already"),
    (10.96, 11.60, "there"),
    (11.60, 11.88, "it's"),
    (11.88, 12.44, "Dale"),
    (12.44, 12.50, "and"),
    (12.50, 12.64, "he"),
    (12.64, 13.00, "mails"),
    (13.00, 13.38, "himself"),
    (13.38, 13.62, "to"),
    (13.62, 14.46, "you"),
    (14.48, 14.52, "Sign"),
    (14.52, 14.76, "for"),
    (14.76, 15.30, "him"),
    (15.30, 15.50, "You"),
    (15.50, 15.80, "are"),
    (15.80, 16.14, "now"),
    (16.14, 16.32, "the"),
    (16.32, 17.30, "mailbox"),
    (17.36, 17.48, "Your"),
    (17.48, 17.74, "first"),
    (17.74, 18.02, "task"),
    (18.02, 18.24, "as"),
    (18.24, 18.36, "the"),
    (18.36, 18.70, "mailbox"),
    (18.70, 19.02, "is"),
    (19.02, 19.16, "to"),
    (19.16, 19.44, "bark"),
    (19.44, 19.66, "at"),
    (19.66, 19.78, "your"),
    (19.78, 20.18, "neighbor's"),
    (20.18, 21.06, "car"),
    (21.81, 21.88, "And"),
    (21.88, 22.08, "just"),
    (22.08, 22.30, "like"),
    (22.30, 23.06, "that"),
    (23.06, 23.10, "Dale"),
    (23.10, 23.34, "is"),
    (23.34, 23.64, "delivering"),
    (23.64, 23.92, "your"),
    (23.92, 24.20, "pizza"),
    (24.20, 24.46, "in"),
    (24.46, 24.58, "a"),
    (24.58, 24.76, "wedding"),
    (24.76, 25.45, "dress")
]

HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Z,Montserrat Black,80,&H00FFFFFF,&H00FFFFFF,&H00101010,&H96000000,0,0,0,0,100,100,0,0,1,6,3,5,60,60,0,1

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
    for (a, b, _), (c, _, _) in zip(C, C[1:]):
        assert a < b <= c + 1e-6, (a, b, c)
    lines = [HEAD]
    for (a, b, text) in C:
        anim = r"{\pos(540,1190)\fscx85\fscy85\t(0,70,\fscx103\fscy103)\t(70,120,\fscx100\fscy100)}"
        lines.append(f"Dialogue: 0,{ts(a)},{ts(b)},Z,,0,0,0,,{anim}{text}\n")
    open(OUT, "w").write("".join(lines))
    print("captions:", len(C), "->", OUT)
