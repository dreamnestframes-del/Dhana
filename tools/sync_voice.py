#!/usr/bin/env python3
"""
Fit the documentary to the recorded Tamil voice-over (word-level sync).

Input: the single audio file that Google AI Studio (Gemini TTS, voice Charon)
produced from script/SINGLE_PROMPT_GOOGLE_TTS.txt: all 19 paragraphs
(1A, 1B, 2 ... 18) read in order.

Steps
  1. Paragraphs. espeak-ng (Tamil voice) reads the script; MFCC + DTW aligns
     that synthetic read with the real voice; each of the 18 paragraph
     boundaries snaps to the nearest real pause. This does not rely on the
     narrator leaving long gaps. (--pauses-only / --cuts are fallbacks.)
  2. Gaps. Silence around each paragraph is trimmed and every internal pause
     longer than --max-pause is shortened to --keep-pause, so the voice runs
     continuously.
  3. Words. Inside each paragraph a second, local DTW finds when each sync
     phrase of script/sync_anchors.json is spoken (component names such as
     "Governor", "Safety Gear", and the hook's rope snap).
  4. Fit. Paragraphs are laid end to end with a short breath between them
     (scene = lead + paragraph + tail). The voice tempo (pitch preserved,
     rubberband) is chosen as the smallest speed-up that brings the total to
     --max-total (default 179.9 s; never more than 180 s).
  5. Warp. For every scene a monotone piecewise-linear map from picture time
     to voice time is built through the sync points (speed limits applied),
     so labels, arrows and mechanism events land on their words.
  6. Writes script/voice_timing.json (read automatically by the 3D timeline)
     and audio/voice_aligned.wav.

Then re-render and encode (docs/RENDER_GUIDE.md):
  node render/render_frames.mjs --workers 3 --out render/frames_voice
  render/encode.sh --frames render/frames_voice --voice

usage: python3 tools/sync_voice.py path/to/voice.wav
"""
import argparse, json, os, subprocess, sys, tempfile
import numpy as np
import soundfile as sf

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SR = 48000
IDS = ['1A', '1B'] + [str(i) for i in range(2, 19)]
NATURAL = [20] + [9.25] * 16 + [12]          # must match web/src/shots.js SCENE_DUR
SMIN, SMAX = 0.45, 2.6                       # picture speed limits for the warp (voice s per picture s)
FSR = 16000                                  # feature sample rate
HOP = 0.02


# ------------------------------------------------------------------ audio basics
def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def silences(x, min_len, thresh_db, sr=SR):
    hop = int(0.01 * sr)
    n = len(x) // hop
    rms = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms)
    quiet = db < np.percentile(db, 95) + thresh_db
    out, i = [], 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]: j += 1
            if (j - i) * 0.01 >= min_len: out.append((i * 0.01, j * 0.01))
            i = j
        else:
            i += 1
    return out


def speech_bounds(a, b, gaps):
    s, e = a, b
    for g0, g1 in gaps:
        if g0 <= s + 0.02 and g1 > s: s = g1
    for g0, g1 in reversed(gaps):
        if g1 >= e - 0.02 and g0 < e: e = g0
    return max(a, s - 0.04), min(b, e + 0.08)


def squeeze(x, a, b, gaps, max_pause, keep):
    """cut [a, b] out of x, shortening internal pauses > max_pause to keep.
    returns (audio, tmap) with tmap = list of (orig_t, new_t) breakpoints."""
    pieces, tmap, cur, new = [], [(a, 0.0)], a, 0.0
    for g0, g1 in gaps:
        if g0 > a and g1 < b and (g1 - g0) > max_pause:
            seg = x[int(cur * SR): int((g0 + 0.06) * SR)]; pieces.append(seg); new += len(seg) / SR
            tmap.append((g0 + 0.06, new))
            sil = np.zeros(int(max(0.0, keep - 0.12) * SR)); pieces.append(sil); new += len(sil) / SR
            cur = g1 - 0.06; tmap.append((cur, new))
    seg = x[int(cur * SR): int(b * SR)]; pieces.append(seg); new += len(seg) / SR; tmap.append((b, new))
    y = np.concatenate(pieces)
    f = int(0.008 * SR); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f)
    return y, tmap


def remap(t, tmap):
    o = np.array([p[0] for p in tmap]); n = np.array([p[1] for p in tmap])
    return float(np.interp(t, o, n))


