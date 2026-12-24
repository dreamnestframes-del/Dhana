"""voice + synthesised natural sounds -> build/mix.wav (no music, no tones that ring)"""
import json,numpy as np,wave
from scipy.signal import butter,sosfilt,resample_poly
SR=48000; T=json.load(open('build/timing.json')); SH={s['id']:s for s in T['shots']}; N=int(T['total']*SR); rg=np.random.default_rng(3)
w=wave.open('build/voice.wav'); v=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768; v=resample_poly(v,SR,w.getframerate())[:N]; v=np.pad(v,(0,N-len(v)))
def bp(x,a,b): return sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
def noise(d): return rg.normal(0,1,int(d*SR))
def nrm(x): return x/(np.abs(x).max()+1e-9)
bed=np.zeros((N,2)); fx=np.zeros((N,2))
def put(buf,x,t,g=1,pan=0):
    i=int(t*SR); x=x[:max(0,N-i)]; buf[i:i+len(x),0]+=x*g*(1-max(0,pan)); buf[i:i+len(x),1]+=x*g*(1+min(0,pan))
def fade(x,a=.08,b=.12): n=len(x);t=np.arange(n)/SR; return x*np.clip(t/a,0,1)*np.clip((n/SR-t)/b,0,1)
def river(d,g):
    x=bp(noise(d),180,1500); m=np.interp(np.arange(len(x))/SR,np.arange(0,d+.3,.12),.75+.25*rg.random(len(np.arange(0,d+.3,.12)))); return fade(x/x.std()*.1*m)*g
def drop():
    t=np.arange(int(.09*SR))/SR; f=700+900*t/.09; return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*55)
def thud(f=90,d=.18,n=.5):
    t=np.arange(int(d*SR))/SR; return nrm(np.sin(2*np.pi*f*t*(1-.8*t))*np.exp(-t*28)+n*bp(noise(d),300,2200)[:len(t)]*np.exp(-t*60)*1.5)
for i,g in(('kitchen',.18),('climb',.7),('pipe',1),('dam',1.05),('motor',.5),('hook',.6)): s=SH[i]; put(bed,river(s['end']-s['start']+.1,g),s['start'],1)
S=SH['kitchen']; put(fx,drop(),S['caps'][1][0]+.5,.5)
S=SH['climb']; t=S['start']+.3; k=0
while t<S['end']: put(fx,thud(110,.14,.8),t,.16 if t<S['caps'][1][0] else .07,(-.2,.2)[k%2]); t+=1/1.7; k+=1
S=SH['pipe']; d=S['caps'][1][0]+1.05-S['start']-.35; x=bp(noise(d),350,2600); put(fx,nrm(x)*np.linspace(.3,1,len(x))**1.5*np.clip((d-np.arange(len(x))/SR)/.25,0,1),S['start']+.35,.24)
S=SH['dam']; b=S['caps'][1][0]-S['start']
for j in range(11): put(fx,thud(75+rg.random()*40,.2,1),S['start']+.12+j*b/11,.26,rg.random()*.6-.5)
x=bp(noise(1.5),250,1900); put(fx,fade(nrm(x),.5,.4),S['caps'][1][0]-.3,.2)
S=SH['motor']; d=1.45; t=np.arange(int(d*SR))/SR; m=sum(np.sin(2*np.pi*f*t+f)*a for f,a in((50,.6),(100,1),(150,.35),(200,.4),(300,.2)))+nrm(bp(noise(d),200,1400))[:len(t)]*.9; put(fx,fade(nrm(m),.12,.08),S['start'],.2)
d=S['end']-S['start']-d; x=bp(noise(d),400,3000); put(fx,fade(nrm(x),.1,.2),S['start']+1.45,.24)
S=SH['bill']; x=bp(noise(.3),1200,6000)*np.exp(-np.arange(int(.3*SR))/SR*9); put(fx,fade(nrm(x),.03,.1),S['start'],.14)
S=SH['dark']; put(fx,thud(140,.1,2),S['start']+.6,.55)
env=np.convolve(np.abs(v),np.ones(4800)/4800,'same'); duck=1-.5*np.clip(env/.05,0,1)
out=v[:,None]*.95+bed*duck[:,None]*.8+fx*(.55+.45*duck[:,None]); out*=np.clip((T['total']-np.arange(N)/SR)/.5,0,1)[:,None]; out=np.tanh(out/ .95)*.95; out*=.92/np.abs(out).max()
with wave.open('build/mix.wav','wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out*32767).astype('<i2').tobytes())
print('mix',N/SR,'voice/bed dB',20*np.log10(v[np.abs(v)>.02].std()/(bed*duck[:,None]*.8+fx*.55).std()))
