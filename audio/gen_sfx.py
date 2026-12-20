#!/usr/bin/env python3
"""
Synthesizes every sound effect of the documentary from the audio plan that the
3D timeline exports (render/audio_plan.json), and mixes them into one stereo
track: audio/sfx_mix.wav (48 kHz).

No recorded samples and no music are used: every sound is generated from
physical models (modal synthesis for metal parts, filtered noise for air,
friction and hydraulics, tonal models for motors). To replace any effect with a
real recording, drop a WAV named after the effect into audio/override/
(e.g. audio/override/brakeClack.wav) and run this script again.

usage: python3 audio/gen_sfx.py [render/audio_plan.json] [audio/sfx_mix.wav]
"""
import json, os, sys
import numpy as np
from scipy import signal
import soundfile as sf

SR = 48000
ROOT = os.path.dirname(os.path.abspath(__file__))
PLAN = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, '..', 'render', 'audio_plan.json')
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'sfx_mix.wav')
OVERRIDE = os.path.join(ROOT, 'override')
rng = np.random.default_rng(20261220)


# ---------------------------------------------------------------- primitives
def tt(dur): return np.arange(int(dur * SR)) / SR
def noise(dur, seed=None):
    r = rng if seed is None else np.random.default_rng(seed)
    return r.standard_normal(int(dur * SR))
def sos_bp(lo, hi, order=2): return signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos')
def sos_lp(f, order=2): return signal.butter(order, f, 'lowpass', fs=SR, output='sos')
def sos_hp(f, order=2): return signal.butter(order, f, 'highpass', fs=SR, output='sos')
def filt(x, sos): return signal.sosfilt(sos, x)
def bp(x, lo, hi, order=2): return filt(x, sos_bp(lo, hi, order))
def lp(x, f, order=2): return filt(x, sos_lp(f, order))
def hp(x, f, order=2): return filt(x, sos_hp(f, order))
def env_ad(n, a, d):
    """attack a seconds, exponential decay with time constant d"""
    t = np.arange(n) / SR
    e = np.exp(-np.maximum(t - a, 0) / d)
    if a > 0: e = np.where(t < a, t / a, e)
    return e
def fade(x, fi=0.01, fo=0.05):
    n = len(x); a = min(n, int(fi * SR)); b = min(n, int(fo * SR))
    if a: x[:a] *= np.linspace(0, 1, a)
    if b: x[-b:] *= np.linspace(1, 0, b)
    return x
def modes(freqs, decays, amps, dur, jitter=0.0, seed=1):
    r = np.random.default_rng(seed); t = tt(dur); out = np.zeros_like(t)
    for f, d, a in zip(freqs, decays, amps):
        f2 = f * (1 + jitter * (r.random() - 0.5))
        out += a * np.exp(-t / d) * np.sin(2 * np.pi * f2 * t + r.random() * 6.28)
    return out
def impulse_noise(dur, decay, lo=200, hi=8000, seed=None):
    x = noise(dur, seed) * env_ad(int(dur * SR), 0.0005, decay)
    return bp(x, lo, min(hi, SR / 2 - 100))
def norm(x, peak=1.0):
    m = np.max(np.abs(x)) + 1e-9; return x / m * peak
def sweep_bp_noise(dur, f0, f1, q=1.5, seed=None):
    """noise through a bandpass whose centre glides f0->f1 (block processed)"""
    x = noise(dur, seed); out = np.zeros_like(x); blk = 512
    zi = None
    for i in range(0, len(x), blk):
        u = i / max(1, len(x) - 1); fc = f0 * (f1 / f0) ** u
        lo, hi = fc / (1 + 0.5 / q), fc * (1 + 0.5 / q)
        sos = sos_bp(max(20, lo), min(SR / 2 - 200, hi))
        if zi is None or zi.shape[0] != sos.shape[0]: zi = np.zeros((sos.shape[0], 2))
        out[i:i + blk], zi = signal.sosfilt(sos, x[i:i + blk], zi=zi)
    return out


