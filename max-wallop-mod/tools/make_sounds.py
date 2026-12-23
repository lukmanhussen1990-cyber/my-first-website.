"""Every sound in the add-on, synthesised from noise and sine waves, then saved as OGG."""
import json
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

RP = Path(__file__).resolve().parent.parent / "resource_pack"
SR = 44100
rng = np.random.default_rng(12)


def t(sec):
    return np.arange(int(SR * sec)) / SR


def noise(sec):
    return rng.uniform(-1, 1, int(SR * sec))


def band(x, lo, hi, soft=0.35):
    """Smooth band-pass in the frequency domain."""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    lf = np.log2(np.maximum(f, 1))
    up = 1 / (1 + np.exp(-(lf - np.log2(lo)) / (soft * 0.5)))
    down = 1 / (1 + np.exp((lf - np.log2(hi)) / (soft * 0.5)))
    return np.fft.irfft(np.fft.rfft(x) * up * down, len(x))


def sweep(x, lo0, hi0, lo1, hi1, blocks=24):
    """Band-pass whose range glides over time (overlapping windows)."""
    n, out = len(x), np.zeros(len(x))
    hop = n // blocks + 1
    win = np.hanning(hop * 2)
    for i in range(-1, blocks):
        a, b = max(0, i * hop), min(n, i * hop + hop * 2)
        k = min(1, max(0, (i + 1) / blocks))
        seg = band(x[a:b], lo0 * (lo1 / lo0) ** k, hi0 * (hi1 / hi0) ** k)
        out[a:b] += seg * win[a - i * hop:b - i * hop]
    return out


def tone(sec, f0, f1, curve=1.0):
    """Sine that glides from f0 to f1."""
    k = np.linspace(0, 1, int(SR * sec)) ** curve
    return np.sin(2 * np.pi * np.cumsum(f0 * (f1 / f0) ** k) / SR)


def env(sec, attack, decay, power=1.0):
    x = t(sec)
    e = np.minimum(1, x / max(attack, 1e-4)) * np.exp(-np.maximum(0, x - attack) / decay)
    return e ** power


def norm(x):
    m = np.abs(x).max()
    return x / m if m else x


def drive(x, k):
    return np.tanh(x * k) / np.tanh(k)


def for_phones(x):
    """Phone speakers lose deep bass, so move weight into the range they can play."""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    gain = np.interp(np.log2(np.maximum(f, 20)), np.log2([20, 60, 110, 180, 320, 900, 3200, 6000, 12000, 20000]),
                     [0.16, 0.30, 0.46, 1.0, 2.1, 2.5, 2.3, 1.7, 1.2, 0.8])
    return drive(norm(np.fft.irfft(np.fft.rfft(x) * gain, len(x))), 1.9)


def mixdown(*parts, length=None):
    """parts: (signal, start seconds, gain)"""
    n = int(SR * length) if length else max(int(SR * s) + len(x) for x, s, _ in parts)
    out = np.zeros(n)
    for x, s, g in parts:
        a = int(SR * s)
        x = x[:n - a]
        out[a:a + len(x)] += x * g
    return out


def room(x, size=0.35, wet=0.22, tail=0.5):
    """Short diffuse echo, so hits sound like they happen outdoors."""
    n = int(SR * tail)
    ir = rng.normal(0, 1, n) * np.exp(-np.arange(n) / SR / (size * 0.32))
    ir = band(ir, 180, 5200)
    ir /= np.sqrt((ir ** 2).sum())
    m = len(x) + n
    wetsig = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)
    dry = np.concatenate([x, np.zeros(n)])
    return dry + wetsig * wet


def rubble(sec, density, lo=900, hi=5200, fall=0.5):
    """Loose stones: many tiny clicks that thin out."""
    out = np.zeros(int(SR * sec))
    for _ in range(int(density * sec)):
        at = rng.power(1.0) * sec
        at = sec * (1 - (1 - at / sec) ** (1 / (fall + 1e-3))) if fall != 1 else at
        ln = rng.uniform(0.004, 0.03)
        f = rng.uniform(lo, hi)
        c = np.sin(2 * np.pi * f * t(ln)) * np.exp(-t(ln) / (ln * 0.25)) * 0.5
        c += band(noise(ln), lo, hi)[:len(c)] * np.exp(-t(ln) / (ln * 0.3))
        a = int(at * SR)
        c = c[:max(0, len(out) - a)]
        out[a:a + len(c)] += c * rng.uniform(0.15, 1) * (1 - at / sec) ** 1.2
    return out


