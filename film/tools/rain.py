import numpy as np,subprocess
from PIL import Image,ImageDraw,ImageFilter
s=open('sfx.py').read(); exec(s[:s.index('D=169/24')])
FPS=24;NF=145;D7=NF/FPS;W,H=1920,824;PW,PH=2112,906
q=np.random.default_rng(8)
ev=[(.55,1080,560,1.6)];t=1.35
while t<D7:
    y=PH*(.12+.88*q.random()**.75); ev.append((t,q.uniform(0,PW),y,q.uniform(.6,1.1))); t+=q.exponential(1/min(170,3*np.exp((t-1.3)*1.35)))
print("drops",len(ev))
# sound locked to the visible drops
n,tt=T(D7);o=[np.zeros(n),np.zeros(n)];wind(o,tt,.012);u=np.maximum(tt-.1,0);e=np.minimum(u/.08,1)*(np.exp(-u*.9)+.5*np.exp(-((u-1.3)/.5)**2))
for c in(0,1):o[c]+=.15*nz(n,25,130)*e+.03*nz(n,100,500)*np.exp(-u*4)*(u>0)+.05*nz(n,900,7000)*np.clip((tt-2)/3.5,0,1)**1.6
for i,(a,x,y,k) in enumerate(ev): drop(o,a,.32 if i==0 else .13*k*(y/PH))
rev(o,.1);save("07",o)
plate=np.asarray(Image.open("plate.png").convert("RGB")).astype(np.float32)/255
wet=np.zeros((PH//2,PW//2),np.float32);edge=np.asarray(Image.effect_noise((PW//2,PH//2),70)).astype(np.float32)/255-.5
ff=subprocess.Popen(f"ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s {W}x{H} -r 24 -i - -c:v libx264 -crf 12 rain07.mp4".split(),stdin=subprocess.PIPE)
SS=1
for f in range(NF):
    t=f/FPS; m=Image.new("L",(PW//2,PH//2));d=ImageDraw.Draw(m)
    L=Image.new("L",(PW,PH));g=ImageDraw.Draw(L);S=Image.new("L",(PW,PH));b=ImageDraw.Draw(S)
    for j,(a,x,y,k) in enumerate(ev):
        z=k*(.7+2.3*y/PH);dt=t-a
        if -.16<dt<=.01:
            yy=y+dt*2600*z;ln=75*z*(1.0);b.line([(x+(y-yy)*.03,yy-ln),(x+(y-yy)*.03,yy)],fill=150,width=max(1,int(1.5*z)))
        if 0<=dt<.6: R=(40*z)*min(1,.35+dt*3)/2; d.ellipse([x/2-R,y/2-R*.42,x/2+R,y/2+R*.42],fill=255)
        if 0<=dt<.34:
            p=dt/.34;h=np.random.default_rng(j)
            for _ in range(60 if j==0 else 26):
                th=h.uniform(0,6.28);v=h.gamma(2,48)*z;vz=h.gamma(3,105)*z
                P=lambda q:(x+np.cos(th)*v*q,y+np.sin(th)*v*.36*q-vz*q+1500*z*q*q)
                a1,b1=P(dt),P(max(0,dt-.016)); wd=max(1,int(h.uniform(.4,1.7)*z*(1-p*.4)))
                if a1[1]<y+6*z: g.line([b1,a1],fill=int(h.uniform(70,235)*(1-p*.75)),width=wd)
    M=np.asarray(m.filter(ImageFilter.GaussianBlur(4))).astype(np.float32)/255
    wet=np.maximum(wet,np.clip((M+edge*.5*(M>.03))*1.5,0,1)*.95)
    w=np.asarray(Image.fromarray((wet*255).astype("u1")).filter(ImageFilter.GaussianBlur(1.2)).resize((PW,PH),Image.BILINEAR)).astype(np.float32)[...,None]/255
    I=plate*(1-w*np.array([.42,.47,.48],np.float32)); lum=plate.mean(2,keepdims=True); I+=w*np.clip(lum-.42,0,1)*.7
    I*=1-.10*min(1,max(0,t-1)/3)
    fl=max(0,1-abs(t-.08)/.07)*.35; I=I*(1+fl)
    A=np.asarray(L.filter(ImageFilter.GaussianBlur(.9))).astype(np.float32)[...,None]/255;B=np.asarray(S.filter(ImageFilter.GaussianBlur(1.6))).astype(np.float32)[...,None]/255
    c=np.array([.86,.84,.82],np.float32);I=I*(1-A*.8)+c*A*.8;I=I*(1-B*.6)+c*B*.6
    zf=1-.085*f/NF;cw,chh=PW*zf,PH*zf;x0=(PW-cw)*.5;y0=(PH-chh)*.62
    im=Image.fromarray((np.clip(I,0,1)*255).astype("u1")).resize((W,H),Image.BICUBIC,box=(x0,y0,x0+cw,y0+chh));ff.stdin.write(im.tobytes())
ff.stdin.close();ff.wait()
