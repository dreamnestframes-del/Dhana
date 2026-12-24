import numpy as np,subprocess
from PIL import Image,ImageDraw,ImageFilter
W,H=1920,824;q=np.random.default_rng(4);NF=144
r=subprocess.Popen(f"ffmpeg -loglevel error -i big08c.mp4 -frames:v {NF} -vf crop=1024:440:0:6,scale={W}:{H}:flags=lanczos,unsharp=5:5:0.5 -f rawvideo -pix_fmt rgb24 -".split(),stdout=subprocess.PIPE)
o=subprocess.Popen(f"ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s {W}x{H} -r 24 -i - -c:v libx264 -crf 12 -preset fast rain08c.mp4".split(),stdin=subprocess.PIPE)
# layers: count, length, width, speed px/frame, alpha, blur
L=[(420,34,1,95,.20,.6),(150,70,2,150,.24,1.0),(26,150,4,250,.17,2.6)]
P=[np.stack([q.uniform(0,W+100,c),q.uniform(0,H+200,c),q.uniform(.4,1,c)],1) for c,*_ in L]
haze=np.linspace(.08,.03,H,dtype=np.float32)[:,None,None]
for f in range(NF):
    b=r.stdout.read(W*H*3)
    if len(b)<W*H*3:break
    I=np.frombuffer(b,np.uint8).reshape(H,W,3).astype(np.float32)/255
    I=I*np.array([.92,.94,.95],np.float32); I=I*(1-haze)+haze*np.array([.62,.66,.68],np.float32)
    for p,(c,l,w,s,a,bl) in zip(P,L):
        m=Image.new("L",(W,H));d=ImageDraw.Draw(m)
        for x,y,k in p: d.line([(x-50+l*.06,y-200),(x-50,y-200+l)],fill=int(255*k),width=w)
        p[:,1]+=s;z=p[:,1]>H+200;p[z,1]-=H+200+q.uniform(0,150,z.sum());p[z,0]=q.uniform(0,W+100,z.sum())
        A=np.asarray(m.filter(ImageFilter.GaussianBlur(bl))).astype(np.float32)[...,None]/255*a*1.4; I=I*(1-A)+A*.88
    o.stdin.write((np.clip(I,0,1)*255).astype(np.uint8).tobytes())
o.stdin.close();o.wait()
