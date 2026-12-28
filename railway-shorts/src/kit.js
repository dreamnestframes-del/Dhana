import * as THREE from 'three';
import {mergeGeometries,mergeVertices} from 'three/examples/jsm/utils/BufferGeometryUtils.js';
export {THREE};
export const RT=0.74, PT=1.58; // rail top, platform top (m)
let seed=7; export const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647}; export const reseed=n=>seed=n;
export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
export const ss=(a,b,t)=>{const x=clamp((t-a)/(b-a));return x*x*(3-2*x)};
export const V=(x,y,z)=>new THREE.Vector3(x,y,z);
export function canvasTex(w,h,fn,rep){const c=document.createElement('canvas');c.width=w;c.height=h;fn(c.getContext('2d'),w,h);
 const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;if(rep){t.wrapS=t.wrapT=THREE.RepeatWrapping;}return t}
function speckle(base,cols,n,r0,r1){return (g,w,h)=>{g.fillStyle=base;g.fillRect(0,0,w,h);for(let i=0;i<n;i++){g.fillStyle=cols[rnd()*cols.length|0];const x=rnd()*w,y=rnd()*h,r=r0+rnd()*(r1-r0);
 for(const ox of[-w,0,w])for(const oy of[-h,0,h]){if(x+ox<-r||x+ox>w+r||y+oy<-r||y+oy>h+r)continue;g.beginPath();g.ellipse(x+ox,y+oy,r,r*(.6+rnd()*.4),rnd()*3,0,7);g.fill()}}}}
const M=(c,r=.8,m=0,o={})=>new THREE.MeshStandardMaterial({color:c,roughness:r,metalness:m,...o});
export const mats={};
export function initMats(){
 const stone=canvasTex(512,512,speckle('#4d4843',['#8b857c','#a39c92','#6f6962','#7d756b','#b3aca2','#5d5751'],2600,5,12),1);
 const grass=canvasTex(1024,1024,speckle('#6c7d3e',['#76883f55','#5f733655','#8a8a4a44','#93865544','#52682f55'],5000,4,40),1);
 const conc=canvasTex(512,512,speckle('#b9b4aa',['#c4bfb555','#aca79d55','#a09b9144'],1500,2,14),1);
 const tiles=canvasTex(512,512,(g,w,h)=>{speckle('#b5aea3',['#c0b9ae66','#a59e9366'],900,2,12)(g,w,h);g.strokeStyle='#8f897f';g.lineWidth=3;for(let i=0;i<=4;i++){g.beginPath();g.moveTo(i*128,0);g.lineTo(i*128,h);g.moveTo(0,i*128);g.lineTo(w,i*128);g.stroke()}},1);
 const asph=canvasTex(512,512,speckle('#46474a',['#55565a','#3b3c3f','#606165'],5000,1,3),1);
 const corr=canvasTex(128,128,(g,w,h)=>{for(let i=0;i<8;i++){const q=g.createLinearGradient(i*16,0,i*16+16,0);q.addColorStop(0,'#8fa6b5');q.addColorStop(.5,'#d3dee5');q.addColorStop(1,'#8fa6b5');g.fillStyle=q;g.fillRect(i*16,0,16,h)}},1);
 const yel=canvasTex(128,128,(g,w,h)=>{g.fillStyle='#f2b90c';g.fillRect(0,0,w,h);for(let i=0;i<4;i++)for(let j=0;j<4;j++){g.fillStyle='#c99405';g.beginPath();g.arc(16+i*32,16+j*32,9,0,7);g.fill();g.fillStyle='#ffd84a';g.beginPath();g.arc(14+i*32,14+j*32,7,0,7);g.fill()}},1);
 Object.assign(mats,{
 ballast:M('#ffffff',.95,0,{map:stone,bumpMap:stone,bumpScale:3}),grass:M('#ffffff',1,0,{map:grass}),dirt:M('#94805f',1),
 conc:M('#ffffff',.9,0,{map:conc}),tiles:M('#ffffff',.6,0,{map:tiles}),asph:M('#ffffff',.95,0,{map:asph}),corr:M('#ffffff',.45,.35,{map:corr,side:2}),yel:M('#ffffff',.6,0,{map:yel}),
 sleeper:M('#c3bdb2',.9),railSide:M('#6b4a38',.75,.45),railTop:M('#e4e8ec',.22,.95),steel:M('#8d959c',.35,.9),clip:M('#d9701c',.5,.4),pad:M('#23262a',.8),
 white:M('#f1f1ec',.55),cream:M('#ecd9ae',.8),terra:M('#a8432f',.8),red:M('#c4161c',.45),dred:M('#8e1d1f',.45),blue:M('#1d4f91',.45),grey:M('#8c9298',.5,.3),lgrey:M('#c9ced1',.45,.25),dark:M('#24272b',.7,.2),black:M('#101214',.6),
 glass:M('#16222c',.08,.7),yellow:M('#f5bd13',.5),green:M('#2c7a45',.5),brown:M('#6d3527',.75,.15),orange:M('#e0671d',.5),coal:M('#1b1b1d',.7),leaf:M('#ffffff',.95),trunk:M('#5c4632',.95),lamp:M('#fff',.4,0,{emissive:'#fff3cf',emissiveIntensity:1.6}),stoneM:M('#ffffff',.95,0,{flatShading:true}),wood:M('#7a4a2a',.7),
 head:M('#fff',.3,0,{emissive:'#fffbe6',emissiveIntensity:3})});
}
const UNIT=new THREE.BoxGeometry(1,1,1).toNonIndexed();
export class Kit{constructor(){this.g={}}
 add(geo,mat,x=0,y=0,z=0,ry=0,rx=0,rz=0){let g=geo.index?geo.toNonIndexed():geo.clone();for(const k of Object.keys(g.attributes))if(!['position','normal','uv'].includes(k))g.deleteAttribute(k);
  g.clearGroups();g.applyMatrix4(new THREE.Matrix4().compose(V(x,y,z),new THREE.Quaternion().setFromEuler(new THREE.Euler(rx,ry,rz,'YXZ')),V(1,1,1)));(this.g[mat]??=[]).push(g);return this}
 // box with world-scaled uv
 box(w,h,d,x,y,z,mat,ry=0,rx=0,rz=0,uv=.4){const g=UNIT.clone();const p=g.attributes.position,n=g.attributes.normal,u=g.attributes.uv;
  for(let i=0;i<p.count;i++){const X=p.getX(i)*w,Y=p.getY(i)*h,Z=p.getZ(i)*d;p.setXYZ(i,X,Y,Z);const a=Math.abs(n.getX(i)),b=Math.abs(n.getY(i));if(a>.5)u.setXY(i,Z*uv,Y*uv);else if(b>.5)u.setXY(i,X*uv,Z*uv);else u.setXY(i,X*uv,Y*uv)}
  return this.add(g,mat,x,y,z,ry,rx,rz)}
 cyl(r,h,x,y,z,mat,rx=0,rz=0,r2=r,seg=14){return this.add(new THREE.CylinderGeometry(r2,r,h,seg),mat,x,y,z,0,rx,rz)}
 build(){const G=new THREE.Group();for(const k in this.g){const m=new THREE.Mesh(mergeGeometries(this.g[k]),mats[k]);m.castShadow=!['ballast'].includes(k);m.receiveShadow=true;m.name=k;G.add(m)}return G}}
