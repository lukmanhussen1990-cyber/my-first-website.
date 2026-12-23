#!/usr/bin/env python3
"""Synthesises every sound in the pack from scratch (numpy only) and encodes it with ffmpeg.

A gunshot is built the way a real one reaches the ear: a one-millisecond pressure spike,
a burst of expanding gas (noise whose top end dies first), a low thump, the action cycling,
and the echo from the surroundings.
"""
import os
import subprocess
import wave
import zlib

import numpy as np

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "RP", "sounds", "guns")


def t(sec):
    return np.arange(int(sec * SR)) / SR


def band(x, lo=None, hi=None, order=2):
    """zero-phase butterworth-shaped filter"""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.ones_like(f)
    if lo:
        g *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * order))
    if hi:
        g *= 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def norm(x, peak=1.0):
    return x * (peak / (np.max(np.abs(x)) + 1e-9))


def put(dst, src, at=0.0, gain=1.0):
    i = int(at * SR)
    n = min(len(src), len(dst) - i)
    if n > 0:
        dst[i:i + n] += src[:n] * gain
    return dst


def conv(x, ir):
    n = len(x) + len(ir) - 1
    m = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:n]


def blast(rng, dur, tau, bright, dark):
    """gas burst: noise split into bands, the higher the band the faster it dies"""
    x = t(dur)
    edges = np.geomspace(dark, bright, 9)
    out = np.zeros(len(x))
    for i, (lo, hi) in enumerate(zip(edges, edges[1:])):
        k = i / 7
        env = np.exp(-x / (tau * (1.35 - k * 0.95))) * (1 - np.exp(-x / 0.0004))
        out += norm(band(rng.standard_normal(len(x)), lo, hi, 3)) * env * (1.0 - 0.3 * k)
    return norm(out)


def thump(f0, f1, tau, dur=0.5):
    x = t(dur)
    f = f1 + (f0 - f1) * np.exp(-x / 0.028)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x / tau) * (1 - np.exp(-x / 0.0012))


def crack(rng, width=0.0009):
    """N-shaped shock wave plus a few milliseconds of hiss"""
    x = t(0.03)
    n = np.where(x < width, 1 - 2 * x / width, 0.0)
    return norm(n * 1.2 + band(rng.standard_normal(len(x)), 2500, 15000) * np.exp(-x / 0.0035) * 0.35)


def metal(rng, freqs, tau, dur=0.25, noise=0.5, ntau=0.004):
    """a struck piece of steel: inharmonic partials and a contact click"""
    x = t(dur)
    out = np.zeros(len(x))
    for f in freqs:
        f *= rng.uniform(0.985, 1.015)
        out += np.sin(2 * np.pi * f * x + rng.uniform(0, 6.28)) * np.exp(-x / (tau * rng.uniform(0.6, 1.3))) * rng.uniform(0.5, 1)
    out = norm(out) + band(rng.standard_normal(len(x)), 1200, 12000) * np.exp(-x / ntau) * noise
    return norm(out * (1 - np.exp(-x / 0.0002)))


def scrape(rng, dur, lo, hi, grain=60):
    """metal or polymer sliding: noise with a rough, uneven envelope"""
    x = t(dur)
    rough = np.interp(x, np.linspace(0, dur, max(4, int(dur * grain))), rng.uniform(0.35, 1, max(4, int(dur * grain))))
    return norm(band(rng.standard_normal(len(x)), lo, hi) * rough * np.sin(np.pi * np.clip(x / dur, 0, 1)) ** 0.6)


