""""Smooch" audio: the user's voiceover (Mark) and the user's kiss clip (Jessica), as the user asked: "use one of them
as the kissing effect". The kiss clip has three parts: A = a short "mm" kiss (0.12-0.55 s), B = wet kissing noise
(0.55-1.42 s), C = a big voiced "mwah" with its smack (1.78-2.45 s). The smooches go under the voiceover (quiet) while
the couple makes out, and loud only in the voiceover's own pauses, right after the line they answer ("smooch." /
"hand," / "loud," / "wet," / "sunrise."), never on top of a word. Each use is resampled a little (+-4 %) so no two
kisses sound the same. No music (the user's standing preference).
Usage: python3 -I audio.py <vo> <kiss> <out.wav>   then normalize.sh to -14 LUFS."""
import os, subprocess, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cuts import TOTAL
SR = 48000
VO, KISS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
PARTS = {"A": (0.12, 0.55), "B": (0.55, 1.42), "B1": (0.55, 1.05), "C": (1.78, 2.45)}
#        part, at (s on the voiceover timeline), gain (dB), rate (pitch/speed)
CUES = [("B", 1.42, -1.0, 1.00),    # sh02 "...behind you at the movies," - making out right behind you (under)
        ("C", 2.52, 4.5, 1.02),     #      in the pause after "movies,"
        ("B", 3.05, -4.0, 0.97),    # sh03 under "you could turn around"
        ("A", 5.24, 3.0, 1.03),     # sh04 in the pause after "seats."
        ("B", 8.30, -3.0, 1.03),    # sh07 under "so you sit there and take it,"
        ("A", 10.14, 3.0, 0.98),    #      the pause after "take it,"
        ("B", 10.55, -1.0, 0.98),   # sh08 under "every single" - building
        ("C", 12.42, 8.5, 1.00),    # sh09 right after "smooch." - the big one
        ("B", 24.70, -3.0, 1.01),   # sh17 you start kissing the back of your hand (under)
        ("A", 26.12, 5.0, 1.04),    #      the pause after "hand,"
        ("C", 26.93, 8.0, 0.97),    # sh18 after "loud," - loud
        ("B1", 27.84, 6.0, 1.02),   #      after "wet," - wet
        ("C", 29.64, 8.5, 1.03)]    # sh19 after "sunrise." - the last one


def pcm(path):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype=np.float32)


vo, kiss = pcm(VO), pcm(KISS)
N = int(round(TOTAL * SR))
mix = np.zeros(N, np.float32)
mix[:min(N, len(vo))] += vo[:N]
for part, at, db, rate in CUES:
    a, b = PARTS[part]
    seg = kiss[int(a * SR):int(b * SR)].astype(np.float64)
    if rate != 1.0:                                     # resample: a touch higher/faster or lower/slower
        x = np.arange(0, len(seg) - 1, rate)
        seg = np.interp(x, np.arange(len(seg)), seg)
    f = min(len(seg) // 4, int(0.012 * SR))               # 12 ms fades: no clicks at the cut points
    seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
    i0 = int(round(at * SR))
    j = min(N, i0 + len(seg))
    mix[i0:j] += (seg[:j - i0] * 10 ** (db / 20)).astype(np.float32)
    print(f"{part:>2} at {at:5.2f}-{at + len(seg) / SR:5.2f} s  {db:+.1f} dB")
pcm16 = (np.clip(np.stack([mix, mix], axis=1), -1, 1) * 32767).astype(np.int16)
with wave.open(OUT, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm16.tobytes())
print("wrote", OUT, f"{N / SR:.2f} s, peak {np.abs(mix).max():.2f}")
