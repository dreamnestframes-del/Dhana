import {THREE,initMats,ss,clamp,reseed} from './kit.js';
import {S} from './scenes.js';
import f1 from '@fontsource/mukta-malar/files/mukta-malar-tamil-800-normal.woff2';
import f2 from '@fontsource/mukta-malar/files/mukta-malar-latin-800-normal.woff2';
const W=1080,H=1920,TITLES=['ரயில்வே ஸ்டேஷன்','ஜங்ஷன்','டெர்மினஸ்','ரயில்வே ஹால்ட்','பிளாக் ஸ்டேஷன்','பிளாட்பார்ம்','ரயில்வே டிராக்','லூப் லைன்','பாயிண்ட்ஸ் & கிராசிங்ஸ்','ரயில்வே சிக்னல்','ரயில்வே யார்டு','லெவல் கிராசிங்'];
let R,cur,C,g,cam,idx;
window.init=async(i,scale=1)=>{for(const [f,u] of[[f1,'U+0B80-0BFF,U+200B-200D,U+25CC'],[f2,'U+0000-00FF']]){const q=new FontFace('Mukta',`url(${f})`,{weight:'700 800',unicodeRange:u});await q.load();document.fonts.add(q)}
 const c=document.createElement('canvas');R=new THREE.WebGLRenderer({canvas:c,antialias:true,preserveDrawingBuffer:true});R.setSize(W*scale,H*scale,false);R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFSoftShadowMap;R.toneMapping=THREE.ACESFilmicToneMapping;R.toneMappingExposure=.92;
 C=document.createElement('canvas');C.width=W;C.height=H;document.body.append(C);g=C.getContext('2d');initMats();reseed(100+i);cur=S[i](R);idx=i;cam=new THREE.PerspectiveCamera(52,W/H,.1,1500)};
const hermite=(K,t,ix)=>{const n=K.length;let i=0;while(i<n-2&&t>K[i+1][0])i++;const a=K[i],b=K[i+1],dt=b[0]-a[0],u=clamp((t-a[0])/dt),out=[];const sl=(q,c)=>{if(q<=0||q>=n-1)return 0;const p=K[q-1],m=K[q],x=K[q+1];const d1=(m[ix][c]-p[ix][c])/(m[0]-p[0]),d2=(x[ix][c]-m[ix][c])/(x[0]-m[0]);return d1*d2<=0?0:2*d1*d2/(d1+d2)};
 if(n==2)return a[ix].map((v,c)=>v+(b[ix][c]-v)*(u*.7+.3*u*u*(3-2*u)));
 for(let c=0;c<3;c++){const m0=sl(i,c)*dt,m1=sl(i+1,c)*dt,u2=u*u,u3=u2*u;out.push((2*u3-3*u2+1)*a[ix][c]+(u3-2*u2+u)*m0+(-2*u3+3*u2)*b[ix][c]+(u3-u2)*m1)}return out};
