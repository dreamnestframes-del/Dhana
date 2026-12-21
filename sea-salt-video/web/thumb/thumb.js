// YouTube thumbnail: one still from the ocean world (beaker + salt heap on a sea rock) + overlay text.
import * as THREE from 'three';
import { buildOceanWorld } from '../worlds/ocean.js';

const qp = new URLSearchParams(location.search);
const num = (k, d) => (qp.has(k) ? Number(qp.get(k)) : d);
const vec = (k, d) => (qp.has(k) ? qp.get(k).split(',').map(Number) : d);
const WIDTH = num('w', 1280), HEIGHT = num('h', 720);
document.body.classList.add(WIDTH > HEIGHT ? 'wide' : 'tall');
document.documentElement.style.setProperty('--w', WIDTH + 'px'); document.documentElement.style.setProperty('--h', HEIGHT + 'px');

const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true });
const SS = num('ss', 2); // supersample the 3D render, the page scales it down
renderer.setPixelRatio(1); renderer.setSize(WIDTH * SS, HEIGHT * SS, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.outputColorSpace = THREE.SRGBColorSpace;
const rt = new THREE.WebGLRenderTarget(WIDTH * SS, HEIGHT * SS, { type: THREE.HalfFloatType, samples: 8, colorSpace: THREE.LinearSRGBColorSpace });

const W = buildOceanWorld({ renderer });
const MODE = qp.get('mode') ?? 'pile';
W.hideAll(); W.P.rockGroup.visible = MODE === 'beaker'; W.P.setHeap(1);
if (MODE === 'pile') {
  // a mountain of salt crystals rising from the sea (illustrative: all sea salt spread on land ≈ 150 m layer)
  const R = num('pr', 46), H = num('ph', 40), N = num('pn', 36000);
  const g = new THREE.Group(); g.position.set(...vec('pp', [46, 0, -190])); W.scene.add(g);
  let sd = 7; const rnd = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
  const Ra = (a) => R * (1 + 0.10 * Math.sin(2 * a + 0.5) + 0.05 * Math.sin(5 * a + 1.3) + 0.03 * Math.sin(11 * a));
  const hF = (r, a) => { const u = Math.min(1, r / Ra(a)); const base = H * Math.pow(1 - u, 1.05) * (1 - 0.18 * Math.pow(1 - u, 6));
    return base * (1 + 0.05 * Math.sin(3 * a + 1) + 0.04 * Math.sin(9 * a + r * 0.15)) + 1.1 * Math.sin(a * 17 + r * 0.4) * (1 - u) * u * 4; };
  // core surface built from the same height field (no gaps of a different colour)
  const NR = 70, NA = 180, posA = [], idx = [];
  for (let i = 0; i <= NR; i++) for (let j = 0; j <= NA; j++) { const a = j / NA * Math.PI * 2, rr = Ra(a) * (i / NR) * 1.03; posA.push(Math.cos(a) * rr, hF(rr, a) - 0.8, Math.sin(a) * rr); }
  for (let i = 0; i < NR; i++) for (let j = 0; j < NA; j++) { const k = i * (NA + 1) + j; idx.push(k, k + 1, k + NA + 1, k + 1, k + NA + 2, k + NA + 1); }
  const cg = new THREE.BufferGeometry(); cg.setAttribute('position', new THREE.Float32BufferAttribute(posA, 3)); cg.setIndex(idx); cg.computeVertexNormals();
  const coreMat = new THREE.MeshStandardMaterial({ color: 0xe9edf1, roughness: 0.55, envMapIntensity: num('envI', 0.9), side: THREE.DoubleSide });
  g.add(new THREE.Mesh(cg, coreMat));
  const salt = new THREE.MeshPhysicalMaterial({ color: 0xf4f7fa, roughness: 0.16, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.06, envMapIntensity: num('envI', 0.9) });
  const im = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), salt, N); const d = new THREE.Object3D();
  for (let i = 0; i < N; i++) {
    const a = rnd() * Math.PI * 2, r = Ra(a) * Math.sqrt(rnd()) * 1.02;
    d.position.set(Math.cos(a) * r, hF(r, a) - 0.5 + rnd() * 0.5, Math.sin(a) * r);
    d.rotation.set(rnd() * 6.3, rnd() * 6.3, rnd() * 6.3); const sc = 0.4 + rnd() * rnd() * 1.3; d.scale.set(sc, sc * (0.8 + rnd() * 0.4), sc);
    d.updateMatrix(); im.setMatrixAt(i, d.matrix);
  }
  g.add(im);
}
// close-up still: soften the rock's screen-derivative bump (it turns blocky this close)
W.P.rockGroup.traverse((o) => { const m = o.material; if (m && m.onBeforeCompile && m.vertexColors) { const f = m.onBeforeCompile;
  m.onBeforeCompile = (sh, r) => { f(sh, r); sh.uniforms.uRB.value *= num('bump', 0.25); }; m.customProgramCacheKey = () => 'thumbrock'; m.needsUpdate = true; } });
W.setSun(num('sunEl', 6), num('sunAz', 214), { sunI: num('sunI', 2.8), turbidity: num('turb', 6), rayleigh: num('ray', 2.0), mie: 0.005, sunColor: 0xffc690, hemi: num('hemi', 0.7) });
W.setClouds(num('clouds', 0.4), { lit: [2.0, 1.35, 0.8], shadow: [0.38, 0.32, 0.36] });
if (MODE === 'pile') W.setSea({ L: 55, steep: 0.6, wind: 70, scatter: 0x0a4048, spec: 60 });
else W.setSea({ L: 30, steep: 0.5, wind: 75, amp: 0.65, scatter: 0x0c5560, spec: 60, foam: 0.5 });

