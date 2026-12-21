import * as THREE from 'three';
import { buildOceanWorld } from './worlds/ocean.js';
import { buildLandWorld } from './worlds/land.js';
import { buildDeepWorld } from './worlds/deep.js';
import { buildLabWorld } from './worlds/lab.js';
import { SHOTS, CHAPTERS } from './shots.js';
import { clamp, smooth } from './lib/util.js';

const WIDTH = 1080, HEIGHT = 1920, XFADE = 0.5;
const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(1); renderer.setSize(WIDTH, HEIGHT, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
renderer.outputColorSpace = THREE.SRGBColorSpace;
const SAMPLES = Number(new URLSearchParams(location.search).get('msaa') ?? 4);
const EM = Number(new URLSearchParams(location.search).get('em') ?? 0.88);
const mkRT = (w = WIDTH, h = HEIGHT) => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: SAMPLES, colorSpace: THREE.LinearSRGBColorSpace });
const rtA = mkRT(), rtB = mkRT(), rtTop = mkRT(WIDTH, HEIGHT / 2), rtBot = mkRT(WIDTH, HEIGHT / 2);

// ---------- composite (cross-dissolve, split screen, grade, vignette, grain) ----------
const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const quadScene = new THREE.Scene();
const compMat = new THREE.ShaderMaterial({
  uniforms: { tA: { value: null }, tB: { value: null }, uMix: { value: 0 }, uExpA: { value: 1 }, uExpB: { value: 1 }, uTime: { value: 0 } },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
  fragmentShader: `uniform sampler2D tA, tB; uniform float uMix, uExpA, uExpB, uTime; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233)) + uTime*13.7) * 43758.5453); }
    void main(){
      vec3 a = min(texture2D(tA, vUv).rgb, vec3(200.0)) * uExpA; vec3 b = min(texture2D(tB, vUv).rgb, vec3(200.0)) * uExpB;
      vec3 c = mix(a, b, uMix);
      vec2 q = vUv - 0.5; q.x *= 0.5625; float vig = smoothstep(0.85, 0.25, length(q)); c *= mix(0.72, 1.0, vig);
      gl_FragColor = vec4(c, 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      { vec3 g = gl_FragColor.rgb; float l = dot(g, vec3(0.2126, 0.7152, 0.0722)); g = mix(vec3(l), g, 1.16);
        g = clamp(g, 0.0, 1.0); g = mix(g, g*g*(3.0-2.0*g), 0.18); gl_FragColor.rgb = g; }
      gl_FragColor.rgb += (h(vUv*1000.0) - 0.5) * 0.018;
    }`,
});
const splitMat = new THREE.ShaderMaterial({
  uniforms: { tTop: { value: null }, tBot: { value: null }, uExpT: { value: 1 }, uExpB: { value: 1 } },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
  fragmentShader: `uniform sampler2D tTop, tBot; uniform float uExpT, uExpB; varying vec2 vUv;
    void main(){ vec3 c = vUv.y > 0.5 ? texture2D(tTop, vec2(vUv.x, (vUv.y-0.5)*2.0)).rgb*uExpT : texture2D(tBot, vec2(vUv.x, vUv.y*2.0)).rgb*uExpB; gl_FragColor = vec4(c,1.0); }`,
  toneMapped: false,
});
const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), compMat); quad.frustumCulled = false; quadScene.add(quad);

// ---------- worlds ----------
const ctx = { renderer };
const T0 = performance.now();
const worlds = { ocean: buildOceanWorld(ctx), land: buildLandWorld(ctx), deep: buildDeepWorld(ctx), lab: buildLabWorld(ctx) };
console.log('worlds built in', ((performance.now() - T0) / 1000).toFixed(1), 's');

// ---------- sky/environment capture per (shot,world) ----------
const pmrem = new THREE.PMREMGenerator(renderer);
const envCache = new Map();
function ensureEnv(key, W) {
  if (!W.sky) return;
  let e = envCache.get(key);
  if (!e) {
    const rt = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    const cam = new THREE.CubeCamera(1, 40000, rt);
    const s = new THREE.Scene(); const parent = W.sky.sky.parent;
    s.add(W.sky.sky, W.sky.clouds);
    cam.position.set(0, 5, 0); cam.update(renderer, s);
    parent.add(W.sky.sky, W.sky.clouds);
    const env = pmrem.fromCubemap(rt.texture).texture;
    e = { cube: rt.texture, env }; envCache.set(key, e);
  }
  W.scene.environment = e.env;
  if (W.ocean) W.ocean.uniforms.uSky.value = e.cube;
  if (W.P.river) W.P.river.uniforms.uSky.value = e.cube;
  if (W.P.drops) W.P.drops.forEach(d => (d.material.uniforms.uSky.value = e.cube));
}