# ------------------------------------------------------------------ building blocks
def whoosh(sec, lo, hi, peak=0.45):
    x = np.linspace(0, 1, int(SR * sec))
    shape = np.where(x < peak, (x / peak) ** 2.2, np.exp(-(x - peak) * 6.5))
    return norm(sweep(noise(sec), lo, lo * 3, hi, hi * 2.6) * shape)


def thump(sec, f0, f1, decay):
    return tone(sec, f0, f1, 0.35) * env(sec, 0.002, decay)


def crackle(sec, lo, hi, decay):
    return norm(band(noise(sec), lo, hi)) * env(sec, 0.0008, decay)


def hit(weight, seed_pitch=1.0):
    """weight 0..1: jab to haymaker."""
    p = seed_pitch
    return room(drive(mixdown(
        (thump(0.30 + 0.25 * weight, 190 * p, 52 * p, 0.07 + 0.07 * weight), 0.0, 1.0),
        (crackle(0.12, 900 * p, 6500, 0.013), 0.0, 0.55),
        (crackle(0.20, 220 * p, 1500 * p, 0.035), 0.002, 0.75),
        (norm(tone(0.10, 820 * p, 480 * p)) * env(0.10, 0.001, 0.02), 0.0, 0.14),   # glove plates
        (thump(0.55, 78 * p, 34 * p, 0.17), 0.006, 0.55 * weight),
        length=0.40 + 0.40 * weight), 1.5 + weight), wet=0.10 + 0.14 * weight, tail=0.25 + 0.35 * weight)


def charge():
    n = 1.62
    x = t(n)
    k = x / n
    hum = sum(np.sin(2 * np.pi * np.cumsum(f * (1 + 1.6 * k ** 1.7)) / SR) * g
              for f, g in ((58, 0.8), (87, 0.5), (116.6, 0.36), (175, 0.22), (351, 0.10)))
    pulse = 0.62 + 0.38 * np.sin(2 * np.pi * np.cumsum(4 + 15 * k ** 2) / SR)
    wind = sweep(noise(n), 220, 700, 1200, 5200)
    grit = rubble(n, 60, 700, 2600, 0.8)[::-1]
    body = hum * pulse * k ** 1.15 + norm(wind) * 0.55 * k ** 2.1 + norm(grit) * 0.16 * k
    return drive(norm(body) * np.minimum(1, (n - x) / 0.03), 1.6)


def blast():
    """The All-Effort strike: a held breath, the crack, the boom, and air tearing away."""
    boom = mixdown((thump(1.5, 96, 24, 0.42), 0, 1.0), (thump(0.9, 160, 38, 0.16), 0, 0.8),
                   (norm(band(noise(1.9), 28, 190)) * env(1.9, 0.004, 0.50), 0, 0.95))
    tear = norm(sweep(noise(2.2), 700, 6500, 110, 900)) * env(2.2, 0.03, 0.55)
    return room(drive(mixdown((crackle(0.10, 1400, 11000, 0.012), 0.0, 0.85), (crackle(0.35, 240, 2600, 0.07), 0.0, 0.9),
                              (boom, 0.004, 1.15), (tear, 0.03, 0.60), (norm(rubble(2.4, 70, 500, 3400, 0.6)), 0.22, 0.20),
                              length=2.7), 2.1), size=0.9, wet=0.30, tail=1.1)


def slam():
    return room(drive(mixdown((thump(0.9, 120, 27, 0.24), 0, 1.1), (crackle(0.5, 160, 2100, 0.085), 0, 0.95),
                              (norm(band(noise(1.1), 35, 240)) * env(1.1, 0.003, 0.26), 0, 0.8),
                              (norm(rubble(1.5, 110, 600, 4200, 0.55)), 0.07, 0.34), length=1.7), 1.9),
                size=0.6, wet=0.22, tail=0.6)


