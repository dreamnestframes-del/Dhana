#!/bin/bash
# render_pass.sh framesdir 0|1 : 0 = even frames (enough for a quick 12 fps cut), 1 = odd frames. 4 workers, resumable.
cd "$(dirname "$0")"; D=$1; O=$2
for k in 0 1 2 3; do ( python3 film.py "$D" --frames $((O+2*k)):2802:8 100 5; python3 film.py "$D" --frames $((2802+O+2*k)):3614:8 100 5 ) > "$D.o$O.$k.log" 2>&1 & done; wait
