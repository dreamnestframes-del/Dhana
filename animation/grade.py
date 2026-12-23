"""Film look for a rendered frame: glow, rain, vignette, grain. grade(img, t, rain, radial)"""
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageChops
def grade(im,t=0,rain=0,radial=None,glow=.55,seed=1):
    W,H=im.size; k=W/1080
    hi=im.point(lambda v:max(0,v-150)*2.4 if v>150 else 0)
    sm=hi.resize((W//4,H//4)); g=Image.blend(sm.filter(ImageFilter.GaussianBlur(4*k)),sm.filter(ImageFilter.GaussianBlur(20*k)),.6).resize((W,H),Image.BILINEAR)
    im=ImageChops.screen(im,g.point(lambda v:int(v*glow)))
    if rain:
        rng=np.random.default_rng(seed)
        for ln,wd,al,n,sp in((60,1,34,230,2100),(110,2,46,110,2900),(210,3,34,34,4200)):   # far to near layers
            L=Image.new('L',(W//2,H//2),0); d=ImageDraw.Draw(L); q=rng.random((int(n*rain),3))
            for a,b,c in q:
                if radial:
                    cx,cy=radial; an=a*6.283; r=((b+t*sp/2600)%1)**2*1300*k+60*k; l=ln*k*(.25+r/(700*k)); dx,dy=np.cos(an),np.sin(an); p=(cx*W+dx*r,cy*H+dy*r); e=(p[0]+dx*l,p[1]+dy*l)
                else: y=((b+t*sp/2600)%1)*(H+400*k)-200*k; x=a*(W+300*k)-150*k-.16*y; p=(x,y); e=(x-.16*ln*k,y+ln*k)
                d.line([p[0]/2,p[1]/2,e[0]/2,e[1]/2],fill=int(al*(.5+c)),width=max(1,int(wd*k/1.4)))
            L=L.filter(ImageFilter.GaussianBlur(.7+wd*.35*k)).resize((W,H),Image.BILINEAR); im=ImageChops.screen(im,Image.merge('RGB',(L.point(lambda v:int(v*.8)),L.point(lambda v:int(v*.92)),L)))
    a=np.asarray(im).astype(np.float32); y,x=np.mgrid[0:H,0:W]; v=1-.38*np.clip((((x/W-.5)/.72)**2+((y/H-.5)/.72)**2),0,1)**1.3
    a*=v[...,None]; a+=np.random.default_rng(int(t*1000)+7).normal(0,2.6,(H,W,1)); return Image.fromarray(np.clip(a,0,255).astype(np.uint8))
