"""Procedural sound design + final mix for a story (no sample libraries needed).

Usage: python3 scripts/sfx.py [story] [duration]
Reads  assets/<story>/vo.wav + words.json, writes assets/<story>/mix.wav (-14 LUFS).
Every cue is anchored to a phrase in the narration, so SFX stay in sync with the voice.
"""
import json, os, re, subprocess, sys
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
story = sys.argv[1] if len(sys.argv) > 1 else 'checkout'
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
A = os.path.join(ROOT, 'assets', story)
words = json.load(open(os.path.join(A, 'words.json')))['words']
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 49.6
rng = np.random.default_rng(7)

# ---------- phrase anchors (same normalization as src/engine/timeline.js) ----------
def norm(s):
    return [t for t in re.sub(r"[^a-z0-9' -]", '', s.lower()).replace('-', ' ').split() if t]
flat = [(t, i) for i, w in enumerate(words) for t in norm(w['text'])]
def at(phrase, which='start', after=0.0):
    p = norm(phrase)
    for k in range(len(flat) - len(p) + 1):
        i = flat[k][1]
        if words[i]['start'] < after: continue
        if all(flat[k + j][0] == x for j, x in enumerate(p)): return words[i][which]
    raise SystemExit(f'phrase not found: {phrase}')

# ---------- DSP helpers ----------
def sos(kind, f, order=2):
    return butter(order, f, btype=kind, fs=SR, output='sos')
def bp(x, lo, hi, o=2): return sosfilt(sos('band', [lo, hi], o), x)
def lp(x, f, o=2): return sosfilt(sos('low', f, o), x)
def hp(x, f, o=2): return sosfilt(sos('high', f, o), x)
def noise(sec): return rng.standard_normal(int(sec * SR))
def tvec(sec): return np.arange(int(sec * SR)) / SR
def fade(x, a=0.01, r=0.05):
    n = len(x); e = np.ones(n)
    na, nr = min(n, int(a * SR)), min(n, int(r * SR))
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return x * e
def expdec(sec, tau): return np.exp(-tvec(sec) / tau)
def norm1(x): m = np.max(np.abs(x)); return x / m if m > 0 else x
def db(g): return 10 ** (g / 20)

mix = np.zeros(int((DUR + 1) * SR))
def add(sig, t0, gain_db=0.0):
    i = int(t0 * SR)
    if i < 0: sig, i = sig[-i:], 0
    j = min(len(mix), i + len(sig))
    mix[i:j] += sig[: j - i] * db(gain_db)

# ---------- generators ----------
def room_tone(sec):
    t = tvec(sec)
    hum = 0.5 * np.sin(2 * np.pi * 120 * t) + 0.25 * np.sin(2 * np.pi * 240 * t) + 0.1 * np.sin(2 * np.pi * 360 * t)
    return fade(norm1(lp(noise(sec), 900) + 0.15 * hum), 0.3, 0.3)

def rattle(sec, rate=18, roll=0.35, seed=1):
    r = np.random.default_rng(seed)
    out = roll * norm1(bp(noise(sec), 180, 1400)) * (1 + 0.5 * np.sin(2 * np.pi * 6.5 * tvec(sec)))
    n = int(sec * rate)
    for _ in range(n):
        p = int(r.uniform(0, sec) * SR)
        c = bp(r.standard_normal(int(0.012 * SR)), 1800, 6500) * expdec(0.012, 0.003) * r.uniform(0.3, 1)
        out[p:p + len(c)] += c[: max(0, len(out) - p)]
    return fade(norm1(out), 0.05, 0.08)

def clank():
    t = tvec(0.9)
    parts = [(430, 0.30), (1170, 0.22), (2210, 0.16), (3480, 0.10), (5100, 0.06)]
    s = sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t / d) * (1 / (i + 1)) for i, (f, d) in enumerate(parts))
    s[: int(0.015 * SR)] += bp(noise(0.015), 1500, 9000) * 2
    return norm1(s)

