"""Synthesises every sound of the add-on (nothing is sampled). Needs numpy, scipy and ffmpeg.
Usage: build_sounds.py <output folder>"""
import subprocess
import sys

import numpy as np
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

SR = 44100
rng = np.random.RandomState(96)


def t_(d): return np.arange(int(SR * d)) / SR
def white(n): return rng.uniform(-1, 1, n)
def band(x, lo, hi, order=2): return sosfilt(butter(order, (max(lo, 20), min(hi, SR / 2 - 100)), 'band', fs=SR, output='sos'), x)
def low(x, f, order=2): return sosfilt(butter(order, f, 'low', fs=SR, output='sos'), x)
def high(x, f, order=2): return sosfilt(butter(order, f, 'high', fs=SR, output='sos'), x)
def env(t, attack, decay): return np.clip(t / max(attack, 1e-5), 0, 1) * np.exp(-np.maximum(t - attack, 0) / decay)
def curve(t, points): return np.interp(t, [p[0] for p in points], [p[1] for p in points])


def place(out, x, at, gain=1.0):
    i = int(at * SR)
    n = min(len(x), len(out) - i)
    if n > 0: out[i:i + n] += x[:n] * gain
    return out


def room(x, size=0.9, wet=0.25, dark=3500):
    """Simple reverb: noise tail."""
    t = t_(size)
    tail = low(white(len(t)) * np.exp(-t / (size / 4.5)), dark)
    tail[: int(0.008 * SR)] = 0
    tail /= np.sqrt(np.sum(tail ** 2)) + 1e-9
    y = np.concatenate([x, np.zeros(len(t))])
    return y + wet * fftconvolve(x, tail)[: len(y)] if len(fftconvolve(x, tail)) >= len(y) else y + wet * np.pad(fftconvolve(x, tail), (0, 1))[: len(y)]


def finish(x, peak=0.92, fade=0.03):
    x = high(x, 28)
    n = int(fade * SR)
    x[-n:] *= np.linspace(1, 0, n)
    return x / (np.max(np.abs(x)) + 1e-9) * peak


# --------------------------------------------------------------------------- rifle
def gun_shot():
    t = t_(0.75)
    k = rng.uniform(0.94, 1.06)
    crack = high(white(len(t)), 1400) * env(t, 0.0004, 0.010 * k) * 1.5
    blast = low(white(len(t)), 1100 * k) * env(t, 0.0012, 0.050) * 2.4
    sweep = 2 * np.pi * np.cumsum(48 + 135 * k * np.exp(-t / 0.022)) / SR
    thump = np.sin(sweep) * env(t, 0.001, 0.075) * 1.5
    x = np.tanh(1.9 * (crack + blast + thump))
    tail = band(white(len(t)), 180, 2300) * env(t, 0.02, 0.16) * 0.17
    x = x + tail
    for d, g in ((0.043, 0.20), (0.081, 0.13), (0.137, 0.08)):
        x = place(x, low(x.copy(), 2400), d * k, g)
    bolt = click(0.05, (2600, 3900, 5200), 0.006) * 0.16
    return finish(place(x, bolt, 0.052), 0.95)


def click(d, tones, decay, noise=0.6):
    t = t_(d)
    x = sum(np.sin(2 * np.pi * f * rng.uniform(0.97, 1.03) * t + rng.uniform(0, 6)) * np.exp(-t / (decay * rng.uniform(0.7, 1.5))) / (1 + i * 0.4) for i, f in enumerate(tones))
    return x + noise * high(white(len(t)), 2500) * np.exp(-t / (decay * 0.5))


def scrape(d, lo, hi):
    t = t_(d)
    return band(white(len(t)), lo, hi) * np.sin(np.pi * t / d) ** 0.8 * (0.7 + 0.3 * np.sin(2 * np.pi * 95 * t))


def gun_reload():
    x = np.zeros(int(1.8 * SR))
    place(x, click(0.07, (1700, 2900, 4300), 0.010), 0.16, 0.45)            # release catch
    place(x, scrape(0.16, 900, 4200), 0.20, 0.28)                           # magazine slides out
    place(x, click(0.10, (620, 1250, 2100), 0.020), 0.36, 0.28)
    place(x, scrape(0.13, 1000, 4600), 0.86, 0.32)                          # new one goes in
    place(x, click(0.12, (540, 1350, 2500, 3900), 0.022), 0.985, 0.95)
    place(x, scrape(0.10, 1300, 5200), 1.33, 0.34)                          # bolt back and forward
    place(x, click(0.09, (1500, 2700, 4600), 0.013), 1.42, 0.6)
    place(x, click(0.13, (900, 2100, 3600, 5600), 0.020), 1.53, 1.0)
    return finish(room(x, 0.35, 0.10)[: len(x)], 0.8)


