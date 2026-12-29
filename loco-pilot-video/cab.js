import * as THREE from 'three';
import {mergeGeometries as merge} from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import {RoundedBoxGeometry as RB} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import {V,canvasTex,glowSprite} from './world.js';
import {tex} from './person.js';
const std=o=>new THREE.MeshStandardMaterial(o);
const box=(w,h,d,x=0,y=0,z=0)=>new THREE.BoxGeometry(w,h,d).translate(x,y,z);
const FL=1.45;
export async function buildCab(){
  const C=new THREE.Group(),o={g:C};
  const rep=(t,x,y)=>{t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(x,y);return t};
  const [rub,rubn,lea,lean]=await Promise.all([tex('/tex/rubber_tiles_diff.jpg'),tex('/tex/rubber_tiles_nor_gl.jpg',false),tex('/tex/fabric_leather_01_diff.jpg'),tex('/tex/fabric_leather_01_nor_gl.jpg',false)]);rep(rub,3,2);rep(rubn,3,2);
  const wall=std({color:0xa9b2a8,roughness:.6}),trim=std({color:0x3c4144,roughness:.55,metalness:.2}),blk=std({color:0x131517,roughness:.5}),met=std({color:0xa7a9aa,metalness:.9,roughness:.3});
  const add=(g,m,s=true)=>{const x=new THREE.Mesh(g,m);x.castShadow=s;x.receiveShadow=true;C.add(x);return x};
  add(box(2.9,.06,2.4,0,FL-.03,-1.6),std({map:rub,normalMap:rubn,roughness:.9,color:0x777777}));
  o.back=add(merge([box(2.9,2.3,.05,0,FL+1.1,-2.75)]),wall);o.sides=add(merge([box(.05,.95,2.4,1.45,FL+.42,-1.6),box(.05,.95,2.4,-1.45,FL+.42,-1.6),box(.05,.35,2.4,1.45,FL+2.1,-1.6),box(.05,.35,2.4,-1.45,FL+2.1,-1.6),box(.05,1.1,.5,1.45,FL+1.4,-2.5),box(.05,1.1,.5,-1.45,FL+1.4,-2.5),box(.05,1.1,.16,1.45,FL+1.4,-.52),box(.05,1.1,.16,-1.45,FL+1.4,-.52)]),wall);
  o.ceil=add(box(2.9,.05,2.4,0,FL+2.25,-1.6),wall,true);
  // back wall equipment
  add(merge([box(.8,1.95,.05,0,FL+.98,-2.71),box(.62,1.1,.14,.98,FL+1.35,-2.66),box(.62,.8,.14,-.98,FL+1.5,-2.66)]),std({color:0x87918a,roughness:.55}));
  add(merge([box(.03,.16,.06,-.3,FL+1,-2.66),box(.42,.5,.02,0,FL+1.5,-2.68),...[0,1,2,3].flatMap(i=>[0,1,2].map(j=>box(.07,.1,.05,.78+i*.13,FL+1.05+j*.26,-2.57)))]),blk);
  add(new THREE.CylinderGeometry(.075,.075,.42,18).translate(-1.28,FL+.6,-2.55),std({color:0xb01812,roughness:.35}));
  o.led=new THREE.Mesh(merge([0,1,2,3].map(i=>new THREE.SphereGeometry(.013,8,6).translate(-1.15+i*.11,FL+1.75,-2.58))),new THREE.MeshBasicMaterial({color:0x37ff7a}));C.add(o.led);
  // front frame + desk
  o.front=add(merge([box(.12,1,.1,0,FL+1.5,-.45),box(.14,1,.1,1.38,FL+1.5,-.45),box(.14,1,.1,-1.38,FL+1.5,-.45),box(2.9,.32,.12,0,FL+2.08,-.45),box(2.9,1.05,.06,0,FL+.5,-.42)]),trim);
  const vis=new THREE.Shape();[[-1.12,.70],[-1.12,.77],[-.86,.80],[-.6,1.06],[-.44,1.06],[-.44,.0],[-.7,0],[-.78,.66]].forEach((p,i)=>i?vis.lineTo(...p):vis.moveTo(...p));
  const dg=new THREE.ExtrudeGeometry(vis,{depth:2.8,bevelEnabled:true,bevelSize:.012,bevelThickness:.012,bevelSegments:2});dg.translate(0,FL,-1.4);dg.rotateY(-Math.PI/2);o.desk=add(dg,std({color:0x2f373b,roughness:.6,metalness:.1}));
  // gauges
  const gauge=(g,x,y,r,max,val,lab,unit,red)=>{g.fillStyle='#0b0d0f';g.beginPath();g.arc(x,y,r,0,7);g.fill();g.lineWidth=r*.07;g.strokeStyle='#8b9094';g.stroke();const A=v=>Math.PI*.75+v/max*Math.PI*1.5;if(red){g.strokeStyle='#e03020';g.lineWidth=r*.09;g.beginPath();g.arc(x,y,r*.84,A(red),A(max));g.stroke()}
    g.strokeStyle='#e8f4f0';g.fillStyle='#e8f4f0';g.textAlign='center';g.textBaseline='middle';for(let i=0;i<=max*1.0001;i+=max/20){const big=Math.round(i/(max/20))%4===0,a=A(i);g.lineWidth=big?r*.035:r*.015;g.beginPath();g.moveTo(x+Math.cos(a)*r*.9,y+Math.sin(a)*r*.9);g.lineTo(x+Math.cos(a)*r*(big?.74:.81),y+Math.sin(a)*r*(big?.74:.81));g.stroke();if(big){g.font=`600 ${r*.17}px sans-serif`;g.fillText(+(i).toFixed(1),x+Math.cos(a)*r*.57,y+Math.sin(a)*r*.57)}}
    g.font=`${r*.15}px sans-serif`;g.fillText(unit,x,y+r*.36);g.fillText(lab,x,y+r*.72);const a=A(Math.min(val,max));g.strokeStyle='#ff5a28';g.lineWidth=r*.06;g.beginPath();g.moveTo(x-Math.cos(a)*r*.15,y-Math.sin(a)*r*.15);g.lineTo(x+Math.cos(a)*r*.72,y+Math.sin(a)*r*.72);g.stroke();g.fillStyle='#ccc';g.beginPath();g.arc(x,y,r*.09,0,7);g.fill()};
  const draw=(sp,bp,al)=>(g,w,h)=>{g.fillStyle='#23282b';g.fillRect(0,0,w,h);gauge(g,170,150,130,180,sp,'SPEED','km/h',130);gauge(g,425,135,100,10,bp,'BP','kg/cm²');gauge(g,650,135,100,10,Math.max(0,(5-bp)*.76),'BC','kg/cm²');
    g.fillStyle='#04121a';g.fillRect(780,40,230,190);g.fillStyle='#38d0ff';g.font='bold 58px sans-serif';g.textAlign='center';g.fillText(Math.round(sp),895,110);g.font='22px sans-serif';g.fillText('km/h',895,155);g.fillStyle=al?'#ff3020':'#30e070';g.fillRect(800,185,190,30);g.fillStyle='#000';g.font='bold 20px sans-serif';g.fillText(al?'VIGILANCE':'NORMAL',895,201)};
  o.panel=canvasTex(1024,280,draw(110,5,false));let last='';o.set=(sp,bp,al)=>{const k=[Math.round(sp*2),Math.round(bp*20),al].join();if(k!==last){last=k;o.panel.redraw(draw(sp,bp,al))}};
  const M=new THREE.Matrix4().makeBasis(V(-1,0,0),V(0,.7071,.7071),V(0,.7071,-.7071));
  const pan=(x,w,h,map)=>{const m=new THREE.Mesh(new THREE.PlaneGeometry(w,h),std({map,emissiveMap:map,emissive:0xffffff,emissiveIntensity:.75,roughness:.85}));m.quaternion.setFromRotationMatrix(M);m.position.set(x,FL+.93+.018,-.73-.018);C.add(m);return m};
  pan(.72,1.12,.3,o.panel);const p2=canvasTex(1024,280,(g,w,h)=>{g.fillStyle='#23282b';g.fillRect(0,0,w,h);gauge(g,140,140,105,10,8.2,'MR','kg/cm²');gauge(g,380,140,105,30,25,'OHE','kV');for(let i=0;i<10;i++){g.fillStyle=['#30e070','#e0b030','#334'][i%3];g.beginPath();g.arc(560+(i%5)*85,95+(i>4)*90,22,0,7);g.fill()}});pan(-.72,1.12,.3,p2);
  // controls: LP on +x. master controller (his right), brake handle (his left), horn, VCD mushroom + lamp
  const base=(x,z,r=.055)=>add(new THREE.CylinderGeometry(r,r*1.2,.035,24).translate(x,FL+.795,z),blk);
  const lever=(x,z,col)=>{base(x,z);const g=new THREE.Group();g.position.set(x,FL+.80,z);const a=new THREE.Mesh(new THREE.CylinderGeometry(.011,.013,.13,12).translate(0,.065,0),met),b=new THREE.Mesh(new THREE.SphereGeometry(.028,18,14).scale(1.35,.8,.9).translate(0,.14,0),std({color:col,roughness:.3}));a.castShadow=b.castShadow=true;g.add(a,b);C.add(g);return g};
  o.throttle=lever(.42,-1.04,0x111111);o.brake=lever(1.06,-1.04,0xb01510);o.alpBrake=lever(-.05,-1.07,0xd01a10);
  base(.60,-1.04,.05);o.vcd=add(new THREE.CylinderGeometry(.042,.036,.03,28).translate(0,0,0),std({color:0xe02015,roughness:.3,emissive:0xff1500,emissiveIntensity:.15}));o.vcd.position.set(.60,FL+.835,-1.04);
  const ltex=canvasTex(256,64,(g)=>{g.fillStyle='#d9c400';g.fillRect(0,0,256,64);g.fillStyle='#111';g.font='bold 46px sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText('V C D',128,34)});
  const lab=new THREE.Mesh(new THREE.PlaneGeometry(.12,.03),std({map:ltex,roughness:.6}));lab.rotation.set(-Math.PI/2,0,Math.PI);lab.position.set(.60,FL+.794,-1.10);C.add(lab);
  o.lamp=new THREE.Mesh(new THREE.SphereGeometry(.026,20,14),new THREE.MeshBasicMaterial({color:0x331100}));o.lamp.position.set(.60,FL+1.075,-.60);C.add(o.lamp);base(.60,-.60,.01);o.lampGlow=glowSprite(0xff5a10,.7);o.lampGlow.position.set(.60,FL+1.085,-.63);C.add(o.lampGlow);
  add(merge([...[0,1,2,3,4].map(i=>box(.03,.02,.03,.12-i*.09,FL+.80,-1.0)),box(.2,.02,.14,-.6,FL+.80,-1.0)]),blk);
  // seats
  lea.repeat.set(1,1);const sm=std({map:lea,normalMap:lean,color:0x4a5560,roughness:.6});
  for(const x of [.72,-.72]){const a=(w,h,d,y,z,rx=0)=>{const m=new THREE.Mesh(new RB(w,h,d,4,.04),sm);m.position.set(x,FL+y,z);m.rotation.x=rx;m.castShadow=m.receiveShadow=true;C.add(m)};a(.5,.12,.5,.43,-1.56);a(.48,.68,.11,.84,-1.89,-.08);a(.28,.16,.09,1.28,-1.93,-.05);add(merge([new THREE.CylinderGeometry(.05,.05,.36,14).translate(x,FL+.2,-1.68),new THREE.CylinderGeometry(.2,.22,.03,20).translate(x,FL+.02,-1.68)]),trim)}
  // lights
  o.top=new THREE.SpotLight(0xffe2b8,7,5,1.05,.8,1.6);o.top.position.set(.15,FL+2.2,-1.0);o.top.target.position.set(0,FL+.6,-1.65);o.top.castShadow=true;o.top.shadow.mapSize.set(1024,1024);o.top.shadow.bias=-.002;o.top.shadow.camera.near=.1;o.top.shadow.normalBias=.01;C.add(o.top,o.top.target);
  o.fill=new THREE.PointLight(0x7fc4ff,.5,3,1.6);o.fill.position.set(.3,FL+1.28,-.98);C.add(o.fill);
  o.red=new THREE.PointLight(0xff3a10,0,4,1.6);o.red.position.set(.55,FL+1.2,-.8);C.add(o.red);
  o.setLamp=k=>{o.lamp.material.color.setRGB(.07+2.6*k,.015+.55*k,.01);o.lampGlow.material.opacity=k;o.lampGlow.visible=k>.01;o.red.intensity=2.2*k;o.vcd.material.emissiveIntensity=.15+1.2*k};
  o.LP=V(.72,FL+.455,-1.60);o.ALP=V(-.72,FL+.455,-1.60);o.FL=FL;
  // hand anchor points
  o.pt={thr:V(.42,FL+.965,-1.125),brk:V(1.06,FL+.965,-1.125),vcd:V(.60,FL+.93,-1.17),lapL:V(.90,FL+.66,-1.27),lapR:V(.56,FL+.66,-1.27)};
  return o;
}
// guard's compartment (own little set, far away from the line)
export async function buildGuardRoom(){
  const G=new THREE.Group(),o={g:G};const add=(g,m)=>{const x=new THREE.Mesh(g,m);x.castShadow=x.receiveShadow=true;G.add(x);return x};
  const wall=std({color:0xc3bfae,roughness:.6}),grn=std({color:0x5b7464,roughness:.6}),blk=std({color:0x15171a,roughness:.5}),red=std({color:0xb21a12,roughness:.35});
  add(box(3,.05,3,0,-.025,0),std({color:0x55524c,roughness:.8}));add(box(3,2.4,.05,0,1.2,-1),wall);add(merge([box(.05,.95,3,-1.3,.47,0),box(.05,.5,3,-1.3,2.15,0),box(.05,1,1.1,-1.3,1.4,-.7),box(.05,1,.4,-1.3,1.4,1.0)]),wall);add(box(.05,2.4,3,1.3,1.2,0),wall);add(box(3,.05,3,0,2.4,0),wall);add(merge([box(2.6,.9,.02,0,.45,-.965),box(.02,.9,3,1.27,.45,0)]),grn);
  add(merge([box(.65,.08,.5,0,.46,-.5),box(.65,.6,.07,0,.85,-.78),box(.6,.44,.45,0,.22,-.5)]),std({color:0x2e4a66,roughness:.6}));
  add(merge([box(.4,.6,.12,.82,1.55,-.92),box(.02,1.2,.02,.82,.8,-.93)]),std({color:0x8b9088,roughness:.5}));
  const gt=canvasTex(256,256,(g)=>{g.fillStyle='#ddd';g.beginPath();g.arc(128,128,126,0,7);g.fill();g.fillStyle='#0b0d0f';g.beginPath();g.arc(128,128,112,0,7);g.fill();g.strokeStyle='#fff';g.lineWidth=5;for(let i=0;i<=10;i++){const a=2.36+i*.471;g.beginPath();g.moveTo(128+Math.cos(a)*100,128+Math.sin(a)*100);g.lineTo(128+Math.cos(a)*80,128+Math.sin(a)*80);g.stroke()}g.strokeStyle='#ff5a28';g.lineWidth=9;const a=2.36+5*.471;g.beginPath();g.moveTo(128,128);g.lineTo(128+Math.cos(a)*78,128+Math.sin(a)*78);g.stroke();g.fillStyle='#fff';g.font='28px sans-serif';g.textAlign='center';g.fillText('BP',128,200)});
  const gm=new THREE.Mesh(new THREE.CircleGeometry(.12,32),std({map:gt,emissiveMap:gt,emissive:0xffffff,emissiveIntensity:.4}));gm.position.set(.82,1.68,-.855);G.add(gm);
  o.handle=new THREE.Group();o.handle.position.set(.55,1.18,-.6);const h1=new THREE.Mesh(new THREE.CylinderGeometry(.014,.014,.26,12).translate(0,.13,0),std({color:0xaaaaaa,metalness:.9,roughness:.3})),h2=new THREE.Mesh(new THREE.SphereGeometry(.035,18,14).translate(0,.27,0),red);o.handle.add(h1,h2);G.add(o.handle);add(merge([box(.12,.9,.12,.55,.72,-.6)]),std({color:0x6d7270,roughness:.5}));
  o.radio=new THREE.Group();const ra=new THREE.Mesh(merge([box(.055,.13,.032),new THREE.CylinderGeometry(.006,.007,.13,8).translate(.018,.125,0)]),blk);o.radioLed=new THREE.Mesh(new THREE.SphereGeometry(.005,8,6).translate(-.015,.07,0),new THREE.MeshBasicMaterial({color:0xff3322}));ra.castShadow=true;o.radio.add(ra,o.radioLed);G.add(o.radio);
  o.l=new THREE.SpotLight(0xffe6c4,16,6,1.0,.8,1.5);o.l.position.set(.3,2.3,1.0);o.l.target.position.set(0,.9,-.5);o.l.castShadow=true;o.l.shadow.mapSize.set(1024,1024);o.l.shadow.bias=-.002;G.add(o.l,o.l.target);o.f=new THREE.PointLight(0x7fa8ff,.8,4,1.5);o.f.position.set(-1.0,1.5,.6);G.add(o.f);
  return o;
}
