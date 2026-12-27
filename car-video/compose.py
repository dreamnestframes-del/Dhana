"""frames + தமிழ் எழுத்து/அம்புக்குறி + குரல் + இசை -> MP4
python compose.py <frames> <voice_dir> <font_dir> <out.mp4> [--sheet a.png t1 t2 ...]"""
import sys,json,os,re,subprocess,math,wave,pathlib,functools
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
FR,VO,FD,OUT=sys.argv[1:5]; W,H,FPS=1080,1920,24
here=pathlib.Path(__file__).parent; TM=json.load(open(f'{VO}/info.json')); TXT=dict(json.load(open(f'{VO}/script.json' if os.path.exists(f'{VO}/script.json') else here/'script.json'))); FXT=json.load(open(f'{FR}/fx.json')) if os.path.exists(f'{FR}/fx.json') else None
SEQ=[(k,k,0) for k in ('hero','tyre','axle','plank','shake','spring','shock','block','steer','engine','cool','gear','brake','body','light','airbag','final')]+[('drive','final',2)]
SEQ=[x for x in SEQ if x[1] in TM]   # குரலில் இல்லாத பகுதி (உதா: hero) விடப்படும்
TITLE={'hero':('',''),'tyre':('படி 1','டயர்'),'axle':('படி 2','ஆக்சில்'),'plank':('படி 3','சேஸிஸ்'),'shake':('பிரச்சனை','வண்டி ஆடுதே!'),'spring':('படி 4','ஸ்பிரிங்'),'block':('பிரச்சனை','எப்படித் திருப்புறது?'),'steer':('படி 5','ஸ்டீயரிங்'),'engine':('படி 6','என்ஜின்'),'gear':('படி 7','கியர்'),'brake':('படி 8','பிரேக்'),'body':('படி 9','பாடி & சீட்'),'final':('முடிவு','நம்ம கார் ரெடி!')}
# shot: [(anchor, எழுத்து, விளக்கம், எந்த வாக்கியம், கூடுதல் வினாடி, label x, label y, நிறம், மறையும் வினாடி அல்லது None)]  x,y: திரை பங்கு
Y,Rd,G,B='#FFC61A','#FF5A3C','#3DDC84','#4DB8FF'
NEW=['tyre','axle','plank','spring','shock','steer','engine','cool','gear','brake','body','light','airbag']
TITLE.update(shock=('','ஷாக் அப்சார்பர்'),cool=('','ரேடியேட்டர்'),light=('','ஹெட்லைட்'),airbag=('','ஏர்பேக்'))
for i,k in enumerate([k for k in NEW if k in TM],1): TITLE[k]=(f'படி {i}',TITLE[k][1])
LAB={'shock':[('cr','குதிக்குது!','ஸ்பிரிங் மட்டும் போதாது',0,.6,.40,.25,Rd,3.2),('sa','ஷாக் அப்சார்பர்','Shock absorber: குதியை நிறுத்தும்',1,.75,.5,.76,B,None)],
'cool':[('eng','ஓவர் சூடு!','என்ஜின் கொதிக்குது',0,.5,.36,.25,Rd,'1'),('rad','ரேடியேட்டர்','Radiator: என்ஜினைக் கூல் பண்ணும்',1,1.0,.5,.76,B,None)],
'light':[('hl','ஹெட்லைட்','Headlight: பேட்டரி கரண்ட்ல எரியும்',1,1.4,.5,.76,Y,None)],
'airbag':[('dm','நாம','',0,.4,.30,.25,G,'1'),('bag','ஏர்பேக்','Airbag: கண் இமைக்கிற நேரத்துல விரியும்',1,1.1,.5,.25,Y,None)],
'tyre':[('tyre','டயர்','Tyre',1,.05,.5,.27,Y,None)],
'axle':[('axle','ஆக்சில்','Axle: டயர்களை இணைக்கும் கம்பி',1,0,.5,.72,Y,None)],
'plank':[('pl','பலகை','தள்ளுவண்டி மாதிரி',1,1.4,.42,.25,G,3.2),('ch','சேஸிஸ்','Chassis: எல்லா வெயிட்டையும் தாங்கும்',3,.0,.5,.73,Y,None)],
'shake':[('cr','ஆட்டம்!','மேடு பள்ளத்துல குலுங்குது',0,1.2,.45,.25,Rd,None)],
'spring':[('spr','ஸ்பிரிங்','Spring: அமுங்கி விரியும்',0,1.9,.36,.25,Y,None),('ty','டயர் மட்டும் அசையும்','',1,.4,.5,.73,G,None)],
'block':[('ba','தடை','',1,.5,.34,.21,Rd,None)],
'steer':[('st','ஸ்டீயரிங்','Steering',0,.8,.33,.25,Y,None),('tie','இணைப்புக் கம்பி','Tie rod: ரெண்டு டயரையும் திருப்பும்',1,.7,.5,.75,B,None)],
'engine':[('eng','என்ஜின்','Engine: ஓட வைக்கும்',1,.8,.33,.25,Y,None),('rw','சக்கரம் சுத்தும்','',2,1.4,.3,.73,G,'3'),('tank','பெட்ரோல் டேங்க்','Fuel tank',3,.4,.32,.73,Rd,None)],
'gear':[('gb','கியர் பெட்டி','Gearbox: வேகத்தைப் பலமா மாத்தும்',1,.7,.5,.76,Y,None)],
'brake':[('br','பிரேக்','Brake: டிஸ்க் + பேடு',2,.4,.36,.76,Rd,None)],
'body':[('seat','சீட்','Seat',1,.6,.4,.25,G,2.2),('body','பாடி','Body',2,.75,.22,.73,Y,None),('glass','கண்ணாடி','Windshield',2,1.7,.62,.25,B,None),('door','கதவு','Door',2,2.5,.62,.73,G,None)],
'final':[('wh','டயர்','',1,0,.60,.76,Y,None),('ax','ஆக்சில்','',1,.9,.16,.70,Y,None),('ch','சேஸிஸ்','',1,1.73,.32,.76,Y,None),('sp','ஸ்பிரிங்','',1,2.55,.86,.76,G,None),('st','ஸ்டீயரிங்','',1,3.3,.25,.24,B,None),('en','என்ஜின்','',1,4.15,.80,.24,B,None)]}
for v in LAB.values():      # YouTube Shorts பட்டன்கள் மறைக்காதபடி கீழ் எழுத்துகள் மேலே
    v[:]=[l[:6]+(l[6]-.08 if l[6]>.6 else l[6],)+l[7:] for l in v]
