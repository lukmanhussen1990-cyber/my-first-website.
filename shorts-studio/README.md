# Shorts Studio

Low-poly 3D comedy shorts made entirely in code: characters, sets, camera work, karaoke captions and
sound design, rendered frame by frame to a 1080×1920 MP4.

**Episode 1: "The Checkout Race"** → [`videos/checkout_race.mp4`](videos/checkout_race.mp4)
**Next ideas (full scripts):** [`IDEAS.md`](IDEAS.md)

## How it works

```
script.txt ──ElevenLabs TTS──▶ take.mp3 ──align.py──▶ word timings ──process_vo.py──▶ vo.wav + words.json
                                                                                         │
src/stories/<story>.js  (shot list: each shot anchored to a phrase of the narration) ◀────┘
        │
        ▼
src/engine/*  (Three.js: characters, props, sets, camera, depth of field, ambient occlusion, captions)
        │
scripts/render.mjs  (headless Chromium renders each frame → ffmpeg)   +   scripts/sfx.py (procedural SFX + mix)
        │
        ▼
videos/<story>.mp4
```

- **Deterministic:** every frame is a pure function of time, so frame ranges render in parallel browsers.
- **Synced to the voice:** shots and sound cues are anchored to words (`at: 'He finally fucking'`), so they
  stay on beat even if you re-record the narration.
- **No assets to buy:** all geometry, textures, signs and sound effects are generated procedurally.

| Folder | What's inside |
|---|---|
| `src/engine/character.js` | Low-poly rig, faces (brows, eyes, mouths), procedural walk/push/sit/paddle/slump animation |
| `src/engine/props.js` | Shopping cart, groceries, baguette, frozen pizza, mobility scooter, checkout lane, shelves, cars, palms… |
| `src/engine/sets.js` | Supermarket, downhill parking lot, freeway, cliff, ocean, Hawaiian beach, nursery |
| `src/engine/core.js` | Renderer, sun + sky, soft shadows, ambient occlusion, depth of field, anti-aliasing |
| `src/engine/captions.js` | Montserrat Black captions, 1–3 words at a time, active word in yellow |
| `src/stories/checkout.js` | The 45-shot episode |
| `scripts/` | Forced alignment, voice processing, SFX/mix, build, render |

## Make a video

Requirements: Node 18+, Python 3 (`pip install pocketsphinx numpy scipy`), ffmpeg, Playwright Chromium.

```bash
npm install

# 1) voice: generate with ElevenLabs (voice: "Todd - Clear, Engaging and Educational"), save as take.mp3
python3 scripts/align.py take.mp3 stories/checkout.txt take.align.json
python3 scripts/process_vo.py take.mp3 take.align.json assets/checkout 49   # tighten pauses + speed to 49s

# 2) sound design + mix  -> assets/checkout/mix.wav
python3 scripts/sfx.py checkout 49.6

# 3) review stills (one per shot, as contact sheets in out/)
node scripts/render.mjs --stills shots --w 432 --sheet

# 4) final render (about 1 hour on 4 CPU cores with software WebGL; much faster on a GPU machine)
node scripts/render.mjs --w 1080 --workers 3 --out checkout_race_1080.mp4
```

Add your channel handle as a watermark with `--handle @yourname`.
