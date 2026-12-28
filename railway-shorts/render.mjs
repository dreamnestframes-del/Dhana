// node render.mjs <clip 1-12> <out.mp4|--stills t1,t2,... dir> [fps] [scale]
import {createRequire} from 'module';import {spawn} from 'child_process';import fs from 'fs';import esbuild from 'esbuild';
const {chromium}=createRequire(import.meta.url)('playwright');
const [,,clip,out,a3,a4]=process.argv,stills=out=='--stills';const fps=stills?24:+(a3||24),scale=+(process.env.SCALE||1);
const b=await esbuild.build({entryPoints:[new URL('src/main.js',import.meta.url).pathname],bundle:true,write:false,format:'iife',loader:{'.woff2':'dataurl'}});
const br=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const pg=await br.newPage();pg.on('console',m=>/error/i.test(m.type())&&console.log(m.text()));pg.on('pageerror',e=>console.log('ERR',e.message));
await pg.setContent('<body></body>');await pg.addScriptTag({content:b.outputFiles[0].text});await pg.evaluate(([i,s])=>init(i,s),[clip-1,scale]);
const shot=async t=>Buffer.from((await pg.evaluate(t=>frame(t),t)).split(',')[1],'base64');
if(stills){for(const t of a3.split(',')){const T=Date.now();fs.writeFileSync(`${a4}/c${String(clip).padStart(2,'0')}_${t}.jpg`,await shot(+t));const w=await pg.evaluate(()=>warn);console.log(clip,t,Date.now()-T+'ms',w.length?JSON.stringify(w):'')}}
else{const f=spawn('ffmpeg',['-y','-v','error','-f','image2pipe','-c:v','mjpeg','-r',fps,'-i','-','-c:v','libx264','-crf','18','-preset','medium','-pix_fmt','yuv420p','-r',fps,out],{stdio:['pipe','inherit','inherit']});
 const n=+(process.env.FRAMES||fps*10);/* FRAMES: fit the 10 s scene to a narration length */for(let i=0;i<n;i++){const j=await shot(i/n*10);if(!f.stdin.write(j))await new Promise(r=>f.stdin.once('drain',r))}f.stdin.end();await new Promise(r=>f.on('close',r));console.log('done',clip)}
await br.close();