// ---------- paths
export class Path{constructor(pts){this.p=pts;this.d=[0];for(let i=1;i<pts.length;i++)this.d.push(this.d[i-1]+pts[i].distanceTo(pts[i-1]));this.len=this.d.at(-1)}
 at(s){let i=0;const n=this.p.length;if(s>=this.len)i=n-2;else if(s>0){let lo=0,hi=n-1;while(hi-lo>1){const m=(lo+hi)>>1;this.d[m]<=s?lo=m:hi=m}i=lo}
  const a=this.p[i],b=this.p[i+1],u=(s-this.d[i])/(this.d[i+1]-this.d[i]);return a.clone().lerp(b,u)}
 tan(s){return this.at(s+.05).sub(this.at(s-.05)).normalize()}
 sAtZ(z){let best=0,b=1e9;this.p.forEach((q,i)=>{const e=Math.abs(q.z-z);if(e<b){b=e;best=i}});return this.d[best]+(this.p[best].z-z)}}
export const pathFn=(f,z0,z1,st=1.5)=>{const n=Math.max(1,Math.round(Math.abs(z1-z0)/st)),a=[];for(let i=0;i<=n;i++){const z=z0+(z1-z0)*i/n;a.push(V(f(z),0,z))}return new Path(a)};
export const straight=(x,z0,z1)=>new Path([V(x,0,z0),V(x,0,z1)]);
export function sweep(path,prof,{closed=true,off=0,uv=.35,y=0}={}){const P=path.p,n=P.length,m=prof.length,pos=[],u=[];const R=P.map((p,i)=>{const a=P[Math.max(0,i-1)],b=P[Math.min(n-1,i+1)],t=b.clone().sub(a).normalize();return V(-t.z,0,t.x)});
 let acc=[0];for(let j=1;j<=m;j++){const a=prof[j-1],b=prof[j%m];acc.push(acc[j-1]+Math.hypot(a[0]-b[0],a[1]-b[1]))}
 const pt=(i,j)=>{const q=prof[j%m];return[P[i].x+R[i].x*(q[0]+off),P[i].y+q[1]+y,P[i].z+R[i].z*(q[0]+off)]};
 for(let i=0;i<n-1;i++)for(let j=0;j<(closed?m:m-1);j++){const a=pt(i,j),b=pt(i,j+1),c=pt(i+1,j+1),d=pt(i+1,j);pos.push(...a,...b,...c,...a,...c,...d);const s=path.d[i]*uv,e=path.d[i+1]*uv,v=acc[j]*uv,w=acc[j+1]*uv;u.push(v,s,w,s,w,e,v,s,w,e,v,e)}
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(u,2));g.computeVertexNormals();return g}
export const GA=.872; // rail centre offset
const F=.19;
export const railLow=[[-.075,0],[-.075,.02],[-.012,.045],[-.012,.13],[-.035,.145],[-.036,F-.012],[.036,F-.012],[.035,.145],[.012,.13],[.012,.045],[.075,.02],[.075,0]];
export const railHead=[[-.034,F-.012],[-.026,F],[.026,F],[.034,F-.012]];
export function rail(kit,path,off,y=RT-F){const rev=a=>a; kit.add(sweep(path,rev(railLow),{off,y}),'railSide');kit.add(sweep(path,rev(railHead),{off,y,closed:false}),'railTop')}
export function sleepers(path,{sp=.65,s0=0,s1=path.len,w=2.75,y=RT-F-.11,mat='sleeper',wf}={}){const n=Math.floor((s1-s0)/sp);const im=new THREE.InstancedMesh(new THREE.BoxGeometry(1,.22,.25),mats[mat],n),m=new THREE.Matrix4();
 for(let i=0;i<n;i++){const s=s0+i*sp,p=path.at(s),t=path.tan(s);let W=w,ox=0;if(wf){[W,ox]=wf(s)}m.compose(V(p.x+ox,y,p.z),new THREE.Quaternion().setFromEuler(new THREE.Euler(0,Math.atan2(t.x,t.z),0)),V(W,1,1));im.setMatrixAt(i,m)}im.castShadow=im.receiveShadow=true;return im}
