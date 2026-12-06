"""Episode 28 caption track (.ass), in the style of the user's reference video: two or three words at a time,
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
                                                             "ep28", "words.json")
LINES = {"sh01": "You're fucking done with Dale. Done.", "sh02": "Then he knocks on your door and says,",
         "sh03": "\"Meet my twin brother... Dave.\"", "sh04": "Dave looks exactly like Dale.",
         "sh05": "Except with a mustache.", "sh06": "Now there's two of these motherfuckers.",
         "sh07": "You lock the door,", "sh08": "slide down the wall", "sh09": "and cry your fucking eyes out.",
         "sh10": "That night,", "sh11": "you finally lie down in bed.", "sh12": "Then your window slowly opens.",
         "sh13": "Dale and Dave sneak in like thieves,", "sh14": "tiptoeing in black masks",
         "sh15": "and slide in on each side of you.", "sh16": "Spooning.", "sh17": "What the fuck?!",
         "sh18": "You call the police.", "sh19": "Sirens.", "sh20": "They dive out the window", "sh21": "and run.",
         "sh22": "But you know those bastards will be back.", "sh23": "You can't fucking take it anymore.",
         "sh24": "You grab a gun", "sh25": "and put it to your head.", "sh26": "Then two pairs of arms wrap around you.",
         "sh27": "Dale takes the gun.", "sh28": "Dave squeezes you tight.", "sh29": "\"Don't do it, buddy...\"",
         "sh30": "\"Who else are we gonna spoon?\""}
RED_IN = {"dale": {"sh01"}, "knocks": {"sh02"}, "dave": {"sh03"}, "exactly": {"sh04"}, "mustache": {"sh05"},
          "two": {"sh06"}, "lock": {"sh07"}, "cry": {"sh09"}, "night": {"sh10"}, "finally": {"sh11"},
          "window": {"sh12"}, "thieves": {"sh13"}, "masks": {"sh14"}, "side": {"sh15"}, "spooning": {"sh16"},
          "fuck": {"sh17"}, "police": {"sh18"}, "sirens": {"sh19"}, "dive": {"sh20"}, "run": {"sh21"},
          "back": {"sh22"}, "anymore": {"sh23"}, "gun": {"sh24", "sh27"}, "head": {"sh25"}, "arms": {"sh26"},
          "tight": {"sh28"}, "buddy": {"sh29"}, "spoon": {"sh30"}}
# (the punchline word of each line)
RED = set(RED_IN)
VO_SHOTS = [s for s in cuts.SHOT_NAMES if s != getattr(cuts, "CTA_SHOT", None)]   # (the user's voiceover's lines)
WORDS_CTA = os.path.join(os.path.dirname(WORDS), "words_cta.json")   # the CTA take's own word timings (audio.py)
WORD_FIX = {}     # (index: (start, end) hand-checked against the voiceover energy)
MAXC = 19          # characters per chunk (one line at this size)
ARTICLES = {"a", "an", "the"}
GLUE = {"to", "of", "in", "with", "at", "for", "on", "your", "my", "his", "its", "and", "but", "so", "is"}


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


def merge_hyphens(words):
    """Transcript words that the script writes as one hyphenated word ("one month old" -> "one-month-old")."""
    script = " ".join(LINES[sh] for sh in VO_SHOTS).split()
    out, i = [], 0
    for sw in script:
        k = sw.count("-") + 1
        if k > 1 and i + k <= len(words):
            out.append({"w": "-".join(w["w"] for w in words[i:i + k]), "s": words[i]["s"], "e": words[i + k - 1]["e"]})
        elif i < len(words):
            out.append(dict(words[i]))
        i += k
    return out


def tidy(words):
    """The transcript's words with the script's punctuation (they match one for one), and each line's first word
    moved to its real onset in the voiceover energy (whisper stretches a word across the pause before it)."""
    script = " ".join(LINES[sh] for sh in VO_SHOTS).split()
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
    for i, (a, b) in WORD_FIX.items():                 # (hand-checked against the voiceover energy)
        if i < len(words):
            words[i]["s"], words[i]["e"] = a, b
            if i > 0:
                words[i - 1]["e"] = min(words[i - 1]["e"], a)
    return words


def cta_words():
    """The CTA's words (promo version) with the script's spelling (the code as typed: THEODD), timed from the edited
    take's transcript (words_cta.json), which splits and spells some of them differently ("flashloop" ".ai",
    "theOD.", "runaway,"): both reduced to letters and matched (difflib), each script word starting at its first
    letter's matched time (interpolated between matches for the rest). A word after punctuation then starts at the
    voice's real onset after the pause (the edited take's energy, in/cta_edit.wav from audio.py: whisper put "with"
    0.46 s early). All offset to where audio.py puts the take."""
    import difflib
    sh = getattr(cuts, "CTA_SHOT", None)
    if not sh or not os.path.exists(WORDS_CTA):
        return []
    ws, script = json.load(open(WORDS_CTA)), LINES[sh].split()
    letters = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
    tl, tt = [], []
    for w in ws:
        s = letters(w["w"])
        for k, ch in enumerate(s):
            tl.append(ch); tt.append(w["s"] + (w["e"] - w["s"]) * k / max(1, len(s)))
    sl, owner = [], []
    for i, tok in enumerate(script):
        for ch in letters(tok):
            sl.append(ch); owner.append(i)
    at = [None] * len(sl)
    for a, b, k in difflib.SequenceMatcher(None, sl, tl, autojunk=False).get_matching_blocks():
        for j in range(k):
            at[a + j] = tt[b + j]
    known = [i for i, v in enumerate(at) if v is not None]
    for i, v in enumerate(at):
        if v is None:
            lo = max((k for k in known if k < i), default=None); hi = min((k for k in known if k > i), default=None)
            at[i] = at[hi] if lo is None else at[lo] if hi is None else at[lo] + (at[hi] - at[lo]) * (i - lo) / (hi - lo)
    st = [at[owner.index(i)] for i in range(len(script))]
    out = [{"w": tok, "s": st[i], "e": st[i + 1] if i + 1 < len(st) else ws[-1]["e"]} for i, tok in enumerate(script)]
    wav = os.path.join(os.path.dirname(WORDS), "in", "cta_edit.wav")
    if os.path.exists(wav):
        import wave
        import numpy as np
        with wave.open(wav) as f:
            sr = f.getframerate()
            x = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768.0
        hop = sr // 100
        db = 20 * np.log10(np.sqrt(np.mean(x[:len(x) // hop * hop].reshape(-1, hop) ** 2, axis=1)) + 1e-6)
        pauses, i = [], 0                          # (silent runs of 70 ms or more)
        while i < len(db):
            j = i
            while j < len(db) and db[j] < -45:
                j += 1
            if j - i >= 7:
                pauses.append((i / 100, j / 100))
            i = j + 1
        for p, w in zip(out, out[1:]):
            near = [q for q in pauses if abs(q[1] - w["s"]) <= 0.6]
            if re.search(r"[.,!?:]$", p["w"]) and near:
                q = min(near, key=lambda q: abs(q[1] - w["s"]))
                w["s"], p["e"] = q[1], min(p["e"], q[0])
    return [{"w": w["w"], "s": round(cuts.CTA_START + w["s"], 2), "e": round(cuts.CTA_START + w["e"], 2)} for w in out]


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
    for ph in phrases:                 # chunks of two or three words (four only if short), one line each (MAXC);
        n = len(ph)                    # cost: each chunk, its length squared (even lengths), ending on an article
        best = {0: (0, [])}            # or a preposition (a dangling "a" / "to"), four words
        for j in range(1, n + 1):
            cands = []
            for m in (1, 2, 3, 4):
                if j - m < 0 or (j - m) not in best:
                    continue
                txt = " ".join(w["w"] for w in ph[j - m:j]); L = len(txt)
                if (L > MAXC and m > 1) or (m == 4 and L > 18):
                    continue
                last = re.sub(r"[^a-z']", "", ph[j - 1]["w"].lower())
                pen = 300 if last in ARTICLES else 120 if last in GLUE else 0
                dur = (ph[j]["s"] if j < n else ph[j - 1]["e"] + 0.3) - ph[j - m]["s"]
                pen += 800 if dur < 0.35 else 0                    # (too quick to read)
                c, cut = best[j - m]
                cands.append((c + 500 + L * L + pen + (100 if m == 4 else 0), cut + [j]))
            best[j] = min(cands)
        i = 0
        for j in best[n][1]:
            out.append(ph[i:j]); i = j
    # (fast speech: a chunk on screen for under 0.35 s can't be read - it joins its neighbour, up to four words)
    k = 0
    while k < len(out):
        nxt = out[k + 1][0]["s"] if k + 1 < len(out) else cuts.TOTAL
        if nxt - out[k][0]["s"] < 0.35 and len(out) > 1:
            j = k + 1 if k + 1 < len(out) and len(out[k]) + len(out[k + 1]) <= 4 else k - 1
            if 0 <= j < len(out) and len(out[k]) + len(out[j]) <= 4 and \
                    len(" ".join(w["w"] for w in out[k] + out[j])) <= MAXC:
                lo, hi = min(j, k), max(j, k)
                out[lo:hi + 1] = [out[lo] + out[hi]]
                k = max(0, lo - 1)
                continue
        k += 1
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
    words = tidy(merge_hyphens(json.load(open(WORDS)))) if os.path.exists(WORDS) else provisional_words()
    words += cta_words()
    cs = chunks(words)
    lines = [HEAD]
    for k, c in enumerate(cs):
        a = c[0]["s"]
        b = cs[k + 1][0]["s"] if k + 1 < len(cs) else cuts.TOTAL
        b = min(b, c[-1]["e"] + 0.6) if k + 1 < len(cs) else cuts.TOTAL - 0.04   # (the last line holds)
        cta = getattr(cuts, "CTA_SHOT", None)
        if cta and k + 1 < len(cs) and shot_at(c[0]["s"]) != cta and shot_at(cs[k + 1][0]["s"]) == cta:
            b = dict(cuts.CUTS)[cta] - 0.04          # (the story's last line holds to the end tag, as without it)
        low = getattr(cuts, "CTA_CUES", {}).get("phone")   # (once the CTA's phone is up: at the bottom, under the
        y = 1742 if low is not None and a >= low - 0.05 else 1180   # code card, as in the sponsor's example)
        anim = r"{\pos(540,%d)\fscx90\fscy90\t(0,70,\fscx104\fscy104)\t(70,130,\fscx100\fscy100)}" % y
        lines.append(f"Dialogue: 0,{ts(a)},{ts(b)},C,,0,0,0,,{anim}{fmt(c)}\n")
    open(OUT, "w").write("".join(lines))
    print(len(cs), "chunks ->", OUT, "(provisional timing)" if not os.path.exists(WORDS) else "")
