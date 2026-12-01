"""Align the exact script to the speech-recognition word times -> timeline.json for captions and scene cues.

usage: python3 tools/align.py audio/script.txt audio/asr.json audio/voiceover.mp3 timeline.json

The recogniser sometimes mishears words ("hexagons" -> "water") or writes numbers differently ("8" vs "eight"),
so captions always use the script's words; only the timing comes from the recogniser. Word starts that land
inside a detected pause are snapped to the end of that pause (recognisers tend to start words early).
"""
import sys, json, re, subprocess, difflib

script_path, asr_path, audio_path, out_path = sys.argv[1:5]

def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())

# ---- script tokens
tokens = []
for line in open(script_path, encoding="utf-8").read().splitlines():
    parts = line.replace("…", " … ").split()
    for i, p in enumerate(parts):
        if p == "…":
            if tokens:
                tokens[-1]["brk"] = True
            continue
        disp = re.sub(r"^[^\w]+|[^\w]+$", "", p.lower())
        tokens.append({"t": disp, "n": norm(p), "brk": bool(re.search(r"[.,?!;:]$", p)) or i == len(parts) - 1})

asr = [w for w in json.load(open(asr_path)) if norm(w["w"])]
s_norm = [t["n"] for t in tokens]
a_norm = [norm(w["w"]) for w in asr]

times = [None] * len(tokens)
for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, s_norm, a_norm, autojunk=False).get_opcodes():
    if op == "equal":
        for k in range(i2 - i1):
            times[i1 + k] = [asr[j1 + k]["s"], asr[j1 + k]["e"]]
    elif op == "replace":
        a, b = asr[j1]["s"], asr[j2 - 1]["e"]
        lens = [max(1, len(tokens[i]["n"])) for i in range(i1, i2)]
        tot, acc = sum(lens), a
        for k, i in enumerate(range(i1, i2)):
            d = (b - a) * lens[k] / tot
            times[i] = [acc, acc + d]
            acc += d

# fill script words the recogniser skipped by interpolating between neighbours
i = 0
while i < len(times):
    if times[i] is None:
        j = i
        while j < len(times) and times[j] is None:
            j += 1
        a = times[i - 1][1] if i > 0 else 0.0
        b = times[j][0] if j < len(times) else a + 0.4 * (j - i)
        step = (b - a) / (j - i)
        for k in range(i, j):
            times[k] = [a + step * (k - i), a + step * (k - i + 1)]
        i = j
    else:
        i += 1

# snap to pauses
log = subprocess.run(["ffmpeg", "-v", "info", "-i", audio_path, "-af", "silencedetect=noise=-40dB:d=0.1", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
starts = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", log)]
ends = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", log)]
silences = list(zip(starts, ends))
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio_path],
                           capture_output=True, text=True).stdout)
for t in times:
    for a, b in silences:
        if a <= t[0] < b:
            t[0] = min(b, t[1] - 0.05) if t[1] > b else b
        if a < t[1] <= b:
            t[1] = max(a, t[0] + 0.05)
prev = 0.0
for t in times:
    t[0] = max(t[0], prev)
    t[1] = max(t[1], t[0] + 0.05)
    prev = t[0]

out = {"duration": round(dur, 3),
       "words": [{"t": tok["t"], "n": tok["n"], "brk": tok["brk"], "s": round(tm[0], 3), "e": round(tm[1], 3)}
                 for tok, tm in zip(tokens, times)]}
json.dump(out, open(out_path, "w"), indent=0)
print(f"{len(tokens)} words, duration {dur:.2f}s")
