# Male Tamil narration (Piper ta_IN-google-medium, speaker 35, CC BY-SA 4.0 data: openslr.org/65), one fixed speed.
# usage: voice.py <model.onnx> <out_dir>    needs: pip install piper-tts numpy
import json,os,sys,wave
import numpy as np
from piper_tts import PiperVoice,SynthesisConfig
model,out=sys.argv[1:3];os.makedirs(out,exist_ok=True);v=PiperVoice.load(model)
data=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'narration.json')))
lines=[c['text'] if isinstance(c,dict) else c for c in (data if isinstance(data,list) else data.get('clips',list(data.values())))]
for i,t in enumerate(lines,1):
    x=np.concatenate([c.audio_float_array for c in v.synthesize(t,SynthesisConfig(speaker_id=35,length_scale=1.098))])
    x=np.concatenate([np.zeros(int(.35*22050)),x])
    with wave.open(f'{out}/{i:02}.wav','wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(22050);w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes())
