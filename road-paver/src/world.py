"""Pure-numpy world: ground profile, floating-screed physics, timeline, camera.
Shared by the Blender renderer (scene.py) and the 2D overlay (overlay.py)."""
import json,os
import numpy as np
W=os.environ.get("WORK",".")
FPS=24
T=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"shots3d.json")))   # shot lengths of the 3D render
SH={s["name"]:(s["start"],s["end"]) for s in T["shots"]}
ORDER=[s["name"] for s in T["shots"]]
TOTAL=T["total"]; NF=int(TOTAL*FPS)

# ---- ground
def h(x):
    x=np.asarray(x,float)
    return .098*np.sin(2*np.pi*x/5.2)+.038*np.sin(2*np.pi*x/2.9+1.1)+.018*np.sin(2*np.pi*x/9.7+.4)
HINGE=np.array([.75,1.36,.66]); SCREED_X=-2.6; ARM=HINGE[0]-SCREED_X
MAT_T=.26; HALF=1.9
_s=np.linspace(-1.35,1.45,15)
def pose(x):
    """machine height + pitch (rise/run) from the ground under its tracks"""
    g=h(np.asarray(x)[...,None]+_s); z=g.mean(-1)+.03
    return z,.6*((g-g.mean(-1,keepdims=True))*(_s-_s.mean())).sum(-1)/((_s-_s.mean())**2).sum()
def local(x,lx,lz):
    z,p=pose(x); return z+p*lx+lz
# simulate: a towed plate chases its tow point,  dz/dx=(z_tow-z)/ARM
DX=.01; XS=np.arange(-45,90,DX)
_tow=local(XS,HINGE[0],0.)
_zf=np.zeros_like(XS)
for i in range(1,len(XS)): _zf[i]=_zf[i-1]+DX*(_tow[i-1]-_zf[i-1])/ARM
_zf+=MAT_T-_zf.mean()
_zr=np.maximum(local(XS,SCREED_X,0.)+MAT_T+.02,h(XS+SCREED_X)+.05)        # bolted: copies the machine
def zfloat(mx): return np.interp(mx,XS,_zf)
def zrigid(mx): return np.interp(mx,XS,_zr)
def mat_top(x,mode="float",x0=None):
    """finished surface at world x"""
    mx=np.asarray(x)-SCREED_X; f=zfloat(mx)
    if mode=="float": return f
    k=np.clip((mx-x0)/1.5,0,1); return f*(1-k)+zrigid(mx)*k

# ---- machine travel
SPEED=dict(hook=.95,explode=.0,dosa=0,mix=0,truck=.42,conveyor=.22,auger=.25,screed=.5,bolted=1.0,hinge=.5,slow=.62,section=1.2,roller=0,reveal=.8,end=.8)
_t=np.arange(0,TOTAL+1,1/240); _v=np.zeros_like(_t)
for n,(a,b) in SH.items(): _v[(_t>=a)&(_t<b)]=SPEED[n]
_k=np.hanning(121); _v=np.convolve(np.pad(_v,60,mode="edge"),_k/_k.sum(),"valid")
_x=np.cumsum(_v)/240
JUMP=dict(section=-7.)   # hard-cut shots can re-place the machine
def shot(t):
    for n in ORDER:
        if t<SH[n][1]: return n
    return ORDER[-1]
def mx(t): return float(np.interp(t,_t,_x))
def u(t,n):
    a,b=SH[n]; return (t-a)/(b-a)
def ease(a):
    a=np.clip(a,0,1); return a*a*(3-2*a)
def win(t,a,b,f=.5): return float(ease((t-a)/f)*ease((b-t)/f))
_c=mx(SH["section"][0])+.6+np.arange(-.9,.9,.02); SEC_X=float(_c[np.argmax(h(_c+1.25)-h(_c-1.25))])   # cutaway centred on a dip-to-hump slope
SET_X=mx(SH["dosa"][0])+1.1     # cooking demo beside the road
SET=np.array([SET_X,-4.0,.0]); HEAP=np.array([SET_X+3.0,-3.9,0.])

