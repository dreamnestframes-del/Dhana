import * as T from 'three';
import {mergeGeometries} from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import {RoundedBoxGeometry} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
export {T,mergeGeometries,RoundedBoxGeometry};
let seed=7;export const setSeed=s=>seed=s;
export const R=(a=1,b)=>{seed=(seed*1664525+1013904223)>>>0;const v=seed/4294967296;return b===undefined?v*a:a+v*(b-a)};
export const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
export const lerp=(a,b,t)=>a+(b-a)*t;
export const ease=t=>{t=cl(t);return t*t*(3-2*t)};
export const back=t=>{t=cl(t);const c=1.7;return 1+(c+1)*Math.pow(t-1,3)+c*Math.pow(t-1,2)};
export const D2R=Math.PI/180;
export function tex(w,h,draw,rx=1,ry=1){const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);const t=new T.CanvasTexture(c);t.wrapS=t.wrapT=T.RepeatWrapping;t.repeat.set(rx,ry);t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;return t}
const strawCol=()=>`hsl(${R(33,45)},${R(38,62)}%,${R(34,74)}%)`;
export const strawTex=(horiz,rx,ry,bg='#a07c3c')=>tex(1024,1024,(g,w,h)=>{g.fillStyle=bg;g.fillRect(0,0,w,h);for(let i=0;i<9000;i++){const x=R(w),y=R(h),l=R(30,120),a=horiz===2?R(6.28):(horiz?0:Math.PI/2)+R(-.22,.22);g.strokeStyle=R()<.28?`hsla(30,45%,${R(14,30)}%,.7)`:strawCol();g.lineWidth=R(1,3.6);for(const ox of[0,w,-w]){g.beginPath();g.moveTo(x+ox,y);g.lineTo(x+ox+Math.cos(a)*l,y+Math.sin(a)*l);g.stroke()}}},rx,ry);
export const spiralTex=()=>tex(1024,1024,(g,w)=>{g.fillStyle='#8a6830';g.fillRect(0,0,w,w);for(let i=0;i<9000;i++){const r=Math.sqrt(R())*w*.52,a=R(6.283),l=R(.08,.5)*Math.min(1,90/(r+20))+.05;g.strokeStyle=R()<.3?`hsla(28,50%,${R(12,28)}%,.75)`:strawCol();g.lineWidth=R(1.2,4);g.beginPath();for(let k=0;k<=5;k++){const aa=a+l*k/5,rr=r+k*R(.2,1.6);g.lineTo(w/2+Math.cos(aa)*rr,w/2+Math.sin(aa)*rr)}g.stroke()}const gr=g.createRadialGradient(w/2,w/2,0,w/2,w/2,w*.5);gr.addColorStop(0,'rgba(50,25,5,.55)');gr.addColorStop(.12,'rgba(50,25,5,0)');gr.addColorStop(.9,'rgba(50,25,5,0)');gr.addColorStop(1,'rgba(50,25,5,.35)');g.fillStyle=gr;g.fillRect(0,0,w,w)});
export const groundTex=(rx,ry)=>tex(1024,1024,(g,w,h)=>{g.fillStyle='#7d5a30';g.fillRect(0,0,w,h);for(let i=0;i<900;i++){g.fillStyle=`hsla(${R(24,34)},45%,${R(18,46)}%,.22)`;g.beginPath();g.ellipse(R(w),R(h),R(10,60),R(6,30),R(3),0,7);g.fill()}for(let i=0;i<7000;i++){const x=R(w),y=R(h),a=R(6.28),l=R(8,42);g.strokeStyle=R()<.35?`hsla(28,45%,${R(12,26)}%,.7)`:`hsla(${R(34,44)},${R(35,55)}%,${R(36,66)}%,.85)`;g.lineWidth=R(1,2.8);g.beginPath();g.moveTo(x,y);g.lineTo(x+Math.cos(a)*l,y+Math.sin(a)*l);g.stroke()}for(let y=0;y<h;y+=64){g.fillStyle='rgba(50,28,8,.20)';g.fillRect(0,y,w,20)}},rx,ry);
const wood=(c,rx=1,ry=1)=>tex(256,512,(g,w,h)=>{g.fillStyle=c;g.fillRect(0,0,w,h);for(let i=0;i<260;i++){g.strokeStyle=`rgba(${R()<.5?'30,12,0':'255,200,140'},${R(.04,.2)})`;g.lineWidth=R(1,4);const x=R(w);g.beginPath();g.moveTo(x,0);g.bezierCurveTo(x+R(-12,12),h*.3,x+R(-12,12),h*.6,x+R(-6,6),h);g.stroke()}},rx,ry);
const plaster=(c,rx=1,ry=1)=>tex(512,512,(g,w,h)=>{g.fillStyle=c;g.fillRect(0,0,w,h);for(let i=0;i<500;i++){g.fillStyle=`rgba(${R()<.5?'60,30,10':'255,240,220'},${R(.01,.06)})`;g.beginPath();g.ellipse(R(w),R(h),R(10,90),R(5,60),R(3),0,7);g.fill()}},rx,ry);
export const std=(o)=>new T.MeshStandardMaterial({roughness:.75,metalness:0,...o});
export const mesh=(g,m,p,r,par)=>{const o=new T.Mesh(g,m);if(p)o.position.set(...p);if(r)o.rotation.set(...r);o.castShadow=o.receiveShadow=true;if(par)par.add(o);return o};
export const box=(w,h,d,r=.02)=>new RoundedBoxGeometry(w,h,d,2,Math.min(r,w/2.01,h/2.01,d/2.01));
export const cyl=(r1,r2,h,n=24,open=false)=>new T.CylinderGeometry(r1,r2,h,n,1,open);
export const tube=(pts,r,n=40,rs=8)=>new T.TubeGeometry(new T.CatmullRomCurve3(pts.map(p=>new T.Vector3(...p))),n,r,rs);
export function rod(a,b,r,m,par,n=12){const A=new T.Vector3(...a),B=new T.Vector3(...b),o=mesh(cyl(r,r,1,n),m,null,null,par);setRod(o,A,B);return o}
export function setRod(o,A,B){const d=B.clone().sub(A);o.position.copy(A).addScaledVector(d,.5);o.scale.set(1,d.length(),1);o.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),d.normalize())}
const cg=(g,c)=>{const n=g.attributes.position.count,a=new Float32Array(n*3),C=new T.Color(c);for(let i=0;i<n;i++)C.toArray(a,i*3);g.setAttribute('color',new T.BufferAttribute(a,3));return g};
const tr=(g,p=[0,0,0],r=[0,0,0],s=[1,1,1])=>{g.applyMatrix4(new T.Matrix4().compose(new T.Vector3(...p),new T.Quaternion().setFromEuler(new T.Euler(...r)),new T.Vector3(...s)));return g};

