import * as L from './lib.js';const {T}=L;
export const W=+(new URLSearchParams(location.search).get('w')||720),H=W*16/9;
export const rd=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true,powerPreference:'high-performance'});rd.setSize(W,H,false);rd.shadowMap.enabled=true;rd.localClippingEnabled=true;rd.shadowMap.type=T.PCFShadowMap;rd.toneMapping=T.ACESFilmicToneMapping;rd.toneMappingExposure=.82;
export const scene=new T.Scene();scene.fog=new T.Fog(0xd9e2dc,32,185);
export const cam=new T.PerspectiveCamera(40,9/16,.05,400);
const sun=new T.DirectionalLight(0xffdca6,3.9);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);sun.shadow.bias=-.0004;sun.shadow.normalBias=.02;scene.add(sun,sun.target);
scene.add(new T.HemisphereLight(0xbcd8ff,0x8a5f30,1.0));const fill=new T.DirectionalLight(0xbfd8ff,.45);fill.position.set(6,3,-8);scene.add(fill);
const pm=new T.PMREMGenerator(rd),es=new T.Scene();es.add(new T.Mesh(new T.SphereGeometry(10,32,16),new T.MeshBasicMaterial({side:T.BackSide,map:L.tex(64,128,(c,w,h)=>{const g=c.createLinearGradient(0,0,0,h);g.addColorStop(0,'#7fb2e0');g.addColorStop(.48,'#ffffff');g.addColorStop(.52,'#a98450');g.addColorStop(1,'#5c4020');c.fillStyle=g;c.fillRect(0,0,w,h)})})));scene.environment=pm.fromScene(es).texture;scene.environmentIntensity=.4;
export function sunAt(x,z,s=7,hy=0){sun.target.position.set(x,hy,z);sun.position.set(x-9,hy+15,z-11);const c=sun.shadow.camera;c.left=c.bottom=-s;c.right=c.top=s;c.near=1;c.far=45;c.updateProjectionMatrix()}sunAt(0,0);
export const out=document.createElement('canvas');out.width=W;out.height=H;export const g2=out.getContext('2d');document.body.appendChild(out);
export function render(){sun.shadow.needsUpdate=true;rd.render(scene,cam);g2.globalAlpha=1;g2.drawImage(rd.domElement,0,0,W,H)}
