# பிரமிடின் உள்ளே — 5 நிமிட 3D வீடியோ (1920×1080, 24 fps)

| File | Purpose |
|---|---|
| `script.json` | Tamil narration + on-screen caption for each of the 20 shots |
| `durations.json` | Shot lengths (sum = 300 s) |
| `lib.py`, `scenes.py` | Blender (`pip install bpy`, Python 3.13) models, materials, cameras |
| `render.py`, `render_all.sh` | Cycles key frames; resumable: `render_all.sh <python> <framedir>` |
| `post.py` | Motion-vector interpolation to 24 fps, haze, grade, captions (`TAFONT=<NotoSansTamil.ttf>`) |
| `music.py` | Synthesised score, ambience and transitions |

The cutaway follows published proportions; passages are drawn thicker than scale so they are visible.

## Version with a recorded narration (4:09)
`voice_cut.py` removes spoken style tags and long pauses from one continuous recording and writes the voice track, `durations_v2.json` and `subtitles_v2.ta.srt`.
Then, with `DUR=durations_v2.json` set: `MILD=1 music.py` (quiet mystery bed), `mix_live.py`, and `finish.sh`, which plays each shot faster or trims it to match.