# ---------------------------------------------------------------- event models
def s_wirePing(o):
    """single steel wire breaking: sharp snap with a very short metallic ring"""
    f = o.get('f', 1.0)
    x = modes([2150 * f, 3380 * f, 5230 * f, 7410 * f], [0.09, 0.06, 0.04, 0.03], [1, 0.7, 0.5, 0.35], 0.4, 0.02, seed=int(f * 100))
    x += 1.2 * impulse_noise(0.4, 0.004, 1500, 12000)
    return norm(x, 0.5)

def s_ropeCreak(o):
    """irregular fibre/wire creak: sparse random micro-clicks (no steady rate, so no pitch)"""
    dur = o.get('dur', 1.0); n = int(dur * SR); x = np.zeros(n)
    r = np.random.default_rng(int(dur * 1000) + 3); t = 0.0
    while t < dur:
        t += r.exponential(1 / 28.0)
        i = int(t * SR)
        if i < n: x[i] += (0.3 + r.random()) * (1 if r.random() > 0.5 else -1)
    body = filt(x, sos_bp(250, 1200, 1)) + 0.4 * filt(x, sos_bp(1500, 4000, 1))
    body += 0.15 * bp(noise(dur), 300, 1500) * np.abs(lp(noise(dur), 6, 1)) * 20
    e = np.sin(np.linspace(0, np.pi, n)) ** 0.7
    return norm(body * e, 0.55)

def s_ropeSnap(o):
    f = o.get('f', 1.0); dur = 2.2; t = tt(dur)
    crack = impulse_noise(dur, 0.006, 800, 14000) * 1.6
    pitch = np.exp(-t * 1.5)
    twang = np.zeros_like(t)
    for k, a in zip([1, 2, 3, 5], [1, 0.55, 0.35, 0.2]):
        fk = 105 * f * k * (0.92 + 0.08 * pitch)
        twang += a * np.exp(-t / (0.55 / k ** 0.5)) * np.sin(2 * np.pi * np.cumsum(fk) / SR)
    ring = modes([930 * f, 1470 * f, 2330 * f, 3720 * f], [1.1, 0.8, 0.55, 0.35], [0.6, 0.5, 0.35, 0.25], dur, 0.03, seed=7)
    thump = np.exp(-t / 0.12) * np.sin(2 * np.pi * 48 * t)
    return norm(crack + 0.8 * twang + 0.45 * ring + 0.9 * thump, 1.0)

def s_ropeWhip(o):
    dur = 0.6; x = sweep_bp_noise(dur, 300, 3200, 1.2)
    e = np.sin(np.linspace(0, np.pi, len(x))) ** 2
    return norm(x * e, 0.7)

def s_fallWhoosh(o):
    dur = o.get('dur', 2.0); x = sweep_bp_noise(dur, 180, 900, 0.8)
    n = len(x); e = np.minimum(1, np.linspace(0, 4, n)) * np.linspace(1, 0.3, n)
    return norm(x * e, 0.8)

def s_slowRumble(o):
    dur = o.get('dur', 8.0); t = tt(dur)
    x = lp(noise(dur), 110, 3) * 3 + 0.5 * bp(noise(dur), 120, 260)
    drone = 0.25 * np.sin(2 * np.pi * 41 * t + 0.3 * np.sin(2 * np.pi * 0.2 * t)) + 0.15 * np.sin(2 * np.pi * 61.5 * t)
    n = len(t); e = np.minimum(1, t / 0.8) * np.minimum(1, (dur - t) / 1.5)
    return norm((x + drone) * e, 0.6)

def s_govClick(o):
    x = modes([1850, 3120, 4730, 6900], [0.05, 0.035, 0.025, 0.015], [1, 0.8, 0.5, 0.3], 0.4, seed=11)
    x += 0.5 * modes([320, 610], [0.06, 0.04], [1, 0.5], 0.4, seed=12) + 0.4 * impulse_noise(0.4, 0.003, 1500, 12000)
    return norm(x, 0.8)

