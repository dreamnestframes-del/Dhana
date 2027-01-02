# Road paver explainer (Tamil, 9:16)

`PROMPT.md` is the reusable prompt for future videos. `src/` rebuilds this film.

```
pip install bpy pillow numpy gTTS
export WORK=/some/folder      # needs BarlowSemiCondensed-Bold.ttf and MuktaMalar-Bold.ttf (Google Fonts, OFL)
mkdir -p $WORK/fr
python src/voice.py $WORK/vo  # narration + timing.json; edit text in src/script.py
python src/scene.py 0 1       # 3D frames (24 fps, shot lengths from src/shots3d.json), resumable
python src/sound.py           # mix.wav
python src/overlay.py out.mp4 # grade, labels, captions, branding, encode
```
To use your own voice, record each line as `$WORK/vo/00.wav`, `01.wav` ... (44.1 kHz mono) and update `timing.json`.

The 3D is rendered a little slow on purpose; `src/cut.py` maps it onto the faster 30 fps edit (1.25x, 2x ramps between shots).
If the new narration no longer fits, `cut.py` stops with an error: copy `shots` and `total` from the new `timing.json`, multiply the times by 1.3, save them as `src/shots3d.json` and render again.