# --------------------------------------------------------------------------- voice
def voice(t, pitch, loud, vowel, rough=0.0, breath=0.12, drive=1.5):
    """Throat + mouth model. pitch/loud are curves, vowel is a list of (time, (f1, f2, f3, f4))."""
    n = len(t)
    wobble = low(white(n), 22) * 14
    f0 = pitch * (1 + 0.012 * wobble + rough * 0.05 * low(white(n), 90) * 5)
    phase = np.cumsum(f0) / SR
    saw = 2 * (phase % 1) - 1
    pulse = np.where(phase % 1 < 0.62, np.sin(np.pi * (phase % 1) / 0.62) ** 2, 0) - 0.31
    src = 0.55 * saw + 1.1 * pulse
    if rough:                                                               # growl: every second pulse weaker, fast beating
        src = src * (1 - rough * 0.55 * ((phase / 2) % 1 < 0.5)) * (1 - rough * 0.45 * (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(58 + 16 * low(white(n), 7) * 4) / SR)))
    src = high(src, 90) * loud + breath * white(n) * loud ** 0.7
    out = np.zeros(n)
    hop, size = 512, 2048
    window = np.hanning(size)
    pad = np.concatenate([src, np.zeros(size)])
    times = [v[0] for v in vowel]
    res = np.zeros(n + 3 * size)
    for i in range(0, n, hop):
        fs = [np.interp(i / SR, times, [v[1][k] for v in vowel]) for k in range(4)]
        frame = pad[i:i + size] * window
        if not frame.any(): continue
        freq = np.fft.rfftfreq(size * 2, 1 / SR)
        gain = sum(g / (1 + ((freq - f) / (bw / 2)) ** 2) for f, bw, g in zip(fs, (110, 150, 230, 320), (1.0, 0.72, 0.42, 0.26)))
        gain = gain + 0.02
        y = np.fft.irfft(np.fft.rfft(frame, size * 2) * gain)
        res[i:i + size * 2] += y * hop / size * 2
    out = res[:n]
    out = out / (np.max(np.abs(out)) + 1e-9)
    return np.tanh(drive * out) / np.tanh(drive)


AH, UH, OO, EE = (820, 1350, 2700, 3700), (600, 1150, 2450, 3500), (380, 880, 2300, 3300), (420, 1900, 2700, 3600)


def sob(d=1.9, base=250.0):
    """Shaky breath in, then a few falling whimpers."""
    t = t_(d)
    pitch, loud = np.full(len(t), base), np.zeros(len(t))
    at = 0.30
    while at < d - 0.35:
        long = rng.uniform(0.16, 0.34)
        k = (t >= at) & (t < at + long)
        s = (t[k] - at) / long
        loud[k] = np.sin(np.pi * s ** 0.6) * rng.uniform(0.6, 1.0) * (1 - 0.45 * at / d)
        pitch[k] = base * rng.uniform(1.0, 1.35) * (1.12 - 0.34 * s) * (1 + 0.03 * np.sin(2 * np.pi * 7 * s * long))
        at += long + rng.uniform(0.03, 0.14)
    x = voice(t, pitch, loud, [(0, UH), (d * 0.5, OO), (d, UH)], rough=0.15, breath=0.20)
    inhale = band(white(int(0.28 * SR)), 700, 3200) * np.sin(np.linspace(0, np.pi, int(0.28 * SR))) ** 2
    return place(x, inhale, 0.02, 0.16)


def scream(d=1.6, base=780.0, start=0.05, sag=0.82):
    t = t_(d)
    pitch = curve(t, [(0, base * 0.62), (start + 0.08, base), (d * 0.45, base * 1.16), (d * 0.8, base * 1.02), (d, base * sag)])
    pitch = pitch * (1 + 0.035 * np.sin(2 * np.pi * 6.3 * t) + 0.02 * np.sin(2 * np.pi * 11 * t))
    loud = curve(t, [(0, 0), (start, 1), (d * 0.82, 0.95), (d, 0)])
    a = voice(t, pitch, loud, [(0, UH), (0.12, AH), (d, AH)], rough=0.8, breath=0.30, drive=3.2)
    b = voice(t, pitch * 0.503, loud, [(0, OO), (0.15, UH), (d, AH)], rough=1.0, breath=0.10, drive=3.5)
    c = band(white(len(t)), 2200, 6500) * loud * (0.6 + 0.4 * np.sin(2 * np.pi * 71 * t))
    return 0.75 * a + 0.55 * b + 0.16 * c


