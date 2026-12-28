import * as THREE from 'three';
import {mergeGeometries as merge} from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import {tex} from './person.js';
export const V=(x,y,z)=>new THREE.Vector3(x,y,z);
export const canvasTex=(w,h,fn,srgb=true)=>{const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');fn(g,w,h);const t=new THREE.CanvasTexture(c);if(srgb)t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;t.redraw=f=>{f(g,w,h);t.needsUpdate=true};return t};
let seed=7;const R=()=>{seed=(seed*16807)%2147483647;return (seed-1)/2147483646};
const std=o=>new THREE.MeshStandardMaterial(o);
const box=(w,h,d,x=0,y=0,z=0)=>new THREE.BoxGeometry(w,h,d).translate(x,y,z);
const cyl=(r,l,ax='x',x=0,y=0,z=0,s=20)=>{const g=new THREE.CylinderGeometry(r,r,l,s);if(ax==='x')g.rotateZ(Math.PI/2);if(ax==='z')g.rotateX(Math.PI/2);return g.translate(x,y,z)};
const rod=(a,b,r=.03,s=6)=>{const d=b.clone().sub(a),g=new THREE.CylinderGeometry(r,r,d.length(),s);g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0,1,0),d.clone().normalize()));const m=a.clone().add(b).multiplyScalar(.5);return g.translate(m.x,m.y,m.z)};
export const PER=220;
async function pbr(n,rx,ry,o={}){const g=async(k,s)=>{try{const t=await tex(`/tex/${n}_${k}.jpg`,s);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(rx,ry);return t}catch(e){return null}};
  const [map,nm,arm]=await Promise.all([g('diff',true),g('nor_gl',false),g('arm',false)]);return std({map,normalMap:nm,roughnessMap:arm,roughness:1,metalness:0,...o})}
