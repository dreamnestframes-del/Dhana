"""Fit the finished pictures to a recorded voice.
 retime.py <voice.wav> <align.json> <old timeline.json> <out dir>
Shortens pauses, then warps each scene so that what is shown lands on the word that names it."""
import sys,json,numpy as np
from scipy.io import wavfile
from scipy.optimize import lsq_linear
V,AL,OLD,O=sys.argv[1:5]; sr,x=wavfile.read(V); x=x.astype(np.float32)/32768; AL=json.load(open(AL)); TL=json.load(open(OLD)); KEEP=.24
# word (and which occurrence) -> position inside the rendered scene
CUE=dict(intro=[('இருக்கிற',0,.42)],mix=[('சிமெண்ட்,',0,.465),('மணல்,',0,.515),('ஜல்லி,',0,.565),('தண்ணீர்',0,.615),('ஒன்னா',0,.73),('கான்கிரீட்.',0,.87)],
 tea=[('சர்க்கரை',1,.33),('ஸ்பூனால',0,.65),('ஒரே',0,.79)],settle=[('சுத்தாம',0,.11),('ஜல்லி',0,.27),('சுத்திக்கிட்டே',0,.62),('சமமா',0,.75)],
 blades=[('ரகசியம்',0,.34),('ஸ்பைரல்',0,.6)],screw=[('ஸ்க்ரூவை',0,.32),('எதிர்ப்பக்கம்',0,.665)],inward=[('டிரம்',0,.14),('பிளேடுகள்,',0,.35),('அதனால',0,.71)],
 washer=[('மேல',0,.35),('அப்புறம்',0,.51)],lift=[('மேல',0,.21),('அப்புறம்',0,.45)],bottle=[('கொட்டிடும்.',0,.24),('மேல',0,.6),('தண்ணீர்',1,.73)],
 tilt=[('சாய்வா',0,.15),('வாய்ப்பகுதி',0,.33),('கனமான',0,.45)],gear=[('சின்ன',0,.33),('பெரிய',0,.45),('வேகம்',0,.65)],
 motor=[('ஹைட்ராலிக்',0,.23),('கியர்',0,.35),('மெதுவா,',0,.43),('பின்னாடி',0,.615),('ரோலர்',0,.675)],reverse=[('எதிர்ப்பக்கம்',0,.15),('பிளேடுகள்',0,.41),('வெளியே',1,.7)],
 outro=[('ஒரு',0,.11),('எதிர்ப்பக்கம்',0,.29),('அடுத்த',0,.465)])
# --- pauses
h=sr//100; e=np.array([np.abs(x[i:i+h]).max() for i in range(0,len(x)-h,h)]); q=e<10**(-38/20); cuts=[]; i=0
while i<len(q):
    j=i
    while j<len(q) and q[j]: j+=1
    if (j-i)/100>KEEP: m=int(KEEP*50); cuts.append(((i+m)/100,(j-m)/100) if i else (0,(j-m)/100))
    i=max(j,i+1)
keep=np.ones(len(x),bool)
for a,b in cuts: keep[int(a*sr):int(b*sr)]=False
y=x[keep]; new=lambda t:t-sum(min(t,b)-a for a,b in cuts if t>a)
f=int(.004*sr); p=0                                      # tiny fades at the joins
for a,b in cuts:
    c=int(round(new(a)*sr))
    if f<c<len(y)-f: y[c-f:c]*=np.linspace(1,0,f); y[c:c+f]*=np.linspace(0,1,f)
LEAD=.15; W=[[dict(w=w['w'],a=new(w['a'])+LEAD,b=new(w['b'])+LEAD) for w in s] for s in AL]
end=len(y)/sr+LEAD; B=[0]+[round((a[-1]['b']*.5+b[0]['a']*.5)*24) for a,b in zip(W,W[1:])]+[round((end+.9)*24)]
wavfile.write(O+'/voice.wav',sr,(np.r_[np.zeros(int(LEAD*sr)),y]*32767).astype(np.int16))
for s,w,f0,f1 in zip(TL,W,B,B[1:]):
    n0=s['f1']-s['f0']; D=(f1-f0)/24; K=[(0,0)]
    for word,k,pos in CUE[s['id']]: K.append(([q['a'] for q in w if q['w']==word][k]-f0/24-.08,pos))
    # smooth playback speed (bounded) that reaches every cue as closely as possible
    K=np.array(K[1:]); m=f1-f0; g=6; n=int(np.ceil(m/g)); G=np.minimum(np.arange(1,m)//g,n-1); C=np.zeros((m,n)); C[1:]=np.cumsum(np.eye(n)[G],0)
    A=[C[int(round(t*24))]*1.0 for t in K[:,0]]+[C[-1]*30]+[r*9 for r in np.diff(np.eye(n),axis=0)]; r=np.r_[K[:,1]*n0,(n0-1)*30,np.zeros(n-1)]
    warp=np.minimum(C@lsq_linear(np.array(A),r,(.75,2.3)).x,n0-1)
    v=np.diff(warp); assert v.min()>=0
    print(f"{s['id']:7}{f0/24:7.2f} len {D:5.2f} speed {v.min():.2f}..{v.max():.2f}",'cue error s',[float(round(np.interp(p*n0,warp,np.arange(m))/24-t,2)) for t,p in K])
    s.update(n0=n0,f0=f0,f1=f1,warp=[round(float(q),3) for q in warp],words=[dict(w=q['w'],a=round(q['a']-f0/24,3),b=round(q['b']-f0/24,3)) for q in w],lead=0,speech=D)
json.dump(TL,open(O+'/timeline.json','w'),ensure_ascii=False); print('pauses cut %.1fs, total %.2fs'%((~keep).sum()/sr,B[-1]/24))
