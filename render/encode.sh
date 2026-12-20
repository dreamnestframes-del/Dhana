#!/usr/bin/env bash
# Synthesize + master the SFX and encode the final MP4 (1080x1920, 30 fps, H.264 + AAC).
#
#   render/encode.sh                         SFX-only video from render/frames
#   render/encode.sh --voice                 + audio/voice_aligned.wav (after tools/sync_voice.py)
#   render/encode.sh --frames DIR --voice    use another frame folder
#   add --remux to only rebuild the sound and swap it into the existing videos
#   --plan FILE: audio plan to synthesize (default render/audio_plan.json, written by the last frame export)
set -euo pipefail
cd "$(dirname "$0")/.."
FRAMES=render/frames; VOICE=0; REMUX=0; PLAN=render/audio_plan.json
while [ $# -gt 0 ]; do case "$1" in --frames) FRAMES="$2"; shift 2;; --voice) VOICE=1; shift;; --remux) REMUX=1; shift;; --plan) PLAN="$2"; shift 2;; *) echo "unknown arg $1"; exit 1;; esac; done
mkdir -p out
N=$(ls "$FRAMES"/f_*.jpg | wc -l); echo "frames: $N"

# 1) synthesize every SFX event + automated beds from the timeline's audio plan
python3 audio/gen_sfx.py "$PLAN" audio/sfx_mix.wav

# 2) master: gentle compression, two-pass linear loudness normalisation (keeps the dynamics)
norm() { # in out target_LUFS prefilter
  local J; J=$(ffmpeg -hide_banner -i "$1" -af "$4loudnorm=I=$3:LRA=18:TP=-1.5:print_format=json" -f null - 2>&1 | sed -n '/^{/,/^}/p')
  g() { echo "$J" | python3 -c "import json,sys;print(json.load(sys.stdin)['$1'])"; }
  ffmpeg -v error -y -i "$1" -af "$4loudnorm=I=$3:LRA=18:TP=-1.5:measured_I=$(g input_i):measured_LRA=$(g input_lra):measured_TP=$(g input_tp):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true" -ar 48000 -c:a pcm_s24le "$2"
}
norm audio/sfx_mix.wav audio/sfx_master.wav -19 "acompressor=threshold=-24dB:ratio=2.5:attack=10:release=400,"
AUDIO=audio/sfx_master.wav; NAME=how_elevators_prevent_falling_sfx

# 3) optional voice: SFX ducked under the narration, final loudness -14 LUFS (Shorts/Reels)
if [ "$VOICE" = 1 ]; then
  ffmpeg -v error -y -i audio/sfx_master.wav -i audio/voice_aligned.wav -filter_complex \
   "[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0,highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=5:release=150,volume=1.6,apad[v];\
    [v]asplit=2[v1][v2];[0:a][v1]sidechaincompress=threshold=0.04:ratio=5:attack=30:release=450[duck];\
    [duck][v2]amix=inputs=2:normalize=0:duration=first" -ar 48000 -c:a pcm_s24le audio/mix_voice_raw.wav
  norm audio/mix_voice_raw.wav audio/final_mix.wav -14 ""
  AUDIO=audio/final_mix.wav; NAME=how_elevators_prevent_falling_voice
fi

# 4) encode (or, with --remux, only replace the audio of the existing videos)
if [ "$REMUX" = 1 ]; then
  for V in "out/$NAME.mp4" "out/${NAME}_share.mp4"; do
    B=$([ "$V" = "out/$NAME.mp4" ] && echo 256k || echo 192k)
    ffmpeg -v error -y -i "$V" -i "$AUDIO" -map 0:v -map 1:a -c:v copy -c:a aac -b:a $B -ar 48000 -shortest -movflags +faststart "$V.tmp.mp4" && mv "$V.tmp.mp4" "$V"
    ffprobe -v error -show_entries format=duration:stream=codec_name,nb_frames -of compact "$V"
  done
  exit 0
fi
ffmpeg -v error -stats -y -framerate 30 -i "$FRAMES/f_%05d.jpg" -i "$AUDIO" \
  -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -profile:v high -r 30 \
  -c:a aac -b:a 256k -ar 48000 -shortest -movflags +faststart "out/$NAME.mp4"
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate,nb_frames -of compact "out/$NAME.mp4"
echo "-> out/$NAME.mp4"

# 5) share copy (~4 Mbps, < 100 MB so it fits in git)
PL=$(mktemp -u)
ffmpeg -v error -y -framerate 30 -i "$FRAMES/f_%05d.jpg" -c:v libx264 -preset slow -b:v 3800k -pass 1 -passlogfile "$PL" -pix_fmt yuv420p -an -f null /dev/null
ffmpeg -v error -y -framerate 30 -i "$FRAMES/f_%05d.jpg" -i "$AUDIO" -c:v libx264 -preset slow -b:v 3800k -maxrate 6000k -bufsize 8000k \
  -pass 2 -passlogfile "$PL" -pix_fmt yuv420p -profile:v high -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart "out/${NAME}_share.mp4"
rm -f "$PL"*
ls -la "out/${NAME}_share.mp4"
