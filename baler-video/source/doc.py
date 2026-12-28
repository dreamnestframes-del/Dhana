import json
from lines import L
T=json.load(open('r/src/times.json'));O='/home/user/Dhana/baler-video/'
f=lambda t:"%02d:%02d:%02d,%03d"%(t//3600,t//60%60,t%60,t*1000%1000)
open(O+'subtitles-ta.srt','w').write("\n".join(f"{i+1}\n{f(T[l[0]][0])} --> {f(T[l[0]][1])}\n{l[5]}\n" for i,l in enumerate(L)))
tag={}
s="""# வைக்கோல் கட்டும் மெஷின் – வாய்ஸ் ஸ்கிரிப்ட்

## 1. Style instructions (Google AI Studio → Generate speech → "Style instructions"-ல் பேஸ்ட் பண்ணவும்)

```
Read this in natural, conversational spoken Tamil (Tamil Nadu accent), like a friendly YouTube Shorts explainer telling a curious friend how a machine works. Energetic and fast-paced, no long pauses. Start with wonder. Raise the pitch on questions, sound slightly worried on problems ("ஆனா..."), then bright and confident on each solution. Stress the names: பிக்கப், பேல் சேம்பர், பி டி ஓ ஷாஃப்ட். End with a warm smile.
```

## 2. முழு ஸ்கிரிப்ட் (அப்படியே TTS-ல் பேஸ்ட் பண்ண)

```
"""+"\n".join(l[5] for l in L)+"""
```

## 3. வரி வாரியா: நேரம் + எக்ஸ்பிரஷன்

| # | வீடியோ நேரம் | எக்ஸ்பிரஷன் | வசனம் |
|---|---|---|---|
"""+"\n".join(f"| {i+1} | {T[l[0]][0]:.1f} – {T[l[0]][1]:.1f}s | {l[4]} | {l[5]} |" for i,l in enumerate(L))+"\n"
open(O+'script-ta.md','w').write(s)
