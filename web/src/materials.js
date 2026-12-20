// Procedural, physically based materials. All textures are generated on a
// canvas from a seeded PRNG, so every render is identical frame to frame.
import * as THREE from 'three';
import { mulberry32 } from './util.js';

// One shared clipping plane per cutaway "slot". When a cutaway is inactive
// the plane is pushed far away (constant = 1e6) so shaders never recompile.
export const CLIP = {
  motorA: new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e6),
  motorB: new THREE.Plane(new THREE.Vector3(0, 0, -1), 1e6),
  sheave: new THREE.Plane(new THREE.Vector3(-1, 0, 0), 1e6),
  gov: new THREE.Plane(new THREE.Vector3(1, 0, 0), 1e6),
  safety: new THREE.Plane(new THREE.Vector3(0, 0, -1), 1e6),
  buffer: new THREE.Plane(new THREE.Vector3(0, 0, -1), 1e6),
  rope: new THREE.Plane(new THREE.Vector3(1, 0, 0), 1e6),
};

function canvas(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; }

function tex(c, { repeat = [1, 1], srgb = false, aniso = 8 } = {}) {
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(repeat[0], repeat[1]);
  t.anisotropy = aniso;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}

// value noise for organic variation
function noiseField(w, h, rnd, cells) {
  const g = [];
  for (let i = 0; i <= cells; i++) { g.push([]); for (let j = 0; j <= cells; j++) g[i].push(rnd()); }
  for (let i = 0; i <= cells; i++) g[i][cells] = g[i][0];
  for (let j = 0; j <= cells; j++) g[cells][j] = g[0][j];
  const out = new Float32Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const fx = (x / w) * cells, fy = (y / h) * cells;
    const ix = Math.floor(fx), iy = Math.floor(fy), tx = fx - ix, ty = fy - iy;
    const sx = tx * tx * (3 - 2 * tx), sy = ty * ty * (3 - 2 * ty);
    const a = g[iy][ix], b = g[iy][ix + 1], c = g[iy + 1][ix], d = g[iy + 1][ix + 1];
    out[y * w + x] = (a + (b - a) * sx) * (1 - sy) + (c + (d - c) * sx) * sy;
  }
  return out;
}
function fbm(w, h, seed, octaves = [4, 8, 16, 32], weights = [0.5, 0.25, 0.15, 0.1]) {
  const rnd = mulberry32(seed);
  const acc = new Float32Array(w * h);
  octaves.forEach((o, k) => { const n = noiseField(w, h, rnd, o); for (let i = 0; i < acc.length; i++) acc[i] += n[i] * weights[k]; });
  return acc;
}

// ---------- texture generators ----------
function brushedTextures(seed, base = 150) {
  const W = 512, H = 512, rnd = mulberry32(seed);
  const c = canvas(W, H), x = c.getContext('2d');
  x.fillStyle = `rgb(${base},${base},${base})`; x.fillRect(0, 0, W, H);
  for (let i = 0; i < 2600; i++) {
    const y = rnd() * H, l = 40 + rnd() * 400, x0 = rnd() * W, v = base + (rnd() - 0.5) * 70;
    x.strokeStyle = `rgba(${v | 0},${v | 0},${v | 0},${0.15 + rnd() * 0.35})`;
    x.lineWidth = 0.5 + rnd() * 1.2;
    x.beginPath(); x.moveTo(x0, y); x.lineTo(x0 + l, y + (rnd() - 0.5) * 1.5); x.stroke();
    x.beginPath(); x.moveTo(x0 - W, y); x.lineTo(x0 - W + l, y); x.stroke();
  }
  // rough map: streaks between 0.22 and 0.42
  const r = canvas(W, H), rx = r.getContext('2d');
  rx.drawImage(c, 0, 0);
  const id = rx.getImageData(0, 0, W, H);
  for (let i = 0; i < id.data.length; i += 4) { const v = 70 + (id.data[i] - base) * 0.8 + 20; id.data[i] = id.data[i + 1] = id.data[i + 2] = Math.max(40, Math.min(130, v)); }
  rx.putImageData(id, 0, 0);
  return { color: c, rough: r };
}

