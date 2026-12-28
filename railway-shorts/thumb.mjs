// node thumb.mjs <expression|compose> <out>
import {createRequire} from 'module';import fs from 'fs';import esbuild from 'esbuild';
const {chromium}=createRequire(import.meta.url)('playwright');const [,,mode,out]=process.argv;
const b=await esbuild.build({entryPoints:[new URL('src/thumb.js',import.meta.url).pathname],bundle:true,write:false,format:'iife',loader:{'.woff2':'dataurl'}});
const br=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const pg=await br.newPage();pg.on('pageerror',e=>console.log('ERR',e.message));
await pg.setContent('<body></body>');await pg.addScriptTag({content:b.outputFiles[0].text});await pg.evaluate(()=>start());
if(mode=='compose')fs.writeFileSync(out,Buffer.from((await pg.evaluate(()=>compose())).split(',')[1],'base64'));
else for(const[k,a]of Object.entries(JSON.parse(mode)))if(a=='keys')console.log(k,await pg.evaluate(i=>keys(i),+k));else fs.writeFileSync(`${out}/${k}.jpg`,Buffer.from((await pg.evaluate(a=>shotURL(...a),a)).split(',')[1],'base64'));
await br.close();