def s_jawClamp(o):
    x = modes([260, 640, 1130, 2450, 3900], [0.25, 0.18, 0.12, 0.08, 0.05], [1, 0.8, 0.6, 0.4, 0.25], 0.8, 0.02, seed=13)
    x += 0.7 * impulse_noise(0.8, 0.01, 300, 9000)
    return norm(x, 0.9)

def s_leverClack(o):
    x = modes([520, 1330, 2710, 4100], [0.1, 0.07, 0.045, 0.03], [1, 0.7, 0.4, 0.25], 0.5, seed=14) + 0.5 * impulse_noise(0.5, 0.004, 600, 10000)
    return norm(x, 0.75)

def s_wedgeBite(o):
    dur = 1.4; t = tt(dur)
    thump = np.exp(-t / 0.09) * np.sin(2 * np.pi * 68 * t)
    x = modes([180, 430, 960, 1830, 3500, 5200], [0.55, 0.42, 0.3, 0.2, 0.12, 0.07], [0.9, 0.8, 0.7, 0.5, 0.35, 0.2], dur, 0.02, seed=15)
    return norm(1.2 * thump + x + 0.8 * impulse_noise(dur, 0.012, 200, 12000), 1.0)

def s_screech(o):
    """safety-gear wedges sliding on the rail: broadband metal grinding / scraping, no tonal squeal"""
    dur = max(0.4, o.get('dur', 2.5)); t = tt(dur); n = len(t); u = t / dur
    grit = bp(noise(dur), 1500, 9000) * (0.6 + 0.4 * np.abs(lp(noise(dur), 40, 1)) * 12)
    scrape = bp(noise(dur), 300, 1600) * 1.1
    body = lp(noise(dur), 220, 2) * 2.2                        # car frame vibration
    r = np.random.default_rng(9); ticks = np.zeros(n); k = 0.0  # serrations catching (irregular)
    while k < dur:
        k += r.exponential(1 / (30 * (1 - 0.7 * min(1, k / dur))))
        i = int(k * SR)
        if i < n - 400: ticks[i:i + 400] += impulse_noise(400 / SR, 0.002, 800, 8000) * (0.3 + r.random() * 0.5)
    e = np.minimum(1, t / 0.04) * (1 - u) ** 0.5 * np.minimum(1, (dur - t) / 0.15)
    return norm((grit + scrape + body + 0.6 * ticks) * e, 0.85)

def s_heavyStop(o):
    dur = 2.0; t = tt(dur)
    x = np.exp(-t / 0.18) * np.sin(2 * np.pi * 44 * t) * 1.3
    x += modes([92, 165, 312, 590, 1210], [0.8, 0.6, 0.45, 0.3, 0.18], [0.7, 0.6, 0.45, 0.3, 0.2], dur, 0.03, seed=16)
    x += 0.6 * impulse_noise(dur, 0.03, 150, 6000)
    return norm(x, 1.0)

def s_settleRattle(o):
    dur = 1.6; n = int(dur * SR); x = np.zeros(n); r = np.random.default_rng(17); t = 0.02
    while t < dur:
        t += 0.02 + r.random() * 0.12 * (1 + t * 2)
        i = int(t * SR)
        if i < n - 2000:
            c = modes([1200 + r.random() * 2500, 3000 + r.random() * 3000], [0.02, 0.012], [1, 0.5], 0.05, seed=int(t * 1000))
            x[i:i + len(c)] += c * np.exp(-t / 0.6) * (0.4 + r.random())
    x += 0.4 * s_ropeCreak({'dur': dur}) * np.exp(-tt(dur) / 0.5)
    return norm(x, 0.5)

