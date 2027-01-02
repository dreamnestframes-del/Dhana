"""Voice + synthesized engine, whooshes, pops and a light original music bed."""
import os,wave,numpy as np
import world as w
W=os.environ["WORK"]; SR=44100; N=int(w.TOTAL*SR)+SR//4; rng=np.random.default_rng(3); tt=np.arange(N)/SR
def rd(p):
    f=wave.open(p); return np.frombuffer(f.readframes(f.getnframes()),np.int16).astype(float)/32768
def lp(x,k): 
    f=np.fft.rfftfreq(len(x),1/SR); return np.fft.irfft(np.fft.rfft(x)/(1+(f/k)**4),len(x))
def hp(x,k): return x-lp(x,k)
vo=np.zeros(N)
for l in w.T["lines"]:
    x=rd(f"{W}/vo/{l['i']:02d}.wav"); x=x/np.sqrt((x[np.abs(x)>.02]**2).mean())*.15; i=int(l["start"]*SR); vo[i:i+len(x)]+=x[:N-i]
fx=np.zeros(N)
def put(t,x,g):
    i=int(t*SR)
    if i<0: x=x[-i:]; i=0
    x=x[:N-i]; fx[i:i+len(x)]+=x*g
def whoosh(d=.55):
    n=int(d*SR); e=np.sin(np.linspace(0,np.pi,n))**2; x=rng.normal(0,1,n); return (lp(x,900)*(1-np.linspace(0,1,n))+hp(lp(x,4000),700)*np.linspace(0,1,n)*.6)*e
def pop():
    n=int(.09*SR); t=np.arange(n)/SR; return np.sin(2*np.pi*(520+900*t/.09)*t)*np.exp(-t*45)
def ding(f=880):
    t=np.arange(int(.9*SR))/SR; return (np.sin(2*np.pi*f*t)+.5*np.sin(2*np.pi*f*2.01*t)+.25*np.sin(2*np.pi*f*3*t))*np.exp(-t*6)
def clank():
    t=np.arange(int(.35*SR))/SR; return sum(np.sin(2*np.pi*f*t)*np.exp(-t*k) for f,k in((410,14),(970,20),(1630,26),(2710,34)))/3
S=w.SH
for n in w.ORDER[1:]: put(S[n][0]-.3,whoosh(),.17)
import re
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"overlay.py")).read()
from overlay import LAB,RED,GRN
for L in LAB: put(L[0],pop(),.10)
for L in LAB:
    if L[4]==RED: put(L[0]+.02,clank(),.05)
put(7.95,ding(660),.07); put(S["reveal"][0]+3.25,ding(784),.08); put(S["reveal"][0]+3.4,ding(1175),.06); put(S["end"][0]+2.6,ding(1046),.09)
for k in range(3): put(S["bolted"][0]+.6+k*.16,clank(),.10)
put(S["truck"][0]+1.1,lp(rng.normal(0,1,int(2.8*SR)),1800)*np.sin(np.linspace(0,np.pi,int(2.8*SR))),.05)
for a in(1.0,1.5,1.9,2.3): put(S["build"][0]+a+.45,clank(),.07)
put(S["build"][0]+2.6,lp(rng.normal(0,1,int(2.4*SR)),1800)*np.sin(np.linspace(0,np.pi,int(2.4*SR))),.05)
for k in range(3): put(S["manual"][0]+.1+1.35*k,lp(rng.normal(0,1,int(.35*SR)),3000)*np.exp(-np.linspace(0,5,int(.35*SR))),.07)
put(S["screed"][0]+1.0,clank(),.09); put(S["hinge"][0]+1.35,clank(),.08)
q=int(4.8*SR); put(S["board"][0]+1.7,lp(rng.normal(0,1,q),1100)*np.sin(np.linspace(0,np.pi,q)),.03)
q=int(6*SR); put(S["teaser"][0],(np.sin(2*np.pi*46*np.arange(q)/SR)+.5*np.sin(2*np.pi*92*np.arange(q)/SR)+2*lp(rng.normal(0,1,q),200))*np.sin(np.linspace(0,np.pi,q)),.03); put(S["teaser"][0]+3.4,ding(660),.07)
n=int(3.4*SR); put(S["dosa"][0]+.5,hp(rng.normal(0,1,n),3500)*np.sin(np.linspace(0,np.pi,n))*(.6+.4*(rng.random(n)>.97)),.018)   # sizzle
v=np.interp(tt,w._t,np.minimum(w._v,1.4)); g=np.array([(0.25 if w.shot(a) in("dosa","mix","cool","manual","board","teaser","end") else 1.) for a in np.arange(0,w.TOTAL+1,.05)]); g=np.interp(tt,np.arange(0,w.TOTAL+1,.05),g)
ph=2*np.pi*np.cumsum(31+9*v)/SR; eng=(np.sin(ph)+.6*np.sin(2*ph+.4)+.4*np.sin(3*ph)+.25*np.sin(5.02*ph))*.5+lp(rng.normal(0,1,N),260)*.9; eng*=(.035+.035*v)*g
# music: 116 bpm plucks on a pentatonic, soft bass and shaker
mu=np.zeros(N); b=60/116; scale=[0,2,4,7,9]; roots=[0,-3,-7,-5]
def pluck(f,d=1.1): t=np.arange(int(d*SR))/SR; return (np.sin(2*np.pi*f*t)+.35*np.sin(4*np.pi*f*t)*np.exp(-t*6)+.12*np.sin(6*np.pi*f*t)*np.exp(-t*9))*np.exp(-t*4.2)*np.minimum(1,t/.004)
def addm(t,x,g):
    i=int(t*SR); x=x[:max(0,N-i)]; mu[i:i+len(x)]+=x*g
k=0
while k*b/2<w.TOTAL:
    bar=int(k//8); r=roots[bar%4]; t=k*b/2
    if k%2==0 or rng.random()<.45: addm(t,pluck(392*2**((r+scale[rng.integers(5)]+(12 if rng.random()<.3 else 0))/12)),.05)
    if k%4==0: addm(t,pluck(98*2**(r/12),1.4),.14)
    x=hp(rng.normal(0,1,int(.05*SR)),6000)*np.exp(-np.arange(int(.05*SR))/SR*80); addm(t,x,.018 if k%2 else .010); k+=1
env=lp(np.abs(vo),4); duck=1/(1+np.clip(env,0,None)*9)
m=vo*1.0+fx+eng*.8+mu*duck*1.0
m=np.tanh(m*1.5)/1.5; e=np.minimum(1,(N-np.arange(N))/SR/.6); m*=e; m*=.89/np.abs(m).max()
f=wave.open(f"{W}/mix.wav","wb"); f.setparams((1,2,SR,0,"NONE","")); f.writeframes((m*32767).astype(np.int16).tobytes()); f.close(); print("ok",N/SR)