SUBY=1495
# zoom: shot -> [(வாக்கியம், கூடுதல் வினாடி, அளவு, எந்தப் பாகத்தை நோக்கி)]
ZOOM={'shock':[(0,.5,1.10,'cr'),(1,-.1,1.16,'sa')],'cool':[(0,.4,1.15,'eng'),(1,0,1.0,'eng'),(2,0,1.1,'rad')],'light':[(0,.2,1.08,'car'),(1,1.25,1.0,'car')],'airbag':[(0,.2,1.12,'dm'),(1,.95,1.38,'bag')],
'tyre':[(1,0,1.13,'tyre'),(2,.3,1.0,'tyre')],'axle':[(1,0,1.15,'axle'),(2,0,1.0,'axle')],'plank':[(2,0,1.0,'pl'),(3,0,1.13,'ch')],'shake':[(0,1.1,1.12,'cr'),(1,0,1.2,'cr')],
'spring':[(1,0,1.16,'ty'),(2,0,1.04,'ty')],'block':[(1,0,1.18,'ba'),(2,0,1.04,'ba')],'steer':[(1,0,1.16,'st'),(2,0,1.03,'st')],'engine':[(1,.7,1.17,'eng'),(2,.2,1.0,'eng'),(3,0,1.1,'tank')],
'gear':[(1,.6,1.15,'gb'),(2,.2,1.02,'gb')],'brake':[(2,.3,1.2,'br'),(4,0,1.03,'br')],'body':[(1,.4,1.12,'seat'),(2,-.1,1.0,'seat'),(3,.1,1.1,'glass')],'final':[],'drive':[(2,.4,1.07,'car')]}
def cam(x,t,an):
    """அந்த நொடியின் zoom மற்றும் மையம்"""
    s0=SEG[x['s']]; mk=TM[x['s']]['marks']; z,cx,cy=1.0,.5,.45
    for k,o,zz,a in ZOOM.get(x['n'],[]):
        q=(t-s0-mk[k]-o)/.38
        if q>0 and a in an: e=eo(q); z+=(zz-z)*e; cx+=(min(.8,max(.2,an[a][0]))-cx)*e; cy+=(min(.62,max(.35,an[a][1]))-cy)*e
    u=t-x['f0']/FPS; z*=1+.012*min(u,4)/1.0*.5+(.16*(1-eo(u/.32)) if x['f0'] and x['n']!='drive' else 0)     # மெல்ல நெருங்கும் + காட்சி மாறும் துள்ளல்
    if FXT:
        for h in FXT.get(x['n'],[]):
            if 0<=u-h<.35: z*=1+.03*math.exp(-9*(u-h)); cy+=.006*math.sin((u-h)*70)*math.exp(-10*(u-h))   # பாகம் பொருந்தும் அதிர்வு
    return z,cx,cy
