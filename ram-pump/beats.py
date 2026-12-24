"""moments shared by picture (scene.py) and sound (audio.py), all derived from build/timing.json (absolute seconds)"""
import json
T=json.load(open('build/timing.json')); SH={s['id']:s for s in T['shots']}
def c(i,k): return SH[i]['caps'][k][0]
def e(i,k): return SH[i]['caps'][k][1]
def at(i,k,q): return c(i,k)+(e(i,k)-c(i,k))*q
FULL='cycle1' in SH
if FULL:
    SLAM=at('slam',0,.88); WHY=at('why',0,.62); PULSE=(c('wave',0)+.3,e('wave',0)+.25); TAP=at('wave',2,.3)
    RISE_=(at('uphill',1,.02),at('uphill',1,.42),at('uphill',1,.62),e('uphill',1)+.1)
    LIFT=at('disk',3,.72); EARLY=at('weight',0,.6); LOAD=at('weight',1,.12); LATE=at('weight',1,.9)
    BRAKE=at('why',2,.42)
    K=[(SH['cycle1']['start'],0),(at('cycle1',0,.45),.5),(at('cycle1',0,.52),.6),(c('cycle1',1),.63),(SH['cycle2']['start'],.74),(at('cycle2',0,.42),.81),(at('cycle2',0,.68),.85),(at('cycle2',0,.92),.95),(c('cycle2',1),1.0)]
def tau(t):
    """pump phase: 0-.5 water speeds up, .6 disk shut, .62-.76 flap open, .8 flap shut, .85-.95 disk falls. outside the slow walk-through it beats once a second"""
    if t<K[0][0] or t>=K[-1][0]: return (t-K[-1][0])%1.0
    for (a,x),(b,y) in zip(K,K[1:]):
        if t<b: return x+(y-x)*(t-a)/(b-a)
def shuts(a,b):
    """times at which the disk slams between a and b"""
    out=[]; q=K[-1][0]+.6; n=int(a-q)-1
    while q+n<b:
        x=q+n
        if x>=a and not K[0][0]<=x<K[-1][0]: out.append(x)
        n+=1
    if a<=K[2][0]<b: out.append(K[2][0])
    return sorted(out)