export function track(scene,path,{sp=.65,bed=true,dy=0}={}){const k=new Kit();if(bed)k.add(sweep(path,[[-2.9,0],[-1.75,.5],[1.75,.5],[2.9,0]],{closed:false,y:dy}),'ballast');
 rail(k,path,-GA);rail(k,path,GA);const g=k.build();g.add(sleepers(path,{sp,y:RT-F-.11+dy}));scene.add(g);return g}
export function ribbon(scene,path,color,w=2.2,y=RT+.12,s0=0,s1=path.len){const n=80,pts=[];for(let i=0;i<=n;i++)pts.push(path.at(s0+(s1-s0)*i/n));const m=new THREE.Mesh(sweep(new Path(pts),[[w/2,0],[-w/2,0]],{closed:false,y,uv:1}),new THREE.MeshBasicMaterial({color,transparent:true,opacity:.0,depthWrite:false,side:2,toneMapped:false}));scene.add(m);m.renderOrder=3;return m}
// ---------- rolling stock
const texMat=(t,r=.4)=>new THREE.MeshStandardMaterial({map:t,roughness:r,metalness:.15});
const cache={};
function coachTex(sch){return canvasTex(2048,256,(g,w,h)=>{const [a,b,c]=sch;g.fillStyle=a;g.fillRect(0,0,w,h);g.fillStyle=b;g.fillRect(0,40,w,112);g.fillStyle=c;g.fillRect(0,152,w,7);g.fillRect(0,34,w,6);
 g.fillStyle='#0f1a22';for(let i=0;i<10;i++){const x=258+i*156;g.beginPath();g.roundRect(x,60,118,72,10);g.fill();g.strokeStyle='#c9d1d6';g.lineWidth=5;g.stroke();g.save();g.clip();g.fillStyle='#5d7c9255';g.beginPath();g.moveTo(x+20,132);g.lineTo(x+60,60);g.lineTo(x+90,60);g.lineTo(x+50,132);g.fill();g.restore()}
 for(const x of[90,w-170]){g.fillStyle=a;g.fillRect(x,42,80,206);g.strokeStyle='#30363b';g.lineWidth=4;g.strokeRect(x,42,80,206);g.fillStyle='#0f1a22';g.beginPath();g.roundRect(x+20,64,40,66,6);g.fill();g.fillStyle='#ddd';g.fillRect(x-10,90,5,130);g.fillRect(x+85,90,5,130)}
 g.fillStyle='#fff';g.font='700 26px Mukta';g.textAlign='center';g.fillText('INDIAN RAILWAYS',w/2,205)})}
const schemes={lhb:['#b51d23','#a5161d','#d9dcdd'],lhbg:['#b51d23','#c9ccce','#e8e8e8'],icf:['#27519a','#1c3f7d','#c7d6ea']};
function bogie(k,z,wb=2.6,r=.46,ax=2){for(const s of[-1,1]){k.box(.14,.32,wb+1.2,s*1.12,RT+.58,z,'dark');k.box(.2,.5,.5,s*1.14,RT+.75,z,'black')}
 for(let i=0;i<ax;i++){const q=z+(i/(ax-1)-.5)*wb;k.cyl(.08,1.9,0,RT+r,q,'steel',0,Math.PI/2);for(const s of[-1,1]){k.cyl(r,.13,s*.87,RT+r,q,'steel',0,Math.PI/2,r,24);k.cyl(r+.035,.03,s*.80,RT+r,q,'steel',0,Math.PI/2,r+.035,24)}}}