// ---------- straw
export const strawMat=()=>new T.MeshLambertMaterial({color:0xffffff});
const blade=new T.CylinderGeometry(.5,.35,1,4,2,true);{const p=blade.attributes.position;for(let i=0;i<p.count;i++)if(Math.abs(p.getY(i))<.1)p.setX(i,p.getX(i)+3)}
export function straws(n,fn,shadow=true){const im=new T.InstancedMesh(blade,strawMat(),n),o=new T.Object3D(),c=new T.Color();for(let i=0;i<n;i++){o.rotation.set(0,0,0);o.scale.set(.009,.3,.009);fn(o,i);o.updateMatrix();im.setMatrixAt(i,o.matrix);c.setHSL(R(.088,.122),R(.5,.75),R(.22,.52));im.setColorAt(i,c)}im.receiveShadow=true;im.castShadow=shadow;im.frustumCulled=false;return im}
export function stubble(n,fn){const gs=[];for(let i=0;i<8;i++){const h=R(.12,.27);gs.push(tr(cg(new T.CylinderGeometry(.006,.009,h,3,1,true),new T.Color().setHSL(R(.09,.128),R(.5,.7),R(.24,.5))),[R(-.06,.06),h/2,R(-.06,.06)],[R(-.35,.35),0,R(-.35,.35)]))}
 for(let i=0;i<3;i++){const h=R(.12,.2);gs.push(tr(cg(new T.PlaneGeometry(.014,h),new T.Color().setHSL(.11,.45,R(.35,.5))),[R(-.08,.08),h*.35,R(-.08,.08)],[R(-1,1),R(3),R(-1,1)]))}
 const g=mergeGeometries(gs),im=new T.InstancedMesh(g,new T.MeshLambertMaterial({vertexColors:true,side:T.DoubleSide}),n),o=new T.Object3D();for(let i=0;i<n;i++){const[x,z]=fn(i);o.position.set(x,0,z);o.rotation.y=R(6.28);o.scale.setScalar(R(.7,1.25));o.updateMatrix();im.setMatrixAt(i,o.matrix)}im.receiveShadow=true;im.frustumCulled=false;return im}
export function windrow(x0,x1,z,n){return straws(n,o=>{const x=R(x0,x1),dz=(R()+R()+R()-1.5)*.62;o.position.set(x,.03+.2*Math.exp(-dz*dz*5)*R(.3,1),z+dz);o.rotation.set(R(-.5,.5)+Math.PI/2,0,R(6.28));o.scale.set(.009,R(.2,.5),.009)})}

// ---------- environment
function palmGeo(){const gs=[],H=7;const pts=[];for(let i=0;i<=8;i++){const t=i/8;pts.push(new T.Vector3(.7*t*t,H*t,0))}
 const tg=new T.TubeGeometry(new T.CatmullRomCurve3(pts),16,.13,8);gs.push(cg(tg.toNonIndexed(),'#7a6350'));
 for(let f=0;f<17;f++){const a=f/17*6.283+R(-.15,.15),el=R(.0,.95),L=R(2.1,2.7);const P=[],col=[];const pos=t=>{const h=Math.cos(el)*L*t,y=Math.sin(el)*L*t-1.5*t*t*(.7+Math.cos(el)*.5);return new T.Vector3(.7+Math.cos(a)*h,H+y,Math.sin(a)*h)};const side=new T.Vector3(-Math.sin(a),0,Math.cos(a));const c0=new T.Color().setHSL(R(.22,.29),R(.42,.55),R(.2,.33));
  for(let k=1;k<24;k++){const t=k/24,p=pos(t),q=pos(Math.min(1,t+.03)),ll=.62*Math.sin(Math.PI*Math.min(1,t*.85+.12));for(const s of[-1,1]){const tip=p.clone().addScaledVector(side,s*ll*.75).add(q.clone().sub(p).multiplyScalar(4));tip.y-=ll*.55;P.push(...p.toArray(),...q.toArray(),...tip.toArray());const v=R(.8,1.25);for(let m=0;m<3;m++)col.push(c0.r*v,c0.g*v,c0.b*v)}
   const w=.02;const u=pos(t-1/24);P.push(...u.toArray(),...p.toArray(),u.x+side.x*w,u.y+w,u.z+side.z*w);for(let m=0;m<3;m++)col.push(.32,.3,.1)}
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('color',new T.Float32BufferAttribute(col,3));const nn=new Float32Array(P.length);for(let i=1;i<P.length;i+=3)nn[i]=1;g.setAttribute('normal',new T.BufferAttribute(nn,3));gs.push(g)}
 for(let i=0;i<6;i++)gs.push(tr(cg(new T.IcosahedronGeometry(.13,1),i%2?'#7d8f35':'#a5742c'),[.7+Math.cos(i)*.24,H-.2,Math.sin(i)*.24]));
 gs.forEach(g=>g.deleteAttribute('uv'));return mergeGeometries(gs)}
function treeGeo(){const gs=[cg(cyl(.13,.24,2.4,9).toNonIndexed(),'#5b4330')];gs[0].translate(0,1.2,0);gs[0].deleteAttribute('uv');const P=[],N=[],C=[],bl=[];for(let i=0;i<13;i++)bl.push([R(-1.3,1.3),R(2.3,4.3),R(-1.3,1.3),R(.65,1.1)]);
 for(let i=0;i<12500;i++){const b=bl[i%13],u=R(-1,1),ph=R(6.283),s=Math.sqrt(1-u*u),n=new T.Vector3(s*Math.cos(ph),u,s*Math.sin(ph)),r=b[3]*R(.75,1.05),c=new T.Vector3(b[0]+n.x*r,b[1]+n.y*r,b[2]+n.z*r),z=R(.045,.1);const q=new T.Quaternion().setFromUnitVectors(new T.Vector3(0,0,1),n.clone().add(new T.Vector3(R(-.8,.8),R(-.8,.8),R(-.8,.8))).normalize());const co=new T.Color().setHSL(R(.25,.32),R(.45,.62),lerp(.1,.29,(n.y+1)/2)*R(.8,1.3));
  for(const v of[[-z,0,0],[z,0,0],[0,z*2.3,0]]){const w=new T.Vector3(...v).applyQuaternion(q).add(c);P.push(...w.toArray());N.push(n.x*.7,n.y*.7+.4,n.z*.7);C.push(co.r,co.g,co.b)}}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('normal',new T.Float32BufferAttribute(N,3));g.setAttribute('color',new T.Float32BufferAttribute(C,3));gs.push(g);return mergeGeometries(gs)}
const inst=(g,m,list,shadow=true)=>{const im=new T.InstancedMesh(g,m,list.length),o=new T.Object3D();list.forEach(([x,z,s=1,ry=0,y=0],i)=>{o.position.set(x,y,z);o.scale.setScalar(s);o.rotation.y=ry;o.updateMatrix();im.setMatrixAt(i,o.matrix)});im.castShadow=shadow;im.receiveShadow=true;im.frustumCulled=false;return im};

