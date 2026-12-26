// thumbnail stills + big text -> build/thumb/thumbnail-*.jpg   (stills come from thumb.py)
import {createRequire} from 'module'; const {chromium}=createRequire('/')('playwright'); import fs from 'fs';
const b64=f=>fs.readFileSync(f).toString('base64'), font=b64('fonts/NotoSansTamil.ttf'), logo=b64('build/thumb/logo.png') /* channel logo, cut to its circle */;
const arrow=(d,w)=>`<g fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="${d}" stroke="#0b1518" stroke-width="${w*1.75}"/><path d="${d}" stroke="#ffd21f" stroke-width="${w}"/></g>`;
// lightning bolt in a red "no" ring, r=100 about 0,0
const nobolt=(x,y,s)=>`<g transform="translate(${x},${y}) scale(${s})"><circle r="112" fill="#0b1518"/><circle r="100" fill="#fff"/><path d="M14-72L-44 12H-6L-18 72L44-14H6Z" fill="#ffb800" stroke="#0b1518" stroke-width="7" stroke-linejoin="round"/><circle r="88" fill="none" stroke="#e5201b" stroke-width="24"/><path d="M-62-62L62 62" stroke="#e5201b" stroke-width="24"/></g>`;
const NAME='ஹைட்ராலிக் ராம் பம்ப்';                               // yellow name band on every thumbnail; band:[left,top,width]
const T=[
 {n:1,img:'pump',W:1080,H:1920,box:[60,85,960],band:[50,1590,980],l:[['இது என்ன',0,.84,8],['பம்ப்?!',1,.96]],shade:'linear-gradient(#0a2a50dd 8%,#0a2a5000 38%)',svg:''},
 {n:2,img:'stairs',W:1080,H:1920,box:[60,85,960],band:[50,1660,980],l:[['கரண்ட்',1,.8,8],['இல்லாத பம்ப்!',0,1]],shade:'linear-gradient(#0a2a50cc,#0a2a5000 42%)',
  svg:arrow('M690 1560C720 1420 770 1260 850 1000M757 1085L850 1000L895 1117',44)},
 {n:3,img:'pots',W:1080,H:1920,box:[60,85,960],band:[50,1600,980],l:[['ஒரே ராத்திரி',0,.84,20],['48 குடம்!',1,1]],shade:'linear-gradient(#04203acc 20%,#04203a00 45%)',svg:''},
 {n:4,img:'pumpw',W:1920,H:1080,box:[50,60,800],band:[50,860,1130],l:[['இது என்ன',0,1],['பம்ப்?!',1,.96]],shade:'linear-gradient(100deg,#04203ae6 25%,#04203a00 58%)',svg:''}];
const b=await chromium.launch();
for(const t of T){
 const p=await b.newPage({viewport:{width:t.W,height:t.H}}); const [x,y,w]=t.box;
 await p.setContent(`<style>@font-face{font-family:T;src:url(data:font/ttf;base64,${font});font-weight:100 900}*{margin:0}body{width:${t.W}px;height:${t.H}px;overflow:hidden;font-family:T,'Noto Sans',sans-serif}
 img:not(.b),.s,svg{position:absolute;inset:0;width:100%;height:100%}img:not(.b){filter:brightness(1.12) contrast(1.08) saturate(1.38)}
 .t{position:absolute;left:${x}px;top:${y}px;width:${w}px;text-align:center}.t div{line-height:1.28;white-space:nowrap}.t span{display:inline-block;font-weight:900;color:#fff;paint-order:stroke fill;-webkit-text-stroke:.17em #0b1518;filter:drop-shadow(0 .05em .03em #000a)}.t .y{color:#ffd21f}.b{position:absolute;top:${t.H>t.W?30:40}px;right:${t.H>t.W?30:40}px;width:130px;border-radius:50%;opacity:.8}.n{position:absolute;left:${t.band[0]}px;top:${t.band[1]}px;width:${t.band[2]}px;text-align:center;background:#ffd21f;border:9px solid #0b1518;box-sizing:border-box;border-radius:34px;padding:8px 0 16px;line-height:1.3;white-space:nowrap}.n span{font-weight:900;color:#0b1518}</style>
 <img src="data:image/png;base64,${b64(`build/thumb/${t.img}.png`)}"><div class=s style="background:${t.shade}"></div><svg viewBox="0 0 ${t.W} ${t.H}">${t.svg}</svg>
 <div class=t>${t.l.map(l=>`<div style="text-align:${l[3]?'left':'center'}${l[3]?';margin-bottom:'+l[3]+'px':''}"><span class="${l[1]?'y':''}" data-k="${l[2]}">${l[0]}</span></div>`).join('')}</div><div class=n><span data-w="${t.band[2]-90}">${NAME}</span></div><img class=b src="data:image/png;base64,${logo}">`);
 await p.evaluate(async w=>{await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode()));for(const s of document.querySelectorAll('.t span')){s.style.fontSize='100px';s.style.fontSize=Math.min(250,100*w*s.dataset.k/(s.offsetWidth+17))+'px'} const n=document.querySelector('.n span'); n.style.fontSize='100px'; n.style.fontSize=100*n.dataset.w/n.offsetWidth+'px'},w);
 await p.screenshot({path:`build/thumb/thumbnail-${t.n}.jpg`,type:'jpeg',quality:93}); await p.close();}
await b.close();