function shell(k,mat,W,yb,yt,L,rr=.55){const s=new THREE.Shape();const w=W/2;s.moveTo(-w,yb);s.lineTo(w,yb);s.lineTo(w,yt-rr);s.bezierCurveTo(w,yt-rr*.3,w*.6,yt,0,yt);s.bezierCurveTo(-w*.6,yt,-w,yt-rr*.3,-w,yt-rr);k.add(new THREE.ExtrudeGeometry(s,{depth:L,bevelEnabled:false,curveSegments:8}),mat,0,0,-L/2)}
function couple(k,L){for(const s of[-1,1]){k.box(.25,.25,.7,0,RT+1.05,s*(L/2+.2),'dark')}}
export const LEN={lhb:23.6,lhbg:23.6,icf:22.3,wap:20,wag:20,wdm:15,box:10.6,tank:12,flat:13.6,brake:9};
export function car(type){if(cache[type])return cache[type].clone();const k=new Kit(),L=LEN[type],l=L-.5;let G;const sides=(tex,h,y,x,len=l)=>{for(const s of[-1,1]){const m=new THREE.Mesh(new THREE.PlaneGeometry(len,h),texMat(tex));m.position.set(s*x,y,0);m.rotation.y=s*Math.PI/2;m.receiveShadow=true;G.add(m)}};
 if(schemes[type]){shell(k,'lgrey',3.2,RT+1.0,RT+4.05,l);for(const z of[-L*.35,L*.35])bogie(k,z);k.box(2.4,.55,5,0,RT+.72,0,'dark');k.box(2,.4,2.5,0,RT+.75,5,'grey');k.box(1.1,2.3,.5,0,RT+2.3,l/2+.12,'black');k.box(1.1,2.3,.5,0,RT+2.3,-l/2-.12,'black');for(const z of[-8.5,8.5])k.box(1.6,.22,2.4,0,RT+4.1,z,'grey');couple(k,L);G=k.build();sides(coachTex(schemes[type]),2.62,RT+2.33,1.612)}
 else if(type=='wap'||type=='wag'){const body=type=='wap'?'white':'green',h=l/2;const s=new THREE.Shape();s.moveTo(-h,1);s.lineTo(h,1);s.lineTo(h+.05,2.35);s.lineTo(h-.75,3.75);s.lineTo(-h+.75,3.75);s.lineTo(-h-.05,2.35);
  k.add(new THREE.ExtrudeGeometry(s,{depth:2.9,bevelSize:.1,bevelThickness:.1,bevelSegments:3}),body,1.45,RT,0,-Math.PI/2);
  for(const e of[-1,1]){const a=Math.atan2(.8,1.4);k.box(2.6,.85,.06,0,RT+3.12,e*(h-.27),'glass',0,-e*a);k.box(.07,.95,.08,0,RT+3.12,e*(h-.25),body,0,-e*a);k.box(3.12,.62,.08,0,RT+1.95,e*(h+.13),type=='wap'?'red':'yellow');for(const x of[-1.05,1.05]){k.cyl(.17,.08,x,RT+1.95,e*(h+.2),'head',Math.PI/2);k.cyl(.22,.35,x*.85,RT+1.05,e*(h+.35),'dark',Math.PI/2)}k.box(.6,.3,.1,0,RT+2.55,e*(h+.02),'head');k.box(2.8,.35,.25,0,RT+.55,e*(h-.1),'orange')}
  for(const z of[-5.6,5.6])bogie(k,z,3.8,.546,3);k.box(2.6,.7,4,0,RT+.65,0,'dark');for(const z of[-3,0,3])k.box(1.9,.3,2.2,0,RT+3.98,z,'grey');
  for(const [z,up] of[[-6.3,1],[6.3,0]]){k.box(1.5,.12,1.4,0,RT+4.02,z,'dark');const H=up?1.6:.25;for(const x of[-.5,.5]){k.box(.05,.05,1.9,x,RT+4.1+H*.25,z-.0,'dark',0,up?.45:.08);k.box(.05,.05,1.9,x,RT+4.1+H*.72,z,'dark',0,up?-.45:-.08)}k.box(1.7,.06,.25,0,RT+4.12+H,z+.8*0,'steel')}
  couple(k,L);G=k.build();
  sides(canvasTex(2048,256,(g,w,h)=>{const c=type=='wap'?['#f3f3ee','#c4161c']:['#2c7a45','#f0c12b'];g.fillStyle=c[0];g.fillRect(0,0,w,h);g.fillStyle=c[1];g.fillRect(0,118,w,62);g.fillStyle='#24303a';for(let i=0;i<7;i++){g.fillRect(420+i*180,30,130,66);g.fillStyle='#5b6a75';for(let j=0;j<6;j++)g.fillRect(424+i*180,36+j*10,122,4);g.fillStyle='#24303a'}for(const x of[150,w-240]){g.fillStyle='#1a2630';g.fillRect(x+100*(x<999?1:-1),34,70,62);g.strokeStyle='#555';g.lineWidth=4;g.strokeRect(x,26,84,222)}g.fillStyle=type=='wap'?'#fff':'#17331f';g.font='800 46px Mukta';g.textAlign='center';g.fillText(type=='wap'?'WAP-7   INDIAN RAILWAYS':'WAG-9   INDIAN RAILWAYS',w/2,166)}),2.5,RT+2.3,1.56,l-1.7)}
 else if(type=='wdm'){k.box(2.9,.35,14.5,0,RT+1.2,0,'dark');k.box(1.8,1.9,9.5,0,RT+2.3,-2,'blue');k.box(1.84,.35,9.5,0,RT+2.1,-2,'yellow');k.box(2.9,2.5,2.6,0,RT+2.6,4.2,'blue');k.box(2.94,.8,2.0,0,RT+3.1,4.2,'glass');k.box(2.4,.8,2.64,0,RT+3.1,4.2,'glass');k.box(3.1,.15,2.9,0,RT+3.92,4.2,'grey');k.box(1.8,1.7,1.6,0,RT+2.2,6.3,'blue');k.box(.5,.4,.8,0,RT+3.4,-2,'dark');for(const x of[-.6,.6])for(const e of[7.15,-6.8])k.cyl(.15,.1,x,RT+2.6,e,'head',Math.PI/2);for(const s of[-1,1])for(let i=0;i<8;i++)k.box(.04,1,.04,s*1.4,RT+1.9,-7+i*1.3,'yellow');for(const s of[-1,1])k.box(.04,.04,9.2,s*1.4,RT+2.4,-2.4,'yellow');for(const z of[-4.6,4.6])bogie(k,z,3.4,.5,3);couple(k,L);G=k.build()}
 else{ if(type=='box'){k.box(3.1,.2,l,0,RT+1.05,0,'brown');for(const s of[-1,1]){k.box(.08,2.2,l,s*1.5,RT+2.2,0,'brown');k.box(3,2.2,.08,0,RT+2.2,s*l/2,'brown');for(let i=0;i<8;i++)k.box(.12,2.2,.12,s*1.58,RT+2.2,-l/2+.3+i*(l-.6)/7,'brown');k.box(.05,.4,1.6,s*1.66,RT+2.4,.7,'white')}k.box(2.9,1.7,l-.1,0,RT+2.15,0,'coal');for(let i=0;i<5;i++)k.add(new THREE.ConeGeometry(1.35,.55,9),'coal',0,RT+3.25,-l/2+1.4+i*(l-2.8)/4)}
  if(type=='tank'){k.box(2.4,.25,l,0,RT+1.05,0,'dark');k.cyl(1.35,l-1,0,RT+2.5,0,'lgrey',Math.PI/2,0,1.35,28);for(const s of[-1,1])k.add(new THREE.SphereGeometry(1.35,24,12).scale(1,1,.35),'lgrey',0,RT+2.5,s*(l/2-.5));k.cyl(.45,.5,0,RT+3.95,0,'grey');for(const z of[-3,0,3])k.cyl(1.38,.12,0,RT+2.5,z,'orange',Math.PI/2,0,1.38,28)}
  if(type=='flat'){k.box(2.9,.3,l,0,RT+1.05,0,'dark');[['blue',-3.25],['orange',3.25]].forEach(([c,z])=>{k.box(2.45,2.55,6.1,0,RT+2.5,z,c);for(let i=0;i<14;i++)for(const s of[-1,1])k.box(.07,2.3,.16,s*1.24,RT+2.5,z-2.8+i*.43,c)})}
  if(type=='brake'){k.box(2.9,.3,l,0,RT+1.05,0,'dark');k.box(2.8,2.2,5,0,RT+2.3,0,'brown');k.box(3,.15,l,0,RT+3.5,0,'grey');for(const s of[-1,1])k.box(.03,.8,1.2,s*1.41,RT+2.6,0,'glass')}
  for(const z of[-L*.32,L*.32])bogie(k,z,2,.46);couple(k,L);G=k.build()}
 cache[type]=G;return G.clone()}