def outdoors(rng, dry, wet, decay, dur, pre=0.012):
    """echo from ground, trees and hills"""
    x = t(decay * 3)
    ir = np.zeros(len(x))
    for lo, hi, k in ((120, 500, 1.2), (500, 1600, 0.85), (1600, 5000, 0.45)):
        ir += norm(band(rng.standard_normal(len(x)), lo, hi)) * np.exp(-x / (decay * k)) * (1 - np.exp(-x / 0.02)) * (1.1 - lo / 3200)
    for _ in range(5): # single reflections
        at = rng.uniform(0.02, decay * 1.1)
        put(ir, np.hanning(40), at, 2.0 * np.exp(-at / decay))
    tail = norm(conv(dry, ir))
    out = np.zeros(int(dur * SR))
    put(out, dry)
    put(out, tail, pre, wet)
    return out


def phone(x, cut):
    """phone speakers play almost nothing below 200 Hz: lean the mix towards what they can play"""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    shelf = cut + (1 - cut) / (1 + (240 / np.maximum(f, 1)) ** 3)
    presence = 1 + 1.1 * np.exp(-(np.log2(np.maximum(f, 1) / 1500) / 1.3) ** 2)
    return np.fft.irfft(np.fft.rfft(x) * shelf * presence / (1 + (45 / np.maximum(f, 1)) ** 6), len(x))


def finish(x, drive=1.0, peak=0.97, fade=0.12):
    x = x - np.mean(x)
    if drive > 1:
        x = np.tanh(norm(x) * drive)
    n = min(len(x), int(fade * SR))
    x[-n:] *= np.cos(np.linspace(0, np.pi / 2, n)) ** 2
    return norm(x, peak)


#          len   tau    bright dark  f0   f1  t_tau thump wet decay drive action
SHOTS = {
    "glock17": (0.60, 0.030, 9500, 420, 260, 120, 0.040, 0.50, 0.26, 0.14, 2.2, "slide"),
    "deagle":  (0.95, 0.050, 8000, 260, 210, 78, 0.080, 0.80, 0.34, 0.24, 3.0, "slide"),
    "mp5":     (0.48, 0.026, 8500, 480, 240, 130, 0.034, 0.42, 0.20, 0.10, 2.0, "bolt"),
    "ak47":    (0.70, 0.050, 8800, 260, 200, 84, 0.070, 0.80, 0.30, 0.17, 3.2, "bolt"),
    "m4a1":    (0.62, 0.040, 11000, 340, 230, 104, 0.052, 0.62, 0.28, 0.15, 2.8, "bolt"),
    "m249":    (0.62, 0.044, 9500, 300, 215, 92, 0.060, 0.72, 0.26, 0.14, 3.0, "bolt"),
    "r870":    (1.05, 0.072, 6800, 190, 170, 62, 0.110, 0.95, 0.36, 0.28, 3.6, None),
    "awm":     (1.80, 0.085, 9500, 170, 175, 52, 0.140, 0.95, 0.52, 0.52, 3.8, None),
    "rpg7":    (1.40, 0.160, 5200, 160, 150, 48, 0.170, 0.90, 0.40, 0.36, 3.0, None),
}


def shot(gid, rng):
    dur, tau, bright, dark, f0, f1, tt, low, wet, decay, drive, action = SHOTS[gid]
    dry = np.zeros(int(min(dur, tau * 8 + 0.12) * SR))
    put(dry, blast(rng, len(dry) / SR, tau * rng.uniform(0.94, 1.06), bright, dark), 0.0006, 1.0)
    put(dry, crack(rng), 0, 1.0 if gid != "rpg7" else 0.4)
    k = rng.uniform(0.97, 1.03)
    put(dry, thump(f0 * k, f1 * k, tt), 0.0008, low)
    dry = np.tanh(norm(dry) * drive) # the ear and the microphone both clip
    if action:
        f = (2100, 3350, 4700, 6900) if action == "slide" else (1500, 2600, 3900, 5600)
        put(dry, metal(rng, f, 0.012, 0.08), 0.030 if action == "slide" else 0.024, 0.10)
        put(dry, metal(rng, [v * 0.8 for v in f], 0.016, 0.09), 0.062 if action == "slide" else 0.050, 0.13)
    if gid == "rpg7": # the motor lights up and rushes away
        x = t(1.1)
        rush = band(rng.standard_normal(len(x)), 350, 5000) * (1 - np.exp(-x / 0.04)) * np.exp(-x / 0.34)
        dry = put(np.pad(dry, (0, max(0, len(x) - len(dry)))), norm(rush), 0.05, 0.55)
    return finish(phone(outdoors(rng, dry, wet, decay, dur), 0.34), 1.7, 0.86, dur * 0.3)


