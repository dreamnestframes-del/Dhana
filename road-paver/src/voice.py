"""Narration -> per-line wavs + timing.json"""
import sys,os,json,subprocess
from concurrent.futures import ThreadPoolExecutor
from gtts import gTTS
from script import LINES
out=sys.argv[1]; os.makedirs(out,exist_ok=True)
TEMPO=1.40; GAP=.09
def one(i):
    mp3=f"{out}/{i:02d}.mp3"; wav=f"{out}/{i:02d}.wav"
    if not os.path.exists(mp3): gTTS(LINES[i][1],lang="ta").save(mp3)
    subprocess.run(["ffmpeg","-v","error","-y","-i",mp3,"-af",
      "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
      f"silenceremove=stop_periods=-1:stop_duration=0.16:stop_threshold=-42dB,atempo={TEMPO}","-ar","44100","-ac","1",wav],check=True)
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",wav]))
with ThreadPoolExecutor(3) as p: D=list(p.map(one,range(len(LINES))))
t=.25; L=[]; S=[]
for i,(s,_) in enumerate(LINES):
    if not S or S[-1]["name"]!=s:
        if S: S[-1]["end"]=round(t-.08,3)
        S.append(dict(name=s,start=round(t-.08,3) if S else 0))
    L.append(dict(i=i,shot=s,start=round(t,3),end=round(t+D[i],3))); t+=D[i]+GAP
S[-1]["end"]=round(t+1.3,3)
json.dump(dict(lines=L,shots=S,total=S[-1]["end"]),open(f"{out}/timing.json","w"),indent=1)
for s in S: print(s["name"],s["start"],round(s["end"]-s["start"],2))
print(t)
