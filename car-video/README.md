# கார் எப்படி உருவாகிறது? (9:16 தமிழ் 3D வீடியோ)

தேவை: `pip install bpy pillow numpy gTTS`, `ffmpeg`, மற்றும் Mukta Malar fonts (Google Fonts, OFL).

```bash
python voice.py vo                          # script.json -> குரல் + நேரக் குறிப்புகள்
python scenes.py fr vo/info.json plan       # தேவையான frames
python scenes.py fr vo/info.json render 0 1 # Blender Cycles render (worker, மொத்த workers)
python compose.py fr vo fonts car.mp4       # எழுத்து, அம்புக்குறி, குரல், இசை
```
