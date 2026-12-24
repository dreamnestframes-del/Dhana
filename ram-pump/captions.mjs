// caption and step-label images (1080x1920 transparent / label size) -> build/cap
import {createRequire} from 'module'; const {chromium}=createRequire('/')('playwright'); import fs from 'fs';
const T=JSON.parse(fs.readFileSync('build/timing.json')); const f=fs.readFileSync('fonts/NotoSansTamil.ttf').toString('base64'); fs.mkdirSync('build/cap',{recursive:true});
const css=`@font-face{font-family:T;src:url(data:font/ttf;base64,${f});font-weight:100 900}*{margin:0}body{background:transparent;font-family:T,'Noto Sans',sans-serif}`;
const b=await chromium.launch(); const p=await b.newPage({viewport:{width:1080,height:1920}}); let i=0;
for(const s of T.shots)for(const c of s.caps){
 const h=c[2].replace(/\*(.+?)\*/g,'<b>$1</b>');
 await p.setContent(`<style>${css}.c{position:absolute;left:80px;right:80px;top:${s.id=='bill'?1530:1330}px;text-align:center;font-size:72px;line-height:1.36;font-weight:800;color:#fff;-webkit-text-stroke:14px #0b1518;paint-order:stroke fill;text-wrap:balance}b{color:#ffd23c;font-weight:900}</style><div class=c>${h}</div>`);
 await p.evaluate(()=>document.fonts.ready); await p.screenshot({path:`build/cap/c${String(i++).padStart(2,'0')}.png`,omitBackground:true});}
for(const [k,t] of [[2,'2-வது படி'],[8,'8-வது படி']]){
 await p.setContent(`<style>${css}div{display:inline-block;background:#ffd23c;color:#14242a;font-weight:900;font-size:54px;padding:8px 30px 12px;border-radius:18px;white-space:nowrap}</style><div>${t}</div>`);
 await p.evaluate(()=>document.fonts.ready); await (await p.$('div')).screenshot({path:`build/cap/l${k}.png`,omitBackground:true});}
await b.close();
