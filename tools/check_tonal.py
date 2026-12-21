#!/usr/bin/env python3
"""Find siren-like sounds in a mix: sustained narrow-band tones whose pitch glides.
usage: python3 tools/check_tonal.py audio/sfx_mix.wav [render/audio_plan.json]"""
import json, sys
import numpy as np, soundfile as sf
from scipy import signal
x, sr = sf.read(sys.argv[1]); x = x.mean(1) if x.ndim > 1 else x
f, t, Z = signal.stft(x, sr, nperseg=4096, noverlap=4096 - 1200)
P = np.abs(Z) ** 2; band = (f > 150) & (f < 5000); Pb = P[band]; fb = f[band]
# tonality = strongest peak relative to its own neighbourhood (+-12 bins, excluding +-2):
# a tone is a narrow spike; broadband noise (rumble, hiss) is not
from scipy.ndimage import median_filter
L = 10 * np.log10(Pb + 1e-20)
loc = median_filter(L, size=(25, 1), mode='nearest')
prom = L - loc
pkf = fb[prom.argmax(0)]; tonal = prom.max(0) + 0.0
tonal[L.max(0) < L.max() - 60] = 0      # ignore near-silence
plan = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {'events': []}
runs, i, n = [], 0, len(t)
while i < n:
    if tonal[i] > 15:
        j = i
        while j < n and tonal[j] > 15: j += 1
        if t[j - 1] - t[i] > 0.5:
            fr = pkf[i:j]; lo, hi = np.percentile(fr, 10), np.percentile(fr, 90)
            if hi / max(1, lo) > 1.15: runs.append((round(t[i], 2), round(t[j - 1] - t[i], 2), int(lo), int(hi)))
        i = j
    else:
        i += 1
for r in runs:
    near = sorted({e['name'] for e in plan['events'] if e['t'] - 0.2 <= r[0] <= e['t'] + e.get('dur', 1.5)})
    print(f'{r[0]:7.2f}s  {r[1]:5.2f}s long  {r[2]}-{r[3]} Hz  {near}')
print(f'{len(runs)} gliding-tone runs')
