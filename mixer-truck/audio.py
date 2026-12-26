"""Voice + synthesised effects + music bed -> audio.wav.  audio.py <work>"""
import os,sys,json,subprocess,numpy as np
from scipy.signal import butter,sosfilt
from scipy.io import wavfile
W=sys.argv[1]; SR=48000; TL=json.load(open(W+'/timeline.json')); T=TL[-1]['f1']/24; n=int(T*SR); REC=os.path.exists(W+'/voice.wav'); R=np.random.RandomState(1)
voice=np.zeros(n); fx=np.zeros((n,2)); mus=np.zeros((n,2))
bp=lambda x,lo,hi,o=2:sosfilt(butter(o,[lo,hi],'band',fs=SR,output='sos'),x)
lp=lambda x,f,o=2:sosfilt(butter(o,f,'low',fs=SR,output='sos'),x)
hp=lambda x,f,o=2:sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
def add(buf,x,t,g=1,pan=0):
    i=int(t*SR); 
    if i<0 or i>=n: return
    x=x[:n-i]
    if buf.ndim==1: buf[i:i+len(x)]+=x*g
    else: buf[i:i+len(x),0]+=x*g*(1-pan)**.5; buf[i:i+len(x),1]+=x*g*(1+pan)**.5
ts=lambda d:np.arange(int(d*SR))/SR
def fade(x,a,b): e=np.ones(len(x)); a=int(a*SR); b=int(b*SR); e[:a]=np.linspace(0,1,a); e[-b:]*=np.linspace(1,0,b); return x*e
def clank(f=420,d=.9):
    t=ts(d); x=sum(a*np.sin(2*np.pi*f*r*t+p)*np.exp(-t*k) for r,a,k,p in((1,.6,9,0),(2.32,.5,13,1),(3.87,.4,18,2),(5.41,.25,26,3),(7.3,.15,34,0)))
    return x*.35+lp(R.randn(len(t)),260)*np.exp(-t*22)*4+bp(R.randn(len(t)),1500,6000)*np.exp(-t*60)*.5
def ratchet(): return sum(np.pad(bp(R.randn(1400),1800,7000)*np.exp(-np.arange(1400)/160),(i*2160,(9-i)*2160)) for i in range(10))*.5
def whirr(d,f=95): t=ts(d); f=f*(1+.02*np.sin(5*t)); ph=np.cumsum(f)/SR*2*np.pi; return fade(lp(np.sin(ph)+.5*np.sin(3*ph)+.35*np.sign(np.sin(2*ph)),900)+.15*bp(R.randn(len(t)),400,2000),.35,.5)*.3
def whoosh(d=.7): t=ts(d); return bp(R.randn(len(t)),300,2400)*np.sin(np.pi*t/d)**3
def weld(d): t=ts(d); g=lp((R.rand(len(t))>.9985).astype(float)*30,1200)+.25*(1+np.sign(np.sin(2*np.pi*100*t)))*.4; return fade(hp(R.randn(len(t)),2200)*g,.02,.05)*.35
def engine(d,rpm=lambda t:12.5+0*t):
    t=ts(d); ph=np.cumsum(rpm(t))/SR*2*np.pi*3; x=sum(np.sin(ph*k/2+k)/k**.7 for k in range(1,14)); am=1+.35*np.sin(ph/3); return fade(lp(x*am,420)*.16+lp(R.randn(len(t)),350)*am*.30,.5,.7)
