"""Synthesised sound design for the short (no external samples, no credits).
Writes assets/audio/bed.wav (everything except the voice) and mix.wav (voice + bed)."""
import json, wave, numpy as np

SR = 44100
END = 54.0
N = int(END * SR)
rng = np.random.default_rng(7)
T = np.arange(N) / SR
bed = np.zeros((N, 2))
hits = np.zeros((N, 2))  # not ducked under the voice


def fft_filter(x, lo=None, hi=None, order=2):
    n = len(x)
    X = np.fft.rfft(x)
    fr = np.fft.rfftfreq(n, 1 / SR)
    g = np.ones_like(fr)
    if hi:
        g *= 1 / np.sqrt(1 + (fr / hi) ** (2 * order))
    if lo:
        g *= 1 / np.sqrt(1 + (lo / np.maximum(fr, 1e-3)) ** (2 * order))
    return np.fft.irfft(X * g, n)


def norm(x):
    m = np.max(np.abs(x)) or 1
    return x / m


def reverb(x, secs=1.8, mix=0.35, damp=3000):
    n = int(secs * SR)
    ir = rng.normal(0, 1, n) * np.exp(-np.linspace(0, 7, n))
    ir = fft_filter(ir, hi=damp)
    ir /= np.sqrt(np.sum(ir ** 2))
    L = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)
    out = np.zeros(L)
    out[:len(x)] += x * (1 - mix)
    out += y * mix
    return out


def add(sig, start, gain=1.0, pan=0.0, target=None):
    target = bed if target is None else target
    s = int(start * SR)
    if s >= N:
        return
    sig = sig[:N - s]
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    target[s:s + len(sig), 0] += sig * gain * l * 1.414
    target[s:s + len(sig), 1] += sig * gain * r * 1.414


def ramp(points):
    """piecewise-linear gain envelope over the whole film: [(t, g), ...]"""
    ts, gs = zip(*points)
    return np.interp(T, ts, gs)


# ---------------- beds ----------------
# horror drone
dr = np.zeros(N)
for fq, a in [(41.2, 1.0), (55.0, 0.8), (58.3, 0.35), (82.4, 0.45), (110.0, 0.18)]:
    dr += a * np.sin(2 * np.pi * fq * T + 0.6 * np.sin(2 * np.pi * 0.07 * T * fq / 41))
dr *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.11 * T)
air = fft_filter(rng.normal(0, 1, N), lo=60, hi=380)
dr = norm(dr) * 0.8 + norm(air) * 0.35
drone_env = ramp([(0, .55), (3.6, .55), (4.5, .8), (6, .7), (8.7, .45), (14.3, .45), (16.2, .7), (19.5, .85), (21.4, .8),
                  (28, .9), (30, .7), (38.2, .8), (38.9, 1.2), (42.6, 1.0), (47.4, 1.0), (49.0, 1.35), (53.5, 1.4), (53.6, 0), (54, 0)])
add(dr * drone_env, 0, 0.16)

# road hum (moving) and idle engine
brown = np.cumsum(rng.normal(0, 1, N))
brown -= np.convolve(brown, np.ones(4410) / 4410, mode='same')
road = norm(fft_filter(brown, lo=25, hi=170)) * 0.9 + norm(fft_filter(rng.normal(0, 1, N), lo=300, hi=900)) * 0.12
eng = np.sin(2 * np.pi * (38 + 1.5 * np.sin(2 * np.pi * 0.3 * T)) * T) + 0.5 * np.sin(2 * np.pi * 76 * T)
moving = ramp([(0, 1), (15.9, 1), (16.5, 0), (19.5, 0), (20.3, 1), (30.2, 1), (31.0, 0), (54, 0)])
idle = ramp([(0, 0), (15.9, 0), (16.5, 1), (19.5, 1), (20.3, 0), (30.2, 0), (31.0, 1), (53.55, 1), (53.6, 0), (54, 0)])
add(road * moving, 0, 0.30)
add(norm(eng) * (0.5 * moving + 0.35 * idle), 0, 0.10)

# crickets + night air
cr = np.zeros(N)
for k in range(7):
    fc = rng.uniform(3900, 5200)
    rate = rng.uniform(28, 38)
    per = rng.uniform(0.45, 0.95)
    car = np.sin(2 * np.pi * fc * T)
    puls = (np.sin(2 * np.pi * rate * T) > 0.2).astype(float)
    chirp_gate = ((T + rng.uniform(0, 1)) % per) < 0.11
    c = car * puls * chirp_gate
    cr += fft_filter(c, hi=6000) * rng.uniform(0.4, 1)
