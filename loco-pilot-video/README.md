# லோக்கோ பைலட் தூங்கிட்டா என்ன நடக்கும்?

9:16 (1080x1920) தமிழ் 3D விளக்க வீடியோ. முடிந்த வீடியோ: `loco-pilot-sleep-tamil.mp4`

## Files
| File | Purpose |
|---|---|
| `narration.json`, `captions.json` | spoken lines and on-screen subtitles |
| `tts.py` | narration audio, writes `timeline.json` |
| `char.py`, `cloth.py`, `person.js` | crew characters, uniforms, posing |
| `world.js`, `cab.js` | track, train, scenery, cab, guard room |
| `overlay.js`, `main.js` | on-screen information, the 29 shots |
| `render.cjs`, `server.cjs`, `segs.py` | headless rendering, one segment per shot |
| `voice.py` | fits the video to a supplied voice recording (line, caption and action timing; writes `warp.json`) |
| `choreo.json` | the timing the scenes were staged with |
| `thumb.cjs`, `thumb_compose.cjs`, `thumb.json` | thumbnail: 3D layers, then text and logo (`thumbnail.jpg`) |
| `music.py` | original score, locked to the shot times |
| `sound.py` | field recordings, score and narration, with speech-keyed ducking |

## Asset sources (downloaded at build time, not stored here)
- Characters: MakeHuman base data (npm `makehuman-data-v1`)
- Textures: Poly Haven, CC0
- Font: Mukta Malar (OFL)
- Narration voice: recording supplied by the project owner, fitted with `voice.py` (`tts.py` is the earlier Google Translate draft)
- Train, horn, brake, buzzer and night sounds: CC0 recordings from FSD50K / Freesound (clip ids are in `sound.py`)
- Music: original score by `music.py`, played with the FluidR3 GM soundfont (MIT)

## Accuracy notes
- VCD timing varies by locomotive type; the video says "about 60 seconds" and gives no fixed figure for the warning stages.
- The 1 km stopping distance is an approximation for about 110 km/h.
- The train and cab are illustrative models, not replicas of a specific class.
