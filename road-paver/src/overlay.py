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
import cut
S=w.SH; sst=lambda n,o=0:S[n][0]+o                        # render time
st=lambda n,o=0:cut.SH[n][0]+o; en=lambda n,o=0:cut.SH[n][1]+o   # finished-video time
def ML(l,off=0.):    # machine-local point -> world
    def f(t):
        x=w.mx(t); z,p=w.pose(x); return np.array([x+l[0],l[1],float(z+p*l[0])+l[2]])
    return f
def FX(p): return lambda t:np.array(p,float)
def plate(t): x=w.mx(t); return np.array([x-2.6,-1.97,float((w.zrigid if w.shot(t)=="bolted" else w.zfloat)(x))+.03])
c=w.SEC_X; _x=np.linspace(c-1.15,c+1.15,200); _th=w.mat_top(_x)-w.h(_x); XK,XN=float(_x[_th.argmax()]),float(_x[_th.argmin()])
TR0,TR1=st("truck"),en("truck")
# (t0,t1, tamil, english, colour, anchor, label centre in 0..1 screen units)
LAB=[
 (.35,2.7,"மேடு பள்ளம்","BUMPY GROUND",AMB,lambda t:np.array([w.mx(t)+.2,-1.6,float(w.h(w.mx(t)+.2))]),(.50,.80)),
 (6.2,7.75,"ஒரே சமம்","PERFECTLY FLAT",GRN,lambda t:np.array([w.mx(t)-3.9,-.9,float(w.mat_top(w.mx(t)-3.9))]),(.34,.79)),
 (st("dosa",.5),st("dosa",2.4),"உடனே தேய்க்கணும்","SPREAD IT FAST",AMB,FX(w.SET+[0,-.1,.85]),(.5,.80)),
 (st("dosa",2.5),en("dosa",-.1),"லேட் ஆனா கட்டி","TOO LATE = HARD",RED,FX(w.SET+[.2,-.15,.85]),(.5,.80)),
 (st("mix",1.3),st("mix",2.65),"ஜல்லி + தார்","STONE + BITUMEN",BLU,FX(w.HEAP+[0,-.5,.38]),(.5,.80)),
 (st("mix",2.75),st("mix",4.6),"150 °C","VERY HOT",AMB,FX(w.HEAP+[.1,-.3,.5]),(.5,.80)),
 (st("mix",4.7),en("mix",-.1),"ஆறினா இறுகிடும்","COLD = STUCK",RED,FX(w.HEAP+[.1,-.3,.5]),(.5,.80)),
 (TR0+.8,TR0+2.6,"தொட்டி","HOPPER",BLU,ML((1.9,-1.25,1.2)),(.36,.80)),
 (TR0+3.7,TR0+5.25,"மெஷின் தள்ளுது","MACHINE PUSHES LORRY",GRN,ML((3.13,-.95,.5)),(.5,.80)),
 (TR0+5.4,TR1-.1,"நின்னா தழும்பு","STOP = MARK",RED,ML((2.75,-1.45,.0)),(.5,.80)),
 (st("conveyor",.5),en("conveyor",-.1),"கன்வேயர்","CONVEYOR",BLU,ML((.3,-.3,.72)),(.5,.80)),
 (st("auger",.4),en("auger",-.05),"ஆகர்","AUGER",BLU,ML((-1.98,-1.1,.55)),(.5,.79)),
 (st("screed",.25),st("screed",1.5),"ஸ்க்ரீட்","SCREED",BLU,ML((-2.6,-1.9,.3)),(.5,.79)),
 (st("screed",2.55),en("screed",-.1),"சூடு + அதிர்வு","HEAT + VIBRATION",AMB,ML((-2.6,-.9,.45)),(.5,.79)),
 (st("bolted",.9),st("bolted",3.0),"இறுக்கி போல்ட்","BOLTED SOLID",RED,ML((-1.7,-1.3,.97)),(.5,.79)),
 (st("bolted",4.0),en("bolted",-.1),"மேடு = மேடு","BUMP COPIES BUMP",RED,lambda t:np.array([w.mx(t)-4.4,-1.9,float(w.mat_top(w.mx(t)-4.4,"rigid",w.mx(sst("bolted"))-2.2))]),(.5,.79)),
 (st("hinge",1.3),st("hinge",2.95),"ஒரே ஒரு கீல்","ONE HINGE, LIKE A DOOR",AMB,ML((.75,-1.47,.66)),(.5,.79)),
 (st("hinge",4.2),en("hinge",-.1),"மிதக்குது!","IT FLOATS",GRN,plate,(.45,.79)),
 (st("slow",.6),st("slow",2.6),"கீல் ஏறுது","HINGE GOES UP",AMB,ML((.75,-1.47,.66)),(.70,.80)),
 (st("slow",3.2),st("slow",5.8),"5 கை நீளம் தாமதம்","LAGS 5 ARM-LENGTHS",GRN,plate,(.45,.79)),
 (st("slow",5.95),en("slow",-.1),"மேடு முடிஞ்சிடுச்சு!","BUMP ALREADY GONE",GRN,plate,(.45,.79)),
 (st("section",1.3),en("section",.05),"தடிமன்","THICK",AMB,FX((XK,-1.92,float((w.h(XK)+w.mat_top(XK))/2))),(.27,.74)),
 (st("section",2.4),en("section",.05),"மெலிசு","THIN",AMB,FX((XN,-1.92,float((w.h(XN)+w.mat_top(XN))/2))),(.74,.74)),
 (st("roller",1.5),st("roller",3.3),"அதிகமா அமுங்கும்","SINKS MORE HERE",RED,FX((XK,-1.92,float((w.h(XK)+w.mat_top(XK))/2))),(.5,.76)),
 (st("roller",3.7),en("roller",-.1),"லேயர் 2","BUMPS SHRINK AGAIN",GRN,FX((c-.2,-1.95,float(w.mat_top(c))+.02)),(.5,.76)),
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
def guides(d,t):
    n=w.shot(t); x=w.mx(t); W3=lambda xs,y,z:np.c_[xs,np.full(len(xs),y),z]
    if n=="hook":
        if .5<t<3.5: xs=np.linspace(x-2.6,x+3.5,90); poly(d,t,W3(xs,-1.75,w.h(xs)+.03),AMB,8,(t-.5)/.9,int(255*ease((3.5-t)/.3)))
        if t>6.6: a=int(255*ease((11.2-t)/.3)); xs=np.linspace(x-3.0,x-8,90); poly(d,t,W3(xs,-2.25,w.h(xs)+.03),AMB,7,(t-6.6)/.8,a); poly(d,t,W3(xs,-1.9,w.mat_top(xs)+.01),GRN,9,(t-7.2)/.8,a)
    if n=="bolted" and t>sst(n,5.3): xs=np.linspace(x-2.9,x-7.5,90); poly(d,t,W3(xs,-1.9,w.mat_top(xs,"rigid",w.mx(sst(n))-2.2)+.01),RED,10,(t-sst(n,5.3))/.8)
    if n=="slow":
        g=int(255*ease((t-sst(n,.4))/.5)); xs=np.linspace(max(w.mx(sst(n)),x-6),x,90); z,p=w.pose(xs); poly(d,t,W3(xs+.75,-1.5,z+p*.75+.66),AMB,8,1,g)
        poly(d,t,W3(xs-2.6,-1.98,w.zfloat(xs)+.01),GRN,9,1,g)
    if n in("section","roller"):
        xs=np.linspace(c-3,c+3,120); a=ease((t-sst("section",1.4))/.5); lim=xs<w.mx(t)-2.65
        if lim.sum()>3: poly(d,t,W3(xs[lim],-1.93,w.h(xs[lim])),AMB,6,1,int(255*a))
        if n=="section" and t>sst(n,4.6): poly(d,t,W3(xs,-1.93,w.mat_top(xs)),GRN,8,(t-sst(n,4.6))/.8)
        if n=="roller" and t<sst(n,4.3): poly(d,t,W3(xs,-1.93,w.mat_top(xs)),WHT,5,1,230,True)
    if n=="auger":
        k=ease(rel(t,n)/.5)
        for s,z in((-1,1),(1,1)):
            q=w.project([ML((-2.2,s*.35,.95))(t),ML((-2.2,s*(.5+1.25*k),.95))(t)],t,OW,OH); 
            if k>.3: arrow(d,q[0,:2],q[1,:2],AMB)
    if n=="truck" and sst(n,5.2)<t<sst(n,7.3):
        k=ease((t-sst(n,5.2))/.6); q=w.project([ML((2.2,-1.9,.1))(t),ML((2.25+1.7*k,-1.9,.1))(t)],t,OW,OH)
        if k>.25: arrow(d,q[0,:2],q[1,:2],GRN,16)
    if n=="hinge" and t<sst(n,5.0):
        p=w.project(ML((.75,-1.5,.66))(t),t,OW,OH)[0]; r=95; a0=-50+28*np.sin(t*5); d.arc((p[0]-r,p[1]-r,p[0]+r,p[1]+r),a0-45,a0+45,fill=AMB+(255,),width=12)
    if n=="hinge" and t>sst(n,5.2):
        for i,lx in enumerate((-2.9,-2.6,-2.3)):
            q=w.project([ML((lx,-2.02,-.05))(t),ML((lx,-2.02,.17+.04*np.sin(t*7+i)))(t)],t,OW,OH); arrow(d,q[0,:2],q[1,:2],GRN,9)
def rel(t,n): return t-S[n][0]
# spoken captions, split into short chunks
from script import LINES
CAP=[]
for l in cut.T["lines"]:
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
    t=f/cut.FPS; r=cut.src(t); im=grade(Image.open(src).convert("RGB")).convert("RGBA"); n=w.shot(r); E0=st("end")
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
    if 7.75<t<8.95:
        k=back((t-7.75)/.3)*ease((8.95-t)/.15); s=int(230*k)
        if s>8:
            q=Image.new("RGBA",(260,260),(0,0,0,0)); e=ImageDraw.Draw(q); e.rounded_rectangle((15,15,245,245),58,fill=(13,20,30,235),outline=AMB+(255,),width=9); e.text((130,126),"?",font=font(LAT,190),fill=AMB+(255,),anchor="mm"); q=q.resize((s,s),Image.BICUBIC).rotate(7*np.sin(t*9),Image.BICUBIC); ov.alpha_composite(q,(int(820-s/2),int(470-s/2)))
    # slow / timelapse tags
    tag="ஸ்லோ மோஷன்" if n=="slow" else "அடுத்த லேயர்" if n=="roller" and r>sst(n,4.3) else None
    if tag: f1=font(TAM,38); l=f1.getlength(tag); d.rounded_rectangle((OW/2-l/2-26,262,OW/2+l/2+26,326),32,fill=(13,20,30,190)); d.text((OW/2,293),tag,font=f1,fill=WHT+(255,),anchor="mm")
    # name reveal
    a,b=st("reveal",.35),en("reveal",-.1)
    if a<t<b:
        k=back((t-a)/.35); o=ease((b-t)/.2); q=card("ரோடு பேவர்","ROAD PAVER",AMB,1.55); q=q.resize((max(2,int(q.width*k)),max(2,int(q.height*k))),Image.BICUBIC); q.putalpha(q.getchannel("A").point(lambda v:int(v*o))); ov.alpha_composite(q,(int(OW/2-q.width/2),int(360-q.height/2)))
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
    left=cut.TOTAL-t
    if left<.4: im=Image.blend(Image.new("RGB",im.size),im,max(0,left/.4))
    return im
def job(f): return draw(f,f"{W}/fr/{cut.MAP[f]:05d}.png").tobytes()
if __name__=="__main__":
    if "--still" in sys.argv:
        for s in sys.argv[sys.argv.index("--still")+1].split(","):
            f=int(float(s)*cut.FPS); draw(f,f"{W}/fr/{cut.MAP[f]:05d}.png").save(f"{W}/ov/{float(s):06.2f}.png")
        sys.exit()
    p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{OW}x{OH}","-r",str(cut.FPS),"-i","-","-i",f"{W}/mix.wav","-c:v","libx264","-preset","fast","-crf","24","-maxrate","7M","-bufsize","14M","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",sys.argv[1]],stdin=subprocess.PIPE)
    with ProcessPoolExecutor(4) as ex:
        for i in range(0,cut.NF,48):
            for b in ex.map(job,range(i,min(cut.NF,i+48))): p.stdin.write(b)
    p.stdin.close(); sys.exit(p.wait())
