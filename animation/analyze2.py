import numpy as np, subprocess, json
sr=22050; fps=30
raw=subprocess.run(["ffmpeg","-v","quiet","-i","../audio/in.mp3","-ac","1","-ar",str(sr),"-f","f32le","-"],capture_output=True).stdout
x=np.frombuffer(raw,dtype=np.float32)
hop=sr/fps; n=int(len(x)/hop)+1; N=1024; win=np.hanning(N); f=np.fft.rfftfreq(N,1/sr)
rms=[];low=[];mid=[];high=[]
for i in range(n):
    c=int(i*hop); seg=x[max(0,c-N//2):c+N//2]
    if len(seg)<N: seg=np.pad(seg,(0,N-len(seg)))
    rms.append(np.sqrt(np.mean(seg**2)))
    sp=np.abs(np.fft.rfft(seg*win))
    low.append(sp[(f>150)&(f<700)].sum()); mid.append(sp[(f>700)&(f<2200)].sum()); high.append(sp[(f>2500)&(f<8000)].sum())
rms,low,mid,high=map(np.array,(rms,low,mid,high))
tot=low+mid+high+1e-9
def norm(a): return (a/np.percentile(a,97)).clip(0,1.15)
def smooth(a,att,rel):
    o=np.zeros_like(a); v=0
    for i,s in enumerate(a): v+=(s-v)*(att if s>v else rel); o[i]=v
    return o
r=norm(rms)
mouth=smooth(r,0.75,0.45)           # fast envelope for jaw
env=smooth(r,0.6,0.12)
flux=np.maximum(0,np.diff(r,prepend=0)); onset=(flux>np.percentile(flux,93)).astype(int)
gate=(mouth>0.08).astype(float)
R=lambda a: np.round(a,3).tolist()
json.dump({"fps":fps,"duration":len(x)/sr,"env":R(env),"mouth":R(mouth),
  "lowR":R(smooth(low/tot,0.5,0.5)*gate),"highR":R(smooth(high/tot,0.5,0.5)*gate),
  "low":R(smooth(norm(low),0.6,0.12)),"high":R(smooth(norm(high),0.6,0.12)),"onset":onset.tolist()},open("audio.json","w"))
print(n, np.percentile(low/tot,[10,50,90]), np.percentile(high/tot,[10,50,90]))