export function house(){const g=new T.Group();const W=8.4,wallM=std({map:plaster('#efe6cf',3,1)}),red=std({map:plaster('#3f7d78',3,1)}),floor=std({map:plaster('#8f3322',3,1),roughness:.45}),stone=std({map:tex(512,128,(c,w,h)=>{c.fillStyle='#b8a58b';c.fillRect(0,0,w,h);c.strokeStyle='#6d5c48';c.lineWidth=5;for(let i=0;i<4;i++)c.strokeRect(i*128,2,128,h-4)},3,1)}),wd=std({map:wood('#6b3a1b')}),dk=std({color:0x140d0a}),sh=std({map:wood('#c98a1e')});
 mesh(box(W+.6,.55,2.3,.02),stone,[0,.27,-1.0],null,g);mesh(box(W+.7,.1,2.4,.03),floor,[0,.59,-1.0],null,g);
 mesh(box(W,2.6,3.2,.01),wallM,[0,1.9,1.7],null,g);mesh(box(W+.02,.85,3.22,.01),red,[0,1.06,1.7],null,g);mesh(box(W+.04,.07,3.25,.01),std({color:0xf8f2e2}),[0,1.5,1.7],null,g);
 for(const x of[-2.5,2.5]){mesh(box(1.15,1.05,.1),wd,[x,2.15,.07],null,g);mesh(box(.98,.88,.1),dk,[x,2.15,.04],null,g);mesh(box(1,.05,.06),wd,[x,2.15,-.01],null,g);for(let k=-2;k<=2;k++)mesh(cyl(.014,.014,.9,6),std({color:0x777,metalness:.6}),[x+k*.18,2.15,-.0],null,g);for(const s of[-1,1]){mesh(box(.5,1.05,.05),sh,[x+s*.84,2.15,.02],[0,s*.25,0],g);for(let k=0;k<7;k++)mesh(box(.38,.03,.03,.005),sh,[x+s*.84,1.78+k*.125,-.02],[0,s*.25,0],g)}}
 mesh(box(1.25,1.95,.1),wd,[0,1.62,.06],null,g);for(const s of[-1,1])mesh(box(.5,1.75,.08),std({map:wood('#7f4822')}),[s*.265,1.56,.02],null,g);
 for(const x of[-4,-1.35,1.35,4]){mesh(cyl(.085,.11,1.95,14),wd,[x,1.7,-2],null,g);mesh(box(.3,.16,.3),stone,[x,.72,-2],null,g);mesh(box(.32,.12,.32),wd,[x,2.62,-2],null,g)}
 mesh(box(W+.5,.14,.14),wd,[0,2.72,-2],null,g);
 const tileT=tex(512,512,(c,w,h)=>{c.fillStyle='#8e3a20';c.fillRect(0,0,w,h);for(let y=0;y<8;y++)for(let x=0;x<8;x++){const X=x*64+(y%2)*32,l=R(26,42);const gr=c.createLinearGradient(X,0,X+64,0);gr.addColorStop(0,`hsl(${R(8,17)},58%,${l*.5}%)`);gr.addColorStop(.45,`hsl(${R(10,18)},60%,${l}%)`);gr.addColorStop(1,`hsl(12,58%,${l*.45}%)`);for(const ox of[0,-512]){c.save();c.translate(ox,0);c.fillStyle=gr;c.beginPath();c.moveTo(X,y*64);c.lineTo(X+64,y*64);c.lineTo(X+64,y*64+46);c.quadraticCurveTo(X+32,y*64+78,X,y*64+46);c.fill();c.restore()}}},5,2.6);
 const rM=std({map:tileT,bumpMap:tileT,bumpScale:2,side:T.DoubleSide,roughness:.85});
 const rf=(z0,y0,z1,y1)=>{const L=Math.hypot(z1-z0,y1-y0);const m=mesh(new T.BoxGeometry(W+1.3,.09,L),rM,[0,(y0+y1)/2,(z0+z1)/2],[Math.atan2(y0-y1,z1-z0),0,0],g);return m};rf(-2.6,2.72,1.4,4.55);rf(1.4,4.55,4.2,3.1);
 for(let i=0;i<44;i++)mesh(cyl(.115,.115,.3,10),std({color:new T.Color().setHSL(.035,.58,R(.2,.3))}),[-W/2-.6+i*.223,2.74,-2.6],[1.15,0,0],g);
 mesh(cyl(.13,.13,W+1.3,10),std({color:0x7a2f1a}),[0,4.6,1.4],[0,0,Math.PI/2],g);return g}
export function thatch(){const g=new T.Group(),t=std({map:strawTex(0,4,1.4,'#6f5227'),roughness:1,side:T.DoubleSide}),wd=std({map:wood('#7b5a38')});
 for(const x of[-3,-1,1,3])for(const z of[-1.6,1.6])mesh(cyl(.07,.09,2.5,9),wd,[x,1.25,z],[0,0,R(-.03,.03)],g);
 for(const s of[-1,1])mesh(new T.BoxGeometry(7.6,.22,3),t,[0,3.05,s*1.25],[s*.62,0,0],g);
 g.add(straws(2200,o=>{const s=R()<.5?-1:1;o.position.set(R(-3.8,3.8),2.18+R(-.1,.12),s*2.46+R(-.05,.05));o.rotation.set(s*-.3+R(-.2,.2),0,R(-.2,.2));o.scale.set(.012,R(.25,.5),.012)}));
 mesh(box(7,1.1,.15),std({map:plaster('#d9c9a8',3,1)}),[0,.55,1.9],null,g);return g}
export function cow(body,horn=0x3a332c){const g=new T.Group(),m=std({color:body,roughness:.85}),d=std({color:new T.Color(body).multiplyScalar(.55),roughness:.9}),bl=std({color:0x161210,roughness:.4}),e=(x,y,z,a,b,c,mm=m,r)=>{const o=mesh(new T.SphereGeometry(1,24,16),mm,[x,y,z],r,g);o.scale.set(a,b,c);return o};
 e(0,1.05,0,.78,.4,.33);e(-.5,1.1,0,.38,.38,.31);e(.5,1.05,0,.36,.42,.29);e(.42,1.47,0,.24,.2,.13);e(0,.85,0,.55,.28,.27);
 const legs=[];for(const[x,z]of[[.55,.17],[.55,-.17],[-.62,.17],[-.62,-.17]]){mesh(cyl(.105,.06,.55,12),m,[x,.68,z],null,g);mesh(new T.SphereGeometry(.068,12,8),m,[x,.42,z],null,g);mesh(cyl(.055,.05,.36,12),m,[x,.24,z],null,g);mesh(cyl(.06,.075,.09,12),bl,[x,.045,z],null,g)}
 const h=new T.Group();h.position.set(.72,1.2,0);g.add(h);const he=(x,y,z,a,b,c,mm=m,r)=>{const o=mesh(new T.SphereGeometry(1,20,14),mm,[x,y,z],r,h);o.scale.set(a,b,c);return o};
 he(.2,.05,0,.36,.2,.14,m,[0,0,.25]);he(.12,-.13,0,.25,.16,.05,m,[0,0,.2]);he(.52,.1,0,.16,.15,.13);he(.7,-.01,0,.19,.105,.095,m,[0,0,-.55]);he(.83,-.09,0,.075,.075,.085,d);
 for(const s of[-1,1]){he(.6,.13,s*.115,.025,.028,.018,bl);he(.45,.13,s*.22,.05,.05,.13,d,[s*.4,0,0]);he(.885,-.08,s*.04,.012,.014,.012,bl);mesh(tube([[.47,.2,s*.07],[.45,.32,s*.17],[.52,.47,s*.17],[.6,.55,s*.1]],.025,16,8),std({color:horn,roughness:.5}),null,null,h)}
 const tail=mesh(tube([[-.84,1.25,0],[-.95,1.0,.02],[-.93,.6,0]],.02,14,6),m,null,null,g);mesh(new T.SphereGeometry(.05,10,8),bl,[-.93,.55,0],null,g).scale.y=2;g.userData.head=h;return g}