def s_distantThud(o):
    dur = 1.6; t = tt(dur)
    x = np.exp(-t / 0.25) * np.sin(2 * np.pi * 38 * t) + 0.6 * lp(impulse_noise(dur, 0.05, 40, 2000), 300)
    x += 0.3 * modes([120, 240, 410], [0.5, 0.35, 0.25], [1, 0.6, 0.4], dur, seed=18)
    return norm(lp(x, 600), 0.6)

def s_titleHit(o):
    dur = 2.5; t = tt(dur); f = 72 * np.exp(-t * 0.6) + 36
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.9)
    x += 0.25 * lp(noise(dur), 400) * np.exp(-t / 0.6)
    return norm(x * np.minimum(1, t / 0.01), 0.7)

def s_whoosh(o, lo=250, hi=2400, dur=0.9, peak=0.45):
    x = sweep_bp_noise(dur, lo, hi, 1.0); e = np.sin(np.linspace(0, np.pi, len(x))) ** 1.5
    return norm(x * e, peak)

def s_wireStretch(o):
    dur = o.get('dur', 3.0); n = int(dur * SR); x = np.zeros(n); r = np.random.default_rng(19)
    for k in range(5):
        i = int((0.2 + k * dur / 5.5) * SR); p = s_wirePing({'f': 0.6 + r.random() * 0.5}) * 0.25
        x[i:i + len(p)] += p[:max(0, n - i)]
    x += 0.15 * s_ropeCreak({'dur': dur})
    return norm(x, 0.35)

def s_motorStart(o):
    """drive contactor pull-in + brake release thunk (no pitch sweep)"""
    x = modes([1500, 2900, 4400], [0.03, 0.02, 0.012], [1, 0.6, 0.3], 0.6, seed=20) * 0.7
    x += 0.5 * lp(impulse_noise(0.6, 0.04, 60, 1500), 600)
    return norm(x, 0.4)

def s_motorStop(o):
    """contactor drop-out click + mechanical settle (no pitch sweep)"""
    x = modes([1300, 2600, 4100], [0.03, 0.02, 0.012], [1, 0.6, 0.3], 0.6, seed=29) * 0.6
    x += 0.4 * lp(impulse_noise(0.6, 0.08, 50, 1200), 500)
    return norm(x, 0.35)

def s_solenoidHum(o):
    """brake magnet energised: faint low mains hum (100 Hz, almost no harmonics)"""
    dur = o.get('dur', 3.0); t = tt(dur)
    x = np.sin(2 * np.pi * 100 * t) + 0.15 * np.sin(2 * np.pi * 200 * t) + 0.3 * lp(noise(dur), 300, 2)
    return fade(norm(x, 0.08), 0.3, 0.05)

def s_solenoidOff(o):
    x = modes([800, 1900, 3300], [0.04, 0.03, 0.02], [1, 0.6, 0.3], 0.3, seed=21) + 0.3 * impulse_noise(0.3, 0.004, 500, 8000)
    return norm(x, 0.45)

def s_brakeClack(o):
    dur = 1.0; t = tt(dur)
    x = modes([720, 1610, 2930, 4210], [0.12, 0.09, 0.06, 0.04], [1, 0.8, 0.55, 0.35], dur, 0.02, seed=22)
    x += 0.8 * np.exp(-t / 0.05) * np.sin(2 * np.pi * 150 * t) + 0.35 * modes([2410, 2440], [0.4, 0.38], [1, 1], dur, seed=23)
    x += 0.6 * impulse_noise(dur, 0.006, 400, 11000)
    return norm(x, 1.0)

def s_bufferHit(o):
    dur = 1.2; t = tt(dur)
    x = np.exp(-t / 0.14) * np.sin(2 * np.pi * 58 * t) * 1.2 + modes([140, 380, 900], [0.25, 0.15, 0.08], [0.6, 0.4, 0.2], dur, seed=24)
    x += 0.4 * lp(impulse_noise(dur, 0.02, 80, 3000), 1500)
    return norm(x, 0.9)

