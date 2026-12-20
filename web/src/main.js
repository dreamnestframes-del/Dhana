// Entry point: renderer, world, deterministic frame rendering (renderFrame(t)) and a preview player.
import * as THREE from 'three';
import { makeMaterials, makeSectionable } from './materials.js';
import { Escalator } from './escalator.js';
import { buildEnvironment } from './environment.js';
import { buildProps } from './props.js';
import { Overlay, FONT } from './labels.js';
import { buildScenes } from './scenes.js';
import { SCENES, SCENE_LEN, DURATION, XFADE, SPEED_PROFILE, CHAPTERS } from './timeline-data.js';

const W = 1080, H = 1920;
const params = new URLSearchParams(location.search);
const scale = Number(params.get('scale') || 1); // preview at lower resolution if wanted

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(1);
renderer.setSize(W * scale, H * scale, false);
renderer.domElement.style.cssText = `position:absolute;left:0;top:0;width:${W * scale}px;height:${H * scale}px`;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.localClippingEnabled = true;
document.body.appendChild(renderer.domElement);
const ovCanvas = document.createElement('canvas');
ovCanvas.style.cssText = `position:absolute;left:0;top:0;width:${W * scale}px;height:${H * scale}px;pointer-events:none`;
document.body.appendChild(ovCanvas);
const overlay = new Overlay(ovCanvas, W, H);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(45, W / H, 0.004, 120);
const M = makeMaterials();
const esc = new Escalator(M);
scene.add(esc.group);
const env = buildEnvironment(scene, renderer, M, esc);
const P = buildProps(scene, M);

// one clipping plane shared by all escalator materials; parked far away when unused
const clip = new THREE.Plane(new THREE.Vector3(1, 0, 0), 1e5);
const escMats = new Set(); const sectionables = [];
esc.group.traverse((o) => { if (o.material) (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => escMats.add(m)); });
for (const m of escMats) {
  m.clippingPlanes = [clip]; m.clipShadows = true;
  if (!m.transparent && !m.alphaTest && m !== esc.bristleMat) { makeSectionable(m); sectionables.push(m); }
}
// environment pieces that should also be cut in section views
for (const m of [M.slab]) { m.clippingPlanes = [clip]; }

// ---- travel distance D(t) from the speed profile (integrated once) ----
const DT = 0.001; const nD = Math.ceil(DURATION / DT) + 2; const Dtab = new Float64Array(nD);
const speedAt = (t) => { for (let i = 1; i < SPEED_PROFILE.length; i++) { const [t1, v1] = SPEED_PROFILE[i]; const [t0, v0] = SPEED_PROFILE[i - 1]; if (t <= t1) return v0 + (v1 - v0) * (t - t0) / Math.max(1e-9, t1 - t0); } return SPEED_PROFILE[SPEED_PROFILE.length - 1][1]; };
const D0 = 3.13;
Dtab[0] = D0; for (let i = 1; i < nD; i++) Dtab[i] = Dtab[i - 1] + speedAt((i - 0.5) * DT) * DT;
const Dat = (t) => { const f = Math.min(nD - 2, Math.max(0, t / DT)); const i = Math.floor(f); return Dtab[i] + (Dtab[i + 1] - Dtab[i]) * (f - i); };

// change a material property that affects the shader program, flagging a program switch only when needed
function setProp(m, k, v) { if (m[k] !== v) { m[k] = v; m.needsUpdate = true; } }
const ctx = { setProp, THREE, renderer, scene, camera, esc, env, P, M, overlay, clip, W, H, Dat };
const scenes = buildScenes(ctx);