def smash():
    """A body or fist going through a wall."""
    return room(drive(mixdown((crackle(0.4, 260, 3800, 0.06), 0, 1.0), (thump(0.4, 150, 45, 0.09), 0, 0.8),
                              (norm(rubble(0.9, 120, 800, 5000, 0.5)), 0.03, 0.45), length=1.0), 1.7), wet=0.16, tail=0.35)


def equip():
    lock = lambda f: norm(tone(0.12, f, f * 0.94)) * env(0.12, 0.001, 0.022) + crackle(0.12, 1800, 9000, 0.008) * 0.8
    return room(mixdown((crackle(0.16, 500, 2600, 0.04), 0, 0.35), (lock(1350), 0.10, 0.8), (lock(980), 0.21, 1.0),
                        (norm(tone(0.42, 180, 720, 1.5)) * env(0.42, 0.22, 0.08), 0.20, 0.30), length=0.75), wet=0.14, tail=0.3)


def ready():
    return room(mixdown((norm(tone(0.5, 659, 659)) * env(0.5, 0.004, 0.11), 0, 0.6),
                        (norm(tone(0.6, 988, 988)) * env(0.6, 0.004, 0.15), 0.09, 0.7),
                        (norm(tone(0.6, 1976, 1976)) * env(0.6, 0.004, 0.08), 0.09, 0.15), length=0.8), wet=0.18, tail=0.4)


SOUNDS = {
    # event: (files, volume, minimum distance, maximum distance)
    "wallop.whoosh": ([lambda: whoosh(0.22, 420, 1500), lambda: whoosh(0.24, 360, 1300), lambda: whoosh(0.20, 500, 1750)], 0.55, 3, 24),
    "wallop.dash": ([lambda: mixdown((whoosh(0.62, 240, 1150, 0.22), 0, 1.0), (thump(0.3, 120, 50, 0.08), 0, 0.55))], 0.8, 4, 32),
    "wallop.jab": ([lambda: hit(0.10, 1.18), lambda: hit(0.14, 1.04), lambda: hit(0.10, 1.32), lambda: hit(0.16, 0.95)], 0.62, 4, 28),
    "wallop.punch": ([lambda: hit(0.70, 1.0), lambda: hit(0.78, 0.92), lambda: hit(0.70, 1.09)], 0.95, 6, 40),
    "wallop.heavy": ([lambda: hit(1.0, 0.80), lambda: mixdown((hit(1.0, 0.76), 0, 1.0), (smash(), 0.02, 0.35))], 1.0, 8, 56),
    "wallop.smash": ([smash, smash], 0.9, 6, 44),
    "wallop.slam": ([slam], 1.0, 10, 64),
    "wallop.charge": ([charge], 0.9, 6, 40),
    "wallop.blast": ([blast], 1.0, 16, 96),
    "wallop.equip": ([equip], 0.7, 3, 16),
    "wallop.ready": ([ready], 0.5, 3, 12),
}


def main():
    folder = RP / "sounds/wallop"
    folder.mkdir(parents=True, exist_ok=True)
    defs, report = {}, []
    for event, (makers, vol, near, far) in SOUNDS.items():
        files = []
        for i, make in enumerate(makers):
            x = make()
            x = band(for_phones(x), 24, 15500)
            n = min(len(x), int(0.012 * SR))
            x[-n:] *= np.linspace(1, 0, n)
            quiet = np.nonzero(np.abs(x) > 0.0016 * np.abs(x).max())[0][-1]        # drop the silent end
            x = norm(x[:quiet + 1]) * 0.82
            stem = event.split(".")[1] + (str(i + 1) if len(makers) > 1 else "")
            with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
                with wave.open(tmp.name, "wb") as w:
                    w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
                    w.writeframes((x * 32767).astype("<i2").tobytes())
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp.name, "-c:a", "libvorbis", "-q:a", "4",
                                "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
                                str(folder / f"{stem}.ogg")], check=True)
            files.append({"name": f"sounds/wallop/{stem}", "volume": vol})
            report.append(f"{stem} {len(x) / SR:.2f}s")
        defs[event] = {"category": "player", "min_distance": float(near), "max_distance": float(far), "sounds": files}
    (RP / "sounds/sound_definitions.json").write_text(json.dumps(
        {"format_version": "1.20.20", "sound_definitions": defs}, indent=1))
    print(", ".join(report))


if __name__ == "__main__":
    main()
