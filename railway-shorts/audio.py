# narration (Google TTS guide) + synthesized sfx -> 10 s wav per clip.  usage: audio.py <voice_dir> <out_dir>
import sys,subprocess,wave,numpy as np,os
vd,od=sys.argv[1:3];SR=48000;N=SR*10;os.makedirs(od,exist_ok=True);rg=np.random.default_rng(3);t=np.arange(N)/SR
def dur(f):return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f],capture_output=True,text=True).stdout)
def load(f,af='anull'):return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-af',af,'-ar',str(SR),'-ac','1','-f','f32le','-'],capture_output=True).stdout,np.float32)
def band(lo,hi):
    F=np.fft.rfft(rg.normal(size=N));f=np.fft.rfftfreq(N,1/SR);F*=((f>lo)&(f<hi))/np.maximum(f,40)**.8;x=np.fft.irfft(F,N);return x/np.abs(x).max()
env=lambda *p:np.interp(t,*zip(*p))
# rumble envelope per clip (time, level)
E={1:[(0,.3),(6,.9),(9.5,.2)],2:[(0,.5),(10,.6)],3:[(0,.6),(6.5,.2),(7,0)],4:[(0,.4),(3.4,.8),(4.3,.1),(8.4,.1),(10,.5)],5:[(0,.4),(5,.1),(6,.2),(10,.8)],6:[(0,1),(3,.3),(3.6,.05)],7:[(0,0),(7,0),(7.4,.5),(10,.5)],8:[(0,.3),(3,.9),(8,.7),(10,.3)],9:[(0,0),(7.2,0),(8,1),(10,.9)],10:[(0,.15),(5.6,.15),(10,.8)],11:[(0,.4),(7.5,.4),(7.9,.1)],12:[(0,.05),(2.8,.2),(3.8,1),(6.3,1),(8,.2),(10,.05)]}
def thud(x,at,f=70,g=.5):
    i=int(at*SR);k=np.arange(int(.35*SR))/SR;s=np.sin(2*np.pi*f*k)*np.exp(-k*14)*g+rg.normal(size=len(k))*np.exp(-k*60)*g*.5;x[i:i+len(k)]+=s[:N-i]
for c in range(1,13):
    x=(band(30,260)*.8+band(300,2500)*.35)*env(*E[c])*.5+band(1500,6000)*.02
    if c in(1,2,5,8,9,12):
        for k in np.arange(.3,9.5,.75):
            l=np.interp(k,*zip(*E[c]))
            if l>.35: thud(x,k,90,.1*l);thud(x,k+.13,90,.1*l)
    if c==7: thud(x,7.45,60,.5)
    if c==9: thud(x,3.95,140,.45)
    if c==11: thud(x,7.6,55,.7)
    if c==12:
        for k in np.arange(.5,8.3,.34):
            i=int(k*SR);q=np.arange(int(.3*SR))/SR;x[i:i+len(q)]+=(np.sin(2*np.pi*1180*q)+.5*np.sin(2*np.pi*2790*q))*np.exp(-q*13)*.05
    x*=np.minimum(1,np.minimum(t/.15,(10-t)/.15))
    f=f'{vd}/{c:02}.wav'; amb=x*.35; y=amb.copy()
    if os.path.exists(f):
        sp=max(1,dur(f)/9.45);v=load(f,f'atempo={sp:.4f},loudnorm=I=-16:TP=-1.5');v=v[:N-int(.25*SR)];y=x*.17;y[int(.25*SR):int(.25*SR)+len(v)]+=v;print(c,'tempo',round(sp,3),'ends',round(.25+len(v)/SR,2))
    for n,a in(('voice',y),('sfx',amb)):
        a=np.clip(a,-.97,.97)
        with wave.open(f'{od}/{c:02}_{n}.wav','wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((a*32767).astype('<i2').tobytes())
