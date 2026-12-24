
import cv2,numpy as np,subprocess
for k,n,c in(("08",68,(.32,.4)),("11",94,(.38,.5))):
    im=cv2.imread(f"m2/ok/{k}.png").astype(np.float32);H,W=im.shape[:2];r=np.random.default_rng(3);w,h=1024,576
    D=r.uniform(0,1,(26,2));V=r.normal(0,.0009,(26,2))+[.0006,-.0009];A=r.uniform(.15,.5,26)
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s",f"{w}x{h}","-r","24","-i","-","-c:v","libx264","-crf","12","-pix_fmt","yuv420p",f"m2/v{k}_5.mp4"],stdin=subprocess.PIPE)
    fl=np.convolve(r.normal(size=n+20),np.hanning(9)/4,"same")[10:10+n]
    for i in range(n):
        z=(1-.10*i/n);s=w/(W*z);M=np.float32([[s,0,-c[0]*W*(1-z)*s],[0,s,-c[1]*H*(1-z)*s]])
        f=cv2.warpAffine(im,M,(w,h),flags=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)*(1+.018*fl[i]*(1 if k=="11" else .3))
        g=np.zeros((h,w),np.float32)
        for (x,y),a in zip((D+V*i)%1,A):cv2.circle(g,(int(x*w*8),int(y*h*8)),10,float(a),-1,cv2.LINE_AA,3)
        g=cv2.GaussianBlur(g,(0,0),1.3)*(f.mean(2)/255+.15);f+=g[...,None]*np.array([120,170,200])
        p.stdin.write(np.clip(f,0,255).astype(np.uint8).tobytes())
    p.stdin.close();p.wait()