export function clearCache(){for(const k in cache)delete cache[k]}
export class Train{constructor(scene,types,path){this.path=path;this.cars=types.map(t=>{const g=car(t);scene.add(g);return{g,L:LEN[t]}});this.len=this.cars.reduce((a,c)=>a+c.L+.25,0)}
 set(s){this.s=s;let q=s;for(const c of this.cars){const m=q-c.L/2,a=this.path.at(m+c.L*.35),b=this.path.at(m-c.L*.35);c.g.position.copy(a).add(b).multiplyScalar(.5);c.g.rotation.y=Math.atan2(a.x-b.x,a.z-b.z);q-=c.L+.25}return this}
 front(y=2.5){const p=this.path.at(this.s);p.y=RT+y;return p} mid(i=1,y=3){const p=this.cars[i].g.position.clone();p.y=RT+y;return p}}
// ---------- structures
export function boardTex(lines){return canvasTex(1024,440,(g,w,h)=>{g.fillStyle='#f7c514';g.fillRect(0,0,w,h);g.strokeStyle='#111';g.lineWidth=14;g.strokeRect(16,16,w-32,h-32);g.fillStyle='#111';g.textAlign='center';g.textBaseline='middle';lines.forEach((t,i)=>{let f=i?96:128;do{g.font=`800 ${f}px Mukta`;f-=4}while(g.measureText(t).width>w-90);g.fillText(t,w/2,i?325:165)})})}
export function nameBoard(scene,x,z,lines,ry=0,sc=1,y=PT){const G=new THREE.Group(),k=new Kit();for(const s of[-1.9,1.9])k.box(.22,3.6,.22,s,1.8,0,'yellow');k.box(4.4,1.95,.14,0,2.75,0,'yellow');G.add(k.build());for(const s of[1,-1]){const m=new THREE.Mesh(new THREE.PlaneGeometry(4.3,1.85),texMat(boardTex(lines),.6));m.position.set(0,2.75,s*.08);if(s<0)m.rotation.y=Math.PI;G.add(m)}G.position.set(x,y,z);G.rotation.y=ry;G.scale.setScalar(sc);scene.add(G);return G}
export function platform(scene,x0,x1,z0,z1,{edges=[1],roof=true,rz=[z0+8,z1-8],bench=true,lamps=true}={}){const k=new Kit(),w=x1-x0,c=(x0+x1)/2,L=z1-z0,m=(z0+z1)/2;
 k.box(w,PT-.12,L,c,(PT-.12)/2,m,'conc');k.box(w+.16,.14,L,c,PT-.07,m,'tiles');
 for(const e of edges){const xe=e>0?x1:x0;k.box(.34,.02,L,xe-e*.05,PT+.005,m,'white');k.box(.45,.03,L,xe-e*1.0,PT+.008,m,'yel',0,0,0,1.2)}
 if(roof){const [a,b]=rz,h=PT+4.4,o=w>9?2:0;for(let z=a+2;z<b;z+=9){for(const s of(w>9?[-1.8,1.8]:[0])){k.cyl(.16,4.4,c+s,PT+2.2,z,'blue');k.box(.45,.5,.45,c+s,PT+.25,z,'terra')}k.box(w-1,.18,.18,c,h-.05,z,'blue');k.box(w*.36,.1,.1,c-w*.2,h-.6,z,'blue',0,0,-.35);k.box(w*.36,.1,.1,c+w*.2,h-.6,z,'blue',0,0,.35)}
  for(const s of[-1,1])k.box(w/2+.1,.07,b-a,c+s*(w/4-.05),h+.28,(a+b)/2,'corr',0,0,s*-.09,.6);if(lamps)for(let z=a+6.5;z<b;z+=9)for(const s of[-1,1])k.box(.16,.09,1.5,c+s*w*.27,h-.22,z,'lamp')}
 else if(lamps)for(let z=z0+5;z<z1;z+=16){k.cyl(.07,4.6,c,PT+2.3,z,'grey');k.box(1.6,.08,.08,c,PT+4.6,z,'grey');for(const s of[-1,1])k.box(.5,.08,.22,c+s*.8,PT+4.54,z,'lamp')}
 if(bench)for(let z=z0+12;z<z1-6;z+=9){for(const s of[-1,1]){k.box(.5,.07,2.2,c+s*.35,PT+.46,z,'steel');k.box(.06,.5,2.2,c+s*.08,PT+.75,z,'steel',0,0,0);for(const q of[-.8,.8])k.box(.5,.44,.07,c+s*.35,PT+.22,z+q,'dark')}}
 const g=k.build();scene.add(g);return g}
