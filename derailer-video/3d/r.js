const{chromium}=require('playwright'),fs=require('fs');(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>console.log('ERR',e.message));await p.goto('file://'+__dirname+'/i.html');await p.waitForFunction('window.ready');await p.evaluate(()=>document.fonts.ready);
const test=process.argv[2]=='test';const jobs=test?process.argv.slice(3).map(x=>x.split(':')):[process.argv.slice(2)];
let t0=Date.now(),n=0;if(test)for(const[s,t]of jobs){await p.evaluate(([s,t])=>frame(s,t),[s,+t]);await p.screenshot({path:`x_${s}_${t}.png`});n++}
else{const[s,d]=jobs[0];fs.mkdirSync('f'+s,{recursive:true});for(let i=0;i<d*24;i++){await p.evaluate(([s,t])=>frame(s,t),[s,i/24]);await p.screenshot({path:`f${s}/${String(i).padStart(4,'0')}.jpg`,type:'jpeg',quality:93});n++}}
console.log((Date.now()-t0)/n,'ms/frame');await b.close()})()
