# Dhana — 3D engineering documentaries (Tamil)

## HOW ELEVATORS PREVENT FALLING — "லிஃப்ட் ஏன் விழவில்லை?"

A 180-second, 9:16 (1080×1920, 30 fps) educational 3D documentary with Tamil narration. It has no music; every action has a mechanical sound effect.

**Hook.** The suspension ropes snap ("அச்சோ!") and the car falls. The overspeed governor trips, the governor rope lifts the safety lever, and the safety gear wedges grip the guide rails until the car stops. Then the question: "லிஃப்ட் ஏன் விழவில்லை?"

**Explainer.** Ropes → sheave → motor → counterweight → traction system → machine brake → governor → flyweights → governor rope → safety gear → guide rails → buffer → complete safety system → traction vs hydraulic → why it is safe → maintenance → final reveal.

| | |
|---|---|
| **Final video (Tamil voice + SFX, 2:59.9)** | `out/how_elevators_prevent_falling_voice_share.mp4` |
| Video (SFX only, before voice) | `out/how_elevators_prevent_falling_sfx_share.mp4` (≈4 Mbps share copy; the CRF-17 master is rebuilt with `render/encode.sh`) |
| Narration (Tamil, timecoded) | [docs/01_NARRATION_TA.md](docs/01_NARRATION_TA.md) |
| Storyboard | [docs/02_STORYBOARD.md](docs/02_STORYBOARD.md) |
| Science notes and accuracy rules | [docs/03_SCIENCE_NOTES.md](docs/03_SCIENCE_NOTES.md) |
| Voice prompt (Gemini TTS, Charon) | [script/SINGLE_PROMPT_GOOGLE_TTS.txt](script/SINGLE_PROMPT_GOOGLE_TTS.txt) |
| Voice sync (word-level) | [tools/sync_voice.py](tools/sync_voice.py), [script/sync_anchors.json](script/sync_anchors.json) |
| Render instructions | [docs/RENDER_GUIDE.md](docs/RENDER_GUIDE.md) |

**Tools used.**
- Three.js: the 3D model and animation are written as code.
- Headless Chromium via Playwright, with SwiftShader software WebGL, renders the frames.
- Python (numpy and scipy) synthesizes all sounds.
- ffmpeg mixes, normalizes loudness and encodes.

**Not used:** Blender, HDRI images, recorded sound samples, music.

The look is clean, semi-realistic engineering 3D: PBR materials, ACES tone mapping and soft shadows. It is not ray-traced photoreal.
