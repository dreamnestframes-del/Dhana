# Ram pump explainer, part 1 (Tamil, 9:16, about 28 s sample)

All visuals are modelled in code with Blender (`bpy`). Generated files go to `build/` (not in git).

    pip install bpy piper-tts pillow scipy      # Python 3.13; also needs ffmpeg, node and playwright
    mkdir -p build
    python3 voice.py ta_IN-rasa_male-medium.onnx   # voice and timing from script.json
    node bill.mjs; node captions.mjs
    ./render.sh                                 # over an hour on 4 cores, resumable
    python3 audio.py
    python3 finish.py build/out.mp4

Voice model: [tinisoft/piper-ta_IN-rasa_male-medium](https://huggingface.co/tinisoft/piper-ta_IN-rasa_male-medium)
(CC BY 4.0, trained on AI4Bharat Rasa). Keep this credit when publishing. Font: Noto Sans Tamil (OFL).
