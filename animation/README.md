# Dhana – realistic 3D talking-head animation (9:16, 1080×1920)

- `analyze2.py` – per-frame audio features (lip-sync envelope, band ratios, onsets) → `audio.json`
- `speech_segs.json` – speech segments between pauses (ffmpeg silencedetect)
- `align.py script.txt` – aligns the script text to the speech segments → `captions.json`
- `scene2.js` / `index2.html` – three.js scene (face-cap head with ARKit blendshapes, studio lights, bokeh, captions)
- `render.js` – headless Chromium frame-by-frame renderer piping to ffmpeg
  (`PAGE='index2.html?layer=3d' node render.js <start> <end> out.mp4`)

Needs `npm install` (three, @fontsource/baloo-thambi-2) and `assets/` (facecap.glb and
venice_sunset_1k.hdr from the three.js examples), plus the font woff2 files next to `index2.html`.

Output preview: `../output/dhana_3d_preview_no_captions.mp4` (captions pending the script text).
