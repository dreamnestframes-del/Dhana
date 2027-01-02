# Road paver explainer (Tamil, 9:16)

`PROMPT.md` is the reusable prompt for future videos. `src/` rebuilds this film.

```
pip install bpy pillow numpy gTTS
export WORK=/some/folder      # needs BarlowSemiCondensed-Bold.ttf and MuktaMalar-Bold.ttf (Google Fonts, OFL)
mkdir -p $WORK/fr
python src/voice.py $WORK/vo  # narration + timing.json; edit text in src/script.py
python src/scene.py 0 1       # 3D frames, resumable
python src/sound.py           # mix.wav
python src/overlay.py out.mp4 # grade, labels, captions, branding, encode
```
To use your own voice, record each line as `$WORK/vo/00.wav`, `01.wav` ... (44.1 kHz mono) and update `timing.json`.
