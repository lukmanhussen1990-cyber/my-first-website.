#!/bin/bash
# Renders one share of the video frames. Usage: ./run.sh a|b|c <branch> <keyfile>
# Unpacks the project, installs Blender (bpy), renders with 4 single-thread workers, pushes locked frames to <branch>.
H=$1; BR=$2; KEY=$(readlink -f "$3"); REPO=$(cd "$(dirname "$0")" && pwd); R=${WORK:-/tmp/duck}; mkdir -p "$R/log"; cd "$R" || exit 1
case $H in
 a) J="s07:541:605:4 s08a:606:664:4 s15b:1343:1387:5";;
 b) J="s15a:1289:1342:8 s08b:665:708:4 s09:782:852:4";;
 c) J="s10:853:923:4 s11:924:994:4 s12b:1022:1080:4 s12a:995:1021:4";;
esac
[ -n "$JOBS" ] && J="$JOBS"
if [ ! -f ok_unpack ]; then cat "$REPO"/part_* | openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass file:"$KEY" | tar xf - || { echo "UNPACK FAILED"; exit 1; }; sed -i "s#@@ROOT@@#$R#g" film/*.py; touch ok_unpack; fi
if ! bv/bin/python -c "import bpy,numpy,PIL" 2>/dev/null; then python3.13 -m venv bv && bv/bin/pip install -q bpy==5.3.1 numpy==2.5.5 pillow==13.0.0 --extra-index-url https://download.blender.org/pypi/ || { echo "INSTALL FAILED"; exit 1; }; fi
bv/bin/python -c "import bpy; print('blender',bpy.app.version_string)"; echo "SETUP DONE $(date -u +%H:%M:%S)"
worker(){ k=$1; for try in 1 2; do for j in $J; do IFS=: read s a b spp <<<"$j"; n=$((b-a+1)); lo=$((a+n*k/4)); hi=$((a+n*(k+1)/4-1)); m=0; for f in $(seq $lo $hi); do [ -s fr/$s/$(printf %05d $f).jpg ] || m=1; done; [ $m = 0 ] && continue; SPP=$spp bv/bin/python film/part.py $s $lo $hi >> log/$s.$k.txt 2>&1; done; done; }
for k in 0 1 2 3; do worker $k & sleep 3; done
cd "$REPO"; mkdir -p frames; t0=$(date +%s)
while :; do
  left=0
  for j in $J; do IFS=: read s a b spp <<<"$j"; [ -f "$R/log/$s.pushed" ] && continue; left=1
    miss=0; for f in $(seq $a $b); do [ -s "$R/fr/$s/$(printf %05d $f).jpg" ] || { miss=1; break; }; done; [ $miss = 1 ] && continue
    sleep 8; bad=$("$R/bv/bin/python" - "$R/fr/$s" $a $b <<'P'
import sys,os
from PIL import Image
d,a,b=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
for f in range(a,b+1):
    p=f'{d}/{f:05d}.jpg'
    try: im=Image.open(p); im.load(); assert im.size==(720,1280)
    except Exception: print(f); os.remove(p)
P
); [ -n "$bad" ] && { echo "damaged frames in $s removed: $bad"; continue; }
    tar -C "$R/fr" -cf - $s | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass file:"$KEY" | split -b 45m - frames/$s.enc_
    git add frames && git commit -qm "Rendered frames $s" && for i in 1 2 3 4 5; do git push -q origin HEAD:refs/heads/$BR && { touch "$R/log/$s.pushed"; echo "PUSHED $s $(date -u +%H:%M:%S)"; break; }; sleep $((i*10)); done
  done
  [ $left = 0 ] && { echo "ALL DONE"; break; }
  if ! jobs -r | grep -q worker; then c=$((c+1)); [ $c -gt 6 ] && { echo "WORKERS STOPPED WITH FRAMES MISSING"; break; }; fi
  echo "$(date -u +%H:%M:%S) frames rendered: $(ls "$R"/fr/*/*.jpg 2>/dev/null | wc -l)"; sleep 20
done
