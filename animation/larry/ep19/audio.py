"""Episode 19 audio: the user's voiceover plus the user's barking sound effect (the user asked for it on this
episode): a bark opens the video, the voice starts at 1.0 s, and a bark break goes in after "...your neighbor's car."
Usage: python3 -I audio.py <vo.mp3> <bark.mp3> <out.wav>   then normalize.sh to -14 LUFS."""
import os, subprocess, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cuts import TOTAL
SR = 48000
VO, BARK, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
VO_START = 1.0            # the voice starts after the opening bark
SPLIT, GAP = 19.7, 0.8    # source time of the pause after "car."; extra seconds inserted there for the barks
BARKS = [(0.0, 0.20, 1.15), (20.45, 1.85, 2.90)]     # (timeline start, source in, source out)
BARK_GAIN = 0.5           # the bark file is ~8 dB hotter than the voice; this sits it ~2 dB above it


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def place(mix, clip, t):
    i = int(round(t * SR))
    j = min(len(mix), i + len(clip))
    if j > i:
        mix[i:j] += clip[:j - i]


vo, bark = load(VO), load(BARK)
N = int(round(TOTAL * SR))
mix = np.zeros(N, np.float32)
k = int(SPLIT * SR)
place(mix, vo[:k], VO_START)
place(mix, vo[k:], VO_START + SPLIT + GAP)
fade = int(0.01 * SR)
for t, a, b in BARKS:
    c = bark[int(a * SR):int(b * SR)] * BARK_GAIN
    c[:fade] *= np.linspace(0, 1, fade); c[-fade:] *= np.linspace(1, 0, fade)
    place(mix, c, t)
pcm = (np.clip(np.stack([mix, mix], axis=1), -1, 1) * 32767).astype(np.int16)
with wave.open(OUT, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("wrote", OUT, N / SR, "s")
