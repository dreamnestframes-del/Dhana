#!/usr/bin/env python3
"""Sync a single narration recording to the film and plan the re-timed cut.

    python3 render/sync_voice.py <voice.wav> [max_total_seconds=180]

1. Finds where each of the 18 paragraphs starts and ends in the recording:
   - a reference reading of the Tamil script is synthesised with espeak-ng and aligned to the recording
     with DTW on MFCC features (content-based), and
   - each boundary is snapped to the nearest real pause in the recording.
2. Tightens the voice so it flows continuously: long pauses inside a paragraph are shortened,
   the gap between paragraphs becomes a short breath, leading/trailing silence is removed.
   If the result is still longer than the limit, it is sped up slightly (pitch preserved).
3. Writes audio/voice_synced.wav and timeline/voice_sync.json: each scene's new start/end in the output.
   Each scene's 10 s animation is then stretched/compressed to the length of its paragraph
   (render/capture.mjs --sync, render/sfx.py --sync).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent.parent
LEAD, PARA_GAP, TAIL_MIN = 0.30, 0.42, 1.6   # seconds
SR_OUT = 48000


def pauses(x, sr, step=0.01, rel_db=35, min_len=0.15):
    hop = int(step * sr)
    nf = len(x) // hop
    lvl = 20 * np.log10(np.sqrt(np.mean(x[: nf * hop].reshape(nf, hop) ** 2, axis=1)) + 1e-9)
    sil = lvl < np.percentile(lvl, 90) - rel_db
    runs, i = [], 0
    while i < nf:
        if sil[i]:
            j = i
            while j < nf and sil[j]:
                j += 1
            runs.append((i * step, j * step))
            i = j
        else:
            i += 1
    return [r for r in runs if r[1] - r[0] >= min_len or r[0] == 0 or r[1] >= nf * step - step], nf * step


def dtw_bounds(voice16, paras, tmp):
    import librosa
    sr, hop = 16000, 640
    ref, bounds = [], [0]
    for k, p in enumerate(paras):
        f = tmp / f'esp_{k + 1:02d}.wav'
        subprocess.run(['espeak-ng', '-v', 'ta', '-s', '165', '-w', str(f), p], check=True)
        y, _ = librosa.load(f, sr=sr)
        y, _ = librosa.effects.trim(y, top_db=35)
        ref.append(y)
        bounds.append(bounds[-1] + len(y))

    def feat(y):
        m = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20, hop_length=hop, n_fft=1024)[1:]
        return (m - m.mean(1, keepdims=True)) / (m.std(1, keepdims=True) + 1e-6)

    _, wp = librosa.sequence.dtw(X=feat(np.concatenate(ref)), Y=feat(voice16), metric='cosine')
    wp = wp[::-1]
    out = []
    for b in bounds:
        idx = min(np.searchsorted(wp[:, 0], b // hop), len(wp) - 1)
        out.append(wp[idx, 1] * hop / sr)
    return out


def main():
    src = Path(sys.argv[1])
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else 180.0
    tmp = ROOT / 'output' / 'sync_tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    T = json.loads((ROOT / 'timeline' / 'timeline.json').read_text())
    paras = [s['narration'] for s in T['scenes']]
    N = len(paras)

    # decode (also repairs broken WAV headers)
    fixed = tmp / 'voice_mono.wav'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(src), '-ac', '1', '-ar', str(SR_OUT), '-c:a', 'pcm_s16le', str(fixed)], check=True)
    sr, x = wavfile.read(fixed)
    x = x.astype(np.float64) / 32768
    runs, dur = pauses(x, sr)
    sp0 = runs[0][1] if runs and runs[0][0] == 0 else 0.0
    sp1 = runs[-1][0] if runs and runs[-1][1] >= dur - 0.02 else dur
    inner = [r for r in runs if r[0] > sp0 and r[1] < sp1]

    v16 = tmp / 'voice16.wav'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(fixed), '-ar', '16000', str(v16)], check=True)
    import librosa
    y16, _ = librosa.load(v16, sr=16000)
    db = dtw_bounds(y16, paras, tmp)

    # snap each internal boundary to the pause nearest to the DTW estimate (prefer longer pauses)
    cuts = []
    for k in range(1, N):
        est = db[k]
        best = min(inner, key=lambda r: abs((r[0] + r[1]) / 2 - est) - 0.6 * (r[1] - r[0]))
        if abs((best[0] + best[1]) / 2 - est) > 1.5:
            print(f'WARNING: boundary {k}/{k + 1}: no pause near {est:.2f} s (nearest {best})')
        cuts.append(best)
    segs = []
    prev_end = sp0
    for k in range(N):
        end = cuts[k][0] if k < N - 1 else sp1
        segs.append((prev_end, end))
        if k < N - 1:
            prev_end = cuts[k][1]
    for k, (a, b) in enumerate(segs):
        print(f'paragraph {k + 1:2d}: {a:7.2f} - {b:7.2f}  ({b - a:5.2f} s)')
    if any(b <= a for a, b in segs):
        sys.exit('alignment failed (empty paragraph)')

    # tighten pauses inside paragraphs
    def shrink(p):
        return p if p < 0.18 else min(p, 0.12 + 0.28 * (p - 0.12))

    def build(tempo):
        pieces, scene_spans, t = [np.zeros(int(LEAD * sr))], [], LEAD
        for k, (a, b) in enumerate(segs):
            inn = [r for r in inner if r[0] >= a and r[1] <= b]
            pos, chunk = a, []
            for r0, r1 in inn:
                chunk.append(x[int(pos * sr): int(r0 * sr)])
                chunk.append(np.zeros(int(shrink(r1 - r0) * sr)))
                pos = r1
            chunk.append(x[int(pos * sr): int(b * sr)])
            y = np.concatenate(chunk)
            pieces.append(y)
            s0 = t
            t += len(y) / sr / tempo
            scene_spans.append([s0, t])
            gap = PARA_GAP if k < N - 1 else 0.0
            pieces.append(np.zeros(int(gap * sr)))
            t += gap / tempo
        return pieces, scene_spans, t

    tempo = 1.0
    pieces, spans, t_end = build(tempo)
    if t_end + TAIL_MIN > limit:
        speech = t_end - LEAD
        tempo = speech / (limit - 0.05 - TAIL_MIN - LEAD)
        pieces, spans, t_end = build(tempo)
    total = min(limit, round(t_end + TAIL_MIN + 0.5) if t_end + TAIL_MIN + 0.5 <= limit else limit)
    total = max(total, t_end + TAIL_MIN)
    total = min(total, limit)
    total = float(np.floor(total * 30) / 30)  # whole frames

    y = np.concatenate(pieces)
    raw = tmp / 'voice_tight.wav'
    wavfile.write(raw, sr, (np.clip(y, -1, 1) * 32767).astype(np.int16))
    out_wav = ROOT / 'audio' / 'voice_synced.wav'
    af = (f'atempo={tempo:.5f},' if tempo > 1.0001 else '') + f'apad,atrim=0:{total:.3f},loudnorm=I=-16:TP=-1.5:LRA=7'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(raw), '-af', af, '-ar', str(SR_OUT), '-ac', '2', str(out_wav)], check=True)

    # scene boundaries in the output: midpoints of the breaths between paragraphs
    scenes = []
    for k in range(N):
        o0 = 0.0 if k == 0 else (spans[k - 1][1] + spans[k][0]) / 2
        o1 = total if k == N - 1 else (spans[k][1] + spans[k + 1][0]) / 2
        scenes.append({'k': k + 1, 'o0': round(o0, 4), 'o1': round(o1, 4), 'speech': [round(spans[k][0], 3), round(spans[k][1], 3)]})
    plan = {'source': src.name, 'tempo': round(tempo, 5), 'total': total, 'fps': 30, 'frames': int(round(total * 30)),
            'sceneLen': T['sceneLen'], 'scenes': scenes, 'original_paragraphs': [[round(a, 3), round(b, 3)] for a, b in segs]}
    (ROOT / 'timeline' / 'voice_sync.json').write_text(json.dumps(plan, indent=2, ensure_ascii=False) + '\n')
    for s in scenes:
        d = s['o1'] - s['o0']
        print(f"scene {s['k']:2d}: {s['o0']:7.2f} - {s['o1']:7.2f}  ({d:5.2f} s, animation x{10 / d:.2f})")
    print(f'voice tempo x{tempo:.3f}; total {total:.2f} s; wrote {out_wav} and timeline/voice_sync.json')


if __name__ == '__main__':
    main()
