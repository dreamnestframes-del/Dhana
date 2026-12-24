import cv2,numpy as np
W,H=1280,720
det=lambda im:(lambda d:(d.setInputSize((im.shape[1],im.shape[0])),d.detect(im)[1][0])[1])(cv2.FaceDetectorYN.create(__import__("glob").glob("../face/*yunet*.onnx")[0],"",(320,320),.5))
def load(f,k,tx,ty,ed):
    im=cv2.imread(f);d=det(im);a,b=sorted([d[4:6],d[6:8]],key=lambda p:p[0]);mo=(d[10:12]+d[12:14])/2;print(f,a,b,mo)
    src=np.float32([a,b,mo]);dst=np.float32([[tx-ed/2,ty],[tx+ed/2,ty],[tx,ty+ed*1.02]])
    M,_=cv2.estimateAffinePartial2D(src,dst);return cv2.warpAffine(im,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE),M
def mask(im):
    s=.5;sm=cv2.resize(im,None,fx=s,fy=s);h,w=sm.shape[:2];m=np.full((h,w),cv2.GC_PR_BGD,np.uint8);cx=int(CX*s)
    m[:,:int(w*.28)]=0;m[:4]=0;cv2.ellipse(m,(cx,int(TY*s)+20),(92,140),0,0,360,3,-1);cv2.ellipse(m,(cx,int(TY*s)+25),(62,92),0,0,360,1,-1);cv2.rectangle(m,(cx-90,h-45),(cx+90,h),1,-1)
    m[int(h*.8):,int(w*.42):int(w*.97)][m[int(h*.8):,int(w*.42):int(w*.97)]==2]=3
    cv2.grabCut(sm,m,None,np.zeros((1,65)),np.zeros((1,65)),7,cv2.GC_INIT_WITH_MASK);a=((m==1)|(m==3)).astype(np.uint8)
    n,l,st,_=cv2.connectedComponentsWithStats(a);a=(l==1+st[1:,4].argmax()).astype(np.uint8);a=cv2.morphologyEx(a,cv2.MORPH_CLOSE,np.ones((9,9)));a=cv2.erode(a,np.ones((3,3)))
    a=cv2.resize(a.astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC);return np.clip((cv2.GaussianBlur(a,(0,0),2)-.3)/.45,0,1)[...,None]
CX,TY,ED=945,312,132
A,_=load("m2/murugan_11.png",1,CX,TY,ED);B,M=load("m2/d48_31.png",1,CX,TY,ED)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);bg=246-14*(((xx-560)/900)**2+((yy-300)/700)**2);bg=bg[...,None]*np.array([.985,.992,1.])
# beard a little fuller, beads brown
fb0=B.astype(np.float32);hs=cv2.cvtColor(B,cv2.COLOR_BGR2HSV)
bd=((xx>CX+95)&(xx<CX+146)&(yy>TY+190)).astype(np.float32);bd=cv2.GaussianBlur(bd,(0,0),6)*np.clip((B.max(2).astype(np.float32)-62)/60,0,1)*(hs[...,1]<110);bd=cv2.GaussianBlur(bd,(0,0),1)[...,None]
B=np.clip(fb0*(1-bd)+fb0.mean(2,keepdims=True)*np.array([.45,.72,1.25])*bd,0,255).astype(np.uint8)
fa=A.astype(np.float32);fb=B.astype(np.float32);ma,mb=mask(A),mask(B)
a=bg*(1-ma)+np.clip(fa*1.05,0,255)*ma;b=bg*(1-mb)+np.clip(fb*1.08,0,255)*mb
s=np.clip((xx-CX+1.5)/3,0,1)[...,None];C=a*(1-s)+b*s
line=np.exp(-((xx-CX)/2.2)**2)*np.clip((yy-30)/60,0,1);C=C*(1-line[...,None])+np.array([90,185,240])*line[...,None]
C=(C-128)*1.05+128+np.random.default_rng(1).normal(0,3,(H,W,1));cv2.imwrite("m2/tbg.png",np.clip(C,0,255).astype(np.uint8))
