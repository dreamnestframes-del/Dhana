import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const W = 1080, H = 1920;
const LAYER = new URLSearchParams(location.search).get('layer') || 'all'; // all | 3d | cap
const [audio, segs, caps] = await Promise.all([
  fetch('audio.json').then(r => r.json()),
  fetch('speech_segs.json').then(r => r.json()),
  fetch('captions.json').then(r => r.json()).catch(() => []),
]);
const FPS = audio.fps, NF = audio.env.length;
const at = (arr, t) => { const f = t * FPS; const i = Math.max(0, Math.min(NF - 2, Math.floor(f))); const k = f - i; return arr[i] * (1 - k) + arr[i + 1] * k; };
let seed = 4242; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const lerp = (a, b, k) => a + (b - a) * k;
const ease = k => k < 0 ? 0 : k > 1 ? 1 : k * k * (3 - 2 * k);
const clamp01 = k => Math.max(0, Math.min(1, k));
const onsets = []; audio.onset.forEach((o, i) => { if (o && (!onsets.length || i / FPS - onsets[onsets.length - 1] > 0.3)) onsets.push(i / FPS); });

// ---------- captions (DOM) ----------
const pill = document.getElementById('pill');
const HL = [['#ffd54a', 'rgba(255,200,60,.75)'], ['#ff6fcf', 'rgba(255,90,200,.75)'], ['#56e8ff', 'rgba(80,230,255,.75)'], ['#a8ff60', 'rgba(160,255,80,.7)']];
let capIdx = -2, spans = [];
function capWindow(i) { const c = caps[i], n = caps[i + 1]; return [c.start - 0.12, Math.min(c.end + 0.35, n ? n.start - 0.02 : 1e9)]; }
function updateCaptions(t) {
  let ci = -1;
  for (let i = 0; i < caps.length; i++) { const [a, b] = capWindow(i); if (t >= a && t < b) { ci = i; break; } }
  if (ci !== capIdx) {
    capIdx = ci; pill.innerHTML = ''; spans = [];
    if (ci >= 0) {
      for (const w of caps[ci].words) { const s = document.createElement('span'); s.className = 'w'; s.textContent = w.w.trim(); pill.appendChild(s); pill.appendChild(document.createTextNode(' ')); spans.push(s); }
      const [hl, hlg] = HL[ci % HL.length]; pill.style.setProperty('--hl', hl); pill.style.setProperty('--hlg', hlg);
    }
  }
  if (ci < 0) { pill.style.opacity = 0; return; }
  const c = caps[ci]; const [a, b] = capWindow(ci);
  const kin = ease((t - a) / 0.22), kout = ease((b - t) / 0.15);
  pill.style.opacity = Math.min(kin, kout);
  pill.style.transform = `translateY(${(1 - kin) * 36}px) scale(${0.9 + 0.1 * kin})`;
  c.words.forEach((w, i) => {
    const s = spans[i]; const nextS = c.words[i + 1] ? c.words[i + 1].s : c.end + 0.2;
    const p = clamp01((t - w.s + 0.1) / 0.18);
    const cur = t >= w.s - 0.02 && t < nextS - 0.02;
    s.className = 'w' + (cur ? ' cur' : '');
    const pop = p < 1 ? (0.7 + 0.3 * ease(p) + 0.12 * Math.sin(p * Math.PI)) : 1;
    s.style.opacity = ease(p);
    s.style.transform = `translateY(${(1 - ease(p)) * 24}px) scale(${cur ? 1.08 * pop : pop})`;
  });
}

if (LAYER === 'cap') {
  document.getElementById('c').style.display = 'none';
  document.documentElement.style.background = document.body.style.background = 'transparent';
  window.__frame = f => { updateCaptions(f / FPS); return true; };
  await document.fonts.load('800 70px Baloo', 'தனா');
  window.__ready = true;
  throw 'caption-only';
}
if (LAYER === '3d') document.getElementById('cap').style.display = 'none';