night = fft_filter(rng.normal(0, 1, N), lo=1800, hi=7000) * 0.25
outside = ramp([(0, .18), (16.0, .18), (16.3, 1), (19.5, 1), (19.7, .18), (30.0, .18), (30.3, .9), (34.3, .7),
                (35.3, .7), (35.45, 1), (53.55, 1), (53.6, 0), (54, 0)])
crl = norm(cr) * 0.8 + norm(night) * 0.25
bed[:, 0] += crl * outside * 0.085
bed[:, 1] += np.roll(crl, 1800) * outside * 0.085

# muffled party music in the car during the flashback
mus = np.zeros(N)
bpm = 102
beat = 60 / bpm
for i in range(int((14.4 - 8.75) / beat) + 1):
    tb = 8.75 + i * beat
    n = int(0.16 * SR)
    tt = np.arange(n) / SR
    kick = np.sin(2 * np.pi * (60 * np.exp(-tt * 18) + 42) * tt) * np.exp(-tt * 22)
    s = int(tb * SR)
    mus[s:s + n] += kick[:max(0, min(n, N - s))]
    # off-beat bass
    nb = int(beat * 0.45 * SR)
    tb2 = np.arange(nb) / SR
    note = [55, 55, 65.4, 49][i % 4]
    bass = np.sign(np.sin(2 * np.pi * note * tb2)) * np.exp(-tb2 * 6)
    s2 = int((tb + beat / 2) * SR)
    mus[s2:s2 + nb] += 0.35 * bass[:max(0, min(nb, N - s2))]
mus = fft_filter(mus, hi=320) * ramp([(0, 0), (8.75, 0), (9.0, 1), (13.8, 1), (14.4, 0), (54, 0)])
add(norm(mus), 0, 0.22)


# ---------------- one-shots ----------------
def env(n, a=0.005, decay=6.0):
    tt = np.arange(n) / SR
    e = np.exp(-tt * decay)
    na = max(1, int(a * SR))
    e[:na] *= np.linspace(0, 1, na)
    return e


def boom(big=1.0):
    n = int(2.6 * SR)
    tt = np.arange(n) / SR
    sweep = np.sin(2 * np.pi * np.cumsum(38 + 90 * np.exp(-tt * 5)) / SR) * np.exp(-tt * 1.6)
    crack = fft_filter(rng.normal(0, 1, n), hi=900) * np.exp(-tt * 12)
    metal = sum(a * np.sin(2 * np.pi * fq * tt) * np.exp(-tt * d) for fq, a, d in [(523, .3, 3), (1311, .22, 4), (2290, .15, 5), (3170, .1, 6)])
    x = norm(sweep) * 1.0 + norm(crack) * 0.5 * big + metal * 0.5 * big
    return norm(reverb(x, 2.2, 0.35))


def whoosh(d=0.7):
    n = int(d * SR)
    x = rng.normal(0, 1, n)
    tt = np.linspace(0, 1, n)
    y = np.zeros(n)
    seg = 2048
    for i in range(0, n, seg):
        c = 300 + 2400 * tt[i] ** 1.5
        y[i:i + seg] = fft_filter(x[i:i + seg], lo=c * 0.6, hi=c * 1.6)
    return norm(y * np.sin(np.pi * tt) ** 2)


def tick(low=False):
    n = int(0.03 * SR)
    x = fft_filter(rng.normal(0, 1, n), lo=900 if low else 1800, hi=2600 if low else 4200) * env(n, 0.0005, 160)
    return norm(x)


def heartbeat():
    n = int(0.5 * SR)
    tt = np.arange(n) / SR
    th = lambda d: np.sin(2 * np.pi * 52 * (tt - d)) * np.exp(-np.maximum(tt - d, 0) * 16) * (tt >= d)
    return norm(th(0) + 0.7 * th(0.2))


def chime():
    n = int(1.2 * SR)
    tt = np.arange(n) / SR
    a = np.sin(2 * np.pi * 1318.5 * tt) * np.exp(-tt * 5)
    b = np.sin(2 * np.pi * 1975.5 * (tt - 0.13)) * np.exp(-np.maximum(tt - 0.13, 0) * 5) * (tt >= 0.13)
    return norm(reverb(a + b, 1.2, 0.3))


