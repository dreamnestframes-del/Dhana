#!/bin/bash
# render_all.sh <python with bpy> <outdir>  (resumable: finished frames are skipped)
H=$(dirname "$(readlink -f "$0")")
python3 -c "import json;[print(k,v+.7) for k,v in json.load(open('$H/durations.json')).items()]" | while read id d; do
  [ -f "$2/${id:0:2}/done" ] && continue
  "$1" "$H/render.py" "${id:0:2}" "$d" "$2/${id:0:2}" < /dev/null 2>&1 | grep -E "^F |Error|File " && touch "$2/${id:0:2}/done"
done
# people close to a fast camera: render those opening frames at the full 24 fps
for x in "02 32 13.86" "20 120 16.3"; do set -- "$1" "$2" $x
  [ -f "$2/$3h/done" ] || { DENSE=$4 "$1" "$H/render.py" $3 $5 "$2/$3h" < /dev/null 2>&1 | grep -E "^F |Error|File " && touch "$2/$3h/done"; }
done
