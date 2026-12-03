#!/bin/bash
# After the full render: upscale the MODE=fast frames to 720x1280, then assemble the captioned and the clean videos.
# Usage: ep25/finish.sh [out_dir]        (writes mission_complete_final.mp4 and mission_complete_clean.mp4)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
S=${LARRY_WORK:-$HOME/larry_work}/ep25
OUT=${1:-$S}
mkdir -p "$OUT"
python3 "$HERE/../scripts/tools/upscale.py" "$S/frames" "$S/frames720"
FRAMES=$S/frames720 bash "$HERE/assemble.sh" "$OUT/mission_complete_final.mp4" final captions
FRAMES=$S/frames720 bash "$HERE/assemble.sh" "$OUT/mission_complete_clean.mp4" final clean
ls -la "$OUT"/mission_complete_*.mp4