// ---------- sections: palette + camera shot change every 3 speech segments ----------
const shotTimes = [0];
for (let i = 3; i < segs.length; i += 3) shotTimes.push(segs[i][0] - 0.3);
const shotAt = t => { let i = 0; while (i + 1 < shotTimes.length && shotTimes[i + 1] <= t) i++; return i; };
const PAL = [ // rimA, rimB, backdrop
  ['#ff2d95', '#00d4ff', '#2a0b3d'], ['#ff8a00', '#7b2dff', '#2b0e12'], ['#00ffa3', '#ff2dd4', '#062428'],
  ['#ffd400', '#ff2d55', '#2a1606'], ['#3d7bff', '#ff5ec4', '#0b1433'], ['#c2ff2d', '#00a2ff', '#0c2412'],
].map(p => p.map(c => new THREE.Color(c)));
function pal(t, k, out) {
  const i = shotAt(t), e = i === 0 ? 1 : ease((t - shotTimes[i]) / 1.4);
  return out.copy(PAL[(i + PAL.length - 1) % PAL.length][k]).lerp(PAL[i % PAL.length][k], e);
}

// ---------- renderer ----------
const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById('c'), antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H, false); renderer.setPixelRatio(1);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(24, W / H, 0.1, 200);

const env = await new HDRLoader().loadAsync('assets/venice_sunset_1k.hdr');
env.mapping = THREE.EquirectangularReflectionMapping;
scene.environment = env; scene.environmentIntensity = 0.55;

// ---------- backdrop: studio gradient + bokeh ----------
const bgMat = new THREE.ShaderMaterial({
  depthWrite: false,
  uniforms: { c0: { value: new THREE.Color() }, c1: { value: new THREE.Color() }, c2: { value: new THREE.Color() }, time: { value: 0 }, lvl: { value: 0 } },
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `uniform vec3 c0,c1,c2; uniform float time,lvl; varying vec2 vUv;
    float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
    void main(){
      vec2 p = vUv-0.5; p.x *= 0.65;
      float d = length(p - vec2(0.0,0.06));
      vec3 c = c2*0.35 + c2*0.9*smoothstep(0.75,0.0,d);
      c += c0*0.20*smoothstep(0.55,0.0,length(p-vec2(-0.22+0.04*sin(time*0.2),0.25)));
      c += c1*0.20*smoothstep(0.55,0.0,length(p-vec2(0.24,-0.12+0.04*cos(time*0.17))));
      c *= 0.85 + 0.25*lvl;
      c += (h(vUv*913.+fract(time))-0.5)*0.012;
      gl_FragColor = vec4(c,1.);
    }`
});
const bg = new THREE.Mesh(new THREE.PlaneGeometry(60, 80), bgMat); bg.position.z = -18; scene.add(bg);

// bokeh discs (defocused stage lights)
const bokehTex = (() => {
  const cv = document.createElement('canvas'); cv.width = cv.height = 128; const g = cv.getContext('2d');
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 62);
  gr.addColorStop(0, 'rgba(255,255,255,.55)'); gr.addColorStop(0.78, 'rgba(255,255,255,.75)'); gr.addColorStop(0.9, 'rgba(255,255,255,.95)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.beginPath(); g.arc(64, 64, 62, 0, Math.PI * 2); g.fill(); return new THREE.CanvasTexture(cv);
})();
const bokeh = [];
for (let i = 0; i < 46; i++) {
  const m = new THREE.SpriteMaterial({ map: bokehTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, color: new THREE.Color().setHSL(rnd(), 0.9, 0.6) });
  const s = new THREE.Sprite(m);
  s.userData = { x: (rnd() - 0.5) * 22, y: (rnd() - 0.5) * 34, z: -6 - rnd() * 10, sz: 0.5 + rnd() * 1.5, ph: rnd() * 10, sp: 0.05 + rnd() * 0.15, hue: rnd(), band: i % 3 };
  scene.add(s); bokeh.push(s);
}
// soft light beams
const beamMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
  uniforms: { col: { value: new THREE.Color() }, a: { value: 0.1 } },
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `uniform vec3 col; uniform float a; varying vec2 vUv; void main(){ float e = smoothstep(0.,0.5,vUv.x)*smoothstep(1.,0.5,vUv.x); gl_FragColor = vec4(col, a*e*e*pow(vUv.y,1.5)); }`
});
const beams = [];
for (let i = 0; i < 4; i++) {
  const m = beamMat.clone(); const b = new THREE.Mesh(new THREE.PlaneGeometry(3.5, 30), m);
  b.position.set((i - 1.5) * 4.5, 6, -10); b.userData = { ph: i * 1.7, side: i < 2 ? 0 : 1 }; scene.add(b); beams.push(b);
}