def s_oilHiss(o):
    dur = o.get('dur', 1.6); t = tt(dur); n = len(t)
    hiss = bp(noise(dur), 1500, 6500) * np.exp(-t / (dur * 0.6))
    gurgle = bp(noise(dur), 120, 500) * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t)) * np.exp(-t / (dur * 0.5))
    return norm(fade(hiss + 0.8 * gurgle, 0.03, 0.2), 0.55)

def s_uiTick(o):
    t = tt(0.12); x = np.sin(2 * np.pi * 1750 * t) * np.exp(-t / 0.018) + 0.4 * np.sin(2 * np.pi * 3500 * t) * np.exp(-t / 0.01)
    return norm(x, 0.25)

def s_rollerPass(o):
    dur = 1.4; t = tt(dur); x = lp(noise(dur), 450, 3) * 2 + 0.3 * bp(noise(dur), 600, 1500)
    e = np.exp(-((t - 0.6) / 0.3) ** 2)
    tick = np.zeros_like(t); i = int(0.6 * SR); c = modes([900, 2100], [0.03, 0.02], [1, 0.5], 0.1, seed=25); tick[i:i + len(c)] += c
    return norm(x * e + 0.5 * tick, 0.45)

def s_flashClick(o):
    x = modes([2600, 4100], [0.012, 0.008], [1, 0.5], 0.08, seed=26) + 0.3 * impulse_noise(0.08, 0.002, 2000, 10000)
    return norm(x, 0.35)

def s_footstep(o):
    dur = 0.35; t = tt(dur); x = lp(impulse_noise(dur, 0.025, 60, 900), 500) * 2 + 0.25 * bp(noise(dur), 2000, 6000) * np.exp(-t / 0.03)
    return norm(x, 0.4)

def s_gaugeClick(o):
    x = modes([3100, 5200, 7600], [0.02, 0.012, 0.008], [1, 0.6, 0.3], 0.1, seed=27)
    return norm(x, 0.35)

def s_latchClick(o):
    x = modes([1400, 2650, 4300], [0.05, 0.03, 0.02], [1, 0.7, 0.4], 0.25, seed=28) + 0.3 * impulse_noise(0.25, 0.004, 800, 9000)
    return norm(x, 0.5)

def s_carArrive(o):
    """car slowing into the landing: low rumble fading out, small settle bump (no sweep)"""
    dur = 1.0; t = tt(dur)
    rum = lp(noise(dur), 300, 3) * np.exp(-t / 0.35) * 1.5
    thump = (t > 0.65) * np.exp(-np.maximum(t - 0.65, 0) / 0.05) * lp(noise(dur), 150, 2) * 3
    return norm(rum + thump, 0.4)

def s_chime(o):
    """single soft arrival 'ding' (bell partials, one note only)"""
    dur = 2.0; t = tt(dur); x = np.zeros_like(t); f0 = 587.3
    for k, a, d in [(1, 1, 1.1), (2.0, 0.3, 0.6), (3.0, 0.12, 0.4), (4.16, 0.08, 0.3)]:
        x += a * np.exp(-t / d) * np.sin(2 * np.pi * f0 * k * t)
    return norm(x * np.minimum(1, t / 0.004), 0.45)

def s_doorOpen(o):
    """door panels rolling on their track + hanger rollers, soft stop (no motor whine sweep)"""
    dur = o.get('dur', 1.5) + 0.4; t = tt(dur); n = len(t)
    u = np.clip(t / (dur - 0.4), 0, 1); spd = np.sin(np.pi * u)
    roll = lp(noise(dur), 600, 2) * 1.4 * spd + 0.12 * bp(noise(dur), 1500, 4500) * spd
    stop = np.zeros(n); i = int((dur - 0.4) * SR); c = s_bufferHit({}) * 0.12; stop[i:i + len(c)] += c[:n - i]
    return norm(roll + stop, 0.5)

