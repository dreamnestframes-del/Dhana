"""Voice + synthesised effects + music bed -> audio.wav.  audio.py <work>"""
import sys,json,subprocess,numpy as np
from scipy.signal import butter,sosfilt
from scipy.io import wavfile
W=sys.argv[1]; SR=48000; TL=json.load(open(W+'/timeline.json')); T=180; n=T*SR; R=np.random.RandomState(1)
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
for s in TL:
    a=s['f0']/24; D=(s['f1']-s['f0'])/24; id=s['id']
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',f"{W}/tts/{id}.mp3",'-af','atempo=1.07,highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=120','-ar',str(SR),'-ac','1','-f','f32le','-']); v=np.frombuffer(raw,np.float32); add(voice,v/np.sqrt((v[np.abs(v)>.01]**2).mean())*.13,a+s['lead'])
    add(fx,whoosh(),a-.35,.35)
    C=lambda t,f=420,g=.33,p=0:add(fx,clank(f),a+t,g,p)
    if id=='intro': add(fx,engine(D*.55),a,.35); add(fx,whoosh(1.6),a+D*.6,.5)
    if id=='chassis':
        C(1.35,240,.45,-.3); C(1.85,230,.45,.3); [C(2.4+.32*i+.7,480+30*i,.22,(i%3-1)*.4) for i in range(8)]; add(fx,weld(D*.23),a+D*.565,.5)
    if id=='axles': C(3.1,200,.45); C(4.3,210,.42,-.3); C(5.1,205,.42,-.3); add(fx,ratchet(),a+6.2,.35)
    if id=='wheels': [(C(.7+.42*i+.95,150+8*i,.32,(-1)**i*.4),add(fx,ratchet(),a+.7+.42*i+1.1,.22,(-1)**i*.4)) for i in range(10)]
    if id=='engine': add(fx,whirr(3.0),a+.1,.45); C(3.0,170,.5); C(4.4,320,.35); add(fx,engine(D*.45,lambda t:9+8*np.minimum(1,t)-4*np.clip(t-1.5,0,1)),a+D*.53,.55)
    if id=='cab': add(fx,whirr(D*.40),a+.1,.45); C(D*.48-1.6,140,.55); [add(fx,ratchet(),a+D*x,.25) for x in(.6,.75)]
    if id=='stands': C(1.4,230,.42,.3); C(2.0,220,.42,-.3); C(3.4,330,.4); C(3.9,520,.25); C(4.2,540,.25)
    if id=='blades': C(D*.02+1,260,.35); C(D*.55+1.1,130,.6); add(fx,weld(D*.22),a+D*.745,.5)
    if id=='drum': add(fx,whirr(D*.42,80),a+.1,.5); C(D*.52-2.0,100,.7); add(fx,whirr(D*.38,60),a+D*.6,.25)
    if id=='parts': C(1.3,350,.35); C(3.0,300,.35); C(4.5,520,.28); C(D*.55+.7,260,.33); C(D*.55+1.2,380,.3)
    if id=='paint': add(fx,hiss(D*.5),a+D*.10,.45); add(fx,whoosh(1.2),a+D*.6,.4)
    if id=='cutaway': add(fx,engine(D),a,.28); add(fx,slosh(D*.98),a,.25)
    if id=='pour': add(fx,engine(D,lambda t:15+0*t),a,.3); add(fx,slosh(D-1.4,250,2600),a+1.3,.42)
    if id=='outro': add(fx,engine(D,lambda t:12+10*np.clip(1-t/(D*.5),0,1)),a,.5); add(fx,hiss(.5),a+D*.53,.3)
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
env=np.sqrt(np.maximum(0,lp(voice**2,4))); duck=1-.55*np.clip(env/.05,0,1)
mix=voice[:,None]*1.0+fx*(.55*(duck[:,None]*.6+.4))+mus*.42*duck[:,None]
mix[-int(1.2*SR):]*=np.linspace(1,0,int(1.2*SR))[:,None]; mix=np.tanh(mix*1.15)
wavfile.write(W+'/raw.wav',SR,(mix/np.abs(mix).max()*.9*32767).astype(np.int16))
subprocess.check_call(['ffmpeg','-v','error','-y','-i',W+'/raw.wav','-af','loudnorm=I=-15:TP=-1.5:LRA=9','-ar','48000',W+'/audio.wav'])
rms=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9); m=env>.02
print('voice/fx/music dB during speech',rms(voice[m]),rms((fx*(.55*(duck[:,None]*.6+.4)))[m]),rms((mus*.42*duck[:,None])[m]))
