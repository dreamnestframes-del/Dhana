# Render guide

Everything is code: the 3D model, the animation, the labels and the sound.
The same timeline drives the browser preview, the still renders, every exported frame and the SFX plan.

## Requirements

- **Node 18+** and npm.
- **Playwright with Chromium.**
  - On this machine both were pre-installed globally; Playwright was loaded with `NODE_PATH=$(npm root -g)`.
  - Elsewhere, run `npm i -g playwright && npx playwright install chromium`.
- **Python 3** with `numpy`, `scipy` and `soundfile`; plus `librosa` and the `espeak-ng` package for voice sync.
- **ffmpeg** with libx264 and aac.

No GPU is needed: Chromium renders with SwiftShader (software WebGL).

## 1. Install and preview

```bash
npm install                          # three@0.170, Noto Sans Tamil, Inter
npx http-server -p 8123 -c-1 -s .    # serve the repo root
# open http://localhost:8123/web/index.html   (slider + play; ?natural=1 ignores voice timing)
```

## 2. Stills (spot checks)

```bash
NODE_PATH=$(npm root -g) node render/shot.mjs /tmp/check.png 6.5 12.4 105
# writes /tmp/check_6.5.jpg, /tmp/check_12.4.jpg, /tmp/check_105.jpg
```

## 3. Export all frames

```bash
NODE_PATH=$(npm root -g) node render/render_frames.mjs --workers 3
```

- Writes `render/frames/f_00000.jpg` … `f_05399.jpg`.
- Also writes `render/audio_plan.json` (every SFX event and the automation curves) and `render/timeline.json`.
- The export can be resumed: existing frames are skipped. To redo a range, delete those frames and run the command again.
- Speed is about 0.3 s per frame with 3 workers on CPU, so the full film takes about 25–30 min.

## 4. Sound and video

```bash
render/encode.sh          # -> out/how_elevators_prevent_falling_sfx.mp4
```

The script runs these steps:

1. **`audio/gen_sfx.py`** synthesizes every event in the audio plan and the continuous beds into `audio/sfx_mix.wav`.
   - The events include rope creak, wire pings, rope snap, whip, fall air, governor clicks, jaw clamp, lever, wedge bite, metal grinding, heavy stop, brake clack, solenoid release, motor start/stop, buffer hit, oil flow, footsteps, gauge, latch, car arrival and door operator.
   - The beds are shaft, machine room, lobby, motor rumble (loudness follows speed), sheave, travel rumble, governor whirr and ticks, pump and fall air. All beds are low-frequency noise (low-passed, mostly below 400–800 Hz), so there is no hiss or radio-like static.
   - Each acoustic space has its own short, dark room reverb (light wet level). The whole SFX mix is low-passed at 7 kHz.
   - No continuous tones at all: the beds are noise only, with no mains hum, so there is no drone that could read as background music. No sound changes pitch with speed and nothing sweeps or howls, so nothing sounds like a siren. Impacts are built from short noise bursts, not ringing sine partials, so nothing sounds like a bell; there is no arrival ding.  `tools/check_tonal.py` lists any sustained gliding tones in a mix.
   - `gen_sfx.py` also writes the two stems `audio/sfx_mix_beds.wav` and `audio/sfx_mix_events.wav` for the voice mix.
   - Only real-world sounds are mixed. Non-diegetic cues in the plan (`uiTick`, `cutawayWhoosh`, `whooshSoft`, `titleHit`, `slowRumble`, `wireStretch`, `chime`, `solenoidHum`) are skipped (`NON_DIEGETIC` in `gen_sfx.py`).
