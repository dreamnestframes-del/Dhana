// On-screen labels for film.py. usage: node labels.js outdir
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'); const out=process.argv[2]; fs.mkdirSync(out,{recursive:true});
const font=fs.readFileSync(path.join(__dirname,'fonts/NotoSansTamil.ttf')).toString('base64');
const T=(t,c='#ffd21f')=>`<div class=t style="border-color:${c}">${t}</div>`;
const L={km3:T('ஏர்போர்ட் ரன்வே<b>3 கி.மீ</b>'),ship:T('கப்பல்<b>260 மீ</b>','#4fd8ff'),m100:T('நிக்க வேண்டிய தூரம்<b>≈ 100 மீ</b>'),
ok:T('<b style="color:#4dff9a">✓ சரியான உயரம்</b>','#4dff9a'),hi:T('<b style="color:#ffc04d">▲ ரொம்ப உயரம்</b>','#ffc04d'),lo:T('<b style="color:#ff6a55">▼ ரொம்ப கீழ</b>','#ff6a55'),
full:T('<b style="color:#ff9a4d">ஃபுல் பவர்!</b>','#ff9a4d'),angle:T('<b style="color:#4dff9a">சாய்வான பாதை</b>','#4dff9a'),cars:T('<b>70 கார்கள்</b>ஒவ்வொண்ணும் 100 கி.மீ வேகத்துல'),
tag:`<div class="t s">விளக்க மாதிரி</div>`,piston:T('<b>பிஸ்டன்</b>'),valve:T('<b>சின்ன வால்வு</b>'),sec:T('<b>≈ 3 செகண்ட்</b>'),ski:T('<b>ஸ்கி-ஜம்ப்</b>மேல் நோக்கி வளைவு'),wind:T('<b>≪ எதிர் காத்து</b>','#4fd8ff'),
sub:`<div class=sub><svg width=62 height=44><rect width=62 height=44 rx=11 fill=#fff /><path d="M25 12l18 10-18 10z" fill=#e02020 /></svg>SUBSCRIBE</div>`};
(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:900,height:300}});
await p.setContent(`<style>@font-face{font-family:T;src:url(data:font/ttf;base64,${font});font-weight:100 900}*{margin:0}body{font-family:T,sans-serif;background:transparent}
.t,.sub{display:inline-block}.t{background:#050d16d0;border-left:9px solid;padding:14px 30px 16px;color:#dce8f0;font-size:36px;font-weight:600}.t b{display:block;font-size:66px;font-weight:900;color:#fff;line-height:1.25}
.s{border-color:#ffd21f;font-size:32px;padding:10px 22px}.sub{background:#e02020;color:#fff;font-size:58px;font-weight:900;border-radius:60px;padding:22px 52px;display:inline-flex;gap:24px;align-items:center}</style><div id=r style="display:inline-block"></div>`);
await p.evaluate(()=>document.fonts.load('900 60px T','அ'));
for(const k in L){await p.evaluate(h=>{r.innerHTML=h},L[k]); await (await p.$('#r > *')).screenshot({path:path.join(out,k+'.png'),omitBackground:true})}
await b.close()})();
