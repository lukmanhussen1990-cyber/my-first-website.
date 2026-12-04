#!/bin/bash
# After the full render: upscale the MODE=fast frames to 720x1280, then assemble the captioned and the clean videos.
# Usage: ep27/finish.sh [out_dir]        (writes photobomb_final.mp4 and photobomb_clean.mp4)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
S=${LARRY_WORK:-$HOME/larry_work}/ep27
OUT=${1:-$S}
mkdir -p "$OUT"
python3 "$HERE/../scripts/tools/upscale.py" "$S/frames" "$S/frames720"
FRAMES=$S/frames720 bash "$HERE/assemble.sh" "$OUT/photobomb_final.mp4" final captions
FRAMES=$S/frames720 bash "$HERE/assemble.sh" "$OUT/photobomb_clean.mp4" final clean
ls -la "$OUT"/photobomb_*.mp4
