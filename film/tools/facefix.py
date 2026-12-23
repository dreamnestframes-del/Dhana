import sys,subprocess,numpy as np,cv2,onnxruntime as ort
# usage: facefix.py in.mp4 out.mp4 [blend] [test]
inp,out=sys.argv[1:3];BL=float(sys.argv[3]) if len(sys.argv)>3 else .85;test=len(sys.argv)>4
W,H=1920,1080
b=subprocess.run(["ffmpeg","-loglevel","error","-i",inp,"-vf",f"scale={W}:{H}:flags=lanczos","-f","rawvideo","-pix_fmt","bgr24","-"],capture_output=True).stdout
F=np.frombuffer(b,np.uint8).reshape(-1,H,W,3)
det=cv2.FaceDetectorYN.create("../face/yunet.onnx","",(W//2,H//2),.45)
L=[];C=[]
for f in F:
    _,r=det.detect(cv2.resize(f,(W//2,H//2)))
    if r is None: L.append(np.full((5,2),np.nan));C.append(0);continue
    r=[z for z in r if z[9]*2<H*.42 and z[2]*2<W*.3]
    if not r: L.append(np.full((5,2),np.nan));C.append(0);continue
    q=max(r,key=lambda z:z[14]);L.append(q[4:14].reshape(5,2)*2);C.append(q[14])
L=np.array(L,float);C=np.array(C);ok=~np.isnan(L[:,0,0]);print("faces",ok.sum(),"/",len(F),"score",C.min().round(2),C.mean().round(2))
n=np.arange(len(F))
for i in range(5):
    for j in range(2):L[:,i,j]=np.interp(n,n[ok],L[ok,i,j])
k=np.exp(-np.arange(-4,5)**2/6.);k/=k.sum()
Ls=np.stack([np.stack([np.convolve(np.pad(L[:,i,j],4,"edge"),k,"valid") for j in range(2)],-1) for i in range(5)],1)
w=np.convolve(np.pad(ok.astype(float),6,"edge"),np.ones(13)/13,"valid").clip(0,1)
# profile faces: fade the fix when eyes get close together relative to eye-mouth distance
ed=np.linalg.norm(Ls[:,0]-Ls[:,1],axis=1);em=np.linalg.norm((Ls[:,0]+Ls[:,1])/2-(Ls[:,3]+Ls[:,4])/2,axis=1);w*=np.clip((ed/em-.62)/.2,0,1)
T=np.array([[192.98,239.95],[318.90,240.19],[256.63,314.01],[201.26,371.41],[313.08,371.15]])
s=ort.InferenceSession("../face/gfpgan.onnx",(lambda o:(setattr(o,"intra_op_num_threads",1),o)[1])(ort.SessionOptions()),providers=["CPUExecutionProvider"])
M=np.zeros((512,512),np.float32);cv2.ellipse(M,(256,290),(150,165),0,0,360,1,-1);M=cv2.GaussianBlur(M,(0,0),22)
LF=float(__import__('os').environ.get('LIFT','0'))
EM=np.zeros((512,512),np.float32)
for x in(193,319):cv2.ellipse(EM,(x,243),(46,24),0,0,360,1,-1)
EM=cv2.GaussianBlur(EM,(0,0),14)[...,None]*LF
MM=np.zeros((512,512),np.float32);cv2.ellipse(MM,(256,372),(50,16),0,0,360,1,-1);MM=cv2.GaussianBlur(MM,(0,0),9)[...,None]*LF
EYE=__import__('os').environ.get('EYE')
if EYE:
    REF=cv2.imread(EYE);EMK=np.zeros((512,512),np.float32)
    cv2.ellipse(EMK,(256,245),(118,42),0,0,360,1,-1);cv2.ellipse(EMK,(256,365),(66,26),0,0,360,1,-1);EMK=cv2.GaussianBlur(EMK,(0,0),13)[...,None]
idx=range(0,len(F),14) if test else range(len(F));O=[]
if not test:p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r","24","-i","-","-c:v","libx264","-crf","10","-preset","fast","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
for i in idx:
    f=F[i];g=f
    if w[i]>.02:
        A=cv2.estimateAffinePartial2D(Ls[i],T,method=cv2.LMEDS)[0]
        c=cv2.warpAffine(f,A,(512,512),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        cc=c.astype(np.float32)/255
        if LF:
            cc=cc*(1-EM)+EM*(cc**.62*np.array([.86,.94,1.0]));cc=cc*(1-MM)+MM*np.maximum(cc,np.array([.17,.19,.30]))
            c=(cc.clip(0,1)*255).astype(np.uint8)
        if EYE:
            r=REF.astype(np.float32);cf=c.astype(np.float32)
            g0=cv2.GaussianBlur(cf,(0,0),45);g1=cv2.GaussianBlur(r,(0,0),45);r=r*(g0+8)/(g1+8)
            r=cf*(1-EMK)+r*EMK
        else: r=s.run(None,{"input":((c[...,::-1].astype(np.float32)/127.5-1).transpose(2,0,1)[None])})[0][0].transpose(1,2,0)[...,::-1]
        if not EYE:r=(r.clip(-1,1)+1)*127.5
        cf=c.astype(np.float32)
        if not EYE:r+=cv2.GaussianBlur(cf,(0,0),40)-cv2.GaussianBlur(r,(0,0),40)
        I=cv2.invertAffineTransform(A);b_=cv2.warpAffine(r,I,(W,H),flags=cv2.INTER_AREA);m=cv2.warpAffine(M,I,(W,H))[...,None]*BL*w[i]
        g=(f*(1-m)+b_*m).clip(0,255).astype(np.uint8)
    if test:
        c0=Ls[i].mean(0);R=max(90,ed[i]*1.9);x,y=np.maximum(c0-R,0).astype(int);d=int(2*R)
        O.append(np.vstack([cv2.resize(z[y:y+d,x:x+d],(260,260)) for z in(f,g)]))
    else:p.stdin.write(g.tobytes())
if test:cv2.imwrite(out,np.hstack(O[:12]))
else:p.stdin.close();p.wait()