export async function buildWorld(scene){
  const W={};
  // ---------- sky
  const sky=new THREE.Mesh(new THREE.SphereGeometry(900,48,32),new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,fog:false,uniforms:{dawn:{value:0},sun:{value:V(-.40,.075,-1).normalize()},moon:{value:V(-.38,.42,.82).normalize()}},
    vertexShader:'varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:`varying vec3 d;uniform float dawn;uniform vec3 sun,moon;
    float h(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5);}
    float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(vec3(i,1.)),h(vec3(i+vec2(1,0),1.)),f.x),mix(h(vec3(i+vec2(0,1),1.)),h(vec3(i+vec2(1,1),1.)),f.x),f.y);}
    float fbm(vec2 p){float a=0.,b=.5;for(int i=0;i<5;i++){a+=b*n(p);p=p*2.03+7.1;b*=.5;}return a;}
    void main(){vec3 v=normalize(d);float y=max(v.y,0.);
     vec3 ng=mix(vec3(.050,.085,.150),vec3(.006,.012,.034),pow(y,.45));
     vec3 dg=mix(vec3(1.0,.52,.24),vec3(.20,.34,.60),pow(y,.38));
     float s=max(dot(v,sun),0.);dg+=vec3(1.,.55,.2)*pow(s,10.)*.6+vec3(1.,.85,.6)*pow(s,900.)*14.;
     vec3 c=mix(ng,dg,dawn);
     vec3 q=floor(v*260.);float st=step(.9985,h(q))*smoothstep(.05,.4,y);c+=st*vec3(.8,.9,1.)*.7*(1.-dawn)*h(q+3.);
     float m=dot(v,moon);c+=(1.-dawn)*(vec3(.95,.95,.85)*smoothstep(.99955,.99968,m)*1.6+vec3(.16,.2,.28)*pow(max(m,0.),90.));
     vec2 cp=v.xz/(v.y+.18)*1.6;float cl=smoothstep(.45,.85,fbm(cp))*smoothstep(.0,.18,y);
     vec3 cc=mix(vec3(.035,.05,.085)+vec3(.12,.14,.18)*pow(max(m,0.),14.),mix(vec3(.75,.42,.35),vec3(1.,.72,.5),pow(s,3.)),dawn);c=mix(c,cc,cl*.75);
     gl_FragColor=vec4(c,1.);
     #include <tonemapping_fragment>
     #include <colorspace_fragment>
    }`}));sky.renderOrder=-10;sky.frustumCulled=false;scene.add(sky);W.sky=sky;
  const env=new THREE.Group();scene.add(env);W.env=env;
  const N=4, Z0=-PER, L=PER*(N+1);             // tiles cover z in [-220, 880]
  // ---------- ground
  const grass=await pbr('withered_grass',160,L/5,{color:0x8a9a70});
  const g=new THREE.PlaneGeometry(700,L,70,110);g.rotateX(-Math.PI/2);{const p=g.attributes.position;for(let i=0;i<p.count;i++){const x=Math.abs(p.getX(i)+2.6);p.setY(i,x>16?Math.min((x-16)*.012,3)+Math.sin(p.getX(i)*.05)*Math.min((x-16)*.02,1.2):0)}g.computeVertexNormals()}
  const gm=new THREE.Mesh(g,grass);gm.position.set(0,-1.15,Z0+L/2);gm.receiveShadow=true;env.add(gm);
  // embankment + ballast (extruded cross-section)
  const prof=(pts)=>{const s=new THREE.Shape();pts.forEach((p,i)=>i?s.lineTo(...p):s.moveTo(...p));const e=new THREE.ExtrudeGeometry(s,{depth:L,bevelEnabled:false,steps:1});e.translate(0,0,Z0);const u=e.attributes.uv,p=e.attributes.position;for(let i=0;i<u.count;i++)u.setXY(i,(p.getX(i)+p.getY(i)*.7)/2.2,p.getZ(i)/2.2);return e};
  const soil=new THREE.Mesh(prof([[-14,-1.3],[-10.5,-.42],[5.2,-.42],[8.6,-1.3]]),await pbr('dry_ground_rocks',1.1,1.1,{normalScale:new THREE.Vector2(.5,.5),color:0x9a8f7c}));soil.receiveShadow=true;env.add(soil);
  const bal=new THREE.Mesh(prof([[-8.6,-.5],[-7.4,-.06],[2.1,-.06],[3.3,-.5]]),await pbr('gravel_stones',1.7,1.7,{color:0xb0aaa2}));bal.receiveShadow=true;env.add(bal);
  W.tracks=[0,-5.3];
  const railG=merge(W.tracks.flatMap(x=>[-1,1].flatMap(s=>{const X=x+s*.873;return [box(.07,.045,L,X,.232,Z0+L/2),box(.02,.13,L,X,.15,Z0+L/2),box(.15,.03,L,X,.07,Z0+L/2)]})));
  const rail=new THREE.Mesh(railG,std({color:0x9b948c,metalness:.95,roughness:.28}));rail.receiveShadow=true;env.add(rail);
  const slN=Math.floor(420/.62),sl=new THREE.InstancedMesh(merge([box(2.75,.2,.26,0,-.03,0),box(.32,.05,.2,.873,.08,0),box(.32,.05,.2,-.873,.08,0)]),await pbr('concrete_floor_worn_001',.6,.2,{color:0xa7a39a}),slN*2);
  const o=new THREE.Object3D();let k=0;for(const x of W.tracks)for(let i=0;i<slN;i++){o.position.set(x,0,i*.62-120);o.updateMatrix();sl.setMatrixAt(k++,o.matrix)}sl.receiveShadow=true;sl.frustumCulled=false;scene.add(sl);W.sleepers=sl;
  // ---------- masts + catenary (55 m spans)
  const mast=(x,dir)=>{const m=[box(.05,8.4,.3,x-.12,3.4,0),box(.05,8.4,.3,x+.12,3.4,0),box(.24,8.4,.03,x,3.4,0),box(.7,.7,.7,x,-.5,0)];const t=x+dir*3.1;m.push(rod(V(x,7.1,0),V(t,6.9,0),.03),rod(V(x,5.7,0),V(t,6.9,0),.03),rod(V(x+dir*.8,5.95,0),V(t-dir*.1,5.75,0),.025),rod(V(t-dir*.1,5.75,0),V(t,5.52,0),.02));return m};
  const mg=merge([...mast(3.2,-1),...mast(-8.5,1)]),steel=std({color:0x868b90,metalness:.7,roughness:.45});
  const mi=new THREE.InstancedMesh(mg,steel,(N+1)*4);for(let i=0;i<(N+1)*4;i++){o.position.set(0,0,Z0+i*55+10);o.updateMatrix();mi.setMatrixAt(i,o.matrix)}mi.castShadow=true;mi.frustumCulled=false;env.add(mi);
  const wires=[];for(const x of [.1,-5.4])for(let i=0;i<(N+1)*4;i++){const z=Z0+i*55+10;let p=V(x,6.9,z);for(let j=1;j<=8;j++){const u=j/8,q=V(x,6.9-1.0*4*u*(1-u),z+55*u);wires.push(rod(p,q,.014,3));if(j<8)wires.push(rod(q,V(x,5.5,q.z),.006,3));p=q}}
  wires.push(box(.022,.022,L,.1,5.5,Z0+L/2),box(.022,.022,L,-5.4,5.5,Z0+L/2));
  W.long=[rail];{const wm=new THREE.Mesh(merge(wires.map(w=>w.index?w.toNonIndexed():w)),std({color:0x4a3a30,metalness:.8,roughness:.5}));env.add(wm);W.long.push(wm)}
  // ---------- vegetation
  const palm=()=>{const t=[],c=new THREE.CatmullRomCurve3([V(0,-1.6,0),V(.15,2,0),V(.5,5,.1),V(1.1,8,.2)]);const tr=new THREE.TubeGeometry(c,14,.17,7).toNonIndexed();
    const pos=[];const top=V(1.1,8,.2);for(let f=0;f<17;f++){const a=f/17*6.283*2.4,up=.75-f*.075,Ln=2.9+R()*.6;let prev=null;const d=V(Math.cos(a),0,Math.sin(a)),sd=V(-d.z,0,d.x);
      for(let j=0;j<=26;j++){const u=j/26,p=top.clone().addScaledVector(d,Ln*u*(1-.25*u)).add(V(0,Ln*(up*u-1.15*u*u),0));if(prev&&j>2){const w=.75*Math.sin(Math.PI*Math.min(u*.9+.12,1));for(const s of [1,-1]){const e=p.clone().addScaledVector(sd,s*w).addScaledVector(d,.28).add(V(0,-.22-.25*R(),0)),q=prev.clone().lerp(p,.62);for(const v of [prev,q,e])pos.push(v.x,v.y,v.z)}}prev=p}}
    const l=new THREE.BufferGeometry();l.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));l.computeVertexNormals();return [tr,l]};
  const tree=()=>{const tr=merge([rod(V(0,-1.6,0),V(.1,2.4,0),.2,8),rod(V(.1,2.2,0),V(1.3,4.4,.4),.1,6),rod(V(.1,2.2,0),V(-1.2,4.3,-.3),.1,6)]).toNonIndexed();const pos=[],nor=[];const bl=[[0,5,0,2],[1.6,4.4,.6,1.5],[-1.5,4.3,-.4,1.6],[.3,4.2,1.5,1.3],[-.2,4.3,-1.5,1.4],[.5,6,.2,1.3]];
    for(const [bx,by,bz,br] of bl)for(let i=0;i<230;i++){const n=V(R()-.5,R()-.5,R()-.5).normalize(),r=br*(.72+.32*R()),c=V(bx,by,bz).addScaledVector(n,r),s=.16+.14*R(),a=V(R()-.5,R()-.5,R()-.5).normalize(),b=V().crossVectors(a,n).normalize().multiplyScalar(s),d=V().crossVectors(b,a).normalize().multiplyScalar(s*1.6);
      for(const v of [c.clone().sub(b),c.clone().add(d),c.clone().add(b),c.clone().sub(b),c.clone().add(b),c.clone().sub(d)]){pos.push(v.x,v.y,v.z);nor.push(n.x,n.y*.8+.3,n.z)}}
    const l=new THREE.BufferGeometry();l.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));l.setAttribute('normal',new THREE.Float32BufferAttribute(nor,3));return [tr,l]};
  const bark=std({color:0x5b4c3d,roughness:1}),leaf=std({color:0x3c5a24,roughness:.75,side:THREE.DoubleSide}),pleaf=std({color:0x55702c,roughness:.6,side:THREE.DoubleSide});
  const plant=([t,l],lm,n,mn,mx,s0,s1)=>{const a=new THREE.InstancedMesh(t,bark,n*(N+1)),b=new THREE.InstancedMesh(l,lm,n*(N+1));let c=0;const sp=[];for(let i=0;i<n;i++){const s=i%2?1:-1;sp.push([s>0?10+mn+(mx-mn)*R()**1.6:-14-mn-(mx-mn)*R()**1.6,R()*PER,R()*6.28,s0+(s1-s0)*R()])}
    for(let j=0;j<=N;j++)for(const [x,z,r,s] of sp){o.position.set(x,0,Z0+j*PER+z);o.rotation.set(0,r,0);o.scale.setScalar(s);o.updateMatrix();a.setMatrixAt(c,o.matrix);b.setMatrixAt(c++,o.matrix)}o.rotation.set(0,0,0);o.scale.setScalar(1);for(const m of [a,b]){m.castShadow=true;m.frustumCulled=false;env.add(m)}};
  plant(palm(),pleaf,16,1,60,.8,1.25);plant(tree(),leaf,18,2,90,.8,1.7);
  // low scrub beside the line
  {const pos=[];for(let i=0;i<60;i++){const a=R()*6.28,r=R()*.35,h=.25+R()*.45,x=Math.cos(a)*r,z=Math.sin(a)*r,b=R()*6.28,w=.02;pos.push(x-Math.cos(b)*w,0,z-Math.sin(b)*w,x+Math.cos(b)*w,0,z+Math.sin(b)*w,x+Math.cos(a)*h*.6,h,z+Math.sin(a)*h*.6)}const gg=new THREE.BufferGeometry();gg.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));gg.computeVertexNormals();
   const n=700,m=new THREE.InstancedMesh(gg,std({color:0x7d8347,roughness:1,side:THREE.DoubleSide}),n*(N+1));let c=0;for(let i=0;i<n;i++){const s=R()<.6,x=s?5.4+R()**2*16:-10.8-R()**2*16,z=R()*PER,sc=.6+R()*1.3;for(let j=0;j<=N;j++){o.position.set(x,Math.abs(x+2.6)>11?-1.15:-.5-(Math.abs(x+2.6)-7.9)*.2,Z0+j*PER+z);o.scale.setScalar(sc);o.rotation.y=i;o.updateMatrix();m.setMatrixAt(c++,o.matrix)}}o.scale.setScalar(1);o.rotation.set(0,0,0);m.frustumCulled=false;env.add(m)}
  // hills
  const hill=(z,h,col,sd)=>{const s=[];const seg=160;const pos=[];const f=x=>h*(.35+.35*Math.sin(x*.9+sd)+.2*Math.sin(x*2.3+sd*2)+.1*Math.sin(x*6.1+sd));for(let i=0;i<seg;i++){const a=i/seg*6.283,b=(i+1)/seg*6.283,p=(t,y)=>[Math.cos(t)*z,y,Math.sin(t)*z];const A=p(a,-5),B=p(b,-5),C=p(b,Math.max(f(b*3),2)),D=p(a,Math.max(f(a*3),2));pos.push(...A,...C,...B,...A,...D,...C)}const gg=new THREE.BufferGeometry();gg.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));return new THREE.Mesh(gg,new THREE.MeshBasicMaterial({color:col,side:2,fog:false}))};
  W.hills=[hill(820,75,0x0a1220,1),hill(700,42,0x070d17,4)];W.hills.forEach(h=>scene.add(h));
  // ---------- signal
  const sig=new THREE.Group();sig.add(new THREE.Mesh(merge([cyl(.09,6,'y',0,2,0),box(.55,1.75,.12,0,5.4,0),box(1.0,.05,.7,0,4.4,-.2),...[0,1,2].map(i=>cyl(.15,.28,'z',0,5.95-i*.52,-.18))]),std({color:0x24272a,roughness:.6})));sig.children[0].castShadow=true;
  W.lamps=[['Y',0xffb000],['G',0x18ff70],['R',0xff1a10]].map(([n,c],i)=>{const m=new THREE.Mesh(new THREE.CircleGeometry(.125,24).rotateY(Math.PI).translate(0,5.95-i*.52,-.325),new THREE.MeshBasicMaterial({color:c}));sig.add(m);const gl=new THREE.Sprite(new THREE.SpriteMaterial({map:glow,color:c,blending:THREE.AdditiveBlending,depthWrite:false,transparent:true}));gl.position.set(0,5.95-i*.52,-.45);gl.scale.setScalar(2.4);sig.add(gl);m.gl=gl;m.on=new THREE.Color(c);return m});
  W.setSignal=c=>{W.lamps.forEach((m,i)=>{const on='YGR'[i]===c;m.material.color.copy(on?m.on:new THREE.Color(0x111111));m.gl.visible=on})};
  sig.position.x=3.15;scene.add(sig);W.signal=sig;
  // loose ballast stones around the camera (20 m pattern x 4)
  {const sg=new THREE.IcosahedronGeometry(1,0),n=6500,cp=4,m=new THREE.InstancedMesh(sg,std({color:0xffffff,roughness:.95,flatShading:true}),n*cp);let c=0;const col=new THREE.Color();for(let i=0;i<n;i++){const x=-8.3+R()*11.3,z=R()*20,s=.022+R()*.034,e=x<-7.4?-.06-(-7.4-x)*.366:x>2.1?-.06-(x-2.1)*.366:-.06;o.rotation.set(R()*6,R()*6,R()*6);col.setHSL(.07+.04*R(),.08,.22+.3*R());for(let j=0;j<cp;j++){o.position.set(x,e+s*.35,z+(j-2)*20);o.scale.set(s*1.3,s*.8,s);o.updateMatrix();m.setMatrixAt(c,o.matrix);m.setColorAt(c++,col)}}o.rotation.set(0,0,0);o.scale.setScalar(1);m.receiveShadow=true;m.frustumCulled=false;scene.add(m);W.stones=m}
  // relocate periodic things around train z
  W.follow=z=>{env.position.z=Math.floor(z/PER)*PER;sl.position.z=Math.floor((z-60)/.62)*.62;sky.position.z=z;W.hills.forEach(h=>h.position.z=z)};
  return W;
}
export const glow=canvasTex(128,128,(g)=>{const r=g.createRadialGradient(64,64,0,64,64,64);r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.12,'rgba(255,255,255,.55)');r.addColorStop(.4,'rgba(255,255,255,.12)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,128,128)});
export const glowSprite=(c,s)=>{const m=new THREE.Sprite(new THREE.SpriteMaterial({map:glow,color:c,blending:THREE.AdditiveBlending,depthWrite:false,transparent:true}));m.scale.setScalar(s);return m};

// ================= TRAIN: front nose at z=0, body towards -z =================
export const LOCO_L=19.6, COACH_L=23.4, GAP=.7;
export function buildTrain(nCoach=9){
  const T=new THREE.Group(), out={g:T,wheels:[],discs:[],pads:[]};
  const dark=std({color:0x1b1c1e,roughness:.7,metalness:.4}),steel=std({color:0x8a8782,metalness:.9,roughness:.35});
  const wheelG=merge([cyl(.545,.13,'x',.80,0,0,36),cyl(.545,.13,'x',-.80,0,0,36),cyl(.6,.03,'x',.72,0,0,36),cyl(.6,.03,'x',-.72,0,0,36),cyl(.09,1.7,'x')]);
  const holeG=merge([0,1,2,3,4].flatMap(i=>[1,-1].map(s=>cyl(.07,.14,'x',s*.805,Math.cos(i*1.257)*.33,Math.sin(i*1.257)*.33,10))));
  out.discMat=std({color:0x77736e,metalness:.85,roughness:.35,emissive:0xff3300,emissiveIntensity:0});
  const discG=merge([cyl(.32,.1,'x',.36,0,0,32),cyl(.32,.1,'x',-.36,0,0,32)]);
  out.bogMat=dark.clone();out.whMat=steel.clone();
  const bogie=(z,ax,parent,isCoach)=>{const b=new THREE.Group();b.position.z=z;parent.add(b);
    const w=ax.length*1.35,fr=[...[1,-1].flatMap(s=>[box(.16,.26,w+.6,s*1.08,.78,0),box(.2,.34,.7,s*1.08,.62,0),...ax.map(a=>box(.24,.36,.34,s*1.1,.55,a)),...ax.flatMap(a=>[cyl(.1,.36,'y',s*1.1,.92,a+.32,10),cyl(.1,.36,'y',s*1.1,.92,a-.32,10)])]),box(2.1,.22,.5,0,.82,0)];
    const f=new THREE.Mesh(merge(fr),isCoach?out.bogMat:dark);f.castShadow=true;b.add(f);
    for(const a of ax){const h=new THREE.Group();h.position.set(0,.545+.255,a);h.position.y=.8-.01;const wh=new THREE.Mesh(wheelG,isCoach?out.whMat:steel);wh.castShadow=true;h.add(wh,new THREE.Mesh(holeG,dark));if(isCoach){h.add(new THREE.Mesh(discG,out.discMat))}h.scale.setScalar(1);b.add(h);out.wheels.push(h);
      if(isCoach)for(const s of [1,-1])for(const q of [1,-1]){const p=new THREE.Mesh(box(.035,.26,.2),out.padMat||(out.padMat=std({color:0xd8a030,roughness:.6,emissive:0xff6a00,emissiveIntensity:0})));p.base=s*.36+q*.12;p.side=q;p.position.set(p.base,.8,a+.2);b.add(p);out.pads.push(p)}}
    return b};
  // --- locomotive body: side profile (z,y) extruded over width
  const LL=LOCO_L,sh=new THREE.Shape(),pf=[[0,1.05],[0,2.42],[-.5,3.72],[-.95,4.02],[-LL+.95,4.02],[-LL+.5,3.72],[-LL,2.42],[-LL,1.05]];pf.forEach((p,i)=>i?sh.lineTo(...p):sh.moveTo(...p));
  const lg=new THREE.ExtrudeGeometry(sh,{depth:2.8,bevelEnabled:true,bevelSize:.12,bevelThickness:.14,bevelSegments:4});lg.translate(0,0,-1.4);lg.rotateY(-Math.PI/2); // shape x->z
  {const p=lg.attributes.position,u=lg.attributes.uv,nn=lg.attributes.normal;for(let i=0;i<p.count;i++){const a=(p.getZ(i)+LL+.2)/(LL+.4);u.setXY(i,nn.getX(i)>.5?1-a:Math.abs(nn.getX(i))>.5?a:.02,(p.getY(i)-.9)/3.3)}}
  const paint=canvasTex(2048,512,(g,w,h)=>{const Y=y=>h-(y-.9)/3.3*h;g.fillStyle='#ece7db';g.fillRect(0,0,w,h);g.fillStyle='#8d1717';g.fillRect(0,Y(2.42),w,Y(1.62)-Y(2.42));g.fillStyle='#d9a11c';g.fillRect(0,Y(2.5),w,Y(2.42)-Y(2.5));g.fillRect(0,Y(1.62),w,8);g.fillStyle='#3a3d41';g.fillRect(0,Y(1.3),w,h);g.fillStyle='#77797a';g.fillRect(0,0,w,Y(3.92));
    for(let i=0;i<9;i++){const x=430+i*132;g.fillStyle='rgba(30,30,32,.9)';g.fillRect(x,Y(3.55),104,Y(2.75)-Y(3.55));for(let j=0;j<15;j++){g.fillStyle=j%2?'#5d6062':'#26282a';g.fillRect(x+4,Y(3.55)+4+j*8,96,5)}}
    for(let i=0;i<14;i++){g.strokeStyle='rgba(0,0,0,.28)';g.lineWidth=2;g.strokeRect(i*150+20,Y(3.9),150,Y(1.3)-Y(3.9))}
    for(const x of [w-300,260]){g.fillStyle='#d9d4c6';g.fillRect(x,Y(3.45),44,Y(1.2)-Y(3.45));g.strokeStyle='#444';g.strokeRect(x,Y(3.45),44,Y(1.2)-Y(3.45));g.fillStyle='#10161c';g.fillRect(x+7,Y(3.35),30,58);g.fillRect(x+70,Y(3.4),70,66)}
    g.fillStyle='#fff';g.font='bold 54px "Mukta Malar",sans-serif';g.textAlign='center';g.fillText('30245',w/2,Y(1.88));
    for(let i=0;i<900;i++){const y=h-R()**2*h*.6;g.fillStyle=`rgba(60,48,36,${R()*.10})`;g.fillRect(R()*w,y,2+R()*30,1+R()*18)}});
  const LB=new THREE.Group();T.add(LB);out.locoBody=LB;
  const body=new THREE.Mesh(lg,new THREE.MeshPhysicalMaterial({map:paint,roughness:.42,metalness:.05,clearcoat:.5,clearcoatRoughness:.3}));body.castShadow=body.receiveShadow=true;LB.add(body);
  // sloped front details
  const glass=new THREE.MeshPhysicalMaterial({color:0x0a1014,roughness:.05,metalness:.2,clearcoat:1,emissive:0x5a3f1c,emissiveIntensity:.25});out.wind=glass;
  const slope=Math.atan2(.5,1.3),F=new THREE.Group();F.position.set(0,2.42,.125);F.rotation.x=-slope;LB.add(F);
  for(const s of [1,-1]){const f=new THREE.Mesh(new THREE.PlaneGeometry(1.22,.8).translate(s*.69,.78,.02),glass);F.add(f);const fr=new THREE.Mesh(merge([box(1.32,.05,.05,s*.69,1.2,.02),box(1.32,.05,.05,s*.69,.36,.02),box(.05,.88,.05,s*1.33,.78,.02),box(.05,.88,.05,s*.05,.78,.02),rod(V(s*.35,.34,.06),V(s*.8,1.02,.06),.012)]),dark);F.add(fr)}
  const lampM=new THREE.MeshBasicMaterial({color:0xfff3d6});out.lampM=lampM;
  LB.add(new THREE.Mesh(merge([box(.72,.34,.3,0,3.98,-.32),box(3.0,.5,.25,0,.78,0),box(2.5,.4,.12,0,.42,.12),cyl(.12,.5,'z',.98,1.12,.36),cyl(.12,.5,'z',-.98,1.12,.36),cyl(.24,.07,'z',.98,1.12,.62,28),cyl(.24,.07,'z',-.98,1.12,.62,28),box(.18,.3,.5,0,1.1,.3),box(.5,.06,.06,1,1.45,.2),box(.5,.06,.06,-1,1.45,.2)]),dark));
  LB.add(new THREE.Mesh(merge([cyl(.115,.05,'z',.16,3.98,-.16,24),cyl(.115,.05,'z',-.16,3.98,-.16,24)]),lampM));
  for(const s of [1,-1]){LB.add(new THREE.Mesh(cyl(.07,.05,'z',s*1.15,2.05,.14,20),new THREE.MeshBasicMaterial({color:0xfff0cc})));}
  out.lampGlow=glowSprite(0xffe9c0,5.5);out.lampGlow.position.set(0,3.98,.15);LB.add(out.lampGlow);
  // roof gear + pantographs
  LB.add(new THREE.Mesh(merge([box(1.7,.25,3,0,4.2,-6),box(1.5,.3,2.4,0,4.22,-10.5),box(1.7,.22,3,0,4.2,-14.5),...[-3,-4,-8.4].map(z=>cyl(.07,.4,'y',.5,4.3,z,8))]),std({color:0x6f7274,roughness:.7})));
  LB.add(new THREE.Mesh(merge([rod(V(-.5,4.2,-16.4),V(-.4,4.95,-17.6),.03),rod(V(.5,4.2,-16.4),V(.4,4.95,-17.6),.03),rod(V(-.4,4.95,-17.6),V(-.55,5.72,-16.7),.022),rod(V(.4,4.95,-17.6),V(.55,5.72,-16.7),.022),box(1.8,.04,.1,0,5.73,-16.7),box(1.8,.04,.1,0,5.73,-16.35),box(1.2,.06,.9,0,4.18,-16.4)]),std({color:0x9c3b2a,roughness:.5,metalness:.4})));
  LB.add(new THREE.Mesh(box(2.7,.7,5.5,0,.85,-LL/2),dark));
  bogie(-4,[-1.85,0,1.85],T);bogie(-LL+4,[-1.85,0,1.85],T);
  // --- coaches
  const cs=new THREE.Shape();cs.moveTo(-1.55,1.12);cs.lineTo(1.55,1.12);cs.lineTo(1.62,1.5);cs.lineTo(1.62,3.05);cs.quadraticCurveTo(1.58,3.75,1.1,3.92);cs.quadraticCurveTo(0,4.16,-1.1,3.92);cs.quadraticCurveTo(-1.58,3.75,-1.62,3.05);cs.lineTo(-1.62,1.5);
  const cg=new THREE.ExtrudeGeometry(cs,{depth:COACH_L,bevelEnabled:false,curveSegments:8});{const p=cg.attributes.position,u=cg.attributes.uv;for(let i=0;i<p.count;i++)u.setXY(i,p.getX(i)>.6?1-p.getZ(i)/COACH_L:p.getZ(i)/COACH_L,(p.getY(i)-1.1)/3)}
  const cw=2048,ch=280,cy=y=>ch-(y-1.1)/3*ch;const win=(g,f)=>{for(let i=0;i<10;i++)f(300+i*145,cy(3.02),108,cy(2.22)-cy(3.02),i)};
  const cp=canvasTex(cw,ch,(g,w,h)=>{g.fillStyle='#9a1c1c';g.fillRect(0,0,w,h);g.fillStyle='#c9c5bd';g.fillRect(0,cy(3.12),w,cy(2.12)-cy(3.12));g.fillStyle='#6d6f70';g.fillRect(0,0,w,cy(3.6));g.fillStyle='#4a1010';g.fillRect(0,cy(1.35),w,h);
    win(g,(x,y,a,b)=>{g.fillStyle='#2a2d30';g.fillRect(x-5,y-5,a+10,b+10);g.fillStyle='#0c1116';g.fillRect(x,y,a,b)});
    for(const x of [70,w-160]){g.fillStyle='#851717';g.fillRect(x,cy(3.4),90,cy(1.15)-cy(3.4));g.strokeStyle='#2a0808';g.lineWidth=3;g.strokeRect(x,cy(3.4),90,cy(1.15)-cy(3.4));g.fillStyle='#10151a';g.fillRect(x+22,cy(3.1),46,60)}
    g.fillStyle='rgba(255,255,255,.85)';g.font='bold 30px "Mukta Malar",sans-serif';g.fillText('SLEEPER',900,cy(1.62));
    for(let i=0;i<700;i++){g.fillStyle=`rgba(50,40,30,${R()*.1})`;g.fillRect(R()*w,h-R()**2*h*.7,2+R()*26,1+R()*14)}});
  const ce=canvasTex(cw,ch,(g,w,h)=>{g.fillStyle='#000';g.fillRect(0,0,w,h);win(g,(x,y,a,b,i)=>{const d=[1,.55,1,.25,.9,.3,1,.7,.2,.85][i];const q=g.createLinearGradient(0,y,0,y+b);q.addColorStop(0,`rgba(255,214,150,${d})`);q.addColorStop(1,`rgba(190,130,70,${d*.8})`);g.fillStyle=q;g.fillRect(x+3,y+3,a-6,b-6);g.fillStyle='rgba(20,12,8,.85)';for(let j=0;j<2;j++)if((i*7+j*3)%4){const X=x+24+j*52;g.beginPath();g.arc(X,y+b-34,11,0,7);g.fill();g.beginPath();g.ellipse(X,y+b-2,20,24,0,0,7);g.fill()}
      g.fillStyle='rgba(15,15,15,.8)';for(let j=1;j<4;j++)g.fillRect(x,y+j*b/4,a,2)});for(const x of [92,w-138]){g.fillStyle='rgba(255,220,160,.7)';g.fillRect(x,cy(3.1),46,60)}});
  out.coachMat=new THREE.MeshPhysicalMaterial({map:cp,emissiveMap:ce,emissive:0xffffff,emissiveIntensity:1.1,roughness:.4,metalness:.1,clearcoat:.4,clearcoatRoughness:.35});
  const under=merge([box(2.6,.45,4,0,.95,COACH_L/2),box(2.2,.35,2,.1,.95,COACH_L/2+4),box(2.9,.12,COACH_L-.2,0,1.08,COACH_L/2),box(1.1,2.2,.35,0,2.35,-.17),cyl(.08,.6,'z',.98,1.12,-.1),cyl(.08,.6,'z',-.98,1.12,-.1)]);
  out.underMat=dark.clone();out.coaches=[];
  for(let i=0;i<nCoach;i++){const c=new THREE.Group();c.position.z=-LL-GAP-COACH_L-i*(COACH_L+GAP);const m=new THREE.Mesh(cg,out.coachMat);m.castShadow=m.receiveShadow=true;c.add(m,new THREE.Mesh(under,out.underMat));m.castShadow=true;bogie(3.6,[-1.28,1.28],c,true);bogie(COACH_L-3.6,[-1.28,1.28],c,true);T.add(c);out.coaches.push({g:c,body:m})}
  // tail: X board + red lamp
  const last=out.coaches.at(-1).g;const xt=canvasTex(256,256,(g)=>{g.fillStyle='#d8b400';g.fillRect(0,0,256,256);g.strokeStyle='#111';g.lineWidth=40;g.beginPath();g.moveTo(35,35);g.lineTo(221,221);g.moveTo(221,35);g.lineTo(35,221);g.stroke()});
  const xb=new THREE.Mesh(new THREE.PlaneGeometry(.75,.75),std({map:xt,roughness:.5,emissive:0xffffff,emissiveMap:xt,emissiveIntensity:.22}));xb.rotation.y=Math.PI;xb.position.set(1.0,2.5,-.36);last.add(xb);
  out.tail=new THREE.Mesh(new THREE.SphereGeometry(.09,16,12),new THREE.MeshBasicMaterial({color:0xff2010}));out.tail.position.set(-1.0,1.75,-.05);const tg=glowSprite(0xff2010,1.8);tg.position.set(-1.0,1.75,-.25);out.tailGlow=tg;last.add(out.tail,tg);
  // --- brake pipe (only visible in x-ray shots)
  out.len=LL+nCoach*(COACH_L+GAP);
  out.pipeMat=new THREE.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,blending:THREE.AdditiveBlending,uniforms:{t:{value:0},p:{value:1},front:{value:0}},vertexShader:'varying float z;varying vec3 n;void main(){z=position.z;n=normalMatrix*normal;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:'varying float z;varying vec3 n;uniform float t,p,front;void main(){float gone=smoothstep(front-3.,front,z);vec3 a=vec3(.1,.75,1.),b=vec3(1.,.13,.05);float f=.55+.45*sin(z*5.-t*14.);vec3 c=mix(a*(.55+.5*f),b*(.45+.35*sin(z*3.+t*20.)),gone);gl_FragColor=vec4(c*(.5+.5*abs(n.z)+.3),.9);}'});
  const pipe=new THREE.Mesh(merge([new THREE.CylinderGeometry(.06,.06,out.len,14,1).rotateX(Math.PI/2).translate(.45,1.22,-out.len/2)]),out.pipeMat);pipe.renderOrder=20;pipe.visible=false;T.add(pipe);out.pipe=pipe;
  // --- headlight
  const sp=new THREE.SpotLight(0xffe6bd,1200,260,.2,.7,1.55);sp.position.set(0,3.98,.4);sp.target.position.set(0,.2,46);T.add(sp,sp.target);out.spot=sp;
  const sp2=new THREE.SpotLight(0xffe6bd,240,60,.75,.9,1.4);sp2.position.set(0,3.9,.4);sp2.target.position.set(0,0,9);T.add(sp2,sp2.target);out.spot2=sp2;
  const beam=new THREE.Mesh(new THREE.CylinderGeometry(.16,6.5,70,40,1,true).translate(0,-35,0).rotateX(-Math.PI/2-.04),new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,blending:THREE.AdditiveBlending,uniforms:{k:{value:1}},vertexShader:'varying vec3 n,v;varying float d;void main(){vec4 q=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);v=normalize(-q.xyz);d=length(position)/70.;gl_Position=projectionMatrix*q;}',fragmentShader:'varying vec3 n,v;varying float d;uniform float k;void main(){float e=pow(abs(dot(n,v)),2.2);float a=e*pow(1.-clamp(d,0.,1.),2.4)*.20*k;gl_FragColor=vec4(vec3(1.,.88,.68)*a,a);}'}));beam.position.set(0,3.98,.1);T.add(beam);out.beam=beam;
  out.spin=z=>{for(const w of out.wheels)w.rotation.x=(z/.545)%(Math.PI*2)};
  out.clamp=k=>{for(const p of out.pads)p.position.x=p.base-p.side*.055*k;out.discMat.emissiveIntensity=k*1.2;out.padMat.emissiveIntensity=k*.8};
  out.xray=(on,op=.13)=>{const m=out.coachMat;m.transparent=on;m.opacity=on?op:1;m.depthWrite=!on;m.emissiveIntensity=on?op*.9:1.1;m.needsUpdate=true;out.underMat.transparent=on;out.underMat.opacity=on?.15:1;out.underMat.depthWrite=!on;out.underMat.needsUpdate=true;for(const [q,op] of [[out.bogMat,.16],[out.whMat,.8]]){q.transparent=on;q.opacity=on?op:1;q.depthWrite=!on;q.needsUpdate=true}pipe.visible=on};
  return out;
}