def scp_cry(): return finish(room(sob(rng.uniform(1.7, 2.3), rng.uniform(225, 275)), 0.9, 0.35, 2600), 0.6)
def scp_scream(): return finish(room(scream(rng.uniform(1.25, 1.7), rng.uniform(700, 860)), 1.1, 0.45, 4200), 0.95)


def scp_hurt(): return finish(room(scream(rng.uniform(0.34, 0.46), rng.uniform(820, 980), 0.02, 0.7), 0.5, 0.25, 3800), 0.85)


def scp_panic():
    """Six seconds: sobbing that turns into wailing behind its hands, then the scream."""
    x = np.zeros(int(6.0 * SR))
    place(x, sob(2.2, 255), 0.10, 0.40)
    place(x, sob(1.6, 300), 2.05, 0.55)
    t = t_(1.75)
    wail = voice(t, curve(t, [(0, 260), (0.5, 380), (1.1, 430), (1.75, 640)]) * (1 + 0.05 * np.sin(2 * np.pi * 7.5 * t)), curve(t, [(0, 0), (0.25, 0.7), (1.5, 1), (1.75, 0.6)]),
                 [(0, OO), (0.8, UH), (1.75, AH)], rough=0.45, breath=0.18, drive=2.2)
    place(x, wail, 3.15, 0.62)
    place(x, scream(1.3, 820, 0.04, 0.9), 4.72, 1.0)
    return finish(room(x, 0.8, 0.35, 3600)[: len(x)], 0.95, 0.05)


def scp_sting():
    """What the unlucky player hears the moment the face is seen."""
    d = 2.6
    t = t_(d)
    swell = band(white(len(t)), 300, 5000) * np.where(t < 0.55, (t / 0.55) ** 4, np.exp(-(t - 0.55) / 0.10)) * 0.5
    after = np.maximum(t - 0.55, 0)
    boom = np.sin(2 * np.pi * np.cumsum(34 + 60 * np.exp(-after / 0.07)) / SR) * (t >= 0.55) * np.exp(-after / 0.55) * 1.3
    strings = sum(np.sin(2 * np.pi * f * t * (1 + 0.0009 * i) + 2.2 * np.sin(2 * np.pi * (5 + i * 0.37) * t)) / (1 + 0.15 * i) for i, f in enumerate((932, 988, 1047, 1109, 1397, 1480)))
    strings = strings * np.where(t < 0.55, 0, np.exp(-after / 0.75)) * (0.75 + 0.25 * np.sin(2 * np.pi * 13 * t)) * 0.13
    return finish(room(np.tanh(1.3 * (swell + boom + strings)), 1.2, 0.35, 5000)[: int(3.2 * SR)], 0.9, 0.3)


def smash():
    t = t_(0.8)
    x = np.sin(2 * np.pi * np.cumsum(52 + 90 * np.exp(-t / 0.03)) / SR) * env(t, 0.002, 0.09) * 1.5 + low(white(len(t)), 700) * env(t, 0.002, 0.07) * 2
    for _ in range(26):                                                      # falling rubble
        at = 0.03 + rng.exponential(0.16)
        if at < 0.7:
            n = int(rng.uniform(0.008, 0.035) * SR)
            f = rng.uniform(300, 2600)
            place(x, band(white(n), f, f * 2.2) * np.exp(-np.arange(n) / (n / 4)), at, rng.uniform(0.3, 1.1) * np.exp(-at / 0.45))
    return finish(np.tanh(1.5 * x), 0.9, 0.08)


def bare_step():
    t = t_(0.2)
    x = np.sin(2 * np.pi * np.cumsum(60 + 70 * np.exp(-t / 0.015)) / SR) * env(t, 0.002, 0.035) + band(white(len(t)), 250, 1800) * env(t, 0.002, 0.018) * 0.8
    return finish(x, 0.7, 0.03)


SOUNDS = {'gun_shot': (gun_shot, 3), 'gun_reload': (gun_reload, 1), 'scp096_cry': (scp_cry, 3), 'scp096_panic': (scp_panic, 1),
          'scp096_scream': (scp_scream, 3), 'scp096_hurt': (scp_hurt, 2), 'scp096_sting': (scp_sting, 1), 'scp096_smash': (smash, 2), 'scp096_step': (bare_step, 2)}

if __name__ == '__main__':
    out = sys.argv[1]
    for name, (make, count) in SOUNDS.items():
        for i in range(count):
            x = make()
            path = f'{out}/{name}{i + 1 if count > 1 else ""}.ogg'
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libvorbis', '-q:a', '4',
                            '-map_metadata', '-1', '-fflags', '+bitexact', '-flags:a', '+bitexact', path], input=x.astype(np.float32).tobytes(), check=True)
            print(f'{path.split("/")[-1]:24s} {len(x) / SR:.2f}s  loudness {20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9):.1f} dB')
