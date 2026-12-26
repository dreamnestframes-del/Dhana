"""tighten inner pauses, then stretch each line to fill its scene -> continuous speech"""
import json,subprocess,numpy as np
from scipy.io import wavfile
t=json.load(open('timeline.json')); SR=48000
for s in t:
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',f"tts/{s['id']}.wav",'-ar',str(SR),'-ac','1','-f','f32le','-']); x=np.frombuffer(raw,np.float32)
    h=480; e=np.array([np.abs(x[i:i+h]).max() for i in range(0,len(x)-h,h)]); q=e<.012; keep=np.ones(len(x),bool); i=0; cut=0
    while i<len(q):
        if q[i]:
            j=i
            while j<len(q) and q[j]: j+=1
            if j-i>22: a=(i+11)*h; b=(j-11)*h; keep[a:b]=False; cut+=(b-a)/SR
            i=j
        else: i+=1
    y=x[keep]; n=len(y)/SR; slot=(s['f1']-s['f0'])/24; s['lead']=.05; s['speech']=slot-.12; s['tempo']=n/s['speech']
    wavfile.write(f"tts/{s['id']}_c.wav",SR,(y*32767).astype(np.int16)); print(s['id'],'cut %.2f tempo %.3f'%(cut,s['tempo']))
json.dump(t,open('timeline_c.json','w'),ensure_ascii=False,indent=1)
