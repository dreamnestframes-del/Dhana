"""Grade, rain, labels, word captions and mux. usage: finish_film.py frames words_png labels_png mix.wav out.mp4 | ... still t out.jpg"""
import sys,os,json,subprocess,functools
from PIL import Image,ImageDraw
from grade import grade
fd,wd,ld,wav,out=sys.argv[1:6]; FPS=24; N=3614
WI=json.load(open(wd+'/index.json')); im=functools.lru_cache(80)(lambda p:Image.open(p).convert('RGBA'))
RAIN=[(0,4.55,1,(.5,.36)),(4.55,7.95,1,None),(7.95,12.4,1,(.5,.36)),(12.4,18.8,1,None),(25,26.9,1,(.5,.36)),(26.9,66.05,.75,None),(71.05,75.6,.75,None),(80.3,82.8,.7,None),(82.8,95.8,.4,None),(95.8,110.45,.7,None)]
#      start  end   label  x   y  (x=None: centred)
LAB=[(18.95,21.6,'km3',385,560),(19.6,21.6,'ship',600,1080),(22.95,24.95,'m100',560,740),(33.0,34.8,'ok',None,230),(35.0,37.3,'hi',None,230),(37.75,40.4,'lo',None,230),(48.2,50.0,'full',None,200),(66.6,70.95,'angle',None,170),(76.6,80.2,'cars',None,150),
 (82.9,95.75,'tag',60,140),(87.1,88.15,'piston',None,230),(90.5,91.9,'valve',None,230),(95.95,97.95,'sec',None,190),(122.4,127.4,'ski',None,190),(131.5,136.9,'wind',None,190),(147.6,150.7,'sub',None,1130)]
def paste(f,o,x,y,a=1,k=1):
    if k!=1: w,h=o.size; o=o.resize((max(1,int(w*k)),max(1,int(h*k))),Image.BILINEAR); x+=(w-o.size[0])//2; y+=(h-o.size[1])//2
    if a<1: o=o.copy(); o.putalpha(o.getchannel('A').point(lambda v:int(v*a)))
    f.paste(o,(int(x),int(y)),o)
def frame(i):
    t=i/FPS; p=f'{fd}/{i:05d}.jpg'; p=p if os.path.exists(p) else f'{fd}/{i-i%2:05d}.jpg'; f=Image.open(p).convert('RGB').resize((1080,1920),Image.LANCZOS)
    r=next((q for q in RAIN if q[0]<=t<q[1]),None); f=grade(f,t,r[2] if r else 0,r[3] if r else None)
    if 22.95<=t<24.95:
        d=ImageDraw.Draw(f); g=min(1,(t-22.95)/.45); y1=1148; y0=int(1148-625*g)
        d.line([502,y0,502,y1],fill=(255,210,31),width=10); d.line([462,y1,542,y1],fill=(255,210,31),width=10); d.line([462,y0,542,y0],fill=(255,210,31),width=10)
    for a,b,n,x,y in LAB:
        if a<=t<b: o=im(f'{ld}/{n}.png'); g=min(1,(t-a)/.2); paste(f,o,(1080-o.size[0])//2 if x is None else x,y,min(1,g+.2)*min(1,(b-t)/.12),1+.12*(1-g)**2)
    cur=None
    for q in WI:
        if q['s']-.04<=t: cur=q
        else: break
    if cur and t<(cur['e']+.35 if cur['last'] else 1e9): a=t-cur['s']+.04; paste(f,im(f"{wd}/w{cur['i']}.png"),0,1370,1,1+.07*max(0,1-a/.1))
    return f
if len(sys.argv)>6 and sys.argv[6]=='still': frame(int(float(sys.argv[7])*FPS)).save(sys.argv[8],quality=90); sys.exit()
if len(sys.argv)>6:
    a,b=int(sys.argv[7]),int(sys.argv[8]); p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-c:v','libx264','-threads','1','-crf','20','-preset','fast','-g','48','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
    for i in range(a,b): p.stdin.write(frame(i).tobytes())
    p.stdin.close(); sys.exit(p.wait())
K=8; cut=[N*k//K for k in range(K+1)]; ps=[]; fail=0
for k in range(K):
    ps.append(subprocess.Popen([sys.executable,__file__,fd,wd,ld,wav,f'{out}.{k}.mp4','seg',str(cut[k]),str(cut[k+1])]))
    if len(ps)==4: fail|=any([q.wait() for q in ps]); ps=[]
if fail: sys.exit('segment failed')
open(out+'.txt','w').write(''.join(f"file '{os.path.abspath(out)}.{k}.mp4'\n" for k in range(K)))
subprocess.check_call(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',out+'.txt','-i',wav,'-map','0:v','-map','1:a','-c:v','copy','-af','loudnorm=I=-14:TP=-1.5','-ar','48000','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',out])
for k in range(K): os.remove(f'{out}.{k}.mp4')
os.remove(out+'.txt')
