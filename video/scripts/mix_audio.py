#!/usr/bin/env python3
"""Sound mix for "Crying Baby": voiceover + sound effects -> -14 LUFS master.

    python3 mix_audio.py [out.wav]

- Every cue is a slice of a source file placed on the 22.4 s timeline (30 fps, 672 frames).
- Levels are set relative to the voiceover: `rel` = dB of the cue's loudest 400 ms window
  against the voiceover's loudest 400 ms window (before ducking).
- Two SFX buses, both ducked by the voice (sidechain): 'bed' (cries, engines, ambience) ducks
  hard so the words stay clear and the noise jumps up in the pauses; 'fx' (clicks, doors, creaks)
  ducks lightly so the hits still land.
- Master: sum -> 2-pass loudnorm to -14 LUFS integrated, -1.5 dBTP, 48 kHz stereo.
Sources and licences: see ../notes/credits.md (ElevenLabs cries; FSD50K clips are CC0 / CC-BY 3.0).
"""
import json
import os
import re
import subprocess
import sys

import numpy as np

A = '/opt/work/audio'
S = f'{A}/sfx'
VO = f'{A}/vo.mp3'
T = 672 / 30.0                       # 22.4 s
SR = 48000


def sfx(name):
    return f'{S}/{name}'


BABY, MAN = sfx('fsd391181_newborn_baby_crying.wav'), sfx('man_cry_el.mp3')
ENGINE, RUMBLE = sfx('fsd379379_bus_engine_inside.wav'), sfx('fsd136418_bus_inside_rumble.wav')
PASSING = sfx('fsd153538_bus_passing.wav')
DOOR_OPEN, DOOR_CLOSE = sfx('fsd379372_bus_door_opening.wav'), sfx('fsd379374_bus_door_closing.wav')
KNEEL, BRAKES = sfx('fsd87316_bus_step_lowering_hiss.wav'), sfx('fsd100850_bus_air_brakes.wav')
DING, CLICK = sfx('fsd127149_ding.wav'), sfx('fsd113218_click.wav')
CRICKETS_OUT, CRICKETS = sfx('fsd134772_crickets_evening.wav'), sfx('fsd129678_crickets.wav')
CLOCK = sfx('fsd120787_clock_ticking.wav')
STEPS_OUT, STEPS_WOOD = sfx('fsd219673_footsteps_concrete.wav'), sfx('fsd119914_footsteps_wood_floor.wav')
WHEELS = sfx('fsd190632_squeaky_wheels.wav')
CREAK_DOOR, SQUEAK, CHAIR = (sfx('fsd104096_door_creak_slow.wav'), sfx('fsd104102_wood_squeak_short.wav'),
                             sfx('fsd117289_chair_creak.wav'))
THUD, SLAM, SNORE = sfx('fsd346694_body_fall.wav'), sfx('fsd107637_door_slam.wav'), sfx('fsd180148_snoring.wav')

MUFFLE = 'lowpass=f=650,lowpass=f=650'          # through headphones / through the bus window
OUTSIDE = 'highpass=f=180,lowpass=f=6000'


def pitch(st, extra=''):
    return f'rubberband=pitch={2 ** (st / 12):.5f}' + (f',{extra}' if extra else '')


def fr(shot_frame0, f):
    """timeline seconds of frame f (1-based) of a shot that starts at global frame shot_frame0."""
    return (shot_frame0 + f - 1) / 30.0


# The baby: a CC0 recording of a newborn crying (FSD50K 391181), one continuous take from S0 (a big
# wail starts the film; its loud parts fall in the voice pauses best from here). The ElevenLabs baby cry was
# dropped: a sliding YAMNet check heard a cat in parts of it (about 2.4-2.8 s and 6.9-7.5 s), and splicing
# around those spots made it worse; this take reads as a crying baby in every second.
BABY_S0 = 1.94
# where the cry is heard differently (timeline seconds): filter, level vs voice
BABY_ZONES = [(0.00, 3.45, None, -4.0),            # 01-03 behind his ear
              (3.45, 4.53, MUFFLE, -5.0),           # 03 headphones on: their world goes muffled
              (4.53, 6.20, None, -4.0),             # 04
              (6.20, 7.53, None, -2.5),             # 05 'smile at it': screams harder
              (7.53, 8.83, MUFFLE, -8.0),           # 06 outside the bus, through the window
              (8.83, 12.73, None, -3.5),            # 07-09
              (12.73, 13.97, OUTSIDE, -7.0),        # 10 at the stop
              (13.97, 15.30, OUTSIDE + ',lowpass=f=2200', -16.0)]   # 11 down the street


