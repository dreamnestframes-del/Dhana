#!/usr/bin/env python3
"""Synthesise the natural sound bed (no music) from web/timeline.json, then mix with the voice.

    python3 tools/sfx.py            -> audio/sfx.wav, audio/final_mix.wav

All sounds are generated procedurally (filtered noise, resonances, decays); no recorded samples.
Beds per scene: sea waves, rain (+distant thunder), river, wind, deep-sea rumble + bubbles.
Beds sit ~10 dB lower overall, duck by 18 dB while the narrator speaks, and the speech band
(250 Hz-5 kHz) is cut a further 8 dB under the voice so nothing masks the words.
"""
import json, subprocess
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent.parent
SR = 48000
rng = np.random.default_rng(20261221)
TL = json.loads((ROOT / 'web' / 'timeline.json').read_text())
DUR = TL['duration']; N = int(DUR * SR) + SR

def db(x): return 10 ** (x / 20)
def noise(n): return rng.standard_normal(n).astype(np.float32)
def bp(x, lo, hi, order=2): return signal.sosfilt(signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'), x).astype(np.float32)
def lp(x, f, order=2): return signal.sosfilt(signal.butter(order, f, 'lowpass', fs=SR, output='sos'), x).astype(np.float32)
def hp(x, f, order=2): return signal.sosfilt(signal.butter(order, f, 'highpass', fs=SR, output='sos'), x).astype(np.float32)
def smooth_env(n, rate, depth, seed=0):
    k = max(2, int(n / SR * rate) + 3); pts = np.random.default_rng(seed).random(k)
    e = np.interp(np.linspace(0, k - 1, n), np.arange(k), pts)
    return (1 - depth + depth * e).astype(np.float32)
def norm(x): return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)

def sea(n, calm=0.0):
    t = np.arange(n) / SR; out = np.zeros(n, np.float32)
    base = lp(noise(n), 500) * 0.5 + bp(noise(n), 300, 2500) * 0.25
    # breaking waves: swells every ~5-8 s
    env = np.zeros(n, np.float32); pos = 0.0
    while pos < n / SR:
        period = 5.5 + rng.random() * 3; a = 0.6 + rng.random() * 0.4
        i0 = int(pos * SR); L = int(period * SR); tt = np.arange(L) / SR
        w = np.clip(tt / 1.6, 0, 1) ** 1.5 * np.exp(-np.clip(tt - 1.6, 0, None) / 1.4) * a
        env[i0:i0 + L] += w[:max(0, min(L, n - i0))]; pos += period
    wash = bp(noise(n), 400, 6000) * env * (1 - calm * 0.6)
    out = norm(base) * 0.35 * (0.6 + 0.4 * smooth_env(n, 0.3, 0.6, 1)) + norm(wash) * 0.65
    return norm(out)

def rain(n):
    hiss = hp(noise(n), 1500) * 0.6 + bp(noise(n), 400, 1500) * 0.3
    drops = np.zeros(n, np.float32); k = int(n / SR * 160)
    idx = rng.integers(0, n - 2000, k)
    for i in idx:
        L = 300 + rng.integers(0, 500); f = 2500 + rng.random() * 4000; tt = np.arange(L) / SR
        drops[i:i + L] += (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 900) * (0.2 + rng.random() * 0.8)).astype(np.float32)
    return norm(norm(hiss) + 0.35 * norm(drops)) * smooth_env(n, 0.2, 0.25, 2)

def thunder(n, at):
    out = np.zeros(n, np.float32); i0 = int(at * SR); L = int(5.5 * SR); tt = np.arange(L) / SR
    env = (np.clip(tt / 0.25, 0, 1) * np.exp(-tt / 1.6) * (0.7 + 0.3 * np.sin(tt * 7) ** 2)).astype(np.float32)
    s = lp(noise(L), 160, 4) * env
    out[i0:i0 + L] += s[:max(0, min(L, n - i0))]
    return out / (np.max(np.abs(out)) + 1e-9)

def river(n):
    x = bp(noise(n), 250, 3500) * smooth_env(n, 3.0, 0.5, 3) + bp(noise(n), 800, 5000) * smooth_env(n, 7.0, 0.7, 4) * 0.5
    bl = np.zeros(n, np.float32)
    for i in rng.integers(0, n - 4000, int(n / SR * 25)):
        L = 1500 + rng.integers(0, 1500); tt = np.arange(L) / SR; f0 = 500 + rng.random() * 900
        bl[i:i + L] += (np.sin(2 * np.pi * (f0 + 900 * tt / tt[-1]) * tt) * np.exp(-tt * 60) * 0.5).astype(np.float32)
    return norm(norm(x) + 0.3 * norm(bl))