function concreteTextures(seed) {
  const W = 1024, H = 1024;
  const n = fbm(W, H, seed, [6, 14, 40, 110], [0.45, 0.25, 0.2, 0.1]);
  const rnd = mulberry32(seed + 7);
  const c = canvas(W, H), x = c.getContext('2d');
  const id = x.createImageData(W, H);
  for (let i = 0; i < W * H; i++) {
    const v = 112 + (n[i] - 0.5) * 60 + (rnd() - 0.5) * 14;
    id.data[i * 4] = v * 1.0; id.data[i * 4 + 1] = v * 0.985; id.data[i * 4 + 2] = v * 0.95; id.data[i * 4 + 3] = 255;
  }
  x.putImageData(id, 0, 0);
  // pores and small air holes typical of cast concrete
  for (let i = 0; i < 1800; i++) {
    const px = rnd() * W, py = rnd() * H, rr = 0.6 + rnd() * rnd() * 3.2;
    x.fillStyle = `rgba(40,38,36,${0.35 + rnd() * 0.4})`;
    x.beginPath(); x.arc(px, py, rr, 0, Math.PI * 2); x.fill();
  }
  // formwork panel joints + faint water stains
  x.strokeStyle = 'rgba(60,58,55,0.55)'; x.lineWidth = 2;
  x.beginPath(); x.moveTo(0, 2); x.lineTo(W, 2); x.moveTo(2, 0); x.lineTo(2, H); x.stroke();
  for (let i = 0; i < 14; i++) {
    const sx = rnd() * W; const g = x.createLinearGradient(sx, 0, sx, H * (0.3 + rnd() * 0.6));
    g.addColorStop(0, 'rgba(70,66,60,0.10)'); g.addColorStop(1, 'rgba(70,66,60,0)');
    x.fillStyle = g; x.fillRect(sx, 0, 6 + rnd() * 30, H);
  }
  const b = canvas(W, H), bx = b.getContext('2d'); const bd = bx.createImageData(W, H);
  for (let i = 0; i < W * H; i++) { const v = 128 + (n[i] - 0.5) * 120; bd.data[i * 4] = bd.data[i * 4 + 1] = bd.data[i * 4 + 2] = v; bd.data[i * 4 + 3] = 255; }
  bx.putImageData(bd, 0, 0); bx.drawImage(c, 0, 0, W, H); // pores show in bump too
  return { color: c, bump: b };
}

function paintTextures(seed, rgb) {
  const W = 256, H = 256; const n = fbm(W, H, seed, [8, 32, 64], [0.5, 0.3, 0.2]);
  const c = canvas(W, H), x = c.getContext('2d'); const id = x.createImageData(W, H);
  const r = canvas(W, H), rx = r.getContext('2d'); const rd = rx.createImageData(W, H);
  for (let i = 0; i < W * H; i++) {
    const k = 1 + (n[i] - 0.5) * 0.08;
    id.data[i * 4] = rgb[0] * k; id.data[i * 4 + 1] = rgb[1] * k; id.data[i * 4 + 2] = rgb[2] * k; id.data[i * 4 + 3] = 255;
    const rv = 110 + (n[i] - 0.5) * 70; rd.data[i * 4] = rd.data[i * 4 + 1] = rd.data[i * 4 + 2] = rv; rd.data[i * 4 + 3] = 255;
  }
  x.putImageData(id, 0, 0); rx.putImageData(rd, 0, 0);
  return { color: c, rough: r };
}