def baby_cues():
    out = []
    for z0, z1, af, rel in BABY_ZONES:
        out.append(dict(f=BABY, src=BABY_S0 + z0, dur=z1 - z0 + 0.015, at=z0, rel=rel, af=af, bus='bed',
                        ref=(BABY_S0, 15.3), fi=0.015, fo=0.015))
    out[0]['fi'] = 0.005
    out[-1]['fo'] = 0.6
    return out


CUES = [
    # ---- bus interior (01-05, 07-09): engine + road rumble, gone for the outside shot 06
    dict(f=ENGINE, src=1.00, dur=7.58, at=0.00, rel=-15, bus='bed', fi=0.01, fo=0.06),
    dict(f=ENGINE, src=8.58, dur=3.98, at=8.80, rel=-15, bus='bed', fi=0.06, fo=0.05),
    dict(f=RUMBLE, src=3.00, dur=7.58, at=0.00, rel=-19, bus='bed', fi=0.01, fo=0.06),
    dict(f=RUMBLE, src=10.58, dur=3.98, at=8.80, rel=-19, bus='bed', fi=0.06, fo=0.05),
    # 06 outside: the bus roars past the tracking camera
    dict(f=PASSING, src=6.32, dur=1.50, at=7.45, rel=-8, bus='bed', fi=0.08, fo=0.12),

    # ---- the baby (01-11): see baby_cues() below

    # ---- 03 three headphone clicks (on the ears at frames 30/31/32 of shot 03, frame0 = 72)
    dict(f=CLICK, src=0.15, dur=0.30, at=fr(72, 30) - 0.05, rel=-12, bus='fx'),
    dict(f=CLICK, src=0.15, dur=0.30, at=fr(72, 31) - 0.05, rel=-14, bus='fx', af=pitch(1.5)),
    dict(f=CLICK, src=0.15, dur=0.30, at=fr(72, 32) - 0.05, rel=-13, bus='fx', af=pitch(-1.0)),

    # ---- 07 'all 40': stop bell, kneeling hiss, doors
    dict(f=DING, src=0.05, dur=1.30, at=8.80, rel=-9, bus='fx', fo=0.4),
    dict(f=KNEEL, src=1.38, dur=1.30, at=8.86, rel=-13, bus='fx', fi=0.04, fo=0.35),
    dict(f=DOOR_OPEN, src=0.00, dur=1.40, at=8.90, rel=-14, bus='fx', fo=0.15),
    dict(f=DOOR_CLOSE, src=0.95, dur=0.95, at=9.40, rel=-15, bus='fx', fo=0.2),

    # ---- 10 'so when they get off': air brakes, doors, engine idling outside, night crickets
    dict(f=BRAKES, src=0.55, dur=1.30, at=12.73, rel=-7, bus='fx', fi=0.01, fo=0.30),
    dict(f=DOOR_OPEN, src=0.00, dur=1.50, at=12.95, rel=-15, bus='fx', fo=0.2),
    dict(f=ENGINE, src=2.00, dur=1.30, at=12.73, rel=-17, bus='bed', af='lowpass=f=450', fi=0.02, fo=0.3),
    dict(f=PASSING, src=9.00, dur=1.60, at=13.70, rel=-17, bus='bed', af='lowpass=f=2500', fi=0.3, fo=0.05),
    dict(f=CRICKETS_OUT, src=2.00, dur=2.59, at=12.73, rel=-19, bus='bed', fi=0.10, fo=0.04),
    # 11 'follow them home': footsteps on the pavement, the stroller's squeaky wheel
    dict(f=STEPS_OUT, src=2.80, dur=1.95, at=13.38, rel=-13, bus='fx', fi=0.02, fo=0.04),
    dict(f=WHEELS, src=4.80, dur=1.36, at=13.96, rel=-17, bus='fx', fi=0.02, fo=0.05),

    # ---- 12-17 nursery: crickets through the window, the clock
    dict(f=CRICKETS, src=0.50, dur=7.10, at=15.30, rel=-28, bus='bed', af='lowpass=f=3500', fi=0.02, fo=0.25),
    # second hand jumps at frames 12-14 of shot 12 (frame0 = 459): a tick lands on it
    dict(f=CLOCK, src=0.60, dur=2.75, at=fr(459, 12) - 0.32, rel=-14, bus='fx', fi=0.02, fo=0.30),
    # 13: door creaks open (frames 1-17), soft steps, a floorboard in the pause
    dict(f=CREAK_DOOR, src=0.05, dur=1.60, at=16.40, rel=-11, bus='fx', fi=0.02, fo=0.40),
    dict(f=STEPS_WOOD, src=1.60, dur=1.36, at=16.85, rel=-18, bus='fx', fo=0.06),
    dict(f=SQUEAK, src=0.05, dur=0.80, at=17.62, rel=-11, bus='fx', af=pitch(-5), fo=0.1),

    # ---- 15-16: the grown man wails; door bursts open (hits the stop at frame 5 of shot 16, frame0 = 595)
    dict(f=MAN, src=0.55, dur=1.48, at=19.15, rel=-2, bus='bed', fi=0.02, fo=0.05),
    dict(f=SLAM, src=0.00, dur=1.60, at=fr(595, 5) - 0.16, rel=-7, bus='fx', fo=0.35),
    # 17: hard cut to calm; the crib rocks (turns at frames 12 and 34, frame0 = 619), a last hiccup, a snore
    dict(f=CHAIR, src=0.05, dur=0.80, at=fr(619, 12) - 0.08, rel=-17, bus='fx', fo=0.15),
    dict(f=MAN, src=3.40, dur=0.50, at=21.02, rel=-18, bus='fx', fi=0.02, fo=0.10),
    dict(f=SQUEAK, src=0.05, dur=0.85, at=fr(619, 34) - 0.08, rel=-13, bus='fx', af=pitch(-3), fo=0.15),
    dict(f=SNORE, src=11.15, dur=0.88, at=21.47, rel=-7, bus='fx', fi=0.03, fo=0.15),
]
# 14 'climb into the crib' (frame0 = 538): weight on the rail, then he lands on the mattress.
# STEP/LAND are frames of shot 14, from the step-over mocap (left foot over the rail, body drops).
STEP14, LAND14 = 10, 25          # shots.py prints 'STEPS14 L air 5-24 ...'; body settles by frame 30


