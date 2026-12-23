// Tamil captions and HUD -> transparent PNGs (browser text shaping). usage: node overlays.js timing.json outdir
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');
const [,,tj,out]=process.argv; fs.mkdirSync(out,{recursive:true});
const T=JSON.parse(fs.readFileSync(tj)); const font=fs.readFileSync(path.join(__dirname,'fonts/NotoSansTamil.ttf')).toString('base64');
(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:1080,height:420}});
await p.setContent(`<style>@font-face{font-family:T;src:url(data:font/ttf;base64,${font});font-weight:100 900}
*{margin:0}body{font-family:T,sans-serif;color:#fff;background:transparent}
#c{position:absolute;inset:0;padding:0 80px;display:flex;align-items:center;justify-content:center;text-align:center;font-size:66px;line-height:1.32;font-weight:800;text-wrap:balance;text-shadow:0 0 5px #041018,0 3px 8px #041018,0 0 26px #041018cc}
b{color:#ffc93c;font-weight:900}
.tag{position:absolute;left:0;top:0;background:#071521d9;border-left:7px solid #ffc93c;padding:12px 24px;font-size:36px;font-weight:600}
.hud{position:absolute;left:0;top:0;width:360px;box-sizing:border-box;background:#071521d9;border-left:7px solid #ffc93c;padding:16px 26px}
.n{font-size:92px;line-height:1.05;font-weight:800;font-variant-numeric:tabular-nums}.l{font-size:32px;font-weight:600;color:#c9dbe6}
.bar{height:10px;background:#ffffff30;margin-top:14px}.bar i{display:block;height:100%;background:#ffc93c}</style><div id=r></div>`);
await p.evaluate(()=>document.fonts.load('800 60px T','அ'));
const shot=async(h,f)=>{await p.evaluate(h=>{r.innerHTML=h},h);await p.screenshot({path:path.join(out,f),omitBackground:true})};
let i=0;for(const s of T.shots)for(const c of s.caps)await shot(`<div id=c><div>${c[2].replace(/\*(.+?)\*/g,'<b>$1</b>')}</div></div>`,`cap${i++}.png`);
await shot('<div class=tag>விளக்க மாதிரி</div>','tag.png');
for(let v=0;v<=240;v+=4)await shot(`<div class=hud><div class=l>வேகம்</div><div class=n>${v}</div><div class=l>கி.மீ / மணி</div><div class=bar><i style="width:${v/2.4}%"></i></div></div>`,`v${v}.png`);
await b.close()})();
