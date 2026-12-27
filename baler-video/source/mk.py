import re,subprocess,json,os,wave,numpy as np,sys
from concurrent.futures import ThreadPoolExecutor
from gtts import gTTS
from lines import L
SR=44100
def one(l):
    id,tm,pt,gap,ex,tx=l;tm*=1.07
    f=f"tts/{id}.mp3"
    if not os.path.exists(f): gTTS(tx,lang='ta').save(f)
    subprocess.run(["ffmpeg","-v","error","-y","-i",f,"-af",f"asetrate=24000*{pt},aresample={SR},atempo={tm/pt},silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=stop_periods=-1:stop_duration=0.24:stop_threshold=-42dB,highpass=f=80,equalizer=f=3000:t=q:w=1:g=2.5,acompressor=threshold=-18dB:ratio=3:attack=5:release=80:makeup=2","-ac","1","-ar",str(SR),f"tts/{id}.wav"],check=True)
with ThreadPoolExecutor(4) as p:list(p.map(one,L))
t=.15;T={};A=[]
for id,tm,pt,gap,ex,tx in L:
    a=np.frombuffer(wave.open(f"tts/{id}.wav").readframes(10**8),np.int16)/32768
    T[id]=[round(t,3),round(t+len(a)/SR,3)];A.append((t,a));t+=len(a)/SR+gap
T["end"]=round(t+1.0,3)
o=np.zeros(int((t+1)*SR));
for s,a in A:i=int(s*SR);o[i:i+len(a)]+=a
o*=.9/abs(o).max()
w=wave.open("voice.wav","wb");w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((o*32767).astype(np.int16).tobytes())
json.dump(T,open("r/src/times.json","w"));print(T)
