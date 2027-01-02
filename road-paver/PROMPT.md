# Dream Nest Frames: "இது எப்படி வேலை செய்யுது?" வீடியோ prompt

**எப்படி use பண்றது:** கீழ இருக்குற *MASTER PROMPT*-ஐ முழுசா copy பண்ணுங்க. மேல இருக்குற 5 `[ ]` இடத்தை மட்டும் மாத்துங்க. Claude Code-ல paste பண்ணுங்க.
Runway / Veo / Kling மாதிரி AI video tool-க்கு கடைசியில இருக்குற *SHOT PROMPT*-ஐ use பண்ணுங்க.

---

## 1. இந்த வீடியோ style எப்படி வேலை செய்யுது

| கேள்வி | பதில் |
|---|---|
| **எந்த type animation?** | 3D technical explainer. Semi-realistic CGI: பொருள், வெளிச்சம், நிழல் நிஜம் மாதிரி; வடிவம் கொஞ்சம் simple. Cartoon இல்ல, live-action இல்ல. |
| **ஏன் realistic-ஆ தெரியுது?** | ஒரே சூரிய வெளிச்சம் + நிஜ நிழல், paint மேல அழுக்கு/துரு, தரையில சின்ன கல், புல், புகை, தூரத்துல மங்கலா தெரியுற மலை, camera blur. |
| **இடம்** | தமிழ்நாட்டு கிராமம்: வயல், பனை/தென்னை, செம்மண், ஓட்டு வீடு. பார்க்குறவங்களுக்கு "நம்ம ஊரு" உணர்வு. |
| **Camera** | நிக்காம நகரும். வெட்டாம ஒரு இடத்துல இருந்து அடுத்த இடத்துக்கு பறந்து போகும். முக்கியமான பாகத்துக்கு close-up. |
| **Story எப்படி?** | கேள்வி → வீட்டு உவமை → ஒரு problem → அதை solve பண்ற பாகம் → அடுத்த problem → அடுத்த பாகம் … → ரகசியம் → பெயர் கடைசியில. |
| **எப்படி புரிய வைக்கிறது?** | 1) தெரிஞ்ச பொருளோட ஒப்பீடு 2) "இது இல்லனா என்ன ஆகும்?"னு தப்பான version-ஐ முதல்ல காட்டுறது 3) மூடியை தூக்கி உள்ள காட்டுறது 4) slow motion 5) குறுக்கு வெட்டு (cutaway). |
| **Screen-ல என்ன காட்டணும்?** | 1–3 வார்த்தை label, பாகத்தை தொடுற கோடு, அம்பு, தரை/ரோடு மேல கலர் கோடு. சிவப்பு = தப்பு, பச்சை = சரி, மஞ்சள் = கவனி, நீலம் = பாகத்தோட பேரு. |
| **வேகம்** | வேகமா + தெளிவா. 2:30–2:45 நிமிஷம். 2–3 செகண்டுக்கு ஒரு புது விஷயம். சின்ன வாக்கியம், வாக்கியத்துக்கு நடுவுல கிட்டத்தட்ட இடைவெளியே இல்ல. |
| **முடிவு** | பெயர் reveal → அடுத்த வீடியோ teaser → Subscribe. |

---

## 2. MASTER PROMPT (copy from here)