export function env(scene){const g=new T.Group();scene.add(g);
 const sky=new T.Mesh(new T.SphereGeometry(180,48,24),new T.MeshBasicMaterial({side:T.BackSide,fog:false,depthWrite:false,toneMapped:false,map:tex(2048,1024,(c,w,h)=>{const gr=c.createLinearGradient(0,0,0,h*.52);gr.addColorStop(0,'#3f8fd6');gr.addColorStop(.55,'#86c1ea');gr.addColorStop(.85,'#d6e6ea');gr.addColorStop(1,'#f8e3bd');c.fillStyle=gr;c.fillRect(0,0,w,h);for(let i=0;i<34;i++){const X=R(w),Y=R(h*.22,h*.43),S=R(30,90)*(1-(Y/h-.2)*1.6);for(let k=0;k<38;k++){const px=X+(R()+R()-1)*S*2.6,py=Y-R()*S*.45*(1-Math.abs(px-X)/(S*2.8)),r=R(.15,.5)*S;const q=c.createRadialGradient(px,py-r*.2,0,px,py,r);q.addColorStop(0,'rgba(255,253,247,.34)');q.addColorStop(1,'rgba(240,240,245,0)');c.fillStyle=q;c.fillRect(px-r,py-r,2*r,2*r)}}})}));sky.renderOrder=-10;g.add(sky);g.sky=sky;
 const gr=mesh(new T.PlaneGeometry(360,360),new T.MeshLambertMaterial({map:groundTex(100,100),color:new T.Color(1.2,1.22,1.0)}),[0,0,0],[-Math.PI/2,0,0],g);gr.castShadow=false;
 const yard=mesh(new T.PlaneGeometry(44,9),new T.MeshLambertMaterial({map:plaster('#b58a55',8,2)}),[0,.012,12.2],[-Math.PI/2,0,0],g);yard.castShadow=false;
 for(const[x,z,w,d,c]of[[0,34,150,14,'#6d9a35'],[-40,52,90,16,'#86ab3f'],[45,55,80,18,'#5d8c31'],[0,-60,160,14,'#7aa03a']]){const m=mesh(new T.PlaneGeometry(w,d),new T.MeshLambertMaterial({color:c}),[x,.02,z],[-Math.PI/2,0,0],g);m.castShadow=false}
 const hm=c=>new T.MeshBasicMaterial({color:c,fog:false});for(const[r,h,c,s]of[[165,17,'#a9bccb',1],[158,11,'#93aab4',2],[150,6,'#7f9a8f',3]]){const n=240,P=[],I=[];for(let i=0;i<=n;i++){const a=i/n*6.283185,y=h*(.55+.25*Math.sin(a*5+s)+.2*Math.sin(a*13+s*2)+.07*Math.sin(a*41));P.push(Math.cos(a)*r,-1,Math.sin(a)*r,Math.cos(a)*r,y,Math.sin(a)*r);if(i<n){const k=i*2;I.push(k,k+1,k+2,k+1,k+3,k+2)}}const q=new T.BufferGeometry();q.setAttribute('position',new T.Float32BufferAttribute(P,3));q.setIndex(I);const m=new T.Mesh(q,hm(c));m.material.side=T.DoubleSide;g.add(m)}
 const vm=new T.MeshLambertMaterial({vertexColors:true,side:T.DoubleSide});const pg=palmGeo(),tg=treeGeo(),pl=[],tl=[],fp=[],ft=[];
 for(const p of[[-7,17,1],[-3.5,19,1.15],[1.2,18.5,1.05],[5.5,18,1.2],[8.5,16.5,.95],[-11,20,1.1],[13,21,1.2],[-17,18,1],[18,19,1]])pl.push([...p,R(6.28)]);
 for(const p of[[-8.5,14.5,1.25],[8,14,1.3],[14,17,1.4],[-19,20,1.4],[3,22,1.6],[-4,22,1.5]])tl.push([...p,R(6.28)]);
 for(let i=0;i<46;i++){const a=R(6.283),r=R(48,105);(i%2?fp:ft).push([Math.cos(a)*r,Math.sin(a)*r,R(1,1.6),R(6)])}
 g.add(inst(pg,vm,pl),inst(tg,vm,tl),inst(pg,vm,fp,false),inst(tg,vm,ft,false));
 const h=house();h.position.set(0,0,13);g.add(h);g.house=h;const th=thatch();th.position.set(-14.5,0,14);g.add(th);
 // far village
 for(let i=0;i<34;i++){const a=R(-.8,.8),r=R(85,105),b=mesh(box(R(3,6),R(2,3.4),4,.01),new T.MeshLambertMaterial({color:new T.Color().setHSL(R(.02,.14),R(.2,.5),R(.65,.85))}),[Math.cos(a)*r,1.2,Math.sin(a)*r],[0,R(3),0],g);b.castShadow=false;const q=mesh(new T.ConeGeometry(3.6,1.5,4),new T.MeshLambertMaterial({color:'#a14a2c'}),[Math.cos(a)*r,3.4,Math.sin(a)*r],[0,.78,0],g);q.castShadow=false}
 // temple gopuram
 const go=new T.Group();for(let i=0;i<7;i++)mesh(box(8-i*.85,2,5-i*.5,.1),new T.MeshLambertMaterial({color:['#d9b36a','#c98f5a','#d8bf8a'][i%3]}),[0,1+i*2,0],null,go);mesh(cyl(1.1,1.1,3,16),new T.MeshLambertMaterial({color:'#e0b040'}),[0,15,0],[0,0,1.57],go);go.position.set(108,0,22);go.rotation.y=1.57;g.add(go);
 const st=stubble(15000,()=>{const x=R(-17,17),z=Math.round(R(-9,7.4)/.24)*.24+R(-.05,.05);return[x,z]});g.add(st);g.stub=st;g.add(stubble(9000,()=>{let x,z;do{x=R(-46,60);z=R(-34,7.4)}while(Math.abs(x)<16.5&&z>-8.5);return[x,Math.round(z/.3)*.3]}));
 g.loose=straws(22000,o=>{o.position.set(R(-15,15),R(.008,.05),R(-9,7.6));o.rotation.set(Math.PI/2+R(-.15,.15),0,R(6.28));o.scale.set(.008,R(.12,.42),.008)},false);g.add(g.loose);
 return g}

// ---------- tractor : rear axle at x=0
export function wheel(r,w,rim,lugs,par,x,y,z){const g=new T.Group();g.position.set(x,y,z);par.add(g);const rub=std({color:0x1d1c1b,roughness:.95}),rm=std({color:rim,roughness:.4}),mt=std({color:0x8a8a8a,metalness:.7,roughness:.35});
 const p=[];const ri=r*.6;for(const[a,b]of[[ri,-.42],[r*.8,-.5],[r*.94,-.47],[r,-.36],[r,.36],[r*.94,.47],[r*.8,.5],[ri,.42]])p.push(new T.Vector2(a,b*w));mesh(new T.LatheGeometry(p,48),rub,null,[Math.PI/2,0,0],g);
 if(lugs)for(let i=0;i<lugs;i++)for(const s of[-1,1]){const h=new T.Group();h.rotation.z=(i+(s>0?.5:0))/lugs*6.283;mesh(box(r*.085,.05*r/.8+.02,w*.56,.008),rub,[0,r*1.015,s*w*.24],[0,s*.62,0],h);g.add(h)}
 mesh(cyl(ri,ri,w*.8,40,true),std({color:rim,side:T.DoubleSide,roughness:.45}),null,[Math.PI/2,0,0],g);
 for(const s of[-1,1]){mesh(new T.LatheGeometry([[0,.12],[r*.16,.12],[r*.2,.2],[r*.42,.14],[r*.52,.3],[ri,.41]].map(([a,b])=>new T.Vector2(a,b*w)),40),new T.MeshStandardMaterial({color:rim,roughness:.4,side:T.DoubleSide}),null,[s*Math.PI/2,0,0],g);for(let i=0;i<8;i++){const a=i/8*6.283;mesh(cyl(r*.026,r*.026,.03,6),mt,[Math.cos(a)*r*.12,Math.sin(a)*r*.12,s*w*.14],[Math.PI/2,0,0],g)}mesh(cyl(r*.06,r*.07,.1,16),mt,[0,0,s*w*.15],[Math.PI/2,0,0],g)}return g}
