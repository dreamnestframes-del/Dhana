#!/usr/bin/env python3
"""Lay your Google-TTS narration clips onto the finished video.

    python3 render/add_voice.py <video.mp4> <voice_dir | single_voice_file> <out.mp4>

Either give a folder with scene_01.mp3 ... scene_18.mp3 (.wav also accepted), one clip per scene, or ONE
audio file with the whole narration (from script/SINGLE_PROMPT_GOOGLE_TTS.txt). A single file is cut into
18 parts at its 17 longest pauses (the pauses between paragraphs). For each part the script:
  1. trims silence at the start and end,
  2. if it is still longer than the scene's narration window (0.25 s -> 9.40 s = 9.15 s), speeds it up
     with ffmpeg atempo (pitch preserved) to fit - and warns if more than 12 % was needed,
  3. places it at (scene - 1) * 10 + 0.25 s.
The video's own sound-effects track is ducked gently under the voice. Video is copied without re-encoding.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

SCENE_LEN, START, MAX_END, N = 10.0, 0.25, 9.40, 18
WINDOW = MAX_END - START


def probe_dur(p):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', str(p)],
                         capture_output=True, text=True, check=True).stdout
    return float(json.loads(out)['format']['duration'])


def split_single(src, tmp):
    """Cut one long narration file into 18 scene clips at its 17 longest pauses."""
    import numpy as np
    from scipy.io import wavfile
    mono = tmp / 'full_mono.wav'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(src), '-ac', '1', '-ar', '16000', str(mono)], check=True)
    sr, x = wavfile.read(mono)
    x = x.astype(np.float64) / 32768
    hop = int(0.02 * sr)
    nf = len(x) // hop
    rms = np.sqrt(np.mean(x[: nf * hop].reshape(nf, hop) ** 2, axis=1)) + 1e-9
    lvl = 20 * np.log10(rms)
    thr = max(np.percentile(lvl, 90) - 30, -62)
    silent = lvl < thr
    runs, i = [], 0
    while i < nf:
        if silent[i]:
            j = i
            while j < nf and silent[j]:
                j += 1
            if i > 0 and j < nf:  # interior pauses only
                runs.append((i * hop / sr, j * hop / sr))
            i = j
        else:
            i += 1
    if len(runs) < N - 1:
        sys.exit(f'found only {len(runs)} pauses in {src}; need {N - 1}. Regenerate with clear pauses between paragraphs, '
                 'or use one clip per scene.')
    runs.sort(key=lambda r: r[1] - r[0], reverse=True)
    gaps = sorted(runs[: N - 1])
    shortest = min(b - a for a, b in gaps)
    nxt = (runs[N - 1][1] - runs[N - 1][0]) if len(runs) >= N else 0.0
    cuts = [0.0] + [(a + b) / 2 for a, b in gaps] + [len(x) / sr]
    print(f'single file: {len(x) / sr:.1f} s, paragraph pauses {shortest:.2f} s and longer '
          f'(longest pause inside a paragraph: {nxt:.2f} s)')
    if nxt > 0.8 * shortest:
        print('WARNING: pauses between and inside paragraphs are similar in length - check the scene split below.')
    sdir = tmp / 'split'
    sdir.mkdir(exist_ok=True)
    for k in range(N):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(src), '-ss', f'{cuts[k]:.3f}', '-to', f'{cuts[k + 1]:.3f}',
                        '-ar', '48000', '-ac', '2', str(sdir / f'scene_{k + 1:02d}.wav')], check=True)
    return sdir


def main():
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(1)
    video, vdir, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    tmp = out.parent / (out.stem + '_voice_tmp')
    tmp.mkdir(parents=True, exist_ok=True)
    if vdir.is_file():
        vdir = split_single(vdir, tmp)
    trim = ('silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.02,'
            'areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse')
    inputs, filters, labels = [], [], []
    for k in range(1, N + 1):
        src = next((vdir / f'scene_{k:02d}{e}' for e in ('.mp3', '.wav', '.ogg', '.m4a') if (vdir / f'scene_{k:02d}{e}').exists()), None)
        if src is None:
            print(f'scene {k:02d}: no clip found - left silent')
            continue
        clean = tmp / f'scene_{k:02d}.wav'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(src), '-af', trim, '-ar', '48000', '-ac', '2', str(clean)], check=True)
        d = probe_dur(clean)
        tempo = max(1.0, d / WINDOW)
        note = ''
        if tempo > 1.0:
            note = f' -> sped up x{tempo:.3f}'
            if tempo > 1.12:
                note += '  (WARNING: large change; regenerate this clip with a higher speaking rate)'
        print(f'scene {k:02d}: {d:5.2f} s{note}')
        idx = len(inputs) // 2 + 1
        inputs += ['-i', str(clean)]
        delay = int(round(((k - 1) * SCENE_LEN + START) * 1000))
        filters.append(f'[{idx}:a]atempo={tempo:.5f},adelay={delay}|{delay},apad[v{k}]')
        labels.append(f'[v{k}]')
    if not labels:
        sys.exit('no voice clips found')
    total = probe_dur(video)
    fc = ';'.join(filters)
    fc += f";{''.join(labels)}amix=inputs={len(labels)}:normalize=0,atrim=0:{total:.3f}[voice]"
    fc += ';[voice]asplit=2[vo][vk]'
    fc += ';[0:a][vk]sidechaincompress=threshold=0.03:ratio=3:attack=40:release=400[duck]'
    fc += ';[vo][duck]amix=inputs=2:normalize=0,alimiter=limit=0.89[aout]'
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-i', str(video), *inputs, '-filter_complex', fc,
           '-map', '0:v', '-map', '[aout]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
           '-t', f'{total:.3f}', '-movflags', '+faststart', str(out)]
    subprocess.run(cmd, check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'wrote {out}')


if __name__ == '__main__':
    main()