function pill(x,y,text,col,a,fs=58){g.font=`800 ${fs}px Mukta`;const w=g.measureText(text).width+72,h=fs*1.75;x=clamp(x,w/2+30,W-w/2-30);g.globalAlpha=a;g.shadowColor='#0009';g.shadowBlur=22;g.shadowOffsetY=6;g.fillStyle='#0b1622ee';g.beginPath();g.roundRect(x-w/2,y-h/2,w,h,22);g.fill();g.shadowColor='transparent';g.strokeStyle=col;g.lineWidth=5;g.stroke();g.fillStyle='#fff';g.textAlign='center';g.textBaseline='alphabetic';g.fillText(text,x,y+fs*.33);g.globalAlpha=1;return[x,w,h]}
window.frame=(t,q=.93)=>{cur.up(t);const K=cur.cam;cam.position.set(...hermite(K,t,1));cam.lookAt(...hermite(K,t,2));let i=0;while(i<K.length-2&&t>K[i+1][0])i++;const fa=K[i][3]||52,fb=K[i+1][3]||52;cam.fov=fa+(fb-fa)*ss(K[i][0],K[i+1][0],t);
 const sp=cur.split&&cur.split(t),cw=R.domElement.width,ch=R.domElement.height;R.setScissorTest(false);R.setViewport(0,0,cw,ch);cam.aspect=W/H;cam.clearViewOffset();
 if(sp){const hh=Math.round(ch*(1-sp.k*.5));cam.aspect=cw/hh;cam.fov=52-14*sp.k;cam.updateProjectionMatrix();R.setScissorTest(true);R.setViewport(0,0,cw,hh);R.setScissor(0,0,cw,hh);R.render(cur.scene,cam);sp.cam.aspect=cw/(ch*.5);sp.cam.fov=38;sp.cam.updateProjectionMatrix();R.setViewport(0,hh,cw,ch*.5);R.setScissor(0,hh,cw,ch-hh);R.render(sp.scene,sp.cam)}else{cam.updateProjectionMatrix();R.render(cur.scene,cam)}
 g.drawImage(R.domElement,0,0,W,H);
 if(sp){g.fillStyle='#ffc21a';g.fillRect(0,H*.5*sp.k-5,W,10)}
 // title
 const gr=g.createLinearGradient(0,0,0,400);gr.addColorStop(0,'#04101c77');gr.addColorStop(1,'#04101c00');g.fillStyle=gr;g.fillRect(0,0,W,400);
 const ta=ss(0,.35,t);g.globalAlpha=ta;g.textBaseline='alphabetic';let fz=88;do{g.font=`800 ${fz}px Mukta`;fz-=2}while(g.measureText(TITLES[idx]).width>W-250);fz+=2;const tw=g.measureText(TITLES[idx]).width,x0=(W-tw-130)/2,ty=262;g.fillStyle='#ffc21a';g.beginPath();g.roundRect(x0,ty-82,104,104,26);g.fill();g.fillStyle='#0b1622';g.font='800 64px Mukta';g.textAlign='center';g.fillText(idx+1,x0+52,ty-8);g.textAlign='left';g.font=`800 ${fz}px Mukta`;g.fillStyle='#fff';g.shadowColor='#000b';g.shadowBlur=18;g.fillText(TITLES[idx],x0+130,ty);g.shadowColor='transparent';g.globalAlpha=1;
 const v=new THREE.Vector3(),act=cur.labels.filter(l=>t>=l.t[0]&&t<=l.t[1]);const A=l=>Math.min(ss(l.t[0],l.t[0]+.35,t),1-ss(l.t[1]-.25,l.t[1],t));
 const warn=[];
 for(const l of act){if(l.tag)continue;const a=A(l),col=l.color||'#ffc21a';v.copy(l.at()).project(cam);const x=(v.x+1)/2*W,y=(1-v.y)/2*H;if(v.z>1||x<10||x>W-10||y<300||y>H-60){warn.push([l.text,x|0,y|0]);if(v.z>1||x<-200||x>W+200)continue}
  g.font='800 58px Mukta';const w=g.measureText(l.text).width+72,bx=clamp(l.x,w/2+30,W-w/2-30),by=l.y;const sx=clamp(x,bx-w/2+40,bx+w/2-40),sy=by+(y>by?50:-50),k=ss(0,1,a);g.globalAlpha=a;g.lineCap='round';for(const [c,lw] of[['#0009',13],[col,7]]){g.strokeStyle=c;g.lineWidth=lw;g.beginPath();g.moveTo(sx,sy);g.lineTo(sx+(x-sx)*k,sy+(y-sy)*k);g.stroke()}
  const an=Math.atan2(y-sy,x-sx);g.fillStyle=col;g.beginPath();g.moveTo(x,y);g.lineTo(x-34*Math.cos(an-.45),y-34*Math.sin(an-.45));g.lineTo(x-34*Math.cos(an+.45),y-34*Math.sin(an+.45));g.fill();const ph=(t*1.1)%1;g.strokeStyle=col;g.lineWidth=5;g.globalAlpha=a*(1-ph);g.beginPath();g.arc(x,y,10+ph*46,0,7);g.stroke();g.globalAlpha=1}
 for(const l of act)if(l.text)pill(l.x,l.y,l.text,l.color||'#ffc21a',A(l));
 window.warn=warn;return C.toDataURL('image/jpeg',q)};