def tempo(y, f):
    if abs(f - 1) < 1e-4: return y
    filt = f'rubberband=tempo={f:.5f}:pitchq=quality' if b'rubberband' in subprocess.run(['ffmpeg', '-hide_banner', '-filters'], capture_output=True).stdout else f'atempo={f:.5f}'
    p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', filt, '-f', 'f32le', '-'],
                       input=y.astype(np.float32).tobytes(), check=True, capture_output=True)
    return np.frombuffer(p.stdout, dtype=np.float32).astype(np.float64)


# ------------------------------------------------------------------ espeak + DTW
def espeak(text, d, name):
    import librosa
    f = os.path.join(d, name + '.wav')
    subprocess.run(['espeak-ng', '-v', 'ta', '-s', '150', '-w', f, text], check=True)
    y, _ = librosa.load(f, sr=FSR)
    y, _ = librosa.effects.trim(y, top_db=35)
    return y


def features(y):
    import librosa
    H = int(HOP * FSR)
    m = librosa.feature.mfcc(y=y, sr=FSR, n_mfcc=20, hop_length=H, n_fft=4 * H)[1:]
    m = (m - m.mean(1, keepdims=True)) / (m.std(1, keepdims=True) + 1e-6)
    e = librosa.feature.rms(y=y, hop_length=H, frame_length=4 * H)[0]
    db = 20 * np.log10(e + 1e-6); sil = (db < np.percentile(db, 95) - 35).astype(float)
    return np.vstack([m, 4.0 * (sil - 0.5)[None], librosa.feature.delta(m)])


def dtw_map(ref, real, band):
    import librosa
    _, wp = librosa.sequence.dtw(X=features(ref), Y=features(real), metric='euclidean', global_constraints=True, band_rad=band)
    wp = wp[::-1]
    def f(t_ref):
        fr = int(t_ref / HOP); k = min(len(wp) - 1, np.searchsorted(wp[:, 0], fr))
        js = wp[wp[:, 0] == wp[k, 0], 1]
        return float(js.min()) * HOP
    return f


def text_cuts(x, gaps, paras, search=1.6):
    import librosa
    pieces, bounds, t = [], [], 0.0
    with tempfile.TemporaryDirectory() as d:
        for i, p in enumerate(paras):
            y = espeak(p['text'], d, f'p{i}')
            if i: bounds.append(t + 0.15)
            pieces += [y, np.zeros(int(0.3 * FSR))]; t += (len(y) + int(0.3 * FSR)) / FSR
    real = librosa.resample(x.astype(np.float32), orig_sr=SR, target_sr=FSR)
    m = dtw_map(np.concatenate(pieces), real, 0.12)
    cuts, offs = [], []
    for b in bounds:
        tr = m(b)
        cand = [g for g in gaps if abs((g[0] + g[1]) / 2 - tr) < search]
        if cand:
            g = min(cand, key=lambda g: abs((g[0] + g[1]) / 2 - tr) - 0.6 * (g[1] - g[0]))
            cuts.append((g[0] + g[1]) / 2); offs.append(round((g[0] + g[1]) / 2 - tr, 2))
        else:
            cuts.append(tr); offs.append(None)
    return cuts, offs


def phrase_times(x, s, e, text, phrases, d, tag):
    """when each phrase (in order) starts inside the real paragraph [s, e] (orig seconds)"""
    import librosa
    pos, cur = [], 0
    for ph in phrases:
        k = text.find(ph, cur)
        if k < 0: raise SystemExit(f'sync phrase "{ph}" not found in paragraph {tag}')
        pos.append(k); cur = k + 1
    cutsat = sorted(set([0] + pos + [len(text)]))
    ref, starts, t = [], {}, 0.0
    for i in range(len(cutsat) - 1):
        chunk = text[cutsat[i]:cutsat[i + 1]].strip()
        starts[cutsat[i]] = t
        if not chunk: continue
        y = espeak(chunk, d, f'{tag}_{i}')
        gap = 0.18 if chunk[-1] in '.,!?…:' else 0.04
        ref += [y, np.zeros(int(gap * FSR))]; t += (len(y) + int(gap * FSR)) / FSR
    real = librosa.resample(x[int(s * SR): int(e * SR)].astype(np.float32), orig_sr=SR, target_sr=FSR)
    m = dtw_map(np.concatenate(ref), real, 0.25)
    return [s + m(starts[k] + 0.02) for k in pos]


