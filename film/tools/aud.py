import numpy as np,wave
sr=48000;D=169/24;N=int(sr*D);t=np.arange(N)/sr;r=np.random.default_rng(3)
def bp(x,lo,hi):
    F=np.fft.rfft(x);f=np.fft.rfftfreq(len(x),1/sr);return np.fft.irfft(F*np.exp(-(f/hi)**2)*(1-np.exp(-(f/lo)**2)),len(x))
wind=bp(r.normal(size=N),120,600);wind/=wind.std();wind*=.028*(1+.5*np.sin(2*np.pi*.19*t)+.25*np.sin(2*np.pi*.43*t+1))
steps=np.zeros(N)
for i,s in enumerate(np.arange(.35,D-.3,.62)):
    n=int(.2*sr);u=np.arange(n)/sr;g=bp(r.normal(size=n),250,2200);g/=g.std();a=int(s*sr)
    steps[a:a+n]+=(.05*g*np.exp(-u*32)*np.minimum(u/.006,1)+.10*np.sin(2*np.pi*70*u)*np.exp(-u*45))*(1 if i%2 else .8)
fl=np.zeros(N);sa=440
for s,d,k in[(.9,1.5,0),(2.4,.7,3),(3.1,1.6,5),(4.8,.6,3),(5.4,1.5,0)]:
    n=min(int(d*sr),N-int(s*sr));u=np.arange(n)/sr;f=sa*2**(k/12)*(1-.03*np.exp(-u*14))*(1+.005*np.sin(2*np.pi*5*u)*np.minimum(u/.6,1))
    ph=2*np.pi*np.cumsum(f)/sr;e=np.minimum(u/.12,1)*np.minimum((d-u).clip(0)/.3,1);b=bp(r.normal(size=n),900,3500);b/=b.std()
    a=int(s*sr);fl[a:a+n]+=e*(np.sin(ph)+.28*np.sin(2*ph)+.1*np.sin(3*ph)+.05*b)*.085
dr=sum(np.sin(2*np.pi*f*t+p)*g for f,p,g in[(110,0,.035),(165,.5,.02),(220.6,1,.012)])*np.minimum(t/2,1)
out=[]
for ch in(0,1):
    n=int(2.2*sr);ir=np.random.default_rng(10+ch).normal(size=n)*np.exp(-np.arange(n)/sr*3);ir/=np.sqrt((ir**2).sum())
    L=N+n;w=np.fft.irfft(np.fft.rfft(fl,L)*np.fft.rfft(ir,L),L)[:N]
    out.append(np.roll(wind,ch*900)+steps+fl*.8+w*.45+dr)
x=np.stack(out,1);x*=(np.minimum(t/.4,1)*np.minimum((D-t)/.5,1))[:,None];x*=.7/abs(x).max()
w=wave.open("a01.wav","wb");w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((x*32767).astype("<i2").tobytes())
