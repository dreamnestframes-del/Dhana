"""Mixes narration with synthesised train sound design. usage: sound.py <tts dir> <shots.json> <out.wav>"""
import json,sys,subprocess,numpy as np
from numpy.random import default_rng
SR=48000; W,SH,O=sys.argv[1:4]; info=json.load(open(SH)); D=info['dur']; a=info['shots']; TL=json.load(open('timeline.json')); N=int(D*SR); r=default_rng(3)
t=np.arange(N)/SR; sfx=np.zeros(N); 
def filt(x,lo,hi):
    f=np.fft.rfft(x); q=np.fft.rfftfreq(len(x),1/SR); f*=1/(1+(lo/np.maximum(q,1))**4)*1/(1+(q/hi)**4); return np.fft.irfft(f,len(x))
def norm(x): return x/np.abs(x).max()
def env(n,at,rl):
    e=np.ones(n); A,R=int(at*SR),int(rl*SR); e[:A]=np.linspace(0,1,A); e[n-R:]*=np.linspace(1,0,R); return e
def put(x,at,g):
    i=int(at*SR); n=min(len(x),N-i)
    if n>0: sfx[i:i+n]+=x[:n]*g
sec=lambda d:np.arange(int(d*SR))/SR
# running bed: rumble + rail clatter; quieter in the cab / guard room, stops when the train stands
rum=norm(filt(r.standard_normal(N),28,130)); wind=norm(filt(r.standard_normal(N),300,1800)); lvl=np.zeros(N)
CAB={3,4,6,7,8,9,10,11,12,13,14,25,26,27}; ends=a[1:]+[D]
clk=np.zeros(N); c1=sec(.09); ck=(np.sin(2*np.pi*95*c1)+.5*filt(r.standard_normal(len(c1)),400,2500)*3)*np.exp(-c1*45)
for i,(s,e) in enumerate(zip(a,ends)):
    g=.5 if i in CAB else .30 if i==24 else .22 if i==19 else 1.0; g=0.12 if i==22 else g; lvl[int(s*SR):int(e*SR)]=g
k=np.ones(int(.12*SR)); lvl=np.convolve(lvl,k/len(k),'same')
for i in (18,21):
    s=int(a[i]*SR); n=int((5.2 if i==18 else 4.4)*SR); lvl[s:s+n]*=np.linspace(1,.12,n); lvl[s+n:int(ends[i]*SR)]*=.12
x=0
while x<D-.2:
    for d in(0,.075,.33,.405):
        j=int((x+d)*SR)
        if j+len(ck)<N: clk[j:j+len(ck)]+=ck
    x+=.79