def slosh(d,lo=180,hi=1600): t=ts(d); return fade(bp(R.randn(len(t)),lo,hi)*(.6+.4*lp(R.randn(len(t)),6)*60),.5,.5)*.5
def hiss(d): return fade(bp(R.randn(int(d*SR)),2500,9500),.15,.3)*.3
def soft(f): t=ts(.7); return (np.sin(2*np.pi*f*t)+.5*np.sin(2*np.pi*f*2.7*t))*np.exp(-t*9)*.4+lp(R.randn(len(t)),500)*np.exp(-t*40)*2
def tink(): t=ts(.35); f=R.uniform(2300,2900); return (np.sin(2*np.pi*f*t)+.5*np.sin(2*np.pi*f*2.4*t))*np.exp(-t*16)
def tick(): t=ts(.05); return bp(R.randn(len(t)),1800,6000)*np.exp(-t*110)*2
def thud(k=0): t=ts(.35); return lp(R.randn(len(t)),260 if not k else 420)*np.exp(-t*16)*3+np.sin(2*np.pi*70*t)*np.exp(-t*18)*.5
def sprinkle(d): n_=int(d*SR); g=np.zeros(n_); g[R.randint(0,n_-50,240)]=R.rand(240); return hp(np.convolve(g,np.exp(-np.arange(300)/35)*R.randn(300),'same'),2500)*1.2
def creak(d): t=ts(d); return fade(bp(R.randn(len(t)),350,1500)*(.5+.5*np.sin(2*np.pi*7*t))**2,.2,.2)
def pour(d): t=ts(d); x=sum(np.sin(2*np.pi*np.cumsum(f*(1+.25*lp(R.randn(len(t)),9)*60))/SR) for f in(420,640,910)); return fade(bp(R.randn(len(t)),500,3500)*.6+x*.10,.2,.4)
for s in TL:
    a=s['f0']/24; D=(s['f1']-s['f0'])/24; id=s['id']; WP=s.get('warp') or list(range(s['f1']-s['f0'])); n0=s.get('n0',len(WP))
    m=lambda k:float(np.interp(k*n0,WP,np.arange(len(WP))))/24   # scene fraction -> seconds
    if not REC:
        raw=subprocess.check_output(['ffmpeg','-v','error','-i',f"{W}/tts/{id}_c.wav",'-af',f'atempo={s["tempo"]:.4f},highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=120','-ar',str(SR),'-ac','1','-f','f32le','-']); v=np.frombuffer(raw,np.float32); add(voice,v/np.sqrt((v[np.abs(v)>.01]**2).mean())*.13,a+s['lead'])
    add(fx,whoosh(),a-.35,.35)
    C=lambda t,f=420,g=.33,p=0:add(fx,clank(f),a+t,g,p)
    if id=='intro': add(fx,engine(D*.44,lambda t:12+10*np.clip(1-t/(D*.4),0,1)),a,.45); add(fx,hiss(.45),a+m(.40),.25); add(fx,slosh(D*.55),a+m(.43),.15)
    if id=='mix': [add(fx,soft(700+60*i),a+m(.44+.05*i),.35,(-1)**i*.4) for i in range(4)]; add(fx,slosh(D*.2),a+m(.77),.4)
    if id=='tea': add(fx,sprinkle(D*.22),a+.6,.35); [add(fx,tink(),a+m(.65)+.36*i,.12,(-1)**i*.3) for i in range(9)]
    if id=='settle': [add(fx,slosh(D*.40),a+m(.59),.30)]
    if id=='blades': add(fx,whirr(D*.16),a+m(.36),.4); C(m(.36),260,.3)
    if id=='screw': add(fx,creak(D*.28),a+m(.33),.30); add(fx,creak(D*.28),a+m(.68),.30)
    if id=='inward': add(fx,slosh(D),a,.28)
    if id=='washer': add(fx,whirr(D,60),a,.25); [add(fx,thud(),a+x,.35) for x in np.arange(.7,D-.5,.8)]
    if id=='lift': add(fx,slosh(D),a,.22); [add(fx,thud(1),a+x,.3) for x in np.arange(.5,D-.5,.62)]
    if id=='bottle': add(fx,pour(D*.43),a+m(.13),.35); add(fx,thud(),a+m(.67),.4)
    if id=='tilt': add(fx,slosh(D),a,.2)
    if id=='gear': [add(fx,tick(),a+x,.10) for x in np.arange(.1,D-.2,.163)]
    if id=='motor': add(fx,whirr(D,70),a,.35)
    if id=='reverse': add(fx,slosh(D),a,.25); add(fx,slosh(D*.5,250,2600),a+m(.48),.4)
    if id=='outro': add(fx,slosh(D*.36),a,.2); add(fx,slosh(D*.62,250,2600),a+m(.37),.42)
# music: 100 bpm, warm pads + pluck + soft kit
B=60/100; ch=[(57,60,64,69),(53,57,60,65),(48,55,60,64),(55,59,62,67)]; F=lambda m:440*2**((m-69)/12)
for b in range(int(T/B)):
    c=ch[(b//4)%4]; t0=b*B; full=b>=8
    if b%4==0:
        t=ts(4*B+.6); add(mus,fade(lp(sum(np.sin(2*np.pi*F(m)*d*t+k)+.3*np.sin(4*np.pi*F(m)*d*t) for k,m in enumerate(c) for d in(.997,1.003)),1500),.5,.6)*.022,t0)
    t=ts(.55); add(mus,(np.sin(2*np.pi*F(c[0]-24)*t)+.35*np.sin(4*np.pi*F(c[0]-24)*t))*np.exp(-t*4)*.20,t0)
    for h in range(2):
        t=ts(.4); m=c[(b*2+h)%4]+12; add(mus,np.sin(2*np.pi*F(m)*t+1.5*np.sin(4*np.pi*F(m)*t)*np.exp(-t*14))*np.exp(-t*9)*.05,t0+h*B/2,1,.35*(-1)**(b+h))
        if full: t=ts(.06); add(mus,hp(R.randn(len(t)),7000)*np.exp(-t*70)*.035,t0+h*B/2)
    if full:
        if b%2==0: t=ts(.3); add(mus,np.sin(2*np.pi*(48*t+5*(1-np.exp(-t*28))))*np.exp(-t*13)*.30,t0)
        else: t=ts(.18); add(mus,bp(R.randn(len(t)),900,5000)*np.exp(-t*28)*.10,t0)
if REC:
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',W+'/voice.wav','-af','highpass=f=80,acompressor=threshold=-20dB:ratio=2.5:attack=5:release=120','-ar',str(SR),'-ac','1','-f','f32le','-']); v=np.frombuffer(raw,np.float32); add(voice,v/np.sqrt((v[np.abs(v)>.01]**2).mean())*.13,0)
env=np.sqrt(np.maximum(0,lp(voice**2,4))); duck=1-.55*np.clip(env/.05,0,1)
mix=voice[:,None]*1.0+fx*(.55*(duck[:,None]*.6+.4))+mus*.42*duck[:,None]
mix[-int(1.2*SR):]*=np.linspace(1,0,int(1.2*SR))[:,None]; mix=np.tanh(mix*1.15)
wavfile.write(W+'/raw.wav',SR,(mix/np.abs(mix).max()*.9*32767).astype(np.int16))
subprocess.check_call(['ffmpeg','-v','error','-y','-i',W+'/raw.wav','-af','loudnorm=I=-15:TP=-1.5:LRA=9','-ar','48000',W+'/audio.wav'])
rms=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9); m=env>.02
print('voice/fx/music dB during speech',rms(voice[m]),rms((fx*(.55*(duck[:,None]*.6+.4)))[m]),rms((mus*.42*duck[:,None])[m]))
