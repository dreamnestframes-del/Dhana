import cv2,numpy as np
R=lambda f:cv2.imread(f)
def crop(im,x,y,w):
    h=round(w*768/1344);return cv2.resize(im[y:y+h,x:x+w],(1344,768),interpolation=cv2.INTER_LANCZOS4)
def poly(shape,pts,b):
    m=np.zeros(shape[:2],np.float32)
    for p in pts:cv2.fillPoly(m,[np.int32(np.array(p)*1.5)],1)
    return cv2.GaussianBlur(m,(0,0),b)[...,None]
W=lambda n,im:cv2.imwrite(f"ok/{n}.png",np.clip(im,0,255).astype(np.uint8))
yy,xx=np.mgrid[0:768,0:1344].astype(np.float32)
# 01 night grade
a=R("01_52.png").astype(np.float32);v=np.exp(-(((xx-770)/520)**2+((yy-330)/420)**2))[...,None];W("01",a*(.38+.62*v)*np.array([1.05,.97,.95]))
W("02",R("02_41.png"))
# 03 brown skirt -> frock blue
a=R("03_41.png");r=a.astype(np.float32);m=poly(a.shape,[[(232,415),(262,400),(300,405),(305,440),(322,490),(330,511),(236,511),(230,470)],[(428,450),(440,400),(480,392),(525,392),(552,425),(550,465),(520,511),(400,511),(415,480)]],3)
sk=cv2.cvtColor(a,cv2.COLOR_BGR2HSV);L=r.mean(2,keepdims=True)*1.05;W("03",r*(1-m)+L*np.array([1.32,1.05,.66])*m)
W("04",crop(R("04_52.png"),225,0,930))
# 05 soften and darken the ornaments at left
a=R("05_51.png").astype(np.float32);m=np.clip((500-xx)/130,0,1)[...,None];bl=cv2.GaussianBlur(a,(0,0),22);W("05",a*(1-m)+bl*.72*m)
W("06",R("06_41.png"));W("07",R("07_52.png"));W("08",R("08_41.png"));W("09",R("09_41.png"));W("10",R("10_51.png"))
# 11 remove loose strand
a=R("11_42.png");m=np.zeros(a.shape[:2],np.uint8);cv2.fillPoly(m,[np.int32(np.array([(208,335),(262,332),(300,372),(400,398),(470,400),(520,398),(645,390),(645,440),(560,450),(455,465),(380,450),(290,420),(215,395)])*1.5)],255)
src=a.copy();p=cv2.inpaint(cv2.resize(a,None,fx=.25,fy=.25),cv2.dilate(cv2.resize(m,None,fx=.25,fy=.25,interpolation=0),np.ones((3,3))),5,cv2.INPAINT_TELEA);p=cv2.resize(p,(1344,768),interpolation=3).astype(np.float32)
tex=a[620:760,60:300].astype(np.float32);tex-=cv2.GaussianBlur(tex,(0,0),9);T=np.tile(tex,(6,6,1))[:768,:1344]
mm=cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),3)[...,None];W("11",crop(a*(1-mm)+(p+T)*mm,150,60,1150))
W("12",R("12_41.png"));W("13",crop(R("13_52.png"),330,0,1000*1));W("14",R("14_43.png"))
a=cv2.imread("ok/11.png");b=crop(a,185,90,935).astype(np.float32);v=np.clip(1-((np.clip(560-xx,0,None)/700)**2+(np.clip(yy-470,0,None)/420)**2)*1.1,.12,1)[...,None];W("11",b*v)
a=cv2.imread("ok/12.png");h=cv2.cvtColor(a,cv2.COLOR_BGR2HSV);m=((h[...,0]>40)&(h[...,0]<130)).astype(np.float32);m*=poly(a.shape,[[(x*1.364,y*1.364) for x,y in [(120,378),(150,243),(225,185),(238,160),(335,155),(420,205),(445,250),(482,378)]]],1)[...,0]
m=cv2.GaussianBlur(cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9))),(0,0),1.5)[...,None];r=a.astype(np.float32);L=r.mean(2,keepdims=True)*.92;W("12",r*(1-m)+L*np.array([1.3,1.03,.67])*m)
# day 12: brown beads only, light stubble on the jaw
a=R("07_63.png");k=1344/760;h=cv2.cvtColor(a,cv2.COLOR_BGR2HSV);g=lambda P,b:cv2.GaussianBlur(cv2.fillPoly(np.zeros(a.shape[:2],np.float32),[np.int32(np.array(P)*k)],1),(0,0),b)
r=a.astype(np.float32);z=g([(330,260),(365,260),(400,415),(440,260),(465,260),(450,390),(400,434),(350,400)],2)*((h[...,0]>85)&(h[...,0]<135)&(h[...,1]>70)&(h[...,2]>45));z=cv2.GaussianBlur(z.astype(np.float32),(0,0),1.2)[...,None]
r=r*(1-z)+r.mean(2,keepdims=True)*np.array([.6,.8,1.35])*z
j=g([(348,140),(356,140),(366,172),(384,182),(405,186),(428,182),(450,170),(458,138),(466,138),(460,178),(432,212),(405,220),(378,212),(352,180)],5)
n=cv2.GaussianBlur(np.random.default_rng(2).random(a.shape[:2]).astype(np.float32),(0,0),1.0);n=np.clip((n-n.mean())/n.std()*.16+.62,.3,.9)
r*=(1-j*(1-n)*.85)[...,None];W("07",r);W("09",R("09_62.png"))
a=R("09_62.png");r=a.astype(np.float32);h=cv2.cvtColor(a,cv2.COLOR_BGR2HSV);cx=lambda x,y:(480+x/2,500+y/2)
z=np.zeros(a.shape[:2],np.uint8);cv2.fillPoly(z,[np.int32([cx(*q) for q in [(500,225),(655,225),(655,400),(520,405),(560,330)]])],1)
b=h[...,0].astype(int);z=(z&((h[...,1]<70)&(h[...,2]>85))).astype(np.uint8);z=cv2.morphologyEx(z,cv2.MORPH_CLOSE,np.ones((9,9)));z=cv2.morphologyEx(z,cv2.MORPH_OPEN,np.ones((5,5)))
n,l,st,_=cv2.connectedComponentsWithStats(z);z=(l==1+st[1:,4].argmax()).astype(np.uint8);z=cv2.dilate(z,np.ones((5,5)))
sk=r[int(500+250/2):int(500+330/2),int(480+670/2):int(480+760/2)].reshape(-1,3).mean(0);print("skin",sk)
y=(yy-(500+235/2))/80;sh=1.12-.38*np.clip(y,0,1)**1.5;F=sk*sh[...,None]+np.random.default_rng(1).normal(0,2,a.shape)
m=cv2.GaussianBlur(z.astype(np.float32),(0,0),1.4)[...,None];W("09",r*(1-m)+F*m)
