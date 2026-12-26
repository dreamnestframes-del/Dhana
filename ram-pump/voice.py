"""script.json -> build/voice.wav + build/timing.json.   usage: voice.py model.onnx"""
import sys,json,wave,os,numpy as np
from piper import PiperVoice,SynthesisConfig
v=PiperVoice.load(sys.argv[1]); sr=v.config.sample_rate; os.makedirs('build',exist_ok=True)
LEAD,GAP,TAIL=.18,.12,.3
buf=[];n=0;shots=[]
def add(a):
    global n; buf.append(a.astype('float32')); n+=len(a)
for s in json.load(open('script.json')):
    t0=n/sr; caps=[]; add(np.zeros(int(LEAD*sr)))
    for cap,say in s['lines']:
        a=np.concatenate([x.audio_float_array for x in v.synthesize(say,SynthesisConfig(length_scale=.95))])
        i=np.where(abs(a)>.012)[0]; a=a[max(0,i[0]-400):i[-1]+1200]
        caps.append([n/sr,(n+len(a))/sr,cap]); add(a); add(np.zeros(int(GAP*sr)))
    add(np.zeros(int((1.2 if s['id'] in('hook','end') else TAIL)*sr)))
    shots.append(dict(id=s['id'],start=t0,end=n/sr,caps=caps))
a=np.concatenate(buf); a=a/abs(a).max()*.9
with wave.open('build/voice.wav','wb') as w:
    w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32767).astype('<i2').tobytes())
json.dump(dict(total=n/sr,shots=shots),open('build/timing.json','w'),ensure_ascii=False,indent=1)
for s in shots: print(s['id'],round(s['start'],2),round(s['end']-s['start'],2))
print('total',round(n/sr,2))
