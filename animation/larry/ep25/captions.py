"""Episode 25 caption track (.ass), in the style of the user's reference video: two or three words at a time,
sentence case, bold white with a dark outline and a soft shadow, a little lower than the middle of the frame; the
odd punchline word in red capitals.
With the real voiceover transcribed (words.json from scripts/tools/words.py) the chunks follow its word timings;
until then the script's lines are spread over the provisional cuts so a draft can be assembled.
Usage: python3 captions.py <out.ass> [words.json]"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cuts  # noqa: E402

OUT = sys.argv[1]
WORDS = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.environ.get("LARRY_WORK", os.path.expanduser("~/larry_work")),
                                                             "ep25", "words.json")
LINES = {"sh01": "Your girlfriend is missing,", "sh02": "and Dale can't stop smiling,", "sh03": "so you kick down his door.",
         "sh04": "He's on the couch, knitting a sweater with two neck holes.", "sh05": "You drop to your knees.",
         "sh06": "Please, Dale. Tell me where she is. I'll do anything.", "sh07": "Anything? asks Dale.",
         "sh08": "Except spooning.", "sh09": "Then I didn't do anything.", "sh10": "Suddenly, her phone rings...",
         "sh11": "inside his couch.", "sh12": "That's my phone, says Dale.", "sh13": "Her face is on the screen.",
         "sh14": "We look alike.", "sh15": "And he's wearing her high heels.", "sh16": "I'm a size six now.",
         "sh17": "Then you see it.", "sh18": "His notebook.", "sh19": "Page one: her schedule.",
         "sh20": "Page two: her address.", "sh21": "Page three: a drawing of you and Dale, spooning.",
         "sh22": "And the last page says...", "sh23": "Mission complete.", "sh24": "That's my grocery list, says Dale.",
         "sh25": "So... did Dale do it?", "sh26": "Comment yes or no. Part 2 is up to you."}
RED = {"missing", "smiling", "door", "neck", "holes", "knees", "anything", "spooning", "phone", "couch", "my", "face",
       "alike", "heels", "six", "notebook", "schedule", "address", "mission", "complete", "grocery", "list", "yes", "no"}
RED_IN = {"missing": {"sh01"}, "smiling": {"sh02"}, "door": {"sh03"}, "neck": {"sh04"}, "holes": {"sh04"},
          "knees": {"sh05"}, "anything": {"sh07"}, "spooning": {"sh08", "sh21"}, "phone": {"sh10"}, "couch": {"sh11"},
          "my": {"sh12"}, "face": {"sh13"}, "alike": {"sh14"}, "heels": {"sh15"}, "six": {"sh16"},
          "notebook": {"sh18"}, "schedule": {"sh19"}, "address": {"sh20"}, "mission": {"sh23"}, "complete": {"sh23"},
          "grocery": {"sh24"}, "list": {"sh24"}, "yes": {"sh26"}, "no": {"sh26"}}   # the punchline word of each line


def provisional_words():
    out = []
    for i, (sh, t0) in enumerate(cuts.CUTS[:-1]):
        t1 = cuts.CUTS[i + 1][1]
        ws = LINES[sh].split()
        a, b = t0 + 0.1, t1 - 0.25
        lens = [len(w) + 2 for w in ws]
        tot = sum(lens); t = a
        for w, L in zip(ws, lens):
            d = (b - a) * L / tot
            out.append({"w": w, "s": round(t, 2), "e": round(t + d, 2)})
            t += d
    return out


def tidy(words):
    """The transcript's words with the script's punctuation (they match one for one), and each line's first word
    moved to its real onset in the voiceover energy (whisper stretches a word across the pause before it)."""
    script = " ".join(LINES[sh] for sh in cuts.SHOT_NAMES).split()
    norm = lambda w: {"2": "two"}.get(re.sub(r"[^a-z0-9']", "", w.lower()), re.sub(r"[^a-z0-9']", "", w.lower()))
    if len(script) == len(words) and all(norm(a) == norm(b["w"]) for a, b in zip(script, words)):
        for a, b in zip(script, words):
            b["w"] = a
    pcm = os.path.join(os.path.dirname(WORDS), "vo16k.pcm")
    if not os.path.exists(pcm):
        return words
    import numpy as np
    x = np.fromfile(pcm, dtype=np.int16).astype(np.float32) / 32768.0
    hop = 160
    db = 20 * np.log10(np.sqrt(np.mean(x[:len(x) // hop * hop].reshape(-1, hop) ** 2, axis=1)) + 1e-6)
    for p, w in zip(words, words[1:]):
        if not re.search(r"[.,!?]$", p["w"]):
            continue
        i = max(0, int((p["e"] - 0.1) * 100)); stop = min(len(db) - 1, int((p["e"] + 1.2) * 100), int(w["e"] * 100))
        q = i
        while i < stop:                       # the first real pause (>= 0.1 s), skipping breath-length dips
            while i < stop and db[i] > -65:
                i += 1
            q = i
            while i < stop and db[i] < -50:
                i += 1
            if i - q >= 10:
                break
        if i < stop and i - q >= 10:
            p["e"] = min(p["e"], q / 100)
            w["s"] = max(w["s"], i / 100)
    return words


def shot_at(t):
    for i, (sh, t0) in enumerate(cuts.CUTS[:-1]):
        if t0 - 0.05 <= t < cuts.CUTS[i + 1][1]:
            return sh
    return cuts.CUTS[-2][0]


def chunks(words):
    """Phrases end at punctuation or a pause; each phrase is cut into balanced chunks of two or three words (a lone
    word only when the phrase is one word)."""
    phrases, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if re.search(r"[.,!?]$", w["w"]) or nxt is None or nxt["s"] - w["e"] > 0.3:
            phrases.append(cur); cur = []
    out = []
    for ph in phrases:
        k = -(-len(ph) // 3)
        base, extra = divmod(len(ph), k)
        i = 0
        for j in range(k):
            m = base + (1 if j < extra else 0)
            out.append(ph[i:i + m]); i += m
    return out


def fmt(chunk):
    parts = []
    for w in chunk:
        key = re.sub(r"[^a-z]", "", w["w"].lower())
        if key in RED and shot_at(w["s"]) in RED_IN.get(key, ()):
            parts.append(r"{\c&H2B2BF0&}" + w["w"].upper() + r"{\c&HFFFFFF&}")
        else:
            parts.append(w["w"])
    return " ".join(parts)


HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: C,Montserrat ExtraBold,88,&H00FFFFFF,&H00FFFFFF,&H00151515,&H90000000,0,0,0,0,100,100,0,0,1,5,4,5,70,70,0,1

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
    words = tidy(json.load(open(WORDS))) if os.path.exists(WORDS) else provisional_words()
    cs = chunks(words)
    lines = [HEAD]
    for k, c in enumerate(cs):
        a = c[0]["s"]
        b = cs[k + 1][0]["s"] if k + 1 < len(cs) else cuts.TOTAL
        b = min(b, c[-1]["e"] + 0.6)
        anim = r"{\pos(540,1180)\fscx90\fscy90\t(0,70,\fscx104\fscy104)\t(70,130,\fscx100\fscy100)}"
        lines.append(f"Dialogue: 0,{ts(a)},{ts(b)},C,,0,0,0,,{anim}{fmt(c)}\n")
    open(OUT, "w").write("".join(lines))
    print(len(cs), "chunks ->", OUT, "(provisional timing)" if not os.path.exists(WORDS) else "")
