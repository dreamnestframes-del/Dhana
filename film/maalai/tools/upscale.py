import torch,torch.nn as nn,torch.nn.functional as F,numpy as np,cv2,subprocess as sp,sys,time
# usage: up.py src start end y out [test]
src,a,b,ys,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4],sys.argv[5]
torch.set_num_threads(4)
L=[nn.Conv2d(3,64,3,1,1),nn.PReLU(64)]
for _ in range(32):L+=[nn.Conv2d(64,64,3,1,1),nn.PReLU(64)]
L.append(nn.Conv2d(64,48,3,1,1))
class N(nn.Module):
    def __init__(s):super().__init__();s.body=nn.ModuleList(L)
    def forward(s,x):
        o=x
        for l in s.body:o=l(o)
        return F.pixel_shuffle(o,4)+F.interpolate(x,scale_factor=4,mode="nearest")
m=N();m.load_state_dict(torch.load("fl/realesr-general-x4v3.pth",weights_only=True,map_location="cpu")["params"]);m.eval().to(memory_format=torch.channels_last)
h=276;Y=[float(v) for v in (ys.split(':')*2)[:2]];PN=float(ys.split(':')[2]) if ys.count(':')>1 else 1
c=cv2.VideoCapture(src);fr=[]
while 1:
    r,f=c.read()
    if not r:break
    fr.append(f)
fr=fr[a:b];g=[]
for i,f in enumerate(fr):
    u=min(1,i/(len(fr)*PN));u=u*u*(3-2*u);v=(360-h)*(Y[0]+(Y[1]-Y[0])*u)
    g.append(cv2.warpAffine(f,np.float32([[1,0,0],[0,1,-v]]),(640,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE))
fr=g
test=len(sys.argv)>6
if test:fr=[fr[len(fr)//2]]
else:p=sp.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s","1920x824","-r","24","-i","-","-c:v","libx264","-crf","8","-preset","veryfast","-pix_fmt","yuv420p",out],stdin=sp.PIPE)
for f in fr:
    t=time.time();x=torch.from_numpy(f[...,::-1].copy()).permute(2,0,1)[None].float()/255
    with torch.inference_mode(),torch.autocast("cpu",torch.bfloat16,enabled=len(sys.argv)>7 or "bf" in out):o=m(x.contiguous(memory_format=torch.channels_last)).float()
    o=(o[0].permute(1,2,0).clamp(0,1).numpy()*255)[...,::-1]
    o=cv2.resize(o,(1920,828),interpolation=cv2.INTER_AREA)[2:826];q=cv2.resize(f.astype(np.float32),(1920,828),interpolation=cv2.INTER_CUBIC)[2:826]
    o=np.clip(.8*o+.2*q,0,255).astype(np.uint8)
    if test:cv2.imwrite(out,np.vstack([q.clip(0,255).astype(np.uint8)[:,480:1440],o[:,480:1440]]));print("s/frame",time.time()-t)
    else:p.stdin.write(o.tobytes())
if not test:p.stdin.close();p.wait();print("done",out,len(fr))