function resetWorld() {
  camera.up.set(0, 1, 0); camera.fov = 45; camera.aspect = W / H; camera.updateProjectionMatrix();
  clip.normal.set(1, 0, 0); clip.constant = 1e5;
  for (const b of esc.brushGroups) { b.grp.visible = true; b.grp.position.set(0, 0, 0); }
  esc.brushU.uReveal.value = 1e3; esc.clearBristles(); esc.setScrews(0, 0);
  esc.skirtUniforms.uBulgeAmp.value = 0; setProp(esc.skirtMatR, 'transparent', false); esc.skirtMatR.opacity = 1; esc.skirtMatR.depthWrite = true;
  for (const m of esc.cladding) m.visible = true; esc.soffit.visible = true; esc.trussSides[1].visible = true;
  setProp(M.cladding, 'transparent', false); M.cladding.opacity = 1; M.cladding.depthWrite = true;
  for (const m of [...esc.deck, ...esc.glass, ...esc.handrail]) m.visible = true;
  env.nearBlock.visible = true; env.pitWallR.visible = true;
  for (const o of P.all) o.visible = false;
  for (const s of esc.sensors) { s.plunger.position.z = 0; s.cap.position.z = 0; s.bridge.position.y = 0; s.body.material.opacity = 1; setProp(s.body.material, 'transparent', false); s.body.material.depthWrite = true; }
  esc.setSignal(0, 0); esc.cableGlow.visible = false;
  for (const r of esc.relays) { r.armature.position.y = 0; }
  esc.relays[0].led.material.emissive.setHex(0x22ff44); M.ledRed.emissiveIntensity = 0;
  esc.setBrake(0); esc.cabinetDoor.visible = true;
  for (const m of [M.stepAlu, M.chain, M.rollerTyre, M.stainless, M.anodized, M.plasticGrey, M.yellow]) { m.emissive?.setHex(0x000000); }
  esc.skirtMatR.emissive.setHex(0x000000); esc.holderMat.emissive.setHex(0x000000);
  env.setShadowFocus(new THREE.Vector3(3, 2, 0), 9);
}

// ---- cross-dissolve compositing ----
const rtOpts = { type: THREE.HalfFloatType, samples: 4 };
let rtA = null, rtB = null;
const compMat = new THREE.ShaderMaterial({
  uniforms: { tA: { value: null }, tB: { value: null }, w: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
  fragmentShader: `uniform sampler2D tA; uniform sampler2D tB; uniform float w; varying vec2 vUv;
    void main(){ gl_FragColor = mix(texture2D(tA, vUv), texture2D(tB, vUv), w);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    }`,
  depthTest: false, depthWrite: false,
});
compMat.toneMapped = true;
const compScene = new THREE.Scene(); const compCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
compScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), compMat));

function setupScene(k, lt, t) {
  resetWorld();
  esc.update(Dat(t));
  scenes[k].apply(lt, t);
}
function prepareRender() {
  const sectionOn = clip.constant < 1e4;
  for (const m of sectionables) setProp(m, 'side', sectionOn ? THREE.DoubleSide : THREE.FrontSide);
  // near plane from the distance to what the camera looks at
  const dir = new THREE.Vector3(); camera.getWorldDirection(dir);
  const d = camera.userData.focusDist || 3;
  camera.near = Math.min(0.08, Math.max(0.003, d * 0.02)); camera.far = 120; camera.updateProjectionMatrix();
  esc.lod(camera.position);
}
function renderScene(k, target) {
  const sc = scenes[k];
  prepareRender();
  renderer.setRenderTarget(target);
  if (sc.render) sc.render(target);
  else { renderer.setViewport(0, 0, W * scale, H * scale); renderer.setScissorTest(false); renderer.clear(); renderer.render(scene, camera); }
  renderer.setRenderTarget(null);
}
function drawOverlay(k, lt, alpha) {
  const sc = scenes[k], data = SCENES[k];
  for (const [text, anchor, tIn, tOut] of data.labels) {
    const fin = Math.min(1, Math.max(0, (lt - tIn) / 0.35)), fout = Math.min(1, Math.max(0, (tOut - lt) / 0.3));
    const a = Math.min(fin, fout) * alpha;
    if (a <= 0) continue;
    const fn = sc.anchors && sc.anchors[anchor];
    if (!fn) continue;
    const opt = (sc.labelOpts && sc.labelOpts[anchor]) || {};
    overlay.callout(text, fn(lt), camera, a, { prog: (lt - tIn) / 0.7, ...opt });
  }
  // chapter chip on the first scene of each chapter
  const ch = CHAPTERS.find((c) => c.from === k + 1);
  if (ch && k > 0) { const a = Math.min(1, Math.max(0, (lt - 0.3) / 0.4)) * Math.min(1, Math.max(0, (3.8 - lt) / 0.5)); overlay.chip(ch.text, a * alpha); }
  if (sc.overlay) sc.overlay(lt, overlay, alpha);
}

