"""Frames (every 2nd) + annotations -> 1080x1920 24 fps clip per scene.
 compose.py <work> <scene> [f,f,..]   (with frame list: write stills to test/)"""
import sys,os,json,math,re,subprocess,bisect
import numpy as np, cv2
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
W,id=sys.argv[1:3]; TL=json.load(open(W+'/timeline.json')); k0=[s['id'] for s in TL].index(id); S=TL[k0]; N=S['f1']-S['f0']; N0=S.get('n0',N); WP=S.get('warp') or list(range(N)); A=json.load(open(f'{W}/anno/{id}.json'))
X,Y=1080,1920; FD=f'{W}/fr/{id}'; SRC=float(os.environ.get('SRC',1))
def font(sz,wt=700):
    f=ImageFont.truetype(W+'/NotoTa.ttf',sz,layout_engine=ImageFont.Layout.RAQM); f.set_variation_by_axes([wt,100] if f.get_variation_axes()[0]['maximum']>200 else [100,wt]); return f
F_L,F_C,F_T,F_N,F_H,F_h=font(40,700),font(47,700),font(56,800),font(50,800),font(96,900),font(58,800)
YEL=(255,196,20); COL={'o':(255,120,20),'g':(70,225,110)}
ease=lambda x:(lambda x:x*x*(3-2*x))(min(1,max(0,x)))
def tw(t,f): b=f.getbbox(t); return b[2]-b[0]
# ---- captions: phrases timed by length inside the spoken window
def phrases():
    lim=70 if id=='mix' else 44; ws=S.get('words')
    if ws:                                                  # recorded voice: real word times
        out=[]; cur=[]; part=[]
        for w in ws:
            part.append(w)
            if w['w'][-1] in ',.!?':
                L=lambda q:len(' '.join(x['w'] for x in q))
                if cur and L(cur+part)>lim: out.append(cur); cur=part
                else: cur=cur+part
                part=[]
        if cur+part: out.append(cur+part)
        st=[max(0,q[0]['a']-.06) for q in out]+[out[-1][-1]['b']+.3]
        return [(st[i],st[i+1],' '.join(x['w'] for x in q)) for i,q in enumerate(out)]
    out=[]; cur=''
    for p in re.findall(r'[^,.!?]+[,.!?]*',S['text']):
        p=p.strip()
        if cur and len(cur)+len(p)>lim: out.append(cur); cur=p
        else: cur=(cur+' '+p).strip()
    out.append(cur); w=[len(p)+4 for p in out]; t=S['lead']; r=[]
    for p,q in zip(out,w): d=S['speech']*q/sum(w); r.append((t,t+d,p)); t+=d
    return r
PH=phrases(); RATE=N0/N; cuts=[math.ceil(c*N0-1e-6) for c in A['cuts']]
def wrap(t,f,mw):
    L=[];c=''
    for w in t.split():
        if c and tw(c+' '+w,f)>mw: L.append(c); c=w
        else: c=(c+' '+w).strip()
    return L+[c]
def arrowline(d,pts,col,w,head,dash=None):
    """outlined polyline with arrow head at the end"""
    p=[tuple(q) for q in pts]
    if len(p)<2: return
    a=np.array(p[-1],float); i=len(p)-2
    while i>0 and np.hypot(*(a-np.array(p[i])))<head: i-=1
    v=a-np.array(p[i],float); L=np.hypot(*v)
    if L<2: return
    v/=L; n=np.array([-v[1],v[0]]); base=a-v*head
    body=[q for q in p[:i+1]]+[tuple(base+v*2)]
    for c,ex in(((15,15,18,235),5),(col+(255,),0)):
        d.line(body,fill=c,width=int(w+2*ex)); r=(w+2*ex)/2-.5
        for q in body[:-1]: d.ellipse([q[0]-r,q[1]-r,q[0]+r,q[1]+r],fill=c)
        t=a+v*ex*1.6; b=base-v*ex; h=head*.62+ex*1.3; d.polygon([tuple(t),tuple(b+n*h),tuple(b-n*h)],fill=c)
    if dash is not None:   # moving highlights show the direction
        P=np.array(body,float); s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
        for u in np.arange((dash*160)%80,s[-1],80):
            q=[(np.interp(z,s,P[:,0]),np.interp(z,s,P[:,1])) for z in np.linspace(u,min(u+26,s[-1]),5)]; d.line(q,fill=(255,255,255,230),width=max(3,int(w*.35)))