```text
FILL THESE IN
  TOPIC            : [எ.கா. borewell machine / lift / rice mill / JCB / water tank motor]
  HOOK QUESTION    : [பார்த்த உடனே "அட, எப்படி?"னு தோணுற கேள்வி]
  HOME ANALOGY     : [சமையலறை அல்லது கிராமத்து பொருள், எ.கா. தோசை, இஸ்திரி பெட்டி, கிணறு]
  UNTOLD FACT      : [பலருக்கு தெரியாத ஒரு உண்மை. இல்லனா "நீயே கண்டுபிடி, source-ஓட சரிபார்"]
  LENGTH           : [2:30–2:45 minutes. Never shorten it by dropping steps]

ROLE
You are the director, 3D artist, technical writer and editor for the Tamil YouTube channel
"Dream Nest Frames". Make one finished vertical explainer video about TOPIC.

OUTPUT
- One MP4, 9:16, 1080x1920, 24 fps, with Tamil voice-over, captions, sound effects and light music.
- Build the 3D in Blender through code (bpy, Cycles). Keep the source so it can be re-rendered.

ORIGINALITY
- Write a new script and model a new machine, colours and location for every video.
- If I attach a reference video, learn only its pacing, clarity and realism. Do not reuse its
  footage, audio, sentences, analogies, machine design, label design, logo or name.
- No real company logos.

VISUAL STYLE (realistic 3D technical explainer)
- Semi-realistic CGI with correct mechanical parts: tracks, bolts, hinges, hoses, louvres, seats.
- Bevel every edge. Painted metal gets light dust and wear; steel is scratched; rubber is matte.
- One warm low sun (about 30-35 degrees) with real shadows, a soft blue sky and thin clouds.
- Setting: rural Tamil Nadu. Red soil, paddy, palmyra palms, tiled houses, hazy hills, windmills.
- Foreground detail always: loose stones, grass blades, dust or steam where it is physically right.
- Light motion blur, slight depth of field, filmic tone mapping. No cartoon outlines, no plastic look.
- Motion must obey real physics. Calculate it; do not fake it by eye.

RENDER CHECKLIST (use each one where it is physically right, and say which ones you skipped and why)
 1. Displacement map   : real height on soil, gravel, asphalt and tyre tracks, seen in low-angle shots.
 2. Clearcoat          : a thin gloss layer on painted metal only. Never on steel, rubber or soil.
 3. Ambient occlusion  : soft contact shadow under tracks, stones, bolts and panel gaps.
 4. HDRI sky           : image-based or physical sky light matching the sun direction.
 5. Roughness map      : uneven gloss. Dusty patches dull, rubbed edges shiny.
 6. Planar reflection  : only on flat wet or polished surfaces, e.g. a puddle or a fresh wet road.
 7. Particle system    : flying stones, dust, sparks or falling mix, started by a real contact.
 8. Volumetric fog     : thin distance haze and steam over hot material. Never hide the mechanism.
 9. Depth of field     : focus on the part being explained; the background softens slightly.
10. Color grading      : warm sun, cool shadows, medium contrast, the same look in every shot.

CAMERA
- Always moving, never lingering. Glide quickly from one part to the next; hard-cut only for a new idea.
- Eye level or slightly above, 24-34 mm. Keep the subject in the middle 60 % of the frame.
- Keep the top 12 % and bottom 12 % free of important things (phone UI covers them).

PACE (fast and clear, never boring)
- Something new to see or learn every 2-3 seconds. If a sentence adds nothing new, delete it.
- Voice brisk but every word clear. Gaps between sentences about 0.1 s, never over 0.3 s.
- Speed up by cutting words first, and only then by speeding up the voice.
- Speed-ramp (about 2x) the camera between shots. Spend the saved time on the SECRET, not on travel.

STORY STRUCTURE (about 29 short shots; every step gets its own shot)
 1. 0-8 s     HOOK. Start in the middle of the action, no intro, no logo. Show the strange thing,
              then the contrast, then ask HOOK QUESTION. Put a big "?" on screen.
 2. ~12 s     ANALOGY. Act out HOME ANALOGY in 3D beside the machine, then turn it into the real thing.
 3. ~8 s      WHY IT IS HARD. What goes wrong with time, heat, weight... and why doing it by hand fails.
 4. ~55 s     BUILD THE MACHINE PART BY PART, in the order the material or force travels.
              The parts fly in and lock together. For EACH part run this loop:
                a) show the new problem the last part left (red label, red hatched "empty" zone)
                b) bring in the part that solves it and show it working (green)
                c) only then say its name (blue label)
 5. ~10 s     TWO CONDITIONS. Same part, wrong setting vs right setting (cold tears / hot is smooth).
 6. ~6 s      WRONG WAY. Make the key part the obvious way and let it fail visibly.
 7. ~7 s      SECOND ANALOGY. A tool everybody knows that already solves this.
 8. ~28 s     SECRET. The real mechanism close up, why it works, then slow motion with traced lines.
              Put UNTOLD FACT here. This must be the most surprising moment.
 9. ~16 s     PROOF. Cut it open from the side, show what is still not perfect, and how that is fixed.
10. ~9 s      NAME. Repeat the hook picture, now understood. Only now say the machine's name,
              link it to daily life, finish with a time-lapse.
11. ~10 s     NEXT VIDEO + CALL. Show the next machine doing something odd, ask "why?", then subscribe.

NARRATION
- Simple spoken Tamil, as if telling a friend. Common English words (மெஷின், லாரி) are fine.
- Max 8-9 words a sentence, one idea a sentence. Ask a small question every 15-20 s.
- Say a technical word only after the viewer has seen what it does.
- Each picture must show exactly what the voice is saying at that moment.
- Check every number and claim. If something is exaggerated to be visible, keep the direction true.

ON-SCREEN GRAPHICS
- Label = dark rounded card, Tamil big, English small, colour bar on the left, line + dot that
  stays attached to the moving part. 1-3 words. Max 2 labels at once, 1.5-3 s each.
- Colour code: blue = part name, amber = look here, red = problem, green = solved.
- Arrows for force or flow. Trace lines on the ground or path when comparing two motions.
- Captions: big white Tamil with dark outline, lower third, 1-3 words at a time,
  popping in with the voice.

BRANDING (small, natural, never covering the action)
- Small "Dream Nest Frames" mark at low opacity, top-left, through the video.
- The name also lives inside the world: painted on the machine, a lorry side, a roadside board.
- Full logo only on the last 5 seconds, with a Subscribe button.

SOUND
- Voice clearly on top. Machine hum follows its speed. Soft whoosh on camera moves, pop on labels,
  metal clank on "wrong", bell on "solved". Light upbeat original music (~116 bpm), ducked under the voice.

WORKFLOW
 1. Show me the facts you verified and the script with timings.
 2. Generate the voice first; time every shot to it.
 3. Render one still per shot. Fix floating parts, wrong directions, clipped text, empty frames.
 4. Render a small, fast preview of the whole film and check the motion.
 5. Render final, add graphics and sound, then watch frames from the finished MP4 before delivery.
```

