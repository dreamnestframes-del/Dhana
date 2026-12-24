R=/home/user/Dhana/film
G="colorbalance=rm=0.05:bm=-0.07:rh=0.05:bh=-0.09,eq=contrast=1.04:saturation=1.05,noise=alls=4:allf=t,format=yuv420p"
U="scale=1920:824:flags=lanczos,unsharp=5:5:0.5"
mk(){ D=$(ffprobe -v error -select_streams v -show_entries stream=duration -of csv=p=0 $2); E=$(python3 -c "print(round($D-0.6,3))")
 ffmpeg -y -loglevel error -i $2 -ss $5 -i $4 -i sfx$1.wav -filter_complex "[0:v]$3[v];[1:a]atrim=0:$D,asetpts=N/SR/TB,loudnorm=I=-18:TP=-2,aresample=48000,volume=$6,afade=t=in:d=${8:-0.5}[m];[2:a]loudnorm=I=-21:TP=-3,aresample=48000,volume=$7[s];[m][s]amix=2:duration=longest:normalize=0,atrim=0:$D,afade=t=out:st=$E:d=0.6,alimiter=limit=0.8:level=0[a]" -map "[v]" -map "[a]" -c:v libx264 -crf 20 -preset fast -c:a aac -b:a 192k -movflags +faststart $R/$1.mp4; }
mk 01 big01.mp4 "crop=1024:440:0:14,$U,$G" musA1.wav 8.8 1 0.8 &
mk 07 rain07.mp4 "colorbalance=bm=-0.02:bh=-0.04,eq=contrast=1.08:brightness=-0.03:saturation=0.88,noise=alls=4:allf=t,format=yuv420p" musB.wav 7.2 0.7 1.3 2.5 &
wait
mk 10 big10.mp4 "crop=1024:440:0:110,$U,$G" musC.wav 14.5 1 0.7 &
mk 11 big11.mp4 "crop=1024:440:0:8,$U,$G" musC.wav 21.5 1 0.8 &
wait
ffmpeg -y -loglevel error -i $R/01.mp4 -i $R/07.mp4 -i $R/10.mp4 -i $R/11.mp4 -filter_complex "[0:v]settb=1/24[a];[1:v]settb=1/24[b];[2:v]settb=1/24[c];[3:v]settb=1/24[d];[a][b]xfade=fade:duration=0.5:offset=6.5[e];[e][c]xfade=fade:duration=0.5:offset=12[f];[f][d]xfade=fade:duration=0.5:offset=18.5,fade=t=out:st=24.8:d=0.7[v];[0:a]atrim=0:7,asetpts=N/SR/TB[a0];[1:a]atrim=0:6,asetpts=N/SR/TB[a1];[2:a]atrim=0:7,asetpts=N/SR/TB[a2];[a0][a1]acrossfade=d=0.5[g];[g][a2]acrossfade=d=0.5[h];[h][3:a]acrossfade=d=0.5[k]" -map "[v]" -map "[k]" -c:v libx264 -crf 21 -preset fast -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart $R/preview.mp4
for f in 01 07 10 11 preview; do echo $f $(ffprobe -v error -show_entries stream=codec_type,duration,width,height -of csv=p=0 $R/$f.mp4 | tr '\n' ' ') $(ffmpeg -hide_banner -i $R/$f.mp4 -af volumedetect -vn -f null - 2>&1 | grep -oE '(mean|max)_volume: [-0-9.]+' | tr '\n' ' ') $(du -h $R/$f.mp4 | cut -f1); done
