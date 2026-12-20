// Generates the Google Text-to-Speech deliverables from the single timing source (web/src/timeline-data.js):
//   script/narration_ta.txt          plain Tamil script, one block per scene, with timing
//   script/ssml/scene_XX.ssml        one SSML file per scene (paste into Google TTS, save as scene_XX.mp3)
//   script/tts_requests/scene_XX.json  ready request bodies for the text:synthesize REST API
// Usage: node render/make_tts_prompt.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { SCENES, SCENE_LEN, NARRATION_START, NARRATION_MAX_END } from '../web/src/timeline-data.js';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dir = (p) => { fs.mkdirSync(path.join(root, p), { recursive: true }); return path.join(root, p); };
const ssmlDir = dir('script/ssml'), reqDir = dir('script/tts_requests');
const pad = (n) => String(n).padStart(2, '0');
const fmt = (s) => `${Math.floor(s / 60)}:${(s % 60).toFixed(2).padStart(5, '0')}`;
const esc = (t) => t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

// starting speaking rate by text length (the voice-fitting script corrects any remaining overrun)
const rateFor = (n) => (n <= 140 ? 1.0 : n <= 170 ? 1.06 : 1.12);

// short pauses: sentence end 350 ms, ':' or ';' 250 ms, ',' 150 ms
function toSSML(text, rate) {
  let body = esc(text)
    .replace(/([.?!])\s+/g, '$1 <break time="350ms"/> ')
    .replace(/([:;])\s+/g, '$1 <break time="250ms"/> ')
    .replace(/,\s+/g, ', <break time="150ms"/> ');
  return `<speak>\n  <prosody rate="${Math.round(rate * 100)}%" pitch="-1st">\n    ${body}\n  </prosody>\n</speak>\n`;
}

let all = 'Google Text-to-Speech — 18 காட்சிகள் (ஒவ்வொன்றையும் தனியாக SSML பெட்டியில் ஒட்டி, scene_XX.mp3 ஆகச் சேமிக்கவும்)\nகுரல்: ta-IN ஆண் குரல் (பரிந்துரை ta-IN-Wavenet-B) · MP3 · ஒவ்வொரு கிளிப்பும் 9.15 வினாடிக்குள்\n\n';
let txt = 'நகரும் படிக்கட்டின் ஓரத்தில் ஏன் பிரஷ் வைக்கப்பட்டுள்ளது? — விவரணை உரை (தமிழ்)\n';
txt += `மொத்தம் ${SCENES.length} காட்சிகள் × ${SCENE_LEN} வினாடி = ${SCENES.length * SCENE_LEN} வினாடி\n`;
txt += `ஒவ்வொரு காட்சியிலும் குரல் ${NARRATION_START} வினாடியில் தொடங்கி ${NARRATION_MAX_END} வினாடிக்குள் முடிய வேண்டும் (அதிகபட்சம் ${(NARRATION_MAX_END - NARRATION_START).toFixed(2)} வினாடி).\n\n`;

for (const s of SCENES) {
  const t0 = (s.id - 1) * SCENE_LEN, rate = rateFor(s.narration.length);
  txt += `[காட்சி ${pad(s.id)}] ${s.title}\n`;
  txt += `வீடியோவில் தொடக்கம்: ${fmt(t0 + NARRATION_START)}  ·  முடிய வேண்டியது: ${fmt(t0 + NARRATION_MAX_END)}  ·  பரிந்துரை வேகம்: ${rate.toFixed(2)}\n`;
  txt += `கோப்பின் பெயர்: scene_${pad(s.id)}.mp3\n${s.narration}\n\n`;
  fs.writeFileSync(path.join(ssmlDir, `scene_${pad(s.id)}.ssml`), toSSML(s.narration, rate));
  all += `===== scene_${pad(s.id)}.mp3  (வீடியோவில் ${fmt(t0 + NARRATION_START)} முதல், ${fmt(t0 + NARRATION_MAX_END)}-க்குள்) — ${s.title} =====\n` + toSSML(s.narration, rate) + '\n';
  const req = {
    input: { ssml: toSSML(s.narration, 1.0) },
    voice: { languageCode: 'ta-IN', name: 'ta-IN-Wavenet-B', ssmlGender: 'MALE' },
    audioConfig: { audioEncoding: 'MP3', speakingRate: rate, pitch: -1.0, sampleRateHertz: 48000, effectsProfileId: ['headphone-class-device'] },
  };
  fs.writeFileSync(path.join(reqDir, `scene_${pad(s.id)}.json`), JSON.stringify(req, null, 2) + '\n');
}
fs.writeFileSync(path.join(root, 'script/narration_ta.txt'), txt);
fs.writeFileSync(path.join(root, 'script/ALL_SCENES_SSML.txt'), all);
// ONE prompt for the whole film (Gemini-TTS voices in Google AI Studio / Cloud Text-to-Speech).
// Timing is fixed afterwards by render/add_voice.py, which cuts the single audio file at the 17 long
// paragraph pauses and places each paragraph exactly at its scene's start (+0.25 s).
let single = `Read the Tamil narration below aloud. Follow these directions; do not read the directions themselves.

VOICE: one adult male narrator for an educational engineering documentary. Calm, warm, confident and very clear. Standard, neutral Tamil pronunciation, the way a Coimbatore news reader would speak formal Tamil: no slang, no exaggerated regional accent. Friendly, not dramatic, no excitement, no sing-song.

PACE: steady and unhurried, but each paragraph must take about 8 to 9 seconds and never more than 9 seconds. Speak the longer paragraphs a little faster so that they also fit.

PAUSES (very important): after every paragraph, stay completely silent for 2 seconds before starting the next paragraph. Inside a paragraph keep pauses short: about 0.3 seconds at a full stop and a very short breath at a comma. Never pause for long in the middle of a paragraph.

PRONUNCIATION: பிரஷ் = "brush", எஸ்கலேட்டர் = "escalator". Read the question in the first paragraph with a gentle rising tone. Say the last sentence slowly and warmly.

Read only the Tamil text, all ${SCENES.length} paragraphs, in this order.

TAMIL NARRATION:

${SCENES.map((x) => x.narration).join('\n\n')}
`;
fs.writeFileSync(path.join(root, 'script/SINGLE_PROMPT_GOOGLE_TTS.txt'), single);
console.log('wrote script/narration_ta.txt, script/ssml/*.ssml, script/tts_requests/*.json');
