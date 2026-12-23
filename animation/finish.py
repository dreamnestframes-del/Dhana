"""Composite captions + HUD on the frames and mux. usage: finish.py timing.json framesdir overlaysdir mix.wav out.mp4 [still_frame out.jpg]"""
import sys,json,subprocess,os,functools
from PIL import Image
tj,fd,od,wav,out=sys.argv[1:6]; T=json.load(open(tj)); FPS=24; N=int(T['total']*FPS)
im=functools.lru_cache(None)(lambda n:Image.open(f'{od}/{n}.png').convert('RGBA'))
caps=[c for s in T['shots'] for c in s['caps']]; S={s['id']:s for s in T['shots']}
def put(f,o,x,y,a):
    if a<=0: return
    if a<1: o=o.copy(); o.putalpha(o.getchannel('A').point(lambda v:int(v*a)))
    f.paste(o,(x,int(y)),o)
def frame(i):
    t=i/FPS; f=Image.open(f'{fd}/{i:05d}.jpg').resize((1080,1920),Image.LANCZOS)
    sh=next((s for s in T['shots'] if t<s['end']),T['shots'][-1])
    for j,c in enumerate(caps):
        end=caps[j+1][0] if j+1<len(caps) and caps[j+1] in sh['caps'] else sh['end']
        if c in sh['caps'] and c[0]-.05<=t<end-.05: a=min(1,(t-c[0]+.05)/.16+.2); put(f,im(f'cap{j}'),0,1370+24*(1-a)**2,a)
    tt=t-sh['start']
    if sh['id'] in('cutaway','piston'): put(f,im('tag'),70,150,min(1,tt/.3))
    if sh['id']=='approach' and t<S['approach']['caps'][1][0]: put(f,im('v240'),70,150,min(1,tt/.3))
    if sh['id']=='stop': put(f,im(f'v{round(240*max(0,1-tt/2.75)/4)*4}'),70,150,1)
    return f
if len(sys.argv)>6: frame(int(sys.argv[6])).save(sys.argv[7]); sys.exit()
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r',str(FPS),'-i','-','-i',wav,'-af','loudnorm=I=-14:TP=-1.5','-ar','48000','-c:v','libx264','-crf','19','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart','-shortest',out],stdin=subprocess.PIPE)
for i in range(N): p.stdin.write(frame(i).tobytes())
p.stdin.close(); sys.exit(p.wait())