export function tractor(){const g=new T.Group(),gm=std({color:0x0f8f62,roughness:.3}),dk=std({color:0x24272b,roughness:.55,metalness:.3}),mt=std({color:0xa7abb0,metalness:.8,roughness:.3}),bl=std({color:0x17181a,roughness:.7}),yl=0xf3ecdc;g.mats={body:gm,dark:dk};
 g.rw=[wheel(.82,.44,yl,20,g,0,.82,.78),wheel(.82,.44,yl,20,g,0,.82,-.78)];g.fw=[wheel(.42,.24,yl,14,g,2.15,.42,.66),wheel(.42,.24,yl,14,g,2.15,.42,-.66)];
 const hs=new T.Shape();hs.moveTo(.62,.95);hs.lineTo(2.55,.95);hs.quadraticCurveTo(2.68,1.0,2.66,1.35);hs.quadraticCurveTo(2.62,1.52,2.35,1.55);hs.lineTo(.62,1.66);hs.closePath();const hg=new T.ExtrudeGeometry(hs,{depth:.46,bevelEnabled:true,bevelSize:.05,bevelThickness:.05,bevelSegments:4});hg.translate(0,0,-.23);g.hood=mesh(hg,gm,null,null,g);
 for(const s of[-1,1]){mesh(box(1.5,.07,.02),std({color:yl,roughness:.4}),[1.55,1.36,s*.285],null,g);for(let i=0;i<6;i++)mesh(box(.03,.2,.02),bl,[2.05+i*.07,1.15,s*.285],null,g);mesh(new T.SphereGeometry(.075,16,12),new T.MeshStandardMaterial({color:0xffffee,emissive:0xffeeaa,emissiveIntensity:.5}),[2.7,1.3,s*.17],null,g)}
 mesh(box(.03,.36,.38),bl,[2.7,1.12,0],null,g);
 g.engine=mesh(box(1.75,.42,.4),dk,[1.6,.74,0],null,g);g.trans=mesh(box(1.1,.52,.52,.05),dk,[.2,.82,0],null,g);mesh(cyl(.13,.16,1.2,16),dk,[0,.82,0],[Math.PI/2,0,0],g);mesh(box(.16,.12,1.2),dk,[2.15,.42,0],null,g);mesh(box(.1,.4,.2),dk,[2.15,.58,0],null,g);
 for(const s of[-1,1]){const a0=.12,a1=2.95,sh=new T.Shape();sh.absarc(0,0,.95,a0,a1,false);sh.absarc(0,0,.9,a1,a0,true);const f=new T.ExtrudeGeometry(sh,{depth:.46,bevelEnabled:false,curveSegments:30});f.translate(0,.82,s>0?.54:-1.0);mesh(f,gm,null,null,g);const ss=new T.Shape();ss.absarc(0,0,.95,a0,a1,false);ss.lineTo(-.5,.0);ss.lineTo(.6,.0);const q=new T.ExtrudeGeometry(ss,{depth:.03,bevelEnabled:false,curveSegments:30});q.translate(0,.82,s>0?.52:-.55);mesh(q,gm,null,null,g)}
 mesh(box(.5,.12,.5,.05),bl,[-.05,1.42,0],null,g);mesh(box(.12,.45,.48,.05),bl,[-.32,1.66,0],[0,0,.15],g);mesh(box(.3,.3,.3),dk,[-.05,1.22,0],null,g);mesh(box(.9,.05,1.05),dk,[.42,.86,0],null,g);
 rod([.75,1.5,0],[.52,1.86,0],.02,mt,g);const sw=mesh(new T.TorusGeometry(.2,.018,8,32),bl,[.5,1.88,0],[0,Math.PI/2,0],g);sw.rotation.set(1.05,Math.PI/2,0,'YXZ');mesh(box(.2,.25,.48),bl,[.68,1.6,0],null,g);
 mesh(cyl(.035,.035,.8,12),bl,[1.75,1.95,.14],null,g);mesh(cyl(.06,.06,.35,12),bl,[1.75,1.85,.14],null,g);
 for(const x of[-.75,.35])for(const s of[-1,1])mesh(cyl(.02,.02,1.0,8),bl,[-.55,1.9,s*.55],null,g);mesh(box(1.5,.05,1.5,.02),gm,[.05,2.78,0],null,g);for(const s of[-1,1]){rod([-.55,1.4,s*.6],[-.55,2.77,s*.62],.025,bl,g);rod([.62,1.5,s*.4],[.66,2.77,s*.62],.025,bl,g)}
 g.pto=mesh(cyl(.045,.045,.22,14),mt,[-.45,.72,0],[0,0,Math.PI/2],g);for(let i=0;i<6;i++)mesh(box(.012,.2,.02,.002),dk,[Math.cos(i*1.047)*.046,0,Math.sin(i*1.047)*.046],[0,-i*1.047,0],g.pto);
 for(const s of[-1,1])rod([-.1,.55,s*.3],[-.95,.5,s*.32],.03,dk,g);
 // engine ghost
 const ec=new T.Group();g.add(ec);g.eng=ec;const pm=std({color:0xdfe4ea,metalness:.7,roughness:.25,emissive:0x223344}),cm=std({color:0xf0a020,metalness:.5,roughness:.3,emissive:0x553300});ec.pist=[];for(let i=0;i<4;i++){const p=mesh(cyl(.105,.105,.16,20),pm,[1.0+i*.36,1.2,0],null,ec),r=mesh(cyl(.02,.02,.3,8),pm,null,null,ec);ec.pist.push([p,r])}ec.crank=mesh(cyl(.04,.04,2.6,12),cm,[1.05,.78,0],[0,0,Math.PI/2],ec);ec.disc=[];for(let i=0;i<5;i++)ec.disc.push(mesh(cyl(i==4?.2:.12,i==4?.2:.12,.06,24),cm,[.82+i*.36-(i==4?1.6:0),.78,0],[0,0,Math.PI/2],ec));ec.visible=false;
 g.spin=(d)=>{const a=-d;g.rw.forEach(w=>w.rotation.z=a/.82);g.fw.forEach(w=>w.rotation.z=a/.42)};
 g.run=t=>{ec.pist.forEach(([p,r],i)=>{const a=t*9+[0,Math.PI,Math.PI,0][i];p.position.y=1.2+.1*Math.cos(a);setRod(r,new T.Vector3(p.position.x,.78+.1*Math.cos(a),.08*Math.sin(a)),new T.Vector3(p.position.x,p.position.y,0))});ec.crank.rotation.x=t*9;g.pto.rotation.x=t*9};
 return g}

// ---------- bale
export function bale(hair=2600){const g=new T.Group(),W=1.16;const sideT=strawTex(1,1,1);sideT.repeat.set(3,1);const sm=std({map:sideT,bumpMap:sideT,bumpScale:3,roughness:1}),cp=std({map:spiralTex(),roughness:1});cp.bumpMap=cp.map;cp.bumpScale=3;
 const body=mesh(new T.CylinderGeometry(1,1,W,64,1),[sm,cp,cp],null,[Math.PI/2,0,0],g);g.body=body;
 g.hair=straws(hair,(o,i)=>{const a=R(6.283);if(i<hair*.6){const r=R(.985,1.02);o.position.set(Math.cos(a)*r,Math.sin(a)*r,R(-W/2,W/2));o.rotation.set(R(-.25,.25),0,a+R(-.22,.22));o.scale.set(.011,R(.15,.42),.011)}else{const r=Math.sqrt(R())*.98;o.position.set(Math.cos(a)*r,Math.sin(a)*r,(R()<.5?-1:1)*(W/2+R(.0,.018)));o.rotation.set(0,0,a+R(-.35,.35));o.scale.set(.012,Math.min(.4,.1+r*.35)*R(.5,1),.012)}});g.add(g.hair);
 // long fuzzy ends sticking out
 g.fuzz=straws(1500,o=>{const a=R(6.283),r=R(.98,1.12);o.position.set(Math.cos(a)*r,Math.sin(a)*r,R(-W/2,W/2));o.rotation.set(R(-.4,.4),0,a-Math.PI/2+R(-.9,.9));o.scale.set(.011,R(.2,.42),.011)});g.add(g.fuzz);
 g.rings=[];const tm=std({color:0x1467e0,roughness:.6,emissive:0x05204a});for(let i=0;i<8;i++){const r=mesh(new T.TorusGeometry(1.03,.011,7,96),tm,[0,0,.5-i*(1/7)],null,g);r.visible=false;g.rings.push(r)}
 g.tw=n=>g.rings.forEach((r,i)=>{const f=cl(n-i);r.visible=f>0;if(f>0)r.geometry.setDrawRange(0,Math.floor(f*96)*0+ (f>=1?Infinity:Infinity))});
 g.size=(r,fz=0)=>{g.scale.set(r,r,1);g.fuzz.visible=fz>0;g.fuzz.scale.set(1+.0*fz,1,1)};g.size(.85);return g}