2. **Mastering:** gentle compression, then two-pass linear loudnorm to −19 LUFS, written to `audio/sfx_master.wav`.
3. **Voice mix (`--voice`): `audio/mix_voice.py`.** While the narrator speaks, the beds go down 18 dB and the action sounds 10 dB. A second safeguard holds any loud hit that lands on a word at least 12 dB under the voice. Between paragraphs everything comes back up. The voice gets only a 70 Hz high-pass and a gentle de-esser (sharp "s" peaks −6 dB at most): no compression or EQ colour. Then two-pass loudnorm to −14 LUFS → `audio/final_mix.wav`. `--stems` also writes the ducked SFX and the voice exactly as mixed, for checking.
4. **Encoding:** H.264 (CRF 17, yuv420p) plus AAC 256 kbps at 48 kHz, with faststart.

**Real recordings.** To use a recorded sound instead of a synthesized one, put `audio/override/<eventName>.wav` (e.g. `brakeClack.wav`) there and run `encode.sh` again.

## 5. When the voice-over arrives (Gemini TTS, Charon)

1. Generate the voice in Google AI Studio → Generate speech, using `script/SINGLE_PROMPT_GOOGLE_TTS.txt`. Save it as WAV.
2. Fit the film to the voice:
   ```bash
   python3 tools/sync_voice.py /path/to/voice.wav      # needs espeak-ng and librosa
   ```
   The tool runs these steps:
   - **Paragraphs:** espeak-ng (Tamil) reads the script and MFCC + DTW aligns it with the real voice. Each of the 18 boundaries snaps to the nearest real pause, so the narrator does not need to leave long gaps.
   - **Gaps:** removes the silence around paragraphs and shortens internal pauses longer than 0.3 s to 0.22 s.
   - **Words:** a local DTW per paragraph finds when each sync phrase in `script/sync_anchors.json` is spoken (component names, the rope snap, the stop, the final word).
   - **Fit:** lays the paragraphs end to end with a ~0.45 s breath, then picks the smallest voice speed-up (rubberband, pitch preserved) that brings the total to at most 179.9 s.
   - **Warp:** builds, for every scene, a piecewise-linear picture→voice time map through the sync points, with speed limits of 0.45–2.6×. Labels, arrows, mechanism events and SFX cues all move with it.
   - **Output:** writes `script/voice_timing.json` and `audio/voice_aligned.wav`.
   - **Fallbacks:** `--pauses-only` splits at the longest pauses; `--cuts t1,…,t18` takes the boundaries by hand.
3. Re-render with the new timing. Every scene, label, arrow and SFX cue is scaled with its paragraph:
   ```bash
   NODE_PATH=$(npm root -g) node render/render_frames.mjs --workers 3 --out render/frames_voice
   render/encode.sh --frames render/frames_voice --voice
   # sound-only change later? add --remux to swap the new sound into the existing videos
   # -> out/how_elevators_prevent_falling_voice.mp4 (SFX ducked under the voice, −14 LUFS)
   ```

## Project layout

| Path | Contents |
|---|---|
| `web/index.html` | Stage (1080×1920), fonts, importmap, preview UI |
| `web/src/world.js` | The whole 3D model: shaft, car, ropes, machine, brake, governor, safety gear, rails, buffers, lobby, rope macro, traction-vs-hydraulic models, technician |
| `web/src/materials.js` | Procedural PBR materials (brushed steel, paint, concrete, rope lay, laminations) and the cutaway clipping planes |
| `web/src/shots.js` | The 18 scenes / 32 shots: camera, mechanism states, labels, tags and the SFX cues for each shot |
| `web/src/overlay.js` | Labels with leader lines, motion arrows, lists, titles and tags |
| `web/src/main.js` | Renderer, lights, dissolves, `seek(t)`, export hooks |
| `render/` | Still renderer, frame exporter, encode script |
| `audio/gen_sfx.py` | SFX synthesizer and mixer |
| `tools/` | `sync_voice.py` (voice fit, word-level sync), `make_tts_prompt.py` (TTS prompt from the narration) |
| `audio/voice_in/` | The voice-over as delivered (Gemini TTS, Charon) |
| `script/` | Narration (JSON, single source), TTS prompt, labelled narration |
| `docs/` | Narration with timecodes, storyboard, science notes, this guide |
