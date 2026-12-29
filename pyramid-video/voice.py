"""voice.py <model dir> <outdir> <speed>: Tamil narration, one wav per shot"""
import sys, json, os, numpy as np, soundfile as sf
sys.path.insert(0, sys.argv[1]); from indic_tiny_tts.export.onnx_infer import TinyTTSOnnx
out, sp = sys.argv[2], float(sys.argv[3]); only = sys.argv[4:]; os.makedirs(out, exist_ok=True)
T = TinyTTSOnnx.from_pretrained(sys.argv[1], threads=4); tot = 0; D = {}
for i, s in enumerate(json.load(open(os.path.dirname(os.path.abspath(__file__))+'/script.json'))):
    if only and s['id'][:2] not in only: continue
    w = T.synthesize(s.get('say', s['text']), voice='male', speed=sp, seed=s.get('seed', 11+i)); k = np.nonzero(abs(w) > .012)[0]; w = w[max(0, k[0]-600):k[-1]+2400]
    w = w/abs(w).max()*.85; sf.write(f"{out}/{s['id']}.wav", w, T.sample_rate); D[s['id']] = len(w)/T.sample_rate; print(s['id'], round(D[s['id']], 2))
print('TOTAL', sum(D.values()))
