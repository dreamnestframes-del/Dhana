#!/usr/bin/env python3
"""Align the uploaded narration to the 18 paragraphs and build the voice track + scene timeline.

    python3 tools/sync_voice.py audio/voice_in/voice.wav [max_seconds=179]

1. A reference reading of each paragraph is synthesised (Google Translate Tamil TTS) and aligned to the
   recording with DTW on MFCC features, so paragraph boundaries are found from the content, not just pauses.
2. Each boundary is snapped to the nearest real pause.
3. Pauses inside a paragraph are shortened to <= 0.30 s, the gap between paragraphs becomes 0.45 s,
   and if the result is still over the limit it is sped up slightly (pitch preserved).
4. Writes audio/voice_synced.wav and web/timeline.json (scene start/end + a char->time map per paragraph
   so on-screen labels appear when their word is spoken).
"""
import json, os, re, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path
import numpy as np
import librosa
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent.parent
SR = 16000; HOP = 640
LEAD, GAP, MAXPAUSE, TAIL = 0.45, 0.45, 0.30, 1.4

def paragraphs():
    txt = (ROOT / 'script' / 'ELEVENLABS_V3_SINGLE_BOX.txt').read_text()
    paras = [re.sub(r'\[[^\]]+\]\s*', '', p).strip() for p in txt.strip().split('\n\n')]
    return paras

def chunks(text, limit=170):
    parts = re.split(r'(?<=[,.?!])\s+', text); out, cur = [], ''
    for p in parts:
        if len(cur) + len(p) + 1 <= limit: cur = (cur + ' ' + p).strip()
        else:
            if cur: out.append(cur)
            cur = p
    if cur: out.append(cur)
    return out

def tts(text, path):
    if path.exists() and path.stat().st_size > 1000: return
    url = 'https://translate.google.com/translate_tts?ie=UTF-8&tl=ta&client=tw-ob&q=' + urllib.parse.quote(text)
    for i in range(4):
        try:
            path.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30).read()); return
        except Exception as e:
            print('retry', e); time.sleep(2 * (i + 1))
    sys.exit('tts failed')

def feat(y):
    m = librosa.feature.mfcc(y=y, sr=SR, n_mfcc=20, hop_length=HOP, n_fft=1024)[1:]
    return (m - m.mean(1, keepdims=True)) / (m.std(1, keepdims=True) + 1e-6)

def silences(x, sr, thr_db=-38, min_len=0.12):
    hop = int(0.01 * sr); nf = len(x) // hop
    lvl = 20 * np.log10(np.sqrt(np.mean(x[:nf * hop].reshape(nf, hop) ** 2, axis=1)) + 1e-9)
    ref = np.percentile(lvl, 95); sil = lvl < max(thr_db, ref - 40)
    runs, i = [], 0
    while i < nf:
        if sil[i]:
            j = i
            while j < nf and sil[j]: j += 1
            if (j - i) * 0.01 >= min_len or i == 0 or j == nf: runs.append([i * 0.01, j * 0.01])
            i = j
        else: i += 1
    return runs, nf * 0.01

