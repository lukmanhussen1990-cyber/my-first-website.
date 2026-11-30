"""Episode 20 audio: the user's voiceover over a "Jingle Bells" background (the user asked for it on this episode).
The tune is the public-domain James Lord Pierpont melody, synthesized here in numpy like episode 1's sound effects:
celesta-like bells on the melody, oom-pah bass and soft chord stabs, sleigh bells on the eighth notes, a short echo.
The chorus plays once, then its second half again so it ends on the home chord with the last line; the music ducks
under the voice. Usage: python3 -I audio.py <vo.mp3> <out.wav>   then normalize.sh to -14 LUFS."""
import os, subprocess, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cuts import TOTAL
SR = 48000
VO, OUT = sys.argv[1], sys.argv[2]
BEAT = 0.5054                     # ~119 bpm: the final chord lands at ~46.5 s and rings out under the last line
rng = np.random.default_rng(20)

A = [(64, 1), (64, 1), (64, 2)]
B = [(64, 1), (67, 1), (60, 1.5), (62, 0.5)]
F1 = [(65, 1), (65, 1), (65, 1.5), (65, 0.5)]
F2 = [(65, 1), (64, 1), (64, 1), (64, 0.5), (64, 0.5)]
MEL_A = A + A + B + [(64, 4)] + F1 + F2 + [(64, 1), (62, 1), (62, 1), (64, 1)] + [(62, 2), (67, 2)]
MEL_B = A + A + B + [(64, 4)] + F1 + F2 + [(67, 1), (67, 1), (65, 1), (62, 1)] + [(60, 4)]
MELODY = MEL_A + MEL_B + MEL_B                 # chorus, then its second half again (ends on C)
CH_A = ["C", "C", "C", "C", "F", "C", "D", "G"]
CH_B = ["C", "C", "C", "C", "F", "C", "G", "C"]
CHORDS = CH_A + CH_B + CH_B                    # one chord per bar
TONES = {"C": (48, 52, 55), "F": (53, 57, 60), "D": (50, 54, 57, 60), "G": (55, 59, 62)}
ROOT = {"C": 36, "F": 41, "D": 38, "G": 43}
FIFTH = {"C": 43, "F": 48, "D": 45, "G": 50}


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def tone(f, length, partials, attack=0.004):
    t = np.arange(int(length * SR)) / SR
    y = np.zeros_like(t)
    for mult, amp, tau in partials:
        y += amp * np.sin(2 * np.pi * f * mult * t) * np.exp(-t / tau)
    env = np.minimum(1.0, t / attack)
    return (y * env).astype(np.float32)


def add(buf, clip, t, gain):
    i = int(round(t * SR))
    j = min(len(buf), i + len(clip))
    if j > i:
        buf[i:j] += clip[:j - i] * gain


N = int(round(TOTAL * SR))
bells, bass, stabs, sleigh = (np.zeros(N, np.float32) for _ in range(4))
BELL = [(1.0, 1.0, 0.9), (2.0, 0.42, 0.5), (3.0, 0.2, 0.3), (4.17, 0.1, 0.16)]
t = 0.0
for m, beats in MELODY:
    add(bells, tone(hz(m + 12), 1.8, BELL), t, 0.2)
    t += beats * BEAT
for bar, ch in enumerate(CHORDS):
    t0 = bar * 4 * BEAT
    add(bass, tone(hz(ROOT[ch]), 0.9, [(1.0, 1.0, 0.45), (2.0, 0.3, 0.25)]), t0, 0.3)
    add(bass, tone(hz(FIFTH[ch]), 0.9, [(1.0, 1.0, 0.45), (2.0, 0.3, 0.25)]), t0 + 2 * BEAT, 0.26)
    for b in (1, 3):
        for m in TONES[ch]:
            add(stabs, tone(hz(m + 12), 0.6, [(1.0, 1.0, 0.3), (2.0, 0.25, 0.15)], attack=0.01), t0 + b * BEAT, 0.05)
jingles = []
for k in range(4):                                # metallic jingle: a few high inharmonic partials plus a hiss
    tt = np.arange(int(0.18 * SR)) / SR
    y = sum(np.sin(2 * np.pi * f * tt + rng.uniform(0, 6.28)) for f in rng.uniform(4800, 9500, 7))
    y = (y / 7 + 0.35 * rng.standard_normal(len(tt))) * np.exp(-tt / 0.045)
    jingles.append(y.astype(np.float32))
for e in range(int(TOTAL / (BEAT / 2))):
    acc = 1.0 if e % 4 in (2, 3) else 0.6        # accents on beats 2 and 4
    add(sleigh, jingles[e % 4], e * BEAT / 2 + rng.uniform(0, 0.008), 0.05 * acc)
music = bells + bass + stabs + sleigh
echo = np.zeros_like(music)
for d, g in ((0.17, 0.28), (0.34, 0.12)):
    k = int(d * SR)
    echo[k:] += music[:-k] * g
music = music + echo
end = int(round(min(TOTAL, 48.6) * SR))           # fade out the tail
music[end - int(0.6 * SR):end] *= np.linspace(1, 0, int(0.6 * SR))
music[end:] = 0.0

raw = subprocess.run(["ffmpeg", "-v", "error", "-i", VO, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                     capture_output=True, check=True).stdout
vo = np.frombuffer(raw, dtype=np.float32)
voice = np.zeros(N, np.float32)
voice[:min(N, len(vo))] = vo[:N]
win = int(0.03 * SR)                              # duck the music under the voice (fast down, slow up)
env = np.sqrt(np.convolve(voice ** 2, np.ones(win) / win, mode="same"))
active = (env > 0.01).astype(np.float32)
duck = np.empty(N, np.float32); g = 1.0
a_dn, a_up = 1 - np.exp(-1 / (0.04 * SR)), 1 - np.exp(-1 / (0.35 * SR))
for i in range(N):
    target = 0.42 if active[i] else 1.0
    g += (target - g) * (a_dn if target < g else a_up)
    duck[i] = g
rms_v = np.sqrt(np.mean(voice[np.abs(voice) > 0.005] ** 2))
rms_m = np.sqrt(np.mean(music[np.abs(music) > 1e-4] ** 2))
music *= (0.5 * rms_v / rms_m) * duck            # music ~6 dB under the voice before ducking, ~13 dB while talking
mix = voice + music
pcm = (np.clip(np.stack([mix, mix], axis=1), -1, 1) * 32767).astype(np.int16)
with wave.open(OUT, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("wrote", OUT, N / SR, "s; melody ends at", round(sum(b for _, b in MELODY) * BEAT, 2), "s")
