import * as THREE from 'three';
import {buildWorld,buildTrain,V,glowSprite,LOCO_L,COACH_L,GAP} from './world.js';
import {buildCab,buildGuardRoom} from './cab.js';
import {loadPerson} from './person.js';
import {mk,C,cl,ease,sm} from './overlay.js';
import TL from './timeline.json';import CAP from './captions.json';import WARP from './warp.json';import SJ from './shots.json';
const Q=new URLSearchParams(location.search),GW=+(Q.get('w')||720),GH=Math.round(GW*16/9);
const out=document.createElement('canvas');out.width=1080;out.height=1920;document.body.append(out);const g=out.getContext('2d',{willReadFrequently:true});const O=mk(g);
const bl=document.createElement('canvas');bl.width=135;bl.height=240;const bg=bl.getContext('2d');
const T=i=>TL[i].t, END=TL.at(-1).t+TL.at(-1).d+1.6;window.DUR=END;
const VMAX=30.56;
window.ready=(async()=>{
  for(const [w,r] of [[800,'tamil'],[800,'latin'],[700,'tamil'],[700,'latin'],[600,'tamil'],[600,'latin']]){const f=new FontFace('Mukta Malar',`url(/font/mukta-malar-${r}-${w}-normal.woff2)`,{weight:String(w),unicodeRange:r==='tamil'?'U+0B80-0BFF,U+200C-200D,U+25CC':'U+0000-00FF,U+2000-200B,U+2010-206F,U+20AC,U+2122'});document.fonts.add(await f.load())}
  const R=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true,powerPreference:'high-performance'});R.setSize(GW,GH,false);R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFShadowMap;R.toneMapping=THREE.ACESFilmicToneMapping;R.toneMappingExposure=1.1;
  const S=new THREE.Scene(),cam=new THREE.PerspectiveCamera(40,GW/GH,.05,2000);
  const mkEnv=(top,mid,bot)=>{const e=new THREE.Scene();e.add(new THREE.Mesh(new THREE.SphereGeometry(10,32,24),new THREE.ShaderMaterial({side:1,vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:`varying vec3 d;void main(){float y=normalize(d).y;gl_FragColor=vec4(y>0.?mix(vec3(${mid}),vec3(${top}),pow(y,.5)):mix(vec3(${mid})*.5,vec3(${bot}),min(1.,-y*4.)),1.);}`})));const p=new THREE.PMREMGenerator(R);const t=p.fromScene(e,.02).texture;return t};
  const envN=mkEnv('.10,.16,.30','.22,.30,.45','.03,.035,.04'),envD=mkEnv('.35,.55,.9','1.3,.8,.5','.12,.1,.08'),envC=mkEnv('.5,.47,.42','.22,.25,.3','.06,.06,.07');
  const W=await buildWorld(S),tr=buildTrain(9),cab=await buildCab(),gr=await buildGuardRoom();
  const [LP,AP,GD]=await Promise.all(['lp','alp','guard'].map(loadPerson));
  S.add(tr.g);tr.g.add(cab.g);cab.g.add(LP.root,AP.root);LP.root.position.copy(cab.LP);AP.root.position.copy(cab.ALP);gr.g.position.set(0,-300,0);S.add(gr.g);gr.g.add(GD.root);
  const moon=new THREE.DirectionalLight(0x9fbfff,1.5);moon.castShadow=true;moon.shadow.mapSize.set(2048,2048);const sc=moon.shadow.camera;sc.left=-26;sc.right=26;sc.top=26;sc.bottom=-26;sc.near=1;sc.far=140;moon.shadow.bias=-.0008;moon.shadow.normalBias=.05;S.add(moon,moon.target);
  const fogN=new THREE.Color(0x101a2c),fogD=new THREE.Color(0xc48a66);S.fog=new THREE.Fog(0x101a2c,60,620);
  const side=new THREE.PointLight(0xaecbff,0,60,1.2);S.add(side);
  // ---- extra props: sparks, kavach tag/tower/rings, distance markers
  const SP=420,sg=new THREE.BufferGeometry();sg.setAttribute('position',new THREE.BufferAttribute(new Float32Array(SP*6),3));const sparks=new THREE.LineSegments(sg,new THREE.LineBasicMaterial({color:0xffb050,blending:THREE.AdditiveBlending,transparent:true}));sparks.frustumCulled=false;sparks.visible=false;S.add(sparks);
  const h=i=>{const x=Math.sin(i*127.1)*43758.5453;return x-Math.floor(x)};
  const setSparks=(t,z,amt,wz=[2.2,4,5.8,13.8,15.6,17.4])=>{sparks.visible=amt>.01;if(!sparks.visible)return;const a=sg.attributes.position.array;for(let i=0;i<SP;i++){const life=.45,ph=(t/life+h(i))%1,q=Math.floor(t/life+h(i)),k=i*6;const on=h(i+3)<amt;const s=h(i+5)<.5?-1:1,x=s*(.88+.1*h(i+7)),w=wz[i%wz.length],vx=s*(h(i+q*3+1)-.25)*2.6,vy=1+2.6*h(i+q*5+2),vz=-5-9*h(i+q*7+3);const P=(u)=>[x+vx*u,.27+vy*u-4.9*u*u,z-w+vz*u];const u=ph*life,A=P(u),B=P(Math.max(u-.028,0));for(let j=0;j<3;j++){a[k+j]=on?A[j]:0;a[k+3+j]=on?B[j]:-50}if(!on){a[k+1]=-50}}sg.attributes.position.needsUpdate=true};
  const tag=new THREE.Group();tag.add(new THREE.Mesh(new THREE.BoxGeometry(.3,.09,.5),new THREE.MeshStandardMaterial({color:0xffc400,roughness:.4,emissive:0xffa000,emissiveIntensity:.5})));const tagG=glowSprite(0xffc040,1.6);tag.add(tagG);tag.position.y=.13;S.add(tag);
  const tow=new THREE.Group();{const m=new THREE.MeshStandardMaterial({color:0xb9bec2,metalness:.6,roughness:.45});const bar=(a,b,r)=>{const d=b.clone().sub(a),q=new THREE.Mesh(new THREE.CylinderGeometry(r,r,d.length(),6),m);q.position.copy(a.clone().add(b).multiplyScalar(.5));q.quaternion.setFromUnitVectors(V(0,1,0),d.normalize());tow.add(q)};const HT=22;const w=y=>1.5*(1-y/HT)+.3;const cn=[[1,1],[1,-1],[-1,-1],[-1,1]];for(let y=0;y<HT;y+=2)for(let i=0;i<4;i++){const [a,b]=cn[i],[c,d]=cn[(i+1)%4];bar(V(a*w(y),y,b*w(y)),V(a*w(y+2),y+2,b*w(y+2)),.06);bar(V(a*w(y),y,b*w(y)),V(c*w(y+2),y+2,d*w(y+2)),.03);bar(V(a*w(y),y,b*w(y)),V(c*w(y),y,d*w(y)),.03)}bar(V(0,HT,0),V(0,HT+4,0),.07);const r=glowSprite(0xff2a1a,3);r.position.y=HT+4.1;tow.add(r)}tow.position.set(12,-1,0);S.add(tow);
  const rings=[...Array(9)].map(()=>{const m=new THREE.Mesh(new THREE.TorusGeometry(1,.02,8,64),new THREE.MeshBasicMaterial({color:0x46d3ff,transparent:true,blending:THREE.AdditiveBlending,depthWrite:false}));S.add(m);return m});
  const marks=[...Array(5)].map((_,i)=>{const m=new THREE.Mesh(new THREE.BoxGeometry(9,.04,.8),new THREE.MeshBasicMaterial({color:i===4?0xff4133:0xffc53d,transparent:true,opacity:.85}));m.position.set(-2.6,.33,0);S.add(m);return m});
  const trail=new THREE.Mesh(new THREE.PlaneGeometry(1.6,1).rotateX(-Math.PI/2).translate(0,0,.5),new THREE.MeshBasicMaterial({color:0xff4a20,transparent:true,opacity:.5,blending:THREE.AdditiveBlending,depthWrite:false}));trail.position.y=.3;S.add(trail);
  // ================= state helpers
  const scr=p=>{const q=p.clone().project(cam);return [(q.x*.5+.5)*1080,(-q.y*.5+.5)*1920]};
  const look=(p,t,fov=40)=>{cam.fov=fov;cam.position.copy(p);cam.up.set(0,1,0);cam.lookAt(t);cam.updateProjectionMatrix();cam.updateMatrixWorld(true)};
  const shake=(t,a)=>V((Math.sin(t*31)+Math.sin(t*47.3))*a,(Math.sin(t*37.7)+Math.sin(t*53.1))*a,0);
  let Z=0,mode='';
  const setZ=z=>{Z=z;tr.g.position.z=z;tr.spin(z);W.follow(z);tr.g.updateMatrixWorld(true)};
  const setMode=(m,dawn=0)=>{ // ext | cab | guard
    cab.g.visible=m==='cab';tr.locoBody.visible=m!=='cab';gr.g.visible=m==='guard';tr.g.visible=m!=='guard';
    const night=1-dawn;S.environment=m==='ext'?(dawn>.5?envD:envN):envC;S.environmentIntensity=m==='ext'?(dawn>.5?.75:.62):(dawn>.5?.75:.26);
    S.fog.color.copy(fogN).lerp(fogD,dawn);S.fog.near=dawn>.5?160:60;S.fog.far=dawn>.5?1300:620;W.sky.material.uniforms.dawn.value=dawn;W.hills[0].material.color.set(dawn>.5?0x7a6a72:0x0d1626);W.hills[1].material.color.set(dawn>.5?0x54484d:0x080f1a);
    moon.color.set(dawn>.5?0xffc896:0x9fbfff);moon.intensity=m==='guard'?0:dawn>.5?3.2:(m==='cab'?.5:1.7);
    tr.spot.intensity=dawn>.5?200:1200;tr.spot2.intensity=m==='cab'?40:70;tr.beam.visible=dawn<.5&&m!=='cab';tr.lampGlow.material.opacity=dawn>.5?.4:1;R.toneMappingExposure=m==='cab'?1.3:dawn>.5?.92:1.1;cab.top.intensity=dawn>.5?2.5:7;cab.fill.intensity=dawn>.5?.2:.6;mode=m};
  const place=()=>{const c=V(0,1,cam.position.z+8*Math.sign(cam.getWorldDirection(V()).z||1));const cx=mode==='cab'?V(0,2,Z-1.6):c;moon.target.position.copy(cx);const d=W.sky.material.uniforms.dawn.value>.5?V(.62,.42,.66):V(.62,.72,-.32);moon.position.copy(cx).addScaledVector(d.normalize(),70);moon.target.updateMatrixWorld();moon.updateMatrixWorld()};
  const N=V;const DN=N(0,-1,0);
  // people poses (positions local to the cab, converted to world)
  const cw=p=>cab.g.localToWorld(p.clone());
  const seat=(P,t,seedy)=>{P.reset();P.sit(1.5,1.45,.1);const br=Math.sin(t*1.6+seedy)*.012;P.torso(.03+br,0,Math.sin(t*2.3+seedy)*.006)};
  const blink=(t,s)=>{const p=(t+s)%3.1;return p<.14?Math.sin(p/.14*Math.PI):0};
  const hands=(P,L,Rr,o={})=>{const f=N(0,-.25,1),pm=DN;P.arm('L',cw(L),N(.75,-1,-.35),{dir:o.ld||f,palm:o.lp||pm});P.arm('R',cw(Rr),N(-.75,-1,-.35),{dir:o.rd||f,palm:o.rp||pm});P.fist('L',o.lf??.55);P.fist('R',o.rf??.55)};
  const lpSleep=(t,k=1,o={})=>{seat(LP,t,0);const nod=Math.sin(t*.9)*.05*k;LP.torso(.03+.09*k,0,.05*k+Math.sin(t*1.1)*.01);LP.head(-.02+.36*k+nod,.08*k,.24*k);LP.lids(Math.max(k,blink(t,0)));LP.look(0,.1*k);LP.rot('jaw',.12*k);hands(LP,o.L||cab.pt.lapL,o.R||cab.pt.lapR,{lf:.7,rf:.7,...o})};
  const lpAwake=(t,o={})=>{seat(LP,t,0);LP.torso(o.tp??.07);LP.head(o.p??.02,o.y??Math.sin(t*.5)*.06,0);LP.lids(blink(t,.4));LP.look(o.ey||0,o.ep||0);LP.rot('jaw',o.j||0);hands(LP,o.L||cab.pt.lapL,o.R||cab.pt.thr,{lf:.7,rf:.95,...o})};
  const apIdle=(t,o={})=>{seat(AP,t,2);AP.torso(o.tp??.03,o.ty||0,o.tr||0);AP.head(o.p??.03,o.y??Math.sin(t*.4+1)*.08,0);AP.lids(blink(t,1.7));AP.look(o.ey||0,0);AP.rot('jaw',o.j||0);const p=cab.pt;hands(AP,o.L||N(-.54,p.lapL.y,-1.36),o.R||N(-.90,p.lapL.y,-1.36),{lf:.6,rf:.6,...o})};
  const talk=t=>Math.max(0,Math.sin(t*17)*.5+Math.sin(t*11.3)*.5)*.16;
  const cz=(x,y,z)=>V(x,y,Z+z); // camera helper relative to the train nose
  const F=cab.FL;
  // ================= shots
  const shots=[];const sh=(i,fn,t0,t1)=>shots.push({a:t0??(T(i)-.12),fn,i});
  const cruise=t=>1000+VMAX*t;
  sh(0,(t)=>{setMode('ext');setZ(cruise(t)-1000+900);const z0=cruise(1.9)-100+4;look(V(5.0,1.2+t*.12,z0+9),V(.2,2.7,z0-12),46);side.position.set(6,5,z0);side.intensity=14},0);
  shots[0].o=(t)=>{O.title('அதிகாலை 3:00 மணி','',t+.3)};
  sh(1,(t)=>{setMode('ext');setZ(cruise(t));const k=t*.9;look(cz(9.6-k*.5,1.6+.12*k,3.5-k*3.4).add(shake(t,.006)),cz(.2,2.35,-8.5-k*1.1),46);side.position.copy(cz(8,6,-4));side.intensity=26});
  shots[1].o=(t)=>{O.title('110 km/h','வேகத்தில் ஓடும் ட்ரெயின்',t,C.cy)};
  sh(2,(t)=>{setMode('ext');setZ(cruise(t));look(cz(17-t*1.1,15+t*.6,24),cz(-1,0,-44),46);side.position.copy(cz(12,14,-20));side.intensity=60});
  shots[2].o=(t)=>{O.title('1000+ பயணிகள்','இவங்க உயிர் யார் கையில?',t)};
  sh(3,(t)=>{setMode('cab');setZ(cruise(t));cab.set(110,5,false);cab.setLamp(0);const k=sm((t-.2)/1.8);lpSleep(t,k);apIdle(t,{y:-.5});look(cz(.46,F+1.16,-.40).lerp(cz(.58,F+1.10,-.70),sm(t/3.6)),cz(.72,F+1.13,-1.5),46);cab.front.visible=false});
  shots[3].o=(t)=>{if(t>.9)O.title('பைலட் தூங்கிட்டா?','என்ன நடக்கும்?',t-.9,C.red);O.flash('rgba(0,0,0,.9)',.7*sm(t/2))};
  sh(4,(t)=>{setMode('cab');setZ(cruise(t));cab.set(110,5,false);lpSleep(t,1);apIdle(t,{y:-.6});look(cz(.30,F+1.50,-2.55+.1*t).add(shake(t,.0025)),cz(.50,F+1.05,.4),62)});
  shots[4].o=(t)=>{if(t<1.75)O.title('மோதிடுமா?','',t,C.red);else O.title('இல்ல!','',t-1.75,C.gr)};
  sh(5,(t)=>{setMode('ext');setZ(cruise(t));look(cz(-6.2+t*.5,1.5,12.5-t*.5).add(shake(t,.005)),cz(.6,3.0,-3),46);side.position.copy(cz(-7,5,7));side.intensity=30});
  shots[5].o=(t)=>{O.title('4 அடுக்கு பாதுகாப்பு','',t,C.gr);const n=['அசிஸ்டென்ட் பைலட்','VCD கருவி','கவச் சிஸ்டம்','ட்ரெயின் மேனேஜர்'];n.forEach((s,i)=>{const k=ease((t-.45-i*.38)/.35);if(k<=0)return;const x=150+(i%2)*400,y=1010+Math.floor(i/2)*180;g.save();g.globalAlpha=k;g.translate(0,60*(1-k));O.box(60+(i%2)*490,y-72,470,150,30,'rgba(6,12,20,.82)',C.gr,4);O.shield(125+(i%2)*490,y+3,44,C.gr);O.text(String(i+1),125+(i%2)*490,y+5,50,'#07130c',{st:0});O.text(s,185+(i%2)*490,y+4,42,'#fff',{al:'left',st:0,max:325});g.restore()})};
  sh(6,(t)=>{setMode('cab');setZ(cruise(t));cab.set(110,5,false);lpAwake(t);apIdle(t,{y:.12+Math.sin(t)*.05});look(cz(-.25-t*.05,F+1.30,-.42),cz(-.74,F+1.08,-1.6),44);cab.front.visible=false});
  shots[6].o=(t)=>O.layer(1,'அசிஸ்டென்ட் பைலட்','Assistant Loco Pilot (ALP)',t);
  sh(7,(t)=>{setMode('cab');setZ(cruise(t));cab.set(110,5,false);const a=t>3.1&&t<4.3,b=t>4.5&&t<5.8;lpAwake(t,{y:a||b?-.55:-.22,j:b?talk(t):0});const pt=sm((t-2.8)/.4)*(1-sm((t-6)/.5));apIdle(t,{y:t>4.4&&t<5.8?.5:-.12,j:a?talk(t):0,L:N(-.54,cab.pt.lapL.y,-1.36).lerp(N(-.42,F+1.28,-1.12),pt),lf:.6});look(cz(-1.52+t*.02,F+1.52,.20-t*.02),cz(.10,F+.98,-1.8),64);side.position.copy(cz(-.7,F+1.7,.9));side.intensity=2.2;cab.front.visible=false});
  shots[7].o=(t)=>{O.layer(1,'அசிஸ்டென்ட் பைலட்','Assistant Loco Pilot (ALP)',9);if(t<2.7){O.pill('ALP',cl(scr(cz(-.72,F+1.5,-1.6))[0],120,900),scr(cz(-.72,F+1.5,-1.6))[1]-30,44,C.am,t-.4);O.pill('லோக்கோ பைலட்',cl(scr(cz(.72,F+1.55,-1.6))[0],250,860),scr(cz(.72,F+1.55,-1.6))[1]-30,44,C.cy,t-.8)}
    const A=scr(cz(-.72,F+1.33,-1.6)),B=scr(cz(.72,F+1.33,-1.6));O.bubble('சிக்னல் பச்சை!',330,560,A[0],A[1],C.am,t-3.0);O.bubble('ஆமா, பச்சை!',760,690,B[0],B[1],C.cy,t-4.5)};
  sh(8,(t)=>{setMode('cab');setZ(cruise(t));cab.set(110,5,false);cab.front.visible=false;const e=sm((t-3.6)/.6);const r=sm((t-1.3)/.6)*(1-sm((t-3.4)/.5)),q=Math.sin(t*15)*.035*(t>1.9&&t<3.3?1:0);lpSleep(t,1-.85*sm((t-3.0)/.5));LP.rot('spine01',0,0,.05*r+q);LP.root.updateMatrixWorld(true);
     const s=cab.pt.brk;apIdle(t,{y:.75-.2*e,ty:.35*Math.max(r,e),tr:-.22*Math.max(r,e),tp:.05+.18*e,j:r>.5?talk(t):0,L:N(-.54,cab.pt.lapL.y,-1.36).lerp(N(.36,F+1.04+q*.3,-1.45),r).lerp(N(.02,F+.955,-1.15),e),ld:N(1,-.1+.0*r,.35).lerp(N(.7,-.2,1),e),lf:.35+.5*e});cab.alpBrake.rotation.x=-.5*sm((t-4.6)/.5);look(cz(-1.50+t*.02,F+1.50,.18-t*.03),cz(.12,F+.98,-1.8),64);side.position.copy(cz(-.7,F+1.7,.9));side.intensity=2.2});
  shots[8].o=(t)=>{if(t<3.4){O.pill('பதில் இல்லை!',540,330,64,C.red,t-.2,'#fff');O.bubble('சார்! முழிங்க!',330,560,...scr(cz(-.5,F+1.3,-1.55)),C.am,t-1.6)}else O.pill('தேவைப்பட்டா ALP-யே பிரேக் போடுவார்',540,330,54,C.am,t-3.5)};
  sh(9,(t)=>{setMode('cab');setZ(cruise(t));cab.set(110,5,false);const k=sm(t/4);lpSleep(t,1,{});apIdle(t,{y:-.6});cab.setLamp(.0);look(cz(.16,F+1.42,-1.60).lerp(cz(.36,F+1.18,-1.45),k),cz(.58,F+.88,-.98),50)});
  shots[9].o=(t)=>{if(t<1.7)O.title('அவரும் கவனிக்கலைன்னா?','',t,C.red);else O.layer(2,'VCD கருவி','Vigilance Control Device',t-1.7);if(t>2.4){const p=scr(cz(.60,F+.85,-1.0));O.arrow(p[0]-190,p[1]-250,p[0]-45,p[1]-60,C.am,(t-2.4)/.4);O.pill('VCD பட்டன்',p[0]-200,p[1]-300,50,C.am,t-2.5)}};
  sh(10,(t)=>{setMode('cab');setZ(cruise(t));cab.set(110,5,false);lpAwake(t,{y:.1});apIdle(t);look(cz(.98-t*.04,F+1.28,-.45),cz(.70,F+1.08,-1.6),46);cab.front.visible=false});
  shots[10].o=(t)=>{O.layer(2,'VCD கருவி','Vigilance Control Device',9);const h0=scr(cz(.72,F+1.24,-1.6)),y=h0[1]+Math.sin(t*2.6)*230;g.save();const q=g.createLinearGradient(0,y-70,0,y);q.addColorStop(0,'rgba(70,211,255,0)');q.addColorStop(1,'rgba(70,211,255,.45)');g.fillStyle=q;g.fillRect(120,y-70,840,70);g.fillStyle=C.cy;g.fillRect(120,y,840,4);g.restore();O.pill('விழிப்பு நிலை: கண்காணிப்பில்',540,1290,46,C.cy,t-1.6)};
  sh(11,(t)=>{setMode('cab');setZ(cruise(t));cab.set(110,5,false);lpSleep(t,sm(t/2.5)*.9);apIdle(t,{y:-.5});look(cz(.46,F+1.16,-.38),cz(.71,F+1.12,-1.5),50);cab.front.visible=false});
  shots[11].o=(t)=>{O.pill('ஒவ்வொரு 60 விநாடிக்கும்',540,215,56,C.am,t);const n=Math.max(0,60-Math.floor(cl((t-.3)/3.8)*42));O.ring(540,470,165,n/60,String(n),'விநாடி',n>25?C.gr:C.am)};
  sh(12,(t)=>{setMode('cab');setZ(cruise(t));const st=t<1.45?0:t<2.85?1:t<4.35?2:3,p=cab.pt;const thr=st===0?sm(t/.8):1-sm((t-1.3)/.4),br=st===2?sm((t-2.9)/.5)*(1-sm((t-4.1)/.3)):0,vc=st===3?sm((t-4.7)/.25)*(1-sm((t-5.4)/.3)):0;cab.throttle.rotation.x=.35*thr;cab.brake.rotation.x=-.4*br;cab.vcd.position.y=F+.835-.012*vc;cab.set(110-6*sm(t/2),5-.5*br,false);cab.setLamp(0);
     const horn=st===1?1:0;const Rh=p.thr.clone().add(N(0,-.0,.045*thr));const go=st===1?N(.12,F+.90,-1.1):st===3?p.vcd.clone().add(N(0,-.022*vc,0)):Rh;const Lh=st===2?p.brk.clone().add(N(0,0,-.05*br)):N(1.02,F+.70,-1.32);const kk=x=>sm(x/.35);const prev=st===0?p.lapR:st===1?p.thr:st===2?N(.12,F+.90,-1.1):p.thr;const lt=[0,1.45,2.85,4.35][st];
     lpAwake(t,{p:.2,y:st===2?.15:-.1,L:st===2?N(1.02,F+.70,-1.32).lerp(Lh,kk(t-2.85)):Lh,R:prev.clone().lerp(st===2?p.thr:go,kk(t-lt)),rf:st===3||st===1?.35:.95,lf:.9});apIdle(t);look(cz(.52,F+1.62,-.22),cz(.72,F+.96,-1.30),56);cab.front.visible=false});
  shots[12].o=(t)=>{O.text('இதில் ஏதாவது ஒண்ணு போதும்',540,190,52,C.am);['வேகம் மாற்றம்','ஹாரன்','பிரேக்','VCD பட்டன்'].forEach((s,i)=>{const at=[0,1.45,2.85,4.35][i],on=t>at,x=60+(i%2)*490,y=250+Math.floor(i/2)*130;O.box(x,y,470,112,28,on?'rgba(20,90,50,.9)':'rgba(6,12,20,.78)',on?C.gr:'rgba(255,255,255,.3)',4);O.text(s,x+36,y+59,46,'#fff',{al:'left',st:0,max:320});if(on)O.check(x+405,y+56,46,C.gr)})};
  const cnt=(t,n,u,col,f)=>O.ring(540,470,165,f,n,u,col);
  sh(13,(t)=>{setMode('cab');setZ(cruise(t));cab.set(110,5,t>.9);lpSleep(t,1);apIdle(t,{y:-.7});const f=t>1.2?(Math.sin(t*13)>0?1:.05):0;cab.setLamp(f);look(cz(.30,F+1.50,-1.85).lerp(cz(.40,F+1.36,-1.5),sm(t/3.6)),cz(.60,F+.97,-.7),50);shots[13].f=f});
  shots[13].o=(t)=>{O.pill('60 விநாடி முடிஞ்சது. எச்சரிக்கை 1',540,215,54,C.red,t,'#fff');if(t>1.2){const p=scr(cz(.60,F+1.075,-.6));O.arrow(p[0]-230,p[1]-250,p[0]-35,p[1]-45,C.am,(t-1.3)/.35);O.pill('விளக்கு மின்னுது',p[0]-190,p[1]-300,52,C.am,t-1.3)}O.flash('rgba(255,70,10,.7)',(shots[13].f||0)*.5)};
  sh(14,(t)=>{setMode('cab');setZ(cruise(t));cab.set(110,5,true);lpSleep(t,1);apIdle(t,{y:-.7});const f=.5-.5*Math.cos((t-.03)/.62*Math.PI*2);cab.setLamp(.1+.3*f);look(cz(.56,F+1.14,-.52).add(shake(t,.004)),cz(.72,F+1.12,-1.5),48);cab.front.visible=false;shots[14].f=f});
  shots[14].o=(t)=>{O.pill('எச்சரிக்கை 2: பஸ்ஸர்!',540,215,60,C.red,t,'#fff');g.save();g.lineWidth=12;for(const s of [-1,1])for(let i=0;i<4;i++){const q=(t*1.6+i/4)%1;g.strokeStyle=`rgba(255,80,50,${1-q})`;g.beginPath();g.arc(s<0?40:1040,820,90+q*260,s<0?-.7:Math.PI-.7,s<0?.7:Math.PI+.7);g.stroke()}g.restore();O.flash('rgba(255,20,5,.85)',.2+.3*(shots[14].f||0))};
  sh(15,(t)=>{setMode('ext');const z=cruise(0)+(VMAX*t-2.2*t*t*sm(t/2));setZ(z);const b=sm((t-1.4)/.5);look(cz(4.6+.25*t,.75,3.4-t*.8).add(shake(t,.004+.012*b)),cz(.5,1.45,-6),54);side.position.copy(cz(5,3.5,0));side.intensity=22;setSparks(t,Z,b*.95)});
  shots[15].o=(t)=>{if(t<1.4)O.title('அப்பவும் முழிக்கலையா?','',t,C.red);else{O.title('ஆட்டோ பிரேக்!','சிஸ்டம் தானாகவே போடும்',t-1.4,C.gr);O.flash('rgba(255,255,255,.9)',1-cl((t-1.4)/.35))}O.speed(110-22*sm((t-1.5)/2.4),t,t>1.4?C.red:C.cy)};
  sh(16,(t)=>{setMode('ext');setZ(cruise(t));tr.xray(true,.42);tr.pipeMat.uniforms.t.value=t;tr.pipeMat.uniforms.front.value=1000;look(cz(12-t*.55,2.7,-2-t*2.6),cz(-.6,1.9,-22-t*2.6),52);side.position.copy(cz(8,6,-20));side.intensity=30});
  shots[16].o=(t)=>{O.title('பிரேக் பைப்','ட்ரெயின் முழுக்க ஓடும் காற்றுக் குழாய்',t,C.cy);O.dial(840,680,140,5,C.cy,'காற்று அழுத்தம்');};
  sh(17,(t)=>{setMode('ext');setZ(cruise(t)-3*t*t);tr.xray(true);const p=cl((t-.8)/2.6);tr.pipeMat.uniforms.t.value=t;tr.pipeMat.uniforms.front.value=t<.6?1000:-13-(t-.6)*22;const c0=-LOCO_L-GAP-3.6;const cl2=sm((t-2.6)/.9);tr.clamp(cl2);look(cz(8.0-t*.12,2.3,c0+3.6-t*.3),cz(.1,1.25,c0-.05),44);side.position.copy(cz(5,3.2,c0+2.5));side.intensity=60;setSparks(t,Z,cl2*.7,[-c0-1.28,-c0+1.28])});
  shots[17].o=(t)=>{const v=5*(1-sm((t-.7)/3));if(t<2.9)O.title('காற்று வெளியேறுது','அழுத்தம் குறையுது',t,C.am);else O.title('பிரேக் பிடிக்குது!','எல்லாப் பெட்டியிலயும்',t-2.9,C.red);O.dial(840,680,140,v,v>2.5?C.cy:C.red,'காற்று அழுத்தம்')};
  sh(18,(t)=>{setMode('ext');const z0=2000,D=330,k=cl(t/5.2),s=D*(1-(1-k)*(1-k));setZ(z0+s);tr.clamp(1-k*.5);marks.forEach((m,i)=>{m.visible=true;m.position.z=z0+D*i/4});trail.visible=true;trail.position.z=z0;trail.scale.z=Math.max(.1,s);R.toneMappingExposure=1.9;look(V(26,44+10*k,z0+s*.55-85),V(-3,0,z0+s*.62+70),50);side.position.set(20,30,Z-30);side.intensity=130;S.fog.far=900;setSparks(t,Z,(1-k)*.8)});
  shots[18].o=(t)=>{O.title('சுமார் 1 கி.மீ.','110 km/h வேகத்துல இருந்து நிற்க (தோராயம்)',t,C.am);marks.forEach((m,i)=>{const p=scr(V(4.5,.4,m.position.z));if(p[1]>560&&p[1]<1330&&p[0]<1000)O.text(['0 m','250 m','500 m','750 m','1000 m'][i],p[0]+75,p[1],44,i===4?C.red:'#fff')});O.speed(110*(1-cl(t/5.2)),t,C.red)};
  sh(19,(t)=>{setMode('ext');const zs=3000;setZ(zs-150+VMAX*.4*t);W.signal.position.z=zs;W.signal.visible=true;W.setSignal('R');look(V(-1.6+t*.15,2.2,zs-17+t*1.5),V(2.5,4.6,zs),44);side.position.set(1,6,zs-6);side.intensity=16},undefined);
  shots[19].o=(t)=>{if(t<2.1)O.title('சிவப்பு சிக்னல்!','பைலட் தூக்கத்துல இருந்தா?',t,C.red);else O.layer(3,'கவச் (KAVACH)','தானியங்கி ரயில் பாதுகாப்பு சிஸ்டம்',t-2.1,C.cy)};
  sh(20,(t)=>{setMode('ext');const zt=4000;const z=zt-80+11.5*t;setZ(z);tag.visible=true;tag.position.z=zt;tagG.scale.setScalar(1.5+Math.sin(t*9)*.4);tow.visible=true;tow.position.z=zt-4;const A=V(12,25,zt-4),B=V(0,4.6,Z-3);rings.forEach((r,i)=>{r.visible=t>2.3;const u=((t*.7+i/9)%1);r.position.copy(A).lerp(B,u);r.lookAt(B);r.scale.setScalar(.5+1.3*Math.sin(u*Math.PI));r.material.opacity=.95*Math.sin(u*Math.PI)});const k=sm((t-1.7)/1.4);look(V(1.1,.95,zt+3.8).lerp(V(-6.6,3.0,zt+19),k),V(.1,.75,zt-5).lerp(V(4.5,10.5,zt-10),k),lerp(46,58,k));side.position.set(-3,4,zt+3);side.intensity=14});
  shots[20].o=(t)=>{O.layer(3,'கவச் (KAVACH)','தானியங்கி ரயில் பாதுகாப்பு சிஸ்டம்',9,C.cy);if(t<2){const p=scr(tag.position);O.arrow(p[0]+190,p[1]-230,p[0]+30,p[1]-30,C.am,(t-.2)/.35);O.pill('RFID டேக்',cl(p[0]+190,200,860),p[1]-280,54,C.am,t-.2)}else if(t>2.8){const p=scr(V(12,24,3996)),q=scr(V(0,4.4,Z-1));O.pill('ரேடியோ டவர்',cl(p[0],220,860),Math.max(p[1]-20,480),48,C.cy,t-2.8);O.pill('தகவல் இன்ஜினுக்கு',cl(q[0],300,780),Math.min(q[1]+170,1290),46,C.gr,t-3.4)}};
  const stopZ=(t)=>{const T0=4.4,k=cl(t/T0);return 3000-9-95*(1-k)*(1-k)};
  sh(21,(t)=>{setMode('ext');const zs=3000;setZ(stopZ(t));W.signal.position.z=zs;W.signal.visible=true;W.setSignal('R');tr.clamp(1);setSparks(t,Z,.8*(1-cl(t/4)));look(V(-11.5,2.7,zs-17+t*.25),V(1.6,3.7,zs-5.5),52);side.position.set(-8,6,zs-8);side.intensity=26});
  shots[21].o=(t)=>{O.layer(3,'கவச் தானா பிரேக் போடும்','Automatic Braking',9,C.cy);O.speed(95*(1-cl(t/4.4)),t,C.red);if(t>4.4){O.pill('சிக்னலுக்கு முன்னாடியே நின்னுடுச்சு!',540,500,50,C.gr,t-4.4)}};
  sh(22,(t)=>{setMode('ext');const zs=3000;setZ(stopZ(9));W.signal.position.z=zs;W.signal.visible=true;W.setSignal('R');look(V(-5.2-t*.3,2.2,zs+3),V(.6,2.9,zs-11),50);side.position.set(-6,5,zs-1);side.intensity=26});
  shots[22].o=(t)=>{O.box(60,215,960,250,34,'rgba(6,12,20,.86)',C.am,5);O.text('கவனிக்க',540,275,48,C.am,{st:0});O.text('கவச் இன்னும் எல்லா',540,345,54,'#fff',{st:0});O.text('வழித்தடத்துலயும் வரல',540,412,54,'#fff',{st:0})};
  const guardSh=(t,o)=>{setMode('guard');const w=p=>gr.g.localToWorld(p.clone());GD.reset();GD.root.position.set(0,.50+.0,-.52);GD.sit(1.5,1.45,.12);const r=o.r,pull=o.pull;GD.torso(.05+.1*pull,-.0,0);GD.head(.04,-.15+.5*pull,0);GD.lids(blink(t,.8));GD.rot('jaw',o.j||0);GD.root.updateMatrixWorld(true);
     const mouth=N(-.20,1.03,-.17),lap=N(-.17,.66,-.18),rh=lap.clone().lerp(mouth,r);GD.arm('R',w(rh),N(-1,-1,-.1),{dir:N(.35,.9,.15).lerp(N(0,-.2,1),1-r),palm:N(.25,.1,-1).lerp(DN,1-r)});GD.fist('R',.95);const hp=N(.55,1.42,-.60);gr.handle.rotation.x=.75*sm(o.pull2||0);const hh=N(.55,1.18+.26*Math.cos(gr.handle.rotation.x),-.6+.26*Math.sin(gr.handle.rotation.x)-.05);GD.arm('L',w(N(.17,.66,-.18).lerp(hh,pull)),N(1,-1,-.2),{dir:N(.1,-.1,1),palm:DN});GD.fist('L',.4+.6*pull);
     GD.root.updateMatrixWorld(true);const hand=GD.bones['finger3-1.R'].getWorldPosition(V()),wr=GD.bones['wrist.R'].getWorldPosition(V());const pr=gr.g.worldToLocal(hand.clone()).add(N(.02,.03,.03));gr.radio.position.copy(pr);gr.radio.rotation.set(-.15,-.3,.62*r);gr.radio.visible=true};
  const gl=(p,q,f)=>look(p.add(V(0,-300,0)),q.add(V(0,-300,0)),f);
  sh(23,(t)=>{if(t<2.3){setMode('ext');setZ(cruise(t));const e=-tr.len;look(cz(3.6-t*.2,2.6,e-8.5-t*.4).add(shake(t,.004)),cz(-.2,2.3,e+4),46);side.position.copy(cz(3,4.5,e-6));side.intensity=26}else{guardSh(t,{r:0,pull:0});gl(V(-.42+.05*t,1.4,1.55),V(.1,.98,-.6),46)}});
  shots[23].o=(t)=>{O.layer(4,'ட்ரெயின் மேனேஜர்','கார்டு (Guard) | கடைசிப் பெட்டி',t,C.gr);if(t<2.3){O.pill('கடைசிப் பெட்டி அடையாளம்: X',540,1290,44,C.am,t-.6)}};
  sh(24,(t)=>{const r=sm((t-.9)/.6)*(1-sm((t-4.4)/.5)),p=sm((t-4.7)/.7);guardSh(t,{r,pull:p,pull2:cl((t-5.6)/.5),j:t>1.7&&t<4?talk(t):0});if(t<4.3)gl(V(-.36,1.42,.72+.0*t),V(-.02,1.17,-.5),44);else gl(V(-.1+.05*(t-4.3),1.62,1.45),V(.28,1.12,-.6),46)});
  shots[24].o=(t)=>{O.layer(4,'ட்ரெயின் மேனேஜர்','கார்டு (Guard) | கடைசிப் பெட்டி',9,C.gr);if(t<4.3){O.bubble('ஹலோ லோக்கோ பைலட்!',560,560,540,760,C.gr,t-1.7);O.pill('பதில் இல்லை...',540,1290,50,C.red,t-3.3,'#fff')}else O.pill('கார்டு பிரேக் போடுறார்!',540,560,56,C.red,t-5.4,'#fff')};
  sh(25,(t)=>{setMode('cab');setZ(cruise(t));cab.set(110,5,false);const c=(t-3)/1.5,pr=t>3.2?Math.max(0,Math.sin((t-3.2)*4.2)):0,k=sm((t-2.6)/.5);cab.vcd.position.y=F+.835-.012*(pr>.7?1:0);cab.setLamp(t>2.6&&pr<.5?.6:0);lpSleep(t,.86,{R:cab.pt.lapR.clone().lerp(cab.pt.vcd.clone().add(N(0,.05-.07*pr,0)),k),rf:.35});apIdle(t,{y:-.6});look(cz(.22,F+1.50,-.30),cz(.68,F+1.02,-1.36),56);cab.front.visible=false});
  shots[25].o=(t)=>{if(t<2.6){O.title('100% பாதுகாப்பா?','',t,C.am);if(t>1.6){O.text('இல்ல!',540,430,110,C.red)}}else{O.pill('அரைத் தூக்கத்துலயும் பட்டன் அழுத்தலாம்',540,250,52,C.red,t-2.7,'#fff');const p=scr(cz(.60,F+.85,-1.0));g.save();const q=(t*1.3)%1;g.strokeStyle=`rgba(255,197,61,${1-q})`;g.lineWidth=9;g.beginPath();g.arc(p[0],p[1],50+q*110,0,7);g.stroke();g.restore()}};
  sh(26,(t)=>{setMode('cab');setZ(cruise(t));cab.set(110,5,false);const k=t<1.6?0:sm((t-1.6)/1.5);lpSleep(t,.12+.66*k);LP.lids(cl(k*1.05+blink(t,0)));apIdle(t,{y:-.5});look(cz(.72,F+1.12,-.80),cz(.73,F+1.15,-1.5),42);shots[26].k=k});
  shots[26].o=(t)=>{O.title('AI கண் கண்காணிப்பு','உருவாக்கத்தில் உள்ள தொழில்நுட்பம்',t,C.cy);const k=shots[26].k||0,col=k>.6?C.red:C.cy;for(const s of ['L','R']){const p=scr(LP.bones['eye.'+s].getWorldPosition(V()).add(V(0,0,.02)));const w=78,hh=52;g.save();g.strokeStyle=col;g.lineWidth=6;g.shadowColor=col;g.shadowBlur=14;for(const [a,b] of [[-1,-1],[1,-1],[1,1],[-1,1]]){g.beginPath();g.moveTo(p[0]+a*w,p[1]+b*(hh-24));g.lineTo(p[0]+a*w,p[1]+b*hh);g.lineTo(p[0]+a*(w-30),p[1]+b*hh);g.stroke()}g.restore()}
    O.box(130,1180,820,150,30,'rgba(6,12,20,.84)',col,4);O.text(k>.6?'தூக்கம் கண்டறியப்பட்டது!':'கண் திறந்திருக்கு',540,1222,46,col,{st:0});O.box(180,1270,720,26,13,'rgba(255,255,255,.18)');O.box(180,1270,Math.max(26,720*(1-k*.93)),26,13,col)};
  sh(27,(t)=>{setMode('cab',1);setZ(cruise(t));cab.set(100,5,false);cab.front.visible=false;lpAwake(t,{y:.03,p:-.02});apIdle(t,{y:.06});LP.rot('risorius03.L',0,0,0);look(cz(.45+t*.05,F+1.24,-.35),cz(.70,F+1.09,-1.6),46)});
  shots[27].o=(t)=>{O.title('போதுமான ஓய்வு','இதுதான் உண்மையான தீர்வு',t,C.gr)};
  sh(28,(t)=>{setMode('ext',1);setZ(cruise(t));look(cz(9.5-t*.35,2.0+t*.35,15-t*.5),cz(-.6,3.1,-12),50);side.intensity=0});
  shots[28].o=(t)=>{if(t<1.75)O.title('மனுஷன் தூங்கலாம்...','',t,'#fff');else{O.title('சிஸ்டம் தூங்காது!','',t-1.75,C.am);if(t>3.6){O.pill('பிடிச்சிருந்தா ஷேர் பண்ணுங்க',540,470,52,C.gr,t-3.6)}}};
  const lerp=(a,b,k)=>a+(b-a)*k;
  shots.forEach((s,i)=>s.a=SJ.shots[i]);
  window.SH=shots.map(s=>s.a);
  let lastI=-1;
  window.render=(t)=>{let i=shots.length-1;while(i>0&&t<shots[i].a)i--;const s=shots[i],lt=t-s.a,wt=WARP[Math.min(WARP.length-1,Math.round(t*25))];
    // reset per-shot state
    if(i!==lastI){tr.xray(false);lastI=i}
    side.intensity=0;sparks.visible=false;tag.visible=tow.visible=trail.visible=false;rings.forEach(r=>r.visible=false);marks.forEach(m=>m.visible=false);W.signal.visible=false;tr.clamp(0);cab.setLamp(0);cab.throttle.rotation.x=cab.brake.rotation.x=cab.alpBrake.rotation.x=0;cab.vcd.position.y=F+.835;cab.front.visible=true;gr.radio.visible=false;
    s.fn(wt);place();W.stones.position.z=Math.floor(cam.position.z/20)*20;W.stones.visible=mode==='ext';W.long.forEach(o=>o.visible=mode==='ext'||cam.getWorldDirection(V()).z>0);R.render(S,cam);
    g.globalAlpha=1;g.globalCompositeOperation='source-over';g.filter='none';g.imageSmoothingEnabled=true;g.imageSmoothingQuality='high';g.drawImage(R.domElement,0,0,1080,1920);
    bg.globalCompositeOperation='source-over';bg.filter='brightness(.75) contrast(2.4) blur(3px)';bg.drawImage(R.domElement,0,0,135,240);bg.filter='none';g.globalCompositeOperation='screen';g.globalAlpha=W.sky.material.uniforms.dawn.value>.5?.16:.4;g.drawImage(bl,0,0,1080,1920);g.globalAlpha=1;g.globalCompositeOperation='source-over';
    const q=g.createRadialGradient(540,900,700,540,960,1250);q.addColorStop(0,'rgba(0,0,0,0)');q.addColorStop(1,'rgba(0,0,0,.55)');g.fillStyle=q;g.fillRect(0,0,1080,1920);const tp=g.createLinearGradient(0,0,0,520);tp.addColorStop(0,'rgba(0,0,0,.5)');tp.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=tp;g.fillRect(0,0,1080,520);
    s.o&&s.o(wt);
    // captions
    const L=TL.findLast(l=>t>=l.t-.05);if(L&&t<L.t+L.d+.35){const c=CAP[L.i];let j=0;while(j<c.length-1&&t>=L.c[j+1]-.04)j++;O.caption(c[j],cl((t-L.c[j]+.05)/.22))}
    if(i>0&&lt<.1){g.fillStyle=`rgba(255,255,255,${.28*(1-lt/.1)})`;g.fillRect(0,0,1080,1920)}
    if(t>END-.5){g.fillStyle=`rgba(0,0,0,${cl((t-END+.5)/.5)})`;g.fillRect(0,0,1080,1920)}
  };
  // ================= thumbnail layers (thumb.cjs): 'bg' = train head-on, 'lp0'/'lp1' = pilot alone on black/white for a difference matte
  const tl=[[0xff3a1c,0],[0x6fb4ff,0],[0xfff0dc,0]].map(([c])=>{const l=new THREE.PointLight(c,0,12,1.6);S.add(l);return l});
  window.thumb=(k,o={})=>{side.intensity=0;tl.forEach(l=>l.intensity=0);S.background=null;
    if(k==='bg'){window.render(1);setMode('ext');setZ(o.z||1000);sparks.visible=false;W.signal.visible=false;look(cz(...(o.p||[2.6,1.0,9.5])),cz(...(o.t||[.5,2.9,0])),o.f||50);side.position.copy(cz(4,4,7));side.intensity=o.si??30;moon.intensity=2.4;place();W.stones.position.z=Math.floor(cam.position.z/20)*20}
    else{window.render(9);setMode('cab');setZ(1000);lpSleep(0,1);LP.head(...(o.h||[.2,.05,.34]));LP.rot('jaw',o.j??.2);LP.lids(1);look(cz(...(o.p||[.60,F+1.02,-.55])),cz(...(o.t||[.72,F+1.16,-1.5])),o.f||42);
      const vis=[];S.traverse(q=>{if(q.isMesh||q.isSprite||q.isPoints||q.isLine||q.isLineSegments){let a=q,inLP=false;while(a){if(a===LP.root)inLP=true;a=a.parent}if(!inLP){vis.push([q,q.visible,q.layers.mask]);q.layers.set(5)}}});
      cab.top.intensity=o.top??2;cab.fill.intensity=.3;moon.intensity=0;const L=o.l||[[1.6,1.3,-.9,9],[-.1,1.7,-2.1,9],[.7,1.5,-.4,2.2]];tl.forEach((l,i)=>{l.position.copy(cz(L[i][0],F+L[i][1],L[i][2]));l.intensity=L[i][3]});S.environmentIntensity=o.env??.35;
      S.background=new THREE.Color(k==='lp1'?0xffffff:0);R.toneMappingExposure=1.25;R.render(S,cam);const u=R.domElement.toDataURL('image/png');vis.forEach(([q,v,m])=>q.layers.mask=m);S.background=null;return u}
    R.render(S,cam);return R.domElement.toDataURL('image/png')};
  window.jpg=(t,q=.93)=>{window.render(t);return out.toDataURL('image/jpeg',q)};
})();
