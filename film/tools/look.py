import sys,subprocess,numpy as np,cv2
# rows of face crops (all faces, left to right) sampled through a clip
def rows(f,step,maxf=1,ymax=1.):
    W,H=[int(x) for x in subprocess.run(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=width,height","-of","csv=p=0",f],capture_output=True,text=True).stdout.strip().split(",")]
    b=subprocess.run(["ffmpeg","-loglevel","error","-i",f,"-vf",f"select=not(mod(n\\,{step}))","-fps_mode","vfr","-f","rawvideo","-pix_fmt","bgr24","-"],capture_output=True).stdout
    F=np.frombuffer(b,np.uint8).reshape(-1,H,W,3);d=cv2.FaceDetectorYN.create("../face/yunet.onnx","",(960,int(H*960/W)),.5);R=[[] for _ in range(maxf)]
    for x in F:
        _,r=d.detect(cv2.resize(x,(960,int(H*960/W))));r=[] if r is None else sorted([z for z in r if z[9]<H*960/W*ymax],key=lambda z:-z[14])[:maxf]
        r=sorted(r,key=lambda z:z[0]);k=W/960
        for j in range(maxf):
            if j<len(r):
                a,b_,w,h=[v*k for v in r[j][:4]];s=max(w,h)*1.15;cx,cy=a+w/2,b_+h*.47;q=cv2.getRectSubPix(x,(int(s),int(s)),(cx,cy));R[j].append(cv2.resize(q,(230,230),interpolation=cv2.INTER_CUBIC))
            else:R[j].append(np.zeros((230,230,3),np.uint8))
    return [np.hstack((r+[np.zeros((230,230,3),np.uint8)]*9)[:9]) for r in R]
if __name__=="__main__":
    o=[]
    for a in sys.argv[2:]:
        f,st,m=a.split(":");o+=rows(f,int(st),int(m),.75);print(a)
    cv2.imwrite(sys.argv[1],np.vstack(o))
