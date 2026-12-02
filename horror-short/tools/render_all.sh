#!/bin/bash
# Parallel render + encode.  usage: tools/render_all.sh <scale> <out.mp4>
set -e
cd "$(dirname "$0")/.."
SCALE=${1:-1}; OUTMP4=${2:-out/final.mp4}
python3 tools/bg_manifest.py >/dev/null
rm -rf out/frames && mkdir -p out/frames
END=54; W=4; CH=$(python3 -c "print($END/$W)")
for i in $(seq 0 $((W-1))); do
  T0=$(python3 -c "print($i*$CH)"); T1=$(python3 -c "print(($i+1)*$CH)")
  node tools/render.js out/frames $SCALE $T0 $T1 1 > out/render_$i.log 2>&1 &
done
wait
cat out/render_*.log
ffmpeg -hide_banner -loglevel error -y -framerate 30 -pattern_type glob -i 'out/frames/f*.jpg' -i assets/audio/mix.wav \
  -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p -vf "scale=1080:1920:flags=lanczos" -c:a aac -b:a 192k -shortest -movflags +faststart "$OUTMP4"
ffprobe -v error -show_entries format=duration:stream=width,height -of default=nw=1 "$OUTMP4"