def explosion(rng):
    dur = 2.6
    dry = np.zeros(int(1.5 * SR))
    put(dry, blast(rng, 1.4, 0.19, 5000, 70), 0.001, 1.0)
    put(dry, crack(rng, 0.002), 0, 0.8)
    put(dry, thump(120, 38, 0.30, 1.0), 0.002, 1.0)
    dry = np.tanh(norm(dry) * 4)
    for _ in range(46): # rubble coming down
        at = 0.22 + rng.gamma(2.0, 0.22)
        x = t(0.05)
        chip = band(rng.standard_normal(len(x)), rng.uniform(250, 900), rng.uniform(1500, 5000)) * np.exp(-x / rng.uniform(0.004, 0.014))
        put(dry, norm(chip), at, rng.uniform(0.03, 0.14))
    return finish(phone(outdoors(rng, dry, 0.55, 0.62, dur), 0.30), 2.0, 0.86, 0.8)


def seq(dur, *parts):
    out = np.zeros(int(dur * SR))
    for at, gain, x in parts:
        put(out, x, at, gain)
    return out


def room(rng, x, wet=0.16):
    """tiny early reflections so handling noises are not bone dry"""
    ir = norm(band(rng.standard_normal(int(0.09 * SR)), 300, 6000)) * np.exp(-t(0.09) / 0.02)
    return x + norm(conv(x, ir)[:len(x)]) * wet * np.max(np.abs(x))


def handling(rng):
    click = lambda f=1.0, tau=0.010, n=0.6: metal(rng, [1700 * f, 2900 * f, 4300 * f, 6500 * f], tau, 0.12, n)
    clunk = lambda f=1.0, tau=0.022: norm(metal(rng, [420 * f, 760 * f, 1350 * f, 2400 * f], tau, 0.2, 0.7, 0.007) + thump(260 * f, 150 * f, 0.025, 0.2) * 0.7)
    yield "dry", seq(0.18, (0, 0.8, click(1.1, 0.008)), (0.028, 0.35, click(0.8, 0.006)))
    yield "mag_out", seq(0.42, (0, 0.6, click(1.0)), (0.03, 0.45, scrape(rng, 0.17, 700, 5200)), (0.21, 0.35, clunk(1.3, 0.012)))
    yield "mag_in", seq(0.42, (0, 0.40, scrape(rng, 0.13, 600, 4600)), (0.13, 1.0, clunk(0.95)), (0.165, 0.55, click(0.9)))
    yield "charge", seq(0.46, (0, 0.55, scrape(rng, 0.13, 900, 6500, 90)), (0.12, 0.7, clunk(1.25, 0.014)),
                        (0.21, 0.4, scrape(rng, 0.05, 1200, 7000)), (0.25, 1.0, clunk(1.05)), (0.257, 0.6, click(0.85, 0.014)))
    yield "pump", seq(0.50, (0, 0.6, scrape(rng, 0.10, 500, 4800, 90)), (0.09, 0.95, clunk(0.95, 0.016)),
                      (0.21, 0.55, scrape(rng, 0.09, 600, 5200, 90)), (0.295, 1.0, clunk(1.12, 0.018)), (0.30, 0.5, click(0.8)))
    yield "shell", seq(0.32, (0, 0.35, scrape(rng, 0.09, 700, 4000)), (0.085, 0.8, clunk(1.4, 0.010)), (0.11, 0.5, click(1.1, 0.007)))
    yield "bolt", seq(0.85, (0, 0.65, click(0.85)), (0.05, 0.55, scrape(rng, 0.15, 800, 6000, 80)), (0.20, 0.8, clunk(1.15)),
                      (0.42, 0.5, scrape(rng, 0.14, 800, 5600, 80)), (0.56, 0.9, clunk(1.0)), (0.62, 0.6, click(0.75)))
    links = [(0.05 + i * 0.036 + rng.uniform(-0.006, 0.006), rng.uniform(0.25, 0.5), click(rng.uniform(0.9, 1.5), 0.012, 0.3)) for i in range(11)]
    yield "belt", seq(0.75, (0, 0.8, clunk(0.85)), *links, (0.50, 0.9, clunk(0.75, 0.028)))
    yield "rocket_load", seq(0.75, (0, 0.55, scrape(rng, 0.34, 260, 2600, 40)), (0.33, 1.0, clunk(0.55, 0.040)), (0.42, 0.55, click(0.7, 0.014)))
    ting = metal(rng, [3900, 5300, 7400, 9100], 0.045, 0.3, 0.2, 0.001)
    yield "casing", seq(0.5, (0, 0.8, ting), (0.13, 0.5, ting), (0.21, 0.3, ting), (0.26, 0.18, ting))
    x = t(0.09)
    yield "hit", norm(band(rng.standard_normal(len(x)), 500, 3800) * np.exp(-x / 0.010) + np.sin(2 * np.pi * 1150 * x) * np.exp(-x / 0.016) * 0.5)
    x = t(0.30)
    yield "headshot", norm(sum(np.sin(2 * np.pi * f * x) * np.exp(-x / d) * g for f, d, g in ((2350, 0.07, 1), (3560, 0.05, 0.6), (5900, 0.03, 0.35)))
                           + band(rng.standard_normal(len(x)), 900, 7000) * np.exp(-x / 0.006) * 0.8)


