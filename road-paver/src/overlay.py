"""Grade + tracked labels + captions + branding, drawn at 1080x1920 over the 3D frames.
usage: WORK=dir python overlay.py out.mp4 [--still t1,t2]"""
import os,sys,subprocess
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import world as w
W=os.environ["WORK"]; OW,OH=1080,1920
LAT=f"{W}/BarlowSemiCondensed-Bold.ttf"; TAM=f"{W}/MuktaMalar-Bold.ttf"
_f={}
def font(p,s):
    if (p,s) not in _f: _f[p,s]=ImageFont.truetype(p,s)
    return _f[p,s]
AMB,GRN,RED,BLU,WHT=(255,190,70),(70,214,150),(255,92,80),(90,190,255),(245,245,240)
S=w.SH; st=lambda n,o=0:S[n][0]+o; en=lambda n,o=0:S[n][1]+o
def ML(l,off=0.):    # machine-local point -> world
    def f(t):
        x=w.mx(t); z,p=w.pose(x); return np.array([x+l[0],l[1],float(z+p*l[0])+l[2]])
    return f
def FX(p): return lambda t:np.array(p,float)
def plate(t): x=w.mx(t); return np.array([x-2.6,-1.97,float((w.zrigid if w.shot(t)=="bolted" else w.zfloat)(x))+.03])
c=w.SEC_X; _x=np.linspace(c-1.15,c+1.15,200); _th=w.mat_top(_x)-w.h(_x); XK,XN=float(_x[_th.argmax()]),float(_x[_th.argmin()])
zf=lambda x:float(w.zfloat(x))
def plank(t): L=S["board"][1]-S["board"][0]; return -1.6+3.2*float(w.ease((t-S["board"][0]-1.6)/(L-2.0)))
def BP(dx,y,z): return lambda t:w.BSET+np.array([plank(t)+dx,y,z])
def G(dx,y,mode="float"): return lambda t:np.array([w.mx(t)+dx,y,float(w.mat_top(w.mx(t)+dx,mode,w.mx(st("bolted"))-2.2))])
def LOR(l): return lambda t:np.array([w.P1-6.5+(t-st("teaser"))*1.75,0,.35])+np.array(l,float)
SQ=w.h(0)
# (t0,t1, tamil, english, colour, anchor, label centre in 0..1 screen units)
def L(n,a,b,ta,e,c,anc,x=.5,y=.80): return (st(n,a),en(n,b) if b<=0 else st(n,b),ta,e,c,anc,(x,y))
LAB=[
 L("hook",.35,2.8,"மேடு பள்ளம்","BUMPY GROUND",AMB,lambda t:np.array([w.mx(t)+.2,-1.6,float(w.h(w.mx(t)+.2))])),
 L("hook",6.3,7.9,"ஒரே சமம்","PERFECTLY FLAT",GRN,G(-3.9,-.9),.34,.79),
 L("dosa",2.0,3.9,"உடனே தேய்க்கணும்","SPREAD IT FAST",AMB,FX(w.SET+[0,-.1,.85])),
 L("dosa",4.0,-.1,"லேட் ஆனா கட்டி","TOO LATE = HARD",RED,FX(w.SET+[.2,-.15,.85])),
 L("mix",2.4,4.1,"ஜல்லி + தார்","STONE + BITUMEN",BLU,FX(w.HEAP+[0,-.5,.38])),
 L("mix",4.3,-.05,"150 °C","VERY HOT",AMB,FX(w.HEAP+[.1,-.3,.5])),
 L("cool",1.5,-.05,"ஆறினா இறுகிடும்","COLD = HARD",RED,FX(w.HEAP+[.1,-.3,.5])),
 L("manual",1.9,3.7,"ரொம்ப ஸ்லோ","TOO SLOW",RED,FX(w.HEAP+[-1.75,-.2,.1]),.42),
 L("manual",3.8,-.05,"பாதியிலயே ஆறிடும்","COLD BEFORE HALF",RED,FX(w.HEAP+[-.2,-.4,.45])),
 L("build",3.3,5.1,"சூடான கலவை","HOT MIX",AMB,ML((2.0,-.4,1.15))),
 L("build",5.3,-.05,"ஹாப்பர்","HOPPER",BLU,ML((2.4,-1.2,1.2))),
 L("empty",1.2,3.0,"காலி!","EMPTY",RED,ML((2.0,-.2,.75))),
 L("empty",3.9,-.05,"நின்னா தழும்பு","STOP = MARK",RED,ML((1.2,-1.6,0))),
 L("truck",.9,-.05,"ஓடும்போதே கொட்டும்","FILLS ON THE MOVE",GRN,ML((2.6,-.6,1.3)),.5),
 L("push",1.0,2.6,"லாரி ஓடல","LORRY: NOT DRIVING",RED,ML((3.75,-1.2,.5)),.56),
 L("push",2.75,4.4,"மெஷின் தள்ளுது","MACHINE PUSHES",GRN,ML((3.0,-.95,.5)),.5),
 L("push",5.0,-.05,"புஷ் ரோலர்","PUSH ROLLER",BLU,ML((3.13,-.95,.5)),.5),
 L("gap",.35,1.6,"கலவை: முன்னாடி","MIX: FRONT",AMB,ML((2.0,-1.1,1.35)),.55),
 L("gap",1.9,-.05,"ரோடு: பின்னாடி","ROAD: BACK",RED,lambda t:np.array([w.mx(t)-3.2,-.3,float(w.h(w.mx(t)-3.2))]),.45),
 L("conveyor",.9,2.5,"இரும்பு பெல்ட்","STEEL BELT",BLU,ML((-.3,-.3,.6))),
 L("conveyor",2.6,5.3,"பின்னாடி இழுக்குது","SLATS DRAG IT BACK",GRN,ML((.5,-.3,.75))),
 L("conveyor",5.5,-.05,"கன்வேயர்","CONVEYOR",BLU,ML((-.8,-.3,.75))),
 L("pile",.9,2.2,"நடுவுல மட்டும்","ONLY IN THE MIDDLE",AMB,ML((-2.05,0,.3))),
 L("pile",2.35,-.05,"காலி","EMPTY",RED,lambda t:np.array([w.mx(t)-2.3,1.1,float(w.h(w.mx(t)-2.3))]),.20,.72),
 L("pile",2.5,-.05,"காலி","EMPTY",RED,lambda t:np.array([w.mx(t)-2.3,-1.1,float(w.h(w.mx(t)-2.3))]),.74,.80),
 L("auger",3.9,5.4,"முழு அகலம்","FULL WIDTH",GRN,lambda t:np.array([w.mx(t)-2.6,-.6,float(w.h(w.mx(t)-2.6))+.33])),
 L("auger",5.55,-.05,"ஆகர்","AUGER",BLU,ML((-1.98,-1.1,.55))),
 L("loose",.9,2.1,"லூசா இருக்கு","LOOSE",RED,lambda t:np.array([w.mx(t)-2.9,-.9,float(w.h(w.mx(t)-2.9))+.36])),
 L("loose",2.2,-.05,"கரடு முரடு","ROUGH",RED,lambda t:np.array([w.mx(t)-3.3,-.3,float(w.h(w.mx(t)-3.3))+.36])),
 L("screed",.95,2.2,"கனமான தகடு","HEAVY PLATE",BLU,ML((-2.6,-1.9,.3))),
 L("screed",3.0,4.5,"அதிர்வு + அழுத்தம்","VIBRATE + PRESS",AMB,ML((-2.6,-.9,.45))),
 L("screed",4.65,-.05,"அழுத்தி சமம்","PRESSED FLAT",GRN,G(-3.6,-.9)),
 L("cold",.9,-.05,"குளிர் = கிழியும்","COLD = TEARS",RED,G(-3.9,-.6)),
 L("hot",.6,2.4,"ஹீட்டர்","HEATER",AMB,ML((-2.6,-.9,.45))),
 L("hot",2.6,3.9,"சூடு = வழவழப்பு","HOT = SMOOTH",GRN,G(-3.3,-.9)),
 L("hot",4.0,-.02,"ஸ்க்ரீட்","SCREED",BLU,ML((-2.6,-1.9,.3))),
 L("bolted",.6,2.7,"இறுக்கி போல்ட்","BOLTED SOLID",RED,ML((-1.7,-1.3,.97)),.5,.79),
 L("bolted",4.1,-.05,"மேடு = மேடு","BUMP COPIES BUMP",RED,G(-4.4,-1.9,"rigid"),.5,.79),
 L("board",2.2,3.9,"மட்டப்பலகை","STRAIGHT EDGE",BLU,BP(0,-.5,.28)),
 L("board",4.2,5.9,"மேடு போயிடும்","HUMP GOES",GRN,BP(.15,-.1,.25)),
 L("board",6.05,-.05,"பள்ளம் நிரம்பும்","DIP FILLS",GRN,BP(-.6,-.1,.16)),
 L("hinge",1.5,3.0,"நீளமான கை","LONG ARM",BLU,ML((-.9,-1.41,1.07)),.5,.79),
 L("hinge",4.0,7.0,"ஒரே ஒரு கீல்","ONE HINGE, LIKE A DOOR",AMB,ML((.75,-1.47,.66)),.5,.79),
 L("hinge",7.2,-.05,"டோ ஆர்ம்","TOW ARM",BLU,ML((-.5,-1.41,.93)),.5,.79),
 L("float",.6,2.5,"முன் பக்கம் மேல","FRONT EDGE UP",AMB,lambda t:np.array([w.mx(t)-2.30,-1.93,zf(w.mx(t))+.09]),.5,.79),
 L("float",2.8,5.5,"கலவை அடியில போகுது","MIX SLIDES UNDER",AMB,lambda t:np.array([w.mx(t)-2.45,-1.93,zf(w.mx(t))-.06]),.5,.79),
 L("float",5.8,-.05,"மிதக்குது!","IT FLOATS",GRN,plate,.45,.79),
 L("slow",2.8,5.0,"கீல் ஏறுது","HINGE GOES UP",AMB,ML((.75,-1.47,.66)),.66),
 L("slow",5.1,6.7,"தகடு அசையல","PLATE: ALMOST STILL",GRN,plate,.45,.79),
 L("slow",6.9,10.4,"5 கை நீளம் தாமதம்","LAGS 5 ARM-LENGTHS",GRN,plate,.45,.79),
 L("slow",10.55,-.05,"மேடு முடிஞ்சிடுச்சு!","BUMP ALREADY GONE",GRN,plate,.45,.79),
 L("section",1.5,-.02,"தடிமன்","THICK",AMB,FX((XK,-1.92,float((w.h(XK)+w.mat_top(XK))/2))),.27,.74),
 L("section",2.9,-.02,"மெலிசு","THIN",AMB,FX((XN,-1.92,float((w.h(XN)+w.mat_top(XN))/2))),.74,.74),
 L("roller",1.7,3.3,"அதிகமா அமுங்கும்","SINKS MORE HERE",RED,FX((XK,-1.92,float((w.h(XK)+w.mat_top(XK))/2))),.5,.76),
 L("roller",3.45,-.05,"மறுபடி பள்ளம்","A SMALL DIP AGAIN",RED,FX((XK,-1.5,float(w.mat_top(XK))-.06)),.5,.76),
 L("layers",.2,1.9,"லேயர் 1","LAYER 1",AMB,FX((c-.2,-1.92,float((w.h(c)+w.mat_top(c))/2))),.5,.76),
 L("layers",2.6,-.05,"லேயர் 2","BUMPS SHRINK AGAIN",GRN,FX((c-.2,-1.95,float(w.mat_top(_x).mean())+.05)),.5,.76),
 L("reveal",.9,2.1,"மேடு பள்ளம்","BUMPY",AMB,lambda t:np.array([w.mx(t)-3.6,-2.15,float(w.h(w.mx(t)-3.6))]),.62,.79),
 L("reveal",2.2,-.05,"நேர் கோடு","STRAIGHT",GRN,G(-4.2,-1.9),.32,.72),
 L("teaser",1.7,3.3,"டிரம் சுத்திக்கிட்டே இருக்கு","DRUM NEVER STOPS",AMB,LOR((2.0,-1.0,1.7))),
]
def ease(a): a=float(np.clip(a,0,1)); return a*a*(3-2*a)
def back(a): a=float(np.clip(a,0,1)); k=1.7; return 1+(k+1)*(a-1)**3+k*(a-1)**2
def card(ta,en_,colr,sc=1.):
    f1,f2=font(TAM,int(58*sc)),font(LAT,int(31*sc)); a=f1.getlength(ta); b=f2.getlength(en_)+len(en_)*1.5*sc; cw=int(max(a,b)+92*sc); ch=int(136*sc)
    im=Image.new("RGBA",(cw+40,ch+40),(0,0,0,0)); sh=Image.new("RGBA",im.size,(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle((20,26,20+cw,26+ch),28*sc,fill=(0,0,0,150)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)))
    d=ImageDraw.Draw(im); d.rounded_rectangle((20,20,20+cw,20+ch),28*sc,fill=(13,20,30,232)); d.rounded_rectangle((20+18*sc,20+26*sc,20+27*sc,20+ch-26*sc),5*sc,fill=colr+(255,))
    d.text((20+50*sc,20+50*sc),ta,font=f1,fill=WHT+(255,),anchor="lm"); x=20+50*sc
    for q in en_: d.text((x,20+104*sc),q,font=f2,fill=colr+(255,),anchor="lm"); x+=f2.getlength(q)+1.5*sc
    return im
