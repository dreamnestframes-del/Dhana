"""Tamil narration -> build/voice.wav + build/timing.json.  usage: voice.py model.onnx outdir"""
import sys,json,wave,os,numpy as np
from piper import PiperVoice,SynthesisConfig
model,out=sys.argv[1:3]; os.makedirs(out,exist_ok=True)
v=PiperVoice.load(model); sr=v.config.sample_rate
here=os.path.dirname(os.path.abspath(__file__))
LEAD,GAP,TAIL=.25,.18,.45
buf=[];n=0;shots=[]
def add(a):
    global n; buf.append(a); n+=len(a)
for s in json.load(open(here+'/script.json')):
    t0=n/sr; caps=[]; add(np.zeros(int(LEAD*sr)))
    for c,say in zip(s['caps'],s['say']):
        a=np.concatenate([x.audio_float_array for x in v.synthesize(say,SynthesisConfig(length_scale=.95))])
        i=np.where(abs(a)>.012)[0]; a=a[max(0,i[0]-400):i[-1]+1200]
        caps.append([n/sr,(n+len(a))/sr,c]); add(a); add(np.zeros(int(GAP*sr)))
    add(np.zeros(int(TAIL*sr)))
    if s['id']=='outro': add(np.zeros(int(1.3*sr)))
    shots.append(dict(id=s['id'],start=t0,end=n/sr,caps=caps))
a=np.concatenate(buf); a=a/abs(a).max()*.9
with wave.open(out+'/voice.wav','wb') as w:
    w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32767).astype('<i2').tobytes())
json.dump(dict(total=n/sr,shots=shots),open(out+'/timing.json','w'),ensure_ascii=False,indent=1)
for s in shots: print(s['id'],round(s['start'],2),round(s['end']-s['start'],2))
