import json,subprocess,os,sys
from cap import P
os.makedirs('c',exist_ok=True);os.makedirs('seg',exist_ok=True)
sfx={'B':('320',4),'A':('335',0),'E':('320',2),'D':('335',4),'C':('335',5)}
J=[];L=[];t=0;segs=[];k=0
for chip,cap,vis in P:
    d=sum(v[2] for v in vis);ch=[c for c in cap.split('|') if c]
    lead,use=.15,d-.4;tot=sum(len(c)+4 for c in ch) or 1
    if not ch:L.append(['','',d])
    for i,c in enumerate(ch):
        L.append([chip,c,use*(len(c)+4)/tot+(d-use if i==len(ch)-1 else 0)])
    for s,a,n in vis:
        o=f'seg/{k:02d}.mp4';k+=1
        if s in sfx: inp=['-framerate','24','-i',f't/f{s}/%04d.jpg','-ss',str(sfx[s][1]),'-i',f'v/{sfx[s][0]}.mp4'];vf='null';vol=.35
        else: inp=['-ss',str(a),'-i',f'v/{s}.mp4']*1;inp+=['-ss',str(a),'-i',f'v/{s}.mp4'];vf='scale=1080:1920:flags=lanczos,unsharp=5:5:0.5';vol=1
        nf=round(n*24);n=nf/24
        J.append(['ffmpeg','-v','error','-y',*inp,'-filter_complex',f'[0:v]fps=24,{vf},setsar=1,format=yuv420p[v];[1:a]apad,atrim=duration={n},volume={vol},afade=t=in:d=0.12,afade=t=out:st={n-.2}:d=0.2[a]','-map','[v]','-map','[a]','-frames:v',str(nf),'-t',str(n),'-c:v','libx264','-crf','14','-preset','veryfast','-c:a','pcm_s16le',o.replace('mp4','mov')])
        segs.append(o.replace('mp4','mov'))
    t+=d
from concurrent.futures import ThreadPoolExecutor as X
list(X(3).map(lambda c:subprocess.run(c,check=True),J))
json.dump(L,open('c/l.json','w'));open('segs.txt','w').write(''.join(f"file '{s}'\n" for s in segs))
subprocess.run(['node','cap.js'],check=True)
open('caps.txt','w').write(''.join(f"file 'c/{i:02d}.png'\nduration {l[2]:.4f}\n" for i,l in enumerate(L))+f"file 'c/{len(L)-1:02d}.png'\n")
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','segs.txt','-f','concat','-safe','0','-i','caps.txt','-filter_complex',f'[1:v]fps=24,format=rgba[c];[0:v][c]overlay=0:0:eof_action=repeat,fade=t=out:st={t-.6}:d=0.6,format=yuv420p[v];[0:a]loudnorm=I=-18:TP=-1.5,aresample=48000,afade=t=out:st={t-1}:d=1[a]','-map','[v]','-map','[a]','-t',str(t),'-c:v','libx264','-crf','21','-preset','veryfast','-c:a','aac','-b:a','160k','-movflags','+faststart','/home/user/Dhana/derailer_preview.mp4'],check=True)
print('total',t)
