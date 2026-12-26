"""plates -> 1080x1920 thumbnail.  thumb_compose.py <plates dir> <font.ttf> <out.jpg> [logo.png]"""
import sys,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageEnhance
D,FT,OUT=sys.argv[1:4]; LOGO=sys.argv[4] if len(sys.argv)>4 else None; X,Y=1080,1920
def font(s,w=900):
    f=ImageFont.truetype(FT,s,layout_engine=ImageFont.Layout.RAQM); f.set_variation_by_axes([w,100] if f.get_variation_axes()[0]['maximum']>200 else [100,w]); return f
P=[Image.open(f'{D}/plate_{k}.jpg').convert('RGB').resize((X,Y),Image.LANCZOS) for k in('shut','open')]
P=[ImageEnhance.Contrast(ImageEnhance.Color(p).enhance(1.25)).enhance(1.08) for p in P]
cx,cy,R,Z=722,1064,276,1.22
# backdrop: dark top for the headline, dark edges, light pooled on the drum
yy,xx=np.mgrid[0:Y,0:X]; a=np.asarray(P[0]).astype(float); top=np.clip(1-(yy-560)/330,0,1); g=top**1.2*.86; bot=np.clip((yy-1330)/260,0,1)*.62; v=np.clip(np.hypot((xx-560)/900,(yy-cy)/900)-.45,0,1)*.6
navy=np.array([8,16,38.]); k=1-(1-g)*(1-bot)*(1-v); a=a*(1-k[...,None])+navy*k[...,None]
im=Image.fromarray(a.astype(np.uint8)).convert('RGBA')
S=2; big=lambda:Image.new('RGBA',(X*S,Y*S),(0,0,0,0)); down=lambda i:i.resize((X,Y),Image.LANCZOS)
# magnifier: glow, handle, magnified inside view, rim
gl=Image.new('RGBA',(X,Y),(0,0,0,0)); ImageDraw.Draw(gl).ellipse([cx-R-50,cy-R-50,cx+R+50,cy+R+50],fill=(255,176,20,255)); im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(48)))
h=big(); d=ImageDraw.Draw(h); u=np.array([-.68,.733]); c=np.array([cx,cy]); 
for r0,r1,w,col in((R+4,R+78,46,(150,155,165)),(R+66,R+300,96,(14,16,22)),(R+74,R+292,76,(236,72,16)),(R+84,R+282,26,(255,140,70))):
    o=np.array([-9,-8]) if w==26 else 0; p,q=(c+u*r0+o)*S,(c+u*r1+o)*S; d.line([tuple(p),tuple(q)],fill=col+(255,),width=w*S)
    if w>50 or w==26:
        for e in(p,q): d.ellipse([e[0]-w*S/2,e[1]-w*S/2,e[0]+w*S/2,e[1]+w*S/2],fill=col+(255,))
h=down(h); sh=Image.new('RGBA',(X,Y),(0,0,0,0)); sh.putalpha(h.getchannel('A').filter(ImageFilter.GaussianBlur(16)).point(lambda q:int(q*.7))); im.alpha_composite(sh,(14,18)); im.alpha_composite(h)
sx,sy=668,1050; r=R/Z; ins=ImageEnhance.Brightness(P[1].resize((X,Y)).crop((int(sx-r),int(sy-r),int(sx+r),int(sy+r))).resize((2*R,2*R),Image.LANCZOS)).enhance(1.06).filter(ImageFilter.UnsharpMask(2,70,2)); m=Image.new('L',(4*R,4*R),0); ImageDraw.Draw(m).ellipse([0,0,4*R,4*R],fill=255); im.paste(ins,(cx-R,cy-R),m.resize((2*R,2*R),Image.LANCZOS))
rim=big(); d=ImageDraw.Draw(rim)
for e,w,col in((22,30,(14,16,22)),(17,20,(255,196,20)),(12,6,(255,240,170))): d.ellipse([(cx-R-e)*S,(cy-R-e)*S,(cx+R+e)*S,(cy+R+e)*S],outline=col+(255,),width=w*S)
im.alpha_composite(down(rim))
# text
def text(xy,t,size,fill,anchor='lm',st=16,maxw=None,ang=0):
    f=font(size)
    while maxw and f.getlength(t)>maxw: size-=2; f=font(size)
    l=Image.new('RGBA',(X,Y),(0,0,0,0)); ImageDraw.Draw(l).text(xy,t,font=f,fill=(0,0,0,255),anchor=anchor,stroke_width=st+4,stroke_fill=(0,0,0,255)); im.alpha_composite(l.filter(ImageFilter.GaussianBlur(14)),(6,10))
    ImageDraw.Draw(im).text(xy,t,font=f,fill=fill,anchor=anchor,stroke_width=st,stroke_fill=(10,12,20)); return size
d=ImageDraw.Draw(im); f=font(50,800); w=f.getlength('கான்கிரீட் லாரி'); d.rounded_rectangle([56,236,56+w+64,326],20,fill=(236,72,16)); d.text((88+w/2,282),'கான்கிரீட் லாரி',font=f,fill='white',anchor='mm')
text((50,432),'உள்ளே',215,(255,255,255),maxw=640); text((50,628),'என்ன இருக்கு?',190,(255,206,20),maxw=X-110)
text((X-50,1560),'ஏன் சுத்திக்கிட்டே',84,(255,255,255),anchor='rm',st=11,maxw=620); text((X-50,1664),'இருக்கு?',100,(255,206,20),anchor='rm',st=11)
# red arrow from the headline into the lens
t=np.linspace(0,1,400)[:,None]; p=((1-t)**2*np.array([150,745])+2*t*(1-t)*np.array([170,960])+t*t*np.array([432,1010])); ar=big(); d=ImageDraw.Draw(ar)
v=p[-1]-p[-60]; v/=np.hypot(*v); n=np.array([-v[1],v[0]]); tip=p[-1]+v*26
for e,col in((9,(255,255,255)),(0,(232,24,24))):
    w=34+2*e; b=[tuple(q*S) for q in p[:-40]]; [d.ellipse([q[0]-w,q[1]-w,q[0]+w,q[1]+w],fill=col+(255,)) for q in b]; base=tip-v*(84+e); z=tip+v*e*1.8; d.polygon([tuple(z*S),tuple((base+n*(54+e*1.7))*S),tuple((base-n*(54+e*1.7))*S)],fill=col+(255,))
im.alpha_composite(down(ar))
if LOGO:                                                      # top right corner
    lg=Image.open(LOGO).convert('RGBA'); lg=lg.crop(lg.getbbox()); lg.thumbnail((310,310),Image.LANCZOS); im.alpha_composite(lg,(X-32-lg.width,32))
im.convert('RGB').save(OUT,quality=94); print(OUT,im.size)
