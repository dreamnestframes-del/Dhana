// Renderer + deterministic timeline playback. window.seek(t) renders the exact
// frame for time t (seconds); used both for live preview and frame export.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { makeMaterials } from './materials.js';
import { buildWorld, D } from './world.js';
import { buildTimeline } from './shots.js';
import { drawOverlay, drawVignette } from './overlay.js';

const W = 1080, H = 1920;
const params = new URLSearchParams(location.search);
const scale = parseFloat(params.get('scale') || '1');

const glCanvas = document.getElementById('gl');
const compCanvas = document.getElementById('comp');
const ovCanvas = document.getElementById('ov');
for (const c of [compCanvas, ovCanvas]) { c.width = W; c.height = H; }
const comp = compCanvas.getContext('2d');
const ov = ovCanvas.getContext('2d');

const renderer = new THREE.WebGLRenderer({ canvas: glCanvas, antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(1);
renderer.setSize(W * scale, H * scale, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.localClippingEnabled = true;

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.background = new THREE.Color(0x15171a);
scene.fog = new THREE.Fog(0x15171a, 30, 90);

const camera = new THREE.PerspectiveCamera(40, W / H, 0.02, 400);

// lights
const hemi = new THREE.HemisphereLight(0xdfe5ec, 0x3c3935, 0.55); scene.add(hemi);
const key = new THREE.DirectionalLight(0xfff3e4, 2.4);
key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0004; key.shadow.normalBias = 0.02;
scene.add(key); scene.add(key.target);
const fill = new THREE.DirectionalLight(0xdbe6f5, 0.6); scene.add(fill); scene.add(fill.target);
const practical = new THREE.PointLight(0xffefd8, 0, 12, 1.6); scene.add(practical);
const carLight = new THREE.PointLight(0xfff1dc, 0, 5, 1.5);
const flash = new THREE.SpotLight(0xfff2dc, 0, 6, 0.3, 0.6, 1.5); scene.add(flash); scene.add(flash.target);

let world, timeline, M;

async function init() {
  await document.fonts.load('600 30px "Inter"');
  await document.fonts.load('600 30px "Noto Sans Tamil"', 'லிஃப்ட்');
  await document.fonts.load('700 30px "Noto Sans Tamil"', 'லிஃப்ட்');
  await document.fonts.load('500 30px "Noto Sans Tamil"', 'லிஃப்ட்');
  await document.fonts.ready;
  M = makeMaterials(renderer);
  world = buildWorld(scene, M);
  world.car.add(carLight); carLight.position.set(0, 2.0, 0.2);
  // optional voice-synced scene durations (written by tools/sync_voice.py)
  let sceneDur = null;
  if (!params.has('natural')) {
    try { const r = await fetch('../script/voice_timing.json', { cache: 'no-store' }); if (r.ok) { const j = await r.json(); sceneDur = { sceneDur: j.sceneDur, sceneWarp: j.sceneWarp }; } } catch (e) { /* none yet */ }
  }
  timeline = buildTimeline(world, D, sceneDur);
  window.VOICE_SYNCED = !!sceneDur;
  // walls should not block the key light (cutaway lighting); they still receive shadows
  for (const o of [world.wallBack, world.wallLeft, world.wallRight, world.mrWallBack, world.mrWallLeft, world.mrWallRight, world.mrWallFront, world.mrCeil]) o.castShadow = false;
  world.wallFront.traverse((o) => { if (o.isMesh && o.geometry.parameters?.height > 3) o.castShadow = false; });
  window.TOTAL = timeline.total;
  window.READY = true;
  if (!params.has('export')) startPreview();
}

function applyShot(shot, lt) {
  const S = timeline.defaults();
  shot.apply(lt, S);
  world.update(S);
  const c = S.cam;
  camera.position.fromArray(c.pos); camera.lookAt(c.tgt[0], c.tgt[1], c.tgt[2]); camera.fov = c.fov ?? 40;
  if (c.roll) camera.rotateZ(c.roll);
  camera.updateProjectionMatrix();
  // lighting rig follows the camera target
  const L = S.light;
  const tgt = new THREE.Vector3().fromArray(L.target || c.tgt);
  const kd = new THREE.Vector3().fromArray(L.keyDir).normalize();
  key.position.copy(tgt).addScaledVector(kd, 25); key.target.position.copy(tgt);
  key.intensity = L.key; key.color.set(L.keyColor ?? 0xfff3e4);
  const ss = L.shadowSize ?? 6; const sc = key.shadow.camera;
  sc.left = -ss; sc.right = ss; sc.top = ss; sc.bottom = -ss; sc.near = 1; sc.far = 60; sc.updateProjectionMatrix();
  const fd = new THREE.Vector3().fromArray(L.fillDir || [0.8, 0.3, -0.4]).normalize();
  fill.position.copy(tgt).addScaledVector(fd, 20); fill.target.position.copy(tgt); fill.intensity = L.fill ?? 0.6;
  hemi.intensity = L.hemi ?? 0.55;
  scene.environmentIntensity = L.env ?? 0.55;
  if (L.practical) { practical.position.fromArray(L.practical.pos); practical.intensity = L.practical.i; practical.distance = L.practical.d ?? 12; }
  else practical.intensity = 0;
  carLight.intensity = S.carLight ?? 0;
  if (S.beam) { flash.position.fromArray(S.beam.from); flash.target.position.fromArray(S.beam.to); flash.intensity = 6; } else flash.intensity = 0;
  scene.fog.near = L.fog?.[0] ?? 30; scene.fog.far = L.fog?.[1] ?? 90;
  scene.background.set(L.bg ?? 0x15171a); scene.fog.color.set(L.bg ?? 0x15171a);
  renderer.toneMappingExposure = L.exposure ?? 1.0;
  renderer.render(scene, camera);
  return S;
}

function locate(t) {
  const shots = timeline.shots;
  let i = shots.findIndex((s) => t < s.t1);
  if (i < 0) i = shots.length - 1;
  return i;
}

// Render a frame at time t. During a dissolve the outgoing shot is rendered
// first, copied to the comp canvas, then the incoming shot renders beneath it.
function seek(t) {
  const shots = timeline.shots;
  const i = locate(t);
  const s = shots[i], next = shots[i + 1], prev = shots[i - 1];
  comp.clearRect(0, 0, W, H); ov.clearRect(0, 0, W, H);
  // outgoing X, incoming Y, weight of Y
  let X = null, Y = s, wY = 1;
  if (next && !next.cut) { const d = next.dissolve ?? 0.5; if (t > s.t1 - d / 2) { X = s; Y = next; wY = (t - (s.t1 - d / 2)) / d; } }
  if (!X && prev && !s.cut) { const d = s.dissolve ?? 0.5; if (t < s.t0 + d / 2) { X = prev; Y = s; wY = 0.5 + (t - s.t0) / d; } }
  wY = Math.min(1, Math.max(0, wY));
  wY = wY * wY * (3 - 2 * wY);
  if (X) {
    const SX = applyShot(X, t - X.t0);
    comp.drawImage(glCanvas, 0, 0, W, H);
    drawOverlay(comp, SX.overlay, camera, world.anchors, W, H, 1);
    drawVignette(comp, W, H);
    compCanvas.style.opacity = String(1 - wY);
  } else compCanvas.style.opacity = '0';
  const SY = applyShot(Y, t - Y.t0);
  drawVignette(ov, W, H);
  drawOverlay(ov, SY.overlay, camera, world.anchors, W, H, 1);
  ovCanvas.style.opacity = String(X ? wY : 1);
  window.CURRENT = { t, shot: s.name, scene: s.scene };
}

// Flatten into one canvas (for export via toDataURL as a fallback path)
window.seek = (t) => { seek(t); return true; };
window.getTimeline = () => timeline.shots.map((s) => ({ name: s.name, scene: s.scene, t0: s.t0, t1: s.t1 }));
window.getAudioPlan = () => timeline.audioPlan();

function startPreview() {
  const ui = document.getElementById('ui');
  ui.style.display = 'block';
  const slider = document.getElementById('slider'), label = document.getElementById('time');
  slider.max = String(timeline.total);
  let playing = params.has('play'), t0 = performance.now(), tBase = parseFloat(params.get('t') || '0');
  slider.value = String(tBase);
  document.getElementById('play').onclick = () => { playing = !playing; t0 = performance.now(); tBase = parseFloat(slider.value); };
  slider.oninput = () => { tBase = parseFloat(slider.value); t0 = performance.now(); if (!playing) seek(tBase); };
  function loop() {
    if (playing) { const t = (tBase + (performance.now() - t0) / 1000) % timeline.total; slider.value = String(t); seek(t); }
    label.textContent = `${parseFloat(slider.value).toFixed(2)}s  ${window.CURRENT?.shot || ''}`;
    requestAnimationFrame(loop);
  }
  seek(tBase); loop();
}

init().catch((e) => { console.error(e); window.INIT_ERROR = String(e.stack || e); });
