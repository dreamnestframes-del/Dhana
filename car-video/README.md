# கார் எப்படி உருவாகிறது? (9:16 தமிழ் 3D வீடியோ)

ரோட்டில் ஓடிக்கொண்டே டயர் முதல் பாடி வரை ஒரு கார் உருவாவதைக் காட்டும் வீடியோ.

தேவை: `pip install bpy pillow numpy gTTS`, `ffmpeg`, Mukta Malar fonts (Google Fonts, OFL), மற்றும் கார் மாடல்:

```bash
mkdir -p assets && curl -L -o assets/CarConcept.glb https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/CarConcept/glTF-Binary/CarConcept.glb
python voice.py vo                          # script.json -> குரல் + நேரக் குறிப்புகள்
python scenes.py fr vo/info.json plan       # தேவையான frames
python scenes.py fr vo/info.json render 0 1 # Blender Cycles render (worker, மொத்த workers)
python compose.py fr vo fonts car.mp4       # எழுத்து, அம்புக்குறி, குரல், இசை
```

கார் மாடல்: Khronos "Car Concept", CC BY 4.0 (மாற்றங்களுடன்). வீடியோவை வெளியிடும்போது இந்தக் குறிப்பைச் சேர்க்கவும்.
