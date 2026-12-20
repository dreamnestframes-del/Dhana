// Physically based materials with procedural textures (generated on canvases, no external images).
import * as THREE from 'three';

function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

function canvasTex(w, h, draw, { repeat = [1, 1], srgb = false } = {}) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d'); draw(g, w, h);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...repeat);
  t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// brushed stainless: fine streaks along u (texture x)
function brushedRoughness(seed = 1) {
  return canvasTex(1024, 256, (g, w, h) => {
    const r = rng(seed); g.fillStyle = '#7a7a7a'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 2600; i++) {
      const y = r() * h, v = 90 + r() * 90 | 0, a = 0.05 + r() * 0.12;
      g.strokeStyle = `rgba(${v},${v},${v},${a})`; g.lineWidth = 0.5 + r() * 1.2;
      g.beginPath(); const x = r() * w; g.moveTo(x - 400, y); g.lineTo(x + 400, y + (r() - 0.5) * 1.5); g.stroke();
    }
  });
}

function noiseTex(seed, base, amp, size = 256) {
  return canvasTex(size, size, (g, w, h) => {
    const r = rng(seed); const id = g.createImageData(w, h);
    for (let i = 0; i < w * h; i++) { const v = base + (r() - 0.5) * amp; id.data[i * 4] = id.data[i * 4 + 1] = id.data[i * 4 + 2] = v; id.data[i * 4 + 3] = 255; }
    g.putImageData(id, 0, 0);
  });
}

function tileTex() {
  return canvasTex(1024, 1024, (g, w, h) => {
    const r = rng(7); const n = 4; const s = w / n;
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      const v = 196 + (r() - 0.5) * 14 | 0; g.fillStyle = `rgb(${v},${v - 3},${v - 8})`; g.fillRect(i * s, j * s, s, s);
      for (let k = 0; k < 220; k++) { const vv = v - 20 + r() * 30 | 0; g.fillStyle = `rgba(${vv},${vv - 4},${vv - 10},0.25)`; g.beginPath(); g.arc(i * s + r() * s, j * s + r() * s, r() * 6, 0, 7); g.fill(); }
    }
    g.strokeStyle = '#8d8a84'; g.lineWidth = 3;
    for (let i = 0; i <= n; i++) { g.beginPath(); g.moveTo(i * s, 0); g.lineTo(i * s, h); g.stroke(); g.beginPath(); g.moveTo(0, i * s); g.lineTo(w, i * s); g.stroke(); }
  }, { srgb: true });
}

function floorPlateNormal() {
  // anti-slip groove pattern for landing plates (height -> normal approximated by shading)
  return canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = 'rgb(128,128,255)'; g.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y += 16) { g.fillStyle = 'rgb(128,90,255)'; g.fillRect(0, y, w, 3); g.fillStyle = 'rgb(128,166,255)'; g.fillRect(0, y + 5, w, 3); }
  });
}

function fabricTex() {
  return canvasTex(256, 256, (g, w, h) => {
    const r = rng(11); g.fillStyle = '#2c3a52'; g.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y += 2) for (let x = 0; x < w; x += 2) {
      const v = (x + y) % 4 === 0 ? 18 : -10; const n = (r() - 0.5) * 16;
      g.fillStyle = `rgba(${60 + v + n | 0},${78 + v + n | 0},${110 + v + n | 0},0.55)`; g.fillRect(x, y, 2, 2);
    }
  }, { srgb: true });
}

function bristleAlpha() {
  // vertical streak mask for the far-LOD brush strip (u along brush, v across bristle length)
  return canvasTex(1024, 64, (g, w, h) => {
    const r = rng(5); g.fillStyle = '#000'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 4200; i++) {
      const x = r() * w, len = h * (0.8 + r() * 0.2), v = 150 + r() * 105 | 0;
      g.strokeStyle = `rgb(${v},${v},${v})`; g.lineWidth = 0.8 + r() * 0.6;
      g.beginPath(); g.moveTo(x, 0); g.lineTo(x + (r() - 0.5) * 3, len); g.stroke();
    }
  });
}