sfx+=lvl*(rum*.42+wind*.05+norm(clk)*.17)
def horn(d): q=sec(d); return norm(sum(np.sin(2*np.pi*f*h*q+h)*(.6**h) for f in(311,370,415) for h in(1,2,3,4)))*env(len(q),.06,.25)
def hiss(d): q=sec(d); return norm(filt(r.standard_normal(len(q)),2500,11000))*env(len(q),.02,d*.7)
def squeal(d): q=sec(d); w=2*np.pi*np.cumsum(2350-280*q/d+18*np.sin(2*np.pi*7*q))/SR; return norm(np.sin(w)+.5*np.sin(1.51*w)+.5*norm(filt(r.standard_normal(len(q)),1800,5000)))*env(len(q),.3,d*.5)
def whoosh(d=.5): q=sec(d); return norm(filt(r.standard_normal(len(q)),300,3500))*np.sin(np.pi*q/d)**2
def boom(): q=sec(1.3); return np.sin(2*np.pi*(38+45*np.exp(-q*7))*q)*np.exp(-q*3.2)
def beep(f,d): q=sec(d); return np.sin(2*np.pi*f*q)*env(len(q),.004,.02)
def click(): q=sec(.05); return norm(r.standard_normal(len(q)))*np.exp(-q*120)
def ding(f=880): q=sec(.7); return (np.sin(2*np.pi*f*q)+.4*np.sin(2*np.pi*f*2.01*q))*np.exp(-q*6)
put(horn(1.3),.15,.16)
for i in range(1,len(a)): put(whoosh(.4),a[i]-.2,.07)
for i,d in((3,.9),(4,0),(15,1.4),(19,0)): put(boom(),a[i]+d,.5)
for i in(6,9,19,23): put(ding(),a[i]+(1.7 if i==9 else 2.1 if i==19 else 0),.09)
for i in range(4): put(ding(660*1.122**(i*2)),a[5]+.45+.38*i,.08)
for i in range(4): put(click(),a[11]+.3+.9*i,.12)
put(click(),a[12]+.3,.35); put(horn(1.0),a[12]+1.5,.13); put(hiss(.8),a[12]+3.0,.09); put(click(),a[12]+4.85,.5)
for i in range(6): put(beep(1050,.11),a[13]+1.2+i*.48,.10)
q=sec(ends[14]-a[14]); put(np.sign(np.sin(2*np.pi*720*q))*(.55+.45*np.sign(np.sin(2*np.pi*5.5*q)))*env(len(q),.02,.1)*.5+.2*np.sin(2*np.pi*1440*q),a[14],.095)
put(hiss(2.0),a[15]+1.4,.17); put(squeal(2.2),a[15]+1.6,.045); put(hiss(3.0),a[17]+.6,.15); put(squeal(2.8),a[17]+2.7,.045); put(squeal(5),a[18],.05); put(squeal(4.2),a[21],.05); put(hiss(1.2),a[21]+4.2,.12)
for i in range(5): put(beep(1500+200*(i%2),.06),a[20]+2.5+i*.55,.05)
st=norm(filt(r.standard_normal(int(.25*SR)),900,3000)); put(st,a[24]+1.4,.07); put(st,a[24]+3.7,.07); put(hiss(1.0),a[24]+5.7,.13)
put(click(),a[25]+3.6,.4); put(click(),a[25]+5.1,.4); put(beep(1250,.12),a[26]+3.0,.10); put(beep(1250,.12),a[26]+3.2,.10); put(horn(1.6),a[28]+.3,.10)
# soft tension pad -> hopeful at the end
mus=np.zeros(N); ch=[(110,130.8,164.8),(87.3,130.8,174.6),(98,146.8,196),(82.4,123.5,164.8)]; hp=[(130.8,164.8,196),(174.6,220,261.6)]
x=0;i=0
while x<D:
    c=hp[i%2] if x>a[27]-1 else ch[i%4]; q=sec(min(4.6,D-x)); v=sum(np.sin(2*np.pi*f*q*(1+dt))+.35*np.sin(4*np.pi*f*q) for f in c for dt in(-.002,.002)); e=np.minimum(1,np.minimum(q/.9,(q[-1]-q)/.7+1e-6)); j=int(x*SR); mus[j:j+len(q)]+=v*e; x+=4;i+=1
pulse=np.zeros(N); b=sec(.22); bd=np.sin(2*np.pi*(52+50*np.exp(-b*30))*b)*np.exp(-b*14)
for x in np.arange(0,D-.3,.5): j=int(x*SR); pulse[j:j+len(b)]+=bd*(1 if round(x*2)%4==0 else .45)
mus=norm(mus)*.085+pulse*.085
# narration
nar=np.zeros(N)
for l in TL:
    w=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',f"{W}/{l['i']:02d}.wav",'-af','highpass=f=90,equalizer=f=3200:t=q:w=1:g=2.5,acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=2','-ac','1','-ar',str(SR),'-f','f32le','-']),np.float32); w=w/np.abs(w).max()*.88; j=int(l['t']*SR); nar[j:j+len(w)]+=w[:N-j]
sm=int(.12*SR); e=np.convolve(np.abs(nar),np.ones(sm)/sm,'same'); duck=1-.55*np.clip(e/.10,0,1); k=int(.15*SR); duck=np.convolve(duck,np.ones(k)/k,'same')
m=nar+(sfx+mus)*duck; m*=np.minimum(1,(D-t)/.6); m=np.tanh(m*1.05)/np.tanh(1.05); m=m/np.abs(m).max()*.95
print('narration/bg rms dB', 20*np.log10(np.sqrt((nar**2).mean())/np.sqrt((((sfx+mus)*duck)**2).mean())))
import wave; f=wave.open(O,'wb'); f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((m*32767).astype('<i2').tobytes()); f.close()