export function building(scene,x,z,L=60,ry=0,sc=1){const k=new Kit(),D=12,H=8;k.box(D,H,L,0,H/2,0,'cream');k.box(D+.8,.5,L+.8,0,H+.2,0,'terra');k.box(D+.5,.4,L+.5,0,H/2+.3,0,'terra');k.box(D+.3,1,L+.3,0,.5,0,'terra');
 for(let q=-L/2+3;q<L/2-1;q+=4)for(const s of[-1,1])for(const y of[2.6,6.1]){k.box(.12,2.1,1.7,s*(D/2+.02),y,q,'glass');k.box(.2,.18,2.1,s*(D/2+.08),y+1.15,q,'white');k.cyl(.85,.14,s*(D/2+.02),y+1.05,q,'glass',0,Math.PI/2);k.box(.24,.14,2.1,s*(D/2+.1),y-1.1,q,'white')}
 for(const q of[-1,1]){k.box(D+1.4,H+3,7,0,(H+3)/2,q*(L/2-3),'cream');k.box(D+2,.5,7.6,0,H+3.2,q*(L/2-3),'terra');k.add(new THREE.SphereGeometry(2.6,20,10,0,6.3,0,1.57),'terra',0,H+3.4,q*(L/2-3))}
 k.box(D+2,H+5,11,0,(H+5)/2,0,'cream');k.box(D+2.6,.6,11.6,0,H+5.2,0,'terra');k.box(5,6,5,0,H+8,0,'cream');k.box(5.6,.5,5.6,0,H+11.2,0,'terra');k.add(new THREE.SphereGeometry(2.7,24,12,0,6.3,0,1.57),'terra',0,H+11.4,0);k.cyl(.08,3,0,H+15,0,'yellow');
 for(const s of[-1,1]){k.cyl(1.5,.15,s*2.52,H+8.4,0,'white',0,Math.PI/2,1.5,28);k.box(.1,1.1,.14,s*2.62,H+8.9,0,'black');k.box(.1,.14,.8,s*2.62,H+8.4,.35,'black');for(const q of[-3.3,0,3.3]){k.box(.12,4,2.2,s*(D/2+1.02),2.4,q,'glass');k.cyl(1.1,.14,s*(D/2+1.02),4.4,q,'glass',0,Math.PI/2)}}
 const g=k.build();g.position.set(x,0,z);g.rotation.y=ry;g.scale.setScalar(sc);scene.add(g);return g}