CARD={}
def line(d,P,colr,wd,a=255):
    P=[tuple(p) for p in P]; d.line(P,fill=(0,0,0,int(a*.45)),width=wd+6,joint="curve"); d.line(P,fill=colr+(a,),width=wd,joint="curve")
def poly(d,t,P3,colr,wd,grow=1.,a=255,dash=False):
    q=w.project(P3,t,OW,OH); q=q[q[:,2]>.3]; n=max(2,int(len(q)*ease(grow))); q=q[:n,:2]
    if len(q)<2: return
    if dash:
        for i in range(0,len(q)-4,8): line(d,q[i:i+5],colr,wd,a)
    else: line(d,q,colr,wd,a)
def arrow(d,a,b,colr,wd=14):
    a,b=np.array(a,float),np.array(b,float); v=(b-a)/np.linalg.norm(b-a); n=np.array([-v[1],v[0]]); line(d,[a,b-v*26],colr,wd); d.polygon([tuple(b),tuple(b-v*44+n*26),tuple(b-v*44-n*26)],fill=colr+(255,))
def zone(d,t,x0,x1,y0,y1,a=1.):
    """red hatched 'nothing here' patch on the ground"""
    X=np.linspace(x0,x1,8); P=np.r_[[(x,y0,float(w.h(x))+.02) for x in X],[(x,y1,float(w.h(x))+.02) for x in X[::-1]]]; q=w.project(P,t,OW,OH)
    if (q[:,2]<.3).any(): return
    im=Image.new("RGBA",(OW,OH),(0,0,0,0)); e=ImageDraw.Draw(im); m=Image.new("L",(OW,OH),0); ImageDraw.Draw(m).polygon([tuple(p) for p in q[:,:2]],fill=255)
    e.rectangle((0,0,OW,OH),fill=(226,40,50,int(70*a)))
    for k in range(-OH,OW,64): e.line((k,OH,k+OH,0),fill=(240,60,66,int(170*a)),width=20)
    b=Image.new("RGBA",(OW,OH),(0,0,0,0)); b.paste(im,(0,0),m); d._image.alpha_composite(b); d.line([tuple(p) for p in q[:,:2]]+[tuple(q[0,:2])],fill=(240,60,66,int(230*a)),width=6)
