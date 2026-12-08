#!/usr/bin/env python3
"""Word-by-word captions for "Crying Baby" (style from notes/style_guide.md).

    python3 captions.py [outdir] [font_size]

- One word at a time, as spoken, punctuation kept; each word stays up until the next word starts
  (the last one until the end of the film). No pop animation.
- Arimo Bold, white, black outline ~3 px and a soft dark shadow, centred, text spanning ~76-80 % of
  the frame height (centre at 78 %), on a 720x1280 canvas.
Writes captions.ass (for burning in), captions.srt (word timing) and captions.txt (plain text).
"""
import json
import os
import sys

WORDS = '/opt/work/audio/vo_words.json'
END = 672 / 30.0
W, H = 720, 1280
FS = int(sys.argv[2]) if len(sys.argv) > 2 else 64     # calibrated: "baby" with its outline spans ~48 px (3.75 % of H)
Y = round(0.778 * H)                                    # word (with outline) spans 76.2-79.9 % of H


def ts_ass(t):
    cs = int(round(t * 100))
    return f'{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}'


def ts_srt(t):
    ms = int(round(t * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else '/opt/work/out'
    os.makedirs(out, exist_ok=True)
    words = json.load(open(WORDS))
    spans = [(w['w'], w['s'], words[i + 1]['s'] if i + 1 < len(words) else END) for i, w in enumerate(words)]
    ass = ['[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {W}', f'PlayResY: {H}', 'WrapStyle: 2',
           'ScaledBorderAndShadow: yes', 'YCbCr Matrix: TV.709', '',
           '[V4+ Styles]',
           'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, '
           'Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, '
           'Alignment, MarginL, MarginR, MarginV, Encoding',
           f'Style: Word,Arimo,{FS},&H00FFFFFF,&H00FFFFFF,&H00000000,&H8C000000,-1,0,0,0,100,100,0,0,1,3,1.6,5,'
           '20,20,0,1', '',
           '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    for w, s, e in spans:
        ass.append(f'Dialogue: 0,{ts_ass(s)},{ts_ass(e)},Word,,0,0,0,,{{\\pos({W // 2},{Y})}}{w}')
    open(f'{out}/captions.ass', 'w').write('\n'.join(ass) + '\n')
    srt = []
    for i, (w, s, e) in enumerate(spans, 1):
        srt += [str(i), f'{ts_srt(s)} --> {ts_srt(e)}', w, '']
    open(f'{out}/captions.srt', 'w').write('\n'.join(srt))
    open(f'{out}/captions.txt', 'w').write(' '.join(w for w, _, _ in spans) + '\n')
    print(f'{len(spans)} words -> {out}/captions.ass, .srt, .txt (font size {FS}, centre y {Y})')


if __name__ == '__main__':
    main()
