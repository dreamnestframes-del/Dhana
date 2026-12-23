#!/bin/bash
# render_film.sh framesdir step : 4 single-thread workers, resumable. Night is frames 0-2801, dawn 2802-3613.
cd "$(dirname "$0")"; D=$1; P=${2:-1}
for k in 0 1 2 3; do ( python3 film.py "$D" --frames $((k*P)):2802:$((4*P)) 100 5; python3 film.py "$D" --frames $((2808+k*P-(P==1?6:0))):3614:$((4*P)) 100 5 ) > "$D.p$P.$k.log" 2>&1 & done; wait
