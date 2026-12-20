#!/usr/bin/env python3
"""
Fit the documentary to the recorded Tamil voice-over.

Input: the single audio file that Google AI Studio (Gemini TTS, voice Charon)
produced from script/SINGLE_PROMPT_GOOGLE_TTS.txt, i.e. all 19 paragraphs
read in order (1A, 1B, 2 ... 18) with a pause between paragraphs.

What it does
  1. Finds the pauses (energy based) and splits the read into the 19
     paragraphs at the 18 longest pauses (or at --cuts you give by hand).
  2. Removes the gaps: trims silence around each paragraph and shortens any
     internal pause longer than --max-pause.
  3. Lays the paragraphs onto the picture:
       - hook (scene 1): question at 0.3 s, the "இதோ, கயிறு அறுந்துடுச்சு!"
         part right at the rope snap, paragraph 1B when the governor trips;
       - scenes 2-18: each scene lasts as long as its paragraph plus a short
         lead-in and tail, so every scene is re-timed to its voice.
     The total is kept under --max-total (default 179.5 s). If the read is too
     long even with minimal breathing room, the voice is sped up slightly
     (at most 8 %, pitch preserved) and this is reported.
  4. Writes script/voice_timing.json (scene durations + paragraph times; the
     3D timeline reads it automatically) and audio/voice_aligned.wav.

Then re-render the frames and encode (see docs/RENDER_GUIDE.md):
  node render/render_frames.mjs --workers 3 --out render/frames_voice
  render/encode.sh --frames render/frames_voice --voice

usage: python3 tools/sync_voice.py path/to/voice.wav [--cuts 8.1,17.9,...]
"""
import argparse, json, os, subprocess, sys
import numpy as np
import soundfile as sf

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SR = 48000
IDS = ['1A', '1B'] + [str(i) for i in range(2, 19)]
NATURAL = [20] + [9.25] * 16 + [12]          # must match web/src/shots.js SCENE_DUR
T_SNAP, T_GOV = 5.6, 7.8                      # hook: rope snap / governor-trip shot start


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def silences(x, min_len, thresh_db):
    hop = int(0.01 * SR)
    n = len(x) // hop
    rms = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms)
    ref = np.percentile(db, 95)                 # loud speech level
    quiet = db < ref + thresh_db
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


def speech_bounds(x, a, b, gaps):
    """first/last speech instant inside [a, b]"""
    s, e = a, b
    for g0, g1 in gaps:
        if g0 <= s + 0.02 and g1 > s: s = g1
    for g0, g1 in reversed(gaps):
        if g1 >= e - 0.02 and g0 < e: e = g0
    return max(a, s - 0.04), min(b, e + 0.08)


def squeeze(x, a, b, gaps, max_pause, keep):
    """cut [a, b] out of x, shortening internal pauses longer than max_pause to keep"""
    pieces, cur = [], a
    for g0, g1 in gaps:
        if g0 > a and g1 < b and (g1 - g0) > max_pause:
            mid = (g0 + g1) / 2
            pieces.append(x[int(cur * SR): int((g0 + 0.06) * SR)])
            pieces.append(np.zeros(int(max(0.0, keep - 0.12) * SR)))
            cur = g1 - 0.06
    pieces.append(x[int(cur * SR): int(b * SR)])
    y = np.concatenate(pieces)
    f = int(0.008 * SR); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f)
    return y


def longest_internal_gap(y, min_len=0.22):
    g = silences(y, min_len, -32)
    g = [(a, b) for a, b in g if a > 0.3 and b < len(y) / SR - 0.3]
    return max(g, key=lambda p: p[1] - p[0]) if g else None


