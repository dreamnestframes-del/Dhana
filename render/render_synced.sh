#!/usr/bin/env bash
# Voice-synced final cut: scene timings come from timeline/voice_sync.json (made by render/sync_voice.py).
#   bash render/render_synced.sh [workers=4]
# Output: output/escalator_brush_final_with_voice.mp4
set -euo pipefail
cd "$(dirname "$0")/.."
W=${1:-4}; PLAN=timeline/voice_sync.json
FR=$(python3 -c "import json;print(json.load(open('$PLAN'))['frames'])")
TOTAL=$(python3 -c "import json;print(json.load(open('$PLAN'))['total'])")
SEG=output/segments_sync; mkdir -p "$SEG"
python3 render/sfx.py audio/sfx_synced.wav --sync "$PLAN" > output/sfx_sync.log 2>&1
per=$(( (FR + W - 1) / W )); pids=()
: > "$SEG/list.txt"
for ((i = 0; i < W; i++)); do
  a=$((i * per)); b=$(( (i + 1) * per )); (( b > FR )) && b=$FR
  node render/capture.mjs $a $b "$SEG/seg_$i.mp4" 30 --sync "$PLAN" > "$SEG/seg_$i.log" 2>&1 &
  pids+=($!); echo "file 'seg_$i.mp4'" >> "$SEG/list.txt"
done
for p in "${pids[@]}"; do wait "$p"; done
ffmpeg -y -loglevel error -f concat -safe 0 -i "$SEG/list.txt" -c copy output/video_synced_only.mp4
# voice on top; SFX normalised low and ducked under the voice
ffmpeg -y -loglevel error -i output/video_synced_only.mp4 -i audio/voice_synced.wav -i audio/sfx_synced.wav -filter_complex \
  "[2:a]loudnorm=I=-27:TP=-4:LRA=11[sfx];[1:a]asplit=2[vo][vk];[sfx][vk]sidechaincompress=threshold=0.04:ratio=3:attack=30:release=350[duck];[vo][duck]amix=inputs=2:normalize=0,alimiter=limit=0.9[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -ar 48000 -t "$TOTAL" -movflags +faststart output/escalator_brush_final_with_voice.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration:format=duration -of compact output/escalator_brush_final_with_voice.mp4
echo RENDER_DONE