def screech(d=1.35):
    n = int(d * SR)
    tt = np.arange(n) / SR
    tone = np.sin(2 * np.pi * np.cumsum(1250 + 260 * tt + 40 * np.sin(2 * np.pi * 9 * tt)) / SR)
    nz = fft_filter(rng.normal(0, 1, n), lo=1200, hi=3400)
    e = np.minimum(1, tt / 0.06) * np.minimum(1, (d - tt) / 0.35)
    return norm((0.55 * tone + 0.8 * norm(nz)) * e)


def door():
    n = int(0.5 * SR)
    tt = np.arange(n) / SR
    click = fft_filter(rng.normal(0, 1, n), lo=1500, hi=5000) * np.exp(-tt * 140)
    thunk = np.sin(2 * np.pi * 85 * tt) * np.exp(-tt * 28) * (tt >= 0.11)
    rattle = fft_filter(rng.normal(0, 1, n), lo=300, hi=1200) * np.exp(-np.maximum(tt - 0.11, 0) * 20) * (tt >= 0.11)
    return norm(0.6 * click + thunk + 0.3 * rattle)


def glitch(d=1.6):
    n = int(d * SR)
    y = np.zeros(n)
    i = 0
    while i < n:
        L = int(rng.uniform(0.02, 0.07) * SR)
        if rng.random() < 0.55:
            fq = rng.uniform(70, 260)
            tt = np.arange(min(L, n - i)) / SR
            y[i:i + len(tt)] = np.sign(np.sin(2 * np.pi * fq * tt)) * rng.uniform(0.3, 1)
        i += L
    return norm(np.round(y * 6) / 6)


def riser(d=1.6):
    n = int(d * SR)
    tt = np.arange(n) / SR
    tone = np.sin(2 * np.pi * np.cumsum(180 + 700 * (tt / d) ** 2) / SR)
    nz = fft_filter(rng.normal(0, 1, n), lo=400, hi=6000)
    return norm((0.6 * tone + 0.5 * norm(nz)) * (tt / d) ** 2.2)


add(whoosh(), 8.45, 0.30)
add(whoosh(), 44.6, 0.30)
add(chime(), 15.05, 0.20)
add(chime(), 38.45, 0.20)
for k in range(9):  # hazard relay
    t0 = 16.25 + k / 1.35
    if t0 < 19.55:
        add(tick(), t0, 0.22, -0.2)
        if t0 + 0.333 < 19.55:
            add(tick(True), t0 + 0.333, 0.18, -0.2)
for k in range(3):
    add(heartbeat(), 19.6 + k * 0.85, 0.35)
for k in range(7):
    add(heartbeat(), 40.6 + k * 0.62, 0.3 + k * 0.03)
add(screech(), 28.35, 0.20, 0.3)
add(screech(0.6), 30.0, 0.10, 0.2)
add(door(), 35.15, 0.45, -0.4)
add(glitch(), 40.85, 0.10)
add(riser(), 47.4, 0.20)
for t0, g in [(21.45, .3), (23.1, .3), (40.02, .85), (51.3, .55), (53.15, .95)]:
    add(boom(1.0 if g > .6 else 0.6), t0, g, target=hits)

# hard stop into black (let only the final reverb tail ring a little)
fade = ramp([(0, 1), (53.55, 1), (53.62, 0), (54, 0)])
bed *= fade[:, None]
tail = ramp([(0, 1), (53.55, 1), (53.95, 0.15), (54, 0)])
hits *= tail[:, None]

# duck the bed under the voice
venv = np.array(json.load(open('src/vo_env.json'))['env'])
vt = np.arange(len(venv)) / 30
v = np.interp(T, vt, venv)
v = np.convolve(v, np.ones(4410) / 4410, mode='same')
bed *= (1 - 0.5 * np.clip(v * 1.4, 0, 1))[:, None]


def write(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())


write('assets/audio/bed.wav', bed * 0.27)
write('assets/audio/hits.wav', hits * 0.42)
print('bed peak', float(np.max(np.abs(bed))) * 0.27, 'hits peak', float(np.max(np.abs(hits))) * 0.42)
