const fs=require('fs');process.chdir('/tmp/claude-0/s/224369515017/scratchpad/work');const {chromium}=require('playwright');
const src=fs.readFileSync('cards_story.js','utf8');eval(src.slice(src.indexOf('const F='),src.indexOf('const cards=')).replace(/const /g,'var '));
const g=s=>`<span style=color:#f1c56a>${s}</span>`;
const day=(a)=>`<style>${css}${base}.d{position:absolute;top:38px;left:64px;text-align:left;text-shadow:0 2px 12px #000,0 0 4px #000}.t{font:700 50px/1.2 arima;color:#ffdf94}.e{font-size:22px;letter-spacing:.28em}</style><div class=d><div class=t>நாள் ${a}</div><div class=e>DAY ${a}</div></div>`;
const C={
"01":["முருகன் கூலி வாங்கினா, நேரா கடைக்குத்தான் போவான்.","Every day’s wage took Murugan straight to the liquor shop."],
"02":["வீட்டு வாசல்ல, மகள் மலர் தினமும் காத்திருப்பா.","At the doorstep, his daughter Malar waited every night."],
"03":["அவளோட காசுக் கலயம் எப்பவும் காலிதான்.","Her savings pot was always empty."],
"04a":[g("குருசாமி:")+" “ஒரு மண்டலம், சாமி…","Guruswami: One mandalam…"],"04b":["48 நாள் மாலை போட்டு, குடிக்காம விரதம் இரு.”","Wear the mala for 48 days, and keep the vow without drink."],
"05":["முருகன் மாலை போட்டான்.","Murugan put on the sacred mala."],
"06":["முதல் நாள்… குளிர்ல உடம்பு நடுங்குச்சு.","The first day… his body shivered in the cold."],
"07a":["அதே கடை. கால் நின்னுச்சு.","The same shop. His feet stopped."],
"07b":["ஆனா கழுத்துல மாலை இருந்துச்சு… நடந்து போயிட்டான்.","But the mala was around his neck… he walked on."],
"09":["மலரோட கலயத்துல, முதல் காசு விழுந்துச்சு.","The first coins fell into Malar’s pot."],
"10":["48-ஆம் நாள்… மலை ஏறினான்.","On the 48th day… he climbed the hill."],
"11":["விரதம் முடிஞ்சுது. மாலையைக் கழட்டினான்.","The vow was complete. He took off the mala."],
"12a":["மறுநாள்… அதே கடை. கழுத்துல மாலை இல்ல.","The next day… the same shop. No mala this time."],
"12b":["ஆனாலும்… கால் நிக்கல.","And still… his feet did not stop."],
"08":["கலயம் நிரம்புச்சு.","The pot was full."],
"13":["மலருக்குப் புதுப் பள்ளிப் பை வந்துச்சு.","Malar got a new school bag."],
"14":["மாலை கழுத்தை விட்டுப் போச்சு… பழக்கம், மனசுல நின்னுடுச்சு.","The mala left his neck… the habit stayed in his heart."]};
const cards={};for(const k in C)cards['c'+k]=sub(...C[k]);for(const d of [1,12,30,48])cards['d'+d]=day(d);
const T=fs.readFileSync('cards_film.js','utf8');cards.title=`<style>${css}${base}.q{position:absolute;top:170px;width:100%}.t{font:700 220px/1.35 arima;color:#f1d08a;text-shadow:0 6px 30px #0009}.e{font-size:32px;letter-spacing:.32em;padding-left:.32em}</style><div class=q><div class=t>மாலை</div><div class=e>48 DAYS</div></div>`;
cards.film=`<style>${css}${base}.q{position:absolute;top:640px;width:100%}.t{font-size:30px;letter-spacing:.1em;opacity:.62}</style><div class=q><div class=t>Film by R. Dhanasekaran</div></div>`;
(async()=>{const br=await chromium.launch();const p=await br.newPage({viewport:{width:1920,height:824}});for(const k in cards){await p.setContent(cards[k]);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:`m2/${k}.png`,omitBackground:true})}await br.close()})();