// ---------- baler : chamber centre (0,C)
export const CY=1.38,RR=.96;const RA=[];for(let i=0;i<13;i++)RA.push((-5+i*25)*D2R);
export function label(txt,w,h,bg,fg,size=.5){return tex(512,Math.round(512*h/w),(c,W,H)=>{c.fillStyle=bg;c.fillRect(0,0,W,H);c.fillStyle=fg;c.font=`800 ${H*size}px Tam`;c.textAlign='center';c.textBaseline='middle';c.fillText(txt,W/2,H*.55)})}
export function baler(){const g=new T.Group(),mk=(o)=>std({transparent:true,...o});const col=0xe8701a;
 const M={near:mk({color:col,roughness:.32}),far:std({color:0x6b5a4c,roughness:.7,side:T.DoubleSide}),rim:mk({color:col,roughness:.32,side:T.DoubleSide}),front:mk({color:col,roughness:.32,side:T.DoubleSide}),stripe:mk({color:0xfff3dc}),wheel:null,roll:mk({color:0xc3c8ce,metalness:.55,roughness:.35}),rollF:mk({color:0xc3c8ce,metalness:.55,roughness:.35}),cap:mk({color:0x3b3f45,metalness:.5,roughness:.45}),dk:mk({color:0x2a2d31,roughness:.55,metalness:.3}),cr:mk({color:0xf1e6cc,roughness:.45}),bolt:mk({color:0x2a2d31,roughness:.5}),box:mk({color:0xf1e6cc,roughness:.45}),mt:mk({color:0xb4b8bd,metalness:.8,roughness:.3}),gold:std({color:0xd9a01c,metalness:.45,roughness:.35})};g.M=M;
 g.door=new T.Group();g.door.position.set(0,CY+1.16,0);g.add(g.door);const dg=new T.Group();dg.position.set(0,-CY-1.16,0);g.door.add(dg);g.dg=dg;const fg=new T.Group();g.add(fg);g.fg=fg;
 const RO=1.16,HW=.66;const poly=a=>[Math.cos(a)*RO,CY+Math.sin(a)*RO];
 // half outlines
 const angF=[90,60,30,0,-20].map(d=>d*D2R),angR=[90,120,150,180,210,240,270].map(d=>d*D2R);
 const outF=[...angF.map(poly),[.62,CY-.62],[.0,CY-RO]],outR=angR.map(poly);
 const lineM=new T.MeshBasicMaterial({color:0xd8f4ff,transparent:true,opacity:0,toneMapped:false});g.lineM=lineM;
 const mkHalf=(pts,par,near)=>{const s=new T.Shape();pts.forEach(([x,y],i)=>i?s.lineTo(x,y):s.moveTo(x,y));s.closePath();const e=new T.ExtrudeGeometry(s,{depth:.035,bevelEnabled:true,bevelSize:.012,bevelThickness:.012,bevelSegments:2});const n=e.clone();n.translate(0,0,-HW-.035);const o=mesh(n,M.near,null,null,par);const f=e.clone();f.translate(0,0,HW);mesh(f,M.far,null,null,par);
  for(let i=0;i<pts.length;i++){const a=pts[i],b=pts[(i+1)%pts.length];const r=rod([a[0],a[1],-HW-.05],[b[0],b[1],-HW-.05],.009,lineM,par,6);r.castShadow=false;r.renderOrder=5}return o};
 mkHalf(outF,fg);mkHalf(outR,dg);
 const strip=(a,b,m,par)=>{const L=Math.hypot(b[0]-a[0],b[1]-a[1]);return mesh(box(L+.02,.035,HW*2,.01),m,[(a[0]+b[0])/2,(a[1]+b[1])/2,0],[0,0,Math.atan2(b[1]-a[1],b[0]-a[0])],par)};
 g.topStrips=[];for(let i=0;i<angF.length-1;i++)strip(outF[i],outF[i+1],M.front,fg);strip(outF[outF.length-2],outF[outF.length-1],M.rim,fg);for(let i=0;i<outR.length-1;i++)strip(outR[i],outR[i+1],M.rim,dg);
 // ribs/bolts
 for(let i=0;i<9;i++){const a=(100+i*20)*D2R;mesh(cyl(.022,.022,.03,6),M.bolt,[Math.cos(a)*1.03,CY+Math.sin(a)*1.03,-HW-.05],[Math.PI/2,0,0],dg)}
 for(const y of[.5,-.5])for(const x of[-.35,-.8])mesh(cyl(.03,.03,.03,6),M.bolt,[x,CY+y,-HW-.055],[Math.PI/2,0,0],dg);
 // stripes: cream chevron
 M.stripe.map=null;const sF=mesh(box(.98,.2,.012,.004),mk({map:label('உழவன்',.98,.2,'#fff3dc','#16375e',.62)}),[.54,CY+.1,-HW-.054],[0,Math.PI,0],fg);g.stripes=[sF.material];const sR=mesh(box(1.0,.2,.012,.004),M.stripe,[-.53,CY+.1,-HW-.054],null,dg);
 mesh(box(.012,.2,1.05,.004),mk({map:label('உழவன்',1.05,.2,'#fff3dc','#16375e',.62)}),[-RO*.965-.055,CY+.3,0],[0,0,-.262],dg);g.children;
 for(const s of[-1,1])mesh(cyl(.05,.05,.03,16),new T.MeshStandardMaterial({color:0xc01515,emissive:0x500000}),[-1.12,CY-.25,s*.5],[0,0,Math.PI/2],dg);
 // rollers
 g.rolls=[];const ribs=[];for(let k=0;k<8;k++){const pts=[];for(let j=0;j<=10;j++){const a=k/8*6.283+(j/10)*1.6;pts.push([Math.cos(a)*.1,(j/10-.5)*1.24,Math.sin(a)*.1])}ribs.push(tube(pts,.014,14,5))}const rg=mergeGeometries([cyl(.095,.095,1.26,24).toNonIndexed(),...ribs.map(r=>r.toNonIndexed())]),capg=mergeGeometries([cyl(.118,.118,.03,28).toNonIndexed(),tr(cyl(.05,.05,.07,18).toNonIndexed(),[0,-.03,0]),tr(cyl(.026,.026,.12,6).toNonIndexed(),[0,-.05,0]),tr(cyl(.013,.013,.05,6).toNonIndexed(),[.08,-.02,0]),tr(cyl(.013,.013,.05,6).toNonIndexed(),[-.08,-.02,0])]);
 RA.forEach((a,i)=>{const par=Math.cos(a)<0?dg:fg,q=new T.Group();q.position.set(Math.cos(a)*RR,CY+Math.sin(a)*RR,0);par.add(q);const fr=i<4;const m=mesh(rg,fr?M.rollF:M.roll,null,[Math.PI/2,0,0],q),c=mesh(capg,fr?(M.capF??=M.cap.clone()):M.cap,[0,0,-.645],[Math.PI/2,0,0],q);g.rolls.push(q)});
 // pickup
 const pk=new T.Group();pk.position.set(1.08,.42,0);fg.add(pk);g.pk=pk;const dr=new T.Group();pk.add(dr);g.drum=dr;mesh(cyl(.09,.09,1.2,20),M.dk,null,[Math.PI/2,0,0],dr);const tine=mergeGeometries([tr(cyl(.007,.009,.2,5),[0,.19,0]),tr(cyl(.005,.007,.12,5),[.03,.33,0],[0,0,-.5])]);for(let i=0;i<4;i++){const h=new T.Group();h.rotation.z=i*Math.PI/2;dr.add(h);mesh(cyl(.02,.02,1.2,8),M.dk,[0,.1,0],[Math.PI/2,0,0],h);const im=new T.InstancedMesh(tine,M.mt,16),m4=new T.Matrix4();for(let k=0;k<16;k++)im.setMatrixAt(k,m4.makeTranslation(0,0,-.56+k*.0747));im.castShadow=true;h.add(im)}
 for(let k=0;k<17;k++){const a=new T.TorusGeometry(.27,.013,5,24,3.6);const o=mesh(a,M.mt,[0,0,-.6+k*.075],[0,0,.2],pk);o.scale.z=1.4}
 for(const s of[-1,1]){const o=mesh(box(.5,.5,.03,.01),s<0?(M.pkSide=mk({color:0xf1e6cc})):M.cr,[0,0,s*.655],null,pk);o.visible=true}
 // feed throat plates
 mesh(box(.5,.02,1.2),M.dk,[.83,.62,0],[0,0,-.55],fg);
 // wheels
 g.wh=[wheel(.36,.22,0xf4ecd6,12,fg,-.08,.36,.86),wheel(.36,.22,0xf4ecd6,12,fg,-.08,.36,-.86)];const wm=new Map();g.wh[1].traverse(o=>{if(o.isMesh){if(!wm.has(o.material)){const c=o.material.clone();c.transparent=true;wm.set(o.material,c)}o.material=wm.get(o.material)}});M.wh=[...wm.values()];mesh(cyl(.05,.05,1.7,14),M.dk,[-.08,.36,0],[Math.PI/2,0,0],fg);
 // hitch & gearbox & pto
 for(const s of[-1,1]){rod([1.0,.8,s*.62],[1.95,.55,s*.12],.035,M.dk,fg);(g.struts??=[]).push(rod([1.12,1.45,s*.45],[1.5,.72,s*.3],.028,M.cr,fg))}mesh(box(.35,.06,.12),M.dk,[2.05,.52,0],null,fg);rod([1.75,.52,.25],[1.75,.05,.25],.03,M.dk,fg);mesh(box(.2,.03,.2),M.dk,[1.75,.04,.25],null,fg);
 g.gear=mesh(box(.3,.32,.3,.06),M.mt,[1.42,.78,0],null,fg);
 const sf=new T.Group();sf.position.set(1.57,.76,0);fg.add(sf);g.shaft=sf;const ym=g.M.yel=std({color:0xffd21f,roughness:.4,transparent:true});const L=1.05;const sr=new T.Group();sf.add(sr);g.shaftR=sr;const vg=new T.LatheGeometry([[.13,0],[.12,.1],[.06,.22],[.055,L/2],[.06,L-.22],[.12,L-.1],[.13,L]].map(([a,b])=>new T.Vector2(a,b)),28);mesh(vg,ym,null,[0,0,-Math.PI/2],sr);const sp=[];for(let i=0;i<=80;i++){const u=i/80,rr=u<.2||u>.8?.1:.068;sp.push([.1+u*(L-.2),Math.cos(u*44)*rr*1.05,Math.sin(u*44)*rr*1.05])}g.spiral=mesh(tube(sp,.012,300,6),std({color:0xd84a10}),null,null,sr);
 // side chain drive (far side visible in ghost)
 mesh(box(.5,.75,.1,.05),M.box,[1.12,.95,-.74],[0,0,.35],fg);mesh(cyl(.07,.07,.05,18),M.bolt,[1.02,1.18,-.8],[Math.PI/2,0,0],fg);mesh(cyl(.05,.05,.05,18),M.bolt,[1.2,.72,-.8],[Math.PI/2,0,0],fg);
 // twine drum on top
 const tb=new T.Group();tb.position.set(.42,CY+1.12,.3);fg.add(tb);const twT=tex(256,256,(c,w,h)=>{c.fillStyle='#1460d0';c.fillRect(0,0,w,h);for(let y=0;y<h;y+=9){c.fillStyle='rgba(0,20,80,.5)';c.fillRect(0,y,w,3);c.fillStyle='rgba(150,200,255,.35)';c.fillRect(0,y+5,w,2)}},2,2);g.twT=twT;mesh(cyl(.15,.15,.36,32),std({map:twT,roughness:.8}),[0,.18,0],null,tb);mesh(cyl(.18,.18,.03,32),M.dk,[0,-.0,0],null,tb);g.spool=tb;
 // gauge
 const gd=new T.Group();gd.position.set(.62,CY+1.12,-.28);gd.rotation.y=0;fg.add(gd);g.gauge=gd;mesh(box(.04,.3,.46,.02),M.dk,[0,.12,0],null,gd);const gt=tex(768,500,(c,w,h)=>{c.fillStyle='#f6f3e8';c.fillRect(0,0,w,h);c.strokeStyle='#222';c.lineWidth=16;c.strokeRect(8,8,w-16,h-16);const cols=['#6b9fd0','#6b9fd0','#9dbb58','#e2c02c','#e6952a','#2f9e44'];cols.forEach((k,i)=>{c.strokeStyle=k;c.lineWidth=54;c.beginPath();c.arc(w/2,h*.82,225,Math.PI*(1+i/6)+.02,Math.PI*(1+(i+1)/6)-.02);c.stroke()});c.fillStyle='#222';c.font='800 58px Tam';c.textAlign='center';c.fillText('கட்டு இறுக்கம்',w/2,82);c.font='700 46px Tam';c.fillText('தளர்வு',130,h-34);c.fillText('இறுக்கம்',w-150,h-34)});
 mesh(new T.PlaneGeometry(.44,.286),new T.MeshStandardMaterial({map:gt,roughness:.5}),[.023,.12,0],[0,Math.PI/2,0],gd);const nd=new T.Group();nd.position.set(.032,.03,0);gd.add(nd);mesh(box(.008,.135,.011,.002),std({color:0xd01818,emissive:0x500}),[0,.067,0],null,nd);mesh(cyl(.016,.016,.02,16),M.dk,[0,0,0],[0,0,Math.PI/2],nd);g.needle=nd;
 g.setGauge=v=>nd.rotation.x=lerp(1.35,-1.35,v)*-1*-1;
 g.lamp=mesh(cyl(.045,.055,.1,18),new T.MeshStandardMaterial({color:0xff9a1a,emissive:0xff7700,emissiveIntensity:.2}),[0,.06,-.33],null,gd);
 // twine arm on front face
 const ar=new T.Group();ar.position.set(1.34,CY-.42,0);fg.add(ar);g.arm=ar;const ai=new T.Group();ar.add(ai);g.armI=ai;mesh(box(.035,.72,.055,.008),M.gold,[0,.36,0],null,ai);mesh(cyl(.05,.05,.07,18),M.gold,[0,0,0],[0,0,Math.PI/2],ai);mesh(new T.TorusGeometry(.03,.011,8,18),M.mt,[-.02,.74,0],[0,Math.PI/2,0],ai);mesh(box(.07,.12,.2),M.dk,[.03,-.03,0],null,ar);g.setArm=v=>{ai.rotation.x=lerp(-.78,.78,v)};
 g.knife=mesh(box(.02,.17,.1,.005),M.gold,[1.3,CY+.13,.62],null,fg);
 g.line=null;
 // hydraulic cylinders (near side)
 g.hyd=[];for(const s of[-1,1]){const a=mesh(cyl(.042,.042,1,18),M.dk,null,null,g),b=mesh(cyl(.022,.022,1,14),std({color:0xe9eef2,metalness:.9,roughness:.12}),null,null,g);g.hyd.push([a,b,s])}
 g.hose=[-.08,.08].map(z=>mesh(tube([[.55,CY+.62,-.74],[.9,CY+.95,-.5],[1.35,CY+.75,z],[2.0,1.4,z],[2.4,1.2,z]],.017,40,7),std({color:0x141414,roughness:.5}),null,null,fg));
 g.setDoor=v=>{const a=-v*1.25;g.door.rotation.z=a;const pv=new T.Vector3(0,CY+1.16,0);for(const[c,r,s]of g.hyd){const z=s*.75,F=new T.Vector3(.42,CY-.35,z),l=new T.Vector3(-.42,-.62,0).applyAxisAngle(new T.Vector3(0,0,1),a).add(pv);l.z=z;const d=l.clone().sub(F),n=d.clone().normalize();setRod(r,F.clone().addScaledVector(n,.3),l);setRod(c,F,F.clone().addScaledVector(n,.55))}};g.setDoor(0);
 g.ghost=(v,f=v)=>{ // v near side ghost, f front ghost
  const o=1-v*.93;for(const m of[M.near,M.stripe,M.bolt,M.box,M.pkSide,...g.stripes,...M.wh]){m.opacity=o;m.depthWrite=o>.6}M.rim.opacity=1-v*.72;M.rim.depthWrite=v<.4;M.front.opacity=1-f*.9;M.front.depthWrite=f<.4;lineM.opacity=v;g.hyd.forEach(([a,b,s])=>{if(s<0)a.visible=b.visible=v<.5})};
 g.rollsGhost=v=>{M.rollF.opacity=1-v*.85;M.capF.opacity=1-v*.85;M.rollF.depthWrite=M.capF.depthWrite=v<.4};
 g.run=t=>{g.rolls.forEach((q,i)=>q.rotation.z=t*5);dr.rotation.z=t*4.5;sr.rotation.x=t*9};
 g.spin=d=>g.wh.forEach(w=>w.rotation.z=-d/.36);g.ghost(0);return g}

