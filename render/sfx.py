#!/usr/bin/env python3
"""Synthesise the film's sound track (no music, no voice) from timeline/timeline.json.

    python3 render/sfx.py <out.wav>

Every sound is generated procedurally with numpy/scipy (filtered noise, resonators, decaying partials) -
no recorded samples are used. Two layers:
  * beds   - continuous ambience / machine sounds, level set per scene, cross-faded at scene boundaries;
             the mechanical beds (motor, steps, chain, gear, handrail) also follow the escalator speed profile,
             so they spin down when the escalator stops.
  * cues   - one-shot effects placed at [name, sceneTime, dB] from each scene's `sfx` list.
The narration windows (0.25 s - 9.4 s of each scene) are left for the voice: beds are kept low.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import signal

SR = 48000
ROOT = Path(__file__).resolve().parent.parent
rng = np.random.default_rng(20261220)


def db(x):
    return 10 ** (x / 20)


def noise(n, ch=1):
    return rng.standard_normal((n, ch)) if ch > 1 else rng.standard_normal(n)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], btype='band', fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=0)


def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, btype='low', fs=SR, output='sos'), x, axis=0)


def hp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, btype='high', fs=SR, output='sos'), x, axis=0)


def pink(n):
    # Voss-like pink noise via FFT shaping
    X = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    f[0] = f[1]
    X /= np.sqrt(f)
    y = np.fft.irfft(X, n)
    return y / (np.std(y) + 1e-12)


def env_adsr(n, a, r, curve=1.0):
    t = np.arange(n) / SR
    dur = n / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.clip((dur - t) / max(r, 1e-4), 0, 1) ** curve
    return e


def norm(x, peak=1.0):
    m = np.max(np.abs(x)) + 1e-12
    return x / m * peak


def partials(dur, freqs, decays, amps=None, t0jitter=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    amps = amps or [1.0] * len(freqs)
    for f, d, a in zip(freqs, decays, amps):
        y += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / d)
    return y


def click(dur=0.012, bright=4000):
    n = int(dur * SR)
    y = hp(noise(n), bright) * np.exp(-np.arange(n) / SR / (dur / 5))
    return norm(y)


def pan(y, p):
    # p in [-1, 1]; equal-power; y may be mono or per-sample pan array
    p = np.asarray(p)
    a = (p + 1) * np.pi / 4
    return np.stack([y * np.cos(a), y * np.sin(a)], axis=1)


# ------------------------------------------------------------------ one-shot cues
def cue_slide():
    n = int(1.6 * SR)
    e = np.sin(np.linspace(0, np.pi, n)) ** 1.5
    y = bp(noise(n), 300, 2500) * e
    return pan(norm(y), np.linspace(-0.4, 0.4, n))


def cue_rubberRub():
    n = int(1.8 * SR)
    t = np.arange(n) / SR
    jitter = lp(np.abs(noise(n)), 12) * 6
    y = bp(noise(n), 700, 2200) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * t + jitter))
    # faint squeak partial
    f = 1150 + 80 * np.sin(2 * np.pi * 2.3 * t)
    y += 0.25 * np.sin(2 * np.pi * np.cumsum(f) / SR) * (lp(np.abs(noise(n)), 4) * 3).clip(0, 1)
    return pan(norm(y * env_adsr(n, 0.3, 0.5)), 0.25)


def cue_clothRub():
    n = int(1.6 * SR)
    y = bp(noise(n), 1800, 7000) * (lp(np.abs(noise(n)), 9) * 4).clip(0, 1.5)
    return pan(norm(y * env_adsr(n, 0.25, 0.5)), 0.2)


def cue_tug():
    n = int(0.7 * SR)
    t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (90 - 30 * t) * t) * np.exp(-t / 0.08)
    fr = bp(noise(n), 600, 3000) * np.exp(-t / 0.15) * 0.5
    return pan(norm(thump + fr), 0.15)


def cue_brushSweep():
    dur = 6.8
    n = int(dur * SR)
    e = env_adsr(n, 0.6, 1.2)
    grains = np.zeros(n)
    idx = rng.integers(0, n, 9000)
    grains[idx] = rng.standard_normal(len(idx))
    y = hp(grains, 2500) * 0.6 + bp(noise(n), 2500, 9000) * 0.25
    return pan(norm(y * e), np.linspace(-0.7, 0.7, n))


def cue_screw():
    dur = 0.75
    n = int(dur * SR)
    y = np.zeros(n)
    for k in range(7):
        i = int((0.05 + k * 0.09 + rng.uniform(-0.01, 0.01)) * SR)
        c = click(0.01, 3000) * (0.6 + 0.4 * rng.random())
        y[i:i + len(c)] += c[: n - i]
    ring = partials(dur, [2300, 3900], [0.05, 0.03], [0.15, 0.1])
    return pan(norm(y + ring), 0.1)


def cue_metalSeat():
    y = partials(0.9, [1180, 2870, 4730, 6200], [0.18, 0.09, 0.05, 0.03], [1, 0.6, 0.35, 0.2])
    y[: int(0.004 * SR)] += click(0.004, 2000)[: int(0.004 * SR)] * 0.5
    return pan(norm(y), 0.1)


def cue_bristleBend():
    dur = 1.6
    n = int(dur * SR)
    dens = np.linspace(0.2, 1, n) ** 1.5 * env_adsr(n, 0.05, 0.3)
    g = (rng.random(n) < 0.004 * dens) * rng.standard_normal(n)
    y = hp(g, 3000) + 0.15 * bp(noise(n), 3000, 9000) * dens
    return pan(norm(y), 0.0)


def cue_bristleRelease():
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    y = bp(noise(n), 2500, 9000) * np.exp(-t / 0.08)
    g = (rng.random(n) < 0.01 * np.exp(-t / 0.05)) * rng.standard_normal(n)
    return pan(norm(y + hp(g, 3000)), 0.0)


def cue_brushTouch():
    n = int(0.9 * SR)
    e = env_adsr(n, 0.08, 0.35)
    g = (rng.random(n) < 0.006) * rng.standard_normal(n)
    y = bp(noise(n), 2000, 8000) * 0.4 + hp(g, 2500)
    return pan(norm(y * e), 0.3)


def cue_laceSlip():
    n = int(1.0 * SR)
    e = env_adsr(n, 0.1, 0.4)
    y = bp(noise(n), 1200, 5000) * e * (lp(np.abs(noise(n)), 15) * 4).clip(0, 1.5)
    return pan(norm(y), 0.25)


def cue_gaugeIn():
    n = int(0.55 * SR)
    t = np.arange(n) / SR
    y = bp(noise(n), 4000, 10000) * env_adsr(n, 0.05, 0.2) * 0.6
    y += partials(0.55, [5200, 7400], [0.06, 0.04], [0.3, 0.2])
    return pan(norm(y), 0.25)


def cue_panelPress():
    n = int(1.0 * SR)
    t = np.arange(n) / SR
    y = np.sin(2 * np.pi * (140 - 40 * t) * t) * env_adsr(n, 0.12, 0.6) * 0.8
    y += bp(noise(n), 200, 900) * env_adsr(n, 0.15, 0.5) * 0.4
    return pan(norm(y), 0.3)


def cue_switchClick():
    y = np.zeros(int(0.12 * SR))
    c = click(0.008, 1500)
    y[: len(c)] += c
    y += partials(0.12, [3100], [0.015], [0.3])
    return pan(norm(y), 0.35)


def cue_relayClick():
    y = np.zeros(int(0.2 * SR))
    c1, c2 = click(0.006, 1200), click(0.006, 2000) * 0.5
    y[: len(c1)] += c1
    i = int(0.018 * SR)
    y[i:i + len(c2)] += c2
    return pan(norm(y), -0.2)


def cue_buzzer():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    y = signal.square(2 * np.pi * 410 * t) * 0.5 + np.sin(2 * np.pi * 820 * t) * 0.3
    y = lp(y, 2500) * env_adsr(n, 0.02, 0.05)
    return pan(norm(y), -0.2)


def cue_motorSpinDown():
    dur = 2.8
    n = int(dur * SR)
    t = np.arange(n) / SR
    f0 = 50 * (1 - t / dur) ** 1.2 + 4
    ph = 2 * np.pi * np.cumsum(f0) / SR
    y = sum(a * np.sin(k * ph) for k, a in [(1, 1), (2, 0.6), (3, 0.3), (6, 0.15)])
    y += lp(noise(n), 300) * 0.3 * (1 - t / dur)
    return pan(norm(y * (1 - t / dur) ** 1.5), 0.0)


def cue_brake():
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    clunk = np.sin(2 * np.pi * 75 * t) * np.exp(-t / 0.07) + partials(1.2, [640, 1630], [0.12, 0.06], [0.3, 0.15])
    fr = bp(noise(n), 400, 2500) * np.exp(-t / 0.35) * 0.35
    return pan(norm(clunk + fr), 0.0)


def cue_tick():
    y = partials(0.08, [1850, 3700], [0.012, 0.006], [1, 0.3])
    return pan(norm(y), 0.0)


CUES = {k[4:]: v for k, v in globals().items() if k.startswith('cue_')}


# ------------------------------------------------------------------ beds (full length, unit level)
def bed_mall(n, quiet=False):
    base = np.stack([lp(pink(n), 1400), lp(pink(n), 1400)], axis=1)
    # distant murmur: band-passed noise with slow syllabic modulation
    mod = lp(np.abs(noise(n)), 3)
    mod = (mod / mod.max()) ** 2
    murmur = np.stack([bp(noise(n), 250, 1800) * mod, bp(noise(n), 250, 1800) * mod[::-1]], axis=1)
    y = base * 0.5 + murmur * 1.2
    # sparse distant footsteps
    if not quiet:
        for _ in range(int(n / SR * 0.8)):
            i = rng.integers(0, n - SR)
            s = lp(click(0.03, 200), 900) * 0.4
            p = rng.uniform(-0.8, 0.8)
            y[i:i + len(s)] += pan(s, p)
    return y / np.sqrt(np.mean(y ** 2))


def bed_motor(n):
    t = np.arange(n) / SR
    wob = 1 + 0.002 * np.sin(2 * np.pi * 0.3 * t)
    ph = 2 * np.pi * 50 * np.cumsum(wob) / SR
    y = sum(a * np.sin(k * ph) for k, a in [(1, 1.0), (2, 0.7), (3, 0.25), (6, 0.12), (12, 0.04)])
    y = y + lp(noise(n), 250) * 0.6
    y = np.stack([y, np.roll(y, 37)], axis=1)
    return y / np.sqrt(np.mean(y ** 2))


def periodic_hits(n, rate_hz_fn, make_hit):
    # place hits at a speed-dependent rate (cumulative phase)
    y = np.zeros(n)
    ph = np.cumsum(rate_hz_fn) / SR
    k_prev = 0
    idx = np.nonzero(np.diff(np.floor(ph)) > 0)[0]
    for i in idx:
        h = make_hit()
        e = min(n, i + len(h))
        y[i:e] += h[: e - i]
    return y


def bed_steps(n, speed):
    rate = speed / 0.4  # one step passes the comb every 0.4 m
    hit = lambda: lp(click(0.05, 150), 1200) * (0.7 + 0.3 * rng.random())
    y = periodic_hits(n, rate, hit) * 0.8 + bp(noise(n), 150, 900) * 0.25
    y = np.stack([y, np.roll(y, 53)], axis=1)
    return y / (np.sqrt(np.mean(y ** 2)) + 1e-9)


def bed_chain(n, speed):
    rate = speed / (0.4 / 3)  # chain pitch
    hit = lambda: (np.pad(click(0.015, 1500), (0, int(0.06 * SR) - int(0.015 * SR))) * 0.5 + partials(0.06, [2400 + rng.uniform(-200, 200)], [0.012], [0.4]))
    y = periodic_hits(n, rate, hit) + lp(noise(n), 400) * 0.3
    y = np.stack([y, np.roll(y, 71)], axis=1)
    return y / (np.sqrt(np.mean(y ** 2)) + 1e-9)


def bed_gear(n):
    t = np.arange(n) / SR
    y = np.sin(2 * np.pi * 620 * t) * 0.4 + np.sin(2 * np.pi * 1240 * t) * 0.15 + bp(noise(n), 500, 1500) * 0.4
    y = np.stack([y, y], axis=1)
    return y / np.sqrt(np.mean(y ** 2))


def bed_handrail(n):
    y = np.stack([bp(noise(n), 1500, 5000), bp(noise(n), 1500, 5000)], axis=1)
    return y / np.sqrt(np.mean(y ** 2))


MECH = {'motor', 'steps', 'chain', 'gear', 'handrail'}


def main():
    args = [a for a in sys.argv[1:]]
    plan = None
    if '--sync' in args:
        i = args.index('--sync')
        plan = json.loads(Path(args[i + 1]).read_text())
        del args[i:i + 2]
    out = Path(args[0] if args else ROOT / 'audio' / 'sfx_track.wav')
    T = json.loads((ROOT / 'timeline' / 'timeline.json').read_text())
    dur, L, xf = T['duration'], T['sceneLen'], 0.5
    sp = np.array(T['speedProfile'])
    if plan:
        # voice-synced cut: scene k plays its 10 s animation over [o0, o1] of the output
        dur = plan['total']
        for sc, ps in zip(T['scenes'], plan['scenes']):
            sc['start'], sc['end'] = ps['o0'], ps['o1']
            sc['f'] = (ps['o1'] - ps['o0']) / L  # output seconds per animation second
    n = int(dur * SR)
    t = np.arange(n) / SR
    if plan:
        o0 = np.array([s['start'] for s in T['scenes']]); f = np.array([s['f'] for s in T['scenes']])
        k = np.clip(np.searchsorted(o0, t, side='right') - 1, 0, len(o0) - 1)
        tv = k * L + (t - o0[k]) / f[k]
        speed = np.interp(tv, sp[:, 0], sp[:, 1]) / f[k]  # apparent speed on screen
    else:
        speed = np.interp(t, sp[:, 0], sp[:, 1])
    speed_s = lp(speed, 2.0, 1)  # mechanical inertia
    sfac = np.clip(speed_s / 0.5, 0, 1.15)

    names = sorted({k for s in T['scenes'] for k in s['bed']})
    mix = np.zeros((n, 2))
    for name in names:
        # per-scene gain curve with crossfades
        g = np.zeros(n)
        for s in T['scenes']:
            lvl = s['bed'].get(name)
            a = db(lvl) if lvl is not None else 0.0
            i0, i1 = int(s['start'] * SR), int(s['end'] * SR)
            g[i0:i1] = a
        k = int(xf * SR)
        c = np.concatenate([[0.0], np.cumsum(g)])  # centred moving average (fast crossfade)
        lo = np.clip(np.arange(n) - k // 2, 0, n); hi = np.clip(np.arange(n) + k // 2, 0, n)
        g = (c[hi] - c[lo]) / k
        if not g.any():
            continue
        if name == 'mall':
            b = bed_mall(n)
        elif name == 'mallQuiet':
            b = bed_mall(n, quiet=True)
        elif name == 'motor':
            b = bed_motor(n)
        elif name == 'steps':
            b = bed_steps(n, speed_s)
        elif name == 'chain':
            b = bed_chain(n, speed_s)
        elif name == 'gear':
            b = bed_gear(n)
        elif name == 'handrail':
            b = bed_handrail(n)
        else:
            print('unknown bed', name)
            continue
        if name in MECH:
            g = g * sfac
        mix += b * g[:, None]
        print(f'bed {name}')

    duck = np.ones(n)
    for s in T['scenes']:
        for name, lt, gain in s['sfx']:
            t0 = s['start'] + lt * s.get('f', 1.0)
            if name == 'silence':
                # dramatic hush: pull everything down for ~0.9 s around the scene cut
                i0, i1 = int(t0 * SR), int(min(dur, t0 + 1.1) * SR)
                w = np.sin(np.linspace(0, np.pi, i1 - i0)) ** 0.5
                duck[i0:i1] = np.minimum(duck[i0:i1], 1 - 0.75 * w)
                continue
            y = CUES[name]()
            # level by RMS, but cap the crest factor so sparse/clicky cues cannot spike
            ref = max(np.sqrt(np.mean(y ** 2)), np.max(np.abs(y)) / 6) + 1e-9
            y = y / ref * db(gain) * 0.35
            i0 = int(t0 * SR)
            i1 = min(n, i0 + len(y))
            mix[i0:i1] += y[: i1 - i0]
            print(f'cue {name:14s} at {t0:7.2f}s')
    mix *= duck[:, None]
    # gentle overall fade in / out
    f = int(0.6 * SR)
    mix[:f] *= np.linspace(0, 1, f)[:, None]
    mix[-int(1.5 * SR):] *= np.linspace(1, 0, int(1.5 * SR))[:, None]
    peak = np.max(np.abs(mix))
    if peak > 0.89:
        mix *= 0.89 / peak
    out.parent.mkdir(parents=True, exist_ok=True)
    from scipy.io import wavfile
    wavfile.write(out, SR, (mix * 32767).astype(np.int16))
    print(f'wrote {out}  peak {np.max(np.abs(mix)):.3f}  rms {20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12):.1f} dBFS')


if __name__ == '__main__':
    main()
