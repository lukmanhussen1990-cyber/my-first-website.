"""All sounds, made by calculation: noise, filters, resonances. Every rumble has middle tones for small phone speakers."""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt

R = 44100
rng = np.random.default_rng(7)
T = lambda s: np.arange(int(s * R)) / R
noise = lambda s: rng.normal(size=int(s * R))


def band(x, lo, hi, order=2):
    return sosfilt(butter(order, [max(20, lo), min(hi, R * 0.48)], "band", fs=R, output="sos"), x)


def low(x, f, order=2): return sosfilt(butter(order, f, "low", fs=R, output="sos"), x)
def high(x, f, order=2): return sosfilt(butter(order, f, "high", fs=R, output="sos"), x)


def slow(s, f, lo=0.0, hi=1.0):
    """A value that wanders slowly between two limits."""
    n = max(4, int(s * f) + 4)
    v = np.interp(np.linspace(0, n - 1, int(s * R)), np.arange(n), rng.random(n))
    v = np.convolve(v, np.hanning(int(R / f / 2) | 1) / np.hanning(int(R / f / 2) | 1).sum(), "same")
    v = (v - v.min()) / (np.ptp(v) or 1)
    return lo + (hi - lo) * v


def env(s, attack, decay, curve=1.0):
    t = T(s)
    return np.minimum(1, t / max(attack, 1e-4)) * np.exp(-np.maximum(0, t - attack) / decay) ** curve


def put(x, y, at, gain=1.0):
    i = int(at * R)
    n = min(len(y), len(x) - i)
    if n > 0: x[i:i + n] += y[:n] * gain
    return x


def tone(freq, s, shape=np.sin):
    f = freq if isinstance(freq, np.ndarray) else np.full(int(s * R), float(freq))
    return shape(2 * np.pi * np.cumsum(f[:int(s * R)]) / R)


def mix(total, *parts):
    """Puts sounds into one: (second, sound, gain)."""
    x = np.zeros(int(total * R))
    for t, y, g in parts:
        put(x, y, t, g)
    return x


saw = lambda p: (p / np.pi) % 2 - 1
drive = lambda x, k: np.tanh(x * k) / np.tanh(k)
norm = lambda x: x / (np.abs(x).max() + 1e-9)


def grains(s, rate, make, lo=0.3, hi=1.0):
    x = np.zeros(int(s * R))
    for _ in range(int(rate * s)):
        put(x, make(), rng.uniform(0, s * 0.98), rng.uniform(lo, hi))
    return x


def wind(s, lo, hi, gust=0.8, whistle=0.0):
    a = norm(band(noise(s), lo, hi)) * slow(s, gust, 0.45, 1)
    b = norm(band(noise(s), hi * 0.8, hi * 2.4)) * slow(s, gust * 1.4, 0.05, 0.6)
    x = a + 0.5 * b
    if whistle:
        f = slow(s, 0.8, 480, 760)
        x += whistle * tone(f, s) * slow(s, 1.2, 0, 1) ** 2 * 0.35
    return x


def rumble(s, f=60, mid=0.55, rough=6):
    a = norm(low(noise(s), f * 1.6, 3)) * slow(s, rough, 0.45, 1)
    b = norm(band(noise(s), f * 2.5, f * 7)) * slow(s, rough * 1.3, 0.25, 1)
    return drive(norm(a * 0.8 + b * mid), 1.8)


def boom(s, f=55, decay=0.9, crack=0.5, tail=0.6):
    t = T(s)
    sweep = tone(f * (1 + 2.5 * np.exp(-t * 14)), s) * env(s, 0.004, decay * 0.5)
    body = norm(low(noise(s), f * 5, 2)) * env(s, 0.006, decay * 0.6)
    snap = norm(high(noise(s), 1200)) * env(s, 0.001, 0.05)
    roll = rumble(s, f * 1.2) * env(s, 0.12, decay * 1.6) * tail
    return drive(norm(sweep * 0.9 + body * 0.9 + snap * crack + roll), 2.2)


