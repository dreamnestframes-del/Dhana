import * as THREE from 'three';
import { makeSky, setSun, makeOcean, makeWaves } from '../lib/env.js';
import { makeRock, makeRain, makeIon, makeCO2, dropMaterial, makeCloudMass, SOFT } from '../lib/props.js';
import { rng, fbm2, ridged2, clamp, smooth, lerp, noise2 } from '../lib/util.js';

const SIZE = 3600, SEG = 340;

export function buildLandWorld(ctx) {
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(55, 1080 / 1920, 0.05, 30000);
  const sky = makeSky(); scene.add(sky.sky, sky.clouds);
  const sun = new THREE.DirectionalLight(0xffffff, 3); scene.add(sun, sun.target);
  const hemi = new THREE.HemisphereLight(0xcfe6ff, 0x2a2a20, 0.8); scene.add(hemi);
  scene.fog = new THREE.FogExp2(0xaab4c0, 0.00035);
  const P = {};

  // ---------------- river path
  const ctrl = [[-260, -1500], [-120, -1150], [-210, -850], [-40, -560], [-120, -260], [40, 20], [-30, 300], [60, 560], [40, 900]].map(([x, z]) => new THREE.Vector3(x, 0, z));
  const path = new THREE.CatmullRomCurve3(ctrl);
  const NS = 400; const samples = path.getSpacedPoints(NS);
  const bedAt = (s) => 190 * Math.pow(1 - s, 1.6) - 3;
  function nearest(x, z) {
    let best = 1e9, bi = 0;
    for (let i = 0; i <= NS; i += 2) { const p = samples[i]; const d = (p.x - x) ** 2 + (p.z - z) ** 2; if (d < best) { best = d; bi = i; } }
    for (let i = Math.max(0, bi - 3); i <= Math.min(NS, bi + 3); i++) { const p = samples[i]; const d = (p.x - x) ** 2 + (p.z - z) ** 2; if (d < best) { best = d; bi = i; } }
    return { d: Math.sqrt(best), s: bi / NS };
  }
  const smin = (a, b, k) => { const h = clamp(0.5 + 0.5 * (b - a) / k); return lerp(b, a, h) - k * h * (1 - h); };
  function height(x, z) {
    const mount = smooth((300 - z) / 1300);
    const ridge = ridged2(x / 650 + 7, z / 650 - 3, 6);
    let h = mount * (ridge * 640 + 60) + fbm2(x / 300, z / 300, 4) * 45 + 40 * mount + 25;
    h -= smooth((z - 420) / 420) * 140;
    const { d, s } = nearest(x, z);
    const carve = bedAt(s) + 0.0035 * d * d + Math.max(0, d - 14) * 0.25;
    if (d < 14) h = Math.min(h, bedAt(s) - 1.5 + d * 0.02); else h = smin(h, carve, 30);
    return h;
  }
  P.height = height; P.path = path; P.bedAt = bedAt;

  // ---------------- terrain mesh
  const geo = new THREE.PlaneGeometry(SIZE, SIZE, SEG, SEG); geo.rotateX(-Math.PI / 2);
  const pa = geo.attributes.position;
  for (let i = 0; i < pa.count; i++) pa.setY(i, height(pa.getX(i), pa.getZ(i)));
  geo.computeVertexNormals();
  const na = geo.attributes.normal; const col = new Float32Array(pa.count * 3);
  for (let i = 0; i < pa.count; i++) {
    const x = pa.getX(i), y = pa.getY(i), z = pa.getZ(i), ny = na.getY(i);
    const n1 = fbm2(x / 60, z / 60, 3) * 0.5 + 0.5;
    const grass = [0.13 + n1 * 0.06, 0.2 + n1 * 0.07, 0.07 + n1 * 0.03];
    const rockc = [0.3 + n1 * 0.1, 0.28 + n1 * 0.08, 0.25 + n1 * 0.07];
    const sand = [0.55, 0.5, 0.4];
    const snow = [0.85, 0.87, 0.9];
    const slope = clamp((0.86 - ny) / 0.14);
    let c = grass.map((g, k) => lerp(g, rockc[k], slope));
    c = c.map((g, k) => lerp(g, rockc[k] * 0.9, smooth((y - 380) / 120)));
    c = c.map((g, k) => lerp(g, snow[k], smooth((y - 560) / 80) * (1 - slope * 0.7)));
    c = c.map((g, k) => lerp(g, sand[k], smooth((8 - y) / 6)));
    col.set(c, i * 3);
  }
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  const terrainMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, metalness: 0 });
  const terrain = new THREE.Mesh(geo, terrainMat); scene.add(terrain);
  P.terrainMat = terrainMat;

  // ---------------- trees
  const r = rng(5);
  const treeGeo = new THREE.ConeGeometry(3.2, 12, 6); treeGeo.translate(0, 6, 0);
  const trees = new THREE.InstancedMesh(treeGeo, new THREE.MeshStandardMaterial({ color: 0x1f3a1c, roughness: 1 }), 5000);
  const dm = new THREE.Object3D(); let nt = 0;
  for (let k = 0; k < 40000 && nt < 5000; k++) {
    const x = (r() - 0.5) * SIZE * 0.8, z = (r() - 0.5) * SIZE * 0.8; const y = height(x, z);
    if (y < 12 || y > 420) continue;
    const e = 2; const sl = Math.abs(height(x + e, z) - y) + Math.abs(height(x, z + e) - y); if (sl > 2.2) continue;
    if (fbm2(x / 200, z / 200, 2) < -0.05) continue;
    const { d } = nearest(x, z); if (d < 26) continue;
    dm.position.set(x, y - 0.5, z); dm.scale.setScalar(0.6 + r() * 0.9); dm.rotation.y = r() * 6; dm.updateMatrix(); trees.setMatrixAt(nt++, dm.matrix);
  }
  trees.count = nt; scene.add(trees);

  // ---------------- ocean + river water
  const ocean = makeOcean(); scene.add(ocean.mesh);
  const river = makeOcean();
  {
    const W = 26, pts = path.getSpacedPoints(600); const pos = [], idx = [];
    for (let i = 0; i < pts.length; i++) {
      const s = i / (pts.length - 1); const p = pts[i]; const t = path.getTangentAt(s); const nrm = new THREE.Vector3(-t.z, 0, t.x).normalize();
      const y = Math.max(bedAt(s) + 0.6, 0.15);
      const a = p.clone().addScaledVector(nrm, W / 2), b = p.clone().addScaledVector(nrm, -W / 2);
      pos.push(a.x, y, a.z, b.x, y, b.z);
      if (i) { const k = i * 2; idx.push(k - 2, k - 1, k, k - 1, k + 1, k); }
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
    river.mesh.geometry = g; river.mesh.position.set(0, 0, 0);
    const u = river.uniforms; u.uAmp.value = 0; u.uDeep.value.set(0x081410); u.uScatter.value.set(0x1f4a3a); u.uFoamAmt.value = 0; u.uDetail.value = 0.9; u.uFlow.value.set(0, 3.0); u.uFogDensity.value = 0.0003; river.mat.side = THREE.DoubleSide;
    scene.add(river.mesh);
  }
  P.river = river;

  // ---------------- rain
  const rain = makeRain(14000, new THREE.Vector3(70, 50, 70), 1.0, 14); scene.add(rain.obj); P.rain = rain;

  // ---------------- boulder (shot 8)
  const bs = 0.2; const bp = path.getPointAt(bs); const bt = path.getTangentAt(bs); const bn = new THREE.Vector3(-bt.z, 0, bt.x).normalize();
  const bpos = bp.clone().addScaledVector(bn, 44); bpos.y = height(bpos.x, bpos.z);
  const boulder = makeRock({ radius: 3.4, detail: 6, seed: 13, flat: 0.62, colA: [0.27, 0.25, 0.23], colB: [0.1, 0.095, 0.09], rough: 0.5 });
  boulder.position.copy(bpos).add(new THREE.Vector3(0, 0.9, 0)); scene.add(boulder);
  const smalls = [];
  for (let i = 0; i < 14; i++) {
    const rk = makeRock({ radius: 0.4 + r() * 0.9, detail: 4, seed: 30 + i, flat: 0.6, rough: 0.55 });
    const a = r() * 6.28, d = 4.5 + r() * 9; const x = bpos.x + Math.cos(a) * d, z = bpos.z + Math.sin(a) * d;
    rk.position.set(x, height(x, z) + 0.15, z); rk.rotation.y = r() * 6; scene.add(rk); smalls.push(rk);
  }
  P.boulder = boulder; P.bpos = bpos;
  // ions leaving the boulder
  const ionSyms = ['Na⁺', 'Ca²⁺', 'Mg²⁺', 'K⁺'];
  const ions = []; const ionG = new THREE.Group(); scene.add(ionG);
  const bgeo = boulder.geometry.attributes.position;
  for (let i = 0; i < 18; i++) {
    const ion = makeIon(ionSyms[i % 4], 0.16);
    // pick an upward-ish facing vertex on the boulder
    let v = new THREE.Vector3();
    for (let k = 0; k < 50; k++) { const j = Math.floor(r() * bgeo.count); v.fromBufferAttribute(bgeo, j); if (v.y > 0.6 && Math.abs(v.z) > 0.4 && v.z > 0) break; }
    ion.userData.start = v.clone().add(boulder.position); ion.userData.dir = v.clone().setY(0).normalize(); ion.userData.t0 = i / 18; ion.userData.k = r();
    ions.push(ion); ionG.add(ion);
  }
  P.ions = ions; P.ionG = ionG;
  // rivulet glints on the boulder (thin running water) -> splashes
  const splashMat = new THREE.SpriteMaterial({ map: SOFT(), color: 0xdfefff, transparent: true, opacity: 0, depthWrite: false });
  const splashes = []; for (let i = 0; i < 60; i++) { const s = new THREE.Sprite(splashMat.clone()); scene.add(s); let v = new THREE.Vector3(); for (let k = 0; k < 40; k++) { v.fromBufferAttribute(bgeo, Math.floor(r() * bgeo.count)); if (v.y > 0.5) break; } s.userData = { p: v.add(boulder.position), o: r() }; splashes.push(s); }
  P.splashes = splashes;

  // ---------------- drops & CO2 for shots 5/6 (placed in front of camera by the shot)
  const dropG = new THREE.Group(); scene.add(dropG);
  const drops = [];
  for (let i = 0; i < 7; i++) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(0.11, 48, 32), dropMaterial(null));
    m.scale.set(1, 1.12, 1); m.userData = { x: (i % 2 ? 1 : -1) * (0.25 + r() * 0.7), z: -r() * 2.2, ph: r(), sp: 0.12 + r() * 0.06 };
    drops.push(m); dropG.add(m);
  }
  const mols = [];
  for (let i = 0; i < 12; i++) { const m = makeCO2(0.75); m.userData = { a: r() * 6.28, b: r(), c: r(), target: i % drops.length }; mols.push(m); dropG.add(m); }
  P.dropG = dropG; P.drops = drops; P.mols = mols;

  // low cloud puffs near camera for the in-cloud shot
  const near = makeCloudMass(18, 25, 7, 0x8a9099); dropG.add(near); near.position.set(0, 8, -40); P.nearCloud = near;

  // ---------------- river ions (shot 9/10)
  const ri = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 16, 10), new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xffffff, emissiveIntensity: 1.2, vertexColors: false }), 260);
  const riData = []; const ionCols = ['#b98cff', '#f2f2f2', '#5ee0ff', '#ffb347', '#6dff9a'].map(c => new THREE.Color(c));
  for (let i = 0; i < 260; i++) { riData.push({ s0: r(), off: (r() - 0.5) * 16, v: 0.012 + r() * 0.006, h: r() }); ri.setColorAt(i, ionCols[i % 5]); }
  scene.add(ri); P.riverIons = ri;
  P.updateRiverIons = (t, size = 1.1, sMin = 0, sMax = 1) => {
    for (let i = 0; i < 260; i++) {
      const d = riData[i]; let s = (d.s0 + t * d.v) % 1; s = sMin + s * (sMax - sMin);
      const p = path.getPointAt(s); const tg = path.getTangentAt(s); const nrm = new THREE.Vector3(-tg.z, 0, tg.x).normalize();
      p.addScaledVector(nrm, d.off * (s > 0.93 ? 1 + (s - 0.93) * 30 : 1)); p.y = Math.max(bedAt(s) + 0.6, 0.15) + 0.6 + d.h * 0.8;
      dm.position.copy(p); dm.scale.setScalar(size); dm.rotation.set(0, 0, 0); dm.updateMatrix(); ri.setMatrixAt(i, dm.matrix);
    }
    ri.instanceMatrix.needsUpdate = true;
  };

  const W = {
    name: 'land', scene, camera, sky, ocean, sun, hemi, P,
    setSun(elev, az, o = {}) {
      const s = setSun(sky, elev, az, o);
      sun.position.copy(s).multiplyScalar(1000); sun.intensity = o.sunI ?? 3; sun.color.set(o.sunColor ?? 0xfff2df);
      hemi.intensity = o.hemi ?? 0.8; hemi.color.set(o.hemiSky ?? 0xcfe6ff);
      [ocean, river].forEach(w => { w.uniforms.uSunDir.value.copy(s); w.uniforms.uSunColor.value.set(o.sunColor ?? 0xfff2df); w.uniforms.uSunSpec.value = o.spec ?? 40; });
      return s;
    },
    setClouds(cov, o = {}) {
      const u = sky.cloudMat.uniforms; u.uCoverage.value = cov; u.uLit.value.setRGB(...(o.lit ?? [1.6, 1.55, 1.5])); u.uShadow.value.setRGB(...(o.shadow ?? [0.45, 0.5, 0.6]));
    },
    setFog(c, d) { scene.fog.color.set(c); scene.fog.density = d; },
    hideAll() { [rain.obj, ionG, dropG, ri].forEach(o => (o.visible = false)); splashes.forEach(s => (s.visible = false)); },
    update(t) {
      ocean.uniforms.uTime.value = t; river.uniforms.uTime.value = t; sky.cloudMat.uniforms.uTime.value = t;
      ocean.uniforms.uCam.value.copy(camera.position); river.uniforms.uCam.value.copy(camera.position);
      ocean.mesh.position.set(camera.position.x, 0, camera.position.z);
      rain.mat.uniforms.uTime.value = t; rain.mat.uniforms.uCenter.value.copy(camera.position);
    },
  };
  return W;
}