# ------------------------------------------------------------------ warp
def feasible(anchors, nat_dur, voice_dur):
    """monotone piecewise-linear nat->voice map through anchors, slopes within [SMIN, SMAX]"""
    pts = sorted([(n, v) for n, v in anchors if 0.05 < n < nat_dur - 0.05])
    N = [0.0] + [p[0] for p in pts] + [nat_dur]; Vt = [0.0] + [p[1] for p in pts] + [voice_dur]
    V = list(Vt)
    for _ in range(30):
        for i in range(1, len(N) - 1):   # forward
            dn = N[i] - N[i - 1]; V[i] = min(max(V[i], V[i - 1] + SMIN * dn), V[i - 1] + SMAX * dn)
        for i in range(len(N) - 2, 0, -1):  # backward
            dn = N[i + 1] - N[i]; V[i] = min(max(V[i], V[i + 1] - SMAX * dn), V[i + 1] - SMIN * dn)
    return [[round(n, 4), round(v, 4)] for n, v in zip(N, V)], [round(v - vt, 2) for v, vt in zip(V[1:-1], Vt[1:-1])]


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('voice')
    ap.add_argument('--cuts', help='18 paragraph boundary times (s) in the original file, comma separated')
    ap.add_argument('--pauses-only', action='store_true', help='split at the 18 longest pauses instead of aligning the text')
    ap.add_argument('--thresh', type=float, default=-30, help='silence threshold relative to speech level (dB)')
    ap.add_argument('--max-pause', type=float, default=0.30)
    ap.add_argument('--keep-pause', type=float, default=0.22)
    ap.add_argument('--lead', type=float, default=0.25, help='silence before each paragraph in its scene (s)')
    ap.add_argument('--tail', type=float, default=0.2, help='silence after each paragraph in its scene (s)')
    ap.add_argument('--end-tail', type=float, default=1.5, help='extra time after the last line (doors, chime)')
    ap.add_argument('--max-total', type=float, default=179.9)
    ap.add_argument('--max-tempo', type=float, default=1.2)
    ap.add_argument('--word-lead', type=float, default=0.15, help='a label appears this long before its word')
    a = ap.parse_args()

    paras = json.load(open(os.path.join(ROOT, 'script', 'narration_ta.json')))['paragraphs']
    anchors = json.load(open(os.path.join(ROOT, 'script', 'sync_anchors.json')))
    x = load(a.voice); dur = len(x) / SR

    # 1. paragraphs
    if a.cuts:
        cuts = [float(v) for v in a.cuts.split(',')]
    elif a.pauses_only:
        inner = [g for g in silences(x, 0.35, a.thresh) if g[0] > 0.2 and g[1] < dur - 0.2]
        cuts = sorted((g0 + g1) / 2 for g0, g1 in sorted(inner, key=lambda g: g[0] - g[1])[:18])
    else:
        cuts, offs = text_cuts(x, silences(x, 0.2, -35), paras)
        print('paragraph boundaries (text-aligned; snap offset s):')
        for k, (c, o) in enumerate(zip(cuts, offs)): print(f'  {IDS[k]:>2}|{IDS[k + 1]:<2} {c:7.2f}  ({o})')
    if len(cuts) != 18: sys.exit('need exactly 18 paragraph boundaries')
    edges = [0.0] + cuts + [dur]

    # 2. gaps + 3. words
    fine = silences(x, 0.12, a.thresh)
    P = []  # per paragraph: audio (squeezed, tempo 1), phrase times (squeezed, tempo 1)
    with tempfile.TemporaryDirectory() as d:
        for i, pid in enumerate(IDS):
            s, e = speech_bounds(edges[i], edges[i + 1], fine)
            y, tmap = squeeze(x, s, e, fine, a.max_pause, a.keep_pause)
            P.append({'id': pid, 'y': y, 'orig': (round(s, 3), round(e, 3)), 'tmap': tmap, 'words': {}})
        for sc in range(1, 19):
            lst = anchors.get(str(sc), [])
            if not lst: continue
            if sc == 1:  # phrases may sit in 1A or 1B
                for pi in (0, 1):
                    text = paras[pi]['text']; mine = [(n, ph) for n, ph in lst if ph in text]
                    if not mine: continue
                    s, e = P[pi]['orig']
                    ts = phrase_times(x, s, e, text, [ph for _, ph in mine], d, f's1_{pi}')
                    for (n, ph), t in zip(mine, ts): P[pi]['words'][ph] = remap(t, P[pi]['tmap'])
            else:
                pi = sc; text = paras[pi]['text']; s, e = P[pi]['orig']
                ts = phrase_times(x, s, e, text, [ph for _, ph in lst], d, f's{sc}')
                for (n, ph), t in zip(lst, ts): P[pi]['words'][ph] = remap(t, P[pi]['tmap'])
    L = [len(p['y']) / SR for p in P]
    print(f'voice after gap removal: {sum(L):.1f}s (original read {dur:.1f}s)')

    # 4. fit: total(f) = hook + sum(lead + L/f + tail) + end_tail
    def layout(f):
        q = a.lead + 0.05                    # hook: 1A right away, 1B after a breath
        t1a = q; t1b = t1a + L[0] / f + 0.35
        d1 = t1b + L[1] / f + a.tail + 0.1
        scene = [d1]
        for k in range(2, 19):
            scene.append(a.lead + L[k] / f + a.tail + (a.end_tail if k == 18 else 0.0))
        return scene, t1a, t1b
    lo, hi = 1.0, a.max_tempo
    if sum(layout(1.0)[0]) <= a.max_total: f = 1.0
    else:
        for _ in range(40):
            m = (lo + hi) / 2
            if sum(layout(m)[0]) > a.max_total: lo = m
            else: hi = m
        f = hi
    scene, t1a, t1b = layout(f)
    total = sum(scene)
    if total > 180.0: print(f'WARNING: {total:.1f}s even at tempo x{a.max_tempo}; lower --keep-pause or --lead/--tail')

    # audio
    out = np.zeros(int((total + 0.5) * SR))
    starts = {'1A': t1a, '1B': t1b}; acc = scene[0]
    for k in range(2, 19): starts[str(k)] = acc + a.lead; acc += scene[k - 1]
    for i, p in enumerate(P):
        y = tempo(p['y'], f); t = starts[p['id']]; i0 = int(t * SR)
        out[i0: i0 + len(y)] += y[: max(0, len(out) - i0)]
    out = out[: int(total * SR)]
    out /= max(1e-6, np.max(np.abs(out))) / 0.89
    sf.write(os.path.join(ROOT, 'audio', 'voice_aligned.wav'), out, SR, subtype='PCM_24')

    # 5. warps (scene-local times)
    warps, report = [], []
    for sc in range(1, 19):
        lst = anchors.get(str(sc), [])
        pts = []
        for n, ph in lst:
            if sc == 1:
                pi = 0 if ph in paras[0]['text'] else 1
                v = (t1a if pi == 0 else t1b) + P[pi]['words'][ph] / f
            else:
                v = a.lead + P[sc]['words'][ph] / f
            pts.append((n, v - a.word_lead))
        w, moved = feasible(pts, NATURAL[sc - 1], scene[sc - 1])
        warps.append(w)
        report.append((sc, [(ph, round(v + a.word_lead, 2), mv) for (n, ph), (_, v), mv in zip(lst, pts, moved)]))

    info = {'source': os.path.basename(a.voice), 'tempo': round(f, 4), 'total': round(total, 3),
            'sceneDur': [round(d, 3) for d in scene], 'sceneWarp': warps,
            'paragraphs': [{'id': p['id'], 'start': round(starts[p['id']], 3), 'len': round(L[i] / f, 3),
                            'orig': p['orig']} for i, p in enumerate(P)]}
    json.dump(info, open(os.path.join(ROOT, 'script', 'voice_timing.json'), 'w'), ensure_ascii=False, indent=1)

    print(f'total {total:.2f}s  · voice tempo x{f:.3f} (pitch preserved)')
    acc = 0
    for k, d in enumerate(scene):
        print(f'  scene {k + 1:2d}: {acc:7.2f}-{acc + d:7.2f} ({d:5.2f}s)  ' +
              '  '.join(f'{ph}@{v:.2f}' + (f'[{mv:+.2f}]' if abs(mv) > 0.05 else '') for ph, v, mv in report[k][1]))
        acc += d
    print('[x] = how far a sync point had to move to respect the picture speed limits')
    print('wrote script/voice_timing.json and audio/voice_aligned.wav')


if __name__ == '__main__':
    main()