export function makeMaterials() {
  const brushedR = brushedRoughness(3);
  const brushedR2 = brushedRoughness(9);
  const M = {};

  M.stainless = new THREE.MeshPhysicalMaterial({
    color: 0xc9ccd0, metalness: 1.0, roughness: 0.32, roughnessMap: brushedR,
    anisotropy: 0.75, anisotropyRotation: 0, envMapIntensity: 1.0,
  });
  M.stainlessDark = new THREE.MeshPhysicalMaterial({ color: 0x9da1a6, metalness: 1, roughness: 0.42, roughnessMap: brushedR2, anisotropy: 0.6 });
  M.floorPlate = new THREE.MeshStandardMaterial({ color: 0xb9bcc0, metalness: 1, roughness: 0.38, normalMap: floorPlateNormal(), normalScale: new THREE.Vector2(0.6, 0.6) });
  M.floorPlate.normalMap.repeat.set(4, 4);
  M.stepAlu = new THREE.MeshStandardMaterial({ color: 0x8f9296, metalness: 0.9, roughness: 0.48, roughnessMap: noiseTex(2, 150, 60) });
  M.stepDark = new THREE.MeshStandardMaterial({ color: 0x3b3d40, metalness: 0.6, roughness: 0.55 });
  M.yellow = new THREE.MeshStandardMaterial({ color: 0xd9a910, metalness: 0.1, roughness: 0.5 });
  M.combYellow = new THREE.MeshStandardMaterial({ color: 0xc99a12, metalness: 0.3, roughness: 0.45 });
  M.anodized = new THREE.MeshStandardMaterial({ color: 0x55585c, metalness: 0.85, roughness: 0.35 });
  M.screw = new THREE.MeshStandardMaterial({ color: 0xb0b3b8, metalness: 1, roughness: 0.25 });
  M.bristle = new THREE.MeshStandardMaterial({ color: 0x141414, metalness: 0, roughness: 0.42 });
  M.bristleStrip = new THREE.MeshStandardMaterial({ color: 0x161616, roughness: 0.85, envMapIntensity: 0.2, alphaMap: bristleAlpha(), alphaTest: 0.14, side: THREE.DoubleSide });
  M.rubber = new THREE.MeshStandardMaterial({ color: 0x111214, roughness: 0.55, roughnessMap: noiseTex(4, 140, 50) });
  M.glass = new THREE.MeshPhysicalMaterial({ color: 0xdfeee8, metalness: 0, roughness: 0.04, transparent: true, opacity: 0.16, envMapIntensity: 1.4, depthWrite: false, side: THREE.DoubleSide });
  M.glassEdge = new THREE.MeshStandardMaterial({ color: 0x9fc4b8, roughness: 0.1, transparent: true, opacity: 0.55 });
  M.steel = new THREE.MeshStandardMaterial({ color: 0x6c7076, metalness: 0.85, roughness: 0.45 });
  M.steelDark = new THREE.MeshStandardMaterial({ color: 0x3e4247, metalness: 0.8, roughness: 0.5 });
  M.truss = new THREE.MeshStandardMaterial({ color: 0x5a5e5a, metalness: 0.5, roughness: 0.6 });
  M.chain = new THREE.MeshStandardMaterial({ color: 0x55595f, metalness: 0.95, roughness: 0.32 });
  M.rollerTyre = new THREE.MeshStandardMaterial({ color: 0x1d1f22, roughness: 0.6 });
  M.paintGrey = new THREE.MeshStandardMaterial({ color: 0x4c5560, metalness: 0.35, roughness: 0.5 });
  M.paintBlue = new THREE.MeshStandardMaterial({ color: 0x2f4a66, metalness: 0.3, roughness: 0.45 });
  M.cabinet = new THREE.MeshStandardMaterial({ color: 0xbfc3c4, metalness: 0.2, roughness: 0.55 });
  M.plasticBlack = new THREE.MeshStandardMaterial({ color: 0x1b1c1e, roughness: 0.5 });
  M.plasticGrey = new THREE.MeshStandardMaterial({ color: 0x7d8186, roughness: 0.5 });
  M.copper = new THREE.MeshStandardMaterial({ color: 0xb87333, metalness: 1, roughness: 0.3 });
  M.cable = new THREE.MeshStandardMaterial({ color: 0x2a2b2e, roughness: 0.5, emissive: 0x000000 });
  M.cladding = new THREE.MeshPhysicalMaterial({ color: 0xb4b8bc, metalness: 1, roughness: 0.3, roughnessMap: brushedR2, anisotropy: 0.6 });
  M.tile = new THREE.MeshStandardMaterial({ map: tileTex(), roughness: 0.18, metalness: 0.0 });
  M.tile.map.repeat.set(10, 10);
  M.wall = new THREE.MeshStandardMaterial({ color: 0xd8d4cc, roughness: 0.85 });
  M.slab = new THREE.MeshStandardMaterial({ color: 0xe6e3dd, roughness: 0.7 });
  M.ceiling = new THREE.MeshStandardMaterial({ color: 0xeeece8, roughness: 0.9 });
  M.lightPanel = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff4e6, emissiveIntensity: 2.2 });
  M.shopGlow = new THREE.MeshStandardMaterial({ color: 0x222222, emissive: 0xffe2b8, emissiveIntensity: 0.9, roughness: 0.2 });
  M.shopGlowCool = new THREE.MeshStandardMaterial({ color: 0x222222, emissive: 0xe4ecf2, emissiveIntensity: 0.8, roughness: 0.2 });
  M.column = new THREE.MeshStandardMaterial({ color: 0xe9e6e0, roughness: 0.4 });
  M.ghost = new THREE.MeshPhysicalMaterial({ color: 0xdfe7ef, metalness: 0, roughness: 0.25, transparent: true, opacity: 0.42, depthWrite: false, clearcoat: 1, clearcoatRoughness: 0.2 });
  M.ghostSole = new THREE.MeshPhysicalMaterial({ color: 0xb8c2cc, roughness: 0.5, transparent: true, opacity: 0.55, depthWrite: false });
  M.fabric = new THREE.MeshStandardMaterial({ map: fabricTex(), roughness: 0.95, side: THREE.DoubleSide });
  M.lace = new THREE.MeshStandardMaterial({ color: 0xe8e2d4, roughness: 0.9 });
  M.gauge = new THREE.MeshStandardMaterial({ color: 0xc8ccd2, metalness: 1, roughness: 0.22 });
  M.gaugeHandle = new THREE.MeshStandardMaterial({ color: 0x8a2b1e, roughness: 0.5 });
  M.arrowWhite = new THREE.MeshStandardMaterial({ color: 0xf2f2f2, emissive: 0x9a9a9a, roughness: 0.6, transparent: true });
  M.arrowAmber = new THREE.MeshStandardMaterial({ color: 0xe0a030, emissive: 0x6a4010, roughness: 0.6, transparent: true });
  M.dangerGlow = new THREE.MeshBasicMaterial({ color: 0xff3b2a, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
  M.highlight = new THREE.MeshBasicMaterial({ color: 0xffd76a, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
  M.signal = new THREE.MeshBasicMaterial({ color: 0xffc04a, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
  M.ledGreen = new THREE.MeshStandardMaterial({ color: 0x113311, emissive: 0x22ff44, emissiveIntensity: 1.5 });
  M.ledRed = new THREE.MeshStandardMaterial({ color: 0x331111, emissive: 0xff2a1a, emissiveIntensity: 0 });
  M.pcb = new THREE.MeshStandardMaterial({ color: 0x1e4d2b, roughness: 0.6 });
  M.motorPaint = new THREE.MeshStandardMaterial({ color: 0x35506b, metalness: 0.4, roughness: 0.45 });
  M.brakePad = new THREE.MeshStandardMaterial({ color: 0x3a3330, roughness: 0.9 });
  return M;
}

// Cutaway support: when a clipping plane removes part of a closed mesh, the inside (back faces)
// becomes visible. Paint those back faces a flat "section" colour so cuts read as solid.
export const SECTION_COLOR = new THREE.Color(0x9a5a44);
export function makeSectionable(mat) {
  mat.side = THREE.DoubleSide;
  const prev = mat.onBeforeCompile; const prevKey = mat.customProgramCacheKey ? mat.customProgramCacheKey() : '';
  mat.onBeforeCompile = (sh, r) => {
    if (prev) prev.call(mat, sh, r);
    sh.uniforms.uSection = { value: SECTION_COLOR };
    sh.fragmentShader = 'uniform vec3 uSection;\n' + sh.fragmentShader.replace(
      '#include <dithering_fragment>',
      '#include <dithering_fragment>\n if(!gl_FrontFacing){ gl_FragColor = vec4(uSection * 0.85, 1.0); }'
    );
  };
  mat.customProgramCacheKey = () => prevKey + '|sectionable';
  mat.needsUpdate = true;
  return mat;
}
