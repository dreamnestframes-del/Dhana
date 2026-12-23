"""Recorded voice + synthesised rain, engines, machinery and music. usage: film_audio.py voice.wav out.wav"""
import sys,wave,numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt
v,SR=sf.read(sys.argv[1]); D=151.0; N=int(D*SR); v=np.pad(v,(0,max(0,N-len(v))))[:N]; t=np.arange(N)/SR; rng=np.random.default_rng(5)
flt=lambda x,f,k:sosfilt(butter(2,f,k,fs=SR,output='sos'),x); no=rng.standard_normal(N)
lo=flt(no,200,'low')*3; mid=flt(no,[250,1500],'band'); hi=flt(no,3000,'high'); hiss=flt(no,[900,7000],'band')
env=lambda a,b,i=.15,o=.25:np.clip((t-a)/i,0,1)*np.clip((b-t)/o,0,1); fx=np.zeros(N)
def hit(at,g,f=(180,410,987,1530),dk=6):
    d=t-at; m=(d>0)&(d<1.6); q=d[m]; fx[m]+=g*(sum(np.sin(2*np.pi*k*q)*.3/(i+1) for i,k in enumerate(f))*np.exp(-q*dk)+lo[m]*.8*np.exp(-q*8))
swell=1+.35*np.sin(2*np.pi*.19*t)
for a,b,g in((0,75.6,1),(80.3,110.45,1)): fx+=(hiss*.05+hi*.02)*env(a,b,.6,.4)*g                       # rain
fx+=lo*.10*swell*env(12.4,42,1,1)+(lo*.12+mid*.03)*swell*env(116.75,137,.8,.5)                                # sea
for a,b,g in((0,12.4,.22),(25,26.9,.25),(40.5,42.4,.6),(43.6,47.4,.25),(52.6,55.9,.4),(55.9,61.2,.4),(71,72.8,.5),(72.8,75.6,.4),(80.3,82.8,.45),(95.8,97.4,.35),(100,102.1,.55),(102.2,104.3,.15),(124.9,127.5,.5),(127.5,131,.45),(134,137.9,.22)):
    fx+=(lo*.5+mid*.12)*g*env(a,b)
for a,b,g in((48.0,52.65,1),(61.2,66.1,.95),(67.4,71,.25),(137.95,142,1),(142,146.7,1.05),(146.6,150.4,.35)): fx+=(lo*.9+mid*.30+hi*.03)*g*env(a,b,.35,.6)   # afterburner
hit(42.52,.9,(70,140,260),7); hit(72.0,1.0); hit(62.0,.4,(620,1310,2100),12)
fx+=hi*.05*(env(55.9,61.9)+env(71,73.5)+env(113.4,114.65,.02,.05)*(rng.random(N//400+1).repeat(400)[:N]>.35)*3)
fx+=(lo*.35+.05*np.sin(2*np.pi*88*t)+.03*np.sin(2*np.pi*176*t))*env(75.6,78.75,.2,.1)                      # cars, then brakes
for f in(1180,1430,1710): fx+=.028*np.sin(2*np.pi*f*t+4*np.sin(2*np.pi*31*t))*env(78.65,79.9,.05,.5)
fx+=mid*.16*env(78.65,80.2,.05,.4)
fx+=(flt(no,[300,900],'band')*.13*(1+.5*np.sin(2*np.pi*2.7*t))+.05*np.sin(2*np.pi*55*t))*env(82.8,95.8,.4,.3)
fx+=(.05*np.sin(2*np.pi*92*t)+.03*np.sin(2*np.pi*185*t)+mid*.03)*(env(105.1,106.7)+env(107.5,110.4)); hit(106.7,.35); hit(110.42,.5,(60,120,240),7)
fx+=lo*.08*env(110.45,116.75,.3,.3); hit(111.8,.12,(880,1700,2600)); hit(116.0,.10,(700,1500,2300))
fx+=flt(no,[400,1600],'band')*.10*(1+.6*np.sin(2*np.pi*.5*t))*env(131,137,.6,.6)
for c in(4.55,7.95,12.4,16.5,18.8,25,26.9,40.5,50.05,55.85,66.05,75.6,82.8,95.8,102.15,106.85,110.45,116.75,124.9,131,137): d=t-c; fx+=mid*.22*np.exp(-(d/.12)**2)
d=np.clip((t-21.5)/1.05,0,1); fx+=mid*.4*np.sin(np.pi*d)**2                                               # map zoom
def tone(at,f,g=.12,l=.18): m=(t>at)&(t<at+l); q=t[m]-at; fx[m]+=g*np.sin(2*np.pi*f*q)*np.exp(-q*14)
for a,f in((33.0,880),(35.0,1175),(37.75,587)): tone(a,f)
for a in(40.6,41.1,41.95): tone(a,740,.14)
mu=np.zeros(N); bpm=100; bt=60/bpm; ch=[(55,[220,261.6,329.6]),(43.65,[220,261.6,349.2]),(65.4,[196,261.6,329.6]),(49,[196,246.9,293.7])]; br=[(82.4,[246.9,329.6,415.3]),(65.4,[261.6,329.6,392]),(49,[246.9,293.7,392]),(73.4,[220,293.7,370])]
for i in range(int(D/(4*bt))+1):
    x=i*4*bt; root,nn=(ch if x<116 else br)[i%4]; e=env(x,x+4*bt+.3,.35,.4)
    for f in nn: mu+=e*.035*(np.sin(2*np.pi*f*t)+.4*np.sin(2*np.pi*f*1.004*t+1))
    mu+=e*.10*np.sin(2*np.pi*root*2*t)
    for j in range(8):
        q=t-(x+j*bt/2); m=(q>0)&(q<.8); f=nn[(j*2)%3]*2; mu[m]+=.05*np.exp(-q[m]*8)*np.sin(2*np.pi*f*q[m])
    for j in range(4):
        q=t-(x+j*bt); m=(q>0)&(q<.35); mu[m]+=.22*np.exp(-q[m]*15)*np.sin(2*np.pi*(46*q[m]+4*(1-np.exp(-q[m]*30))))
mu*=np.clip(t/.6,0,1)*np.clip((D-t)/1.5,0,1); n=int(.15*SR); c=np.cumsum((abs(v)>.02).astype(float)); act=np.zeros(N); act[n:]=(c[n:]-c[:-n])/n; act=np.roll(act,-n//2)
duck=1-.62*np.clip(act*2,0,1); v=v/np.percentile(abs(v),99.8)*.8
o=np.tanh(v+(np.tanh(fx*1.1)*.5+mu*.6)*duck)*.93*np.clip((D-t)/.5,0,1); sf.write(sys.argv[2],o,SR)
sp=act>.6; print('voice rms',round(float(np.sqrt((v[sp]**2).mean())),3),'bed under voice',round(float(np.sqrt((((np.tanh(fx*1.1)*.5+mu*.6)*duck)[sp]**2).mean())),3))