// ---------- props
export function rake(){const g=new T.Group(),w=std({map:wood('#c98a3a')});rod([0,0,0],[-.55,1.75,0],.022,w,g);rod([-.17,.55,0],[0,.03,.3],.012,w,g);rod([-.17,.55,0],[0,.03,-.3],.012,w,g);mesh(box(.07,.06,.95),w,[0,.02,0],null,g);for(let i=0;i<13;i++)rod([0,0,-.44+i*.073],[.05,-.14,-.44+i*.073],.009,w,g);return g}
export function mat(){const W=.72,L=1.7,N=150,t=tex(1024,256,(c,w,h)=>{c.fillStyle='#d8bd7c';c.fillRect(0,0,w,h);for(const[x,k,d]of[[40,'#b01e2e',26],[80,'#1f7a4a',18],[330,'#b01e2e',26],[372,'#1f7a4a',20],[600,'#1f7a4a',20],[640,'#b01e2e',26],[930,'#1f7a4a',18],[968,'#b01e2e',26]]){c.fillStyle=k;c.fillRect(x,0,d,h)}for(let x=0;x<w;x+=5){c.fillStyle=`rgba(70,40,5,${R(.1,.35)})`;c.fillRect(x,0,1.6,h)}for(let y=0;y<h;y+=32){c.fillStyle='rgba(90,55,10,.35)';c.fillRect(0,y,w,2)}});const geo=new T.PlaneGeometry(L,W,N,1),m=mesh(geo,std({map:t,side:T.DoubleSide,roughness:.8}));
 m.roll=v=>{const p=geo.attributes.position,fl=L*(1-v),th=.0105;for(let i=0;i<=N;i++){const s=L*i/N;let x,y;if(s<=fl){x=s;y=.004}else{const rem=L-s,tot=L-fl,ro=Math.sqrt(tot*th/Math.PI+.0009),r=Math.sqrt(rem*th/Math.PI+.0009),a=2*Math.PI*(ro-r)/th;x=fl+Math.sin(a)*r;y=ro+.004-Math.cos(a)*r;}for(const j of[0,1])p.setXYZ(i+j*(N+1),x-L/2,y,(j?-1:1)*W/2)}p.needsUpdate=true;geo.computeVertexNormals()};m.roll(0);return m}