export function fob(scene,x0,x1,z,stairs=[]){const k=new Kit(),h=8.6,w=x1-x0,c=(x0+x1)/2;k.box(w,.3,3.4,c,h,z,'conc');for(const s of[-1,1]){k.box(w,.14,.14,c,h+1.3,z+s*1.7,'blue');k.box(w,.14,.14,c,h+3,z+s*1.7,'blue');k.box(w,1,.05,c,h+.65,z+s*1.7,'lgrey');for(let x=x0;x<=x1;x+=2.5){k.box(.12,3,.12,x,h+1.5,z+s*1.7,'blue')}}k.box(w+.6,.08,4.2,c,h+3.2,z,'corr',0,0,0,.6);
 for(const x of stairs){for(const s of[-1,1])k.box(.4,h,.4,x+s*1.2,h/2,z,'conc');const n=22,run=11;for(let i=0;i<n;i++)k.box(2.2,.3,.55,x,h-(h-PT)*(i+.5)/n,z+1.9+run*i/n,'conc');const a=Math.atan2(h-PT,run),l=Math.hypot(h-PT,run);for(const s of[-1,1]){k.box(.08,.12,l,x+s*1.1,(h+PT)/2+1.1,z+1.9+run/2,'blue',0,a);k.box(.05,.8,l,x+s*1.1,(h+PT)/2+.55,z+1.9+run/2,'lgrey',0,a)}}const g=k.build();scene.add(g);return g}
export function ohe(scene,xs,mx,z0,z1,sp=45){const k=new Kit();const L=Math.abs(z1-z0),m=(z0+z1)/2;for(const x of xs){k.box(.03,.03,L,x,RT+5.75,m,'dark');k.box(.03,.03,L,x,RT+7,m,'dark');for(let z=Math.min(z0,z1);z<Math.max(z0,z1);z+=9)k.box(.02,1.25,.02,x,RT+6.37,z,'dark')}
 for(let z=Math.min(z0,z1)+8;z<Math.max(z0,z1);z+=sp)for(const [p,x] of mx){k.box(.26,9,.26,p,4.5,z,'grey');const d=x-p;k.box(Math.abs(d),.08,.08,p+d/2,RT+7,z,'grey');k.box(Math.hypot(d,1.2),.07,.07,p+d/2,RT+6.3,z,'grey',0,0,-Math.atan2(1.2,d)*(1));k.cyl(.12,.4,p+Math.sign(d)*.4,RT+7,z,'terra',0,Math.PI/2)}const g=k.build();scene.add(g);return g}
export function glowTex(){return canvasTex(128,128,(g)=>{const q=g.createRadialGradient(64,64,0,64,64,64);q.addColorStop(0,'#fff');q.addColorStop(.25,'#ffffffaa');q.addColorStop(1,'#ffffff00');g.fillStyle=q;g.fillRect(0,0,128,128)})}
const COL={r:'#ff1c12',y:'#ffb300',g:'#19f04a'};
export function signal(scene,x,z,{sc=1,face=1}={}){const G=new THREE.Group(),k=new Kit();k.box(1,.6,1,0,.3,0,'conc');for(let i=0;i<7;i++)k.cyl(.11,.75,0,.9+i*.75,0,i%2?'white':'dark');k.box(.85,2.5,.3,0,6.9,0,'black');k.box(.95,2.6,.05,0,6.9,-.1,'dark');for(const s of[-.22,.22])k.box(.04,6.6,.04,s,3.4,-.35,'grey');for(let i=0;i<14;i++)k.box(.44,.03,.03,0,.7+i*.45,-.35,'grey');k.box(1.2,.06,.8,0,5.4,-.45,'grey');k.box(.5,.32,.04,0,5.2,.13,'white');
 G.add(k.build());const L={};['g','y','r'].forEach((c,i)=>{const y=7.7-i*.8;const m=new THREE.Mesh(new THREE.CircleGeometry(.27,28),new THREE.MeshBasicMaterial({color:'#222',toneMapped:false}));m.position.set(0,y,.17);G.add(m);const v=new THREE.Mesh(new THREE.CylinderGeometry(.31,.31,.42,24,1,true,Math.PI/2,Math.PI),mats.black);v.material.side=2;v.rotation.x=Math.PI/2;v.position.set(0,y,.36);G.add(v);const s=new THREE.Sprite(new THREE.SpriteMaterial({map:glowTex(),color:COL[c],transparent:true,blending:THREE.AdditiveBlending,depthWrite:false,toneMapped:false,fog:false}));s.position.set(0,y,.55);s.scale.setScalar(2.6);G.add(s);L[c]={m,s}});
 G.position.set(x,0,z);G.scale.setScalar(sc);if(face<0)G.rotation.y=Math.PI;scene.add(G);G.setA=a=>{for(const c in L){const on=c==a;L[c].m.material.color.set(on?COL[c]:{r:'#3a0b09',y:'#3a2a05',g:'#08300f'}[c]);L[c].s.visible=on}};G.lampPos=c=>V(0,{g:7.7,y:6.9,r:6.1}[c],.3).applyMatrix4(G.matrixWorld);G.updateMatrixWorld(true);return G}
