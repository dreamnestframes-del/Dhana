"""வெளியில் உருவாக்கிய குரலுக்கு ஏற்ப render ஆன frames-ஐ நேரம் பொருத்தும் (மீண்டும் render வேண்டாம்).
python fit.py <voice.wav> <cuts.json> <old_frames> <old_info.json> <out_frames> <out_voice>
cuts.json: {"tyre":[[தொடக்கம்,முடிவு],...]}  ஒவ்வொரு வாக்கியமும் voice.wav-இல் இருக்கும் இடம் (வினாடி)"""
import sys,json,os,subprocess,wave,pathlib
import numpy as np
wav,cuts,OF,OI,NF,NV=sys.argv[1:7]; SR=44100; FPS=24
CUT=json.load(open(cuts)); OLD=json.load(open(OI)); PAUSE,INNER,SEGGAP,TEMPO=.13,.16,.17,1.06   # TEMPO: குரல் வேகம்
os.makedirs(NF,exist_ok=True); os.makedirs(NV,exist_ok=True)
W=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',wav,'-af',f'highpass=f=70,loudnorm=I=-17:TP=-2:LRA=7,atempo={TEMPO}','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32)
def tighten(a,b):
    """வாக்கியத்துக்குள் உள்ள நீண்ட மௌனத்தை INNER அளவுக்குக் குறைக்கும்"""
    w=W[int(a/TEMPO*SR):int(b/TEMPO*SR)]; h=441; e=np.array([np.sqrt(np.mean(w[i:i+h]**2)) for i in range(0,len(w)-h+1,h)]); v=e>.0125; on=np.where(v)[0]
    st=max(0,on[0]-5); en=min(len(v),on[-1]+11); keep=[]; p=st
    for x,y in zip(on[:-1],on[1:]):
        g=y-x-1
        if g*.01>INNER+.05: keep.append((p,x+1+8)); p=y-8      # இருபுறமும் 0.08 வினாடி மிச்சம்
    keep.append((p,en)); f=np.linspace(0,1,220); out=[]
    for x,y in keep: s=w[x*h:y*h].copy(); s[:220]*=f; s[-220:]*=f[::-1]; out.append(s)
    return np.concatenate(out)
info={}
for k,ss in CUT.items():
    P=[tighten(*s) for s in ss]; m=[];n=0;out=[]
    for i,p in enumerate(P):
        m.append(n/SR); out.append(p); n+=len(p)
        if i<len(P)-1: z=np.zeros(int(PAUSE*SR),np.float32); out.append(z); n+=len(z)
    w=np.concatenate(out); info[k]=dict(dur=len(w)/SR,marks=m)
    with wave.open(f'{NV}/{k}.wav','wb') as f: f.setnchannels(1);f.setsampwidth(2);f.setframerate(SR);f.writeframes((np.clip(w,-1,1)*32767).astype('<i2').tobytes())
json.dump(info,open(f'{NV}/info.json','w'),indent=1)
# ஒவ்வொரு shot: நிகழ்வுகள் [(வாக்கியம், கூடுதல் வினாடி, நீடிக்கும் வினாடி)]
EV={'tyre':[(2,.7,0)],'axle':[],'plank':[(1,.3,.8),(2,1.0,0)],'shake':[],'spring':[],'block':[(1,.15,0)],'steer':[(1,.2,0)],'engine':[(1,.1,.9),(3,-.5,0)],'gear':[(1,.1,0)],'brake':[(2,-.2,1.0),(4,-.9,0)],'body':[(1,-1.3,1.9),(2,-.1,0)],'final':[(2,-1.0,0)],'drive':[],'shock':[],'cool':[],'light':[],'airbag':[]}
EV={k:v for k,v in EV.items() if ('final' if k=='drive' else k) in CUT}
FX={'axle':[(0,1.85),(0,2.15)],'plank':[(0,1.6),(1,.78),(2,2.65)],'spring':[(0,1.6+.12*i) for i in range(4)],'steer':[(0,.8)],'engine':[(1,.64),(3,-.05)],'gear':[(1,1.15)],'brake':[(2,.75)],'tyre':[(2,2.2)],'body':[(1,-.45),(1,.55),(2,.75),(2,1.55),(2,2.35),(2,3.15)],'final':[(2,-.1)],'shock':[(1,.6+.1*i) for i in range(4)],'cool':[(1,.95)],'light':[(1,1.32)],'airbag':[(1,.52)]}
fx={}
for n,ev in EV.items():
    seg='final' if n=='drive' else n; O,N=OLD[seg],info[seg]; fr=json.load(open(f'{OF}/{n}.json')); L=len(fr); R=lambda t:round(t*FPS)
    if n=='final': ln=R(N['marks'][2]-.08)
    elif n=='drive': ln=R(N['dur']-N['marks'][2]+.08+.75)
    else: ln=R(N['dur']+SEGGAP)
    o=[R(O['marks'][k]+d) for k,d,_ in ev]; w=[R(N['marks'][k]+d) for k,d,_ in ev]; src=list(range(L)); note=''
    if n=='steer':     # தடை முன் நிற்கும் நேரம்: நிலையான படங்கள்
        a=30; hold=w[0]-a; src=list(range(a))+[a]*max(0,hold)+list(range(o[0],L)); note=f'hold {hold}'
    elif len(ev)==1:
        s=o[0]-w[0]; src=list(range(s,L)) if s>=0 else [(s+i)%24 for i in range(-s)]+list(range(L))
    elif len(ev)==2:
        dif=(o[1]-o[0])-(w[1]-w[0]); k=round(dif/24); z0=o[0]+R(ev[0][2])+1; z1=o[1]; err=dif-24*k     # err>0: இரண்டாவது நிகழ்வு தாமதம்
        if k>0 and z1-z0<24*k: k=(z1-z0)//24; err=dif-24*k
        if k>=0: src=list(range(z0))+list(range(z0+24*k,L))
        else: assert z1-z0>=24,(n,z0,z1); src=list(range(z0))+list(range(z0,z0+24))*(-k)+list(range(z0,L))
        e1=-int(err/2) if abs(err)>3 else 0; s=o[0]-(w[0]+e1)
        if n=='plank': s=max(0,min(26,s))
        src=src[s:] if s>=0 else [(s+i)%24 for i in range(-s)]+src; note=f'err {err}'
    per=48 if n=='steer' else 24
    while len(src)<ln: src.append(src[-per] if n not in('tyre','block','brake') else src[-1])
    src=src[:ln]; off=[]
    for q,(k,d,_) in zip(o,ev): off.append((src.index(q)-R(N['marks'][k]+d)) if q in src else 'கடைசியில் இல்லை')
    fx[n]=[src.index(R(O['marks'][k]+d))/FPS for k,d in FX.get(n,[]) if R(O['marks'][k]+d) in src]
    print(f'{n:7s} old {L} new {ln}',note,'offsets(frames)',off,'fx',len(fx[n]),'/',len(FX.get(n,[])))
    json.dump([fr[i] for i in src],open(f'{NF}/{n}.json','w'))
json.dump(fx,open(f'{NF}/fx.json','w'))
for p in pathlib.Path(OF).resolve().iterdir():      # படங்களும் சிறு காட்சிகளும் அப்படியே
    q=pathlib.Path(NF)/p.name
    if (p.is_dir() or p.name.endswith('.region.json') or p.name.startswith('p_')) and not q.exists(): q.symlink_to(p)
print('மொத்தம்',sum(len(json.load(open(f'{NF}/{n}.json'))) for n in EV)/FPS)
