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
n,t=T(D);o=[np.zeros(n),np.zeros(n)];wind(o,t,.028);[step(o,s,0) for s in np.arange(.35,D-.3,.62)];bird(o,1.9,.8,2600);rev(o,.12);save("01",o)
D7=145/24
n,t=T(D7);o=[np.zeros(n),np.zeros(n)];wind(o,t,.012)
u=np.maximum(t-.1,0);e=np.minimum(u/.08,1)*(np.exp(-u*.9)+.5*np.exp(-((u-1.3)/.5)**2))
for c in(0,1):o[c]+=.17*nz(n,25,130)*e+.03*nz(n,100,500)*np.exp(-u*4)*(u>0)
drop(o,.55,.3)
s=1.3
while s<D7:drop(o,s,r.uniform(.05,.16));s+=r.exponential(max(.008,.3*np.exp(-(s-1)*.9)))
for c in(0,1):o[c]+=.05*nz(n,900,7000)*np.clip((t-2)/3.5,0,1)**1.6
rev(o,.1);save("07",o)
n,t=T(D);o=[np.zeros(n),np.zeros(n)]
den=np.clip((t-.5)/.6,0,1)*(1-.5*np.clip((t-4.5)/2,0,1))
for c in(0,1):o[c]+=.015*nz(n,2000,8000)*den
for s in np.sort(r.uniform(.5,D-.1,2600)):
    if r.random()<den[int(s*sr)]:
        m,v=T(.02);pan(o,s,r.uniform(.02,.09)*np.sin(2*np.pi*r.uniform(1800,5200)*v)*np.exp(-v*380),r.uniform(.3,.7))
for c in(0,1):o[c]+=.012*nz(n,900,6000)
rev(o,.08,6);save("10",o)
n,t=T(D);o=[np.zeros(n),np.zeros(n)];wind(o,t,.012);[step(o,s,1) for s in np.arange(.4,D-.3,.75)]
for s in(1.1,2.6,4.1,5.6):
    for z in r.uniform(0,.25,45):drop(o,s+z,.012)
for s,p,f in((.3,.2,2900),(1.9,.85,2300),(3.4,.3,3300),(5,.75,2600)):bird(o,s,p,f)
rev(o,.12);save("11",o)
