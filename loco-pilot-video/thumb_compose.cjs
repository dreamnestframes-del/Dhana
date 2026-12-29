// node thumb_compose.cjs <assetDir> <layerDir (bg, lp0, lp1, logo .png)> <out.png>
const {chromium}=require('playwright'),fs=require('fs');const [,,A,D,OUT]=process.argv;const b=(f,m)=>`data:${m};base64,${fs.readFileSync(f).toString('base64')}`;
(async()=>{const br=await chromium.launch();const p=await br.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>console.log(m.text()));
 const im=Object.fromEntries(['bg','lp0','lp1','logo'].map(k=>[k,b(`${D}/${k}.png`,'image/png')])),ft=Object.fromEntries(['tamil','latin'].map(k=>[k,b(`${A}/font/mukta-malar-${k}-800-normal.woff2`,'font/woff2')]));
 const u=await p.evaluate(async([im,ft])=>{const PS={s:1.6,x:-126,y:-312,z:[[862,800,92,.12],[930,672,130,.18],[985,510,180,.24]]};
  for(const k in ft)document.fonts.add(await new FontFace('MM',`url(${ft[k]})`,{weight:'800',unicodeRange:k==='tamil'?'U+0B80-0BFF,U+200C-200D':'U+0000-00FF'}).load());
  const L={};for(const k in im){const i=new Image();i.src=im[k];await i.decode();L[k]=i}
  const cv=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return [c,c.getContext('2d')]};const [c,g]=cv(1080,1920);
  // train, graded, with a zoom blur that grows away from the headlight
  const HX=278,HY=421;g.filter='contrast(1.18) saturate(1.35) brightness(1.08)';g.drawImage(L.bg,0,0,1080,1920);g.filter='none';
  {const [z,q]=cv(1080,1920);for(let i=0;i<14;i++){const s=1+i*.011;q.globalAlpha=1/(i+1);q.drawImage(c,HX-HX*s,HY-HY*s,1080*s,1920*s)}q.globalAlpha=1;q.globalCompositeOperation='destination-in';const r=q.createRadialGradient(HX,HY+120,260,HX,HY+120,900);r.addColorStop(0,'rgba(0,0,0,0)');r.addColorStop(1,'#000');q.fillStyle=r;q.fillRect(0,0,1080,1920);g.drawImage(z,0,0)}
  const glow=(x,y,r,col,a,m='screen')=>{g.save();g.globalCompositeOperation=m;g.globalAlpha=a;const q=g.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,col);q.addColorStop(.25,col.replace(/[\d.]+\)$/,'.45)'));q.addColorStop(1,col.replace(/[\d.]+\)$/,'0)'));g.fillStyle=q;g.fillRect(0,0,1080,1920);g.restore()};
  glow(HX,HY,520,'rgba(190,220,255,1)',.75);glow(HX,HY,130,'rgba(255,255,255,1)',.9);
  g.save();g.globalCompositeOperation='screen';for(const [a,l,w] of [[0,620,5],[Math.PI/2,300,4],[.6,330,3],[-.6,330,3]]){g.save();g.translate(HX,HY);g.rotate(a);const q=g.createLinearGradient(-l,0,l,0);q.addColorStop(0,'rgba(170,210,255,0)');q.addColorStop(.5,'rgba(235,245,255,.9)');q.addColorStop(1,'rgba(170,210,255,0)');g.fillStyle=q;g.beginPath();g.ellipse(0,0,l,w,0,0,7);g.fill();g.restore()}g.restore();
  glow(1080,1300,1000,'rgba(255,40,10,1)',.55);
  let v=g.createLinearGradient(0,0,0,1920);v.addColorStop(0,'rgba(2,6,16,.45)');v.addColorStop(.2,'rgba(2,6,16,0)');v.addColorStop(.5,'rgba(2,6,16,.1)');v.addColorStop(.8,'rgba(2,4,10,.75)');g.fillStyle=v;g.fillRect(0,0,1080,1920);
  // pilot: difference matte from the black and white renders
  const w=L.lp0.width,h=L.lp0.height,[a,ga]=cv(w,h),[d,gd]=cv(w,h);ga.drawImage(L.lp0,0,0);gd.drawImage(L.lp1,0,0);const A0=ga.getImageData(0,0,w,h),A1=gd.getImageData(0,0,w,h),x=A0.data,y=A1.data;for(let i=0;i<x.length;i+=4){const al=Math.min(1,Math.max(0,1-(y[i]-x[i]+y[i+1]-x[i+1]+y[i+2]-x[i+2])/765));x[i+3]=al*255;if(al>0)for(let j=0;j<3;j++)x[i+j]=Math.min(255,x[i+j]/al)}ga.putImageData(A0,0,0);
  const [n,gn]=cv(1080,1920);gn.imageSmoothingQuality='high';const k=PS.s;gn.drawImage(a,PS.x,PS.y,1080*k,1920*k);
  g.save();g.shadowColor='rgba(0,0,0,.9)';g.shadowBlur=70;g.drawImage(n,0,0);g.shadowColor='rgba(150,205,255,.95)';g.shadowBlur=16;g.drawImage(n,0,0);g.restore();g.filter='contrast(1.12) saturate(1.12) brightness(1.06)';g.drawImage(n,0,0);g.filter='none';
  v=g.createLinearGradient(0,1130,0,1920);v.addColorStop(0,'rgba(3,5,12,0)');v.addColorStop(.42,'rgba(3,5,12,.66)');v.addColorStop(1,'rgba(3,5,12,.97)');g.fillStyle=v;g.fillRect(0,1130,1080,790);
  // text
  const T=(s,x,y,z,col,o={})=>{g.save();g.translate(x,y);g.rotate(o.r||0);g.font=`800 ${z}px MM`;g.textAlign=o.al||'center';g.textBaseline='alphabetic';const m=g.measureText(s).width;if(o.max&&m>o.max)g.font=`800 ${z*o.max/m}px MM`;g.lineJoin='round';g.shadowColor='rgba(0,0,0,.85)';g.shadowBlur=26;g.shadowOffsetY=10;g.strokeStyle=o.sc||'#05070d';g.lineWidth=o.lw??z*.16;g.strokeText(s,0,0);g.shadowColor='transparent';if(Array.isArray(col)){const q=g.createLinearGradient(0,-z*.8,0,z*.2);q.addColorStop(0,col[0]);q.addColorStop(1,col[1]);g.fillStyle=q}else g.fillStyle=col;g.fillText(s,0,0);g.restore()};
  for(const [zx,zy,zs,r] of PS.z)T('Z',zx,zy,zs,['#ffffff','#8fd0ff'],{r,sc:'#0b2a55'});
  T('பைலட்',540,1456,176,['#ffffff','#dfe9f7'],{max:980});T('தூங்கிட்டா?',540,1644,222,['#fff04a','#ffb300'],{max:1010});
  g.save();g.translate(540,1806);g.rotate(-.018);g.shadowColor='rgba(0,0,0,.7)';g.shadowBlur=24;g.fillStyle='#e3150b';g.beginPath();g.roundRect(-455,-72,910,144,26);g.fill();g.restore();T('அடுத்து என்ன நடக்கும்?',540,1835,96,'#fff',{max:840,r:-.018,lw:0});
  // channel logo, top right
  const R=125,lx=1080-R-34,ly=R+34;g.save();g.shadowColor='rgba(0,0,0,.8)';g.shadowBlur=26;g.fillStyle='#000';g.beginPath();g.arc(lx,ly,R,0,7);g.fill();g.shadowColor='transparent';g.clip();const q=R/543;g.imageSmoothingQuality='high';g.drawImage(L.logo,lx-620*q,ly-617*q,1254*q,1254*q);g.restore();
  return c.toDataURL('image/png')},[im,ft]).catch(e=>{console.log(e.message);return ''});
 if(u)fs.writeFileSync(OUT,Buffer.from(u.split(',')[1],'base64'));await br.close()})();