def guides(d,t):
    n=w.shot(t); x=w.mx(t); r=t-S[n][0]; W3=lambda xs,y,z:np.c_[xs,np.full(len(xs),y),z]
    if n=="hook":
        if .4<r<3.1: xs=np.linspace(x-2.6,x+3.5,90); poly(d,t,W3(xs,-1.75,w.h(xs)+.03),AMB,8,(r-.4)/.9,int(255*ease((3.1-r)/.3)))
        if r>5.5: a=int(255*ease((S[n][1]-t)/.3)); xs=np.linspace(x-3.0,x-8,90); poly(d,t,W3(xs,-2.25,w.h(xs)+.03),AMB,7,(r-5.5)/.8,a); poly(d,t,W3(xs,-1.9,w.mat_top(xs)+.01),GRN,9,(r-6.1)/.8,a)
    if n=="push" and 2.75<r<4.4:
        k=ease((r-2.75)/.6); q=w.project([ML((2.2,-1.9,.1))(t),ML((2.25+1.7*k,-1.9,.1))(t)],t,OW,OH)
        if k>.25: arrow(d,q[0,:2],q[1,:2],GRN,16)
    if n=="gap" and r>1.8: zone(d,t,x-5.2,x-1.9,-1.8,1.8,ease((r-1.8)/.4)*ease((S[n][1]+.1-t)/.3))
    if n=="pile" and r>2.25: a=ease((r-2.25)/.3)*ease((S[n][1]-t)/.2); zone(d,t,x-2.9,x-1.7,.62,1.8,a); zone(d,t,x-2.9,x-1.7,-1.8,-.62,a)
    if n=="conveyor" and 2.6<r<5.3:
        k=ease((r-2.6)/.6); q=w.project([ML((1.3,0,.95))(t),ML((1.25-2.3*k,0,.95))(t)],t,OW,OH)
        if k>.25: arrow(d,q[0,:2],q[1,:2],GRN,15)
    if n=="auger" and r>1.6:
        k=ease((r-1.6)/.6)
        for s in(-1,1):
            q=w.project([ML((-2.2,s*.35,.95))(t),ML((-2.2,s*(.5+1.25*k),.95))(t)],t,OW,OH)
            if k>.3: arrow(d,q[0,:2],q[1,:2],AMB)
    if n=="bolted" and r>3.3: xs=np.linspace(x-2.9,x-7.5,90); poly(d,t,W3(xs,-1.9,w.mat_top(xs,"rigid",w.mx(st(n))-2.2)+.01),RED,10,(r-3.3)/.8)
    if n=="hinge" and 3.9<r<7.1:
        p=w.project(ML((.75,-1.5,.66))(t),t,OW,OH)[0]; R=95; a0=-50+28*np.sin(t*5); d.arc((p[0]-R,p[1]-R,p[0]+R,p[1]+R),a0-45,a0+45,fill=AMB+(255,),width=12)
    if n=="float":
        z0=zf(x)
        if 2.8<r<5.5:
            k=ease((r-2.8)/.6); q=w.project([(x-1.75,-1.98,z0+.02),(x-1.8-1.15*k,-1.98,z0-.10)],t,OW,OH)
            if k>.25: arrow(d,q[0,:2],q[1,:2],AMB,15)
        if r>5.7:
            for i,lx in enumerate((-2.9,-2.6,-2.3)):
                q=w.project([(x+lx,-2.02,z0-.28),(x+lx,-2.02,z0-.04+.04*np.sin(t*7+i))],t,OW,OH); arrow(d,q[0,:2],q[1,:2],GRN,11)
    if n=="slow":
        g=int(255*ease((r-.4)/.5)); xs=np.linspace(max(w.mx(st(n)),x-6),x,90); z,p=w.pose(xs); poly(d,t,W3(xs+.75,-1.5,z+p*.75+.66),AMB,8,1,g)
        poly(d,t,W3(xs-2.6,-1.98,w.zfloat(xs)+.01),GRN,9,1,g)
    if n in("section","roller"):
        xs=np.linspace(c-3,c+3,120); a=ease((t-st("section",1.2))/.5); lim=xs<(w.mx(t)-2.65 if n=="section" else 1e9)
        if lim.sum()>3: poly(d,t,W3(xs[lim],-1.93,w.h(xs[lim])),AMB,6,1,int(255*a))
        if n=="section" and r>4.0: poly(d,t,W3(xs,-1.93,w.mat_top(xs)),GRN,8,(r-4.0)/.8)
        if n=="roller": poly(d,t,W3(xs,-1.93,w.mat_top(xs)),WHT,5,1,230,True)
    if n=="reveal" and .8<r: xs=np.linspace(x-3.0,x-7,90); a=int(255*ease((S[n][1]-t)/.3)); poly(d,t,W3(xs,-2.25,w.h(xs)+.03),AMB,7,(r-.8)/.7,a); poly(d,t,W3(xs,-1.9,w.mat_top(xs)+.01),GRN,9,(r-2.1)/.7,a)
