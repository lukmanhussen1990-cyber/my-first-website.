#!/usr/bin/env python3
"""Edit for "Crying Baby": rendered frames -> graded, upscaled 720x1280 H.264 + the audio mix.

    python3 edit.py final [outdir]   every shot must be fully rendered; writes
                                     crying_baby_captioned.mp4 and crying_baby_clean.mp4
    python3 edit.py wip [file.mp4]   whatever is rendered so far (missing frames show a slate),
                                     captions burned in

Grade (notes/style_guide.md, "Sets, light, grade"):
- colour shots stay as rendered (AgX), plus the subtle vignette every shot gets;
- shots 04-08 are the black-and-white part: saturation 3 %, lifted blacks (p5 ~30), flatter
  contrast, mean pulled into ~80-108. One tone curve per shot, fitted on that shot's frames, so a
  shot never flickers.
Frames are 540x960 (75 %), scaled to 720x1280 with Lanczos and a light unsharp mask.
"""
import glob
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = '/opt/work/render'
OLD = '/opt/work/render_old'      # frames set aside for a re-render (black-eye fix); WIP falls back to them
AUDIO = '/opt/work/audio/mix.wav'
ASS = '/opt/work/out/captions.ass'
FONTS = '/opt/assets/fonts'
FPS = 30
W0, H0 = 540, 960            # rendered size
W, H = 720, 1280             # delivery size
BW = {'04', '05', '06', '07', '08'}
BW_SAT = 0.03
VIGNETTE = 0.22              # corner darkening


def shot_table():
    """SHOTS from shots.py (start frame, length), without importing bpy."""
    src = open(os.path.join(HERE, 'shots.py')).read()
    i = src.index('SHOTS = {')
    return eval(src[i + 8:src.index('}', i) + 1])


