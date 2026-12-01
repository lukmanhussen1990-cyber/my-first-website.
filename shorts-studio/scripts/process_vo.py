"""Tighten pauses + speed up a narration take, keeping word timings in sync.

Usage: python3 process_vo.py take.mp3 take.align.json out_dir [target_seconds]
Writes out_dir/vo.wav and out_dir/words.json (final word timings).
"""
import json, subprocess, sys, os
import numpy as np

src, align_path, out_dir = sys.argv[1:4]
target = float(sys.argv[4]) if len(sys.argv) > 4 else 48.0
PAUSE = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0   # scale for kept pauses (0.4 = very tight, like the reference)
BEATS = json.loads(sys.argv[6]) if len(sys.argv) > 6 else {}  # {"phrase": seconds} longer comedic pauses
SR = 48000
os.makedirs(out_dir, exist_ok=True)

raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                     capture_output=True, check=True).stdout
x = np.frombuffer(raw, dtype=np.float32).copy()
words = json.load(open(align_path))["words"]

def pause_after(text):
    """Pause length (pre-tempo seconds) to keep after a word, by its punctuation."""
    if text.endswith((".", "!", "?")):
        return 0.09 * PAUSE
    if text.endswith(","):
        return 0.06 * PAUSE
    return 0.05 * PAUSE

# Comedic beats: keep a slightly longer pause before these phrases (index of first word).
def find(phrase):
    p = phrase.lower().split()
    for i in range(len(words) - len(p) + 1):
        if [w["text"].lower().strip(".,!?") for w in words[i:i + len(p)]] == p:
            return i
    raise SystemExit("phrase not found: " + phrase)
beats = {find(k): v for k, v in BEATS.items()}

def rms(a, b):
    seg = x[int(a * SR):int(b * SR)]
    return float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0

peak = float(np.max(np.abs(x)))
quiet = peak * 10 ** (-32 / 20)   # anything louder than -32 dB re: peak is speech/breath we keep

# Build list of keep-segments in original time.
cuts = []  # (cut_start, cut_end) regions removed
for i in range(len(words) - 1):
    a, b = words[i]["end"], words[i + 1]["start"]
    keep = beats.get(i + 1, pause_after(words[i]["text"]))
    keep = max(keep, 0.035)
    if b - a <= keep + 0.02:
        continue
    ca, cb = a + keep / 2, b - keep / 2
    if rms(ca, cb) > quiet:      # alignment gap isn't actually quiet: leave it alone
        continue
    cuts.append((ca, cb))

# Stitch with short crossfades.
XF = int(0.008 * SR)
pieces, t_prev = [], 0.0
for ca, cb in cuts:
    pieces.append(x[int(t_prev * SR):int(ca * SR)])
    t_prev = cb
pieces.append(x[int(t_prev * SR):])
out = pieces[0]
for p in pieces[1:]:
    fade = np.linspace(0, 1, XF, dtype=np.float32)
    head, tail = out[:-XF], out[-XF:] * (1 - fade) + p[:XF] * fade
    out = np.concatenate([head, tail, p[XF:]])
tight_dur = len(out) / SR

def remap(t):
    """original time -> tightened time"""
    removed = 0.0
    for ca, cb in cuts:
        if t >= cb:
            removed += (cb - ca) - XF / SR
        elif t > ca:
            removed += (t - ca)
    return t - removed

tempo = tight_dur / target
tmp = os.path.join(out_dir, "_tight.f32")
out.astype(np.float32).tofile(tmp)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", tmp,
                "-af", f"rubberband=tempo={tempo:.5f}:transients=mixed,highpass=f=70,"
                       "acompressor=threshold=-20dB:ratio=3:attack=4:release=90:makeup=2,"
                       "loudnorm=I=-15:TP=-1.5:LRA=6",
                "-ar", str(SR), "-ac", "1", os.path.join(out_dir, "vo.wav")], check=True)
os.remove(tmp)

final = [{"text": w["text"], "start": round(remap(w["start"]) / tempo, 3),
          "end": round(remap(w["end"]) / tempo, 3)} for w in words]
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                            os.path.join(out_dir, "vo.wav")], capture_output=True, text=True).stdout)
json.dump({"duration": round(dur, 3), "tempo": round(tempo, 4), "words": final},
          open(os.path.join(out_dir, "words.json"), "w"), indent=1)
print(f"cuts={len(cuts)} tightened {len(x)/SR:.2f}s -> {tight_dur:.2f}s, tempo x{tempo:.3f} -> {dur:.2f}s")
