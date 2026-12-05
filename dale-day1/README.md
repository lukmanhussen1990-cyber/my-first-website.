# Fix Dale: Day 1

A 47-second vertical (1080×1920) episode in a flat 2D cartoon style, drawn entirely in code
on an HTML canvas. There are no image files: Dale, his neighbor, the rooms, the props, the
HUD, the stickers and the captions are all canvas paths. Each frame is rendered in headless
Chromium, then ffmpeg joins the frames with the ElevenLabs voiceover in `audio/voiceover.mp3`.

Output: `out/dale-day1.mp4`

## Run it

```bash
npm i -D playwright && npx playwright install chromium   # one time (needs ffmpeg installed)
node render.mjs                     # -> out/dale-day1.mp4
node render.mjs --snap 5,22,47      # still frames for checking
npx serve .                         # open index.html to scrub and play with audio
```

## Files

| File | What it does |
| --- | --- |
| `src/words.js` | Start and end time of every spoken word. Shots and captions are timed from these. |
| `src/film.js` | The episode: every shot, sticker, HUD meter (Day, Sanity, Glow-up, Aura), the comment cards and the A/B call to action. |
| `src/people.js` | The character rig: Dale (cornrows, hanging braids, hazel eyes, dark coat over a striped shirt) and the neighbor, with poses and expressions. |
| `src/props.js` | Bedroom, street, porch, curb, therapist office, car, cakes, trash cans and other props. |

For the next episode, copy this folder, drop in the new voiceover, update `words.js` with
the new timings, and edit the shots in `film.js`.
