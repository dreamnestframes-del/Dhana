import cv2,numpy as np
W,H=1280,720;rng=np.random.default_rng(1)
def cut(f,rect,it=6):
    im=cv2.imread(f);s=.5;sm=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA);m=np.zeros(sm.shape[:2],np.uint8)
    cv2.grabCut(sm,m,tuple(int(v*s) for v in rect),np.zeros((1,65)),np.zeros((1,65)),it,cv2.GC_INIT_WITH_RECT)
    a=((m==1)|(m==3)).astype(np.uint8);n,l,st,_=cv2.connectedComponentsWithStats(a);a=(l==1+st[1:,4].argmax()).astype(np.float32)
    a=cv2.morphologyEx(a,cv2.MORPH_CLOSE,np.ones((5,5)));a=cv2.resize(a,(im.shape[1],im.shape[0]),interpolation=cv2.INTER_CUBIC)
    return im.astype(np.float32),np.clip((cv2.GaussianBlur(a,(0,0),1.6)-.35)/.5,0,1)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
bg=247-14*np.clip((yy-560)/160,0,1)-16*(((xx-560)/900)**2+((yy-300)/700)**2);C=np.repeat(bg[...,None],3,2)*np.array([.985,.992,1.0])
def put(C,im,a,k,x,y,g=1.):
    M=np.float32([[k,0,x],[0,k,y]]);p=cv2.warpAffine(im,M,(W,H),flags=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE);q=cv2.warpAffine(a,M,(W,H))[...,None];return C*(1-q)+np.clip(p*g,0,255)*q,q[...,0]

def ratio(im,a):
    # smooth background estimate -> transparent-white version that keeps fine hair and straw
    h,w=im.shape[:2];far=cv2.dilate((a>.02).astype(np.uint8),np.ones((61,61)))==0
    y,x=np.mgrid[0:h,0:w]/1000.;A=np.stack([np.ones_like(x),x,y,x*x,y*y,x*y,x**3,y**3],-1);Q=A[far][::37];o=np.zeros_like(im)
    for c in range(3):o[...,c]=(A@np.linalg.lstsq(Q,im[...,c][far][::37],rcond=None)[0])
    r=im/np.maximum(o,1);return np.where(r>.955,1,np.clip(r/.965,0,1.0)) if False else np.clip((r-.0)/.97,0,1)
def warp(z,k,x,y,b):return cv2.warpAffine(z.astype(np.float32),np.float32([[k,0,x],[0,k,y]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=b)
def comp(C,im,a,k,x,y,g,ero,win,pw=1.,gray=0.):
    r=ratio(im,a)**pw;L=r.mean(2,keepdims=True);L=L*(1-np.clip((.97-L)*6,0,1)*np.array([.045,.015,0]));r=r*(1-gray)+L*gray
    r=1-(1-r)*win[...,None];r=warp(r,k,x,y,(1,1,1));core=cv2.erode((a>.5).astype(np.float32),np.ones((ero,ero)));core=warp(cv2.GaussianBlur(core,(0,0),ero*.35),k,x,y,0)[...,None]
    s=cv2.warpAffine(im,np.float32([[k,0,x],[0,k,y]]),(W,H),borderMode=cv2.BORDER_REPLICATE)*g
    return C*r*(1-core)+np.clip(s,0,255)*core
m,ma=cut("shots/tC_404.png",(290,40,840,727))
p,pa=cut("shots/tB_403.png",(200,30,1030,665))
# only the solid bodies are pasted opaquely; hair, beard edge and straw come from the ratio image
yy1,xx1=np.mgrid[0:768,0:1344]
hair=cv2.GaussianBlur((yy1<150).astype(np.float32),(0,0),14);ma=ma*(1-hair)
pa=pa*(yy1>318)
ed=lambda xr,yt,yb:np.clip((xr+60-xx1)/60,0,1)*np.clip((yy1-yt+45)/45,0,1)
C=comp(C,m,ma,1.04,330,-40,1.07,9,ed(1200,50,760),1.7,np.float32(yy1<175)[...,None]*.8)
C=comp(C,p,pa,1.0,-225,8,1.0,7,ed(1040,90,760)*np.where(yy1>590,np.clip((960-xx1)/90,0,1),1))
C=(C-128)*1.06+128+rng.normal(0,3.0,(H,W,1))
cv2.imwrite("th3bg.png",np.clip(C,0,255).astype(np.uint8))