// ---------- head ----------
const ktx = new KTX2Loader().setTranscoderPath('node_modules/three/examples/jsm/libs/basis/').detectSupport(renderer);
const gltf = await new GLTFLoader().setKTX2Loader(ktx).setMeshoptDecoder(MeshoptDecoder).loadAsync('assets/facecap.glb');
const model = gltf.scene.children[0];
const rig = new THREE.Group(); rig.add(model); scene.add(rig);
const headMesh = model.getObjectByName('mesh_2');
const D = headMesh.morphTargetDictionary, I = headMesh.morphTargetInfluences;
const morph = (n, v) => { if (n in D) I[D[n]] = v; };
const eyeL = model.getObjectByName('eyeLeft'), eyeR = model.getObjectByName('eyeRight');
// skin: warm tone, crew-cut hair on scalp, subtle sheen
const skin = new THREE.MeshPhysicalMaterial({
  map: headMesh.material.map, color: new THREE.Color('#f0b993'), roughness: 0.5, metalness: 0,
  sheen: 0.35, sheenColor: new THREE.Color('#ff9f80'), sheenRoughness: 0.6, clearcoat: 0.12, clearcoatRoughness: 0.45,
});
const rigInv = { value: new THREE.Matrix4() };
skin.onBeforeCompile = sh => {
  sh.uniforms.rigInv = rigInv;
  sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nuniform mat4 rigInv; varying vec3 vOP;')
    .replace('#include <project_vertex>', '#include <project_vertex>\nvOP = (rigInv * modelMatrix * vec4(transformed,1.0)).xyz;');
  sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vOP;
float hh(vec3 p){return fract(sin(dot(p,vec3(12.9898,78.233,45.164)))*43758.5453);}
float hairMask(){
  float line = mix(HAIR_FRONT, HAIR_BACK, smoothstep(0.7, -0.9, vOP.z));
  line += 0.10*smoothstep(0.25, 0.75, abs(vOP.x)) * smoothstep(0.2, 0.9, vOP.z); // receding temples
  float m = smoothstep(line, line + 0.10, vOP.y);
  m *= 1.0 - smoothstep(0.85, 1.05, abs(vOP.x)) * (1.0 - smoothstep(HAIR_EAR, HAIR_EAR + 0.15, vOP.y));
  return m;
}`)
    .replace('#include <map_fragment>', `#include <map_fragment>
    float hm = hairMask();
    float grain = hh(floor(vOP*380.0));
    float strand = hh(floor(vOP*vec3(900.,260.,900.)));
    vec3 hairCol = vec3(0.028,0.022,0.018) * (0.55 + 0.9*grain*strand);
    diffuseColor.rgb = mix(diffuseColor.rgb, hairCol, hm*0.97);`)
    .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
    roughnessFactor = mix(roughnessFactor, 0.62, hairMask());`)
    .replace('#include <lights_fragment_begin>', `{ float hm2 = hairMask();
      material.sheenColor *= 1.0 - hm2; material.clearcoat *= 1.0 - hm2; material.specularColor *= 1.0 - 0.7*hm2; material.specularF90 *= 1.0 - 0.7*hm2; }
    #include <lights_fragment_begin>`);
  sh.fragmentShader = sh.fragmentShader.replaceAll('HAIR_FRONT', '0.62').replaceAll('HAIR_BACK', '-0.55').replaceAll('HAIR_EAR', '0.30');
};
headMesh.material = skin;
model.traverse(o => {
  if (!o.isMesh || o === headMesh) return;
  const old = o.material;
  o.material = new THREE.MeshPhysicalMaterial({ map: old.map, color: 0xd8d0c8, roughness: 0.3, clearcoat: 0.6, clearcoatRoughness: 0.05 });
});
const box = new THREE.Box3().setFromObject(model); const ctr = box.getCenter(new THREE.Vector3());
model.position.sub(ctr); // center head at origin