EVENTS = {
    'wirePing': s_wirePing, 'ropeCreak': s_ropeCreak, 'ropeSnap': s_ropeSnap, 'ropeWhip': s_ropeWhip,
    'fallWhoosh': s_fallWhoosh, 'slowRumble': s_slowRumble, 'govClick': s_govClick, 'jawClamp': s_jawClamp,
    'leverClack': s_leverClack, 'wedgeBite': s_wedgeBite, 'screech': s_screech, 'heavyStop': s_heavyStop,
    'settleRattle': s_settleRattle, 'distantThud': s_distantThud, 'titleHit': s_titleHit,
    'whooshSoft': lambda o: s_whoosh(o, 300, 2000, 0.8, 0.35), 'cutawayWhoosh': lambda o: s_whoosh(o, 500, 3500, 0.7, 0.35),
    'wireStretch': s_wireStretch, 'motorStart': s_motorStart, 'motorStop': s_motorStop, 'solenoidHum': s_solenoidHum,
    'solenoidOff': s_solenoidOff, 'brakeClack': s_brakeClack, 'bufferHit': s_bufferHit, 'oilHiss': s_oilHiss,
    'uiTick': s_uiTick, 'rollerPass': s_rollerPass, 'flashClick': s_flashClick, 'footstep': s_footstep,
    'gaugeClick': s_gaugeClick, 'latchClick': s_latchClick, 'carArrive': s_carArrive, 'chime': s_chime, 'doorOpen': s_doorOpen,
}
AMBIENCE_EVENTS = {'shaftAmbience', 'mrAmbience', 'pitAmbience', 'studioAmbience', 'lobbyAmbience'}  # covered by room beds
# Only real-world sounds are mixed: these cues are non-diegetic (UI ticks, transition
# whooshes, cinematic title hit, tonal drone, musical wire pings) and are left out.
NON_DIEGETIC = {'uiTick', 'cutawayWhoosh', 'whooshSoft', 'titleHit', 'slowRumble', 'wireStretch'}


# ---------------------------------------------------------------- reverb
def make_ir(rt60, bright, seed, dur=None, early=()):
    dur = dur or rt60 * 1.1; t = tt(dur); r = np.random.default_rng(seed)
    x = r.standard_normal(len(t)) * np.exp(-6.91 * t / rt60)
    x = lp(x, bright, 1)
    for d, g in early:
        i = int(d * SR); x[i] += g
    x[0] = 0; return x / np.sqrt(np.sum(x ** 2))
IRS = {
    'shaft': (make_ir(1.9, 5000, 1, early=[(0.011, 0.6), (0.023, 0.45), (0.041, 0.3)]), make_ir(1.9, 5000, 2, early=[(0.013, 0.55), (0.029, 0.4)])),
    'mr': (make_ir(0.9, 6000, 3, early=[(0.008, 0.5), (0.019, 0.3)]), make_ir(0.9, 6000, 4, early=[(0.009, 0.5)])),
    'lobby': (make_ir(1.1, 4500, 5), make_ir(1.1, 4500, 6)),
    'studio': (make_ir(0.35, 7000, 7), make_ir(0.35, 7000, 8)),
}


# ---------------------------------------------------------------- beds (continuous, automated)
def automation(plan, name, n):
    a = np.array(plan['auto'][name], dtype=float)
    x = np.interp(np.arange(n) / SR * plan['fps'], np.arange(len(a)), a)
    # ~25 ms smoothing to avoid zipper noise at cuts
    return filt(x, sos_lp(6, 1))

def bed_room_shaft(n):
    t = np.arange(n) / SR
    rum = lp(noise(n / SR, 101), 110, 3) * 0.9
    air = bp(noise(n / SR, 102), 250, 1800) * 0.12 * (1 + 0.3 * np.sin(2 * np.pi * 0.07 * t))
    return rum + air
