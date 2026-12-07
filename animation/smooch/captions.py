""""Smooch" caption track (.ass), in the style of the user's reference video: ONE word at a time, exactly as spoken
(with its comma or full stop) - white bold sans with a heavy black outline, centred 77 % of the way down the frame.
Each word appears on its first syllable (whisper's word timings, words.json from scripts/tools/words.py) with a tiny
pop, and stays until the next word starts, or 0.45 s past its own end over a pause.
Usage: python3 captions.py <out.ass> [words.json]"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cuts  # noqa: E402

OUT = sys.argv[1]
WORDS = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.environ.get("LARRY_WORK", os.path.expanduser("~/larry_work")),
                                                             "smooch", "words.json")
HOLD = 0.45            # a word stays at most this long past its end (pauses go blank, like the reference)
LEAD = 0.03            # shown a hair before the syllable lands
Y = 1490               # 77.6 % of 1920 (measured on the reference frames)
FIX = {"15": "15"}     # (written as spoken)

HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: W,Montserrat ExtraBold,86,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,7,3,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ts(t):
    t = max(0.0, t)
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


words = json.load(open(WORDS))
lines = []
for i, w in enumerate(words):
    a = w["s"] - LEAD
    nxt = words[i + 1]["s"] - LEAD if i + 1 < len(words) else cuts.TOTAL
    b = min(nxt, w["e"] + HOLD, cuts.TOTAL)
    txt = FIX.get(w["w"], w["w"])
    anim = r"{\pos(540,%d)\fscx88\fscy88\t(0,60,\fscx104\fscy104)\t(60,120,\fscx100\fscy100)}" % Y
    lines.append(f"Dialogue: 0,{ts(a)},{ts(b)},W,,0,0,0,,{anim}{txt}")
open(OUT, "w").write(HEAD + "\n".join(lines) + "\n")
print("wrote", OUT, len(lines), "words")