function ropeLayTexture() {
  // helical strand lay seen along a rope: diagonal valleys between strands
  const W = 64, H = 64, c = canvas(W, H), x = c.getContext('2d');
  x.fillStyle = '#7d7f82'; x.fillRect(0, 0, W, H);
  const strands = 8;
  for (let s = 0; s < strands * 2; s++) {
    for (let k = -1; k <= 1; k++) {
      const off = (s / strands) * W + k * W;
      const g = x.createLinearGradient(off, 0, off + W / strands, 0);
      g.addColorStop(0, 'rgba(25,25,26,0.95)'); g.addColorStop(0.18, 'rgba(110,112,115,0.2)');
      g.addColorStop(0.55, 'rgba(190,192,195,0.35)'); g.addColorStop(1, 'rgba(25,25,26,0.95)');
      x.save(); x.setTransform(1, 0, -1, 1, 0, 0); x.fillStyle = g; x.fillRect(off, 0, W / strands, H * 3); x.restore();
    }
  }
  return c;
}

function laminationTexture() {
  const W = 8, H = 256, c = canvas(W, H), x = c.getContext('2d');
  for (let y = 0; y < H; y++) { const v = y % 4 === 0 ? 40 : 78 + (y * 37 % 11); x.fillStyle = `rgb(${v},${v + 2},${v + 6})`; x.fillRect(0, y, W, 1); }
  return c;
}

function stoneTexture(seed) {
  const W = 1024, H = 1024; const n = fbm(W, H, seed, [3, 9, 27, 81], [0.5, 0.25, 0.15, 0.1]);
  const c = canvas(W, H), x = c.getContext('2d'); const id = x.createImageData(W, H);
  for (let i = 0; i < W * H; i++) {
    const v = n[i]; const vein = Math.pow(1 - Math.abs(Math.sin(v * 22)), 18);
    const base = 214 + (v - 0.5) * 30 - vein * 55;
    id.data[i * 4] = base; id.data[i * 4 + 1] = base * 0.975; id.data[i * 4 + 2] = base * 0.93; id.data[i * 4 + 3] = 255;
  }
  x.putImageData(id, 0, 0);
  x.strokeStyle = 'rgba(120,112,100,0.5)'; x.lineWidth = 2; x.strokeRect(0, 0, W, H);
  return c;
}

function treadTexture() {
  const W = 256, H = 256, c = canvas(W, H), x = c.getContext('2d');
  x.fillStyle = '#5d6064'; x.fillRect(0, 0, W, H);
  x.fillStyle = 'rgba(30,30,32,0.9)';
  for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) {
    x.save(); x.translate(i * 32 + 16, j * 32 + 16); x.rotate(((i + j) % 2) ? Math.PI / 4 : -Math.PI / 4);
    x.fillRect(-11, -2.5, 22, 5); x.restore();
  }
  return c;
}