def bed_room_mr(n):
    t = np.arange(n) / SR
    hum = 0.05 * np.sin(2 * np.pi * 50 * t) + 0.035 * np.sin(2 * np.pi * 100 * t) + 0.015 * np.sin(2 * np.pi * 150 * t)
    fan = bp(noise(n / SR, 103), 180, 2500) * 0.12 * (1 + 0.15 * np.sin(2 * np.pi * 23 * t))
    return hum + fan + lp(noise(n / SR, 104), 90) * 0.3
def bed_room_lobby(n):
    return bp(noise(n / SR, 105), 120, 3000) * 0.1 + lp(noise(n / SR, 106), 80) * 0.25
def bed_room_studio(n):
    return lp(noise(n / SR, 107), 200) * 0.12
def bed_motor(n, level, speed):
    """traction machine running: steady low electrical hum (fixed pitch) + bearing/rotor noise.
    speed only changes loudness and noise colour, never pitch."""
    t = np.arange(n) / SR; sp = np.clip(speed, 0, 3) / 3
    hum = 0.18 * np.sin(2 * np.pi * 100 * t) + 0.06 * np.sin(2 * np.pi * 200 * t)
    bearing = bp(noise(n / SR, 108), 200, 1400) * 0.35 * (0.3 + sp)
    rumble = lp(noise(n / SR, 116), 160, 2) * 0.8 * (0.3 + sp)
    return (hum + bearing + rumble) * level

def bed_sheave(n, level, speed):
    """ropes running over the sheave: smooth rolling noise, slow irregular texture (no audio-rate modulation)"""
    tex = 0.7 + 0.3 * np.abs(lp(noise(n / SR, 117), 4, 1)) * 10
    return bp(noise(n / SR, 109), 400, 2500) * np.clip(tex, 0.4, 1.3) * 0.45 * level

def bed_travel(n, level):
    t = np.arange(n) / SR
    x = lp(noise(n / SR, 110), 380, 3) * 1.2 + bp(noise(n / SR, 111), 400, 1400) * 0.25
    return x * level * (1 + 0.15 * np.sin(2 * np.pi * 0.9 * t))
def bed_gov(n, level, speed):
    """governor sheave turning: bearing whirr + flyweight/pawl ticks at a slow, irregular rate.
    No tonal component, so nothing glides in pitch when it speeds up."""
    sp = np.clip(speed, 0, 1.5)
    whirr = bp(noise(n / SR, 113), 250, 2000) * 0.5 * (0.3 + 0.7 * np.clip(sp, 0, 1))
    ticks = np.zeros(n); r = np.random.default_rng(118); i = 0
    click = modes([2300, 3900, 5600], [0.006, 0.004, 0.003], [1, 0.6, 0.3], 0.03, seed=119)
    while i < n:
        rate = 2 + 10 * float(sp[min(i, n - 1)])           # at most ~12 ticks/s: heard as ticks, not a tone
        i += int(SR / rate * (0.75 + 0.5 * r.random()))
        if i < n - len(click): ticks[i:i + len(click)] += click * (0.5 + 0.5 * r.random())
    return (whirr + 0.6 * ticks) * level

def bed_pump(n, level):
    """hydraulic power unit: low steady motor hum + oil flow hiss (fixed pitch)"""
    t = np.arange(n) / SR
    return (0.15 * np.sin(2 * np.pi * 100 * t) + lp(noise(n / SR, 114), 250, 2) * 0.6 + bp(noise(n / SR, 120), 800, 3500) * 0.2) * level

def bed_fall(n, level):
    t = np.arange(n) / SR
    return bp(noise(n / SR, 115), 150, 1100) * (1 + 0.4 * np.sin(2 * np.pi * 0.6 * t)) * level * 1.4


