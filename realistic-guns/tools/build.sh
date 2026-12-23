#!/bin/sh
# Rebuilds the whole add-on. Needs python3 (numpy, Pillow), ffmpeg, node, Playwright
# and THREE_DIR pointing at the "build" folder of the three.js npm package.
set -e
cd "$(dirname "$0")"
python3 build.py assets
python3 sounds.py
node render_icons.mjs
python3 check.py
node test/simulate.mjs
python3 build.py pack