// ---------- material factory ----------
export function makeMaterials(renderer) {
  const maxAniso = renderer.capabilities.getMaxAnisotropy();
  const A = Math.min(8, maxAniso);
  const M = {};
  const bt = brushedTextures(11, 150);
  const brushedColor = tex(bt.color, { repeat: [2, 2], srgb: true, aniso: A });
  const brushedRough = tex(bt.rough, { repeat: [2, 2], aniso: A });

  M.stainless = new THREE.MeshPhysicalMaterial({
    color: 0xb4b9be, map: brushedColor, metalness: 1.0, roughness: 0.42, roughnessMap: brushedRough,
    anisotropy: 0.35, envMapIntensity: 0.85,
  });
  M.stainlessDark = M.stainless.clone(); M.stainlessDark.color.set(0x8f9499);
  M.stainlessPolished = new THREE.MeshStandardMaterial({ color: 0xe4e6e8, metalness: 1, roughness: 0.16 });

  const ct = concreteTextures(5);
  M.concreteMap = tex(ct.color, { repeat: [1, 1], srgb: true, aniso: A });
  M.concreteBump = tex(ct.bump, { repeat: [1, 1], aniso: A });
  M.concrete = new THREE.MeshStandardMaterial({ color: 0xffffff, map: M.concreteMap, bumpMap: M.concreteBump, bumpScale: 1.2, roughness: 0.93, metalness: 0 });
  M.concreteFloor = new THREE.MeshStandardMaterial({ color: 0xb9bab4, map: M.concreteMap, bumpMap: M.concreteBump, bumpScale: 0.6, roughness: 0.8 });
  M.paintedFloor = new THREE.MeshStandardMaterial({ color: 0x8f9a92, map: M.concreteMap, roughness: 0.62, metalness: 0 });

  const railP = paintTextures(21, [70, 72, 76]);
  M.rail = new THREE.MeshStandardMaterial({ map: tex(railP.color, { srgb: true }), roughnessMap: tex(railP.rough), color: 0xffffff, metalness: 0.75, roughness: 0.55 });
  M.railBlade = new THREE.MeshStandardMaterial({ color: 0x9a9ea3, metalness: 1, roughness: 0.28 }); // machined, oiled running faces

  const machineP = paintTextures(31, [92, 98, 104]);
  M.machinePaint = new THREE.MeshStandardMaterial({ map: tex(machineP.color, { srgb: true }), roughnessMap: tex(machineP.rough), color: 0xffffff, metalness: 0.25, roughness: 0.5 });
  const darkP = paintTextures(41, [74, 78, 83]);
  M.darkPaint = new THREE.MeshStandardMaterial({ map: tex(darkP.color, { srgb: true }), roughnessMap: tex(darkP.rough), color: 0xffffff, metalness: 0.3, roughness: 0.55 });
  const yP = paintTextures(51, [196, 156, 38]);
  M.safetyYellow = new THREE.MeshStandardMaterial({ map: tex(yP.color, { srgb: true }), roughnessMap: tex(yP.rough), color: 0xffffff, metalness: 0.15, roughness: 0.55 });
  const rP = paintTextures(61, [150, 40, 34]);
  M.redPaint = new THREE.MeshStandardMaterial({ map: tex(rP.color, { srgb: true }), roughnessMap: tex(rP.rough), color: 0xffffff, metalness: 0.15, roughness: 0.5 });

  M.steel = new THREE.MeshStandardMaterial({ color: 0x8e9297, metalness: 1, roughness: 0.38 });
  M.steelDark = new THREE.MeshStandardMaterial({ color: 0x5a5e63, metalness: 1, roughness: 0.45 });
  M.machined = new THREE.MeshStandardMaterial({ color: 0xb4b8bd, metalness: 1, roughness: 0.22 });
  M.castIron = new THREE.MeshStandardMaterial({ color: 0x55585c, metalness: 0.85, roughness: 0.62 });
  M.zinc = new THREE.MeshStandardMaterial({ color: 0xaab0b6, metalness: 0.9, roughness: 0.42 });
  M.spring = new THREE.MeshStandardMaterial({ color: 0x3e4247, metalness: 0.9, roughness: 0.4 });
  M.copper = new THREE.MeshStandardMaterial({ color: 0xb8693c, metalness: 1, roughness: 0.33 });
  M.magnet = new THREE.MeshStandardMaterial({ color: 0x4a4d52, metalness: 0.85, roughness: 0.3 });
  M.lamination = new THREE.MeshStandardMaterial({ map: tex(laminationTexture(), { repeat: [24, 1], srgb: true }), metalness: 0.9, roughness: 0.42, color: 0xffffff });
  M.brakeLining = new THREE.MeshStandardMaterial({ color: 0x3b3430, metalness: 0, roughness: 0.95 });
  M.rubber = new THREE.MeshStandardMaterial({ color: 0x1d1e20, metalness: 0, roughness: 0.85 });
  M.polyurethane = new THREE.MeshStandardMaterial({ color: 0x2c2f33, metalness: 0, roughness: 0.6 });
  M.oil = new THREE.MeshPhysicalMaterial({ color: 0x8a5a12, metalness: 0, roughness: 0.15, transmission: 0, transparent: true, opacity: 0.88 });
  M.blackPlastic = new THREE.MeshStandardMaterial({ color: 0x18191b, metalness: 0, roughness: 0.5 });
  M.cabinet = new THREE.MeshStandardMaterial({ color: 0xc9ccc8, metalness: 0.2, roughness: 0.45 });

  const lay = ropeLayTexture();
  M.ropeLayTex = tex(lay, { repeat: [1, 40], srgb: true, aniso: A });
  const ropeBase = { color: 0xffffff, metalness: 0.92, roughness: 0.42 };
  M.ropeCar = new THREE.MeshStandardMaterial({ ...ropeBase, map: M.ropeLayTex.clone(), bumpMap: M.ropeLayTex.clone(), bumpScale: 2 });
  M.ropeCwt = new THREE.MeshStandardMaterial({ ...ropeBase, map: M.ropeLayTex.clone(), bumpMap: M.ropeLayTex.clone(), bumpScale: 2 });
  M.ropeStatic = new THREE.MeshStandardMaterial({ ...ropeBase, map: M.ropeLayTex.clone(), bumpMap: M.ropeLayTex.clone(), bumpScale: 2 });
  M.ropeCarUpper = new THREE.MeshStandardMaterial({ ...ropeBase, map: M.ropeLayTex.clone(), bumpMap: M.ropeLayTex.clone(), bumpScale: 2 });
  M.ropeGov = new THREE.MeshStandardMaterial({ ...ropeBase, map: M.ropeLayTex.clone(), bumpMap: M.ropeLayTex.clone(), bumpScale: 2 });
  M.ropeGovFree = new THREE.MeshStandardMaterial({ ...ropeBase, map: M.ropeLayTex.clone(), bumpMap: M.ropeLayTex.clone(), bumpScale: 2 });
  for (const k of ['ropeCar', 'ropeCarUpper', 'ropeCwt', 'ropeStatic', 'ropeGov', 'ropeGovFree']) { M[k].map.needsUpdate = true; M[k].bumpMap.needsUpdate = true; }
  M.wire = new THREE.MeshStandardMaterial({ color: 0xa7abb0, metalness: 1, roughness: 0.3 });
  M.wireInner = new THREE.MeshStandardMaterial({ color: 0x8d9196, metalness: 1, roughness: 0.34 });
  M.fiberCore = new THREE.MeshStandardMaterial({ color: 0x6e5a3e, metalness: 0, roughness: 0.95 });

  M.stone = new THREE.MeshStandardMaterial({ map: tex(stoneTexture(77), { repeat: [1, 1], srgb: true, aniso: A }), roughness: 0.18, metalness: 0 });
  M.wallPanel = new THREE.MeshStandardMaterial({ color: 0xd8d3c8, map: tex(stoneTexture(91), { repeat: [1, 1], srgb: true }), roughness: 0.4, metalness: 0 });
  M.ceiling = new THREE.MeshStandardMaterial({ color: 0xe8e8e4, roughness: 0.9 });
  M.tread = new THREE.MeshStandardMaterial({ map: tex(treadTexture(), { repeat: [4, 4], srgb: true }), metalness: 0.8, roughness: 0.5 });
  M.lightPanel = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff6e8, emissiveIntensity: 1.0, roughness: 0.6 });
  M.lampTube = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xf4f6ff, emissiveIntensity: 2.2 });
  M.buttonLit = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xffd9a0, emissiveIntensity: 1.2, metalness: 0.4, roughness: 0.3 });
  M.ghost = new THREE.MeshPhysicalMaterial({ color: 0xcfd8e2, metalness: 0, roughness: 0.5, transparent: true, opacity: 0.42, depthWrite: false });
  M.hardHat = new THREE.MeshStandardMaterial({ color: 0xe0b52a, roughness: 0.4, metalness: 0 });
  M.glassDark = new THREE.MeshStandardMaterial({ color: 0x0d0f12, roughness: 0.1, metalness: 0.2 });

  // Arrow / annotation helpers in 3D (motion arrows) - neutral white, not neon
  M.arrow3d = new THREE.MeshBasicMaterial({ color: 0xf2f2f0, transparent: true, opacity: 0.9, depthTest: false });

  return M;
}

// Attach a clipping plane to a material (once). Cutaways move the plane.
export function clipWith(mat, ...planes) {
  const m = mat.clone();
  m.clippingPlanes = planes;
  m.clipShadows = true;
  m.side = THREE.DoubleSide;
  return m;
}
