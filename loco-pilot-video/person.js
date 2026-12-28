import * as THREE from 'three';
const V=(x,y,z)=>new THREE.Vector3(x,y,z), Q=()=>new THREE.Quaternion();
const tl=new THREE.TextureLoader();
export const tex=(u,srgb=true)=>tl.loadAsync(u).then(t=>{if(srgb)t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;return t});
export async function loadPerson(name){
  const h=await (await fetch(`/char/${name}.json`)).json(), b=await (await fetch(`/char/${name}.bin`)).arrayBuffer();
  const c='/char/';
  const [skin,cloth,clothN,eye,lash,brow,hair,tash]=await Promise.all([tex(c+name+'_skin.jpg'),tex(c+'cloth_'+name+'.jpg'),tex(c+'cloth_n.png',false),tex(c+'eye.png'),tex(c+'lash.png'),tex(c+'brow_'+name+'.png'),tex(c+'hair_'+name+'.png'),tex(c+'tash.png')]);
  const cut=(map,color,rough=.6)=>new THREE.MeshStandardMaterial({map,color,roughness:rough,alphaTest:.35,alphaToCoverage:true,side:THREE.DoubleSide});
  const mats={
    body:new THREE.MeshPhysicalMaterial({map:skin,roughness:.55,sheen:.35,sheenRoughness:.5,sheenColor:new THREE.Color(.55,.2,.12),bumpMap:skin,bumpScale:.6}),
    cloth:new THREE.MeshStandardMaterial({map:cloth,normalMap:clothN,roughness:.88,side:THREE.FrontSide,shadowSide:THREE.DoubleSide}),
    eyes:new THREE.MeshPhysicalMaterial({map:eye,roughness:.12,clearcoat:1,clearcoatRoughness:.05,alphaTest:.5,color:0xd8cfc8}),
    lash:cut(lash,0x111111),brow:cut(brow,0x1a1512),tash:cut(tash,0x181310),
    hair:cut(hair,name==='guard'?0x8c8681:0x3a332f,.5),
    shoes:new THREE.MeshStandardMaterial({color:0x0c0b0b,roughness:.35})};
  mats.lash.alphaTest=.25;
  const bones=h.bones.map((n,i)=>{const o=new THREE.Bone();o.name=n;const j=h.joints[i],p=h.parents[i];o.position.set(...j);if(p>=0)o.position.sub(V(...h.joints[p]));return o});
  h.parents.forEach((p,i)=>{if(p>=0)bones[p].add(bones[i])});
  const root=new THREE.Group();root.add(bones[0]);root.updateMatrixWorld(true);
  const sk=new THREE.Skeleton(bones), meshes={};
  for(const k in h.parts){const p=h.parts[k],g=new THREE.BufferGeometry();
    const at=(n,s,T=Float32Array)=>g.setAttribute(n,new THREE.BufferAttribute(new T(b,...p[n]),s));
    at('position',3);at('normal',3);at('uv',2);at('skinIndex',4,Uint16Array);at('skinWeight',4);g.setIndex(new THREE.BufferAttribute(new Uint32Array(b,...p.index),1));
    const m=new THREE.SkinnedMesh(g,mats[k]);m.frustumCulled=false;m.castShadow=k!=='lash';m.receiveShadow=true;m.bind(sk,new THREE.Matrix4());root.add(m);meshes[k]=m}
  const B=Object.fromEntries(bones.map(b=>[b.name,b])), rest=Object.fromEntries(h.bones.map((n,i)=>[n,V(...h.joints[i])]));
  // finger curl axes (rest pose)
  const curl={};
  for(const s of ['L','R']){const w=rest['wrist.'+s],mid=rest['finger3-1.'+s],i=rest['finger2-1.'+s],p=rest['finger5-1.'+s];
    const palm=V().crossVectors(mid.clone().sub(w),p.clone().sub(i)).normalize(); if(palm.y>0)palm.negate();
    for(let f=2;f<=5;f++)for(let k=1;k<=3;k++){const n=`finger${f}-${k}.${s}`,d=rest[`finger${f}-${Math.min(k+1,3)}.${s}`].clone().sub(rest[`finger${f}-${Math.min(k,2)}.${s}`]).normalize();curl[n]=V().crossVectors(d,palm).normalize()}
    for(let k=2;k<=3;k++){const d=rest['finger1-3.'+s].clone().sub(rest['finger1-2.'+s]).normalize();curl[`finger1-${k}.${s}`]=V().crossVectors(d,palm).normalize()}}
  const P={root,bones:B,rest,meshes,mats};
  const wq=o=>o.getWorldQuaternion(Q());
  P.reset=()=>{for(const b of bones)b.quaternion.identity()};
  P.rot=(n,x=0,y=0,z=0)=>{B[n].quaternion.setFromEuler(new THREE.Euler(x,y,z,'YXZ'))};
  P.sit=(thigh=1.45,knee=1.4,spread=.12)=>{for(const [s,g] of [['L',1],['R',-1]]){P.rot('upperleg01.'+s,-thigh,g*spread,0);P.rot('lowerleg01.'+s,knee,0,0);P.rot('foot.'+s,-.02,0,0)}};
  P.fist=(s,a,th=a*.6)=>{for(const n in curl)if(n.endsWith(s))B[n].quaternion.setFromAxisAngle(curl[n],n.startsWith('finger1')?th:a)};
  P.lids=c=>{for(const s of ['L','R']){B['orbicularis03.'+s].rotation.set(c*P.lidUp,0,0);B['orbicularis04.'+s].rotation.set(-c*P.lidLo,0,0)}};P.lidUp=.5;P.lidLo=.12;
  P.look=(yaw,pitch)=>{for(const s of ['L','R'])B['eye.'+s].rotation.set(pitch,yaw,0)};
  P.head=(pitch,yaw=0,roll=0)=>{P.rot('neck01',pitch*.35,yaw*.3,roll*.4);P.rot('neck03',pitch*.25,yaw*.3,roll*.2);P.rot('head',pitch*.4,yaw*.4,roll*.4)};
  P.torso=(pitch,yaw=0,roll=0)=>{for(const n of ['spine04','spine03','spine02','spine01'])P.rot(n,pitch/4,yaw/4,roll/4)};
  const basis=(d,n)=>{const z=V().crossVectors(d,n).normalize(),y=V().crossVectors(z,d).normalize();return new THREE.Matrix4().makeBasis(d,y,z)};
  // two-bone IK: wrist to world target, elbow towards pole; hq = optional world quaternion of the hand
  P.arm=(s,target,pole,hand)=>{root.updateMatrixWorld(true);
    const U=B['upperarm01.'+s],L=B['lowerarm01.'+s],W=B['wrist.'+s];
    const a=rest['lowerarm01.'+s].clone().sub(rest['upperarm01.'+s]),f=rest['wrist.'+s].clone().sub(rest['lowerarm01.'+s]);const la=a.length(),lf=f.length();
    const S0=U.getWorldPosition(V());let d=target.clone().sub(S0);let D=Math.min(d.length(),(la+lf)*.995);d.normalize();
    const pl=pole.clone().addScaledVector(d,-pole.dot(d)).normalize();const ca=(la*la+D*D-lf*lf)/(2*la*D),sa=Math.sqrt(Math.max(0,1-ca*ca));
    const E=S0.clone().addScaledVector(d,la*ca).addScaledVector(pl,la*sa),T=S0.clone().addScaledVector(d,D);
    const rn=V().crossVectors(a,f).normalize(),e1=E.clone().sub(S0).normalize(),f1=T.clone().sub(E).normalize(),nn=V().crossVectors(e1,f1).normalize();
    const mk=(r0,w0)=>Q().setFromRotationMatrix(basis(w0,nn).multiply(basis(r0,rn).invert()));
    const qu=mk(a.clone().normalize(),e1);U.quaternion.copy(wq(U.parent).invert().multiply(qu));root.updateMatrixWorld(true);
    const ql=mk(f.clone().normalize(),f1);L.quaternion.copy(wq(L.parent).invert().multiply(ql));root.updateMatrixWorld(true);
    if(hand){ // hand: {dir, palm} in world space
      const s0=rest['finger3-1.'+s].clone().sub(rest['wrist.'+s]).normalize(),i=rest['finger2-1.'+s],p=rest['finger5-1.'+s];let pm=V().crossVectors(s0,p.clone().sub(i)).normalize();if(pm.y>0)pm.negate();
      const wd=hand.dir.clone().normalize();const qh=Q().setFromRotationMatrix(basis(wd,hand.palm).multiply(basis(s0,pm).invert()));W.quaternion.copy(wq(W.parent).invert().multiply(qh))}
  };
  P.reset();return P;
}
