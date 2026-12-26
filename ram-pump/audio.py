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
import beats as B
if B.FULL:
    c,e,at=B.c,B.e,B.at
    def wash(a,b,g,lo=350,hi=2600,pan=0): x=bp(noise(max(.1,b-a)),lo,hi); put(fx,fade(nrm(x),min(.12,(b-a)/3),min(.2,(b-a)/3)),a,g,pan)
    def clank(g=1):                                         # iron disk on its seat: short and dull, does not ring
        t=np.arange(int(.22*SR))/SR; return nrm(thud(105,.22,1.1)+.35*sum(np.sin(2*np.pi*f*t)*np.exp(-t*k) for f,k in((420,45),(910,60),(1530,80))))*g
    for i,g in(('valve',.5),('slam',.5),('why',.3),('wave',.5),('uphill',.4),('flap',.3),('disk',.35),('weight',.35),('cycle1',.35),('cycle2',.35),('spill',.6),('ratio',.6),('end',.45)): s=SH[i]; put(bed,river(s['end']-s['start']+.1,g),s['start'],1)
    wash(SH['valve']['start'],c('valve',1),.16); wash(SH['slam']['start'],B.SLAM,.17); put(fx,clank(),B.SLAM,.8); wash(B.SLAM+.05,SH['slam']['end'],.2,700,5000)
    wash(SH['why']['start'],B.WHY,.13); put(fx,clank(),B.WHY,.6)
    a=c('why',2)-.1; b=B.BRAKE; t=np.arange(int((b+.45-a)*SR))/SR; f=np.interp(t,[0,b-a,b-a+.45],[62,62,28]); ph=2*np.pi*np.cumsum(f)/SR; put(fx,fade(nrm(np.sin(ph)+.6*np.sin(2*ph)+.4*np.sin(3*ph)+.5*nrm(bp(noise(len(t)/SR+.01),80,500))[:len(t)])),a,.2)
    x=bp(noise(.5),1800,4200); put(fx,fade(nrm(x),.04,.25),b,.1)
    a,b=B.PULSE; wash(a,b,.16,90,700); put(fx,thud(60,.3,.4),b-.05,.4)
    t=SH['wave']['start']
    for k in range(2): put(fx,thud(70,.25,.4),c('wave',1)-.1+k/1.05,.3)
    wash(c('wave',2)-.1,B.TAP,.13,900,5000); put(fx,thud(150,.12,1.4),B.TAP,.9); put(fx,thud(120,.12,1),B.TAP+.11,.35)
    put(fx,thud(120,.15,1),at('uphill',0,.9),.35); r=B.RISE_; put(fx,clank(),r[0]-.06,.6); wash(r[0],r[1],.2); wash(r[2],r[3],.13,250,1500)
    a,b=at('flap',1,.02),at('flap',1,.5); wash(a,b,.13); put(fx,thud(160,.1,1.2),b+.18,.5); q=c('flap',2)
    while q+.68<SH['flap']['end']: put(fx,thud(160,.1,1.2),q+.67,.35); q+=1.1
    t=SH['disk']['start']
    while t+.45/1.1<c('disk',2)-.1: put(fx,clank(),t+.41/1.1,.35); t+=1/1.1
    put(fx,thud(120,.15,1.2),at('disk',2,.75),.4); wash(c('disk',3)-.2,B.LIFT,.15); put(fx,clank(),B.LIFT,.85)
    put(fx,clank(),B.EARLY,.45); [put(fx,clank(),B.LOAD+.12+k*.2,.22) for k in range(3)]; wash(B.LOAD+.6,B.LATE,.17); put(fx,clank(),B.LATE,.9)
    quiet=[(c('air',0)-.3,c('air',1)-.1),(c('spill',2)-.1,c('end',0)-.35),(c('end',1)-.08,c('end',2)-.08),(c('end',4)-.1,1e9)]     # pump out of sight
    for x in B.shuts(SH['cycle1']['start'],T['total']):
        if any(a<=x<b for a,b in quiet): continue
        g=.85 if x<SH['cycle2']['end'] else .34; put(fx,clank(),x,g); wash(x-.55,x-.02,.12*g); put(fx,thud(170,.09,1.2),x+.2,.3*g)
    put(fx,thud(130,.15,1),B.K[6][0]+.5*(B.K[7][0]-B.K[6][0]),.3)
    t0=SH['air']['start']; k=0
    while t0+(k+.5)/1.25<c('air',1)-.1: wash(t0+(k+.05)/1.25,t0+(k+.52)/1.25,.16,900,5000); k+=1
    put(fx,thud(110,.2,1),at('air',1,.78),.4); wash(at('ratio',0,.45),at('ratio',0,.98),.12,200,1200); put(fx,thud(55,.35,1),at('ratio',0,1.0),.6); wash(at('ratio',0,1.0),at('ratio',0,1.0)+.5,.2,500,4000); wash(c('ratio',1),SH['ratio']['end'],.1,500,2500)
    wash(SH['night']['start'],c('night',2)-.08,.09,900,5000)
    cr=lambda d:(lambda t:np.sin(2*np.pi*4300*t)*np.clip(np.sin(2*np.pi*26*t),0,1)*(np.sin(2*np.pi*1.7*t)>.1))(np.arange(int(d*SR))/SR)
    for a,b in((c('disk',1)-.1,c('disk',2)-.1),(c('night',1)-.3,c('night',2)-.1)): put(bed,fade(cr(b-a),.3,.3),a,.025)        # crickets at night
    for k in range(0,48,2): put(fx,thud(230+(k%5)*25,.07,.5),c('night',2)-.06+k*.017,.16,rg.random()*.8-.4)
    wash(c('end',4)-.1,T['total'],.1,900,5000)
env=np.convolve(np.abs(v),np.ones(4800)/4800,'same'); duck=1-.5*np.clip(env/.05,0,1)
out=v[:,None]*.95+bed*duck[:,None]*.8+fx*(.55+.45*duck[:,None]); out*=np.clip((T['total']-np.arange(N)/SR)/.5,0,1)[:,None]; out=np.tanh(out/ .95)*.95; out*=.92/np.abs(out).max()
with wave.open('build/mix.wav','wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out*32767).astype('<i2').tobytes())
print('mix',N/SR,'voice/bed dB',20*np.log10(v[np.abs(v)>.02].std()/(bed*duck[:,None]*.8+fx*.55).std()))
