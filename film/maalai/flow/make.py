# Builds the five 15-second Google Flow prompts; the character text is shared so it never drifts.
M="MURUGAN: South Indian Tamil man, 35, lean, dark brown skin, oval face, short black side-combed hair, thick black moustache, dark brown eyes"
BL="the uploaded photo of the man in the blue shirt"
BK="the uploaded photo of the bearded man in the black shirt with beads"
MR=M+". Use exactly the same face as in "+BL
G="MALAR: his daughter, 9-year-old Tamil schoolgirl, dark brown skin, two long black braids, small round face; always fully dressed in a loose sky-blue cotton frock with a white round collar, white-edged short sleeves and hem below the knees. Use exactly the same face, braids and frock as in the uploaded photo of the girl"
GS="GURUSWAMI: Tamil elder, 65, shoulder-length silver hair, long white beard, kind eyes, black cotton shirt, dark rudraksha beads. Use exactly the same face as in the uploaded photo of the old man with the white beard"
P="POT: one small round terracotta clay pot with an open mouth and a thick rim, plain, no patterns"
B="MALA: one long string of round dark-brown rudraksha beads"
ST="STYLE: photorealistic live-action Tamil cinema, 35mm anamorphic look, 16:9, shallow depth of field, natural film grain, warm earthy colours, soft practical light, slow gentle camera. Realistic skin, clear matching dark brown eyes, natural blinking, correct hands with five fingers."
AU="AUDIO: natural location sound only, as listed. No speech, no narration, no music."
NO="KEEP: the same face, hair, clothes and props for each person in every shot. Clean hard cuts at the times given. No on-screen text, subtitles, logos or watermarks. Nobody talks, lips stay closed. No extra people in the foreground."
def mk(ch,shots):return "\n\n".join(["A 15-second cinematic sequence, edited with clean hard cuts between shots.","CHARACTERS AND PROPS:\n"+"\n".join("- "+c+"." for c in ch),"SHOTS:\n"+"\n".join(f"[{t}] {s}" for t,s in shots),ST,AU,NO])
X=[("1. கடை, மகள், காலிக் கலயம்","murugan-blue-shirt.png, malar.png",14.29,mk([MR+". Faded blue half-sleeve shirt, clean chin",G,P+". It is EMPTY"],[
("0:00-0:05","Night. Medium shot, slow push-in. Murugan sits alone at a rough wooden table outside an old blue-and-yellow plank shop, both hands around a small steel tumbler. Tired eyes look down, then slowly up. One dim yellow bulb. Sound: crickets, distant murmur."),
("0:05-0:09.5","Same night. Wide shot, very slow push-in. Malar sits on the stone doorstep of a mud-walled village house beside a glowing kerosene lantern, waiting. She looks down, then towards the dark road. Sound: crickets, a far dog bark."),
("0:09.5-0:12","Daylight. Medium shot. Malar sits cross-legged in the doorway of the same house with a faded green inner wall, the clay pot in her lap. She looks into it, then lifts her eyes sadly. Sound: soft breeze."),
("0:12-0:15","Close-up from above. Her two hands tilt the clay pot; the inside is completely empty. Hold still. Sound: fingertips on clay.")])),
("2. குருசாமி, மாலை, முதல் நாள்","murugan-blue-shirt.png, guruswami.png",13.67,mk([MR+". Clean chin, moustache only. Black full-sleeve cotton shirt and black dhoti",GS,B],[
("0:00-0:05.5","Early morning. Close-up, slow push-in. Guruswami stands at the carved stone doorway of an old Tamil temple. He smiles gently, lowers his eyes in blessing, then looks up with calm trust. Sound: one soft temple bell, birds."),
("0:05.5-0:09.5","Same temple. Medium shot. Murugan, a small sandalwood mark on his forehead, now wears the mala around his neck. Eyes closed, palms joined at his chest, he bows his head slowly. A brass lamp glows, out of focus. Sound: bell fading, faint flame."),
("0:09.5-0:15","Cold blue dawn at a village well. Close-up. Murugan has just bathed: wet hair, water drops running down his face, black shirt buttoned, mala around his neck. He shivers, breath misting, blinks once, then steadies his gaze. Hold. Sound: water dripping, cold wind.")])),
("3. நாள் 12, நாள் 30","murugan-black-shirt-mala.png, malar.png",11.66,mk([MR.replace(BL,BK)+". On this day a SHORT stubble beard, shorter than in the photo. Black full-sleeve shirt, black dhoti, barefoot, no shawl",B+", around Murugan's neck",G,P+". It holds a FEW steel coins"],[
("0:00-0:04","Dusk, pink sky. Medium shot. On a dirt road lined with old blue and yellow wooden shops, Murugan stops and stands still, facing the camera. His eyes move towards a shop off-screen; his hand slowly touches the mala. Sound: evening crickets, faint shop murmur."),
("0:04-0:07","Same road, same dusk. Wide shot from behind, camera following slowly. Murugan walks away steadily past the shops with glowing yellow bulbs, the bead string visible at the back of his neck. He never turns around. Sound: bare footsteps on dirt."),
("0:07-0:08.5","Bright morning. Close-up. Malar's two hands hold the clay pot as two steel coins drop in onto a few others. No bracelets. Sound: clear clink of coins."),
("0:08.5-0:15","Same morning. Medium shot. Malar stands before a terracotta-coloured mud wall and a small white window, holding the pot. She looks up from it and breaks into a shy, bright smile. Hold. Sound: birds, light breeze.")])),
("4. நாள் 48, மறுநாள்","murugan-blue-shirt.png, murugan-black-shirt-mala.png",14.5,mk([MR+". The uploaded photo of the bearded man in black is the same man. He has two looks: LOOK A is a FULL short black beard, black shirt, mala, white cotton shawl on the shoulders. LOOK B is clean-shaven chin with moustache only, clean light-blue full-sleeve shirt, NO beads and NO shawl",B],[
("0:00-0:04.5","LOOK A. Misty forest hill path at sunrise. Medium shot, camera moving slowly back. Murugan climbs towards the camera, breathes in deeply and closes his eyes in peace. Sound: forest birds, footsteps on leaves."),
("0:04.5-0:08.5","Close-up, slow push-in, no face. A man's hands gently lay the coiled mala on a round brass plate beside white jasmine flowers, then withdraw. Soft window light. Sound: beads touching brass."),
("0:08.5-0:15","LOOK B. Blue evening, the same road of blue wooden shops with warm string lights. Medium shot, camera moving back with him. Murugan walks towards the camera at a steady pace, glances once at a shop off-screen, does not stop, and gives a small, calm smile. Nothing around his neck. Sound: footsteps, evening crickets.")])),
("5. நிறைந்த கலயம், பள்ளிப் பை, அப்பாவும் மகளும்","murugan-blue-shirt.png, malar.png, pot.png",12.67,mk([MR+". Clean chin, moustache only, light-blue half-sleeve shirt, white dhoti, no beads",G,P+". It is FULL of steel coins, exactly like the uploaded photo of the pot","BAG: one plain bright red school backpack with two straps"],[
("0:00-0:03","Morning. Close-up, slow push-in. The clay pot stands on a wooden window sill, heaped full of steel coins, dust floating in golden sunlight. One last coin lands on top. Sound: single coin clink."),
("0:03-0:06.5","Same morning. Medium shot. Malar stands in the doorway of the mud-walled house wearing the red backpack, both hands on its straps. She looks at the bag, then up with a proud, happy smile. Sound: birds, distant school bell."),
("0:06.5-0:15","Wide shot from behind, camera slowly rising. Murugan and Malar walk away hand in hand along a narrow path between bright green paddy fields towards coconut palms, the red backpack on her back. Her two braids are visible. They never turn around. Hold as they grow smaller. Sound: wind in the paddy, soft footsteps, birds.")]))]
o=["# மாலை / 48 DAYS: Google Flow prompts (5 x 15 விநாடி)\n"];t=0
for n,r,k,p in X:
    o.append(f"## Prompt {n}\n\nUpload செய்ய வேண்டிய படம்: `{r}`  \nபடத்தில்: {t:.2f} முதல் {t+k:.2f} வரை. 15 விநாடி clip-இல் முதல் **{k:.2f} விநாடி** மட்டும் வைக்கவும்.\n\n```text\n{p}\n```\n");t+=k
o.append(f"## முடிவு\n\n`title-card.mp4` ({t:.2f} முதல் 71.46 வரை) சேர்த்து, `maalai-audio.mp3`-ஐ 0:00-இலிருந்து வைக்கவும்.\n")
open("prompts.md","w").write("\n".join(o));print(t,[len(x[3]) for x in X])