# முதன்மை shot -> (சிறு காட்சி, தொடங்கும் வாக்கியம், தலைப்பு)
PIP={'axle':('p_pin',2,'சப்பாத்திக் கட்டை'),'spring':('p_mat',2,'மெத்தை'),'steer':('p_bar',2,'சைக்கிள்'),'engine':('p_ped',2,'பெடல் மிதிக்கிறது'),'gear':('p_gear',2,'கியர் உள்ளே'),'brake':('p_disc',3,'பிரேக் உள்ளே')}
@functools.lru_cache(None)
def font(sz,w='ExtraBold'): return ImageFont.truetype(f'{FD}/MuktaMalar-{w}.ttf',sz,layout_engine=ImageFont.Layout.RAQM)
def tw(s,f): return f.getlength(s)
def eb(x): x=max(0,min(1,x)); c=1.70158; return 1+(c+1)*(x-1)**3+c*(x-1)**2
def eo(x): x=max(0,min(1,x)); return 1-(1-x)**3
# --- timeline
SH=[];t0=0.;AUD=[]
for i,(n,s,k) in enumerate(SEQ):
    fr=json.load(open(f'{FR}/{n}.json')); m=TM[s]['marks']; a=0 if k==0 else m[k]-.08
    if k==0: AUD.append((s,t0+.12))
    SH.append(dict(n=n,s=s,a=a,f0=round(t0*FPS),N=len(fr),fr=fr)); t0+=len(fr)/FPS
TOTAL=sum(x['N'] for x in SH); f=0
for x in SH: x['f0']=f; f+=x['N']
AUD=[]; 
for x in SH:
    if x['a']==0: AUD.append((x['s'],x['f0']/FPS+.06))
SEG={s:t for s,t in AUD}
def subs():
    out=[]
    for s,t in AUD:
        ss=[q.strip() for q in re.findall(r'[^.!?]+[.!?]',TXT[s])]; m=TM[s]['marks']+[TM[s]['dur']]
        for i,q in enumerate(ss):
            w=q.split(); lines=[]; cur=''
            for z in w:
                if tw((cur+' '+z).strip(),font(64,'ExtraBold'))>930: lines.append(cur); cur=z
                else: cur=(cur+' '+z).strip()
            lines.append(cur); pages=[lines[j:j+2] for j in range(0,len(lines),2)]
            L=[sum(map(len,p)) for p in pages]; a=t+m[i]; d=m[i+1]-m[i]
            for p,l in zip(pages,L): e=a+d*l/sum(L); out.append((a,e,p)); a=e
    return out
