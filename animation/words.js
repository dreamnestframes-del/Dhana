// Word-by-word captions: one transparent PNG per spoken word. usage: node words.js words.json outdir
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');
const [,,wj,out]=process.argv; fs.mkdirSync(out,{recursive:true}); const W=JSON.parse(fs.readFileSync(wj));
const font=fs.readFileSync(path.join(__dirname,'fonts/NotoSansTamil.ttf')).toString('base64');
// groups of up to 3 words that never run across a sentence end
let g=[],G=[]; W.forEach((w,i)=>{g.push(i); const len=g.map(k=>W[k].w).join(' ').length; const nx=W[i+1];
 if(g.length>=3||len>=22||/[.!?,]$/.test(w.w)&&g.length>1||/[.!?]$/.test(w.w)||!nx||nx.s-w.e>.45||len+nx.w.length>28){G.push(g);g=[]}});
(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:1080,height:360}});
await p.setContent(`<style>@font-face{font-family:T;src:url(data:font/ttf;base64,${font});font-weight:100 900}*{margin:0}body{background:transparent;font-family:T,sans-serif}
#c{position:absolute;inset:0;padding:0 60px;display:flex;flex-wrap:wrap;gap:6px 20px;align-items:center;align-content:center;justify-content:center;font-size:84px;line-height:1.35;font-weight:900;color:#fff;-webkit-text-stroke:14px #05090f;paint-order:stroke fill;filter:drop-shadow(0 6px 10px #000b)}
.n{color:#ffd21f;font-size:94px}.h{visibility:hidden}</style><div id=c></div>`);
await p.evaluate(()=>document.fonts.load('900 60px T','அ')); const idx=[];
for(const gr of G)for(const i of gr){await p.evaluate(([ws,n])=>{c.innerHTML=ws.map((w,k)=>`<span class="${k==n?'n':k>n?'h':''}">${w}</span>`).join('')},[gr.map(k=>W[k].w.replace(/[.,]$/,'')),gr.indexOf(i)]);
 await p.screenshot({path:path.join(out,`w${i}.png`),omitBackground:true}); idx.push({i,s:W[i].s,last:i==gr[gr.length-1],e:W[i].e})}
fs.writeFileSync(path.join(out,'index.json'),JSON.stringify(idx)); await b.close(); console.log(G.length,'groups',W.length,'words')})();
