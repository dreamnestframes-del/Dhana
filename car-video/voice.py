"""தமிழ் குரல் (gTTS): python voice.py <out_dir>  -> <key>.wav, info.json"""
import sys,json,re,pathlib,subprocess,concurrent.futures as cf
import numpy as np, wave
from gtts import gTTS
out=pathlib.Path(sys.argv[1]); out.mkdir(exist_ok=True,parents=True); SR=44100; SPEED=1.14
S=json.load(open(pathlib.Path(__file__).with_name('script.json')))
def say(a):
    k,i,s=a; mp=out/f'{k}_{i}.mp3'
    if not mp.exists(): gTTS(s,lang='ta').save(str(mp))
    raw=subprocess.run(['ffmpeg','-v','error','-i',mp,'-af',f'atempo={SPEED}','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout
    w=np.frombuffer(raw,np.float32); x=np.where(abs(w)>.012)[0]; return (k,i),w[max(0,x[0]-900):x[-1]+2500]
jobs=[(k,i,s.strip()) for k,t in S for i,s in enumerate(re.findall(r'[^.!?]+[.!?]',t))]
with cf.ThreadPoolExecutor(3) as ex: W=dict(ex.map(say,jobs))
info={}
for k,_ in S:
    parts=[];m=[]
    for i in range(sum(j[0]==k for j in jobs)): m.append(sum(map(len,parts))/SR); parts+=[W[k,i],np.zeros(int(.2*SR),np.float32)]
    w=np.concatenate(parts); w=w/abs(w).max()*.85
    with wave.open(str(out/f'{k}.wav'),'wb') as f: f.setnchannels(1);f.setsampwidth(2);f.setframerate(SR);f.writeframes((w*32767).astype('<i2').tobytes())
    info[k]=dict(dur=len(w)/SR,marks=m)
json.dump(info,open(out/'info.json','w'),indent=1); print({k:round(v['dur'],1) for k,v in info.items()},'total',sum(v['dur'] for v in info.values()))