# ---------------------------------------------------------------- main
def main():
    plan = json.load(open(PLAN))
    total = plan['total']; n = int(total * SR) + SR
    L = np.zeros(n); R = np.zeros(n)
    A = {k: automation(plan, k, n) for k in plan['auto']}

    # room beds (each with its own character) + machine beds
    beds = [
        (bed_room_shaft(n) * A['room_shaft'] * 0.10, 'shaft'),
        (bed_room_mr(n) * A['room_mr'] * 0.16, 'mr'),
        (bed_room_lobby(n) * A['room_lobby'] * 0.12, 'lobby'),
        (bed_room_studio(n) * A['room_studio'] * 0.0, 'studio'),  # model studio: no invented room tone
        (bed_motor(n, A['motor'], A['motorSpeed']) * 0.11, 'mr'),
        (bed_sheave(n, A['sheave'], np.maximum(A['motorSpeed'], 0.6)) * 0.10, 'mr'),
        (bed_travel(n, A['travel']) * 0.12, 'shaft'),
        (bed_gov(n, A['gov'], A['govSpeed']) * 0.13, 'mr'),
        (bed_pump(n, A['pump']) * 0.10, 'studio'),
        (bed_fall(n, A['fall']) * 0.16, 'shaft'),
    ]
    BED_GAIN = 2.6  # beds sit ~8 dB higher so quiet scenes are never silent
    for x, _ in beds:
        d = int(0.0007 * SR)  # tiny inter-channel delay for width
        L += x * BED_GAIN; R[d:] += x[:-d] * BED_GAIN

    # which acoustic space is dominant at time t
    def space(t):
        i = min(len(plan['auto']['room_mr']) - 1, int(t * plan['fps']))
        vals = {'shaft': plan['auto']['room_shaft'][i], 'mr': plan['auto']['room_mr'][i], 'lobby': plan['auto']['room_lobby'][i], 'studio': plan['auto']['room_studio'][i]}
        k = max(vals, key=vals.get); return k if vals[k] > 0 else 'shaft'

    wetL = {k: np.zeros(n) for k in IRS}; wetR = {k: np.zeros(n) for k in IRS}
    used = {}
    for ev in plan['events']:
        name = ev['name']
        if name in AMBIENCE_EVENTS or name in NON_DIEGETIC: continue
        ov = os.path.join(OVERRIDE, name + '.wav')
        if os.path.exists(ov):
            x, sr = sf.read(ov, always_2d=True); x = x.mean(axis=1)
            if sr != SR: x = signal.resample_poly(x, SR, sr)
            used[name] = 'override'
        elif name in EVENTS:
            x = EVENTS[name](ev); used[name] = 'synth'
        else:
            print('warning: no model for', name); continue
        g = ev.get('gain', 1.0)
        i0 = int(ev['t'] * SR); i1 = min(n, i0 + len(x)); x = x[:i1 - i0] * g
        pan = ev.get('pan', 0.0)
        L[i0:i1] += x * (1 - max(0, pan)); R[i0:i1] += x * (1 + min(0, pan))
        sp = space(ev['t'])
        wetL[sp][i0:i1] += x; wetR[sp][i0:i1] += x

    for sp, (irl, irr) in IRS.items():
        if np.any(wetL[sp]):
            L += signal.fftconvolve(wetL[sp], irl)[:n] * 0.28
            R += signal.fftconvolve(wetR[sp], irr)[:n] * 0.28
    # gentle high-pass to remove sub-sonic rumble, soft limiter
    L = hp(L, 28, 2); R = hp(R, 28, 2)
    m = max(np.max(np.abs(L)), np.max(np.abs(R)))
    L, R = L / m * 0.89, R / m * 0.89
    L = np.tanh(L * 1.1) / np.tanh(1.1); R = np.tanh(R * 1.1) / np.tanh(1.1)
    st = np.stack([L, R], axis=1)[: int(total * SR)]
    sf.write(OUT, st, SR, subtype='PCM_24')
    print('wrote', OUT, f'{len(st) / SR:.2f}s', '| events:', len(plan['events']), '| models:', sorted(used.items()))


if __name__ == '__main__':
    main()