SUB=subs()
@functools.lru_cache(8)
def raw(n,h): return Image.open(f'{FR}/{n}/{h}.png').convert('RGB')
@functools.lru_cache(4)
def frame(n,h):
    rg=json.load(open(f'{FR}/{n}.region.json')); b=rg['border']
    if not b or h==rg['base']: return raw(n,h)
    im=raw(n,rg['base']).copy(); p=raw(n,h); w,hh=im.size; x=int(b[0]*w); y=hh-int(b[3]*hh); y=max(0,min(y,hh-p.height)); x=max(0,min(x,w-p.width))
    k=20; mk=np.ones((p.height,p.width),np.float32); r=np.clip((np.arange(k)+1)/k,0,1)
    if y>0: mk[:k]*=r[:,None]
    if y+p.height<hh: mk[-k:]*=r[::-1,None]
    if x>0: mk[:,:k]*=r
    if x+p.width<w: mk[:,-k:]*=r[::-1]
    im.paste(p,(x,y),Image.fromarray((mk*255).astype('uint8'))); return im
@functools.lru_cache(None)
def grad():
    a=np.zeros((H,W),np.float32); a[:330]=np.linspace(.62,0,330)[:,None]; a[1240:]=np.linspace(0,.78,H-1240)[:,None]
    return Image.fromarray((a*255).astype('uint8'))
def label(im,ax,ay,txt,sub,lx,ly,col,q,t):
    """சுட்டிக்காட்டும் அம்பு + பெட்டி"""
    F,f2=font(62),font(34,'SemiBold'); w=max(tw(txt,F),tw(sub,f2) if sub else 0)+64; h=96+(48 if sub else 0)
    s=eb(q/.4); cx=max(w/2+30,min(W-w/2-30,lx*W)); cy=ly*H; al=max(0,min(1,q/.15))
    lay=Image.new('RGBA',im.size,(0,0,0,0)); d=ImageDraw.Draw(lay)
    up=ay<cy; sy=cy-h/2 if up else cy+h/2; sx=max(cx-w/2+40,min(cx+w/2-40,ax)); 
    g=eo((q-.15)/.45)
    if g>0:
        bob=6*math.sin(t*6); dx,dy=ax-sx,ay-sy; L=math.hypot(dx,dy) or 1; ux,uy=dx/L,dy/L; Lg=max(10,(L-14)*g+bob*(g>=1)); ex,ey=sx+ux*Lg,sy+uy*Lg
        for wd,c in ((20,(0,0,0,110)),(11,col)):
            e=8 if wd==20 else 0; bx,by=ex-ux*30,ey-uy*30; d.line((sx,sy,bx,by),fill=c,width=wd)
            a=30+e; px,py=-uy,ux; d.polygon([(ex+ux*e,ey+uy*e),(ex-ux*(44+e)+px*a,ey-uy*(44+e)+py*a),(ex-ux*(44+e)-px*a,ey-uy*(44+e)-py*a)],fill=c)
        if g>=1:
            r=16+26*((t*1.3)%1); d.ellipse((ax-r,ay-r,ax+r,ay+r),outline=col,width=5)
    bw,bh=w*s,h*s; d.rounded_rectangle((cx-bw/2+6,cy-bh/2+8,cx+bw/2+6,cy+bh/2+8),26,fill=(0,0,0,90)); d.rounded_rectangle((cx-bw/2,cy-bh/2,cx+bw/2,cy+bh/2),26,fill=(16,20,28,235),outline=col,width=5)
    if q>.12:
        d.text((cx,cy-(22 if sub else 0)),txt,font=F,fill=col,anchor='mm')
        if sub: d.text((cx,cy+38),sub,font=f2,fill='white',anchor='mm')
    if al<1: lay.putalpha(lay.getchannel('A').point(lambda v:int(v*al)))
    im.paste(lay,(0,0),lay)
