import numpy as np,subprocess
from PIL import Image
from scipy.ndimage import gaussian_filter as gf, binary_closing, binary_opening
import colorsys
W,H=1024,576
def rd(f):
    b=subprocess.run(["ffmpeg","-loglevel","error","-i",f,"-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    return np.frombuffer(b,np.uint8).reshape(-1,H,W,3)
def wr(f,fr):
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","24","-i","-","-c:v","libx264","-crf","10","-preset","fast","-pix_fmt","yuv420p",f],stdin=subprocess.PIPE)
    for x in fr:p.stdin.write(np.clip(x,0,255).astype(np.uint8).tobytes())
    p.stdin.close();p.wait()
def hsv(a):
    a=a.astype(np.float32);mx=a.max(2);mn=a.min(2);d=mx-mn+1e-3;r,g,b=a[...,0],a[...,1],a[...,2]
    h=np.where(mx==r,((g-b)/d)%6,np.where(mx==g,(b-r)/d+2,(r-g)/d+4))*60
    return h,d/(mx+1e-3),mx
def ramp(x,a,b):return np.clip((x-a)/(b-a),0,1)
def f09(a):
    h,s,v=hsv(gf(a.astype(np.float32),(1,1,0)));hh=(h+180)%360-180
    m=ramp(s,.13,.22)*(1-ramp(s,.5,.6))*ramp(v,70,105)*((hh>-15)&(hh<35))
    m=gf(m,1.6)[...,None];x=a.astype(np.float32)
    x=x*(1-m)+m*(x*np.array([.70,.56,.47]))
    b=gf(((h>190)&(h<260)&(s>.2)).astype(np.float32),2)[...,None]
    l=x.mean(2,keepdims=True)
    return x*(1-b)+b*(l*np.array([.95,.8,.65]))
def f12(a):
    h,s,v=hsv(a);x=a.astype(np.float32)
    m=gf(ramp(h,50,62)*(1-ramp(h,140,170))*ramp(s,.1,.2),1)[...,None]
    l=x@np.array([.3,.59,.11])
    return x*(1-m*.8)+m*.8*(l[...,None]*np.array([1.32,1.0,.42]))
def f06(a):
    x=a.astype(np.float32);y0,y1,x0,x1=390,565,420,660
    r=x[y0:y1,x0:x1];h,s,v=hsv(gf(r,(3,3,0)))
    m=((h>38)&(h<110)&(v<200)&(s>.08)).astype(bool)
    m=binary_closing(binary_opening(m,iterations=3),iterations=7);m=gf(m.astype(np.float32),2)[...,None]
    bl=gf(r,(3.2,3.2,0));l=bl.mean(2,keepdims=True)*.75+r.mean(2,keepdims=True)*.25
    x[y0:y1,x0:x1]=r*(1-m)+m*(l*np.array([1.12,.98,1.10]));return x
a=rd("big09.mp4");wr("fix09.mp4",(f09(i) for i in a));t9=[f09(a[i]) for i in(5,100)]
a=rd("big12.mp4")[45:];wr("fix12.mp4",(f12(i) for i in a));t12=[f12(a[i]) for i in(0,100)]
a=rd("big06a.mp4")[:52];wr("fix06a.mp4",(f06(i) for i in a));t6=[f06(a[i]) for i in(0,20,38,51)]
al=[np.clip(i,0,255).astype(np.uint8) for i in t9+t12+t6]
Image.fromarray(np.vstack([np.hstack(al[i:i+2]) for i in(0,2,4,6)])).save("q.png")
