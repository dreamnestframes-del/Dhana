// node render.cjs <assetDir> <buildDir> stills <out> t1,t2,..   |   seg <out.mp4> <fromFrame> <toFrame>   (env GW=3D width, FPS)
const {chromium}=require('playwright'),{spawn}=require('child_process'),fs=require('fs');const srv=require('./server.cjs');
const [,,A,B,mode,o,a,b]=process.argv,FPS=+(process.env.FPS||25);
(async()=>{const s=await srv(A,B);const br=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await br.newPage({viewport:{width:1080,height:1920}});p.on('console',m=>{if(!/GL Driver/.test(m.text()))console.log(m.text().slice(0,400))});p.on('pageerror',e=>console.log('ERR',e.message,e.stack?.slice(0,400)));
 await p.goto(`http://127.0.0.1:${s.address().port}/?w=${process.env.GW||720}`);await p.evaluate('ready');
 const get=async t=>Buffer.from((await p.evaluate(`jpg(${t})`)).split(',')[1],'base64');
 if(mode==='info')console.log(await p.evaluate('DUR'),JSON.stringify(await p.evaluate('SH')));
 else if(mode==='stills'){for(const x of a.split(',')){const t0=Date.now();fs.writeFileSync(`${o}/s${String(+x).padStart(6,'0')}.jpg`,await get(+x));console.log(x,Date.now()-t0)}}
 else{const f=spawn('ffmpeg',['-y','-v','error','-f','image2pipe','-c:v','mjpeg','-r',FPS,'-i','-','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-threads','1',o],{stdio:['pipe','inherit','inherit']});for(let i=+a;i<+b;i++){const d=await get(i/FPS);if(!f.stdin.write(d))await new Promise(r=>f.stdin.once('drain',r));if((i-a)%50===0)console.log(o,i-a,'/',b-a)}f.stdin.end();await new Promise(r=>f.on('close',r));console.log('DONE',o)}
 await br.close();s.close()})();