def frame_path(shot, f, wip=False):
    p = f'{RENDER}/shot{shot}/{f:04d}.png'
    if wip and not os.path.exists(p) and os.path.exists(f'{OLD}/shot{shot}/{f:04d}.png'):
        return f'{OLD}/shot{shot}/{f:04d}.png'
    return p


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def monotone_lut(xs, ys):
    """256-entry monotone cubic (Fritsch-Carlson) curve through the points (xs rising)."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    d = np.diff(ys) / np.diff(xs)
    m = np.concatenate([[d[0]], (d[:-1] + d[1:]) / 2, [d[-1]]])
    for k in range(len(d)):
        if d[k] == 0:
            m[k] = m[k + 1] = 0
        else:
            a, b = m[k] / d[k], m[k + 1] / d[k]
            s = a * a + b * b
            if s > 9:
                t = 3 / np.sqrt(s)
                m[k], m[k + 1] = t * a * d[k], t * b * d[k]
    x = np.arange(256, dtype=float)
    k = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
    h = xs[k + 1] - xs[k]
    t = (x - xs[k]) / h
    h00, h10, h01, h11 = 2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2, t**3 - t**2
    return np.clip(h00 * ys[k] + h10 * h * m[k] + h01 * ys[k + 1] + h11 * h * m[k + 1], 0, 255)


def bw_curve(shot, n, wip=False):
    """Tone curve for a B&W shot, fitted on up to 8 of its rendered frames."""
    have = [f for f in range(1, n + 1) if os.path.exists(frame_path(shot, f, wip))]
    if not have:
        return None
    pick = have[::max(1, len(have) // 8)][:8]
    y = np.concatenate([luma(np.asarray(Image.open(frame_path(shot, f, wip)).convert('RGB'), np.float32)).ravel()
                        for f in pick])
    p5, p50, p95 = np.percentile(y, [5, 50, 95])
    mean = y.mean()
    o5 = float(np.clip(p5, 24, 34))                  # lifted, never crushed, never milky
    o95 = float(min(p95, 212))                       # flatter: highlights come down
    target = float(np.clip(mean, 40, 108))           # reference B&W means run 36-99: a night shot stays dark
    o50 = p50 + (target - mean)
    for _ in range(6):                               # nudge the mid point until the mean lands
        o50 = float(np.clip(o50, o5 + 8, o95 - 8))
        xs = [0, p5, p50, p95, 255]
        ys = [min(o5 * 0.72, o5 - 4), o5, o50, o95, max(o95 + 18, 236)]
        if not (0 < p5 < p50 < p95 < 255):
            xs, ys = [0, 255], [o5 * 0.72, 236]
        lut = monotone_lut(xs, ys)
        got = np.interp(y, np.arange(256), lut).mean()
        if abs(got - target) < 0.5:
            break
        o50 += target - got
    print(f'  shot {shot} B&W: in p5 {p5:.0f} p50 {p50:.0f} p95 {p95:.0f} mean {mean:.0f}'
          f' -> out p5 {o5:.0f} p95 {o95:.0f} mean {got:.0f}')
    return lut


def dilate(m, r):
    p = np.pad(m, r)
    out = np.zeros_like(m)
    for dy in range(2 * r + 1):
        for dx in range(2 * r + 1):
            out |= p[dy:dy + m.shape[0], dx:dx + m.shape[1]]
    return out


def clean_06(a):
    """Shot 06: a passenger's hand pokes out through the bus side under the window. The panel there is
    flat, very dark red, so anything brighter than it is the hand: fill it with the panel colour."""
    y0, y1, x0, x1 = 625, 800, 0, 240
    sub = a[y0:y1, x0:x1]
    m = dilate(luma(sub) > 9, 3)
    if m.any() and (~m).any():
        sub[m] = np.median(sub[~m], axis=0)
    return a


CLEAN = {'06': clean_06}


def vignette_mask():
    yy, xx = np.mgrid[0:H0, 0:W0].astype(np.float32)
    x = (xx + 0.5) / W0 * 2 - 1
    y = (yy + 0.5) / H0 * 2 - 1
    r = np.sqrt(x * x + y * y) / np.sqrt(2)          # 0 centre, 1 corners (follows the frame shape)
    return (1 - VIGNETTE * r ** 2.2)[..., None].astype(np.float32)


def slate(shot, f, font):
    im = Image.new('RGB', (W0, H0), (24, 26, 30))
    d = ImageDraw.Draw(im)
    for i, line in enumerate((f'shot {shot}', 'rendering...', f'frame {f}')):
        tw = d.textlength(line, font=font)
        d.text(((W0 - tw) / 2, H0 * 0.42 + i * 52), line, font=font, fill=(200, 200, 200))
    return np.asarray(im, np.float32)


def frames(shots, lut_for, vig, wip):
    """Yield graded 540x960 RGB uint8 frames in film order."""
    font = ImageFont.truetype(f'{FONTS}/Arimo-Bold.ttf', 40)
    rng = np.random.default_rng(7)
    for shot, (_, n) in shots.items():
        lut = lut_for.get(shot)
        for f in range(1, n + 1):
            p = frame_path(shot, f, wip)
            if os.path.exists(p):
                a = np.asarray(Image.open(p).convert('RGB'), np.float32)
                if shot in CLEAN:
                    a = CLEAN[shot](a)
                if shot in BW:
                    yin = luma(a)
                    yout = np.interp(yin, np.arange(256), lut) if lut is not None else yin
                    a = yout[..., None] + BW_SAT * (a - yin[..., None])
                a = a * vig
            elif wip:
                a = slate(shot, f, font)
            else:
                sys.exit(f'missing {p}')
            a += rng.triangular(-0.6, 0, 0.6, a.shape[:2])[..., None]     # dither: no banding in the vignette
            yield np.clip(a + 0.5, 0, 255).astype(np.uint8)


def encode(shots, outs, wip):
    """outs: list of (path, captions?)."""
    lut_for = {s: bw_curve(s, n, wip) for s, (_, n) in shots.items() if s in BW}
    vig = vignette_mask()
    total = sum(n for _, n in shots.values())
    base = (f'scale={W}:{H}:flags=lanczos+accurate_rnd:out_color_matrix=bt709:out_range=tv,'
            f'format=yuv444p,unsharp=5:5:0.30:5:5:0')
    labels, chains = [], [f'[0:v]{base},split={len(outs)}' + ''.join(f'[s{i}]' for i in range(len(outs)))]
    for i, (_, caps) in enumerate(outs):
        sub = f'ass={ASS}:fontsdir={FONTS},' if caps else ''
        chains.append(f'[s{i}]{sub}format=yuv420p[v{i}]')
        labels.append(f'[v{i}]')
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W0}x{H0}',
           '-r', str(FPS), '-i', '-', '-i', AUDIO, '-filter_complex', ';'.join(chains)]
    for (path, _), lab in zip(outs, labels):
        cmd += ['-map', lab, '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17',
                '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
                '-color_trc', 'bt709', '-color_range', 'tv', '-r', str(FPS), '-t', f'{total / FPS:.3f}',
                '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for k, fr in enumerate(frames(shots, lut_for, vig, wip)):
        p.stdin.write(fr.tobytes())
        if k % 96 == 0:
            print(f'  frame {k}/{total}', flush=True)
    p.stdin.close()
    if p.wait():
        sys.exit('ffmpeg failed')
    for path, _ in outs:
        print('wrote', path)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'wip'
    shots = shot_table()
    if not os.path.exists(ASS):
        subprocess.run([sys.executable, os.path.join(HERE, 'captions.py')], check=True)
    if mode == 'final':
        out = sys.argv[2] if len(sys.argv) > 2 else '/opt/work/out'
        os.makedirs(out, exist_ok=True)
        encode(shots, [(f'{out}/crying_baby_captioned.mp4', True), (f'{out}/crying_baby_clean.mp4', False)], False)
    else:
        path = sys.argv[2] if len(sys.argv) > 2 else '/opt/work/out/wip.mp4'
        os.makedirs(os.path.dirname(path), exist_ok=True)
        done = sum(len(glob.glob(f'{RENDER}/shot{s}/[0-9][0-9][0-9][0-9].png')) for s in shots)
        print(f'WIP: {done}/{sum(n for _, n in shots.values())} frames rendered')
        encode(shots, [(path, True)], True)


if __name__ == '__main__':
    main()