// lights: warm key softbox, two colored rims, low fill
const key = new THREE.DirectionalLight(0xfff1e2, 3.0); key.position.set(-2.5, 2.2, 6); scene.add(key);
const fill = new THREE.DirectionalLight(0xffe6d6, 1.1); fill.position.set(4, 0.5, 5); scene.add(fill);
const rimA = new THREE.SpotLight(0xff2d95, 70, 30, 0.5, 0.6, 1.2); rimA.position.set(-4.5, 3, -4); scene.add(rimA);
const rimB = new THREE.SpotLight(0x00d4ff, 70, 30, 0.5, 0.6, 1.2); rimB.position.set(4.5, 2, -4); scene.add(rimB);
const under = new THREE.PointLight(0xffffff, 4, 10, 2); under.position.set(0, -3, 3); scene.add(under);
// neck + shoulders (lathe), dark shirt so the head isn't floating
const neckMat = new THREE.MeshPhysicalMaterial({ color: new THREE.Color('#c58a63'), roughness: 0.55, sheen: 0.3, sheenColor: new THREE.Color('#ff9f80') });
neckMat.onBeforeCompile = sh => {
  sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying float vY;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvY = position.y;');
  sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vY;').replace('#include <map_fragment>', '#include <map_fragment>\ndiffuseColor.rgb *= mix(1.0, 0.35, smoothstep(0.0, 0.8, vY));');
};
const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.58, 1.5, 48), neckMat); neck.position.set(0, -1.15, -0.45); scene.add(neck);
const prof = []; const P = [[0.0, -7], [3.1, -7], [3.15, -3.4], [2.9, -2.45], [2.3, -1.98], [1.3, -1.75], [0.74, -1.56], [0.64, -1.42]];
P.forEach(([x, y]) => prof.push(new THREE.Vector2(x, y)));
const shirtMat = new THREE.MeshPhysicalMaterial({ color: 0x14121c, roughness: 0.75, sheen: 1, sheenRoughness: 0.5, sheenColor: new THREE.Color(0x6a4a8a) });
const torso = new THREE.Mesh(new THREE.LatheGeometry(prof.map(v => new THREE.Vector2(v.x, v.y)), 64), shirtMat);
torso.scale.set(1, 1, 0.55); torso.position.set(0, 0, -0.45); scene.add(torso);
const collar = new THREE.Mesh(new THREE.TorusGeometry(0.68, 0.09, 16, 64), shirtMat); collar.rotation.x = Math.PI / 2 - 0.15; collar.position.set(0, -1.45, -0.38); collar.scale.set(1, 0.75, 1); // collar removed

// ---------- post: bloom + vignette/grain ----------
const composer = new EffectComposer(renderer); composer.setSize(W, H);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(W / 2, H / 2), 0.3, 0.6, 0.93); composer.addPass(bloom);
const grade = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, time: { value: 0 } },
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `uniform sampler2D tDiffuse; uniform float time; varying vec2 vUv;
    float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
    void main(){ vec4 c = texture2D(tDiffuse,vUv);
      vec2 p = vUv-0.5; p.x*=0.6; float v = smoothstep(0.85,0.25,length(p));
      c.rgb *= mix(0.55,1.0,v);
      c.rgb += (h(vUv*vec2(1080.,1920.)+fract(time*7.))-0.5)*0.035;
      gl_FragColor = c; }`
});
composer.addPass(new OutputPass()); composer.addPass(grade);

// ---------- camera shots (subject head ≈ radius 1.5) ----------
const SHOTS = [
  { yaw: 0.0, pitch: 0.03, dist: 17.5, ty: -1.15 },
  { yaw: -0.36, pitch: 0.05, dist: 15.0, ty: -0.95 },
  { yaw: 0.3, pitch: -0.02, dist: 13.5, ty: -0.75 },
  { yaw: 0.0, pitch: 0.07, dist: 19.0, ty: -1.35 },
  { yaw: -0.2, pitch: 0.0, dist: 12.8, ty: -0.7 },
  { yaw: 0.4, pitch: 0.05, dist: 16.0, ty: -1.05 },
];
const shotP = (i, t) => { const s = SHOTS[i % SHOTS.length], dt = t - shotTimes[i]; return { yaw: s.yaw + dt * 0.006 * (i % 2 ? -1 : 1), pitch: s.pitch, dist: s.dist - dt * 0.12, ty: s.ty }; };