def crib_cues():
    return [dict(f=CHAIR, src=0.05, dur=0.80, at=fr(538, STEP14) - 0.10, rel=-12, bus='fx', fo=0.15),
            dict(f=THUD, src=0.40, dur=1.00, at=fr(538, LAND14) - 0.08, rel=-11, bus='fx', af='lowpass=f=1600',
                 fo=0.3),
            dict(f=SQUEAK, src=0.05, dur=0.85, at=fr(538, LAND14 + 5) - 0.08, rel=-12, bus='fx', af=pitch(-2),
                 fo=0.2)]


# ------------------------------------------------------------------ level measurement
_cache = {}


def pcm(path):
    if path not in _cache:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                             capture_output=True, check=True).stdout
        _cache[path] = np.frombuffer(raw, dtype=np.float32)
    return _cache[path]


def loud_max(x, win=0.4):
    """dB of the loudest 400 ms RMS window (hop 50 ms)."""
    n, h = int(win * SR), int(0.05 * SR)
    if len(x) <= n:
        return 10 * np.log10(np.mean(x ** 2) + 1e-12)
    c = np.concatenate([[0.0], np.cumsum(x.astype(np.float64) ** 2)])
    e = (c[n::h][:len(range(0, len(x) - n + 1, h))] - c[0:len(x) - n + 1:h]) / n
    return 10 * np.log10(e.max() + 1e-12)


def seg_level(c):
    """loudest-400ms level of the cue (or of c['ref'] = (src, dur) in the same file, so slices of one
    performance keep their natural dynamics)."""
    x = pcm(c['f'])
    src, dur = c.get('ref', (c['src'], c['dur']))
    a = int(src * SR)
    return loud_max(x[a:a + int(dur * SR)])


# ------------------------------------------------------------------ mix (sample-accurate, in numpy)
WORDS = '/opt/work/audio/vo_words.json'        # [{'w','s','e'}] from the voiceover alignment
DUCK = {'bed': 7.0, 'fx': 2.5}                  # dB the bus drops while a phrase is spoken