def whoosh(sec, f0=300, f1=3000, peak=0.6):
    x = noise(sec); out = np.zeros_like(x); n = len(x); blk = 256
    for b in range(0, n, blk):
        k = b / n
        fc = f0 * (f1 / f0) ** k
        seg = bp(x[max(0, b - 512):b + blk], max(60, fc * 0.6), min(SR / 2.2, fc * 1.6))
        out[b:b + blk] = seg[-len(x[b:b + blk]):]
    e = np.interp(np.arange(n) / n, [0, peak, 1], [0, 1, 0]) ** 1.5
    return norm1(out * e)

def thump():
    t = tvec(0.8)
    f = 70 * np.exp(-t * 2.2) + 32
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.28)
    s[: int(0.05 * SR)] += lp(noise(0.05), 600) * np.linspace(1, 0, int(0.05 * SR)) * 0.8
    return norm1(np.tanh(s * 2.5))

def splash():
    s = bp(noise(1.2), 250, 6000) * expdec(1.2, 0.22)
    s[: int(0.04 * SR)] *= np.linspace(0.2, 1, int(0.04 * SR))
    for _ in range(90):
        p = int(rng.uniform(0.05, 1.1) * SR)
        c = bp(rng.standard_normal(int(0.02 * SR)), 1500, 8000) * expdec(0.02, 0.005) * rng.uniform(0.1, 0.5)
        s[p:p + len(c)] += c[: max(0, len(s) - p)]
    s[: int(0.8 * SR)] += thump()[: int(0.8 * SR)] * 0.5
    return norm1(s)

def waves(sec):
    t = tvec(sec)
    s = lp(hp(noise(sec), 120), 900) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.17 * t) ** 2)
    return fade(norm1(s), 0.3, 0.4)

def paddle():
    return norm1(bp(noise(0.18), 350, 3500) * expdec(0.18, 0.045))

def horn():
    t = tvec(0.42)
    sq = lambda f: np.sign(np.sin(2 * np.pi * f * t))
    return fade(norm1(lp(sq(370) + sq(466), 2200, 4)), 0.02, 0.06)

def bell(f=1568, sec=1.4):
    t = tvec(sec)
    s = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / d) for m, a, d in [(1, 1, 0.6), (2.0, 0.4, 0.35), (2.76, 0.3, 0.25), (5.4, 0.12, 0.12)])
    return norm1(fade(s, 0.002, 0.05))

def whine(sec):
    t = tvec(sec)
    f = 230 + 6 * np.sin(2 * np.pi * 5 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph) + 0.05 * bp(noise(sec), 2000, 5000)
    return fade(norm1(lp(s, 3000)), 0.15, 0.2)

def tone(f, sec, a=0.004, r=0.01):
    return fade(np.sin(2 * np.pi * f * tvec(sec)), a, r)

def chaching():
    s = np.zeros(int(1.3 * SR))
    s[: int(0.03 * SR)] += bp(noise(0.03), 800, 5000) * expdec(0.03, 0.01) * 1.5
    b1, b2 = bell(2093, 1.0), bell(2637, 1.1)
    s[int(0.06 * SR):int(0.06 * SR) + len(b1)] += b1[: len(s) - int(0.06 * SR)]
    s[int(0.16 * SR):int(0.16 * SR) + len(b2)] += b2[: len(s) - int(0.16 * SR)]
    coins = hp(noise(0.5), 3500) * expdec(0.5, 0.12) * 0.35
    s[int(0.1 * SR):int(0.1 * SR) + len(coins)] += coins
    return norm1(s)

def riser(sec):
    return norm1(whoosh(sec, 200, 6000, peak=0.97) * np.linspace(0.2, 1, int(sec * SR)))

