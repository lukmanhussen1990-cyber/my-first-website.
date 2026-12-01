"""Synthesise the music bed + sound effects for the bee video (no samples, no paid APIs).

usage: python3 tools/audio.py out/audio_events.json out/music_sfx.wav
events: {"duration", "pops": [t], "ticks": [t], "buzz": [[t0, t1, level]], "flashes": [t], "winter": t, "end": t}
"""
import sys, json, wave
import numpy as np

SR = 48000
ev = json.load(open(sys.argv[1]))
DUR = float(ev["duration"]) + 0.5
N = int(DUR * SR)
music = np.zeros((N, 2))
sfx = np.zeros(N)
rng = np.random.default_rng(7)

def add_mono(buf, t0, sig, gain=1.0):
    i = int(t0 * SR)
    if i >= len(buf) or i + len(sig) <= 0:
        return
    s0 = max(0, -i); i = max(0, i)
    n = min(len(sig) - s0, len(buf) - i)
    buf[i:i + n] += sig[s0:s0 + n] * gain

def add_st(t0, sig, gain, pan=0.0):
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    add_mono(music[:, 0], t0, sig, gain * l * 1.41)
    add_mono(music[:, 1], t0, sig, gain * r * 1.41)

def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)

def marimba(f, dur=0.9):
    t = np.arange(int(dur * SR)) / SR
    env = np.minimum(1, t / 0.002)
    return env * (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.42)
                  + 0.2 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.05)
                  + 0.06 * np.sin(2 * np.pi * 9.2 * f * t) * np.exp(-t / 0.015))

def bass(f, dur=1.2):
    t = np.arange(int(dur * SR)) / SR
    env = np.minimum(1, t / 0.01) * np.exp(-t / 0.55)
    return env * (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t))

def pad(freqs, dur):
    t = np.arange(int(dur * SR)) / SR
    env = np.minimum(1, t / 0.5) * np.minimum(1, (dur - t) / 0.6)
    s = sum(np.sin(2 * np.pi * f * t) + 0.6 * np.sin(2 * np.pi * f * 1.004 * t + 1.0) for f in freqs)
    return env * s / len(freqs)

def shaker():
    n = int(0.06 * SR)
    x = rng.standard_normal(n)
    x = np.diff(x, prepend=0)  # crude high-pass
    return x * np.exp(-np.arange(n) / SR / 0.018)

# ---------------- music: 96 BPM, F - C - Dm - Bb
BEAT = 60 / 96
BAR = 4 * BEAT
CHORDS = [[65, 69, 72, 77], [64, 67, 72, 76], [62, 65, 69, 74], [62, 65, 70, 74]]
ROOTS = [41, 36, 38, 34]
PATTERN = [0, 1, 2, 3, 2, 1, 2, 1]
winter, end = float(ev["winter"]), float(ev["end"])
nbars = int((end + 0.2) / BAR) + 1
for b in range(nbars):
    t_bar = b * BAR
    ch, root = CHORDS[b % 4], ROOTS[b % 4]
    intro = t_bar < 5.0
    cold = t_bar >= winter - 0.5
    for k, idx in enumerate(PATTERN):
        t = t_bar + k * BEAT / 2
        if t >= end + 0.3:
            break
        if cold and k % 2:
            continue
        vel = (0.9 if k % 2 == 0 else 0.62) * (0.75 if cold else 1.0) * (0.8 if intro else 1.0)
        note = ch[idx] + (12 if (b % 8 >= 4 and k in (3, 4)) else 0)
        add_st(t, marimba(midi(note)), 0.16 * vel, pan=-0.25 if k % 2 else 0.25)
    if not intro:
        for k in (0, 2):
            add_st(t_bar + k * BEAT, bass(midi(root)), 0.2 * (0.7 if cold else 1.0))
    add_st(t_bar, pad([midi(n - 12) for n in ch[:3]], BAR + 0.3), 0.045 * (1.6 if cold else 1.0))
    if not intro and not cold:
        for k in range(8):
            add_st(t_bar + k * BEAT / 2 + BEAT / 4, shaker(), 0.035 * (1.0 if k % 2 else 0.6), pan=0.4)
# final chord rings out
add_st(end + 0.3, pad([midi(n - 12) for n in CHORDS[0][:3]], 4.0), 0.08)
for k, n in enumerate(CHORDS[0]):
    add_st(end + 0.3 + k * 0.12, marimba(midi(n + 12), 1.8), 0.14)
fade = np.ones(N); i0, i1 = int((DUR - 2.0) * SR), N
fade[i0:i1] = np.linspace(1, 0, i1 - i0)
music *= fade[:, None]

# ---------------- sound effects
def pop():
    t = np.arange(int(0.12 * SR)) / SR
    f = 520 * 2 ** (t / 0.07)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.035)

def whoosh(dur=0.45, rising=False):
    n = int(dur * SR); x = rng.standard_normal(n)
    y = np.zeros(n); a = 0.0; acc = 0.0
    for_cut = np.linspace(0.02, 0.25, n) if rising else np.linspace(0.25, 0.03, n)
    for i in range(n):  # one-pole low-pass with a sweeping cutoff
        acc += for_cut[i] * (x[i] - acc); y[i] = acc
    t = np.arange(n) / n
    env = (t ** 2) if rising else np.sin(np.pi * t) ** 1.5
    return y * env

def tick():
    t = np.arange(int(0.05 * SR)) / SR
    return np.sin(2 * np.pi * 1700 * t) * np.exp(-t / 0.012)

for tp in ev["pops"]:
    add_mono(sfx, tp, pop(), 0.2)
for tk in ev["ticks"]:
    add_mono(sfx, tk - 0.18, whoosh(0.4), 0.5)
    add_mono(sfx, tk, tick(), 0.12)
for tf in ev.get("flashes", []):
    add_mono(sfx, tf - 0.45, whoosh(0.5, rising=True), 0.9)

# bee buzz: detuned saw-ish swarm, vibrato + wingbeat flutter, softened
for t0, t1, level in ev["buzz"]:
    n = int((t1 - t0) * SR)
    if n <= 0:
        continue
    t = np.arange(n) / SR
    s = np.zeros(n)
    for k in range(10):
        f0 = 200 + 18 * k + rng.uniform(-6, 6)
        vib = 1 + 0.03 * np.sin(2 * np.pi * rng.uniform(3, 8) * t + rng.uniform(0, 6))
        ph = 2 * np.pi * np.cumsum(f0 * vib) / SR
        saw = sum(np.sin(h * ph) / h for h in range(1, 5))
        s += saw * (0.7 + 0.3 * np.sin(2 * np.pi * (11 + k) * t))
    # smooth with a short moving average (low-pass)
    s = np.convolve(s, np.ones(6) / 6, mode="same")
    env = np.minimum(1, t / 0.5) * np.minimum(1, (t[-1] - t) / 0.6)
    add_mono(sfx, t0, s * env / 10, 0.07 * level)

mix = music + sfx[:, None]
peak = np.max(np.abs(mix))
mix = mix / max(peak, 1e-6) * 0.24   # keep the bed well under the voice (it is also ducked under speech)
pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
with wave.open(sys.argv[2], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print(f"wrote {sys.argv[2]}  ({DUR:.1f}s)")
