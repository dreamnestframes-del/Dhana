// node thumb.cjs <assetDir> <buildDir> <outDir> <json params>   renders the thumbnail layers (env GW = width)
const {chromium}=require('playwright'),fs=require('fs');const srv=require('./server.cjs');const [,,A,B,O,P]=process.argv,o=JSON.parse(P||'{}');
(async()=>{const s=await srv(A,B);const br=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await br.newPage();p.on('pageerror',e=>console.log('ERR',e.message));
 await p.goto(`http://127.0.0.1:${s.address().port}/?w=${process.env.GW||540}`);await p.evaluate('ready');
 for(const k of (o.only||['bg','lp0','lp1'])){const u=await p.evaluate(([k,q])=>thumb(k,q),[k,(k==='bg'?o.bg:o.lp)||{}]);fs.writeFileSync(`${O}/${k}.png`,Buffer.from(u.split(',')[1],'base64'))}
 await br.close();s.close()})();
