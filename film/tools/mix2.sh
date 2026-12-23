. ./lib.sh
mk 02 big02b.mp4 "crop=1024:440:0:'if(lt(n,36),33+29*n/36,if(lt(n,108),62-24*(n-36)/72,38-36*(n-108)/37))',$U,$G" musD1.wav 7.6 0.85 0.7 0.8 &
mk 04 big04.mp4 "crop=1024:440:0:50,$U,$G" musD1.wav 13.6 0.85 0.9 &
wait
mk 08 rain08.mp4 "eq=contrast=1.06:saturation=0.9,noise=alls=4:allf=t,format=yuv420p" musE1.wav 10 0.9 0.9 0.8
python3 - <<'E'
import subprocess
R="/home/user/Dhana/film/";ids=["01","02","04","07","08","10","11"];n=dict(zip(ids,[168,144,168,144,143,168,168]))
f="";off=0
for i,k in enumerate(ids):
    d=n[k]/24
    f+=f"[{i}:v]trim=end_frame={n[k]},setpts=PTS-STARTPTS,fps=24,settb=1/24,format=yuv420p[v{i}];[{i}:a]atrim=0:{d},asetpts=N/SR/TB[a{i}];"
v,a="v0","a0";tot=n["01"]/24
for i in range(1,7):
    f+=f"[{v}][v{i}]xfade=fade:duration=0.5:offset={tot-0.5:.4f}[x{i}];[{a}][a{i}]acrossfade=d=0.5[y{i}];"
    v,a=f"x{i}",f"y{i}";tot+=n[ids[i]]/24-.5
f+=f"[{v}]fade=t=out:st={tot-.8:.3f}:d=0.8[V]"
subprocess.run(["ffmpeg","-y","-loglevel","error"]+sum([["-i",R+k+".mp4"] for k in ids],[])+["-filter_complex",f,"-map","[V]","-map",f"[{a}]","-c:v","libx264","-crf","21","-preset","fast","-c:a","aac","-b:a","192k","-movflags","+faststart",R+"preview.mp4"],check=True);print("total",tot)
E
for f in 02 04 08 preview; do echo $f $(ffprobe -v error -show_entries stream=codec_type,duration,width,height -of csv=p=0 $R/$f.mp4 | tr '\n' ' ') $(ffmpeg -hide_banner -i $R/$f.mp4 -af volumedetect -vn -f null - 2>&1 | grep -oE '(mean|max)_volume: [-0-9.]+' | tr '\n' ' ') $(du -h $R/$f.mp4 | cut -f1); done
