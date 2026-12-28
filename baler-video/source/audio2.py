import json,wave,numpy as np
SR=44100;T=json.load(open('r/src/times.json'));N=int(T['end']*SR);rng=np.random.default_rng(1)
v=np.frombuffer(wave.open('v2/voice.wav').readframes(10**9),np.int16)/32768;v=np.pad(v,(0,max(0,N-len(v))))[:N]
def lp(x,f):
    X=np.fft.rfft(x);fr=np.fft.rfftfreq(len(x),1/SR);return np.fft.irfft(X/(1+(fr/f)**4),len(x))
def bp(x,a,b):
    X=np.fft.rfft(x);fr=np.fft.rfftfreq(len(x),1/SR);return np.fft.irfft(X*np.exp(-((np.log(fr+1)-np.log((a*b)**.5))/(np.log(b/a)/2))**2),len(x))
fx=np.zeros(N);mu=np.zeros(N)
def add(b,t,x,g=1):
    i=int(t*SR)
    if i<0 or i>=N:return
    x=x[:N-i];b[i:i+len(x)]+=x*g
def pl(f,d,br=.5):
    t=np.arange(int(d*SR))/SR;return sum(np.sin(2*np.pi*f*k*t+.3*k)*np.exp(-t*(3+k*2.2))*br**(k-1) for k in range(1,7))*np.minimum(1,t*400)
