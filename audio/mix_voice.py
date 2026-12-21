#!/usr/bin/env python3
"""
Voice + SFX mix with clear-speech ducking.

While the narrator speaks, everything else is turned down:
  background beds (shaft / machine-room / motor / travel rumble)  -18 dB
  action sounds (rope snap, clicks, brake, wedge bite ...)          -10 dB
Loud hits that land on a word are additionally held 12 dB under the voice.
Between paragraphs and after the last line they come back up smoothly.
The voice gets only a 70 Hz high-pass and a gentle de-esser (sharp 's' peaks
-6 dB at most); no compression, no EQ colour, so it never sounds like a radio.

usage: python3 audio/mix_voice.py audio/sfx_mix audio/voice_aligned.wav audio/mix_voice_raw.wav [--stems]
       (first argument = stem prefix written by gen_sfx.py: <prefix>_beds.wav, <prefix>_events.wav)
"""
import sys
import numpy as np, soundfile as sf
from scipy import signal
from scipy.ndimage import maximum_filter1d

SR = 48000
BED_DUCK_DB, EVT_DUCK_DB = 18.0, 10.0
KEEP_UNDER_DB = 12.0             # loud hits under a spoken word stay >= 12 dB below the voice
VOICE_OVER_SFX_DB = 9.0          # voice level relative to the un-ducked SFX loudness (RMS)


def env_follow(active, sr, attack, release):
    """smooth 0/1 activity into a gain-control curve (one-pole, separate attack/release)"""
    a_up = np.exp(-1 / (attack * sr)); a_dn = np.exp(-1 / (release * sr))
    y = np.zeros_like(active, dtype=float); v = float(active[0])
    for i, x in enumerate(active):
        c = a_up if x > v else a_dn
        v = c * v + (1 - c) * x; y[i] = v
    return y


def deess(v, split=5000.0, thresh_db=-14.0, max_cut_db=6.0):
    """gentle de-esser: only when the 5 kHz+ band is strong relative to the whole voice
    (sharp 'ஸ்' / 's' / 'ச' peaks) is that band turned down, by at most 6 dB.
    Complementary split (low = v - high) so nothing else in the voice changes."""
    hi = signal.sosfiltfilt(signal.butter(4, split, 'highpass', fs=SR, output='sos'), v)
    lo = v - hi
    w = int(0.005 * SR); k = np.ones(w) / w
    eh = np.sqrt(np.convolve(hi ** 2, k, 'same') + 1e-12); ef = np.sqrt(np.convolve(v ** 2, k, 'same') + 1e-12)
    over = np.clip(20 * np.log10(eh / ef) - thresh_db, 0, None)
    cut = np.minimum(over * 0.7, max_cut_db)
    cut = signal.sosfiltfilt(signal.butter(1, 40, 'lowpass', fs=SR, output='sos'), cut)  # smooth gain moves
    return lo + hi * 10 ** (-np.clip(cut, 0, max_cut_db) / 20)


def keep_under(sfx, vv, ctl, hop, margin_db=KEEP_UNDER_DB):
    """second safeguard for loud action sounds (snap, impact, screech) that land on a word:
    while the narrator speaks, the (already ducked) SFX is held at least margin_db below the
    voice's current level. 30 ms look-ahead, 0.25 s release; outside speech nothing changes."""
    n = len(vv); m = n // hop
    r = lambda x: 20 * np.log10(np.sqrt((x[: m * hop].reshape(m, hop, -1) ** 2).mean((1, 2))) + 1e-9)
    vdb = maximum_filter1d(r(vv[:, None]), 13)          # voice level over +-60 ms (bridges only tiny gaps)
    on = ctl[::hop][:m] > 0.5
    lvl = np.median(vdb[on]) if on.any() else vdb.max()
    vdb = np.maximum(vdb, lvl - 8)                       # in a syllable gap judge against the normal speaking level
    sdb = r(sfx)
    need = np.clip(sdb - (vdb - margin_db), 0, 20) * on   # at most 20 dB extra
    need = maximum_filter1d(need, 7, origin=-3)          # look ahead 30 ms so the cut lands before the hit
    a = np.exp(-1 / (0.25 * 100)); y = np.zeros(m); g = 0.0
    for i in range(m):
        g = need[i] if need[i] > g else a * g + (1 - a) * need[i]; y[i] = g
    cut = np.interp(np.arange(n) / hop, np.arange(m), y)
    return sfx * 10 ** (-cut / 20)[:, None]


def main():
    prefix, vpath, out = sys.argv[1], sys.argv[2], sys.argv[3]
    beds, sr = sf.read(prefix + '_beds.wav'); evts, _ = sf.read(prefix + '_events.wav')
    v, srv = sf.read(vpath); v = v.mean(1) if v.ndim > 1 else v
    if srv != SR: v = signal.resample_poly(v, SR, srv)
    n = len(beds); v = np.pad(v, (0, max(0, n - len(v))))[:n]
    v = signal.sosfilt(signal.butter(2, 70, 'highpass', fs=SR, output='sos'), v)
    v = deess(v)

    # voice activity at 10 ms resolution, holding through the short pauses between words
    hop = int(0.01 * SR); m = n // hop
    db = 20 * np.log10(np.sqrt((v[: m * hop].reshape(m, hop) ** 2).mean(1)) + 1e-9)
    act = (db > np.percentile(db, 95) - 32).astype(float)
    hold = int(0.45 / 0.01)                 # bridge gaps shorter than 0.45 s
    idx = np.flatnonzero(act)
    for a, b in zip(idx[:-1], idx[1:]):
        if 1 < b - a <= hold: act[a:b] = 1
    look = int(0.2 / 0.01)                  # start ducking 200 ms before the first syllable
    act = np.maximum(act, np.concatenate([act[look:], np.zeros(look)]))
    ctl = env_follow(act, 100, attack=0.08, release=0.6)
    ctl = np.interp(np.arange(n) / hop, np.arange(m), ctl)

    gb = 10 ** (-BED_DUCK_DB * ctl / 20)[:, None]; ge = 10 ** (-EVT_DUCK_DB * ctl / 20)[:, None]
    sfx = beds * gb + evts * ge

    # voice level: VOICE_OVER_SFX_DB above the (un-ducked) SFX speech-time level
    rms = lambda x: np.sqrt(np.mean(x ** 2) + 1e-12)
    sp = np.pad(act.repeat(hop), (0, max(0, n - m * hop)), mode="edge")[:n] > 0.5
    ref = rms((beds + evts)[sp]) if sp.any() else rms(beds + evts)
    vg = ref * 10 ** (VOICE_OVER_SFX_DB / 20) / rms(v[sp])
    vv = v * vg
    sfx = keep_under(sfx, vv, ctl, hop)
    mix = sfx + vv[:, None]
    g = 0.89 / np.max(np.abs(mix)); mix *= g
    sf.write(out, mix, SR, subtype='PCM_24')
    if '--stems' in sys.argv:              # for checking: the two parts exactly as they sit in the mix
        sf.write(out[:-4] + '_sfx.wav', sfx * g, SR, subtype='FLOAT'); sf.write(out[:-4] + '_vox.wav', v * vg * g, SR, subtype='FLOAT')
    # report
    s_sp = rms(sfx[sp]); v_sp = rms((v * vg)[sp])
    print(f'speech {sp.mean() * 100:.0f}% of the time · voice is {20 * np.log10(v_sp / s_sp):.1f} dB above the ducked SFX while speaking')


if __name__ == '__main__':
    main()