export function bag(){const g=new T.Group(),m=g.mat=std({map:tex(256,256,(c,w,h)=>{c.fillStyle='#e8b81e';c.fillRect(0,0,w,h);c.fillStyle='rgba(120,70,0,.13)';for(let i=0;i<w;i+=6)c.fillRect(i,0,2,h);for(let i=0;i<h;i+=6)c.fillRect(0,i,w,2)},2,2),side:T.DoubleSide,transparent:true,roughness:.9});g.b=mesh(new T.LatheGeometry([[0,0],[.2,.0],[.24,.03],[.255,.2],[.25,.4],[.26,.55]].map(([a,b])=>new T.Vector2(a,b)),40),m,null,null,g);g.b.scale.z=.72;for(const y of[.38,.41])mesh(new T.TorusGeometry(.254,.006,6,48),std({color:0xb01e2e}),[0,y,0],[Math.PI/2,0,0],g).scale.y=.72;for(const s of[-1,1])mesh(tube([[-.13,.53,s*.17],[-.11,.72,s*.15],[0,.8,s*.13],[.11,.72,s*.15],[.13,.53,s*.17]],.014,30,8),m,null,null,g);
 g.cl=[];['#2456a8','#b5342c','#efe7d6','#2a8a62','#7b3fa0','#d8742a','#335577','#c23b6e'].forEach((c,i)=>{const o=mesh(box(.36,.075,.25,.035),std({color:c,roughness:.95}),[0,.05+i*.06,0],[0,R(-.2,.2),0],g);g.cl.push(o)});return g}
export function stool(){const g=new T.Group(),w=std({map:wood('#8b4a1f')});mesh(box(.62,.05,.46,.015),w,[0,.6,0],null,g);for(const x of[-1,1])for(const z of[-1,1])rod([x*.24,.58,z*.17],[x*.29,0,z*.21],.022,w,g);rod([-.27,.2,.2],[.27,.2,.2],.014,w,g);rod([-.27,.2,-.2],[.27,.2,-.2],.014,w,g);
 for(const x of[-1,1])mesh(box(.04,.3,.1,.01),w,[x*.17,.77,0],null,g);const s=new T.Group();s.position.set(0,.84,0);g.add(s);g.sp=s;const tt=tex(256,256,(c,W,H)=>{c.fillStyle='#1460d0';c.fillRect(0,0,W,H);for(let y=0;y<H;y+=9){c.fillStyle='rgba(0,20,80,.5)';c.fillRect(0,y,W,3);c.fillStyle='rgba(150,200,255,.35)';c.fillRect(0,y+5,W,2)}},1,2);mesh(cyl(.08,.08,.22,32),std({map:tt}),null,[0,0,Math.PI/2],s);for(const x of[-1,1]){mesh(cyl(.115,.115,.018,32),w,[x*.118,0,0],[0,0,Math.PI/2],s);mesh(box(.004,.03,.15,.001),std({color:0xf4e2b8}),[x*.129,.0,0],null,s)}mesh(cyl(.012,.012,.44,10),std({color:0x999,metalness:.8}),null,[0,0,Math.PI/2],s);return g}
export function arc(pts,color=0x18e0ee,r=.022){const g=new T.Group(),c=new T.CatmullRomCurve3(pts.map(p=>new T.Vector3(...p))),N=60;const mk=(cc,rr,ro)=>{const m=new T.MeshBasicMaterial({color:cc,depthTest:false,transparent:true,toneMapped:false,fog:false});const t=new T.Mesh(new T.TubeGeometry(c,N,rr,8),m),h=new T.Mesh(new T.ConeGeometry(rr*3.6,rr*8,16),m);t.renderOrder=h.renderOrder=ro;g.add(t,h);return[t,h]};const a=mk(0x06333a,r*1.45,20),b=mk(color,r,21);g.set=v=>{g.visible=v>.02;v=cl(v);for(const[t,h]of[a,b]){t.geometry.setDrawRange(0,Math.floor(v*N)*48);const p=c.getPointAt(v),q=c.getTangentAt(v);h.position.copy(p).addScaledVector(q,r*2);h.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),q)}};g.set(0);return g}