def rel(t,n): return t-S[n][0]
# spoken captions, split into short chunks
from script import LINES
CAP=[]
for l in w.T["lines"]:
    wd=LINES[l["i"]][1].split(); ch=[]; cur=""
    for q in wd:
        if cur and len(cur)+len(q)>17: ch.append(cur); cur=q
        else: cur=(cur+" "+q).strip()
        if q[-1] in ".!?," and len(cur)>7: ch.append(cur); cur=""
    if cur: ch.append(cur)
    tot=sum(len(x)+3 for x in ch); t=l["start"]
    for x in ch: e=t+(l["end"]-l["start"])*(len(x)+3)/tot; CAP.append((t,e,x.strip(" ,."))); t=e
yy,xx=np.mgrid[0:OH,0:OW]; VIG=(1-.20*np.clip((((xx/OW-.5)/.75)**2+((yy/OH-.5)/.72)**2),0,1)**1.5).astype(np.float32)[...,None]
_g=np.arange(256)/255.; _s=_g+.06*np.sin((_g-.5)*2*np.pi)*.9*(1 if True else 0); LUT=np.clip(_s,0,1).astype(np.float32)
def grade(im):
    im=im.resize((OW,OH),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6,70,2)); a=LUT[np.asarray(im)]; l=a.mean(-1,keepdims=True); a=l+(a-l)*1.0; a*=np.array([1.015,1.,.965],np.float32); return Image.fromarray((np.clip(a*VIG,0,1)*255).astype(np.uint8))
