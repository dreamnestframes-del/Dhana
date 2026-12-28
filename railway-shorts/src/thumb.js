// thumbnail: scene renders without labels, composed with title text
import {THREE,initMats,reseed} from './kit.js';import {S} from './scenes.js';
import f1 from '@fontsource/mukta-malar/files/mukta-malar-tamil-800-normal.woff2';import f2 from '@fontsource/mukta-malar/files/mukta-malar-latin-800-normal.woff2';
let R;const cache={};
window.start=async()=>{for(const[f,u]of[[f1,'U+0B80-0BFF,U+200B-200D,U+25CC'],[f2,'U+0000-00FF']]){const q=new FontFace('Mukta',`url(${f})`,{weight:'700 800',unicodeRange:u});await q.load();document.fonts.add(q)}
 R=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFSoftShadowMap;R.toneMapping=THREE.ACESFilmicToneMapping;R.toneMappingExposure=1;initMats()};
window.keys=i=>{if(!cache[i]){reseed(100+i);cache[i]=S[i](R)}return JSON.stringify(cache[i].cam)};
window.shot=(i,t,pos,at,fov,w,h)=>{keys(i);const s=cache[i];s.up(t);const c=new THREE.PerspectiveCamera(fov,w/h,.1,1500);c.position.set(...pos);c.lookAt(...at);R.setSize(w,h,false);R.render(s.scene,c);const o=document.createElement('canvas');o.width=w;o.height=h;o.getContext('2d').drawImage(R.domElement,0,0);return o};
window.shotURL=(...a)=>shot(...a).toDataURL('image/jpeg',.9);
window.HERO=[0,7.6,[5.2,2.3,78],[1.5,5.0,46],44];
window.compose=()=>{const W=1080,H=1920,o=document.createElement('canvas');o.width=W;o.height=H;const g=o.getContext('2d');g.filter='saturate(1.35) contrast(1.08)';g.drawImage(shot(...HERO,W,H),0,0);g.filter='none';
 let q=g.createLinearGradient(0,0,0,900);q.addColorStop(0,'#04142eee');q.addColorStop(.6,'#04142e99');q.addColorStop(1,'#04142e00');g.fillStyle=q;g.fillRect(0,0,W,900);q=g.createLinearGradient(0,1250,0,H);q.addColorStop(0,'#04142e00');q.addColorStop(1,'#04142ef2');g.fillStyle=q;g.fillRect(0,1250,W,H-1250);
 const T=(s,x,y,z,c,max)=>{g.font=`800 ${z}px Mukta`;const m=g.measureText(s).width;if(m>max){z*=max/m;g.font=`800 ${z}px Mukta`}g.textAlign='center';g.lineJoin='round';g.lineWidth=z*.16;g.strokeStyle='#06101f';g.strokeText(s,x,y);g.fillStyle=c;g.fillText(s,x,y)};
 T('இந்திய ரயில்வேயின்',W/2,215,120,'#fff',980);
 g.fillStyle='#ffc21a';g.beginPath();g.arc(215,430,165,0,7);g.fill();g.lineWidth=12;g.strokeStyle='#fff';g.stroke();g.fillStyle='#06101f';g.textAlign='center';g.font='800 250px Mukta';g.fillText('12',215,492);
 T('முக்கிய',715,405,170,'#ffd42e',620);T('விஷயங்கள்',715,575,170,'#ffd42e',640);
 const I=[[1,8.5,[-1,66,90],[-1,0,-34],42,'ஜங்ஷன்','#36a3ff'],[9,3,[7.4,5.2,-14],[3.5,5.9,0],36,'சிக்னல்','#ff3b30'],[11,4.6,[4.6,8,21],[1.6,1.4,-1],52,'கேட்','#35d07f']];
 I.forEach((a,i)=>{const x=200+i*340,y=1560,r=150;g.save();g.beginPath();g.arc(x,y,r,0,7);g.clip();g.filter='saturate(1.3) contrast(1.08)';g.drawImage(shot(...a.slice(0,5),600,600),x-r,y-r,2*r,2*r);g.restore();g.filter='none';g.lineWidth=14;g.strokeStyle=a[6];g.beginPath();g.arc(x,y,r,0,7);g.stroke();T(a[5],x,y+r+75,78,'#fff',300)});
 return o.toDataURL('image/jpeg',.94)};