// ---------- timeline ----------
const TL = await (await fetch('timeline.json')).json();
const scenes = TL.scenes.map((s, i) => ({ ...s, shot: SHOTS[i] }));
function kwTime(sc, word, occ = 0) {
  let idx = -1, from = 0;
  for (let i = 0; i <= occ; i++) { idx = sc.text.indexOf(word, from); if (idx < 0) break; from = idx + 1; }
  if (idx < 0) { console.warn('keyword not found', sc.id, word); return 0.5; }
  const m = sc.charmap; let t = m[m.length - 1][1];
  for (let i = 1; i < m.length; i++) if (idx <= m[i][0]) { const [c0, t0] = m[i - 1], [c1, t1] = m[i]; t = t0 + (t1 - t0) * ((idx - c0) / Math.max(1, c1 - c0)); break; }
  return t - sc.start;
}

// ---------- overlay ----------
const ui = document.getElementById('ui'), svg = document.getElementById('lines');
const NS = 'http://www.w3.org/2000/svg';
const proj = new THREE.Vector3();
for (const sc of scenes) {
  const D = sc.end - sc.start;
  const S = { D, T: 0, kw: (w, o) => kwTime(sc, w, o) };
  sc.S = S;
  const items = sc.shot.ui ? sc.shot.ui(S) : [];
  const [n, name] = CHAPTERS[sc.shot.ch];
  items.unshift({ cls: 'chapter', at: 0, html: `<span class="n">${n}</span>${name}`, chapter: true });
  if (sc.shot.honest) items.push({ cls: 'honest', at: 0.5, html: sc.shot.honest });
  sc.items = items.map((it) => {
    const el = document.createElement('div');
    if (it.lbl) { el.className = `el lbl ${it.c || 'c1'}`; el.innerHTML = it.lbl + (it.sub ? `<small>${it.sub}</small>` : ''); }
    else { el.className = `el ${it.cls}`; el.innerHTML = it.html; }
    ui.appendChild(el);
    let line, dot;
    if (it.lbl) {
      line = document.createElementNS(NS, 'path'); line.setAttribute('fill', 'none'); line.setAttribute('stroke', 'rgba(255,255,255,0.92)'); line.setAttribute('stroke-width', '4'); line.setAttribute('stroke-linecap', 'round'); svg.appendChild(line);
      dot = document.createElementNS(NS, 'circle'); dot.setAttribute('r', '11'); dot.setAttribute('fill', '#fff'); dot.setAttribute('stroke', 'rgba(0,0,0,0.5)'); dot.setAttribute('stroke-width', '4'); svg.appendChild(dot);
    }
    return { ...it, el, line, dot };
  });
}
function chapterOf(i) { return scenes[i]?.shot.ch; }

function updateOverlay(t, renderInfo) {
  for (let i = 0; i < scenes.length; i++) {
    const sc = scenes[i]; const T = t - sc.start; const D = sc.end - sc.start;
    const active = t >= sc.start - XFADE && t < sc.end + XFADE;
    for (const it of sc.items) {
      let o = 0;
      if (active) {
        const at = it.at ?? 0; const until = it.until ?? D;
        o = clamp((T - at) / 0.35) * clamp((until - T) / 0.3);
        if (it.chapter) {
          // keep the chip steady while the chapter continues
          const sameBefore = chapterOf(i - 1) === sc.shot.ch, sameAfter = chapterOf(i + 1) === sc.shot.ch;
          o = (sameBefore ? (T >= 0 ? 1 : 0) : clamp(T / 0.35)) * (sameAfter ? (T < D ? 1 : 0) : clamp((D - T) / 0.3));
        } else if (it.cls === 'split-line') o = clamp(T / 0.3) * clamp((D - T) / 0.3);
        else o *= clamp((D + 0.0 - T) / 0.3) * clamp((T + 0.0) / 0.3 + 1);
      }
      const vis = o > 0.002;
      it.el.style.opacity = vis ? o.toFixed(3) : '0';
      if (it.step && vis) it.step(it.el, T);
      if (!it.lbl) {
        if (vis && !it.chapter && it.cls !== 'split-line') it.el.style.transform = `translateY(${((1 - smooth(clamp((T - (it.at ?? 0)) / 0.45))) * 24).toFixed(1)}px)`;
        continue;
      }
      if (!vis || !renderInfo[i]) { it.line.setAttribute('opacity', '0'); it.dot.setAttribute('opacity', '0'); continue; }
      const { W, cam } = renderInfo[i];
      const p = it.anchor(W); proj.copy(p).project(cam);
      if (proj.z > 1) { it.el.style.opacity = '0'; it.line.setAttribute('opacity', '0'); it.dot.setAttribute('opacity', '0'); continue; }
      const ax = (proj.x * 0.5 + 0.5) * WIDTH, ay = (-proj.y * 0.5 + 0.5) * HEIGHT;
      const bw = it.el.offsetWidth, bh = it.el.offsetHeight;
      let bx = it.side === 'left' ? Math.max(40, ax - 120 - bw * 0.5) : Math.min(WIDTH - 150 - bw, ax + 120 - bw * 0.5);
      bx = Math.min(Math.max(40, bx), WIDTH - 150 - bw);
      let by = clamp(ay + (it.dy ?? -220) - bh / 2, 330, 1420 - bh);
      it.el.style.left = bx + 'px'; it.el.style.top = by + 'px'; it.el.style.transform = 'none';
      const ex = clamp(ax, bx + 24, bx + bw - 24), ey = by + (ay < by ? 0 : bh);
      const grow = smooth(clamp((T - it.at) / 0.5));
      const mx = ex + (ax - ex) * grow, my = ey + (ay - ey) * grow;
      it.line.setAttribute('d', `M${ex.toFixed(1)},${ey.toFixed(1)} L${mx.toFixed(1)},${my.toFixed(1)}`);
      it.line.setAttribute('opacity', o.toFixed(3)); it.dot.setAttribute('cx', ax.toFixed(1)); it.dot.setAttribute('cy', ay.toFixed(1)); it.dot.setAttribute('opacity', (o * grow).toFixed(3));
    }
  }
}