def anno(x):
    """label/arrow positions at a fractional source frame"""
    i=int(x); f=x-i; a=A['frames'][i]; b=A['frames'][min(i+1,N0-1)]
    if f<1e-3 or any(i<c<=i+1 for c in cuts): return a
    mixl=lambda p,q:[p[0]]+[[u+(v-u)*f for u,v in zip(m,n)] if isinstance(m,list) else m+(n-m)*f for m,n in zip(p[1:],q[1:])]
    return {key:[next((mixl(p,q) for q in b[key] if q[0]==p[0]),p) for p in a[key]] for key in 'la'}
def overlay(i):
    im=Image.new('RGBA',(X,Y),(0,0,0,0)); d=ImageDraw.Draw(im); t=i/24; k=WP[i]/N0; fr=anno(WP[i])
    px=lambda p:(p[0]*X,p[1]*Y)
    for a in fr['a']:
        col,t0,t1=A['arrows'][a[0]]; pts=np.array([px(p) for p in a[1:]])
        q=[pts[0]]                                         # smooth resample
        if len(pts)>2:
            from scipy.interpolate import PchipInterpolator
            s=np.r_[0,np.cumsum(np.maximum(1e-3,np.hypot(*np.diff(pts,axis=0).T)))]; u=np.linspace(0,s[-1],60); pts=np.stack([PchipInterpolator(s,pts[:,j])(u) for j in(0,1)],1)
        else: pts=np.linspace(pts[0],pts[1],40)
        g=ease((k-t0)*N0/24/RATE/.9); m=max(2,int(len(pts)*g)); arrowline(d,pts[:m],COL[col],15,46,t if g>=1 else None)
    for l in fr['l']:
        tx,side,y,t0,t1=A['labels'][l[0]]; e=(k-t0)*N0/24/RATE; o=min(ease(e/.35),ease((t1-k)*N0/24/RATE/.25) if t1<.97 else 1)
        if o<=0: continue
        ax,ay=px(l[1:]); w=tw(tx,F_L)+56; h=78; x=46 if side=='L' else X-46-w; yy=y*Y
        g=ease((e-.15)/.5); sx=x+w*.5 if x<ax<x+w else (x+w if ax>x+w else x); sy=yy+h if ay>yy+h else (yy if ay<yy else yy+h/2)
        if sx in(x,x+w) : sy=yy+h/2
        lay=Image.new('RGBA',(X,Y),(0,0,0,0)) if o<1 else im; D=ImageDraw.Draw(lay)
        if g>0:
            ex,ey=sx+(ax-sx)*g,sy+(ay-sy)*g
            if g>=1:
                r=15+9*(e*1.3%1); al=int(255*(1-(e*1.3%1))); D.ellipse([ax-r-6,ay-r-6,ax+r+6,ay+r+6],outline=YEL+(al,),width=5)
            arrowline(D,[(sx,sy),(ex,ey)],YEL,8,34)
        D.rounded_rectangle([x,yy,x+w,yy+h],18,fill=(16,18,24,238),outline=YEL+(255,),width=4); D.text((x+w/2,yy+h/2+1),tx,font=F_L,fill='white',anchor='mm')
        if o<1: lay.putalpha(lay.getchannel('A').point(lambda v:int(v*o))); im.alpha_composite(lay); d=ImageDraw.Draw(im)
    # header
    e=ease(t/.5); n=len(TL)
    if id=='intro':
        y=250-60*(1-e); a=int(255*e)*(1 if t<S['speech']+1 else 1)
        for tx,f,c,yy in(('டிரம் ஏன் சுத்துது?',F_H if tw('டிரம் ஏன் சுத்துது?',F_H)<X-80 else font(int(96*(X-90)/tw('டிரம் ஏன் சுத்துது?',F_H)),900),(255,255,255),y),('கான்கிரீட் லாரி: வீட்டு உதாரணங்களோட விளக்கம்',font(int(50*(X-110)/tw('கான்கிரீட் லாரி: வீட்டு உதாரணங்களோட விளக்கம்',font(50,800))),800),YEL,y+110)):
            d.text((X/2,yy),tx,font=f,fill=c+(a,),anchor='mm',stroke_width=7,stroke_fill=(12,14,20,a))
    else:
        gx=60; bw=(X-120)/(n-1)
        for j in range(1,n): d.rounded_rectangle([gx+(j-1)*bw+4,92,gx+j*bw-4,102],5,fill=(255,255,255,110)); 
        for j in range(1,k0+1):
            f=k if j==k0 else 1; d.rounded_rectangle([gx+(j-1)*bw+4,92,gx+(j-1)*bw+4+max(10,(bw-8)*f),102],5,fill=YEL+(255,))
        tt=S['title']; f=F_T
        while tw(tt,f)>X-300: f=font(f.size-3,800)
        w=tw(tt,f)+150; x=60-(w+80)*(1-e); d.rounded_rectangle([x,128,x+w,228],50,fill=(16,18,24,235)); d.ellipse([x+8,136,x+92,220],fill=YEL+(255,)); d.text((x+50,178),str(k0),font=F_N,fill=(16,18,24),anchor='mm'); d.text((x+114,179),tt,font=f,fill='white',anchor='lm')
    for a,b,p in PH:
        if a<=t<b+(.25 if p==PH[-1][2] else 0):
            L=wrap(p,F_C,X-190); lh=74; h=lh*len(L)+34; y1=1610; w=max(tw(q,F_C) for q in L)+76
            d.rounded_rectangle([(X-w)/2,y1-h,(X+w)/2,y1],26,fill=(10,12,16,205))
            for j,q in enumerate(L): d.text((X/2,y1-h+17+lh*(j+.5)),q,font=F_C,fill='white',anchor='mm')
    return np.asarray(im)
