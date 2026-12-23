"""Voice + synthesised music and sound effects -> mix.wav. usage: audio.py timing.json voice.wav mix.wav"""
import sys,json,wave,numpy as np
from scipy.signal import butter,sosfilt,resample_poly
SR=44100; T=json.load(open(sys.argv[1])); N=int(T['total']*SR); t=np.arange(N)/SR; rng=np.random.default_rng(1)
S={s['id']:s for s in T['shots']}
w=wave.open(sys.argv[2]); v=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768; v=resample_poly(v,2,1); v=np.pad(v,(0,max(0,N-len(v))))[:N]
def flt(x,f,k): return sosfilt(butter(2,f,k,fs=SR,output='sos'),x)
noise=rng.standard_normal(N); fx=np.zeros(N)
def env(a,b,fi=.3,fo=.3): return np.clip((t-a)/fi,0,1)*np.clip((b-t)/fo,0,1)
lo=flt(noise,220,'low'); mid=flt(noise,[250,1500],'band'); hi=flt(noise,2500,'high')
a=S['approach']; u=np.clip((t-a['start'])/(a['end']-a['start']),0,1); fx+=(lo*1.6+mid*.22)*env(a['start'],a['end']+.2,1,.4)*(.3+.7*u)
h=S['hook']; hit=h['start']+.62*(h['end']-h['start']); fx+=(lo*.9+mid*.1)*env(h['start'],h['end'])
fx+=hi*.05*env(h['start']+1,hit+.2)
def clank(at,g=1):
    d=t-at; e=(d>0)*np.exp(-np.clip(d,0,9)*5)
    return g*e*(sum(np.sin(2*np.pi*f*d)*k for f,k in((410,.35),(987,.25),(1530,.16),(2411,.1)))+lo*2*np.exp(-np.clip(d,0,9)*9))
fx+=clank(hit,.8)
c,p=S['cutaway'],S['piston']; fx+=flt(noise,[300,900],'band')*.16*(1+.5*np.sin(2*np.pi*3.1*t))*env(c['start'],p['end'],.5,.4)+.06*np.sin(2*np.pi*55*t)*env(c['start'],p['end'],.5,.4)
s=S['stop']; k=np.clip((t-s['start'])/2.75,0,1); on=env(s['start'],s['start']+2.8,.05,.5)
fx+=(lo*1.5+mid*.3)*(1-k)*on+.05*np.sin(2*np.pi*np.cumsum(900-600*k)/SR)*(1-k)*on
b=S['bolter']; T1=b['start']+.36*(b['end']-b['start']); fx+=(lo+mid*.1)*env(b['start'],T1); fx+=clank(b['start']+.36*(b['end']-b['start'])*7/12,.45)
q=np.clip((t-T1)/(b['end']-T1),0,1); fx+=(lo*2.4+mid*.45)*env(T1,b['end']+.6,.12,.9)*(1-.6*q)
fx+=flt(noise,500,'low')*.25*env(S['outro']['start'],T['total'],.6,1.2)*(1+.5*np.sin(2*np.pi*.23*t))
for x in T['shots'][1:]: d=t-x['start']; fx+=mid*.35*np.exp(-(d/.13)**2)
# music: slow minor progression, plucked eighths, soft kick
mu=np.zeros(N); bpm=96; beat=60/bpm; ch=[(110,[220,261.6,329.6]),(87.3,[220,261.6,349.2]),(130.8,[196,261.6,329.6]),(98,[196,246.9,293.7])]
for i in range(int(T['total']/(4*beat))+1):
    root,nn=ch[i%4]; x0=i*4*beat; e=env(x0,x0+4*beat+.3,.4,.5)
    for f in nn: mu+=e*.045*(np.sin(2*np.pi*f*t)+.4*np.sin(2*np.pi*f*1.004*t+1))
    mu+=e*.1*np.sin(2*np.pi*root/2*t*2)
    for j in range(8):
        d=t-(x0+j*beat/2); m=(d>0)&(d<1); f=nn[(j*2)%3]*2; mu[m]+=.05*np.exp(-d[m]*7)*np.sin(2*np.pi*f*d[m])
    for j in range(4):
        d=t-(x0+j*beat); m=(d>0)&(d<.4); mu[m]+=.2*np.exp(-d[m]*14)*np.sin(2*np.pi*(48*d[m]+4*(1-np.exp(-d[m]*30))))
mu*=np.clip(t/.5,0,1)*np.clip((T['total']-t)/1.3,0,1)
n=int(.12*SR); act=np.convolve((abs(v)>.02).astype(float),np.ones(n)/n,'same'); duck=1-.6*np.clip(act*2,0,1)
fx=fx/np.percentile(abs(fx),99.7)*.5
out=np.tanh(v*1.0+(np.clip(fx,-1,1)*.42+mu*.75)*duck)*.92*np.clip((T['total']-t)/.4,0,1)
with wave.open(sys.argv[3],'wb') as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((out*32767).astype('<i2').tobytes())
