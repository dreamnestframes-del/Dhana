const {chromium}=require('playwright');const fs=require('fs');
const F='/tmp/claude-0/s/224369515017/scratchpad/fonts/node_modules/@fontsource/';
const b=(n,w,s)=>{const p=`${F}${n}/files/${n}-${s}-${w}-normal.woff2`;return fs.existsSync(p)?`@font-face{font-family:'${n}';font-weight:${w};src:url(data:font/woff2;base64,${fs.readFileSync(p).toString('base64')});${s=='tamil'?'unicode-range:U+0B80-0BFF,U+200C-200D,U+25CC;':'unicode-range:U+0000-00FF,U+2000-206F;'}}`:''};
const css=[['arima',700],['arima',400],['mukta-malar',400],['mukta-malar',500]].flatMap(([n,w])=>['tamil','latin'].map(s=>b(n,w,s))).join('');
const base=`*{margin:0}body{width:1920px;height:824px;background:transparent;color:#f4ead6;text-align:center;font-family:'mukta-malar'}`;
const sub=(t,e)=>`<style>${css}${base}.s{position:absolute;bottom:42px;width:100%;text-shadow:0 2px 8px #000c,0 0 2px #000}.t{font-size:44px;line-height:1.35}.e{font-size:28px;opacity:.88}</style><div class=s><div class=t>${t}</div><div class=e>${e}</div></div>`;
const cards={
sub10:sub('“இது தங்கம் இல்ல… நம்ம ஊரோட நாளைய சோறு.”','This is not gold… it is our village’s food for tomorrow.'),
quote:`<style>${css}${base}.q{position:absolute;top:300px;width:100%}.t{font-size:64px;line-height:1.5}.e{font-size:30px;opacity:.8;margin-top:14px}</style><div class=q><div class=t>விதையைக் காப்பவன், ஊரைக் காக்கிறான்.</div><div class=e>Who saves the seed, saves the village.</div></div>`,
title:`<style>${css}${base}.q{position:absolute;top:210px;width:100%}.t{font:700 230px/1.35 arima;color:#f1d08a;text-shadow:0 6px 30px #0009}.e{font-size:34px;letter-spacing:.32em;margin-top:6px;padding-left:.32em}</style><div class=q><div class=t>பானை</div><div class=e>THE POT</div></div>`};
(async()=>{const br=await chromium.launch();const p=await br.newPage({viewport:{width:1920,height:824}});for(const k in cards){await p.setContent(cards[k]);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:`card_${k}.png`,omitBackground:true})}await br.close()})();
