"""Tamil narration -> tts/<id>.wav (Google Translate voice, end silences trimmed)."""
import json,os,sys,time,subprocess
from gtts import gTTS
here=os.path.dirname(os.path.abspath(__file__)); out=sys.argv[1]; os.makedirs(out,exist_ok=True)
for s in json.load(open(here+'/narration.json')):
    f=f"{out}/{s['id']}"
    if not os.path.exists(f+'.mp3'): gTTS(s['text'],lang='ta').save(f+'.mp3'); time.sleep(1)
    z='silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03'
    subprocess.check_call(['ffmpeg','-v','error','-y','-i',f+'.mp3','-af',f'{z},areverse,{z},areverse',f+'.wav'])
