// thumbnail stills + big text -> build/thumb/thumbnail-*.jpg   (stills come from thumb.py)
import {createRequire} from 'module'; const {chromium}=createRequire('/')('playwright'); import fs from 'fs';
const b64=f=>fs.readFileSync(f).toString('base64'), font=b64('fonts/NotoSansTamil.ttf'), logo=b64('build/thumb/logo.png') /* channel logo, cut to its circle */;
const arrow=(d,w)=>`<g fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="${d}" stroke="#0b1518" stroke-width="${w*1.75}"/><path d="${d}" stroke="#ffd21f" stroke-width="${w}"/></g>`;
// lightning bolt in a red "no" ring, r=100 about 0,0
const nobolt=(x,y,s)=>`<g transform="translate(${x},${y}) scale(${s})"><circle r="112" fill="#0b1518"/><circle r="100" fill="#fff"/><path d="M14-72L-44 12H-6L-18 72L44-14H6Z" fill="#ffb800" stroke="#0b1518" stroke-width="7" stroke-linejoin="round"/><circle r="88" fill="none" stroke="#e5201b" stroke-width="24"/><path d="M-62-62L62 62" stroke="#e5201b" stroke-width="24"/></g>`;
const T=[
 {n:1,img:'stairs',W:1080,H:1920,box:[60,85,960],l:[['கரண்டே',1,.74,52],['வேண்டாம்!',0,1]],shade:'linear-gradient(#0a2a50cc,#0a2a5000 42%)',
  svg:arrow('M650 1700C690 1500 750 1300 850 1000M757 1085L850 1000L895 1117',44)+nobolt(900,1560,1.15)},
 {n:2,img:'jet',W:1080,H:1920,box:[50,1395,980],l:[['வால்வை மூடினா',0,.98],['இப்படியா?!',1,1]],shade:'linear-gradient(#06141c00 73%,#06141ce0 77%)',svg:''},
 {n:3,img:'pots',W:1080,H:1920,box:[60,85,960],l:[['ஒரே ராத்திரி',0,.74,100],['48 குடம்!',1,1]],shade:'linear-gradient(#04203acc 20%,#04203a00 45%)',svg:nobolt(540,1650,1.1)},
 {n:4,img:'stairsw',W:1920,H:1080,box:[50,60,900],l:[['கரண்டே',1,1],['வேண்டாம்!',0,1]],shade:'linear-gradient(100deg,#04203acc 20%,#04203a00 55%)',
  svg:arrow('M1010 960C1080 830 1160 690 1290 520M1190 570L1290 520L1296 632',36)+nobolt(200,850,1.25)}];
const b=await chromium.launch();
for(const t of T){
 const p=await b.newPage({viewport:{width:t.W,height:t.H}}); const [x,y,w]=t.box;
 await p.setContent(`<style>@font-face{font-family:T;src:url(data:font/ttf;base64,${font});font-weight:100 900}*{margin:0}body{width:${t.W}px;height:${t.H}px;overflow:hidden;font-family:T,'Noto Sans',sans-serif}
 img:not(.b),.s,svg{position:absolute;inset:0;width:100%;height:100%}img:not(.b){filter:brightness(1.12) contrast(1.08) saturate(1.38)}
 .t{position:absolute;left:${x}px;top:${y}px;width:${w}px;text-align:center}.t div{line-height:1.28;white-space:nowrap}.t span{display:inline-block;font-weight:900;color:#fff;paint-order:stroke fill;-webkit-text-stroke:.17em #0b1518;filter:drop-shadow(0 .05em .03em #000a)}.t .y{color:#ffd21f}.b{position:absolute;top:${t.H>t.W?30:40}px;right:${t.H>t.W?30:40}px;width:250px;border-radius:50%;box-shadow:0 6px 22px #000a}</style>
 <img src="data:image/png;base64,${b64(`build/thumb/${t.img}.png`)}"><div class=s style="background:${t.shade}"></div><svg viewBox="0 0 ${t.W} ${t.H}">${t.svg}</svg>
 <div class=t>${t.l.map(l=>`<div style="text-align:${l[3]?'left':'center'}${l[3]?';margin-bottom:'+l[3]+'px':''}"><span class="${l[1]?'y':''}" data-k="${l[2]}">${l[0]}</span></div>`).join('')}</div><img class=b src="data:image/png;base64,${logo}">`);
 await p.evaluate(async w=>{await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode()));for(const s of document.querySelectorAll('span')){s.style.fontSize='100px';s.style.fontSize=Math.min(250,100*w*s.dataset.k/(s.offsetWidth+17))+'px'}},w);
 await p.screenshot({path:`build/thumb/thumbnail-${t.n}.jpg`,type:'jpeg',quality:93}); await p.close();}
await b.close();
