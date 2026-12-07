#!/usr/bin/env bash
# Detached, resumable final render. Renders every shot listed in the queue file, in order,
# one Blender process at a time (frames that already exist are skipped, so it can be killed
# and restarted at any time). Shots can be appended to the queue while it runs.
#   start:  setsid nohup bash render_queue.sh > /opt/work/render_queue.log 2>&1 &
#   queue:  echo 02 >> /opt/work/queue.txt
#   stop:   touch /opt/work/queue.stop
BLENDER=${BLENDER:-/opt/blender_dl/blender-4.5.9-linux-x64/blender}
HERE=$(cd "$(dirname "$0")" && pwd)
QUEUE=${QUEUE:-/opt/work/queue.txt}
RENDER=/opt/work/render
export SPP=${SPP:-16}
touch "$QUEUE"
rm -f /opt/work/queue.stop


shot_len() {  # length of a shot from the SHOTS table in shots.py
    grep -o "'$1': ([0-9]*, [0-9]*)" "$HERE/shots.py" | head -1 | sed -E 's/.*, ([0-9]+)\)/\1/'
}

while [ ! -f /opt/work/queue.stop ]; do
    did=0
    for s in $(grep -oE '^[0-9]{2}' "$QUEUE"); do
        [ -f /opt/work/queue.stop ] && break
        n=$(shot_len "$s")
        have=$(ls "$RENDER/shot$s" 2>/dev/null | grep -cE '^[0-9]{4}\.png$')
        if [ -n "$n" ] && [ "$have" -lt "$n" ]; then
            echo "$(date '+%F %T') shot $s: $have/$n frames done, rendering"
            nice -n 10 "$BLENDER" -b -P "$HERE/shots.py" -- "$s" all 75 > "/opt/work/render_$s.log" 2>&1
            have=$(ls "$RENDER/shot$s" 2>/dev/null | grep -cE '^[0-9]{4}\.png$')
            echo "$(date '+%F %T') shot $s: $have/$n frames"
            did=1
            break   # re-read the queue after every shot
        fi
    done
    [ "$did" = 0 ] && sleep 30
done
echo "$(date '+%F %T') stopped"
