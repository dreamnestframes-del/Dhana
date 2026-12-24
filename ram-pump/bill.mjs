// draws the electricity bill texture -> build/bill.png
import {createRequire} from 'module'; const {chromium}=createRequire('/')('playwright'); import fs from 'fs';
const f=fs.readFileSync('fonts/NotoSansTamil.ttf').toString('base64');
const v=[34,40,36,42,45,41,48,58,96];
const b=await chromium.launch(); const p=await b.newPage({viewport:{width:900,height:1200}});
await p.setContent(`<style>@font-face{font-family:T;src:url(data:font/ttf;base64,${f});font-weight:100 900}*{margin:0;box-sizing:border-box}
body{background:#f6f1e4;font-family:T,sans-serif;color:#20343a;padding:60px;height:1200px;border-top:26px solid #0f6e6a}
h1{font-size:84px;font-weight:800}.r{display:flex;align-items:center;gap:34px}.l{height:14px;background:#b9c2c0;margin:20px 0;border-radius:7px}
.g{display:flex;align-items:flex-end;gap:20px;height:430px;border-bottom:6px solid #20343a;margin:36px 0}.g i{flex:1;background:#1f938b}.g i:last-child{background:#d8261c}
.t{border:8px solid #d8261c;color:#d8261c;font-size:104px;font-weight:900;text-align:center;padding:10px}</style>
<div class=r><svg width=130 height=130 viewBox="0 0 10 10"><circle cx=5 cy=5 r=5 fill=#0f6e6a /><path d="M5.8 1.3 2.7 5.6h2L4.1 8.8l3.3-4.5H5.3z" fill=#ffd23c /></svg><h1>மின் கட்டணம்</h1></div>
<div class=l style="width:70%"></div><div class=l style="width:88%"></div><div class=g>${v.map(x=>`<i style="height:${x}%"></i>`).join('')}</div><div class=t>₹ 4,860</div>`);
await p.evaluate(()=>document.fonts.ready); await p.screenshot({path:'build/bill.png'}); await b.close();
