R=/home/user/Dhana/film
G="colorbalance=rm=0.05:bm=-0.07:rh=0.05:bh=-0.09,eq=contrast=1.04:saturation=1.05,noise=alls=4:allf=t,format=yuv420p"
U="scale=1920:824:flags=lanczos,unsharp=5:5:0.5"
mk(){ D=$(ffprobe -v error -select_streams v -show_entries stream=duration -of csv=p=0 $2); E=$(python3 -c "print(round($D-0.6,3))")
 ffmpeg -y -loglevel error -i $2 -ss $5 -i $4 -i sfx$1.wav -filter_complex "[0:v]$3[v];[1:a]atrim=0:$D,asetpts=N/SR/TB,loudnorm=I=-18:TP=-2,aresample=48000,volume=$6,afade=t=in:d=${8:-0.5}[m];[2:a]loudnorm=I=-21:TP=-3,aresample=48000,volume=$7[s];[m][s]amix=2:duration=longest:normalize=0,atrim=0:$D,afade=t=out:st=$E:d=0.6,alimiter=limit=0.8:level=0[a]" -map "[v]" -map "[a]" -c:v libx264 -crf 20 -preset fast -c:a aac -b:a 192k -movflags +faststart $R/$1.mp4; }