# ---------- cue sheet (checkout) ----------
if story == 'checkout':
    store_end = at('The parking lot') - 0.05
    hawaii_store = (at('and work at') - 0.05, at('You name your son') - 0.05)
    old_store = at('Fifty years later') - 0.05
    for a, b in [(0, store_end), hawaii_store, (old_store, DUR)]:
        add(room_tone(b - a), a, -40)
    # carts
    add(rattle(1.25, 10, 0.25, 1), 0.0, -31)
    add(rattle(at('So you being') - at('starts fucking') + 0.1, 26, 0.4, 2), at('starts fucking') - 0.05, -27)
    add(rattle(at('You both come out') - at('cut through') + 0.1, 32, 0.5, 3), at('cut through') - 0.05, -25)
    add(rattle(1.1, 30, 0.5, 4), at('You both come out'), -26)
    add(rattle(at('Your carts lock') - at("You can't make"), 12, 0.3, 5), at("You can't make"), -32)
    add(clank(), at('lock') - 0.02, -15)
    add(rattle(at('You blow right') - at('Nobody lets go'), 45, 0.6, 6), at('Nobody lets go'), -24)
    add(rattle(at('The parking lot') - at('You blow right'), 50, 0.7, 7), at('You blow right'), -22)
    add(whoosh(0.7, 400, 2500), at('past the register') - 0.2, -20)
    add(whoosh(0.9, 250, 1800, 0.35), at('and out the automatic') - 0.02, -21)
    # downhill + boom
    dh = at('Boom') - at('The parking lot')
    add(rattle(dh + 0.1, 60, 0.9, 8) * np.linspace(0.3, 1, int((dh + 0.1) * SR)), at('The parking lot'), -20)
    add(thump(), at('Boom') + 0.01, -10)
    add(clank(), at('Boom') + 0.03, -19)
    # freeway
    fw0, fw1 = at('Sixty on the'), at('You both fly off')
    wind = norm1(bp(noise(fw1 - fw0 + 1.2), 300, 3000)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.7 * tvec(fw1 - fw0 + 1.2)))
    add(fade(wind, 0.15, 0.4), fw0, -29)
    for k, tt in enumerate([fw0 + 0.35, fw0 + 1.1, at('Wait') + 0.05]):
        add(whoosh(0.9, 200, 1500, 0.5), tt, -24 - k)
    add(horn(), at('carpool') + 0.05, -20)
    # cliff + splash
    add(whoosh(1.1, 300, 4000, 0.45), at('You both fly off') + 0.2, -19)
    add(splash(), at('ocean') - 0.1, -12)
    add(splash(), at('ocean') - 0.02, -16)
    # ocean
    oc0, oc1 = at('Carts float'), at('You both wash up')
    add(waves(oc1 - oc0 + 0.6), oc0 - 0.2, -30)
    t0, t1 = at('You paddle with'), at('He paddles with')
    for k in range(int((t1 - t0) * 2.0)): add(paddle(), t0 + 0.12 + k / 2.0, -25)
    t2 = at("It's faster")
    for k in range(int((t2 - t1) * 1.25)): add(paddle(), t1 + 0.2 + k / 1.25, -23)
    for k in range(int((at('I know') - t2) * 2.2)): add(paddle(), t2 + k / 2.2, -27)
    # beach
    bw = at('and work at') - at('You both wash up')
    add(waves(bw + 0.2), at('You both wash up') - 0.05, -27)
    # fifty years later
    add(riser(0.7), at('Fifty years later') - 0.68, -24)
    add(bell(1568, 1.5), at('open', after=at('they finally')) + 0.02, -18)
    # scooters
    sc0, sc1 = at("Now you're racing"), at('The scanner beeps')
    add(whine(sc1 - sc0), sc0, -30)
    add(tone(2400, 0.13), at('beeps') + 0.02, -17)
    # heart: one beep, then flatline
    add(tone(1000, 0.12), at("His heart doesn't"), -22)
    fl = tone(1000, 1.8, 0.004, 0.6) * np.linspace(1, 0.5, int(1.8 * SR))
    add(fl, at("doesn't") + 0.12, -21)
    add(chaching(), at('Twelve percent') - 0.05, -15)

sfx_path = os.path.join(A, '_sfx.wav')
import wave
def write_wav(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())
write_wav(sfx_path, mix * 0.9)
out = os.path.join(A, 'mix.wav')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(A, 'vo.wav'), '-i', sfx_path,
                '-filter_complex', '[0:a]apad[v];[v][1:a]amix=inputs=2:duration=longest:normalize=0,'
                'loudnorm=I=-14:TP=-1.2:LRA=9,aresample=48000',
                '-t', str(DUR), '-ac', '2', '-ar', '48000', out], check=True)
os.remove(sfx_path)
print('wrote', out)
