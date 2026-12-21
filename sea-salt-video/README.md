# கடல் நீர் ஏன் உப்பாக இருக்கிறது? — 3D explainer (Tamil, 9:16)

Educational 3D video, 1080×1920, 30 fps, H.264, 2:59. Tamil narration (ElevenLabs voice supplied by the user),
natural sound effects only (no music).

## Output
- `output/sea_salt_9x16_final.mp4` — final video (voice + SFX)

## How it was made
| Step | Tool | Files |
|---|---|---|
| Script (18 paragraphs, everyday Tamil) | — | `script/narration_ta_normal.txt`, `script/ELEVENLABS_V3_SINGLE_BOX.txt` |
| Voice | ElevenLabs (user), uploaded mp3 | `audio/voice_in/voice_elevenlabs.mp3` |
| Voice → paragraph alignment, pause tightening, fit under 3 min | Python, librosa (MFCC + DTW against a Google-TTS reference reading), ffmpeg | `tools/sync_voice.py` → `audio/voice_synced.wav`, `web/timeline.json` |
| 3D scenes (ocean, sky, clouds, mountains, river, rain, deep-sea vents, ions, NaCl lattice, sediment cut-away) | Three.js (procedural, no HDRI / no Blender) | `web/` |
| On-screen labels, chapters, honesty notes | HTML/CSS overlay, timed to the spoken words | `web/shots.js`, `web/overlay.css` |
| Frame rendering | Playwright + headless Chromium (SwiftShader CPU), 4 workers | `tools/render.mjs` |
| Sound effects (waves, rain, thunder, river, wind, deep-sea rumble, bubbles) | numpy/scipy synthesis | `tools/sfx.py` |
| Mix & encode | ffmpeg, loudnorm −15 LUFS | `tools/sfx.py`, `tools/mux.sh` |

## Re-sync to a new voice recording
```
ffmpeg -i new_voice.mp3 -ac 1 -ar 48000 audio/voice_in/voice.wav
python3 tools/sync_voice.py audio/voice_in/voice.wav 179
python3 tools/sfx.py
node tools/render.mjs 4 30
bash tools/mux.sh
```
Scene lengths, label timings and the sound bed all follow `web/timeline.json`, so a new recording only needs these steps.

## Visual honesty
Scenes that are illustrative carry an on-screen note: ions shown enlarged, slowed-down drops, time-lapse weathering,
size comparison diorama, simplified vent/sediment cut-aways. The 3D is procedural real-time rendering
(semi-realistic), not photoreal ray tracing.

See `docs/SCIENCE_NOTES.md` for every claim and its source.

## Fix: duplicated first paragraph in the ElevenLabs take

The uploaded ElevenLabs mp3 spoke paragraph 1 twice (raw 11.44–22.63 s repeats 0–11.2 s; found by
MFCC self-similarity, lag ≈ 11.2 s, and it was the only repeat in the file). The duplicate is cut at mid-silence
points before alignment:

    ffmpeg -i audio/voice_in/voice.wav -filter_complex "[0]atrim=0:11.24,asetpts=PTS-STARTPTS[a];[0]atrim=start=22.38,asetpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=0:a=1" audio/voice_in/voice_clean.wav
    python3 tools/sync_voice.py audio/voice_in/voice_clean.wav 179

New duration 175.13 s at tempo 1.0 (no speed change). The sound bed was also lowered (~25 dB under the
voice, 18 dB duck + speech-band cut while the narrator speaks) because it was masking the narration.