# ---- frames
HAVE=sorted(int(f[:4]) for f in os.listdir(FD) if re.fullmatch(r'\d{4}\.jpg',f)); HS=set(HAVE)
def lru(d,n,k,f):
    if k not in d:
        if len(d)>=n: d.pop(next(iter(d)))
        d[k]=f()
    return d[k]
cache={}; fc={}; cc={}
src=lambda i:lru(cache,10,i,lambda:cv2.imread(f'{FD}/{i:04d}.jpg'))
seg=lambda i:sum(i>=c for c in cuts)
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
def flow(a,b):
    g=lambda q:cv2.cvtColor(src(q),cv2.COLOR_BGR2GRAY); return lru(fc,14,(a,b),lambda:dis.calc(g(a),g(b),None))
H_,W_=src(HAVE[0]).shape[:2]; gx_,gy_=np.meshgrid(np.arange(W_,dtype=np.float32),np.arange(H_,dtype=np.float32))
def warp(im,f): return cv2.remap(im,gx_+f[...,0],gy_+f[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def clean(i):
    """temporal denoise: blend motion-aligned neighbours where they agree"""
    c=src(i).astype(np.float32); acc=c.copy(); w=np.ones((H_,W_,1),np.float32)
    for js in((i-2,i-1),(i+2,i+1)):
        j=next((j for j in js if j in HS and seg(j)==seg(i)),None)
        if j is None: continue
        q=warp(src(j),flow(i,j)).astype(np.float32); e=cv2.blur(np.abs(q-c).max(2),(5,5)); m=np.exp(-(e/9)**2)[...,None]*.9; acc+=q*m; w+=m
    return acc/w
cl=lambda i:lru(cc,4,i,lambda:clean(i))
def pic(x):
    """picture at a fractional source frame"""
    j=bisect.bisect_right(HAVE,x+1e-6); a=HAVE[max(j-1,0)]; b=HAVE[min(j,len(HAVE)-1)]
    if a==b or x-a<.15: return cl(a)
    if b-x<.15: return cl(b)
    if seg(a)!=seg(b): return cl(a) if seg(x)==seg(a) else cl(b)
    u=(x-a)/(b-a); fab,fba=flow(a,b),flow(b,a); p=warp(cl(a),fba*u); q=warp(cl(b),fab*(1-u))
    bad=np.clip(np.hypot(*(np.moveaxis(fab+warp(fba,fab),2,0)))/3-.3,0,1); bad=cv2.blur(bad,(9,9))[...,None]
    near=cl(a) if u<.5 else cl(b)                           # where motion is unreliable show one real frame, not a double image
    return (p*(1-u)+q*u)*(1-bad)+near*bad
def out(i):
    im=cv2.resize(pic(WP[i]),(X,Y),interpolation=cv2.INTER_CUBIC); im=np.clip(im+.55*(im-cv2.GaussianBlur(im,(0,0),1.6)),0,255)
    o=overlay(i); a=o[...,3:].astype(np.float32)/255; im=im*(1-a)+o[...,2::-1]*a
    f=min(1,(i+1)/5 if k0 else 1,(N-i)/5 if k0<len(TL)-1 else (N-i)/14)   # short dip between chapters
    return (im*f).astype(np.uint8)
if len(sys.argv)>3:
    for i in map(int,sys.argv[3].split(',')): cv2.imwrite(f'{W}/test/c_{id}_{i:04d}.jpg',out(i))
else:
    os.makedirs(W+'/clip',exist_ok=True)
    p=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s {X}x{Y} -r 24 -i - -c:v libx264 -preset medium -crf 20 -threads 1 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -vf scale=out_color_matrix=bt709 {W}/clip/{id}.mp4'.split(),stdin=subprocess.PIPE)
    for i in range(N): p.stdin.write(out(i).tobytes())
    p.stdin.close(); assert p.wait()==0; print('ok',id,N)