def pip(im,n,t,st_,seg):
    k,m,cap=PIP[n]; q=t-(st_+TM[seg]['marks'][m]); 
    if q<0: return
    fr=PF[k]; h=fr[min(len(fr)-1,int(q*FPS))][0]; z=eb(q/.45); S_=int(400*z); 
    if S_<20: return
    p=frame(k,h).resize((S_,S_),Image.LANCZOS); mk=Image.new('L',(S_*2,S_*2),0); ImageDraw.Draw(mk).rounded_rectangle((0,0,S_*2-1,S_*2-1),int(80*z),fill=255); mk=mk.resize((S_,S_),Image.LANCZOS)
    cx,cy=W-60-200,560; d=ImageDraw.Draw(im); a=S_//2; d.rounded_rectangle((cx-a-8,cy-a-8,cx+a+8,cy+a+8+int(74*z)),int(46*z),fill='#101418',outline=G,width=6); im.paste(p,(cx-a,cy-a),mk)
    if z>.7: d.text((cx,cy+a+36),cap,font=font(40,'Bold'),fill=G,anchor='mm')
@functools.lru_cache(None)
def teaser(): im=raw('hero',json.load(open(f'{FR}/hero.json'))[0][0]); return im.crop((0,470,720,850)).resize((620,327),Image.LANCZOS)
def tease(im,t):
    """முதல் 2.3 வினாடி: முடிவில் வரும் கார்"""
    e=eb(.55+t/.4)*(1-eo((t-2.0)/.3)); w,h=int(620*e),int(327*e)
    if w<20: return
    p=teaser().resize((w,h),Image.LANCZOS); mk=Image.new('L',(w,h),0); ImageDraw.Draw(mk).rounded_rectangle((0,0,w-1,h-1),int(36*e),fill=255)
    x,y=W//2-w//2,600-h//2; ImageDraw.Draw(im).rounded_rectangle((x-8,y-8,x+w+8,y+h+8),int(44*e),fill='#101418',outline=Y,width=6); im.paste(p,(x,y),mk)
PF={v[0]:json.load(open(f'{FR}/{v[0]}.json')) for v in PIP.values()}
def render(i):
    x=next(s for s in SH if s['f0']<=i<s['f0']+s['N']); j=i-x['f0']; h,an=x['fr'][j]; t=i/FPS; n=x['n']
    z,cx,cy=cam(x,t,an); src=frame(n,h); w0,h0=src.size; w,hh=w0/z,h0/z; bx=(cx*(w0-w),max(0,min(1,cy))*(h0-hh)); bx=(bx[0],bx[1],bx[0]+w,bx[1]+hh)   # cx,cy இடம் திரையில் அதே இடத்தில் நிற்கும்
    im=src.resize((W,H),Image.LANCZOS,box=bx).filter(ImageFilter.UnsharpMask(1.6,60,2))
    im.paste((8,10,16),(0,0,W,H),grad()); d=ImageDraw.Draw(im)
    st,ti=TITLE[x['s']]; q=t-SEG[x['s']]+.06; e=eo(q/.35)
    # தலைப்பு
    if n=='hero' or i<int(2.3*FPS): d.text((W/2,215+60*(1-e)),'கார் எப்படி',font=font(118),fill='white',anchor='mm',stroke_width=5,stroke_fill='#101418'); d.text((W/2,350+60*(1-e)),'உருவாகுது?',font=font(118),fill=Y,anchor='mm',stroke_width=5,stroke_fill='#101418')
    else:
        f1=font(42,'Bold'); w1=tw(st,f1)+56; x0=60-300*(1-e); d.rounded_rectangle((x0,150,x0+w1,218),34,fill=Y); d.text((x0+w1/2,184),st,font=f1,fill='#161616',anchor='mm')
        d.text((x0,278),ti,font=font(86),fill='white',anchor='lm',stroke_width=3,stroke_fill='#101418')
    st_=SEG[x['s']]
    for a,tx,su,k,o,lx,ly,c,off in LAB.get(n,[]):
        q=t-(st_+TM[x['s']]['marks'][k]+o)
        if n=='final' and t>st_+TM['final']['marks'][2]-1.05: continue
        if isinstance(off,str): off=st_+TM[x['s']]['marks'][int(off)]-(t-q)   # அந்த வாக்கியம் தொடங்கும்போது மறையும்
        if off and q>off: continue
        if q>0: ax,ay=an[a]; X=(ax*w0-bx[0])/w*W; Yp=(ay*h0-bx[1])/hh*H; label(im,X,Yp,tx,su,lx,ly,c,q,t)
    if n in PIP: pip(im,n,t,st_,x['s'])
    if i<int(2.3*FPS) and n!='hero': tease(im,t)
    for a,b,p in SUB:
        if a-.05<=t<b-.05:
            d=ImageDraw.Draw(im)
            F=font(64,'ExtraBold'); tot=sum(map(len,p)); c=0; g=(t-a)/(b-a)*tot
            for r,l in enumerate(p):
                X=W/2-tw(l,F)/2; Yp=SUBY+(r-(len(p)-1)/2)*92
                for wd in l.split():
                    on=c<=g<c+len(wd)+1; d.text((X,Yp),wd,font=F,fill=Y if on else 'white',anchor='lm',stroke_width=7,stroke_fill='#0B0D12'); X+=tw(wd+' ',F); c+=len(wd)+1
    d=ImageDraw.Draw(im); d.rectangle((0,H-10,W*i/TOTAL,H),fill=Y)
    if n=='drive' and t>TOTAL/FPS-2.4: d.text((W/2,1600),'Car model: Khronos "Car Concept" (CC BY 4.0), modified',font=font(30,'SemiBold'),fill='white',anchor='mm',stroke_width=3,stroke_fill='#0B0D12')
    return im   # கடைசியில் இருட்டாகாது: Shorts மீண்டும் தொடங்கும்போது தடங்கல் இருக்காது