def logo(s,a=255):
    """Dream Nest Frames mark: a picture frame holding a nest + star"""
    k=4; n=s*k; im=Image.new("RGBA",(n,n),(0,0,0,0)); d=ImageDraw.Draw(im); q=lambda *v:tuple(x*n for x in v)
    d.rounded_rectangle(q(.06,.06,.94,.94),.20*n,outline=AMB+(a,),width=int(.075*n))
    for i,r in enumerate((.27,.20,.13)): d.arc(q(.5-r,.50-r*.75,.5+r,.50+r*.95),8,172,fill=WHT+(a,),width=int(.055*n))
    P=[]
    for i in range(10): r=.125 if i%2==0 else .052; P.append(((.5+r*np.sin(i*np.pi/5))*n,(.36-r*np.cos(i*np.pi/5))*n))
    d.polygon(P,fill=AMB+(a,)); return im.resize((s,s),Image.LANCZOS)
LG=logo(54,215); LGB=logo(210)
def draw(f,src):
    t=f/w.FPS; r=t; im=grade(Image.open(src).convert("RGB")).convert("RGBA"); n=w.shot(r); E0=st("end")
    ov=Image.new("RGBA",(OW,OH),(0,0,0,0)); d=ImageDraw.Draw(ov); guides(d,r)
    for i,(a,b,ta,e_,colr,anc,pos) in enumerate(LAB):
        if not a<=t<=b: continue
        k=back((t-a)/.28); o=ease((b-t)/.18); p=w.project(anc(r),r,OW,OH)[0]; 
        if i not in CARD: CARD[i]=card(ta,e_,colr)
        cd=CARD[i]; cx=np.clip(pos[0]*OW,cd.width/2+20,OW-cd.width/2-20); cy=pos[1]*OH-60
        if p[2]>0 and -40<p[0]<OW+40 and 0<p[1]<OH:
            tp=np.array([cx,cy-cd.height/2+22]); g=ease((t-a)/.25); q=tp+(p[:2]-tp)*g; line(d,[tp,q],colr,5,int(255*o)); d.ellipse((q[0]-13,q[1]-13,q[0]+13,q[1]+13),fill=colr+(int(255*o),),outline=(255,255,255,int(255*o)),width=4)
        z=cd.resize((max(2,int(cd.width*k)),max(2,int(cd.height*k))),Image.BICUBIC)
        if o<1: z.putalpha(z.getchannel("A").point(lambda v:int(v*o)))
        ov.alpha_composite(z,(int(max(0,cx-z.width/2)),int(cy-z.height/2)))
    # big question at the end of the hook
    if 7.95<t<9.1:
        k=back((t-7.95)/.3)*ease((9.1-t)/.15); s=int(230*k)
        if s>8:
            q=Image.new("RGBA",(260,260),(0,0,0,0)); e=ImageDraw.Draw(q); e.rounded_rectangle((15,15,245,245),58,fill=(13,20,30,235),outline=AMB+(255,),width=9); e.text((130,126),"?",font=font(LAT,190),fill=AMB+(255,),anchor="mm"); q=q.resize((s,s),Image.BICUBIC).rotate(7*np.sin(t*9),Image.BICUBIC); ov.alpha_composite(q,(int(820-s/2),int(470-s/2)))
    # slow / timelapse tags
    tag={"slow":"ஸ்லோ மோஷன்","lapse":"டைம் லாப்ஸ்"}.get(n) or ("டைம் லாப்ஸ்" if n=="layers" and t>st(n,.9) else None)
    if tag: f1=font(TAM,38); l=f1.getlength(tag); d.rounded_rectangle((OW/2-l/2-26,262,OW/2+l/2+26,326),32,fill=(13,20,30,190)); d.text((OW/2,293),tag,font=f1,fill=WHT+(255,),anchor="mm")
    # name reveal
    a,b=st("reveal",3.25),en("reveal",.9)
    if a<t<b:
        k=back((t-a)/.35); o=ease((b-t)/.2); q=card("ரோடு பேவர்","ROAD PAVER",AMB,1.55); q=q.resize((max(2,int(q.width*k)),max(2,int(q.height*k))),Image.BICUBIC); q.putalpha(q.getchannel("A").point(lambda v:int(v*o))); ov.alpha_composite(q,(int(OW/2-q.width/2),int(360-q.height/2)))
    if st("teaser",3.4)<t<en("teaser",-.02):
        k=back((t-st("teaser",3.4))/.3)*ease((en("teaser")-t)/.15); s=int(250*k)
        if s>8:
            q=Image.new("RGBA",(260,260),(0,0,0,0)); e=ImageDraw.Draw(q); e.rounded_rectangle((15,15,245,245),58,fill=(13,20,30,235),outline=AMB+(255,),width=9); e.text((130,126),"?",font=font(LAT,190),fill=AMB+(255,),anchor="mm"); q=q.resize((s,s),Image.BICUBIC).rotate(7*np.sin(t*9),Image.BICUBIC); ov.alpha_composite(q,(int(800-s/2),int(480-s/2)))
    # captions
    for a,b,x in CAP:
        if a<=t<b:
            fs=76; f1=font(TAM,fs); 
            while f1.getlength(x)>OW-150: fs-=3; f1=font(TAM,fs)
            fs=int(fs*(.86+.14*back((t-a)/.14))); f1=font(TAM,fs)
            y=1650+10*(1-ease((t-a)/.12)); d.text((OW/2,y),x,font=f1,fill=(255,255,255,255),anchor="mm",stroke_width=8,stroke_fill=(8,12,18,235))
    # branding
    if t<E0: ov.alpha_composite(LG,(44,196)); d.text((110,223),"Dream Nest Frames",font=font(LAT,34),fill=(255,255,255,205),anchor="lm",stroke_width=2,stroke_fill=(10,16,24,150))
    else:
        k=ease((t-E0)/.5); sh=Image.new("RGBA",(OW,OH),(8,12,20,int(120*k))); im.alpha_composite(sh); z=back((t-E0-.15)/.45)
        if z>.05: q=LGB.resize((int(210*z),)*2,Image.BICUBIC); ov.alpha_composite(q,(int(OW/2-q.width/2),int(520-q.height/2)))
        o=int(255*ease((t-E0-.45)/.4)); d.text((OW/2,700),"Dream Nest Frames",font=font(LAT,104),fill=(255,255,255,o),anchor="mm"); d.text((OW/2,790),"எப்படி வேலை செய்யுது? தெரிஞ்சுக்கலாம்!",font=font(TAM,44),fill=AMB+(o,),anchor="mm")
        tb=E0+1.1; clicked=t>E0+2.6
        if t>tb:
            k=back((t-tb)/.35)*(1-.09*np.exp(-((t-E0-2.55)/.08)**2)); tx="SUBSCRIBED" if clicked else "SUBSCRIBE"; q=Image.new("RGBA",(560,150),(0,0,0,0)); e=ImageDraw.Draw(q); e.rounded_rectangle((6,6,554,144),69,fill=(70,76,88,255) if clicked else (226,30,38,255)); e.text((280,73),tx,font=font(LAT,74),fill=(255,255,255,255),anchor="mm"); q=q.resize((int(560*k)+2,int(150*k)+2),Image.BICUBIC); ov.alpha_composite(q,(int(OW/2-q.width/2),int(950-q.height/2)))
    im.alpha_composite(ov); im=im.convert("RGB")
    if t<.12: pass
    left=w.TOTAL-t
    if left<.4: im=Image.blend(Image.new("RGB",im.size),im,max(0,left/.4))
    return im
def job(f): return draw(f,f"{W}/fr/{f:05d}.png").tobytes()
if __name__=="__main__":
    if "--still" in sys.argv:
        for s in sys.argv[sys.argv.index("--still")+1].split(","):
            D=os.environ.get("SRC","fr"); f=int(float(s)*w.FPS); f=f if D=="fr" else f//8*8      # pv = every 8th frame, small
            draw(f,f"{W}/{D}/{f:05d}.png").save(f"{W}/ov/{float(s):06.2f}.png")
        sys.exit()
    p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{OW}x{OH}","-r",str(w.FPS),"-i","-","-i",f"{W}/mix.wav","-c:v","libx264","-preset","fast","-crf","24","-maxrate","7M","-bufsize","14M","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",sys.argv[1]],stdin=subprocess.PIPE)
    with ProcessPoolExecutor(4) as ex:
        for i in range(0,w.NF,48):
            for b in ex.map(job,range(i,min(w.NF,i+48))): p.stdin.write(b)
    p.stdin.close(); sys.exit(p.wait())