# music: original light pluck pattern, 104bpm, pentatonic
bt=60/104;sc=[0,2,4,7,9];ch=[0,0,-3,-5];nb=int(T['end']/bt)
drum=lambda f0,d:(lambda t:np.sin(2*np.pi*(f0*t+f0*.12*(1-np.exp(-t*30))))*np.exp(-t*d))(np.arange(int(.3*SR))/SR)
shk=bp(rng.normal(size=int(.07*SR)),5000,11000)*np.exp(-np.arange(int(.07*SR))/SR*60)
pat=[0,2,4,2,3,1,2,4]
for b in range(nb):
    root=196*2**(ch[(b//8)%4]/12)
    if b%4==0:add(mu,b*bt,pl(root/2,1.6,.35),.55)
    for h in(0,.5):
        k=int((b+h)*2);s=sc[pat[(k+b//16)%8]]
        if (k*7+b//8)%5!=0:add(mu,(b+h)*bt,pl(root*2*2**(s/12),.7),.24)
        add(mu,(b+h)*bt,shk,.25 if h else .12)
    if b%4 in(0,2.0):add(mu,b*bt,drum(85,13),.5)
    if b%4==3:add(mu,(b+.5)*bt,drum(180,20),.25)
# engine bed
t=np.arange(N)/SR;eng=sum(np.sin(2*np.pi*f*t+2*np.sin(2*np.pi*.7*t+f))*a for f,a in((27,.5),(54,.9),(81,.5),(108,.35),(163,.15)))*(1+.35*np.sin(2*np.pi*13.5*t));eng+=lp(rng.normal(size=N),500)*2.2
on=dict(a1=1,a2=.8,a3=.8,b1=0,b2=0,c3=.9,d1=.5,e2=1,f1=1.1,f2=1.2,g3=1,h1=1,h2=.6,i2=.8,j1=.7,j2=.8,j3=.9,j4=.7,k3=.9,l2=.6)
ids=[k for k in T if k not in('end','warp')];v=v*.17/v.std();env=np.zeros(N)
for i,k in enumerate(ids):
    a=T[k][0];z=T[ids[i+1]][0] if i+1<len(ids) else T['end'];env[int(a*SR):int(z*SR)]=on.get(k,0)
q=int(.25*SR);cs=np.cumsum(np.pad(env,(q,0)));env=(cs[q:]-cs[:-q])/q;fx+=eng*env*.045
def wh(d=.45):
    n=int(d*SR);x=rng.normal(size=n);tt=np.linspace(0,1,n);return bp(x,500,3500)*np.sin(np.pi*tt)**2
def pop(f=620):
    tt=np.arange(int(.12*SR))/SR;return np.sin(2*np.pi*(f*tt+900*tt**2))*np.exp(-tt*38)
def rus(d):n=int(d*SR);x=bp(rng.normal(size=n),2500,8000)*(.5+.5*np.abs(lp(rng.normal(size=n),18)*40).clip(0,1));return x*np.sin(np.pi*np.linspace(0,1,n))**.5
def clang():
    tt=np.arange(int(.9*SR))/SR;return sum(np.sin(2*np.pi*f*tt)*np.exp(-tt*d) for f,d in((310,7),(742,9),(1190,12),(1870,16)))*.4
def thud():
    tt=np.arange(int(.5*SR))/SR;return np.sin(2*np.pi*(48*tt+4*(1-np.exp(-tt*25))))*np.exp(-tt*9)
def S(k):i=ids.index(k);a=T[k][0]-.06;z=(T[ids[i+1]][0]-.06) if i+1<len(ids) else T['end'];return lambda u:(0 if i==0 else a)+(z-(0 if i==0 else a))*np.interp(u,T['warp'][k],np.linspace(0,1,201))
for k in ids[1:]:add(fx,T[k][0]-.25,wh(),.55)
P=dict(a1=[.58],a2=[.2],a3=[.06],b1=[.14,.78],b2=[.35,.5],c1=[.35],c2=[.4],c3=[.12,.62],d1=[.25]+[.58+.025*i for i in range(8)],d2=[.38,.72],e1=[.44+.032*i for i in range(13)]+[.7],e2=[.2,.8],f1=[.08,.64],f2=[.2,.82],g1=[.32],g2=[.3,.76],g3=[.18,.66],h1=[.12,.76],h2=[.12,.74],i1=[.04,.8],i2=[.05,.5],i3=[.45,.56,.82],j1=[.28,.6],j2=[.02,.45],j3=[.1,.18,.74],j4=[.16,.42,.6],k1=[.05,.52],k2=[.1,.4,.76],k3=[.5],l1=[.5],l2=[.18,.62])
for k,us in P.items():
    for i,u in enumerate(us):add(fx,S(k)(u),pop(560+(i%6)*70),.28)
for k,u in(('a2',.34),('g1',.3),('k2',.72),('i1',.6)):add(fx,S(k)(u),thud(),.8)
for k,u in(('b1',.68),('a2',.02),('k3',.33),('h1',.72),('k2',.42),('i1',.32)):add(fx,S(k)(u),clang(),.3)
for k,u,d in(('c1',.12,3),('c3',.05,2.6),('e2',.05,5),('g1',.5,1.4),('i1',.72,1.4),('g3',.05,5),('d2',.18,1),('d2',.6,1),('l1',.05,3),('a3',.1,1.5)):add(fx,S(k)(u),rus(d),.5)
for i in range(8):add(fx,S('g2')(.3+.0525*(i+1)),lp(rng.normal(size=6000),700)*np.exp(-np.arange(6000)/900),.8)
tt=np.arange(int(.16*SR))/SR;bz=np.sign(np.sin(2*np.pi*880*tt))*.5*np.minimum(1,(.16-tt)*60)
for i in range(4):add(fx,S('h2')(.74)+i*.31,lp(bz,3500),.22)
tt=np.arange(int(.12*SR))/SR;add(fx,S('j4')(.2),bp(rng.normal(size=len(tt)),3000,9000)*np.exp(-tt*50),1.6)
for f in(1318,1760):add(fx,S('l2')(.63)+(f==1760)*.13,pl(f,1.2,.3),.3)
hy=bp(rng.normal(size=int(1.6*SR)),900,4000)*np.sin(np.linspace(0,np.pi,int(1.6*SR)))**.6;add(fx,S('k2')(.42),hy,.35)
mu*=.9/abs(mu).max();fx*=1
e=np.sqrt(np.convolve(v[::50]**2,np.ones(220)/220,'same'));e=np.repeat(e,50)[:N];e=np.pad(e,(0,N-len(e)));dk=1-.5*np.clip(e/.06,0,1)
fade=np.minimum(1,(T['end']-t)/1.0)
def wr(n,x):
    x=np.tanh(x*1.0);x*=.95/max(.95,abs(x).max());w=wave.open(n,'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype(np.int16).tobytes())
wr('mix2.wav',(v*1.0+(mu*.24+fx*.55)*dk)*fade);wr('novoice2.wav',(mu*.5+fx*1.1)*fade)
print('voice rms',v.std(),'bed',((mu*.32+fx*.75)*dk).std(),'peak fx',abs(fx).max())
