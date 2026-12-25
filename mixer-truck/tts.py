"""Tamil narration -> tts/<id>.mp3 (Google Translate voice)."""
import json,os,sys,time
from gtts import gTTS
here=os.path.dirname(os.path.abspath(__file__)); out=sys.argv[1]; os.makedirs(out,exist_ok=True)
for s in json.load(open(here+'/narration.json')):
    f=f"{out}/{s['id']}.mp3"
    if not os.path.exists(f): gTTS(s['text'],lang='ta').save(f); time.sleep(1)
