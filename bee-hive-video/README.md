# "All from one empty box" – bee explainer video (made entirely in code)

Hand-drawn-style 3D animation synced to the voiceover in `audio/voiceover.mp3`.
Three.js toon scene + ink outlines, a canvas-simulated honeycomb, word-by-word captions,
badges and pop-up cards, and a synthesized music/SFX bed. No paid services.

## Re-render

```bash
npm install
node render.mjs                     # -> out/bee-hive.mp4 (720x1280, 30 fps, ~20 min)
node render.mjs --stills=20,47,66   # quick PNG checks
node render.mjs --from=40 --to=50   # silent preview of one section
```

## New voiceover

1. Put the script in `audio/script.txt` and the voice file in `audio/voiceover.mp3`.
2. Word timings (free, local):
   `HF_HUB_DISABLE_XET=1 python3 tools/transcribe.py audio/voiceover.mp3 audio/asr.json`
3. Align the script to those timings:
   `python3 tools/align.py audio/script.txt audio/asr.json audio/voiceover.mp3 timeline.json`
4. Scene cues are found by phrase in `src/main.js` (`CUES`), so every beat follows the voice automatically.

## Files

- `src/world.js` – backyard, hive with cutaway front, seasons (fall leaves, snow)
- `src/comb.js` – honeycomb cells (build → egg → larva → capped → hatch, nectar → honey → wax cap), bees on the comb
- `src/flyers.js` – swarm, scouts, queen, foragers, falling leaves, snow
- `src/overlay.js` – captions, time chips, badges, cards
- `src/main.js` – cues from the voice, camera path, `window.renderAt(t)`
- `tools/audio.py` – music bed + pops/whooshes/buzz
