import numpy as np,wave
sr=48000;r=np.random.default_rng(5)
def bp(x,lo,hi):
    F=np.fft.rfft(x);f=np.fft.rfftfreq(len(x),1/sr);return np.fft.irfft(F*np.exp(-(f/hi)**2)*(1-np.exp(-(f/lo)**2)),len(x))
def nz(n,lo,hi): x=bp(r.normal(size=n),lo,hi);return x/x.std()
def T(d): n=int(d*sr);return n,np.arange(n)/sr
def add(o,s,g):
    a=int(s*sr);n=min(len(g),len(o)-a)
    if n>0:o[a:a+n]+=g[:n]
def pan(o,s,g,p): add(o[0],s,g*np.sqrt(1-p));add(o[1],s,g*np.sqrt(p))
def rev(o,wet,dec=3):
    for c in(0,1):
        n=2*sr;ir=np.random.default_rng(c).normal(size=n)*np.exp(-np.arange(n)/sr*dec);ir/=np.sqrt((ir**2).sum());L=len(o[c])+n
        o[c]+=wet*np.fft.irfft(np.fft.rfft(o[c],L)*np.fft.rfft(ir,L),L)[:len(o[c])]
def wind(o,t,g):
    for c in(0,1):o[c]+=g*nz(len(t),120,600)*(1+.5*np.sin(1.2*t+c))
def bird(o,s,p,f):
    for i in range(r.integers(2,5)):
        n,u=T(.09);k=f*(1+.12*np.sin(2*np.pi*11*u)+.8*u);pan(o,s+i*.15,.03*np.sin(2*np.pi*np.cumsum(k)/sr)*np.sin(np.pi*u/.09)**2,p)
def step(o,s,mud):
    n,u=T(.3)
    g=.09*np.sin(2*np.pi*65*u)*np.exp(-u*40)+(.05*nz(n,200,900)*np.sin(np.pi*np.minimum(u/.22,1))**2*np.exp(-u*9) if mud else .045*nz(n,250,2200)*np.exp(-u*32)*np.minimum(u/.006,1))
    pan(o,s,g,.5+r.uniform(-.08,.08))
def drop(o,s,a):
    n,u=T(.12);f=r.uniform(500,1500);pan(o,s,a*(np.sin(2*np.pi*f*u*(1+u*3))*np.exp(-u*45)+.5*nz(n,800,6000)*np.exp(-u*120)),r.uniform(.15,.85))
def save(k,o):
    x=np.stack(o,1);x*=.6/abs(x).max();w=wave.open(f"sfx{k}.wav","wb");w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((x*32767).astype("<i2").tobytes())
D=169/24
n,t=T(D);o=[np.zeros(n),np.zeros(n)]
for c in(0,1):o[c]+=.006*nz(n,100,500)
for s in():
    m,u=T(.8);pan(o,s,.02*nz(m,900,4500)*np.sin(np.pi*u/.8)**2*(1+.4*np.sin(2*np.pi*9*u)),.35)
for s in(.8,1.25,5.2):
    m,u=T(.28);f=620*(1-.15*u/.28);ph=2*np.pi*np.cumsum(f*np.ones(m))/sr
    pan(o,s,.007*sum(np.sin(k*ph+.8*np.sin(2*np.pi*70*u))/k**.6 for k in range(1,7))*np.sin(np.pi*u/.28),.8)
rev(o,.35,4);save("02",o)
n,t=T(D);o=[np.zeros(n),np.zeros(n)]
for c in(0,1):o[c]+=.005*nz(n,100,500)+.004*np.sin(2*np.pi*4300*t)*(np.sin(2*np.pi*17*t)>.3)*(np.sin(2*np.pi*.6*t+c*.4)>0)
for p,a,b in((.25,.4,2.6),(.7,2.4,4.2),(.45,4.0,6.6)):
    s=a
    while s<b:
        d=r.uniform(.07,.2);m,u=T(d);f=r.choice([600,900,1400,2000,2600]);g=nz(m,f*.8,f*1.3)+.5*nz(m,f*2,f*3)
        pan(o,s,.022*g*np.sin(np.pi*u/d)**.8,p);s+=d+(r.uniform(.15,.35) if r.random()<.2 else r.uniform(.01,.05))
rev(o,.2,5);save("04",o)
n,t=T(D);o=[np.zeros(n),np.zeros(n)]
for c in(0,1):o[c]+=.05*nz(n,900,7500)+.03*nz(n,200,900)
s=0
while s<D:drop(o,s,r.uniform(.03,.09));s+=r.exponential(.02)
for s in np.arange(.4,D-.3,.72):step(o,s,1)
u=np.maximum(t-3,0)
for c in(0,1):o[c]+=.09*nz(n,25,120)*np.minimum(u/.4,1)*np.exp(-u*1.1)
rev(o,.1);save("08",o)
