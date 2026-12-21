#!/usr/bin/env bash
# Join rendered parts and add the final audio mix.
set -euo pipefail
cd "$(dirname "$0")/.."
ffmpeg -y -v error -f concat -safe 0 -i output/parts/list.txt -c copy output/video_noaudio.mp4
ffmpeg -y -v error -i output/video_noaudio.mp4 -i audio/final_mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output/sea_salt_9x16_final.mp4
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate -of compact output/sea_salt_9x16_final.mp4