// deterministic blink schedule
const blinks = []; { let bt = 1.2; while (bt < audio.duration + 2) { blinks.push(bt); bt += 2.2 + rnd() * 3.2; if (rnd() < 0.15) { blinks.push(bt - 0.3); } } blinks.sort((a, b) => a - b); }
const blinkAt = t => { let v = 0; for (const b of blinks) { const d = t - b; if (d > -0.1 && d < 0.22) v = Math.max(v, d < 0.06 ? ease((d + 0.1) / 0.16) : 1 - ease((d - 0.06) / 0.16)); } return v; };
// saccades
const sacc = []; { let st = 0; while (st < audio.duration + 2) { sacc.push({ t: st, x: (rnd() - 0.5) * 0.35, y: (rnd() - 0.5) * 0.2 }); st += 0.8 + rnd() * 2.4; } }
const gazeAt = t => { let a = sacc[0], b = sacc[0]; for (let i = 0; i < sacc.length; i++) { if (sacc[i].t <= t) { a = sacc[i]; b = sacc[i]; } else break; } const prev = sacc[Math.max(0, sacc.indexOf(a) - 1)]; const k = ease((t - a.t) / 0.07); return { x: lerp(prev.x, a.x, k), y: lerp(prev.y, a.y, k) }; };

const c0 = new THREE.Color(), c1 = new THREE.Color(), c2 = new THREE.Color();
function update(t) {
  const env = at(audio.env, t), mo = at(audio.mouth, t), lowR = at(audio.lowR, t), highR = at(audio.highR, t), low = at(audio.low, t);
  let lastOn = -10; for (const o of onsets) { if (o <= t) lastOn = o; else break; }
  const pulse = Math.exp(-(t - lastOn) * 5);

  pal(t, 0, c0); pal(t, 1, c1); pal(t, 2, c2);
  bgMat.uniforms.c0.value.copy(c0); bgMat.uniforms.c1.value.copy(c1); bgMat.uniforms.c2.value.copy(c2);
  bgMat.uniforms.time.value = t; bgMat.uniforms.lvl.value = env;
  rimA.color.copy(c0); rimB.color.copy(c1);
  rimA.intensity = 55 + env * 35; rimB.intensity = 55 + low * 30;
  rimA.position.set(-4.5 + Math.sin(t * 0.3) * 0.8, 3, -4); rimB.position.set(4.5, 2 + Math.cos(t * 0.27) * 0.8, -4);
  under.color.copy(c1).lerp(c0, 0.5); under.intensity = 0.8 + env * 1.2;

  bokeh.forEach((s, i) => {
    const u = s.userData;
    s.position.set(u.x + Math.sin(t * u.sp + u.ph) * 0.8, u.y + ((t * u.sp * 0.6) % 34), u.z);
    if (s.position.y > 17) s.position.y -= 34;
    const lv = u.band === 0 ? env : u.band === 1 ? low : pulse;
    s.scale.setScalar(u.sz * (1 + 0.15 * lv));
    s.material.color.copy(u.hue < 0.5 ? c0 : c1).offsetHSL(u.hue * 0.15 - 0.07, 0, 0);
    s.material.opacity = 0.16 + 0.3 * lv + 0.06 * Math.sin(t * 2 + u.ph);
  });
  beams.forEach(b => { const u = b.userData; b.material.uniforms.col.value.copy(u.side ? c1 : c0); b.material.uniforms.a.value = 0.05 + env * 0.07; b.rotation.z = Math.sin(t * 0.25 + u.ph) * 0.35 + (u.side ? -0.25 : 0.25); });

  // ---- facial animation ----
  for (let i = 0; i < I.length; i++) I[i] = 0;
  const open = clamp01(mo * 1.05);
  morph('jawOpen', open * 0.5);
  morph('mouthLowerDown_L', open * 0.35); morph('mouthLowerDown_R', open * 0.35);
  morph('mouthUpperUp_L', open * 0.18 + highR * 0.15); morph('mouthUpperUp_R', open * 0.18 + highR * 0.15);
  const round = clamp01((lowR - 0.55) * 2.5) * open;
  morph('mouthFunnel', round * 0.6); morph('mouthPucker', round * 0.35);
  const wide = clamp01((highR - 0.2) * 2.2) * clamp01(open * 2);
  morph('mouthStretch_L', wide * 0.4); morph('mouthStretch_R', wide * 0.4);
  const smile = 0.28 + 0.12 * Math.sin(t * 0.21) + 0.1 * pulse;
  morph('mouthSmile_L', smile); morph('mouthSmile_R', smile * 0.92); morph('cheekSquint_L', smile * 0.35); morph('cheekSquint_R', smile * 0.3);
  morph('mouthDimple_L', 0.15); morph('mouthDimple_R', 0.15);
  const quiet = 1 - clamp01(env * 3);
  morph('mouthClose', quiet * 0.0); morph('mouthPress_L', quiet * 0.15); morph('mouthPress_R', quiet * 0.15);
  // brows on emphasis
  morph('browInnerUp', 0.12 + pulse * 0.45 * clamp01(env * 2)); morph('browOuterUp_L', pulse * 0.3 * clamp01(env * 2)); morph('browOuterUp_R', pulse * 0.25 * clamp01(env * 2));
  // eyes
  const bl = blinkAt(t); morph('eyeBlink_L', bl); morph('eyeBlink_R', bl);
  morph('eyeSquint_L', smile * 0.3); morph('eyeSquint_R', smile * 0.3);
  const gz = gazeAt(t);
  morph(gz.x > 0 ? 'eyeLookOut_L' : 'eyeLookIn_L', Math.abs(gz.x)); morph(gz.x > 0 ? 'eyeLookIn_R' : 'eyeLookOut_R', Math.abs(gz.x));
  morph(gz.y > 0 ? 'eyeLookUp_L' : 'eyeLookDown_L', Math.abs(gz.y)); morph(gz.y > 0 ? 'eyeLookUp_R' : 'eyeLookDown_R', Math.abs(gz.y));
  if (false) { eyeL.rotation.set(-gz.y * 0.35, gz.x * 0.45, 0); eyeR.rotation.set(-gz.y * 0.35, gz.x * 0.45, 0); }
  // head motion: sway, nods on onsets, micro movement while talking
  const nod = 0; let nodV = 0; for (const o of onsets) { const d = t - o; if (d >= 0 && d < 0.9) nodV += Math.sin(d / 0.9 * Math.PI) * 0.035 * Math.exp(-d * 2); if (o > t) break; }
  rig.rotation.x = 0.02 + nodV + Math.sin(t * 0.9) * 0.012 + Math.sin(t * 2.7) * 0.01 * env;
  rig.rotation.y = Math.sin(t * 0.31) * 0.1 + Math.sin(t * 1.3 + 1) * 0.025 * env;
  rig.rotation.z = Math.sin(t * 0.43 + 2) * 0.03;
  rig.position.y = Math.sin(t * 0.6) * 0.02;
  neck.rotation.y = rig.rotation.y * 0.4;
  rig.updateMatrixWorld(true); rigInv.value.copy(rig.matrixWorld).invert();

  // camera
  const si = shotAt(t), k = si === 0 ? 1 : ease((t - shotTimes[si]) / 1.3);
  const A = shotP(Math.max(0, si - 1), t), B = shotP(si, t);
  const yaw = lerp(A.yaw, B.yaw, k), pitch = lerp(A.pitch, B.pitch, k), dist = lerp(A.dist, B.dist, k), ty = lerp(A.ty, B.ty, k);
  const hx = Math.sin(t * 0.7) * 0.03 + Math.sin(t * 1.9) * 0.012, hy = Math.cos(t * 0.53) * 0.025 + Math.sin(t * 2.3) * 0.01; // handheld feel
  camera.position.set(Math.sin(yaw) * dist + hx, Math.sin(pitch) * dist + 0.2 + hy, Math.cos(yaw) * dist);
  camera.lookAt(hx * 0.5, ty + hy * 0.5, 0);
  bloom.strength = 0.28 + env * 0.1;
  grade.uniforms.time.value = t;
  if (LAYER === 'all') updateCaptions(t);
}

rig.updateMatrixWorld(true);
const _b = new THREE.Box3(); const wp = o => o.getWorldPosition(new THREE.Vector3()).toArray().map(v => +v.toFixed(2));
window.__info = { NF, FPS, duration: audio.duration, morphs: Object.keys(D).length };
window.__frame = f => { update(f / FPS); composer.render(); return true; };
await document.fonts.load('800 70px Baloo', 'தனா');
window.__ready = true;