def wind(n):
    x = bp(noise(n), 150, 900) * smooth_env(n, 0.25, 0.8, 5) + bp(noise(n), 900, 2500) * smooth_env(n, 0.4, 0.9, 6) * 0.3
    return norm(x)

def deep(n, vent=1.0):
    rum = lp(noise(n), 90, 4) * (0.7 + 0.3 * smooth_env(n, 0.5, 0.7, 7))
    hum = bp(noise(n), 60, 260) * smooth_env(n, 1.2, 0.6, 8) * vent
    bub = np.zeros(n, np.float32)
    for i in rng.integers(0, n - 6000, int(n / SR * (6 + 10 * vent))):
        L = 2500 + rng.integers(0, 2500); tt = np.arange(L) / SR; f0 = 300 + rng.random() * 700
        bub[i:i + L] += (np.sin(2 * np.pi * f0 * (1 + 2.5 * tt) * tt) * np.exp(-tt * 28) * (0.3 + rng.random() * 0.7)).astype(np.float32)
    return norm(norm(rum) + 0.6 * norm(hum) + 0.25 * norm(bub))

BEDS = {
    # scene id -> list of (bed, dB)
    1: [('sea', -20)], 2: [('sea', -22)], 3: [('sea', -26), ('wind', -26)], 4: [('sea', -23), ('wind', -27)],
    5: [('rain', -21), ('wind', -30)], 6: [('rain', -21), ('wind', -30)], 7: [('rain', -20), ('wind', -26)], 8: [('rain', -19)],
    9: [('river', -24), ('wind', -28)], 10: [('river', -24), ('sea', -27)],
    11: [('deep', -19)], 12: [('deep', -18)], 13: [('deepsoft', -24)], 14: [('deepsoft', -25)],
    15: [('seacalm', -22), ('wind', -32)], 16: [('wind', -24), ('sea', -29), ('rain', -32)], 17: [('deepsoft', -22)], 18: [('seacalm', -21)],
}

def main():
    n = N
    beds = {'sea': sea(n), 'seacalm': sea(n, 1.0), 'rain': rain(n), 'river': river(n), 'wind': wind(n), 'deep': deep(n, 1.0), 'deepsoft': deep(n, 0.15)}
    gains = {k: np.zeros(n, np.float32) for k in beds}
    X = 0.5
    for sc in TL['scenes']:
        a, b = sc['start'], sc['end']
        for name, g in BEDS[sc['id']]:
            t = np.arange(n) / SR
            w = np.clip((t - (a - X / 2)) / X, 0, 1) * np.clip(((b + X / 2) - t) / X, 0, 1)
            if sc['id'] == 1: w = np.where(t < a + 0.01, 1.0, w) * np.clip(t / 0.8, 0, 1)
            if sc['id'] == 18: w = np.where(t > b - 0.01, np.clip((DUR + 0.3 - t) / 1.5, 0, 1), w)
            gains[name] = np.maximum(gains[name], (w * db(g)).astype(np.float32))
    mix = sum(beds[k] * gains[k] for k in beds)
    # thunder (distant) in storm scenes
    s5 = TL['scenes'][4]; s7 = TL['scenes'][6]
    mix += thunder(n, s5['start'] + 0.3) * db(-30) + thunder(n, s7['start'] + 1.2) * db(-32)
    mix *= db(-10)  # whole bed well below the narration
    # ducking under the voice
    t = np.arange(n) / SR; act = np.zeros(n, np.float32)
    for sc in TL['scenes']:
        a, b = sc['voiceStart'] - 0.2, sc['voiceEnd'] + 0.25
        act = np.maximum(act, np.clip((t - a) / 0.3, 0, 1) * np.clip((b - t) / 0.4, 0, 1))
    duck = 1 - (1 - db(-18)) * act
    mid = bp(mix, 250, 5000, 2)                      # speech band of the bed
    mix = mix - mid * (1 - db(-8)) * act             # carve it out under the voice
    mix = lp(mix * duck, 12000)
    mix = mix[:int(DUR * SR)]
    wavfile.write(ROOT / 'audio' / 'sfx.wav', SR, (np.clip(mix, -1, 1) * 32767).astype(np.int16))
    # final mix: voice + sfx, loudness normalised
    out = ROOT / 'audio' / 'final_mix.wav'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(ROOT / 'audio' / 'voice_synced.wav'), '-i', str(ROOT / 'audio' / 'sfx.wav'),
                    '-filter_complex', '[0]loudnorm=I=-15:TP=-2:LRA=7,aresample=48000,apad[v];[1]aresample=48000[s];[v][s]amix=inputs=2:normalize=0:duration=longest,'
                    f'atrim=0:{DUR:.3f},alimiter=limit=0.89:level=false[o]', '-map', '[o]', '-ac', '2', str(out)], check=True)
    print('wrote', out)

if __name__ == '__main__':
    main()
