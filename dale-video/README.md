# Crazy Dale and the Moat

A 67-second vertical (1080×1920) 3D cartoon short built entirely in code: no Blender,
no image files, no AI video. Three.js builds the scene, characters, and textures from
code. Headless Chromium renders every frame, and ffmpeg joins the frames with the
ElevenLabs voiceover in `audio/voiceover.mp3`.

Output: `out/crazy-dale.mp4`

## Characters

- **Dale**: Black man with cornrow braids and two hanging braids, a black coat over a
  red-and-white pinstriped shirt, and a big crazy grin.
- **You**: the homeowner in the orange shirt.
- **Pizza guy**: red cap and shirt.

## Run it

You need Node 18+ and ffmpeg.

```bash
npm install                       # installs Playwright
npx playwright install chromium   # one time
npm run render                    # full quality -> out/crazy-dale.mp4
npm run render:fast               # half size, quicker test
npm run preview                   # open http://localhost:5173 to scrub and play with audio
```

To check a few moments as still images: `node render.mjs --snap 4.5,18.4,60.8`

## Where things live

| File | What it does |
| --- | --- |
| `src/words.js` | Start and end time of every spoken word, used for the captions and to time each beat. If you change the voiceover, update these times. |
| `src/timeline.js` | The director: camera shots, character paths, poses, and emotes for each beat. |
| `src/world.js` | The set: lawn, house, moat (dirt → concrete → water → acid), bridge and drawbridge, stone wall, spikes, boat, street. |
| `src/characters.js` | Jointed low-poly people (Dale, you, pizza guy) and the pose library (walk, run, swim, row, climb, fall, float…). |
| `src/textures.js` | Every texture and emote bubble, painted on canvases in code. |
| `src/captions.js` | One-word pop captions ("Dale" and "crazy" in yellow). |
| `render.mjs` | Frame-by-frame renderer and MP4 encoder. |

Three.js r187 is vendored in `vendor/` (MIT license, see `vendor/three.LICENSE`).