// env capture (same as the video renderer)
const pmrem = new THREE.PMREMGenerator(renderer);
const cubeRT = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
const cc = new THREE.CubeCamera(1, 40000, cubeRT); const s = new THREE.Scene(); const parent = W.sky.sky.parent;
s.add(W.sky.sky, W.sky.clouds); cc.position.set(0, 5, 0); cc.update(renderer, s); parent.add(W.sky.sky, W.sky.clouds);
W.scene.environment = pmrem.fromCubemap(cubeRT.texture).texture; W.ocean.uniforms.uSky.value = cubeRT.texture;

const cam = W.camera; cam.fov = num('fov', MODE === 'pile' ? (WIDTH > HEIGHT ? 40 : 62) : 32); cam.aspect = WIDTH / HEIGHT; cam.updateProjectionMatrix();
const pos = vec('pos', MODE === 'pile' ? (WIDTH > HEIGHT ? [0, 4.5, 0] : [20, 5, 0]) : [0.36, 1.25, -4.66]);
const tgt = vec('tgt', MODE === 'pile' ? (WIDTH > HEIGHT ? [12, 16, -190] : [42, 26, -190]) : [-0.3, 1.12, -5.45]);
cam.position.set(...pos); cam.lookAt(new THREE.Vector3(...tgt));
W.update(num('t', 4) + 100);
cam.position.set(...pos); cam.lookAt(new THREE.Vector3(...tgt)); cam.updateMatrixWorld();
renderer.setRenderTarget(rt); renderer.render(W.scene, cam);

// composite: exposure, vignette, punchy grade
const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); const qs = new THREE.Scene();
const mat = new THREE.ShaderMaterial({
  uniforms: { t: { value: rt.texture }, uExp: { value: num('exp', 0.5) }, uAsp: { value: WIDTH / HEIGHT } },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
  fragmentShader: `uniform sampler2D t; uniform float uExp, uAsp; varying vec2 vUv;
    void main(){ vec3 c = min(texture2D(t, vUv).rgb, vec3(200.0)) * uExp;
      vec2 q = vUv - 0.5; q.x *= uAsp; c *= mix(0.6, 1.0, smoothstep(0.95, 0.3, length(q)));
      gl_FragColor = vec4(c, 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      { vec3 g = gl_FragColor.rgb; float l = dot(g, vec3(0.2126, 0.7152, 0.0722)); g = clamp(mix(vec3(l), g, 1.3), 0.0, 1.0);
        g = mix(g, g*g*(3.0-2.0*g), 0.3); gl_FragColor.rgb = g; } }`,
});
qs.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat));
renderer.setRenderTarget(null); renderer.render(qs, quadCam);

// arrows from tags to the 3D objects
const project = (p) => { const v = new THREE.Vector3(...p).project(cam); return [(v.x * 0.5 + 0.5) * WIDTH, (-v.y * 0.5 + 0.5) * HEIGHT]; };
{ const e = document.querySelector('.t35'); e.innerHTML = e.dataset[MODE]; }
await document.fonts.ready;
const svg = document.getElementById('arrows'); svg.setAttribute('width', WIDTH); svg.setAttribute('height', HEIGHT);
const arrow = (el, p, color) => {
  const r = el.getBoundingClientRect(); const [ax, ay] = project(p);
  const sx = Math.min(Math.max(ax, r.left + 20), r.right - 20), sy = ay < r.top ? r.top : r.bottom;
  const ang = Math.atan2(ay - sy, ax - sx), L = 18;
  const tip = [ax - Math.cos(ang) * 8, ay - Math.sin(ang) * 8];
  svg.insertAdjacentHTML('beforeend',
    `<path d="M${sx},${sy} L${tip[0]},${tip[1]}" stroke="${color}" stroke-width="7" stroke-linecap="round" fill="none" filter="drop-shadow(0 2px 3px rgba(0,0,0,.6))"/>` +
    `<path d="M${tip[0]},${tip[1]} L${tip[0] - Math.cos(ang - 0.5) * L},${tip[1] - Math.sin(ang - 0.5) * L} L${tip[0] - Math.cos(ang + 0.5) * L},${tip[1] - Math.sin(ang + 0.5) * L} Z" fill="${color}"/>`);
};
const heapP = vec('heap', MODE === 'pile' ? [52, 24, -190] : [0.14, 1.09, -5.28]), beakP = vec('beak', [-0.1, 1.22, -5.25]);
const place = (el, p, dx, dy, minX = 0) => { const [x, y] = project(p); const w = el.offsetWidth, h = el.offsetHeight;
  el.style.left = Math.min(WIDTH - w - 16, Math.max(minX, x + dx - w / 2)) + 'px'; el.style.top = Math.min(HEIGHT - h - 16, Math.max(130, y + dy)) + 'px'; };
const wide = WIDTH > HEIGHT;
if (MODE === 'pile') { const e = document.querySelector('.t35'); e.style.right = num('tagR', 28) + 'px'; e.style.bottom = num('tagB', 64) + 'px'; }
else place(document.querySelector('.t35'), heapP, num('t35dx', 40), num('t35dy', wide ? 70 : 150), wide ? 760 : 0);
place(document.querySelector('.tlit'), beakP, num('tldx', 0), num('tldy', wide ? -150 : -330), wide ? 760 : 0);
arrow(document.querySelector('.t35'), heapP, '#ffd23f');
if (MODE === 'beaker') arrow(document.querySelector('.tlit'), beakP, '#ffffff'); else document.querySelector('.tlit').remove();
window.READY = true;