// ---------- render one shot into a target ----------
function renderPart(part, W, key, T, D, S, target, aspect) {
  part.apply(W, T, D, S);
  ensureEnv(key, W);
  W.camera.aspect = aspect; W.camera.updateProjectionMatrix();
  W.update(T + 100);
  part.apply(W, T, D, S); // re-apply after update so camera-relative props are positioned with the final camera
  W.camera.updateMatrixWorld();
  renderer.setRenderTarget(target); renderer.render(W.scene, W.camera);
}
function renderShot(i, t, target) {
  const sc = scenes[i]; const T = t - sc.start; const D = sc.end - sc.start; sc.S.T = T;
  const sh = sc.shot;
  if (sh.world === 'split') {
    const Wt = worlds[sh.top.world], Wb = worlds[sh.bottom.world];
    renderPart(sh.top, Wt, `s${i}t`, T, D, sc.S, rtTop, WIDTH / (HEIGHT / 2));
    renderPart(sh.bottom, Wb, `s${i}b`, T, D, sc.S, rtBot, WIDTH / (HEIGHT / 2));
    splitMat.uniforms.tTop.value = rtTop.texture; splitMat.uniforms.tBot.value = rtBot.texture;
    quad.material = splitMat; renderer.setRenderTarget(target); renderer.render(quadScene, quadCam); quad.material = compMat;
    return { W: Wt, cam: Wt.camera.clone() };
  }
  const W = worlds[sh.world];
  renderPart(sh, W, `s${i}`, T, D, sc.S, target, WIDTH / HEIGHT);
  return { W, cam: W.camera.clone() };
}

function frame(t) {
  let i = scenes.findIndex(s => t >= s.start && t < s.end); if (i < 0) i = t < 0 ? 0 : scenes.length - 1;
  const sc = scenes[i];
  let j = -1, mix = 0;
  if (i + 1 < scenes.length && t > sc.end - XFADE / 2) { j = i + 1; mix = smooth((t - (sc.end - XFADE / 2)) / XFADE); }
  else if (i > 0 && t < sc.start + XFADE / 2) { j = i - 1; mix = smooth(((sc.start + XFADE / 2) - t) / XFADE); }
  const info = {};
  info[i] = renderShot(i, t, rtA);
  compMat.uniforms.tA.value = rtA.texture; compMat.uniforms.uExpA.value = (sc.shot.exposure ?? 1) * (sc.shot.world === 'ocean' || sc.shot.world === 'split' || sc.shot.env === 'clear' ? EM : 1);
  compMat.uniforms.uMix.value = 0;
  if (j >= 0 && mix > 0.001) {
    info[j] = renderShot(j, t, rtB);
    compMat.uniforms.tB.value = rtB.texture; compMat.uniforms.uExpB.value = scenes[j].shot.exposure ?? 1; compMat.uniforms.uMix.value = mix;
  } else compMat.uniforms.tB.value = rtA.texture;
  compMat.uniforms.uTime.value = t;
  renderer.setRenderTarget(null); renderer.render(quadScene, quadCam);
  updateOverlay(t, info);
}

await document.fonts.ready;
window.DURATION = TL.duration;
window.renderAt = (t) => { frame(t); return true; };
// warm-up: build every shot's environment & compile shaders
for (const s of scenes) frame(s.start + 0.6);
window.READY = true;
console.log('ready');
const qp = new URLSearchParams(location.search);
if (qp.has('t')) frame(Number(qp.get('t')));
if (qp.has('play')) { const st = performance.now(); const loop = () => { frame(((performance.now() - st) / 1000) % TL.duration); requestAnimationFrame(loop); }; loop(); }
