"""voice_cut.py <recording.wav> <segments.json> <out voice.wav> <out durations.json> <out.srt>
Cut spoken style tags and long silences out of one continuous narration, and time every shot to it.
segments.json: [[start s, end s, ...], ...] speech runs of the recording; G groups them into shots and sentences (runs left out are cut)."""
import sys, json, re, os, numpy as np, soundfile as sf
H = os.path.dirname(os.path.abspath(__file__)); rec, sg, ov, od, os_ = sys.argv[1:6]
G = '''0/1-2|4/5/6/7-8|10/11-14|16-17/18/19/21|22/23-24/25|26/27/28-30/31|32/33/34/35-37|38/39-42/43-44/45|46-48/49-50/51-52/53-54/55-56/57-58|59/60/61-63
|64-67/68-69/70/71/72-73/74|75-76/77/78-81/82-84|85-86/87/88-91|92-93/94-95/96/99-102|103/104/105/106/107|108-110/111-112/113/114/115/116|117-118/119-120/121-124|125-128/129-130/131/132|133-134/135-136|137-138/139/141-142'''.replace('\n', '')
w, SR = sf.read(rec); seg = json.load(open(sg)); S = json.load(open(H+'/script.json')); COMMA, STOP, SHOT, LEAD = .24, .42, .75, .5   # longest pauses kept, s
out = []; pos = 0.; dur = {}; cues = []; runs = []; t_shot = 0.; prev = None
def sil(t): out.append(np.zeros(int(t*SR)))
for s, g in zip(S, G.split('|')):
    sents = [q.strip() for q in re.findall(r'[^.?!]+[.?!]+', s['text'])]; gs = g.split('/'); assert len(sents) == len(gs), (s['id'], len(sents), len(gs))
    for si, (x, r) in enumerate(zip(sents, gs)):
        a, b = (int(q) for q in (r.split('-')*2)[:2]); start = None
        for k in range(a, b+1):
            if k == a: runs.append([x, []])
            p0, p1 = seg[k][0], seg[k][1]; lo = seg[k-1][1] if k else 0; hi = seg[k+1][0] if k+1 < len(seg) else len(w)/SR; c0, c1 = max(p0-.07, (lo+p0)/2), min(p1+.12, (hi+p1)/2)   # keep soft onsets and decays
            real = p0-(prev[1] if prev else 0); gap = LEAD if prev is None else SHOT if (si == 0 and k == a) else min(real, STOP if k == a else COMMA) if prev[0] == k-1 else STOP
            fill = max(0, gap-(p0-c0)-(prev[2]-prev[1] if prev else 0)); sil(fill); pos += int(fill*SR)/SR
            if si == 0 and k == a and prev: d = pos-.25; dur[last] = round(d-t_shot, 2); t_shot += dur[last]
            c = w[int(c0*SR):int(c1*SR)].copy(); f = int(.012*SR); c[:f] *= np.linspace(0, 1, f); c[-f:] *= np.linspace(1, 0, f); out.append(c); start = pos+p0-c0 if start is None else start; runs[-1][1].append((round(pos+p0-c0, 3), round(pos+p1-c0, 3))); pos += len(c)/SR; prev = (k, p1, c1)
        cues.append((start, pos, x))
    last = s['id']
sil(2.6); pos += 2.6; dur[last] = round(pos-t_shot, 2); y = np.concatenate(out); sf.write(ov, y, SR); json.dump(dur, open(od, 'w'), indent=1)
if len(sys.argv) > 6: json.dump(runs, open(sys.argv[6], 'w'), ensure_ascii=False)   # sentences with their speech runs, for captions.py
f = lambda t: '%02d:%02d:%02d,%03d' % (t//3600, t//60 % 60, t % 60, t*1000 % 1000); open(os_, 'w').write('\n'.join(f'{i+1}\n{f(a)} --> {f(b)}\n{x}\n' for i, (a, b, x) in enumerate(cues)))
o = json.load(open(H+'/durations.json')); print('total %.1f s' % sum(dur.values())); print({k[:2]: (v, round((o[k]+.5)/(v+.5), 2)) for k, v in dur.items()})
