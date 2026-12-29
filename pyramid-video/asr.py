import sys, json, os, difflib, re, soundfile as sf, numpy as np
from scipy.signal import resample_poly
def load(p): w, r = sf.read(p); return resample_poly(w, 16000, r).astype(np.float32)
from faster_whisper import WhisperModel
m = WhisperModel(sys.argv[1], device='cpu', compute_type='int8', cpu_threads=4)
for s in json.load(open(os.path.dirname(os.path.abspath(__file__))+'/script.json')):
    if len(sys.argv) > 3 and s['id'][:2] not in sys.argv[3:]: continue
    t = ' '.join(x.text for x in m.transcribe(load(f"{sys.argv[2]}/{s['id']}.wav"), language='ta', beam_size=2, condition_on_previous_text=False)[0])
    f = lambda q: re.sub(r'[^\u0b80-\u0bff]', '', q); print(s['id'], round(difflib.SequenceMatcher(None, f(s['text']), f(t)).ratio(), 2), t, flush=True)