def crumble(s, rate=40, lo=250, hi=2600):
    def stone():
        d = rng.uniform(0.015, 0.09)
        f = rng.uniform(lo, hi)
        return norm(band(noise(d + 0.02), f * 0.7, f * 1.5)) * env(d + 0.02, 0.001, d * 0.4)
    return grains(s, rate, stone)


def crackle(s, rate=30):
    def pop():
        d = rng.uniform(0.004, 0.03)
        return norm(high(noise(d + 0.01), rng.uniform(900, 3500))) * env(d + 0.01, 0.0005, d * 0.35)
    return grains(s, rate, pop, 0.15, 1.0)


def drops(s, rate, lo=1800, hi=7000, d=0.012):
    return grains(s, rate, lambda: norm(band(noise(d * 2), rng.uniform(lo, hi), hi * 1.5)) * env(d * 2, 0.0008, d * 0.4), 0.1, 0.8)


def bubbles(s, rate, lo=180, hi=900):
    def one():
        d, f = rng.uniform(0.03, 0.10), rng.uniform(lo, hi)
        t = T(d)
        return tone(f * (1 + 1.6 * t / d), d) * np.sin(np.pi * t / d) ** 1.5
    return grains(s, rate, one, 0.2, 1.0)


def wet(s, f=900, rate=26, squelch=0.8):
    """Slimy movement: bubbles, sucking noise with a moving resonance."""
    c = slow(s, 7, f * 0.45, f * 1.8)
    n, out, z1, z2 = noise(s), np.zeros(int(s * R)), 0.0, 0.0
    step = 1024
    w = np.hanning(step * 2)
    n = np.pad(n, (0, step * 2))
    out = np.zeros(len(n))
    for i in range(0, len(n) - step * 2, step):  # a band filter that moves, in overlapping pieces
        f0 = c[min(i, len(c) - 1)]
        out[i:i + step * 2] += band(n[i:i + step * 2], f0 * 0.85, f0 * 1.2) * w
    out = out[: int(s * R)]
    return norm(out) * slow(s, 11, 0, 1) ** 2 * squelch + norm(bubbles(s, rate, f * 0.25, f)) * 0.8


def throat(s, f0, f1, rough=0.35, formants=((520, 1.0), (1150, 0.7), (2600, 0.35)), breath=0.25):
    """A voice from an animal's throat: rough saw tone through three resonances."""
    t = T(s)
    f = np.interp(t, np.linspace(0, s, len(f1) if hasattr(f1, "__len__") else 2), f1 if hasattr(f1, "__len__") else [f0, f1])
    f = f * (1 + rough * 0.12 * slow(s, 32, -1, 1)) * (1 + 0.03 * np.sin(2 * np.pi * 23 * t))
    src = tone(f, s, saw) + 0.6 * tone(f * 0.502, s, saw) + breath * noise(s) * 1.4
    src *= 1 + rough * np.sign(np.sin(2 * np.pi * np.cumsum(f * 0.25) / R))
    return drive(norm(sum(g * norm(band(src, q * 0.75, q * 1.35)) for q, g in formants)), 2.6)


def hum(s, freqs, wobble=0.4):
    return norm(sum(tone(f * (1 + 0.012 * slow(s, 1.5, -1, 1)), s) * slow(s, 1 + wobble, 0.3, 1) for f in freqs))


def loop(x, s=3.0, fade=0.45):
    """3 seconds; the ends overlap when the next one starts (the scripts play it every 60 ticks)."""
    n, k = int((s + fade) * R), int(fade * R)
    x = np.resize(x, n).copy()
    x[:k] *= np.sin(np.linspace(0, np.pi / 2, k)); x[-k:] *= np.cos(np.linspace(0, np.pi / 2, k))
    return x


