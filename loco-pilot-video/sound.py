"""Final mix: narration + field recordings + score, with speech-keyed ducking.
usage: sound.py <tts dir> <recordings dir> <music.wav> <out.wav>   (recordings: FSD50K clip ids, all CC0)"""
import json,sys,subprocess,wave,numpy as np
SR=48000; W,FX,MU,O=sys.argv[1:5]; info=json.load(open('shots.json')); D=info['dur']; a=info['shots']+[D]; TL=json.load(open('timeline.json')); N=int(D*SR); t=np.arange(N)/SR; r=np.random.default_rng(3)
KN=info['knots']
def at(i,x):   # moment in the film for choreography second x of shot i
    k=KN[i]; return a[i]+float(np.interp(x,[p[1] for p in k],[p[0] for p in k]))
def load(p,ch=2,af='anull',ss=0,d=None):
    c=['ffmpeg','-v','error','-ss',str(ss)]+(['-t',str(d)] if d else [])+['-i',p,'-af',af,'-ac',str(ch),'-ar',str(SR),'-f','f32le','-']
    return np.frombuffer(subprocess.check_output(c),np.float32).reshape(-1,ch).astype(np.float64)
rms=lambda x:np.sqrt((x**2).mean())
def rec(i,ss,d,af='anull',lv=-20,fi=.03,fo=.2):  # slice, level to lv dBFS rms, fade
    x=load(f'{FX}/{i}.wav',2,af,ss,d); x*=10**(lv/20)/rms(x); n=len(x); k,m=int(fi*SR),int(fo*SR); x[:k]*=np.linspace(0,1,k)[:,None]; x[n-m:]*=np.linspace(1,0,m)[:,None]; return x
def loop(i,ss,d,af,lv,xf=.6):
    x=rec(i,ss,d,af,lv,xf,xf); s=len(x)-int(xf*SR); o=np.zeros((N+len(x),2))
    for j in range(0,N,s): o[j:j+len(x)]+=x
    return o[:N]
bed=np.zeros((N,2)); fx=np.zeros((N,2))
def put(b,x,at,g=1,pan=0):
    i=int(at*SR); k=max(0,-i); i=max(0,i); n=min(len(x)-k,N-i)
    if n>0: b[i:i+n]+=x[k:k+n]*g*np.array([1-max(0,pan),1+min(0,pan)])
