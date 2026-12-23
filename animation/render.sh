#!/bin/bash
# render.sh timing.json framesdir : renders all frames with 4 single-thread workers; resumable
cd "$(dirname "$0")"; N=$(python3 -c "import json,sys;print(int(json.load(open(sys.argv[1]))['total']*24))" "$1")
for k in 0 1 2 3; do python3 scene.py "$1" "$2" --frames $k:$N:4 --threads 1 > "$2.$k.log" 2>&1 & done; wait