L = 3.6
SOUNDS = {
    # name: (list of variants, loudness, distance)
    "wind.loop": lambda: [loop(wind(L, 180, 900, whistle=0.4))],
    "tornado.far": lambda: [loop(rumble(L, 75, 0.9, 3) + 0.4 * wind(L, 150, 500))],
    "tornado.close": lambda: [loop(drive(rumble(L, 90, 1.1, 9) + 1.0 * wind(L, 220, 1500, 2.5, 0.5) + 0.35 * norm(crumble(L, 30)), 1.6))],
    "tornado.start": lambda: [wind(3.5, 200, 1300, 1.2, 1.0) * np.linspace(0.1, 1, int(3.5 * R)) ** 2 * np.minimum(1, (3.5 - T(3.5)) * 2)],
    "hail.roof": lambda: [loop(grains(L, 70, lambda: norm(band(noise(0.05), 900, 5200)) * env(0.05, 0.0006, 0.010) + 0.4 * tone(rng.uniform(300, 700), 0.05) * env(0.05, 0.001, 0.012)))[: int(1.6 * R)]],
    "ui.start": lambda: [mix(1.2, *[(i * 0.09, tone(f, 0.9) * env(0.9, 0.01, 0.3), 1) for i, f in enumerate((220, 277, 330, 415))])],
    "ui.calm": lambda: [mix(2.0, *[(i * 0.12, (tone(f, 1.6) + 0.3 * tone(f * 2.01, 1.6)) * env(1.6, 0.05, 0.6), 1) for i, f in enumerate((784, 659, 523, 392))])],
    "radio.beep": lambda: [mix(0.7, *[(i * 0.23, tone(853, 0.16) + tone(960, 0.16), 1) for i in range(3)]) + 0.10 * noise(0.7)],
    "quake.far": lambda: [loop(rumble(L, 62, 0.7, 4))],
    "quake.rattle": lambda: [loop(grains(L, 26, lambda: norm(band(noise(0.05), rng.uniform(1200, 4200), 7000)) * env(0.05, 0.001, 0.012)) + 0.5 * rumble(L, 70))],
    "quake.loop": lambda: [loop(drive(rumble(L, 70, 1.1, 10) + 0.55 * norm(crumble(L, 60)), 1.8))],
    "quake.hit": lambda: [mix(2.8, (0, boom(2.8, 62, 1.2, 0.4), 1), (0, norm(crumble(2.4, 45)), 0.4))],
    "quake.crack": lambda: [norm(boom(1.4, 90, 0.35, 1.2, 0.3) + 0.9 * norm(crumble(1.4, 60)) * env(1.4, 0.01, 0.5)) for _ in range(2)],
    "meteor.scream": lambda: [(wind(4, 500, 2600, 3) * 0.7 + 0.8 * throat(4, 900, [1500, 1200, 850, 420], 0.5, ((900, 1), (1900, .8), (3500, .5)), 0.9)) * np.linspace(0.05, 1, 4 * R) ** 2.2],
    "meteor.far": lambda: [loop(rumble(L, 80, 0.9, 5) * 0.7 + 0.6 * wind(L, 400, 1800, 2))],
    "meteor.boom": lambda: [mix(5, (0, boom(5, 48, 2.0, 1.4, 1.0), 1), (0.5, norm(crumble(3.4, 55)) * env(3.4, 0.3, 1.3), 0.45))],
    "meteor.boom_far": lambda: [low(boom(4, 55, 1.8, 0.1, 1.2), 700)],
    "thunder.near": lambda: [norm(mix(4, (0, boom(4, 70, 1.6, 1.3, 1.1), 1), *[(d, high(noise(0.3), 700) * env(0.3, 0.001, 0.05), 0.35 * g) for d, g in ((0, 1), (0.05, 0.7), (0.11, 0.9), (0.21, 0.5), (0.35, 0.4))])) for _ in range(2)],
    "thunder.far": lambda: [norm(rumble(5, 75, 0.8, 5) * sum(np.exp(-((T(5) - c) / w) ** 2) * g for c, w, g in ((0.5, .35, .8), (1.3, .5, 1), (2.4, .7, .7), (3.6, .7, .4)))) for _ in range(2)],
    "rain.loop": lambda: [loop(0.5 * norm(band(noise(L), 1200, 9000)) + 0.8 * norm(drops(L, 260)))],
    "flood.loop": lambda: [loop(rumble(L, 110, 1.0, 5) + 0.7 * norm(band(noise(L), 400, 3200)) * slow(L, 3, 0.4, 1) + 0.5 * norm(bubbles(L, 60)))],
    "flood.start": lambda: [(rumble(4, 100, 1, 5) + norm(band(noise(4), 350, 3000)) * slow(4, 3, 0.5, 1)) * np.linspace(0, 1, 4 * R) ** 1.5 * np.minimum(1, (4 - T(4)) * 1.5)],
    "sink.creak": lambda: [norm(throat(2.2, 70, [62, 90, 55, 74], 0.9, ((260, 1), (640, .7), (1500, .3)), 0.1) * slow(2.2, 4, 0, 1) + 0.4 * norm(crumble(2.2, 14))) * np.minimum(1, (2.2 - T(2.2)) * 3)],
    "sink.drop": lambda: [mix(2.6, (0, boom(2.6, 58, 1.0, 0.3), 1), (0, norm(crumble(2.2, 70)) * env(2.2, 0.05, 0.8), 0.8))],
    "sink.loop": lambda: [loop(rumble(L, 80, 0.9, 6) * 0.8 + 0.8 * norm(crumble(L, 55)))],
    "sink.far": lambda: [loop(rumble(L, 66, 0.7, 3) + 0.25 * norm(crumble(L, 9)))],
    "sand.start": lambda: [wind(4, 250, 1500, 1.4, 0.5) * np.linspace(0, 1, 4 * R) ** 1.6 * np.minimum(1, (4 - T(4)) * 1.4)],
    "sand.far": lambda: [loop(wind(L, 120, 520, 0.8) + 0.5 * rumble(L, 90, 0.8, 3))],
    "sand.loop": lambda: [loop(wind(L, 300, 1700, 2, 0.35) + 0.9 * norm(band(noise(L), 3500, 11000)) * slow(L, 5, 0.25, 1))],
    "blizzard.start": lambda: [wind(4, 300, 1100, 1.2, 1.2) * np.linspace(0, 1, 4 * R) ** 1.4 * np.minimum(1, (4 - T(4)) * 1.4)],
    "blizzard.far": lambda: [loop(wind(L, 200, 700, 0.7, 0.9))],
    "blizzard.loop": lambda: [loop(wind(L, 320, 1500, 2.2, 1.1) + 0.25 * norm(high(noise(L), 5000)) * slow(L, 4, 0, 1))],
    "fire.start": lambda: [norm(band(noise(2), 120, 900)) * env(2, 0.25, 0.7) + 0.5 * norm(crackle(2, 40))],
    "fire.crack": lambda: [norm(boom(0.7, 140, 0.14, 1.5, 0.1) + 0.7 * norm(crackle(0.7, 50))) for _ in range(3)],
    "fire.loop": lambda: [loop(norm(band(noise(L), 90, 700)) * slow(L, 6, 0.4, 1) + 0.9 * norm(crackle(L, 55)))],
    "fire.far": lambda: [loop(norm(band(noise(L), 90, 420)) * slow(L, 3, 0.5, 1) + 0.35 * norm(crackle(L, 16)))],
    "hurricane.start": lambda: [wind(4.5, 180, 1300, 1.0, 0.8) * np.linspace(0, 1, int(4.5 * R)) ** 1.5 * np.minimum(1, (4.5 - T(4.5)) * 1.4)],
    "hurricane.far": lambda: [loop(wind(L, 150, 650, 0.8, 0.4) + 0.3 * norm(band(noise(L), 1500, 7000)))],
    "hurricane.loop": lambda: [loop(drive(wind(L, 240, 1900, 2.4, 0.8) + 0.5 * rumble(L, 90, 1, 6) + 0.35 * norm(drops(L, 200)), 1.4))],
    "hurricane.eye": lambda: [loop(0.6 * wind(L, 160, 480, 0.6) + 0.10 * norm(drops(L, 40)))],
    "hurricane.creak": lambda: [norm(throat(1.6, 90, [80, 130, 70], 0.95, ((420, 1), (900, .8), (2100, .4)), 0.05) * slow(1.6, 6, 0, 1) + 0.5 * norm(crackle(1.6, 12))) * np.minimum(1, (1.6 - T(1.6)) * 4)],
    "tsunami.pull": lambda: [norm(band(noise(5), 300, 2600)) * slow(5, 1.5, 0.3, 1) * np.sin(np.pi * T(5) / 5) + 0.4 * norm(bubbles(5, 30)) * np.sin(np.pi * T(5) / 5)],
    "tsunami.start": lambda: [(rumble(5, 80, 1, 4) + 0.6 * norm(band(noise(5), 300, 1800))) * np.linspace(0, 1, 5 * R) ** 1.8 * np.minimum(1, (5 - T(5)) * 1.4)],
    "tsunami.far": lambda: [loop(rumble(L, 72, 0.9, 4) + 0.4 * norm(band(noise(L), 250, 1200)))],
    "tsunami.loop": lambda: [loop(drive(rumble(L, 95, 1.1, 7) + 0.9 * norm(band(noise(L), 300, 4200)) * slow(L, 5, 0.4, 1) + 0.4 * norm(bubbles(L, 70)), 1.5))],
    "tsunami.hit": lambda: [boom(3.5, 60, 1.1, 0.5) + 0.9 * norm(band(noise(3.5), 350, 6000)) * env(3.5, 0.05, 1.0)],
    "volcano.rumble": lambda: [rumble(4, 64, 0.9, 7) * np.sin(np.pi * T(4) / 4) ** 0.7],
    "volcano.boom": lambda: [mix(5, (0, boom(5, 50, 2.0, 1.0, 1.2), 1), (0.5, norm(crumble(4, 30)) * env(4, 0.6, 1.4), 0.3))],
    "volcano.boom_far": lambda: [low(boom(4, 58, 1.7, 0.1, 1.1), 650)],
    "volcano.bomb": lambda: [boom(2, 80, 0.6, 0.9, 0.5) + 0.6 * norm(crackle(2, 40)) * env(2, 0.02, 0.6)],
    "volcano.cloud": lambda: [(rumble(6, 85, 1.1, 6) + 0.8 * norm(band(noise(6), 250, 2200)) * slow(6, 4, 0.4, 1)) * np.sin(np.pi * T(6) / 6) ** 0.6],
    "volcano.far": lambda: [loop(rumble(L, 60, 0.8, 4))],
    "volcano.loop": lambda: [loop(drive(rumble(L, 78, 1.1, 8) + 0.5 * norm(bubbles(L, 26, 70, 260)) + 0.35 * norm(crackle(L, 22)), 1.6))],
    # the worm
    "worm.crawl": lambda: [wet(0.9, 900, 34, 0.7) * np.sin(np.pi * T(0.9) / 0.9) ** 0.5 for _ in range(3)],
    "worm.bite": lambda: [norm(boom(0.35, 170, 0.05, 1.6, 0.0) * 0.8 + wet(0.35, 1300, 30) * env(0.35, 0.01, 0.12)) for _ in range(3)],
    "worm.chew": lambda: [norm(mix(1.0, *[(i * 0.24, wet(0.22, 700 + 200 * i, 40) * env(0.22, 0.02, 0.08) + 0.5 * norm(crackle(0.22, 60)), 1) for i in range(4)])) for _ in range(2)],
    "worm.breathe": lambda: [norm(band(noise(2.4), 260, 1100)) * (np.exp(-((T(2.4) - 0.6) / 0.35) ** 2) + 0.8 * np.exp(-((T(2.4) - 1.7) / 0.4) ** 2)) + 0.25 * throat(2.4, 60, [58, 72, 50], 0.9, ((300, 1), (700, .6)), 0.4) * np.exp(-((T(2.4) - 1.7) / 0.45) ** 2)],
    "worm.burst": lambda: [norm(boom(1.8, 75, 0.5, 0.9, 0.4) + 0.8 * norm(crumble(1.8, 60)) * env(1.8, 0.02, 0.5) + 0.7 * wet(1.8, 800, 30) * env(1.8, 0.05, 0.6))],
    "worm.scream": lambda: [throat(1.9, 300, [260, 620, 540, 380, 170], 0.75, ((700, 1), (1600, .9), (3300, .6)), 0.5) * np.minimum(1, T(1.9) * 14) * np.minimum(1, (1.9 - T(1.9)) * 3) for _ in range(2)],
    "worm.swallow": lambda: [norm(wet(1.3, 420, 24) + 0.9 * tone(np.interp(T(1.3), [0, 0.5, 0.9, 1.3], [180, 95, 210, 70]), 1.3) * np.sin(np.pi * T(1.3) / 1.3)) * np.sin(np.pi * T(1.3) / 1.3) ** 0.5],
    "worm.spit": lambda: [norm(wet(0.8, 1100, 40) * env(0.8, 0.02, 0.25) + 0.7 * norm(band(noise(0.8), 500, 3500)) * env(0.8, 0.01, 0.12))],
    "worm.squish": lambda: [wet(0.45, 1000, 46) * env(0.45, 0.01, 0.16) for _ in range(3)],
    "worm.burrow": lambda: [norm(wet(1.6, 1200, 40) + 0.7 * norm(crackle(1.6, 40))) * np.sin(np.pi * T(1.6) / 1.6) ** 0.4],
    "worm.dig": lambda: [norm(rumble(1.0, 95, 1.0, 9) * 0.8 + norm(crumble(1.0, 70, 200, 1500))) * np.sin(np.pi * T(1.0)) ** 0.6 for _ in range(2)],
    "worm.tear": lambda: [norm(norm(crackle(1.4, 110)) + wet(1.4, 1500, 30)) * slow(1.4, 8, 0.2, 1) * np.minimum(1, (1.4 - T(1.4)) * 4) for _ in range(2)],
    "worm.hatch": lambda: [norm(wet(1.1, 1400, 50) + 0.8 * norm(crackle(1.1, 50))) * env(1.1, 0.05, 0.5)],
    "worm.die": lambda: [throat(1.8, 300, [420, 330, 190, 80], 0.9, ((600, 1), (1300, .8), (2700, .4)), 0.7) * np.minimum(1, T(1.8) * 20) * (1 - T(1.8) / 1.8) ** 0.8],
    "body.scratch": lambda: [mix(0.8, *[(i * 0.2, norm(band(noise(0.16), 1800, 6500)) * np.sin(np.pi * T(0.16) / 0.16), 0.8) for i in range(4)])],
    "body.cramp": lambda: [throat(1.3, 105, [100, 122, 96, 80], 0.45, ((480, 1), (900, .6), (2300, .2)), 0.3) * np.sin(np.pi * T(1.3) / 1.3) ** 0.6 + 0.4 * norm(bubbles(1.3, 16, 60, 200))],
    "body.cough": lambda: [norm(mix(1.0, *[(i * 0.34, (norm(band(noise(0.26), 350, 2600)) + 0.6 * throat(0.26, 150, 110, 0.6)) * env(0.26, 0.008, 0.07), 1) for i in range(3)]))],
    "body.heartbeat": lambda: [norm(mix(0.8, *[(d, (tone(np.interp(T(0.3), [0, .3], [95, 48]), 0.3) + 0.5 * tone(np.interp(T(0.3), [0, .3], [210, 120]), 0.3)) * env(0.3, 0.008, 0.07), g) for d, g in ((0, 1), (0.24, 0.75))]))],
    "body.cut": lambda: [norm(norm(band(noise(0.5), 2500, 9000)) * env(0.5, 0.05, 0.12) + 0.6 * wet(0.5, 1200, 24))],
    "host.groan": lambda: [throat(1.5, 120, [105, 140, 118, 84], 0.7, ((420, 1), (1000, .6), (2200, .25)), 0.35) * np.sin(np.pi * T(1.5) / 1.5) ** 0.7 for _ in range(2)],
}
for k, f in {"tornado": lambda: wind(4, 180, 900, 1, 0.5), "quake": lambda: rumble(4, 66, 0.8, 5) + 0.4 * norm(crumble(4, 14)), "meteor": lambda: 0.5 * rumble(4, 70, 0.7, 4) + 0.8 * norm(crackle(4, 18)), "thunder": lambda: rumble(4, 80, 0.8, 3) + 0.4 * norm(drops(4, 100)),
             "flood": lambda: 0.6 * norm(band(noise(4), 400, 2600)) + 0.8 * norm(bubbles(4, 26)), "sink": lambda: norm(crumble(4, 18)) + 0.4 * rumble(4, 70), "sand": lambda: wind(4, 250, 1200, 1), "blizzard": lambda: wind(4, 250, 900, 0.8, 0.8), "fire": lambda: 0.4 * norm(band(noise(4), 90, 500)) + norm(crackle(4, 20)),
             "hurricane": lambda: wind(4, 180, 1000, 0.8, 0.4) + 0.3 * norm(drops(4, 80)), "tsunami": lambda: norm(band(noise(4), 300, 2200)) * slow(4, 2, 0.4, 1) + 0.5 * norm(bubbles(4, 24)), "volcano": lambda: rumble(4, 62, 0.8, 4) + 0.3 * norm(crackle(4, 10))}.items():
    SOUNDS[f"{k}.end"] = (lambda f: lambda: [(lambda x: x * np.linspace(1, 0, len(x)) ** 1.4 * np.minimum(1, T(len(x) / R)[: len(x)] * 4))(f())])(f)
