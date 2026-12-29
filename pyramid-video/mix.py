"""mix.py <voice dir> <music.wav> <out.wav> <out.srt>: fit narration to each shot (gentle stretch + sentence pauses), duck music"""
import sys, json, os, re, subprocess, tempfile, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
from scipy.ndimage import uniform_filter1d as uf
vd, mu, out, srt = sys.argv[1:5]; H = os.path.dirname(os.path.abspath(__file__)); S = json.load(open(H+'/script.json')); D = json.load(open(H+'/durations.json')); SR = 44100; X, _ = sf.read(mu); V = np.zeros(len(X)); t0 = 0; cues = []; LEAD, TAIL, TEMPO = .45, .45, .88
for s in S:
    d = D[s['id']]; tmp = tempfile.mktemp('.wav'); L = sf.info(f"{vd}/{s['id']}.wav").duration; tp = max(TEMPO, L/(d-LEAD-TAIL)); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f"{vd}/{s['id']}.wav", '-af', f'rubberband=tempo={tp}:formant=preserved,aresample={SR}', '-ac', '1', tmp], check=True); w, _ = sf.read(tmp); os.remove(tmp)
    sents = [q.strip() for q in re.findall(r'[^.?!]+[.?!]+', s['text'])]; need = d-LEAD-TAIL-len(w)/SR
    h = 441; e = np.array([np.sqrt((w[i:i+h]**2).mean()) for i in range(0, len(w)-h, h)]); q = e < .012; runs = []; a = None
    for i, z in enumerate(np.r_[q, False]):
        if z and a is None: a = i
        if not z and a is not None:
            if i-a >= 9 and a > 15 and i < len(q)-15: runs.append((i-a, (a+i)//2*h))
            a = None
    # choose, for every expected sentence end, the silence that lies closest to its text position
    n = np.cumsum([len(x) for x in sents])/sum(map(len, sents)); cut = []
    for f in n[:-1]:
        c = [r for r in runs if r[1] not in cut and r[1] > (cut[-1] if cut else 0)]
        if c: b = min(c, key=lambda r: abs(r[1]/len(w)-f)-r[0]*.0012); cut += [b[1]] if abs(b[1]/len(w)-f) < .14 else []
    gap = min(1.1, max(0, need)/max(1, len(cut)+.6)); lead = LEAD+min(.5, max(0, need-gap*len(cut))/2); y = []; p = 0; pos = t0+lead; seg = []
    for c in cut+[len(w)]:
        g = w[p:c]; i = int(pos*SR); V[i:i+len(g)] += g[:len(V)-i]; seg.append((pos, pos+len(g)/SR)); pos += len(g)/SR+gap; p = c
    print(s['id'], 'tempo %.2f cuts %d/%d gap %.2f end-slack %.2f' % (tp, len(cut), len(sents)-1, gap, t0+d-seg[-1][1]))
    if len(seg) == len(sents): cues += [(a, b, x) for (a, b), x in zip(seg, sents)]
    else:
        a, b = seg[0][0], seg[-1][1]; m = np.r_[0, n]; cues += [(a+(b-a)*m[i], a+(b-a)*m[i+1]-.05, x) for i, x in enumerate(sents)]
    t0 += d
V = sosfilt(butter(2, 75, 'high', fs=SR, output='sos'), V); V += .22*sosfilt(butter(1, [90, 220], 'band', fs=SR, output='sos'), V); V *= .8/np.abs(V).max()
k = int(.02*SR); env = np.sqrt(np.maximum(uf(V**2, k), 0)); act = (env > .02).astype(float); k = int(.5*SR); act = np.clip(uf(act, k)*1.6, 0, 1); X *= (10**((-9-7*act)/20))[:, None]
sf.write(out, np.clip(X*1.5+V[:, None], -.98, .98), SR)
f = lambda t: '%02d:%02d:%02d,%03d' % (t//3600, t//60 % 60, t % 60, t*1000 % 1000); open(srt, 'w').write('\n'.join(f'{i+1}\n{f(a)} --> {f(b)}\n{x}\n' for i, (a, b, x) in enumerate(cues)))