def main():
    src = Path(sys.argv[1]); limit = float(sys.argv[2]) if len(sys.argv) > 2 else 179.0
    paras = paragraphs(); assert len(paras) == 18, len(paras)
    tmp = ROOT / 'audio' / 'ref'; tmp.mkdir(parents=True, exist_ok=True)
    # ---- reference reading
    ref, bounds, charmap_ref = [], [0], []
    for k, p in enumerate(paras):
        cs = chunks(p); ys = []; cm = []; pos = 0; cpos = 0
        for j, c in enumerate(cs):
            f = tmp / f'p{k:02d}_{j}.mp3'; tts(c, f)
            y, _ = librosa.load(f, sr=SR); y, _ = librosa.effects.trim(y, top_db=35)
            ci = p.find(c, cpos); ci = cpos if ci < 0 else ci
            cm.append((ci, pos)); cpos = ci + len(c); pos += len(y); cm.append((cpos, pos)); ys.append(y)
        y = np.concatenate(ys); ref.append(y); bounds.append(bounds[-1] + len(y))
        charmap_ref.append([(ci, bounds[-2] + s) for ci, s in cm])
    R = np.concatenate(ref)
    # ---- recording
    sr0, x0 = wavfile.read(src); x0 = x0.astype(np.float32) / 32768.0
    if x0.ndim > 1: x0 = x0.mean(1)
    V = librosa.resample(x0, orig_sr=sr0, target_sr=SR)
    print(f'ref {len(R)/SR:.1f}s  voice {len(V)/SR:.1f}s')
    _, wp = librosa.sequence.dtw(X=feat(R), Y=feat(V), metric='cosine', subseq=False)
    wp = wp[::-1]
    def r2v(sample):
        idx = min(np.searchsorted(wp[:, 0], sample // HOP), len(wp) - 1)
        return wp[idx, 1] * HOP / SR
    est = [r2v(b) for b in bounds]
    # ---- snap to pauses
    sil, total = silences(x0, sr0)
    mids = [((a + b) / 2, b - a, a, b) for a, b in sil]
    starts = [None] * 18; ends = [None] * 18
    for k in range(1, 18):
        cand = [m for m in mids if abs(m[0] - est[k]) < 1.2]
        if cand:
            best = max(cand, key=lambda m: m[1] - abs(m[0] - est[k]) * 0.25)
            ends[k - 1], starts[k] = best[2], best[3]
        else:
            ends[k - 1] = starts[k] = est[k]
        print(f'boundary {k:2d}: dtw {est[k]:7.2f}  snapped {starts[k]:7.2f}')
    starts[0] = sil[0][1] if sil and sil[0][0] == 0 else 0.0
    ends[17] = sil[-1][0] if sil and sil[-1][1] >= total - 0.02 else total
    # ---- build tightened voice: keep intervals
    keep = []  # (src_a, src_b, para)
    for k in range(18):
        a, b = starts[k], ends[k]
        inner = [(s0, s1) for s0, s1 in sil if s0 > a and s1 < b and s1 - s0 > MAXPAUSE]
        cur = a
        for s0, s1 in inner:
            excess = (s1 - s0) - MAXPAUSE
            keep.append((cur, s0 + MAXPAUSE / 2, k)); cur = s1 - MAXPAUSE / 2
        keep.append((cur, b, k))
    # output timeline (before tempo)
    out_t = LEAD; segs = []; prev_k = 0
    for a, b, k in keep:
        if k != prev_k: out_t += GAP; prev_k = k
        segs.append((a, b, k, out_t)); out_t += b - a
    raw_total = out_t + TAIL
    tempo = max(1.0, raw_total / limit)
    print(f'raw total {raw_total:.2f}s -> tempo {tempo:.4f}')
    # concat audio
    pieces = []; sil_gap = None
    cur_out = 0.0
    y = np.zeros(int((raw_total + 0.1) * sr0), np.float32)
    fade = int(0.008 * sr0)
    for a, b, k, ot in segs:
        seg = x0[int(a * sr0):int(b * sr0)].copy()
        if len(seg) > 2 * fade:
            seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
        i0 = int(ot * sr0); y[i0:i0 + len(seg)] += seg
    tmpw = ROOT / 'audio' / 'voice_tight.wav'
    wavfile.write(tmpw, sr0, (np.clip(y, -1, 1) * 32767).astype(np.int16))
    out = ROOT / 'audio' / 'voice_synced.wav'
    af = f'atempo={tempo:.5f},' if tempo > 1.0005 else ''
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(tmpw), '-af', af + 'aresample=48000', '-ac', '1', str(out)], check=True)
    # ---- map source time -> output time
    def s2o(t):
        for a, b, k, ot in segs:
            if a - 1e-6 <= t <= b + 1e-6: return (ot + (t - a)) / tempo
        # in a removed pause: snap to nearest segment edge
        best = min(segs, key=lambda s: min(abs(t - s[0]), abs(t - s[1])))
        return (best[3] + (0 if abs(t - best[0]) < abs(t - best[1]) else best[1] - best[0])) / tempo
    para_out = []
    for k in range(18):
        ks = [s for s in segs if s[2] == k]
        vs, ve = ks[0][3] / tempo, (ks[-1][3] + ks[-1][1] - ks[-1][0]) / tempo
        cmap = [(ci, round(min(max(s2o(r2v(rs)), vs), ve), 3)) for ci, rs in charmap_ref[k]]
        cmap[0] = (0, round(vs, 3)); cmap[-1] = (len(paras[k]), round(ve, 3))
        para_out.append({'voiceStart': round(vs, 3), 'voiceEnd': round(ve, 3), 'charmap': cmap, 'text': paras[k]})
    dur = raw_total / tempo
    scenes = []
    for k in range(18):
        st = 0.0 if k == 0 else (para_out[k - 1]['voiceEnd'] + para_out[k]['voiceStart']) / 2
        en = dur if k == 17 else (para_out[k]['voiceEnd'] + para_out[k + 1]['voiceStart']) / 2
        scenes.append({'id': k + 1, 'start': round(st, 3), 'end': round(en, 3), **para_out[k]})
    json.dump({'duration': round(dur, 3), 'tempo': tempo, 'scenes': scenes}, open(ROOT / 'web' / 'timeline.json', 'w'), ensure_ascii=False, indent=1)
    print(f'duration {dur:.2f}s')
    for s in scenes: print(f"  {s['id']:2d} {s['start']:7.2f} -> {s['end']:7.2f} ({s['end']-s['start']:5.2f}s) voice {s['voiceStart']:.2f}-{s['voiceEnd']:.2f}  {s['text'][:30]}")

if __name__ == '__main__':
    main()
