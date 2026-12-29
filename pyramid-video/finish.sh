#!/bin/bash
# finish.sh <python> <framedir> <segdir> <mix.wav> <out.mp4>: post-process all shots, crossfade, mux
H=$(dirname "$(readlink -f "$0")"); mkdir -p "$3"
for i in $(seq -w 1 20); do [ -f "$2/$i/done" ] && { [ -s "$3/$i.ok" ] || echo $i; }; done | OPENBLAS_NUM_THREADS=1 xargs -r -P 4 -I{} sh -c "'$1' '$H/post.py' {} '$2' '$3/{}.mp4' && echo ok > '$3/{}.ok'"
[ $(ls "$3"/*.ok | wc -l) = 20 ] || { echo "segments incomplete"; exit 1; }
python3 - "$H" "$3" "$4" "$5" <<'P'
import sys, os, json, subprocess
H, S, A, O = sys.argv[1:]; d = list(json.load(open(os.environ.get('DUR', H+'/durations.json'))).values()); X = .5; f = []; p = '[0:v]'; t = 0
for i in range(1, 20): t += d[i-1]; f.append(f'{p}[{i}:v]xfade=transition=fade:duration={X}:offset={t:.3f}[x{i}]'); p = f'[x{i}]'
if os.environ.get('SUBS'): f.append(f"{p}ass={os.environ['SUBS']}:fontsdir={os.path.dirname(os.environ['SUBS'])}/fonts[s]"); p = '[s]'   # running captions
c = ['ffmpeg', '-v', 'error', '-y']
for i in range(20): c += ['-i', f'{S}/{i+1:02d}.mp4']
c += ['-i', A, '-filter_complex', ';'.join(f), '-map', p, '-map', '20:a', '-t', f'{sum(d):.3f}', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11', '-ar', '48000', '-movflags', '+faststart', O]
subprocess.run(c, check=True)
P