def atempo(y, f):
    if abs(f - 1) < 1e-3: return y
    p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-',
                        '-af', f'atempo={f:.4f}', '-f', 'f32le', '-'], input=y.astype(np.float32).tobytes(),
                       check=True, capture_output=True)
    return np.frombuffer(p.stdout, dtype=np.float32).astype(np.float64)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('voice')
    ap.add_argument('--cuts', help='comma separated paragraph boundary times (s) in the original file, 18 values')
    ap.add_argument('--min-gap', type=float, default=0.35)
    ap.add_argument('--thresh', type=float, default=-35, help='silence threshold relative to speech level (dB)')
    ap.add_argument('--max-pause', type=float, default=0.55)
    ap.add_argument('--keep-pause', type=float, default=0.40)
    ap.add_argument('--max-total', type=float, default=179.5)
    a = ap.parse_args()

    x = load(a.voice)
    gaps = silences(x, a.min_gap, a.thresh)
    dur = len(x) / SR
    if a.cuts:
        cuts = [float(v) for v in a.cuts.split(',')]
    else:
        inner = [g for g in gaps if g[0] > 0.2 and g[1] < dur - 0.2]
        if len(inner) < 18:
            sys.exit(f'only {len(inner)} pauses found; lower --min-gap / raise --thresh, or pass --cuts')
        cuts = sorted((g0 + g1) / 2 for g0, g1 in sorted(inner, key=lambda g: g[0] - g[1])[:18])
    if len(cuts) != 18: sys.exit('need exactly 18 cut points for 19 paragraphs')
    fine = silences(x, 0.12, a.thresh)
    edges = [0.0] + cuts + [dur]
    paras = []
    for i in range(19):
        s, e = speech_bounds(x, edges[i], edges[i + 1], fine)
        paras.append(squeeze(x, s, e, fine, a.max_pause, a.keep_pause))
    L = [len(p) / SR for p in paras]

    # ---- layout --------------------------------------------------------
    def layout(lead, tail, voice):
        starts = {}
        # hook: split 1A at its longest pause so the snap line lands on the snap
        p1a = voice[0]; g = longest_internal_gap(p1a)
        hook = []
        if g:
            q, s2 = p1a[: int(g[0] * SR) + int(0.05 * SR)], p1a[int(g[1] * SR) - int(0.05 * SR):]
            tq = 0.3; ts = max(T_SNAP - 0.25, tq + len(q) / SR + 0.25)
            hook += [(tq, q), (ts, s2)]; end1a = ts + len(s2) / SR
        else:
            hook.append((0.3, p1a)); end1a = 0.3 + len(p1a) / SR
        t1b = max(end1a + 0.3, T_GOV + 0.2)
        hook.append((t1b, voice[1]))
        starts['1A'] = hook[0][0]; starts['1B'] = t1b
        scene = [max(NATURAL[0], t1b + len(voice[1]) / SR + 1.0)]
        for k in range(2, 19):
            d = lead + len(voice[k]) / SR + tail + (1.6 if k == 18 else 0.0)  # scene 18: doors + chime after the last line
            scene.append(max(6.0, d))
        return scene, hook

    voice, tempo = paras, 1.0
    for lead, tail in [(0.5, 0.6), (0.4, 0.45), (0.3, 0.35), (0.25, 0.25)]:
        scene, hook = layout(lead, tail, voice)
        if sum(scene) <= a.max_total: break
    else:
        need = (sum(scene) - a.max_total) / max(1e-6, sum(L)) + 1.0
        tempo = min(1.08, need + 0.005)
        print(f'voice is long: speeding it up x{tempo:.3f} (pitch preserved)')
        voice = [atempo(p, tempo) for p in paras]
        scene, hook = layout(lead, tail, voice)
        if sum(scene) > a.max_total:
            print(f'WARNING: still {sum(scene):.1f}s > {a.max_total}s; shorten the longest paragraphs and re-record')

    total = sum(scene)
    out = np.zeros(int((total + 0.5) * SR))
    placed = []
    for t, y in hook:
        out[int(t * SR): int(t * SR) + len(y)] += y
    t0 = scene[0]
    starts = {'1A': hook[0][0], '1B': hook[-1][0]}
    for k in range(2, 19):
        t = t0 + lead
        y = voice[k]; out[int(t * SR): int(t * SR) + len(y)] += y
        starts[str(k)] = t; t0 += scene[k - 1]
    out = out[: int(total * SR)]
    out /= max(1e-6, np.max(np.abs(out))) / 0.89
    os.makedirs(os.path.join(ROOT, 'audio'), exist_ok=True)
    sf.write(os.path.join(ROOT, 'audio', 'voice_aligned.wav'), out, SR, subtype='PCM_24')
    lens = {IDS[i]: round(len(voice[i]) / SR, 2) for i in range(19)}
    info = {'source': os.path.basename(a.voice), 'tempo': round(tempo, 4), 'total': round(total, 3),
            'sceneDur': [round(d, 3) for d in scene],
            'paragraphs': [{'id': i, 'start': round(starts[i], 3), 'len': lens[i]} for i in IDS]}
    json.dump(info, open(os.path.join(ROOT, 'script', 'voice_timing.json'), 'w'), ensure_ascii=False, indent=1)
    print(f'total {total:.2f}s  (voice tempo x{tempo:.3f})')
    acc = 0
    for k, d in enumerate(scene):
        print(f'  scene {k + 1:2d}: {acc:7.2f} - {acc + d:7.2f}  ({d:5.2f}s, natural {NATURAL[k]:5.2f}s, x{d / NATURAL[k]:.2f})')
        acc += d
    print('wrote script/voice_timing.json and audio/voice_aligned.wav')


if __name__ == '__main__':
    main()