# ---- camera: per-shot keys (u, pos, target, lens mm); R = relative to machine x
R,A="R","A"
CAM=dict(
 hook=[R,(0,(1.3,-4.4,.95),(.5,0,.62),27),(.36,(-.4,-4.9,1.25),(-.3,0,.75),25),(.62,(-5.6,-4.9,2.5),(-2.3,-.3,.75),25),(1,(-7.9,-5.3,3.3),(-2.2,-.2,.9),25)],
 explode=[R,(0,(-6.6,-6.7,3.3),(-.3,0,1.3),24),(1,(-3.6,-8.6,3.4),(.2,0,1.75),24)],
 dosa=[A,(0,(-.5,-2.0,2.35),(0,0,.84),30),(1,(.45,-1.55,2.0),(0,0,.84),30)],
 mix=[A,(0,(2.0,-3.2,1.9),(2.9,.1,.35),27),(1,(3.5,-3.3,1.6),(3.0,.1,.35),27)],
 truck=[R,(0,(1.2,-6.6,3.7),(3.3,0,1.0),24),(.42,(2.2,-5.6,3.2),(3.5,0,1.1),25),(.55,(3.0,-4.0,.9),(3.3,0,.6),30),(1,(2.6,-4.3,1.15),(3.2,0,.65),30)],
 conveyor=[R,(0,(-1.4,-4.6,3.3),(.6,0,.6),26),(1,(-2.6,-3.9,3.0),(-.5,0,.5),26)],
 auger=[R,(0,(-5.6,-2.7,2.3),(-1.9,0,.45),30),(1,(-5.2,-3.2,2.0),(-1.9,-.15,.45),30)],
 screed=[R,(0,(-6.3,-4.2,2.5),(-2.5,-.1,.65),28),(1,(-5.6,-4.8,1.7),(-2.5,-.5,.6),30)],
 bolted=[R,(0,(-4.9,-6.2,1.7),(-1.9,0,.85),28),(1,(-7.0,-6.0,2.0),(-3.0,0,.65),28)],
 hinge=[R,(0,(-1.0,-5.0,1.5),(-.3,-1,.9),28),(.42,(.55,-3.9,1.05),(.5,-1.2,.68),34),(.6,(-3.4,-4.6,1.0),(-2.2,-1.,.55),30),(1,(-3.7,-5.3,1.05),(-1.9,-1.,.6),28)],
 slow=[R,(0,(-3.0,-7.2,1.75),(-1.2,0,.85),27),(1,(-3.9,-7.0,1.6),(-2.0,0,.75),28)],
 section=[A,(0,(-.9,-6.5,1.05),(-.15,-1.9,.22),29),(1,(.5,-6.3,.95),(.1,-1.9,.18),30)],
 roller=[A,(0,(.5,-6.3,.95),(.1,-1.9,.18),30),(1,(-.2,-6.1,1.05),(0,-1.9,.22),29)],
 reveal=[R,(0,(-6.0,-5.4,2.4),(-1.2,0,1.1),24),(1,(-8.6,-5.4,4.6),(-.8,0,1.1),24)],
 end=[R,(0,(-8.6,-5.4,4.6),(-.8,0,1.1),24),(1,(-11.5,-4.2,6.0),(0,0,1.0),24)],
)
CUTS={"section","bolted","reveal","hinge"}     # hard cuts; everything else glides
def _cam(n,t):
    c=CAM[n]; k=c[1:]; w=float(np.clip(u(t,n),0,1))
    o=np.array([mx(t),0,0]) if c[0]==R else (SET if n in("dosa","mix") else np.array([SEC_X,0,0]))
    i=0
    while i<len(k)-2 and w>k[i+1][0]: i+=1
    a,b=k[i],k[i+1]; e=float(ease((w-a[0])/(b[0]-a[0]))) if len(k)>2 else (w-a[0])/(b[0]-a[0])
    l=lambda j:np.array(a[j],float)*(1-e)+np.array(b[j],float)*e
    return o+l(1),o+l(2),float(l(3))
def camera(t):
    n=shot(t); p,q,f=_cam(n,t); i=ORDER.index(n)
    G=.42
    if i and n not in CUTS and t-SH[n][0]<G:             # incoming half of the glide
        p0,q0,f0=_cam(ORDER[i-1],SH[n][0]-G); e=float(ease(.5+(t-SH[n][0])/G/2)); p,q,f=p0+(p-p0)*e,q0+(q-q0)*e,f0+(f-f0)*e
    elif i<len(ORDER)-1 and ORDER[i+1] not in CUTS and SH[n][1]-t<G:
        m=ORDER[i+1]; p1,q1,f1=_cam(m,SH[n][1]+G); pp,qq,ff=_cam(n,t); pp0=pp
        e=float(ease(.5-(SH[n][1]-t)/G/2)); p,q,f=pp+(p1-pp)*e,qq+(q1-qq)*e,ff+(f1-ff)*e
    return p,q,f
def project(P,t,w,hh,sensor=24.):
    """world points -> pixels (+depth). sensor = mm across the frame WIDTH"""
    p,q,f=camera(t); P=np.atleast_2d(P); d=q-p; d=d/np.linalg.norm(d)
    r=np.cross(d,[0,0,1.]); r/=np.linalg.norm(r); up=np.cross(r,d); v=P-p
    z=v@d; s=f/sensor*w
    return np.stack([w/2+s*(v@r)/z,hh/2-s*(v@up)/z,z],-1)
