#!/bin/bash
# mux.sh <audio_dir>: raw clips + audio -> out/clips_voice, out/clips_novoice, full videos
set -e; A=$1; cd "$(dirname "$0")/out"; mkdir -p clips_voice clips_novoice
for k in voice sfx; do d=clips_voice; [ $k = sfx ] && d=clips_novoice; : > $k.txt
 for i in $(seq 1 12); do n=$(printf %02d $i); ffmpeg -y -v error -i raw/$i.mp4 -i $A/${n}_$k.wav -c:v copy -c:a aac -b:a 160k -ac 2 -t 10 $d/$n.mp4; echo "file 'raw/$i.mp4'" >> $k.txt; done
 ffmpeg -y -v error $(for i in $(seq -w 1 12); do echo -n "-i $A/${i}_$k.wav "; done) -filter_complex "concat=n=12:v=0:a=1" $k.wav
 ffmpeg -y -v error -f concat -safe 0 -i $k.txt -i $k.wav -c:v copy -c:a aac -b:a 160k -ac 2 -movflags +faststart railway_12_$k.mp4; done