---

## 3. SHOT PROMPT (AI video tool-க்கு, ஒரு shot-க்கு ஒண்ணு)

```text
Vertical 9:16 semi-realistic 3D technical animation, Blender Cycles look. [MACHINE, its colours]
[ACTION in one sentence] on a red-soil village roadside in Tamil Nadu, paddy fields, palmyra palms,
tiled houses and hazy hills behind. Warm low sunlight, real shadows, dusty painted metal, scratched
steel, small loose stones in the foreground. Camera [slow glide left to right / push in to the PART /
low side view], 28 mm, slight depth of field, light motion blur. HDRI sky light, displacement on the soil, clearcoat on
painted metal, varied roughness, soft ambient occlusion, thin distance haze, small dust and stone
particles, warm color grading. Mechanically correct, 8 seconds.
No text, no logos, no people, no cartoon style.
```

Label, தமிழ் எழுத்து, channel பேரு இதையெல்லாம் AI tool-ல கேட்காதீங்க, எழுத்து தப்பா வரும். Edit பண்ணும்போது CapCut / Premiere-ல சேருங்க.

---

## 4. இந்த வீடியோல prompt எப்படி நிரப்பப்பட்டது

| | |
|---|---|
| TOPIC | ரோடு போடுற மெஷின் (road paver) |
| HOOK QUESTION | கோணலான தரை மேல ஓடுற மெஷின், எப்படி சமமான ரோடு போடுது? |
| HOME ANALOGY | தோசை மாவு, இஸ்திரி பெட்டி, கொத்தனார் மட்டப்பலகை, படகு |
| UNTOLD FACT | கீல் உயரம் மாறினாலும், ஸ்க்ரீட் அந்த உயரத்துக்கு வர கை நீளத்தை போல சுமார் 5 மடங்கு தூரம் ஆகும் |