def render_cue(c):
    """the cue's slice, filtered, as mono float32 at SR (ffmpeg only cuts and filters; placement is numpy)."""
    af = f"atrim=start={c['src']:.4f}:duration={c['dur']:.4f},asetpts=N/SR/TB"
    if c.get('af'):
        af += ',' + c['af']
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', c['f'], '-af', f'aresample={SR},aformat=channel_layouts=mono,'
                          + af, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def fade(x, fi, fo):
    n = len(x)
    a, b = min(n, max(1, int(fi * SR))), min(n, max(1, int(fo * SR)))
    x = x.copy()
    x[:a] *= 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, a))
    x[n - b:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, b))
    return x


def phrase_env(n, words, duck_db, gap=0.22, lead=0.10, tail=0.18):
    """1.0 in the pauses, duck_db down while a phrase is spoken; raised-cosine ramps (lead before, tail after)."""
    phr = []
    for w in words:
        if phr and w['s'] - phr[-1][1] < gap:
            phr[-1][1] = w['e']
        else:
            phr.append([w['s'], w['e']])
    lo = 10 ** (-duck_db / 20)
    t = np.arange(n) / SR
    env = np.ones(n)
    for s, e in phr:
        down = np.clip((t - (s - lead)) / lead, 0, 1)            # 0 -> 1 over the lead-in
        up = np.clip(1 - (t - e) / tail, 0, 1)                    # 1 -> 0 over the tail
        k = np.minimum(down, up)
        k = 0.5 - 0.5 * np.cos(np.pi * k)
        env = np.minimum(env, 1 - (1 - lo) * k)
    return env


def build(cues, out_raw):
    n = int(round(T * SR))
    vo = np.zeros(n)
    v = pcm(VO).astype(np.float64)[:n]
    vo[:len(v)] = v
    vo_ref = loud_max(pcm(VO))
    buses = {'bed': np.zeros(n), 'fx': np.zeros(n)}
    report = []
    for c in cues:
        gain = vo_ref + c['rel'] - seg_level(c)
        x = fade(render_cue(c) * 10 ** (gain / 20), c.get('fi', 0.005), c.get('fo', 0.02))
        a = int(round(c['at'] * SR))
        m = min(len(x), n - a)
        if m > 0:
            buses[c['bus']][a:a + m] += x[:m]
        report.append(f"{c['at']:6.2f}s {os.path.basename(c['f'])[:34]:34s} src {c['src']:5.2f}+{c['dur']:4.2f} "
                      f"rel {c['rel']:+5.1f} gain {gain:+6.1f} dB  {c['bus']}")
    words = json.load(open(WORDS))
    mix = vo + sum(buses[b] * phrase_env(n, words, DUCK[b]) for b in buses)
    mix *= np.minimum(1.0, (n - np.arange(n)) / (0.06 * SR))          # 60 ms fade at the very end
    pcm32 = mix.astype('<f4').tobytes()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-',
                    '-af', 'highpass=f=25', '-c:a', 'pcm_f32le', out_raw], input=pcm32, check=True)
    return report


def loudnorm(src, dst, I=-14.0, TP=-1.5, LRA=11.0):
    p1 = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', src, '-af',
                         f'pan=stereo|c0=c0|c1=c0,loudnorm=I={I}:TP={TP}:LRA={LRA}:print_format=json',
                         '-f', 'null', '-'],
                        capture_output=True, text=True).stderr
    m = json.loads(re.findall(r'\{[^{}]*\}', p1)[-1])
    af = (f"pan=stereo|c0=c0|c1=c0,loudnorm=I={I}:TP={TP}:LRA={LRA}:measured_I={m['input_i']}:"
          f"measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
          f"offset={m['target_offset']}:linear=true,aresample={SR}")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-af', af, '-ar', str(SR), '-c:a', 'pcm_s16le',
                    '-t', f'{T}', dst], check=True)
    return m


def measure(path):
    e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null',
                        '-'], capture_output=True, text=True).stderr
    I = re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1]
    lra = re.findall(r'LRA:\s+(-?[\d.]+) LU', e)[-1]
    pk = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', e)[-1]
    return float(I), float(lra), float(pk)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else f'{A}/mix.wav'
    raw = out.replace('.wav', '_raw.wav')
    rep = build(CUES + crib_cues() + baby_cues(), raw)
    print('\n'.join(rep))
    loudnorm(raw, out)
    I, lra, pk = measure(out)
    print(f'MASTER {out}: {I:.1f} LUFS, LRA {lra:.1f} LU, true peak {pk:.1f} dBFS')


if __name__ == '__main__':
    main()
