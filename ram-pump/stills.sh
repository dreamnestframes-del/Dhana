#!/bin/bash
# stills.sh outdir frame,frame,... : small test stills, 4 processes at once
d=$1; mkdir -p $d; IFS=, read -ra F <<< "$2"
for k in 0 1 2 3; do l=""; for((i=k;i<${#F[@]};i+=4)); do l+="${F[$i]},"; done; [ -n "$l" ] && python3 -W ignore scene.py --list ${l%,} --scale 40 --samples 4 --threads 1 --out $d > $d/log$k 2>&1 & done; wait; grep -hE "Error|, line" $d/log? | grep -v CUEW
true
