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

def mk(d):
    n,t=T(d);return n,t,[np.zeros(n),np.zeros(n)]
def clay(o,s,g=.1,p=.5):
    m,u=T(.35);pan(o,s,g*sum(a*np.sin(2*np.pi*f*u)*np.exp(-u*k) for f,a,k in((310,1,22),(742,.6,30),(1290,.35,45))),p)
def scrape(o,s,d,g,p=.5,lo=500,hi=3000):
    m,u=T(d);pan(o,s,g*nz(m,lo,hi)*np.sin(np.pi*u/d)*(.6+.4*np.sin(2*np.pi*13*u)),p)
def cricket(o,t,g):
    for c in(0,1):o[c]+=g*np.sin(2*np.pi*4300*t)*np.clip(np.sin(2*np.pi*17*t)-.2,0,1)*(np.sin(2*np.pi*.6*t+c*.4)>0)
def metal(o,s,g=.03,p=.5):
    m,u=T(.5);pan(o,s,g*sum(np.sin(2*np.pi*f*u)*np.exp(-u*k) for f,k in((2100,14),(3370,18),(5210,25))),p)
def room(o,g):
    for c in(0,1):o[c]+=g*nz(len(o[c]),100,500)
n,t,o=mk(6);room(o,.006);bird(o,.6,.8,2700);bird(o,4.3,.2,3000);scrape(o,1.2,1,.018,.45);scrape(o,3,1.1,.015,.45);clay(o,2.4,.03,.45)
for s in(.9,1.0,2.9):
    m,u=T(.3);pan(o,s,.012*sum(np.sin(2*np.pi*f*u) for f in(3900,5230,6410))*np.exp(-u*25),.55)
rev(o,.25,4);save("03",o)
n,t,o=mk(4);room(o,.006);cricket(o,t,.007);metal(o,.9,.014,.6);scrape(o,1.3,.4,.01,.6);metal(o,3.2,.01,.6);rev(o,.25,4);save("05a",o)
n,t,o=mk(4);room(o,.006);cricket(o,t,.007)
for s in r.uniform(0,3.9,26):
    m,u=T(.02);pan(o,s,r.uniform(.004,.015)*nz(m,1500,7000)*np.exp(-u*300),.4)
scrape(o,1.4,1.3,.012,.5,300,1200);rev(o,.25,4);save("05b",o)
n,t,o=mk(4);wind(o,t,.01);bird(o,2.6,.85,2500)
for s in(.7,.95,1.2,1.5,1.75):scrape(o,s,.13,.05,.45,2000,8000)
rev(o,.1);save("06a",o)
n,t,o=mk(4);wind(o,t,.012);clay(o,.4,.05);scrape(o,1.6,.7,.008,.5,300,1000);rev(o,.1);save("06b",o)
n,t,o=mk(6.7)
for c in(0,1):o[c]+=.018*nz(n,900,7000)+.01*nz(n,200,900)
for s in(.5,.95,1.35):
    m,u=T(.12);pan(o,s,.13*nz(m,200,1800)*np.exp(-u*55),.5);clay(o,s,.05)
scrape(o,1.6,1.4,.04,.5,300,2200)
for s in np.concatenate([r.uniform(1.5,3.2,60),r.uniform(3.2,6.5,40)]):
    m,u=T(.03);pan(o,s,r.uniform(.01,.05)*nz(m,600,4000)*np.exp(-u*160),r.uniform(.35,.65))
rev(o,.12,4);save("09",o)
n,t,o=mk(8);wind(o,t,.018)
for c in(0,1):o[c]+=.014*nz(n,1500,6500)*(1+.7*np.sin(2*np.pi*.33*t+c))
for s,p,f in((.3,.2,2900),(1.7,.85,2400),(3,.3,3200),(4.6,.7,2700),(6.2,.4,3000)):bird(o,s,p,f)
rev(o,.12);save("12",o)