def smooth(v,s):
    k=int(s*SR); c=np.cumsum(np.concatenate([np.full(k,v[0]),v,np.full(k,v[-1])])); return ((c[k:]-c[:-k])/k)[k//2:k//2+N]
def lane(shots,val=1.,s=.18):
    v=np.zeros(N)
    for i in shots: v[int(a[i]*SR):int(a[i+1]*SR)]=val if np.isscalar(val) else val[i]
    return v
# --- continuous beds, chosen by where the camera is
CAB=[3,4,6,7,8,9,10,11,12,13,14,25,26,27]; EXT=[0,1,2,5,15,16,17,18,20,21,23,28]
cab=loop(432372,.3,5.2,'highpass=f=45,lowpass=f=2200',-25); ext=loop(402074,0,5.8,'highpass=f=45,lowpass=f=5200',-25,.35); nite=loop(162438,2,10,'highpass=f=1800,lowpass=f=9000',-36,1.2)
vc=lane(CAB); ve=lane(EXT)+lane([24],.45); ve[int((at(23,2.3))*SR):int(a[24]*SR)]=.45
for i,d in((18,5.2),(21,4.4)):   # train slows to a stand
    s=int(a[i]*SR); n=int((at(i,d)-a[i])*SR); e=int(a[i+1]*SR); ve[s:s+n]*=np.linspace(1,0,n)**.7; ve[s+n:e]=0
bed+=cab*smooth(vc,.15)[:,None]+ext*smooth(ve,.15)[:,None]*.9; bed+=nite*smooth(lane([0,2,18,19,20,21,22])*1.0+.0,.3)[:,None]
# --- events
HF='highpass=f=120,lowpass=f=6500'
put(fx,rec(174882,3.5,5.5,'anull',-19,1.2,1.5),a[1]-1.9,1,.0)                 # real pass-by
put(fx,rec(278176,11.35,1.5,HF+',aecho=0.8:0.7:90|210:0.25|0.15',-21,.02,.45),.15,1,-.25)
def click(ss,lv=-24): return rec(402461,ss,.45,'highpass=f=150',lv,.002,.25)
put(fx,click(0),at(12,.35)); put(fx,rec(278176,11.35,1.25,HF+',lowpass=f=2600',-22,.02,.3),at(12,1.5)); put(fx,rec(393663,.35,1.3,'lowpass=f=6000',-26,.02,.7),at(12,3.0)); put(fx,click(2.45),at(12,4.85))
put(fx,click(9.55,-25),at(8,4.65)); put(fx,rec(393663,.35,1.8,'lowpass=f=6000',-24,.02,1),at(8,4.75))
bz=lambda d,lv: rec(418898,.3,d,'highpass=f=250,lowpass=f=3400',lv,.02,.06)
for i in range(3): put(fx,bz(.22,-31),at(13,1.25)+i*.8)
for i in range(int((a[15]-a[14])/.62)): put(fx,bz(.42,-24.5),at(14,.03)+i*.62)
air=rec(388568,.0,3.4,'highpass=f=300,lowpass=f=9000',-23,.05,1.6); put(fx,rec(393663,.35,2.2,'lowpass=f=7000',-21,.01,1.2),at(15,1.4)); put(fx,air,at(15,1.6),.8); put(fx,rec(388565,0,4.4,'highpass=f=300,lowpass=f=9000',-23,.08,2.2),at(17,.6))
sq=lambda d,lv: rec(187313,14.2-d if d<7 else 7,d,'highpass=f=500,lowpass=f=5200,afftdn=nr=12',lv,.7,1.4)
put(fx,sq(3.0,-28),at(17,2.6)); put(fx,sq(5.4,-26),at(18,.1)); put(fx,sq(4.6,-26),at(21,.1)); put(fx,air,at(21,4.1),.7)
put(fx,rec(388568,.2,.7,'highpass=f=900,lowpass=f=2600',-33,.01,.05),at(24,1.45)); put(fx,rec(388568,.9,.8,'highpass=f=900,lowpass=f=2600',-32,.01,.05),at(24,3.75)); put(fx,click(14.45),at(24,5.55)); put(fx,rec(393663,.35,1.9,'lowpass=f=6000',-24,.01,1),at(24,5.7))
put(fx,click(2.45),at(25,3.55)); put(fx,click(2.45,-26),at(25,5.05))
put(fx,rec(278176,11.35,1.5,HF+',aecho=0.8:0.7:120|260:0.3|0.2',-25,.02,.5),at(28,3.9),1,.3)
# --- score
mus=load(MU,2)[:N]; mus=np.pad(mus,((0,N-len(mus)),(0,0))); mus*=10**(-23/20)/rms(mus)
# --- narration
nar=np.zeros(N); VG=(10**(-17/20)/np.median([rms(load(f"{W}/{l['i']:02d}.wav",1)) for l in TL]))**.5   # half levelling keeps the performance
for l in TL:
    w=load(f"{W}/{l['i']:02d}.wav",1,'highpass=f=85,equalizer=f=250:t=q:w=1:g=-1.5,equalizer=f=3000:t=q:w=1.2:g=2.5,acompressor=threshold=-22dB:ratio=2.2:attack=6:release=90')[:,0]; w*=(10**(-17/20)/rms(w))**.5*VG; j=int(l['t']*SR); w=w[:N-j]; nar[j:j+len(w)]+=w
pres=smooth((smooth(np.abs(nar),.05)>.012).astype(float),.30); pres=np.clip(np.maximum(pres,np.roll(pres,-int(.12*SR)))*1.6,0,1)
def bandsplit(x):   # speech band 500-4500 Hz vs the rest
    f=np.fft.rfft(x,axis=0); q=np.fft.rfftfreq(len(x),1/SR); m=1/(1+(500/np.maximum(q,1))**4)/(1+(q/4500)**4); b=np.fft.irfft(f*m[:,None],len(x),axis=0); return b,x-b
db=lambda v:10**(v/20); G=lambda d:db(d*pres)[:,None]
mb,mr=bandsplit(mus); bb,br=bandsplit(bed); fb,fr=bandsplit(fx)
back=.5*(mb*G(-19)+mr*G(-11)+bb*G(-18)+br*G(-11)+fb*G(-16)+fr*G(-10))
# safety net: hold the background at least 17 dB under the voice, moment by moment
q=lambda x,s:np.sqrt(np.maximum(smooth((x**2 if x.ndim==1 else (x**2).mean(1)),s),1e-12))
lim=np.minimum(1,q(nar,.5)*db(-17)/q(back,.25)); back*=smooth(np.where(pres>.6,lim,1.0),.15)[:,None]
m=nar[:,None]+back; m*=np.minimum(1,(D-t)/.9)[:,None]; m=np.tanh(m*1.1)/1.1
sp=pres>.9; ga=pres<.1; print('speech vs background, in speech: %.1f dB | background lift in gaps: %.1f dB'%(20*np.log10(rms(nar[sp])/rms(back[sp])),20*np.log10(rms(back[ga])/rms(back[sp]))))
worst=sorted((round(20*np.log10(rms(nar[int(l['t']*SR):int((l['t']+l['d'])*SR)])/rms(back[int(l['t']*SR):int((l['t']+l['d'])*SR)])),1),l['i']) for l in TL); print('lowest margins',worst[:6])
def save(p,x):
    f=wave.open(p,'wb'); f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes()); f.close()
save(O+'.raw.wav',m); subprocess.run(['ffmpeg','-y','-v','error','-i',O+'.raw.wav','-af','loudnorm=I=-15:TP=-1.5:LRA=11:linear=true','-ar','48000',O],check=True)
