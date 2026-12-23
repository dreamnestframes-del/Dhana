# Aircraft carrier film (Tamil, 9:16, 2:31)

Every shot is cut to the recorded voice. Finished files go to `build/` (not in git).

1. `align.py` / `splice.py`: word timings for the recorded voice, saved in `words.json`
2. `render_pass.sh FRAMES 0`, then `render_pass.sh FRAMES 1`: even then odd frames of `film.py` (resumable, about 5 h on 4 cores)
3. `node words.js words.json WORDS` and `node labels.js LABELS`: caption and label images
4. `python3 film_audio.py voice.wav mix.wav`: voice with synthesised effects and music
5. `python3 finish_film.py FRAMES WORDS LABELS mix.wav out.mp4`: grade, rain, captions, sound
6. `thumb.py` and `thumb.js`: thumbnail

---

The notes below describe the first 41-second video.

# Aircraft carrier landing – Tamil 3D explainer (9:16)

Everything is generated from code: 3D scene (Blender `bpy`), Tamil voice (Piper), captions, music and sound effects.
Edit `script.json` to change narration (`say`) and captions (`caps`, `*word*` = highlighted); shot lengths follow the voice.

    pip install bpy piper-tts pillow scipy     # Python 3.13; needs ffmpeg, node + playwright
    python3 voice.py ta_IN-rasa_male-medium.onnx build
    ./render.sh build/timing.json build/frames  # about 1 hour on 4 CPU cores, resumable
    node overlays.js build/timing.json build/overlays
    python3 audio.py build/timing.json build/voice.wav build/mix.wav
    python3 finish.py build/timing.json build/frames build/overlays build/mix.wav carrier-landing-tamil.mp4

Credits: voice model [tinisoft/piper-ta_IN-rasa_male-medium](https://huggingface.co/tinisoft/piper-ta_IN-rasa_male-medium)
(CC BY 4.0, trained on AI4Bharat Rasa) – keep this credit when publishing. Font: Noto Sans Tamil (OFL).
The hydraulic engine is a simplified explanatory model, not to scale.