function renderFrame(t) {
  t = Math.min(Math.max(t, 0), DURATION - 1e-6);
  overlay.clear();
  const k = Math.min(SCENES.length - 1, Math.floor(t / SCENE_LEN));
  const lt = t - k * SCENE_LEN;
  // nearest internal boundary for a centred dissolve
  let kb = null, w = 0;
  if (lt < XFADE / 2 && k > 0) { kb = k - 1; w = 0.5 + lt / XFADE; }
  else if (lt > SCENE_LEN - XFADE / 2 && k < SCENES.length - 1) { kb = k + 1; w = 0.5 - (SCENE_LEN - lt) / XFADE; }
  if (kb === null) {
    setupScene(k, lt, t); renderScene(k, null); drawOverlay(k, lt, 1);
    return;
  }
  // A = earlier scene, B = later scene; w = weight of B in both cases
  const kA = Math.min(k, kb), kB = Math.max(k, kb);
  if (!rtA) { rtA = new THREE.WebGLRenderTarget(W * scale, H * scale, rtOpts); rtB = new THREE.WebGLRenderTarget(W * scale, H * scale, rtOpts); }
  setupScene(kA, t - kA * SCENE_LEN, t); renderScene(kA, rtA); drawOverlay(kA, t - kA * SCENE_LEN, 1 - w);
  setupScene(kB, t - kB * SCENE_LEN, t); renderScene(kB, rtB); drawOverlay(kB, t - kB * SCENE_LEN, w);
  compMat.uniforms.tA.value = rtA.texture; compMat.uniforms.tB.value = rtB.texture; compMat.uniforms.w.value = w;
  renderer.setRenderTarget(null); renderer.setViewport(0, 0, W * scale, H * scale); renderer.setScissorTest(false);
  renderer.render(compScene, compCam);
}

// Re-timed playback (voice-synced cut): render scene kA at local time ltA, optionally dissolving into
// scene kB at ltB with weight w. Global time for the machine state is taken as kX*SCENE_LEN + ltX.
function renderPair(kA, ltA, kB = null, ltB = 0, w = 0) {
  overlay.clear();
  const tA = kA * SCENE_LEN + ltA;
  if (kB === null || w <= 0) { setupScene(kA, ltA, tA); renderScene(kA, null); drawOverlay(kA, ltA, 1); return; }
  if (!rtA) { rtA = new THREE.WebGLRenderTarget(W * scale, H * scale, rtOpts); rtB = new THREE.WebGLRenderTarget(W * scale, H * scale, rtOpts); }
  const tB = kB * SCENE_LEN + ltB;
  setupScene(kA, ltA, tA); renderScene(kA, rtA); drawOverlay(kA, ltA, 1 - w);
  setupScene(kB, ltB, tB); renderScene(kB, rtB); drawOverlay(kB, ltB, w);
  compMat.uniforms.tA.value = rtA.texture; compMat.uniforms.tB.value = rtB.texture; compMat.uniforms.w.value = w;
  renderer.setRenderTarget(null); renderer.setViewport(0, 0, W * scale, H * scale); renderer.setScissorTest(false);
  renderer.render(compScene, compCam);
}

// fonts must be ready before drawing Tamil text
const fontFaces = [
  new FontFace('Noto Sans Tamil', 'url(/node_modules/@fontsource/noto-sans-tamil/files/noto-sans-tamil-tamil-500-normal.woff2)', { weight: '500' }),
  new FontFace('Noto Sans Tamil', 'url(/node_modules/@fontsource/noto-sans-tamil/files/noto-sans-tamil-tamil-600-normal.woff2)', { weight: '600' }),
  new FontFace('Noto Sans Tamil', 'url(/node_modules/@fontsource/noto-sans-tamil/files/noto-sans-tamil-tamil-700-normal.woff2)', { weight: '700' }),
];
Promise.all(fontFaces.map((f) => f.load().then((ff) => document.fonts.add(ff)))).then(async () => {
  await document.fonts.ready;
  // warm-up: compile every program used by any scene
  if (!params.has('nowarm')) for (let k = 0; k < SCENES.length; k++) for (const lt of [1, 5, 9]) { setupScene(k, lt, k * SCENE_LEN + lt); renderScene(k, null); }
  window.renderFrame = renderFrame;
  window.renderPair = renderPair;
  window.DBG = { esc, camera, scene, renderer, M, P, env, renderScene, setupScene };
  window.DURATION = DURATION;
  window.READY = true;
  if (params.has('t')) renderFrame(Number(params.get('t')));
  if (params.has('play')) {
    let t0 = performance.now(), start = Number(params.get('play')) || 0;
    const loop = () => { renderFrame(start + (performance.now() - t0) / 1000); requestAnimationFrame(loop); }; loop();
  }
});
