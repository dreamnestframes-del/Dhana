#!/bin/bash
# render.sh (PASS=0 for even frames only = 12 fps) : backdrop, label positions, then all frames (even first, then odd) with 4 single-thread workers; resumable
cd "$(dirname "$0")"; N=$(python3 -c "import json;print(int(json.load(open('build/timing.json'))['total']*24)+1)")
[ -f build/backdrop.png ] || python3 -W ignore scene.py --backdrop > /dev/null
python3 -W ignore scene.py --labels > /dev/null
for o in ${PASS:-0 1}; do for k in 0 1 2 3; do python3 -W ignore scene.py --frames $((k*2+o)):$N:8 --scale 75 --samples 4 --threads 1 > build/r$o$k.log 2>&1 & done; wait; done; ls build/frames | wc -l
