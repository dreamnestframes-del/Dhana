"""thumb_text.py <render.png> <out.jpg> <x> <y>: grade, title and marker (x, y on a 1920x1080 grid) for the thumbnail"""
import os,sys,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
im=cv2.resize(cv2.imread(sys.argv[1]),(1920,1080),interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
br=np.maximum(im-150,0); im+=.55*cv2.GaussianBlur(br,(0,0),14)+.5*cv2.GaussianBlur(br,(0,0),50)
f=np.clip(im/255,0,1); f=f+(f*f*(3-2*f)-f)*.45; g=f.mean(2,keepdims=True); f=np.clip(g+(f-g)*1.3,0,1)
y,x=np.mgrid[0:1080,0:1920]; f*=(1-.45*np.clip(((x/1920-.52)**2+(y/1080-.5)**2)*2.4,0,1))[...,None]; f*=(1-.25*np.clip(1-x/760,0,1)**.8)[...,None]
I=Image.fromarray((f*255).astype(np.uint8)[...,::-1]).convert('RGBA')
def T(t,size,xy,col,rot=0,stroke=14):
    F=ImageFont.truetype(os.environ['TAFONT'],size,layout_engine=ImageFont.Layout.RAQM)
    F.set_variation_by_axes([900 if a['name'] in(b'Weight','Weight') else a['default'] for a in F.get_variation_axes()])
    L=Image.new('RGBA',I.size); d=ImageDraw.Draw(L); m=Image.new('L',I.size); ImageDraw.Draw(m).text(xy,t,font=F,fill=255,stroke_width=stroke)
    a=np.asarray(m); sh=cv2.GaussianBlur(np.roll(a,(8,8),(0,1)),(0,0),12); k=np.zeros((1080,1920,4),np.uint8); k[...,3]=np.maximum(sh*.8,a).astype(np.uint8); L=Image.fromarray(k); ImageDraw.Draw(L).text(xy,t,font=F,fill=col+(255,))
    if rot: L=L.rotate(rot,center=xy,resample=Image.BICUBIC)
    I.alpha_composite(L); return F.getbbox(t)
print(T('பிரமிடுக்கு',112,(50,70),(255,255,255)),T('உள்ளே',185,(46,200),(255,214,20)),T('என்ன?',185,(46,430),(255,255,255)))
Q=[float(v) for v in sys.argv[3:5]]; T('?',210,(Q[0]-55,Q[1]-165),(255,255,255),0,12)
L=Image.new('RGBA',I.size); d=ImageDraw.Draw(L); d.ellipse((Q[0]-190,Q[1]-150,Q[0]+190,Q[1]+150),outline=(255,30,30,255),width=14); I.alpha_composite(L)
I=I.convert('RGB').resize((1280,720),Image.LANCZOS); I.save(sys.argv[2],quality=93)