export function buffer(scene,x,z){const k=new Kit();for(const s of[-GA,GA]){k.box(.22,1.5,.22,x+s,RT+.6,z,'red');k.box(.16,1.9,.16,x+s,RT+.45,z-.75,'red',0,.85)}for(let i=0;i<7;i++)k.box(.4,.55,.35,x-1.2+i*.4,RT+1.15,z+.15,i%2?'white':'red');for(const s of[-GA,GA])k.cyl(.22,.4,x+s,RT+1.15,z+.45,'black',Math.PI/2);k.box(3.2,1.4,1.2,x,RT+.2,z-2,'conc');const g=k.build();scene.add(g);return g}
export function trees(scene,spots){const g0=[];const ico=(r,x,y,z)=>{let g=new THREE.IcosahedronGeometry(r,3);g.deleteAttribute('uv');g.deleteAttribute('normal');g=mergeVertices(g);const p=g.attributes.position;for(let i=0;i<p.count;i++){const a=V(p.getX(i),p.getY(i),p.getZ(i));const n=1+.16*Math.sin(a.x*5+x*9)*Math.cos(a.z*6+y*3)+.1*Math.sin(a.y*9);a.multiplyScalar(n);p.setXYZ(i,a.x+x,a.y*.85+y,a.z+z)}g.computeVertexNormals();return g};for(const q of[[1.9,0,4.6,0],[1.4,1.3,4,.5],[1.4,-1.2,4.1,-.6],[1.3,.2,4.1,-1.3],[1.3,-.3,3.9,1.4],[1.2,.3,6,.1]])g0.push(ico(...q));const leaf=mergeGeometries(g0),tr=new THREE.CylinderGeometry(.16,.28,3.6,7).translate(0,1.8,0);const a=new THREE.InstancedMesh(leaf,mats.leaf,spots.length),b=new THREE.InstancedMesh(tr,mats.trunk,spots.length),m=new THREE.Matrix4(),c=new THREE.Color();
 spots.forEach(([x,z],i)=>{const s=1+rnd()*.9;m.compose(V(x,0,z),new THREE.Quaternion().setFromAxisAngle(V(0,1,0),rnd()*6),V(s,s*(.9+rnd()*.3),s));a.setMatrixAt(i,m);b.setMatrixAt(i,m);a.setColorAt(i,c.setHSL(.24+rnd()*.07,.42+rnd()*.15,.2+rnd()*.1))});a.castShadow=b.castShadow=true;a.receiveShadow=true;a.frustumCulled=b.frustumCulled=false;scene.add(a,b)}
export function scatter(n,x0,x1,z0,z1,avoid){const o=[];let g=0;while(o.length<n&&g++<n*20){const x=x0+rnd()*(x1-x0),z=z0+rnd()*(z1-z0);if(!avoid(x,z))o.push([x,z])}return o}
export function stones(scene,n,fn,r=.05){const g=new THREE.IcosahedronGeometry(1,0),im=new THREE.InstancedMesh(g,mats.stoneM,n),m=new THREE.Matrix4(),c=new THREE.Color();for(let i=0;i<n;i++){const[x,y,z]=fn();const s=r*(.7+rnd()*.7);m.compose(V(x,y,z),new THREE.Quaternion().setFromEuler(new THREE.Euler(rnd()*6,rnd()*6,rnd()*6)),V(s,s*.75,s*1.1));im.setMatrixAt(i,m);im.setColorAt(i,c.setHSL(.08,.05+rnd()*.05,.16+rnd()*.24))}im.castShadow=im.receiveShadow=true;im.frustumCulled=false;scene.add(im);return im}
let skyT,envT;
export function base(renderer,{sh=70,sun=[45,70,40],fog=[140,650]}={}){const s=new THREE.Scene();if(!skyT){skyT=canvasTex(2048,1024,(g,w,h)=>{const q=g.createLinearGradient(0,0,0,h*.52);q.addColorStop(0,'#2d6cb5');q.addColorStop(.6,'#83b4de');q.addColorStop(1,'#dbe8ee');g.fillStyle=q;g.fillRect(0,0,w,h);g.fillStyle='#8a8f68';g.fillRect(0,h*.52,w,h);for(let c=0;c<34;c++){const x=rnd()*w,y=h*(.2+rnd()*.25),S=30+rnd()*70;for(let i=0;i<26;i++){const X=x+(rnd()-.5)*S*4,Y=y+(rnd()-.5)*S*.6,R=S*(.25+rnd()*.5);const k=g.createRadialGradient(X,Y,0,X,Y,R);k.addColorStop(0,'#ffffff40');k.addColorStop(1,'#ffffff00');g.fillStyle=k;g.fillRect(X-R,Y-R,2*R,2*R)}}});skyT.mapping=THREE.EquirectangularReflectionMapping;envT=new THREE.PMREMGenerator(renderer).fromEquirectangular(skyT).texture}
 s.background=skyT;s.environment=envT;s.environmentIntensity=.75;s.fog=new THREE.Fog('#d3e0e6',...fog);const d=new THREE.DirectionalLight('#fff0d6',3.1);d.castShadow=true;d.shadow.mapSize.set(3072,3072);Object.assign(d.shadow.camera,{left:-sh,right:sh,top:sh,bottom:-sh,near:1,far:400});d.shadow.bias=-.0004;d.shadow.normalBias=sh/1400;s.add(d,d.target);s.sun=(x,z)=>{d.target.position.set(x,0,z);d.position.set(x+sun[0]*1.6,sun[1]*1.6,z+sun[2]*1.6)};s.sun(0,0);
 const g=new THREE.Mesh(new THREE.PlaneGeometry(5000,5000),mats.grass);g.rotation.x=-Math.PI/2;const u=g.geometry.attributes.uv;for(let i=0;i<u.count;i++)u.setXY(i,u.getX(i)*170,u.getY(i)*170);g.receiveShadow=true;s.add(g);
 return s}