FAR = {"far": 160, "boom": 200, "boom_far": 256, "scream": 96, "near": 160}


def build(rp):
    out, jobs = {}, []
    folder = f"{rp}/sounds/rdp"
    os.makedirs(folder, exist_ok=True)
    for name, make in SOUNDS.items():
        files = []
        for i, x in enumerate(make()):
            x = sosfiltfilt(butter(2, 35, "high", fs=R, output="sos"), np.nan_to_num(np.asarray(x, float)))
            x = norm(x) * 0.89
            k = min(len(x) // 8, 220)
            x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k)
            f = f"{name.replace('.', '_')}{i + 1 if i else ''}"
            jobs.append((f"{folder}/{f}.ogg", (x * 32767).astype("<i2").tobytes()))
            files.append({"name": f"sounds/rdp/{f}", "volume": 1.0, "load_on_low_memory": True})
        kind, part = name.split(".")
        out[f"rdp.{name}"] = {"category": "ui" if kind in ("ui", "radio") else "hostile" if kind in ("worm", "host") else "player" if kind == "body" else "weather",
                              "min_distance": 6.0 if kind in ("worm", "host", "body") else 24.0, "max_distance": float(FAR.get(part, 48 if kind in ("worm", "host") else 24 if kind == "body" else 128)), "sounds": files}

    def enc(j):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ar", str(R), "-ac", "1", "-i", "-", "-ar", "32000", "-c:a", "libvorbis", "-q:a", "3", "-map_metadata", "-1", j[0]], input=j[1], check=True)
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(enc, jobs))
    with open(f"{rp}/sounds/sound_definitions.json", "w") as f:
        json.dump({"format_version": "1.20.20", "sound_definitions": out}, f, indent=1)
    return out


if __name__ == "__main__":
    o = build(sys.argv[1])
    print(len(o), "sounds")
