import subprocess,re
def ff(*a):subprocess.run(["ffmpeg","-y","-loglevel","error",*map(str,a)],check=True)
# (source start, source end, film time)
N=[(0,6.1,1.0),(6.3,10.15,7.8),(10.3,12.5,14.2),(12.65,15.85,19.8),(16.03,17.85,26.3),(18.0,20.98,29.2),(21.2,22.27,33.7),(22.35,23.4,36.4),(23.57,25.25,41.0),(25.4,28.4,46.2),(28.5,31.05,52.8),(31.15,32.9,58.1),(33.0,35.87,60.9),(35.97,39.5,66.0),(39.55,41.95,73.0),(42.1,44.43,80.2)]
f="";l=""
for i,(a,b,t) in enumerate(N):
    f+=f"[0:a]atrim={a}:{b},asetpts=N/SR/TB,afade=t=in:d=0.04,afade=t=out:st={b-a-.08:.2f}:d=0.08,adelay={int(t*1000)}:all=1[n{i}];";l+=f"[n{i}]"
f+=f"{l}amix={len(N)}:duration=longest:normalize=0,highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=160,loudnorm=I=-16:TP=-2:LRA=11,aresample=48000,apad,atrim=0:89.125,pan=stereo|c0=c0|c1=c0,asplit[v][k];"
f+="[1:a]volume=0.8[b];[b][k]sidechaincompress=threshold=0.02:ratio=5:attack=120:release=700:knee=4[d];[d][v]amix=2:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=14,aresample=48000[a]"
ff("-i","nar48.wav","-i","fin/a.wav","-filter_complex",f,"-map","[a]","fin/mix.wav")
