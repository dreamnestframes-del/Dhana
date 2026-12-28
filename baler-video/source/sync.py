import json,numpy as np
from lines import L
W=json.load(open('words.json'));T={};ids=[l[0] for l in L];END=163.7
for k in ids:
    q=[w for w in W if w[0]==k];T[k]=[round(q[0][2],3),round(q[-1][3],3)]
T['end']=END
A=dict(a1=[(.58,7)],a2=[(.2,3),(.4,5)],a3=[(.06,0.5),(.5,4)],b1=[(.14,3),(.48,6),(.68,8),(.78,10)],b2=[(.35,3),(.5,5)],c1=[(.35,4)],c2=[(.18,2),(.4,3),(.5,4),(.72,8)],c3=[(.12,2),(.62,6)],d1=[(.25,4),(.58,7)],d2=[(.18,3),(.38,5),(.6,6),(.72,7),(.86,8)],e1=[(.44,4),(.7,6)],e2=[(.2,5),(.8,11)],f1=[(.08,1),(.55,5),(.64,6)],f2=[(.2,4),(.3,5),(.48,7),(.6,9),(.75,11),(.82,12)],g1=[(.12,2),(.32,5),(.5,8)],g2=[(.3,4),(.6,8),(.76,10)],g3=[(.18,3),(.4,5),(.66,9)],h1=[(.12,2),(.52,7),(.72,10),(.76,12)],h2=[(.12,2),(.28,4),(.72,9.6),(.74,10)],i1=[(.04,1),(.32,4),(.72,6),(.8,8)],i2=[(.4,4),(.5,7)],i3=[(.45,6),(.56,7),(.82,8)],j1=[(.28,3),(.45,4),(.6,6)],j2=[(.02,1),(.22,3),(.5,9)],j3=[(.1,2),(.18,7),(.74,11)],j4=[(.16,3),(.2,4),(.42,5),(.6,8),(.68,11)],k1=[(.05,1),(.52,3)],k2=[(.1,2),(.4,6),(.44,8),(.6,10),(.76,12)],k3=[(.5,2)],l1=[(.5,5)],l2=[(.18,4),(.5,7),(.62,11)])
def pch(x,y,q):
    h=np.diff(x);d=np.diff(y)/h;m=np.zeros(len(x));m[0]=d[0];m[-1]=d[-1]
    for i in range(1,len(x)-1):a=2*h[i]+h[i-1];b=h[i]+2*h[i-1];m[i]=(a+b)/(a/d[i-1]+b/d[i])
    i=np.clip(np.searchsorted(x,q,'right')-1,0,len(h)-1);t=(q-x[i])/h[i]
    return (1+2*t)*(1-t)**2*y[i]+t*(1-t)**2*h[i]*m[i]+t*t*(3-2*t)*y[i+1]+t*t*(t-1)*h[i]*m[i+1]
P={}
for i,k in enumerate(ids):
    a=T[k][0]-.06 if i else 0;z=T[ids[i+1]][0]-.06 if i+1<len(ids) else END;q=[w[2] for w in W if w[0]==k];tw=lambda n:np.interp(n,range(len(q)),q)
    K=[(0,0)]+[((tw(n)-a-.04)/(z-a),u) for u,n in A[k]]+[(1,1)];x=np.array([p[0] for p in K]);y=np.array([p[1] for p in K])
    if x[1]<.012:x=np.delete(x,1);y=np.delete(y,1)
    assert (np.diff(x)>.004).all() and (np.diff(y)>0).all(),(k,K);sl=np.diff(y)/np.diff(x)
    if sl.max()>4 or sl.min()<.2:print(k,sl.round(2))
    P[k]=pch(x,y,np.linspace(0,1,201)).round(5).tolist()
T['warp']=P;json.dump(T,open('r/src/times.json','w'))
# captions
C=[];LIM=24
for k in ids:
    cur=[]
    for w in [w for w in W if w[0]==k]:
        if cur and (len(' '.join(c[1] for c in cur))+len(w[1])+1>LIM or cur[-1][1][-1] in '.!?' or (cur[-1][1][-1]==',' and len(cur)>1)):C.append(cur);cur=[]
        cur.append(w)
    C.append(cur)
out=[]
for i,c in enumerate(C):
    nx=C[i+1][0][2] if i+1<len(C) else END;e=c[-1][3]+.12;e=nx if nx-e<.45 else e+.15
    out.append(dict(w=[x[1] for x in c],t=[round(x[2],3) for x in c],e=round(e,3)))
json.dump(out,open('r/src/caps.json','w'),ensure_ascii=False);print(len(out),[ ' '.join(c['w']) for c in out[:14]])
f=lambda t:"%02d:%02d:%02d,%03d"%(t//3600,t//60%60,t%60,t*1000%1000)
open('/home/user/Dhana/baler-video/subtitles-ta.srt','w').write("\n".join(f"{i+1}\n{f(c['t'][0])} --> {f(c['e'])}\n{' '.join(c['w'])}\n" for i,c in enumerate(out)))
