"""frames + captions + labels + sound -> mp4.   usage: finish.py out.mp4 [framesdir] [step]"""
import os,sys,json,subprocess,glob
from PIL import Image,ImageFilter,ImageEnhance
import numpy as np
out=sys.argv[1]; D=sys.argv[2] if len(sys.argv)>2 else 'build/frames'; step=int(sys.argv[3]) if len(sys.argv)>3 else 1
W,H=1080,1920; T=json.load(open('build/timing.json')); LB=json.load(open('build/labels.json')); caps=[c for s in T['shots'] for c in s['caps']]
C=[Image.open(f'build/cap/c{i:02d}.png').convert('RGBA') for i in range(len(caps))]; L={k:Image.open(f'build/cap/l{k}.png').convert('RGBA') for k in(2,8)}
y,x=np.mgrid[0:H,0:W]; vg=np.clip(1.06-.3*(((x/W-.5)/.75)**2+((y/H-.5)/.72)**2),0,1)[...,None].astype('f4')
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(24//step),'-i','-','-i','build/mix.wav','-c:v','libx264','-crf','21','-preset','medium','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-af','loudnorm=I=-15:TP=-1.5','-ar','48000','-movflags','+faststart','-shortest',out],stdin=subprocess.PIPE)
def al(im,a):
    if a>=1: return im
    im=im.copy(); im.putalpha(im.getchannel('A').point(lambda v:int(v*a))); return im
END=float(os.environ.get('END',T['total']))
for f in range(0,int(END*24),step):
    im=Image.open(f'{D}/{f:04d}.png').convert('RGB').resize((W,H),Image.LANCZOS).filter(ImageFilter.UnsharpMask(2.2,70,2)); im=ImageEnhance.Color(im).enhance(1.06)
    im=Image.fromarray((np.asarray(im)*vg).clip(0,255).astype('u1')); t=f/24
    q=LB.get(str(f))
    if q and q[3]>.05:
        l=al(L[q[0]],q[3]); X=min(int(q[1]*W-l.width/2),W-l.width-36); Y=int(q[2]*H)-l.height-46; im.paste(l,(X,Y),l)
    for i,(a,b,_) in enumerate(caps):
        e=min(b+.3,caps[i+1][0]) if i+1<len(caps) else b+.8
        if a-.04<=t<e: k=al(C[i],min(1,(t-a+.08)/.12)); im.paste(k,(0,0),k)
    p.stdin.write(im.tobytes())
p.stdin.close(); p.wait(); print(out,p.returncode)
