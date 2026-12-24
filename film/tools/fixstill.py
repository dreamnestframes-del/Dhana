import sys,cv2,numpy as np,onnxruntime as ort
inp,out,mx=sys.argv[1],sys.argv[2],int(sys.argv[3])
im=cv2.imread(inp);h,w=im.shape[:2]
det=cv2.FaceDetectorYN.create("../face/yunet.onnx","",(w,h),.6);_,r=det.detect(im);r=sorted(r,key=lambda z:-z[14])[:mx]
s=ort.InferenceSession("../face/gfpgan.onnx",providers=["CPUExecutionProvider"])
T=np.array([[192.98,239.95],[318.90,240.19],[256.63,314.01],[201.26,371.41],[313.08,371.15]])
M=np.zeros((512,512),np.float32);cv2.ellipse(M,(256,290),(150,165),0,0,360,1,-1);M=cv2.GaussianBlur(M,(0,0),22)
prev=[];O=im.astype(np.float32)
for q in sorted(r,key=lambda z:z[0]):
    A=cv2.estimateAffinePartial2D(q[4:14].reshape(5,2),T,method=cv2.LMEDS)[0];c=cv2.warpAffine(im,A,(512,512),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    g=s.run(None,{"input":((c[...,::-1].astype(np.float32)/127.5-1).transpose(2,0,1)[None])})[0][0].transpose(1,2,0)[...,::-1]
    g=((g.clip(-1,1)+1)*127.5).astype(np.float32);cf=c.astype(np.float32);g+=cv2.GaussianBlur(cf,(0,0),40)-cv2.GaussianBlur(g,(0,0),40)
    # locate each iris: darkest round blob close to the detected eye point
    L=cv2.GaussianBlur(cv2.cvtColor(g.clip(0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32),(0,0),1)
    disc=np.zeros((25,25),np.float32);cv2.circle(disc,(12,12),10,1,-1);disc/=disc.sum()
    B=cv2.filter2D(L,-1,disc);E=cv2.transform(q[4:8].reshape(1,2,2).astype(np.float64),A)[0]
    for ex,ey in E:
        x0,y0=int(ex),int(ey);yy,xx=np.mgrid[y0-8:y0+9,x0-14:x0+15];cost=B[yy,xx]+.35*np.hypot(xx-ex,1.6*(yy-ey));i=np.unravel_index(cost.argmin(),cost.shape);cx,cy=int(xx[i]),int(yy[i])
        m=np.zeros((512,512),np.float32);cv2.circle(m,(cx,cy),11,1,-1)
        # only darken inside the eye opening, keep catch-light
        m=cv2.GaussianBlur(m,(0,0),2.)[...,None];lum=g.mean(2,keepdims=True);m*=1-np.clip((lum-170)/40,0,1)
        g=g*(1-m)+m*(g*.18+np.array([14,20,34]))
        g=np.ascontiguousarray(g,dtype=np.float32)
    I=cv2.invertAffineTransform(A);b=cv2.warpAffine(g,I,(w,h),flags=cv2.INTER_AREA);k=cv2.warpAffine(M,I,(w,h))[...,None]*.9
    O=O*(1-k)+b*k;prev.append(np.vstack([c,g.clip(0,255).astype(np.uint8)])[:, 90:420])
cv2.imwrite(out,O.clip(0,255).astype(np.uint8));cv2.imwrite(out+".prev.png",np.hstack(prev))
