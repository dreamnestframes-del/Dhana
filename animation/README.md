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