def audio(path):
    SR=44100; n=int(TOTAL/FPS*SR); v=np.zeros(n,np.float32)
    for s,t in AUD:
        w=wave.open(f'{VO}/{s}.wav'); a=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(np.float32)/32768; i=int(t*SR); a=a[:n-i]; v[i:i+len(a)]+=a
    # மெல்லிய பின்னணி இசை (இங்கேயே உருவாக்கப்பட்டது)
    mu=np.zeros(n+SR*4,np.float32); bt=60/116; rg=np.random.default_rng(3)
    def add(t,y):
        i=int(t*SR); y=y[:max(0,len(mu)-i)]; mu[i:i+len(y)]+=y
    def note(f,t,d,a,dec=3.): T=np.arange(int(d*SR))/SR; add(t,a*np.sin(2*np.pi*f*T+.8*np.sin(4*np.pi*f*T)*np.exp(-6*T))*np.exp(-dec*T)*np.minimum(1,T*200))
    T=np.arange(int(.22*SR))/SR; kick=.42*np.sin(2*np.pi*(48*T+7*(1-np.exp(-28*T))))*np.exp(-13*T)
    T=np.arange(int(.05*SR))/SR; hat=np.diff(rg.normal(size=len(T)+1))*.035*np.exp(-90*T)
    T=np.arange(int(.14*SR))/SR; clap=np.diff(rg.normal(size=len(T)+1))*.075*np.exp(-28*T)
    ch=[(220,261.6,329.6),(174.6,220,261.6),(261.6,329.6,392),(196,246.9,293.7)]; b=0
    while b*bt<TOTAL/FPS:
        t=b*bt; c=ch[(b//4)%4]; add(t,kick); add(t+bt/2,hat); add(t+bt/4,hat*.5); add(t+3*bt/4,hat*.5)
        if b%2: add(t,clap)
        note(c[0]/2,t,.45,.20,5); note(c[0]/2,t+bt*.75,.25,.13,8)
        for q,m_ in enumerate((0,1,2,1)): note(c[m_]*2,t+q*bt/4,.35,.05,9)
        b+=1
    mu=mu[:n]; fx=np.zeros(n,np.float32); rng=np.random.default_rng(1)
    def thud(t):
        i=int(t*SR); m=int(.28*SR); T=np.arange(m)/SR; q=.45*np.sin(2*np.pi*(95*T-90*T*T))*np.exp(-16*T)+.10*rng.normal(size=m)*np.exp(-60*T)
        if 0<=i<n-m: fx[i:i+m]+=q
    def whoosh(t):
        m=int(.38*SR); i=int((t-.2)*SR); T=np.linspace(0,1,m); y=rng.normal(size=m); y=np.convolve(y,np.ones(14)/14,'same')*np.sin(np.pi*T)**2*.5
        if 0<=i<n-m: fx[i:i+m]+=y
    def pop(t):
        i=int(t*SR); m=int(.12*SR); T=np.arange(m)/SR
        if 0<=i<n-m: fx[i:i+m]+=.13*np.sin(2*np.pi*(620*T+2600*T*T))*np.exp(-28*T)
    for x in SH:
        s0=SEG[x['s']]
        if x['f0'] and x['n']!='drive': whoosh(x['f0']/FPS)
        for l in LAB.get(x['n'],[]): pop(s0+TM[x['s']]['marks'][l[3]]+l[4])
        m=TM[x['s']]['marks']+[0]*6; z=x['f0']/FPS   # +[0]: குறைந்த வாக்கியங்கள் உள்ள காட்சிகளுக்கும் பட்டியல் கணக்கிடப்படும்
        for tt in [z+u for u in FXT.get(x['n'],[])] if FXT else {'axle':[z+1.85,z+2.15],'plank':[z+1.6,z+m[1]+.78,z+m[2]+2.65],'spring':[z+1.6+.12*i for i in range(4)],'steer':[z+.8],'engine':[z+m[1]+.64,z+m[3]-.05],'gear':[z+m[1]+1.15],'brake':[z+m[2]+.75],'tyre':[z+m[2]+2.2],'body':[z+m[1]-.45,z+m[1]+.55,z+m[2]+.75,z+m[2]+1.55,z+m[2]+2.35,z+m[2]+3.15],'final':[z+m[2]-.1]}.get(x['n'],[]): thud(tt)
    env=np.convolve(np.abs(v[::441]),np.ones(30)/30,'same'); duck=1-.55*np.clip(np.interp(np.arange(n)/441,np.arange(len(env)),env)*12,0,1)
    mix=v*.95+mu*.42*duck+fx*.8; mix[-SR//4:]*=np.linspace(1,0,SR//4); mix=np.tanh(mix*.95)
    with wave.open(path,'wb') as f: f.setnchannels(1);f.setsampwidth(2);f.setframerate(SR);f.writeframes((mix*32000).astype('<i2').tobytes())
def part(a):
    k,i0,i1,p=a
    e=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-threads','1','-preset','fast','-crf','25','-maxrate','7M','-bufsize','14M','-pix_fmt','yuv420p',p],stdin=subprocess.PIPE)
    for i in range(i0,i1): e.stdin.write(render(i).tobytes())
    e.stdin.close(); assert e.wait()==0; return p
if __name__=='__main__':
    if '--sheet' in sys.argv:
        z=sys.argv.index('--sheet'); ts=sys.argv[z+2:]; ims=[]
        for a in ts:
            n,q=a.split('@'); x=[s for s in SH if s['n']==n][0]; ims.append(render(x['f0']+int(float(q)*(x['N']-1))).resize((432,768)))
        c=min(6,len(ims)); S=Image.new('RGB',(c*432,(len(ims)+c-1)//c*768)); [S.paste(m,(i%c*432,i//c*768)) for i,m in enumerate(ims)]; S.save(sys.argv[z+1]); sys.exit()
    tmp=OUT+'.parts'; os.makedirs(tmp,exist_ok=True); audio(tmp+'/a.wav'); n=4; c=[TOTAL*i//n for i in range(n+1)]
    with ProcessPoolExecutor(n) as ex: ps=list(ex.map(part,[(i,c[i],c[i+1],f'{tmp}/{i}.mp4') for i in range(n)]))
    open(tmp+'/l.txt','w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in ps))
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',tmp+'/l.txt','-i',tmp+'/a.wav','-c:v','copy','-af','loudnorm=I=-14:TP=-1.5','-ar','48000','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',OUT],check=True); print(TOTAL/FPS,'s')
