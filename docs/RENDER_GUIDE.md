# Render guide

Everything is code: the 3D model, the animation, the labels and the sound.
The same timeline drives the browser preview, the still renders, every exported frame and the SFX plan.

## Requirements

- **Node 18+** and npm.
- **Playwright with Chromium.**
  - On this machine both were pre-installed globally; Playwright was loaded with `NODE_PATH=$(npm root -g)`.
  - Elsewhere, run `npm i -g playwright && npx playwright install chromium`.
- **Python 3** with `numpy`, `scipy` and `soundfile`.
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
   - The events include rope creak, wire pings, rope snap, whip, fall air, governor clicks, jaw clamp, lever, wedge bite, friction screech, heavy stop, brake clack, solenoid, motor start/stop, buffer hit, oil hiss, footsteps, gauge, latch, chime and door operator.
   - The beds are shaft, machine room, lobby, motor hum by speed, sheave, travel rumble, governor whir, pump and fall air.
   - Each acoustic space has its own room reverb.
2. **Mastering:** gentle compression, then two-pass linear loudnorm to −19 LUFS, written to `audio/sfx_master.wav`.
3. **Encoding:** H.264 (CRF 17, yuv420p) plus AAC 256 kbps at 48 kHz, with faststart.

**Real recordings.** To use a recorded sound instead of a synthesized one, put `audio/override/<eventName>.wav` (e.g. `brakeClack.wav`) there and run `encode.sh` again.

## 5. When the voice-over arrives (Gemini TTS, Charon)

1. Generate the voice in Google AI Studio → Generate speech, using `script/SINGLE_PROMPT_GOOGLE_TTS.txt`. Save it as WAV.
2. Fit the film to the voice:
   ```bash
   python3 tools/sync_voice.py /path/to/voice.wav
   ```
   - The tool splits the read into the 19 paragraphs at the 18 longest pauses and removes long gaps.
   - It places the hook lines on the rope snap and the governor trip, and sets each scene's length to its paragraph.
   - It keeps the total under 179.5 s. If needed it speeds the voice up, by 8 % at most, with pitch preserved.
   - It writes `script/voice_timing.json` and `audio/voice_aligned.wav`.
   - If a paragraph boundary is detected wrongly, pass the 18 boundary times by hand: `--cuts 8.4,18.9,…`.
3. Re-render with the new timing. Every scene, label, arrow and SFX cue is scaled with its paragraph:
   ```bash
   NODE_PATH=$(npm root -g) node render/render_frames.mjs --workers 3 --out render/frames_voice
   render/encode.sh --frames render/frames_voice --voice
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
| `tools/` | `sync_voice.py` (voice fit), `make_tts_prompt.py` (TTS prompt from the narration) |
| `script/` | Narration (JSON, single source), TTS prompt, labelled narration |
| `docs/` | Narration with timecodes, storyboard, science notes, this guide |
