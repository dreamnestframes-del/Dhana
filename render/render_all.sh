#!/usr/bin/env bash
# Full render: video frames (parallel workers) -> H.264 segments -> concat -> mux synthesised SFX track.
#   bash render/render_all.sh [workers=4]
# Output: output/escalator_brush_180s_9x16.mp4 (1080x1920, 30 fps, 180 s, no narration)
set -euo pipefail
cd "$(dirname "$0")/.."
W=${1:-4}; FPS=30; TOTAL=$((180 * FPS))
SEG=output/segments; mkdir -p "$SEG" audio
node render/export_timeline.mjs
python3 render/sfx.py audio/sfx_track.wav > output/sfx.log 2>&1 &
SFX_PID=$!
per=$(( (TOTAL + W - 1) / W )); pids=()
: > "$SEG/list.txt"
for ((i = 0; i < W; i++)); do
  a=$((i * per)); b=$(( (i + 1) * per )); (( b > TOTAL )) && b=$TOTAL
  node render/capture.mjs $a $b "$SEG/seg_$i.mp4" > "$SEG/seg_$i.log" 2>&1 &
  pids+=($!); echo "file 'seg_$i.mp4'" >> "$SEG/list.txt"
done
for p in "${pids[@]}"; do wait "$p"; done
wait $SFX_PID
ffmpeg -y -loglevel error -f concat -safe 0 -i "$SEG/list.txt" -c copy output/video_only.mp4
ffmpeg -y -loglevel error -i output/video_only.mp4 -i audio/sfx_track.wav -map 0:v -map 1:a -c:v copy \
  -c:a aac -b:a 192k -ar 48000 -af "loudnorm=I=-24:TP=-2:LRA=11" -t 180 -movflags +faststart output/escalator_brush_180s_9x16.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames:format=duration -of compact output/escalator_brush_180s_9x16.mp4
echo RENDER_DONE