def ricochet(rng, f0, f1, dur):
    x = t(dur)
    f = f1 + (f0 - f1) * np.exp(-x / (dur * 0.42))
    wob = 1 + 0.35 * np.sin(2 * np.pi * np.cumsum(26 + 30 * x / dur) / SR)
    whine = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.012 * np.sin(2 * np.pi * 34 * x))) / SR) * wob
    y = whine * np.exp(-x / (dur * 0.33)) * (1 - np.exp(-x / 0.004)) * 0.45
    y += band(rng.standard_normal(len(x)), 1500, 9000) * np.exp(-x / 0.009) * 0.55
    return y


def rocket(rng):
    x = t(0.55)
    return band(rng.standard_normal(len(x)), 180, 3600) * np.sin(np.pi * x / 0.55) ** 0.7 * (1 + 0.3 * np.sin(2 * np.pi * 47 * x))


def write(name, x):
    os.makedirs(OUT, exist_ok=True)
    raw = os.path.join(OUT, name + ".wav")
    with wave.open(raw, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32000).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
                    "-c:a", "libvorbis", "-q:a", "5", os.path.join(OUT, name + ".ogg")], check=True)
    os.remove(raw)


def main():
    seed = lambda s: np.random.default_rng(zlib.crc32(s.encode()))
    for gid in SHOTS:
        for i in (1, 2):
            write(f"shot_{gid}_{i}", shot(gid, seed(f"{gid}{i}")))
    for i in (1, 2):
        write(f"explosion_{i}", explosion(seed(f"boom{i}")))
    rng = seed("handling")
    for name, x in handling(rng):
        write(name, finish(room(rng, x), 1.3, 0.85, 0.03))
    write("ricochet_1", finish(ricochet(seed("r1"), 3300, 1300, 0.55), peak=0.8))
    write("ricochet_2", finish(ricochet(seed("r2"), 2500, 900, 0.7), peak=0.8))
    write("rocket", finish(rocket(seed("rocket")), 1.2, 0.8, 0.05))
    print(f"wrote {len(os.listdir(OUT))} sounds")


if __name__ == "__main__":
    main()
