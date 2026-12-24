import subprocess,re
def ff(*a):subprocess.run(["ffmpeg","-y","-loglevel","error",*map(str,a)],check=True)
# (source start, source end, film time)
N=[(0,6.1,1.0),(6.3,10.15,7.8),(10.3,12.5,14.2),(12.65,15.85,19.8),(16.03,17.85,26.3),(18.0,20.98,29.2),(21.2,22.27,33.7),(22.35,23.4,36.4),(23.57,25.25,41.0),(25.4,28.4,46.2),(28.5,31.05,52.8),(31.15,32.9,58.1),(33.0,35.87,60.9),(35.97,39.5,66.0),(39.55,41.95,73.0),(42.1,44.43,80.2)]
f="";l=""
for i,(a,b,t) in enumerate(N):
    f+=f"[0:a]atrim={a}:{b},asetpts=N/SR/TB,afade=t=in:d=0.04,afade=t=out:st={b-a-.08:.2f}:d=0.08,adelay={int(t*1000)}:all=1[n{i}];";l+=f"[n{i}]"
f+=f"{l}amix={len(N)}:duration=longest:normalize=0,highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=160,loudnorm=I=-16:TP=-2:LRA=11,aresample=48000,apad,atrim=0:89.125,pan=stereo|c0=c0|c1=c0,asplit[v][k];"
# smooth gain: 0 dB while the voice speaks, +G dB in the gaps
import numpy as np
G=5.0;fs=100;n=int(89.125*fs)+1;t0=np.arange(n)/fs;g=np.ones(n)
for a,b,t in N:g[(t0>t-.45)&(t0<t+b-a+.35)]=0
g[t0>85]*=1
k=np.hanning(61);k/=k.sum();g=np.convolve(np.pad(g,30,"edge"),k,"valid")
import soundfile as sf
subprocess.run(["ffmpeg","-y","-loglevel","error","-i","nar48.wav","-i","fin/a.wav","-filter_complex",f+"[v][k]amix=2:normalize=0,volume=0.5[vo];[1:a]anull[b];[b][vo2]amix=1[x]" if 0 else f.replace(",asplit[v][k];","[v]"),"-map","[v]","fin/voice.wav"],check=True)
subprocess.run(["ffmpeg","-y","-loglevel","error","-i","fin/a.wav","-i","fin/voice.wav","-filter_complex","[0:a]volume=0.8[b];[b][1:a]sidechaincompress=threshold=0.02:ratio=5:attack=120:release=700:knee=4[d]","-map","[d]","-c:a","pcm_f32le","fin/bed.wav"],check=True)
bed,r=sf.read("fin/bed.wav");v,_=sf.read("fin/voice.wav");m=min(len(bed),len(v));bed,v=bed[:m],v[:m]
env=10**(np.interp(np.arange(m)/r,t0,g)*G/20)
old=bed+v;new=bed*env[:,None]+v
sf.write("fin/new_raw.wav",new,r,subtype="FLOAT")
rms=lambda x,a,b:20*np.log10(np.sqrt((x[int(a*r):int(b*r)]**2).mean())+1e-9)
for a,b,w in[(20,22.5,"voice"),(46.5,49,"voice"),(23.5,25.3,"gap"),(38,39.2,"gap"),(43.3,45.5,"gap"),(50,51.2,"gap"),(55.5,57.5,"gap"),(70,72,"gap"),(76,79.5,"gap"),(83,87,"gap")]:print(w,a,b,"bed old %.1f new %.1f | voice %.1f"%(rms(bed,a,b),rms(bed*env[:,None],a,b),rms(v,a,b)))
subprocess.run(["ffmpeg","-y","-loglevel","error","-i","fin/new_raw.wav","-af","volume=-0.4dB,alimiter=limit=0.82:attack=5:release=80:level=0","-ar","48000","fin/mix2.wav"],check=True)
