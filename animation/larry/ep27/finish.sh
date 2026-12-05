#!/bin/bash
# After the full render: upscale the MODE=fast frames to 720x1280, then assemble the captioned and the clean videos.
# Usage: [NAME=twins_promo] ep27/finish.sh [out_dir]     (writes $NAME_final.mp4 and $NAME_clean.mp4; NAME=twins)
# The promo version (sh27, the sponsor end tag, in cuts.py; mix.wav with the CTA from audio.py) is twins_promo; the
# plain one (twins_final.mp4 / twins_clean.mp4, no end tag) was assembled before sh27 was added.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
S=${LARRY_WORK:-$HOME/larry_work}/ep27
OUT=${1:-$S}
N=${NAME:-twins}
mkdir -p "$OUT"
python3 "$HERE/../scripts/tools/upscale.py" "$S/frames" "$S/frames720"
FRAMES=$S/frames720 bash "$HERE/assemble.sh" "$OUT/${N}_final.mp4" final captions
FRAMES=$S/frames720 bash "$HERE/assemble.sh" "$OUT/${N}_clean.mp4" final clean
ls -la "$OUT/${N}_final.mp4" "$OUT/${N}_clean.mp4"
