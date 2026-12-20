// The escalator: one parametric model used by every scene.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { G, buildLoop } from './path.js';
import { sweep, rect, roundedRect, curvePts, polyPts, box, cylZ } from './geom.js';

const RIB_PITCH = 0.0084, RIB_W = 0.0042;

// ---------- step (local frame: chain axle at origin, travel +x, tread top at y = hT) ----------
function buildStepGeometries() {
  const hT = G.hT, half = G.stepWidth / 2;
  const alu = [], yel = [], frame = [], riser = [];
  // tread base plate
  alu.push(box(0.396, 0.012, G.stepWidth - 0.012, -0.2, hT - 0.009 - 0.006, 0));
  const ribTop = hT, ribH = 0.009;
  const nRib = Math.floor((G.stepWidth - 0.008) / RIB_PITCH);
  const z0 = -((nRib - 1) * RIB_PITCH) / 2;
  for (let i = 0; i < nRib; i++) {
    const z = z0 + i * RIB_PITCH;
    const side = Math.abs(z) > half - 0.045;
    if (side) {
      yel.push(box(0.394, ribH, RIB_W, -0.201, ribTop - ribH / 2, z));
    } else {
      alu.push(box(0.349, ribH, RIB_W, -0.004 - 0.349 / 2, ribTop - ribH / 2, z));
      yel.push(box(0.043, ribH, RIB_W, -0.398 + 0.043 / 2, ribTop - ribH / 2, z));
    }
  }
  // riser: cylindrical arc centred at (0, hT), radius = pitch, from 180° down to ~213°
  const arc = [];
  for (let k = 0; k <= 10; k++) {
    const a = Math.PI + (k / 10) * 0.575;
    arc.push({ x: G.pitch * Math.cos(a), y: hT + G.pitch * Math.sin(a), ang: a + Math.PI / 2 });
  }
  // left normal of tangent (a+90°) points to the centre, so negative u = outward
  riser.push(sweep(arc, rect(0, 0.004, -half + 0.006, half - 0.006)));
  for (let i = 0; i < nRib - 1; i++) {
    const z = z0 + (i + 0.5) * RIB_PITCH;
    if (Math.abs(z) > half - 0.01) continue;
    riser.push(sweep(arc, rect(-0.006, 0.0001, z - RIB_W / 2, z + RIB_W / 2), { caps: true }));
  }
  // side frames
  const sh = new THREE.Shape();
  sh.moveTo(-0.395, hT - 0.021); sh.lineTo(-0.012, hT - 0.021); sh.lineTo(0.03, 0.01);
  sh.absarc(0, 0, 0.032, 0.3, -1.9, true);
  sh.lineTo(-0.31, hT - 0.245); sh.lineTo(-0.36, hT - 0.235); sh.lineTo(-0.352, hT - 0.2);
  for (let k = 10; k >= 0; k--) { const a = Math.PI + (k / 10) * 0.523; sh.lineTo((G.pitch - 0.004) * Math.cos(a), hT + (G.pitch - 0.004) * Math.sin(a) - 0.021 * (k === 0 ? 1 : 0)); }
  for (const s of [-1, 1]) {
    const g = new THREE.ExtrudeGeometry(sh, { depth: 0.008, bevelEnabled: false });
    g.translate(0, 0, s > 0 ? half - 0.012 : -half + 0.004);
    frame.push(g);
  }
  // cross members + axle
  frame.push(box(0.03, 0.03, G.stepWidth - 0.03, -0.33, hT - 0.225, 0));
  frame.push(box(0.03, 0.02, G.stepWidth - 0.03, -0.2, hT - 0.035, 0));
  const axle = cylZ(0.0125, 1.30, 0, 0, 0, 16);
  // trailer stub axles
  const stubs = [cylZ(0.009, 0.09, -0.33, -0.16, half + 0.03, 12), cylZ(0.009, 0.09, -0.33, -0.16, -half - 0.03, 12)];
  return {
    alu: mergeGeometries(alu), yel: mergeGeometries(yel), riser: mergeGeometries(riser),
    frame: mergeGeometries(frame.map((g) => g.toNonIndexed ? (g.index ? g.toNonIndexed() : g) : g).map(stripUV)),
    axle: mergeGeometries([axle, ...stubs].map(stripUV)),
  };
}
// far-LOD tread/riser: flat surfaces with cleat textures (mip-mapped, so no moire at distance)
function cleatTextures() {
  const mk = (yellow, normal) => {
    const c = document.createElement('canvas'); c.width = 256; c.height = 2048; const g = c.getContext('2d');
    const n = 119, per = 2048 / n;
    if (normal) { g.fillStyle = 'rgb(128,128,255)'; g.fillRect(0, 0, 256, 2048); }
    else { g.fillStyle = '#2a2c2f'; g.fillRect(0, 0, 256, 2048); }
    for (let i = 0; i < n; i++) {
      const y0 = i * per, w = per * 0.5;
      const v = (i + 0.5) / n; const side = yellow && (v < 0.045 || v > 0.955);
      if (normal) {
        g.fillStyle = 'rgb(128,200,255)'; g.fillRect(0, y0, 256, per * 0.15);
        g.fillStyle = 'rgb(128,128,255)'; g.fillRect(0, y0 + per * 0.15, 256, w - per * 0.3);
        g.fillStyle = 'rgb(128,56,255)'; g.fillRect(0, y0 + w - per * 0.15, 256, per * 0.15);
      } else {
        g.fillStyle = side ? '#d9a910' : '#9a9da1'; g.fillRect(0, y0, 256, w);
        if (yellow && !side) { g.fillStyle = '#d9a910'; g.fillRect(0, y0, 256 * 0.11, w); }
      }
    }
    const t = new THREE.CanvasTexture(c); t.anisotropy = 16; if (!normal) t.colorSpace = THREE.SRGBColorSpace; return t;
  };
  return { treadMap: mk(true, false), treadNormal: mk(true, true), riserMap: mk(false, false), riserNormal: mk(false, true) };
}
function buildFlatStep() {
  const hT = G.hT, half = G.stepWidth / 2;
  const top = new THREE.PlaneGeometry(0.396, G.stepWidth - 0.008); top.rotateX(-Math.PI / 2); top.translate(-0.2, hT, 0);
  const base = box(0.396, 0.02, G.stepWidth - 0.01, -0.2, hT - 0.011, 0);
  // riser arc surface, uv: u along arc, v across width
  const pos = [], uv = [], nor = [], idx = [];
  const K = 12;
  for (let k = 0; k <= K; k++) {
    const a = Math.PI + (k / K) * 0.575; const r = G.pitch + 0.003;
    for (const zz of [-half + 0.006, half - 0.006]) {
      pos.push(r * Math.cos(a), hT + r * Math.sin(a), zz); nor.push(Math.cos(a), Math.sin(a), 0); uv.push(k / K, (zz + half) / G.stepWidth);
    }
  }
  for (let k = 0; k < K; k++) { const a = k * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
  const riser = new THREE.BufferGeometry();
  riser.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); riser.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); riser.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); riser.setIndex(idx);
  return { top, base: stripUV(base), riser };
}
function stripUV(g) { const n = g.index ? g.toNonIndexed() : g; for (const k of Object.keys(n.attributes)) if (k !== 'position' && k !== 'normal') n.deleteAttribute(k); return n; }

function wheel(rTyre, width, rHub) {
  const tyre = cylZ(rTyre, width, 0, 0, 0, 32);
  const hubParts = [cylZ(rHub, width + 0.006, 0, 0, 0, 24)];
  for (let k = 0; k < 5; k++) { const a = k * 2 * Math.PI / 5; hubParts.push(cylZ(rHub * 0.16, width + 0.012, Math.cos(a) * rHub * 0.6, Math.sin(a) * rHub * 0.6, 0, 8)); }
  return { tyre: stripUV(tyre), hub: mergeGeometries(hubParts.map(stripUV)) };
}

function sprocketShape(Rp, teeth, notchR = 0.0125, addendum = 0.016) {
  const sh = new THREE.Shape();
  const N = teeth * 24;
  for (let i = 0; i <= N; i++) {
    const th = (i / N) * Math.PI * 2;
    const k = Math.round(th / (2 * Math.PI / teeth));
    const d = Math.abs(th - k * 2 * Math.PI / teeth) * Rp;
    let r;
    if (d < notchR) r = Rp - Math.sqrt(notchR * notchR - d * d);
    else r = Math.min(Rp + addendum, Rp + (d - notchR) * 1.2);
    const x = r * Math.cos(th), y = r * Math.sin(th);
    if (i === 0) sh.moveTo(x, y); else sh.lineTo(x, y);
  }
  for (let k = 0; k < 5; k++) {
    const a = (k + 0.5) * 2 * Math.PI / 5; const h = new THREE.Path();
    h.absarc(Math.cos(a) * Rp * 0.55, Math.sin(a) * Rp * 0.55, Rp * 0.17, 0, Math.PI * 2, true); sh.holes.push(h);
  }
  return sh;
}
function sprocketGeom(Rp, teeth, thick) {
  const g = new THREE.ExtrudeGeometry(sprocketShape(Rp, teeth), { depth: thick, bevelEnabled: true, bevelSize: 0.0015, bevelThickness: 0.0015, bevelSegments: 1, curveSegments: 6 });
  g.translate(0, 0, -thick / 2);
  const hub = cylZ(Rp * 0.22, thick * 3, 0, 0, 0, 24);
  return mergeGeometries([stripUV(g), stripUV(hub)]);
}

export class Escalator {
  constructor(M) {
    this.M = M;
    this.L = buildLoop();
    this.group = new THREE.Group();
    this.D = 0;
    const L = this.L;
    this.N = L.nSteps;
    this.xSensor = 7.55; this.xSensorLow = 0.55;
    this.parts = {};
    this.sectionMats = [M.stainless, M.stainlessDark, M.stepAlu, M.stepDark, M.yellow, M.anodized, M.truss, M.steel, M.steelDark, M.chain, M.rollerTyre, M.cladding, M.floorPlate, M.combYellow, M.rubber, M.screw, M.bristle, M.plasticGrey, M.plasticBlack];

    this._buildSteps();
    this._buildChain();
    this._buildSprockets();
    this._buildTracks();
    this._buildSkirtsAndBalustrade();
    this._buildBrush();
    this._buildLandings();
    this._buildTruss();
    this._buildMachinery();
    this._buildSensors();
    this.update(0);
  }

  noseY(x) { return this.L.noseYAtX(x); }
  // slope factor 0 (flat) .. 1 (30° incline) of the nose line at x
  slopeF(x) { const h = 0.05; return Math.min(1, Math.max(0, (this.noseY(x + h) - this.noseY(x - h)) / (2 * h) / Math.tan(G.incline))); }
  skirtTop(x) { return this.noseY(x) + 0.30; }
  skirtBottom(x) { return this.noseY(x) - 0.06 - 0.16 * this.slopeF(x); }
  brushY(x) { return this.noseY(x) + 0.05; }
  handrailY(x) { return this.noseY(x) + 0.95; }

  // ---------------- steps ----------------
  _buildSteps() {
    const M = this.M, N = this.N;
    const g = buildStepGeometries();
    const mk = (geom, mat, count = N) => { const m = new THREE.InstancedMesh(geom, mat, count); m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false; this.group.add(m); return m; };
    // near LOD (real cleat geometry) and far LOD (textured) – assigned per step by camera distance
    this.stepNear = [mk(g.alu, M.stepAlu), mk(g.yel, M.yellow), mk(g.riser, M.stepAlu)];
    const f = buildFlatStep(); const tx = cleatTextures();
    this.treadFarMat = new THREE.MeshStandardMaterial({ map: tx.treadMap, normalMap: tx.treadNormal, normalScale: new THREE.Vector2(0.8, 0.8), metalness: 0.85, roughness: 0.5 });
    this.riserFarMat = new THREE.MeshStandardMaterial({ map: tx.riserMap, normalMap: tx.riserNormal, normalScale: new THREE.Vector2(0.8, 0.8), metalness: 0.85, roughness: 0.5 });
    this.stepFar = [mk(f.top, this.treadFarMat), mk(f.riser, this.riserFarMat), mk(f.base, M.stepAlu)];
    this.stepAlways = [mk(g.frame, M.stepDark), mk(g.axle, M.steel)];
    this.stepMeshes = [...this.stepNear, ...this.stepFar, ...this.stepAlways];
    this.stepMatrices = Array.from({ length: N }, () => new THREE.Matrix4());
    this.lodDist = 1.4;
    const w1 = wheel(0.05, 0.03, 0.03), w2 = wheel(0.038, 0.024, 0.024);
    this.rollerMain = [mk(w1.tyre, M.rollerTyre, N * 2), mk(w1.hub, M.steel, N * 2)];
    this.rollerTrail = [mk(w2.tyre, M.rollerTyre, N * 2), mk(w2.hub, M.steel, N * 2)];
  }

  // pose of step i (axle position + orientation) at current D
  stepPose(i, D = this.D) {
    const s = D + i * G.pitch;
    const p = this.L.at(s);
    return { x: p.x, y: p.y, orient: p.orient, s };
  }
  // index of step whose axle is nearest to x on the carrying run at travel D
  stepIndexAtX(x, D = this.D) {
    const sx = this.carryS(x);
    let i = Math.round((sx - D) / G.pitch);
    return ((i % this.N) + this.N) % this.N;
  }
  // tread surface height at x on the carrying run (visible tread of the step covering x)
  treadTopAt(x, D = this.D) {
    let best = null;
    for (let i = 0; i < this.N; i++) {
      const p = this.stepPose(i, D); if (Math.abs(p.orient) > 0.01) continue;
      const rel = x - p.x; if (rel >= -0.4 && rel <= -0.02) { if (!best || p.y > best.y) best = p; }
    }
    return best ? best.y + G.hT : this.noseY(x);
  }
  carryS(x) {
    const c = this.L.carry; let lo = 0, hi = c.length - 1, s = 0;
    // carry samples are spaced ~4 mm: accumulate
    if (!this._carryS) { this._carryS = new Float64Array(c.length); for (let k = 1; k < c.length; k++) this._carryS[k] = this._carryS[k - 1] + Math.hypot(c[k].x - c[k - 1].x, c[k].y - c[k - 1].y); }
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (c[m].x <= x) lo = m; else hi = m; }
    const f = Math.min(1, Math.max(0, (x - c[lo].x) / Math.max(1e-9, c[hi].x - c[lo].x)));
    s = this._carryS[lo] + f * (this._carryS[hi] - this._carryS[lo]);
    return s;
  }

  // ---------------- chain ----------------
  _buildChain() {
    const M = this.M; const pc = G.chainPitch; this.nLinks = this.N * 3;
    const plateShape = new THREE.Shape(); const r = 0.014, l = pc / 2;
    plateShape.absarc(l, 0, r, -Math.PI / 2, Math.PI / 2, false); plateShape.absarc(-l, 0, r, Math.PI / 2, 1.5 * Math.PI, false);
    const plate = new THREE.ExtrudeGeometry(plateShape, { depth: 0.004, bevelEnabled: false, curveSegments: 8 }); plate.translate(0, 0, -0.002);
    const n = this.nLinks * 2 * 2; // links × 2 plates × 2 sides
    this.chainPlates = new THREE.InstancedMesh(stripUV(plate), M.chain, n);
    this.chainPins = new THREE.InstancedMesh(stripUV(cylZ(0.0065, 0.05, 0, 0, 0, 10)), M.steel, this.nLinks * 2);
    this.chainBush = new THREE.InstancedMesh(stripUV(cylZ(0.011, 0.017, 0, 0, 0, 16)), M.steelDark, this.nLinks * 2);
    for (const m of [this.chainPlates, this.chainPins, this.chainBush]) { m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false; this.group.add(m); }
    this.chainZ = 0.585;
  }

  // ---------------- sprockets ----------------
  _buildSprockets() {
    const M = this.M; const g = sprocketGeom(G.Rs, G.sprocketTeeth, 0.012);
    this.sprockets = [];
    for (const which of ['upper', 'lower']) {
      const c = which === 'upper' ? this.L.upperTurn : this.L.lowerTurn;
      const grp = new THREE.Group(); grp.position.set(c.x, c.y, 0);
      for (const s of [-1, 1]) { const m = new THREE.Mesh(g, M.steelDark); m.position.z = s * this.chainZ; m.castShadow = true; grp.add(m); }
      const shaft = new THREE.Mesh(cylZ(0.04, 1.36, 0, 0, 0, 20), M.steel); grp.add(shaft);
      // bearing blocks
      for (const s of [-1, 1]) { const b = new THREE.Mesh(box(0.12, 0.09, 0.07, 0, 0, s * 0.69), M.paintGrey); grp.add(b); }
      this.group.add(grp); this.sprockets.push({ grp, which, c });
    }
    // loop arc-length where the upper semicircle starts (end of carry run)
    this.sUpper0 = this.carryS(this.L.carryEndX + 1);
    const lp = this.L.loop; let sAcc = 0; this.sLower0 = 0;
    // lower semicircle starts at end of return run: total - pi*Rs
    this.sLower0 = this.L.total - Math.PI * G.Rs;
  }

  // ---------------- tracks ----------------
  _buildTracks() {
    const M = this.M; const lp = this.L;
    const carry = lp.carry.filter((p, i) => i % 5 === 0);
    const mkTrack = (pts, z, w) => {
      const g = sweep(polyPts(pts), [[-0.004, -w / 2], [0, -w / 2], [0, w / 2], [-0.004, w / 2], [-0.004, w / 2 - 0.004], [-0.05, w / 2 - 0.004], [-0.05, w / 2], [-0.054, w / 2], [-0.054, -w / 2 + 0.0], [-0.004, -w / 2]].map(([u, ww]) => [u, ww]), { z });
      const m = new THREE.Mesh(g, M.steel); m.castShadow = m.receiveShadow = true; this.group.add(m); return m;
    };
    this.tracks = [];
    const off = 2 * G.Rs;
    for (const s of [-1, 1]) {
      // main roller track: top surface 0.05 below axle (carry) ; return: below return axle
      const carryMain = carry.map((p) => ({ x: p.x, y: p.y - 0.05 }));
      const retMain = carry.map((p) => ({ x: p.x + Math.sin(p.ang) * off, y: p.y - Math.cos(p.ang) * off - 0.05 }));
      const carryTrail = carry.map((p) => ({ x: p.x - 0.33, y: p.y - 0.16 - 0.038 }));
      const retTrail = carry.map((p) => ({ x: p.x + Math.sin(p.ang) * off + 0.33, y: p.y - Math.cos(p.ang) * off + 0.16 - 0.038 }));
      const trim = (arr, x0, x1) => arr.filter((p) => p.x > x0 && p.x < x1);
      const x0 = lp.carryStartX + 0.05, x1 = lp.carryEndX - 0.05;
      this.tracks.push(mkTrack(trim(carryMain, x0, x1), s * 0.64, 0.034));
      this.tracks.push(mkTrack(trim(retMain, x0, x1), s * 0.64, 0.034));
      this.tracks.push(mkTrack(trim(carryTrail, x0 - 0.33, x1 - 0.33), s * 0.555, 0.03));
      this.tracks.push(mkTrack(trim(retTrail, x0 + 0.33, x1 + 0.33), s * 0.555, 0.03));
    }
  }

  // ---------------- skirts, decking, balustrade, handrail, cladding ----------------
  _buildSkirtsAndBalustrade() {
    const M = this.M; const lp = this.L;
    this.xSkirt0 = lp.combLowerX - 1.05; this.xSkirt1 = lp.combUpperX + 1.05;
    const xs0 = this.xSkirt0, xs1 = this.xSkirt1;
    // skirt as a thin solid strip: profile in (y, z) is generated per x, so build manually
    const buildSkirt = (side) => {
      const nx = Math.ceil((xs1 - xs0) / 0.02);
      const pos = [], nor = [], uv = [], idx = [];
      const zf = side * G.skirtZ, zb = side * (G.skirtZ + 0.003);
      const push = (x, y, z, nx_, ny_, nz_, u, v) => { pos.push(x, y, z); nor.push(nx_, ny_, nz_); uv.push(u, v); };
      // front face (facing the steps): 4 rows
      const rows = 6;
      for (const face of [0, 1]) { // 0 front, 1 back
        const base = pos.length / 3;
        for (let i = 0; i <= nx; i++) {
          const x = xs0 + (xs1 - xs0) * i / nx; const yb = this.skirtBottom(x), yt = this.skirtTop(x);
          for (let r = 0; r <= rows; r++) { const y = yb + (yt - yb) * r / rows; push(x, y, face ? zb : zf, 0, 0, face ? side : -side, x * 0.6, y * 0.6); }
        }
        for (let i = 0; i < nx; i++) for (let r = 0; r < rows; r++) {
          const a = base + i * (rows + 1) + r, b = a + 1, c = a + rows + 1, d = c + 1;
          if ((side > 0) !== !!face) idx.push(a, b, c, b, d, c); else idx.push(a, c, b, b, c, d);
        }
      }
      // top and bottom edges
      for (const edge of ['t', 'b']) {
        const base = pos.length / 3;
        for (let i = 0; i <= nx; i++) {
          const x = xs0 + (xs1 - xs0) * i / nx; const y = edge === 't' ? this.skirtTop(x) : this.skirtBottom(x);
          push(x, y, zf, 0, edge === 't' ? 1 : -1, 0, 0, 0); push(x, y, zb, 0, edge === 't' ? 1 : -1, 0, 0, 0);
        }
        for (let i = 0; i < nx; i++) { const a = base + i * 2; if ((edge === 't') === (side > 0)) idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); else idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx);
      return g;
    };
    // skirt material for +z side gets a bulge deformation (scene 14) and moving-texture off
    this.skirtMatR = M.stainless.clone();
    this.skirtUniforms = { uBulgeX: { value: 0 }, uBulgeAmp: { value: 0 }, uBulgeY: { value: 0 } };
    const U = this.skirtUniforms;
    this.skirtMatR.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, U);
      sh.vertexShader = 'uniform float uBulgeX; uniform float uBulgeAmp; uniform float uBulgeY;\n' + sh.vertexShader.replace('#include <begin_vertex>',
        `#include <begin_vertex>
         float bx = (position.x - uBulgeX) / 0.22; float by = (position.y - uBulgeY) / 0.14;
         transformed.z += uBulgeAmp * exp(-bx*bx - by*by);`);
    };
    this.skirtMatR.customProgramCacheKey = () => 'skirtR';
    this.sectionMats.push(this.skirtMatR);
    this.skirtR = new THREE.Mesh(buildSkirt(1), this.skirtMatR);
    this.skirtL = new THREE.Mesh(buildSkirt(-1), M.stainless);
    for (const m of [this.skirtR, this.skirtL]) { m.castShadow = m.receiveShadow = true; this.group.add(m); }
    // panel joints
    const seams = [];
    for (let x = xs0 + 1.2; x < xs1 - 0.3; x += 1.5) for (const s of [-1, 1]) {
      const yb = this.skirtBottom(x), yt = this.skirtTop(x);
      seams.push(box(0.0018, yt - yb, 0.0006, x, (yb + yt) / 2, s * (G.skirtZ - 0.0002)));
    }
    this.seams = new THREE.Mesh(mergeGeometries(seams), M.steelDark); this.group.add(this.seams);

    // interior decking + glass clamp + outer decking + cladding; profile varies little, sweep along nose line
    const deckPts = curvePts(xs0, xs1, (x) => this.skirtTop(x), 0.04);
    this.deck = [];
    for (const s of [-1, 1]) {
      // deck profile in (u≈y, w=z) – u along normal of the nose-line, close enough to vertical
      const prof = s > 0 ? [[0, 0.504], [0.07, 0.585], [0.075, 0.585], [0.075, 0.505], [-0.01, 0.505], [-0.01, 0.504]] : [[0, -0.504], [-0.01, -0.504], [-0.01, -0.505], [0.075, -0.505], [0.075, -0.585], [0.07, -0.585]];
      const g = sweep(deckPts, prof, { z: 0 });
      const m = new THREE.Mesh(g, M.stainless); m.castShadow = m.receiveShadow = true; this.group.add(m); this.deck.push(m);
      // glass clamp channel
      const g2 = sweep(deckPts, rect(0.06, 0.12, s * 0.585 - 0.03, s * 0.585 + 0.03).map(([u, w]) => [u, w]), {});
      const m2 = new THREE.Mesh(g2, M.stainlessDark); m2.castShadow = true; this.group.add(m2); this.deck.push(m2);
      // outer decking
      const g3 = sweep(deckPts, s > 0 ? rect(0.06, 0.075, 0.615, 0.80) : rect(0.06, 0.075, -0.80, -0.615), {});
      const m3 = new THREE.Mesh(g3, M.stainless); m3.receiveShadow = true; this.group.add(m3); this.deck.push(m3);
    }
    // cladding (outer side panels) and soffit
    const cladPts = curvePts(xs0, xs1, (x) => this.noseY(x), 0.05);
    this.cladding = [];
    for (const s of [-1, 1]) {
      const g = sweep(cladPts, s > 0 ? rect(-1.52, 0.37, 0.795, 0.80) : rect(-1.52, 0.37, -0.80, -0.795), {});
      const m = new THREE.Mesh(g, M.cladding); m.castShadow = m.receiveShadow = true; this.group.add(m); this.cladding.push(m);
    }
    // newel end caps closing the hollow balustrade at both landings
    for (const s of [-1, 1]) for (const [x, dx] of [[xs0, -0.006], [xs1, 0.006]]) {
      const y0 = this.noseY(x) - 0.05, y1 = this.noseY(x) + 0.375;
      const cap = new THREE.Mesh(box(0.012, y1 - y0, 0.30, x + dx, (y0 + y1) / 2, s * 0.652), M.stainless);
      cap.castShadow = cap.receiveShadow = true; this.group.add(cap); this.deck.push(cap);
    }
    const gs = sweep(cladPts, rect(-1.53, -1.52, -0.80, 0.80), {});
    this.soffit = new THREE.Mesh(gs, M.cladding); this.soffit.castShadow = this.soffit.receiveShadow = true; this.group.add(this.soffit);

    // handrail path: lower newel semicircle, top run, upper newel semicircle
    const Rn = 0.30;
    const xnL = lp.combLowerX - 0.75, xnU = lp.combUpperX + 0.75;
    const hr = [];
    const yL = this.handrailY(xnL), yU = this.handrailY(xnU);
    for (let k = 0; k <= 24; k++) { const a = -Math.PI / 2 - Math.PI * (1 - k / 24); hr.push({ x: xnL + Rn * Math.cos(a), y: yL - Rn + Rn * Math.sin(a) }); }
    hr.reverse(); // start at bottom of lower newel heading -x... we want order bottom->around->top
    const topRun = [];
    for (let x = xnL; x <= xnU; x += 0.03) topRun.push({ x, y: this.handrailY(x) });
    const up = [];
    for (let k = 0; k <= 24; k++) { const a = Math.PI / 2 - Math.PI * (k / 24); up.push({ x: xnU + Rn * Math.cos(a), y: yU - Rn + Rn * Math.sin(a) }); }
    // lower newel: from (xnL, yL-2Rn) going around -x side up to (xnL, yL)
    const low = [];
    for (let k = 0; k <= 24; k++) { const a = -Math.PI / 2 - Math.PI * (k / 24); low.push({ x: xnL + Rn * Math.cos(a), y: yL - Rn + Rn * Math.sin(a) }); }
    const hrPts = polyPts([...low.slice(0, -1), ...topRun, ...up.slice(1)]);
    this.handrailPts = hrPts;
    const hrProf = roundedRect(-0.015, 0, 0.034, 0.082, 0.012, 4).map(([u, w]) => [u, w]);
    this.handrailMat = M.rubber.clone(); this.handrailMat.roughnessMap = M.rubber.roughnessMap.clone(); this.handrailMat.roughnessMap.needsUpdate = true;
    this.handrailMat.roughnessMap.repeat.set(0.5, 1);
    this.handrail = [];
    for (const s of [-1, 1]) {
      const g = sweep(hrPts, hrProf, { z: s * 0.60, smooth: true, uScale: 1 });
      const m = new THREE.Mesh(g, this.handrailMat); m.castShadow = true; this.group.add(m); this.handrail.push(m);
    }
    // glass panels: outline = handrail inner offset (top) + deck line (bottom)
    const glassShape = new THREE.Shape();
    const off = 0.035;
    const topOutline = hrPts.map((p) => ({ x: p.x + Math.sin(p.ang) * off, y: p.y - Math.cos(p.ang) * off }));
    const lowIdx = topOutline.findIndex((p, i) => i > 3 && p.y > this.skirtTop(p.x) + 0.13 && p.x > xnL - 0.5);
    const outline = topOutline.filter((p) => p.y >= this.skirtTop(Math.min(Math.max(p.x, xs0), xs1)) + 0.12);
    glassShape.moveTo(outline[0].x, outline[0].y);
    for (const p of outline) glassShape.lineTo(p.x, p.y);
    const last = outline[outline.length - 1];
    glassShape.lineTo(last.x, this.skirtTop(Math.min(last.x, xs1)) + 0.12);
    for (let x = Math.min(last.x, xs1); x >= Math.max(outline[0].x, xs0); x -= 0.05) glassShape.lineTo(x, this.skirtTop(x) + 0.12);
    glassShape.lineTo(outline[0].x, this.skirtTop(Math.max(outline[0].x, xs0)) + 0.12);
    this.glass = [];
    for (const s of [-1, 1]) {
      const g = new THREE.ExtrudeGeometry(glassShape, { depth: 0.012, bevelEnabled: false, curveSegments: 4 });
      g.translate(0, 0, s * 0.60 - 0.006);
      const m = new THREE.Mesh(g, M.glass); m.renderOrder = 5; this.group.add(m); this.glass.push(m);
    }
  }

  // ---------------- brush (skirt deflector) on both skirts ----------------
  _buildBrush() {
    const M = this.M;
    this.brushX0 = this.L.combLowerX + 0.55; this.brushX1 = this.L.combUpperX - 0.55;
    const pts = curvePts(this.brushX0, this.brushX1, (x) => this.brushY(x), 0.02);
    this.brushPts = pts;
    this.brushGroups = [];
    // reveal uniform shared by holder + strip (scene 6)
    this.brushU = { uReveal: { value: 1e3 }, uWin0: { value: 1e3 }, uWin1: { value: -1e3 } };
    const U = this.brushU;
    const patch = (mat, key, useWin) => {
      const m = mat.clone();
      m.onBeforeCompile = (sh) => {
        Object.assign(sh.uniforms, U);
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying float vWX;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvWX = (modelMatrix * vec4(transformed,1.0)).x;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vWX; uniform float uReveal; uniform float uWin0; uniform float uWin1;')
          .replace('void main() {', 'void main() {\n if (vWX > uReveal) discard;' + (useWin ? '\n if (vWX > uWin0 && vWX < uWin1) discard;' : ''));
      };
      m.customProgramCacheKey = () => key;
      return m;
    };
    this.holderMat = patch(M.anodized, 'holder', false);
    this.stripMat = patch(M.bristleStrip, 'strip', true);
    this.screwMat = patch(M.screw, 'screwm', false);
    this.sectionMats.push(this.holderMat);
    const holderProf = (s) => {
      const z = (v) => s * v;
      // flange against skirt + channel body holding the bristle bundle (u ≈ vertical offset)
      const p = [[-0.017, G.skirtZ], [0.017, G.skirtZ], [0.017, G.skirtZ - 0.004], [0.007, G.skirtZ - 0.006], [0.007, G.skirtZ - 0.020], [0.0035, G.skirtZ - 0.021], [-0.0035, G.skirtZ - 0.021], [-0.007, G.skirtZ - 0.020], [-0.007, G.skirtZ - 0.006], [-0.017, G.skirtZ - 0.004]];
      return p.map(([u, w]) => [u, z(w)]);
    };
    for (const s of [-1, 1]) {
      const grp = new THREE.Group();
      const holder = new THREE.Mesh(sweep(pts, holderProf(s)), this.holderMat); holder.castShadow = holder.receiveShadow = true; grp.add(holder);
      // far-LOD strip: top & bottom fibre planes + tip fringe
      const zIn = s * (G.skirtZ - 0.020), zTip = s * (G.skirtZ - 0.020 - 0.05);
      for (const du of [0.0028, -0.0028, 0]) {
        const prof = du === 0 ? [[-0.0045, zTip], [0.0045, zTip], [0.0045, zTip + s * 0.0005], [-0.0045, zTip + s * 0.0005]] : [[du, zIn], [du + 0.0004, zIn], [du + 0.0008 * Math.sign(du), zTip], [du + 0.0004 * Math.sign(du), zTip]];
        const g = sweep(pts, prof, { caps: false, uScale: 3.3 });
        // remap uv: u along length (already), v across
        const m = new THREE.Mesh(g, this.stripMat); m.castShadow = true; grp.add(m);
      }
      // screws (countersunk, hex socket) every 0.3 m, alternating upper/lower flange
      const screwG = mergeGeometries([stripUV(cylZ(0.0048, 0.002, 0, 0, 0, 20))]);
      const sockG = stripUV(cylZ(0.0019, 0.0024, 0, 0, 0, 6));
      const screwPos = [];
      for (let x = this.brushX0 + 0.12, k = 0; x < this.brushX1 - 0.05; x += 0.3, k++) screwPos.push([x, this.brushY(x) + (k % 2 ? -0.0115 : 0.0115)]);
      const heads = new THREE.InstancedMesh(screwG, this.screwMat, screwPos.length);
      const socks = new THREE.InstancedMesh(sockG, M.steelDark, screwPos.length);
      const d = new THREE.Object3D();
      screwPos.forEach(([x, y], i) => { d.position.set(x, y, s * (G.skirtZ - 0.0045)); d.rotation.set(0, 0, 0); d.updateMatrix(); heads.setMatrixAt(i, d.matrix); d.position.z = s * (G.skirtZ - 0.0050); d.updateMatrix(); socks.setMatrixAt(i, d.matrix); });
      grp.add(heads); grp.add(socks);
      this.group.add(grp);
      this.brushGroups.push({ grp, side: s, heads, socks, screwPos });
    }
    // high-detail bristles (individual fibres) for close-ups, on the +z skirt only
    this._buildBristles();
  }

  _buildBristles() {
    const M = this.M; const Lb = 0.05; this.bristleLen = Lb;
    const g = new THREE.CylinderGeometry(0.00022, 0.00026, Lb, 4, 6, true); g.translate(0, Lb / 2, 0);
    const maxN = 9000;
    const bend = new THREE.InstancedBufferAttribute(new Float32Array(maxN * 2), 2); bend.setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('aBend', bend);
    const mat = M.bristle.clone();
    mat.onBeforeCompile = (sh) => {
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 aBend;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          float t = clamp(position.y / ${Lb.toFixed(4)}, 0.0, 1.0);
          float f = t * t * (3.0 - t) * 0.5;
          float d2 = dot(aBend, aBend);
          transformed.x += aBend.x * f;
          transformed.z += aBend.y * f;
          transformed.y -= 0.6 * d2 / ${Lb.toFixed(4)} * t * t * t;`)
        .replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>
          { float tt = clamp(position.y / ${Lb.toFixed(4)}, 0.0, 1.0); vec2 dd = aBend * (3.0*tt - 1.5*tt*tt) / ${Lb.toFixed(4)};
            vec3 axis = normalize(vec3(dd.x, 1.0, dd.y)); objectNormal = normalize(objectNormal - axis * dot(objectNormal, axis)); }`);
    };
    mat.customProgramCacheKey = () => 'bristle';
    this.bristleMat = mat;
    this.sectionMats.push(mat);
    this.bristles = new THREE.InstancedMesh(g, mat, maxN);
    this.bristles.count = 0; this.bristles.castShadow = true; this.bristles.receiveShadow = true; this.bristles.frustumCulled = false;
    this.brushGroups[1].grp.add(this.bristles);
    this.bristleBend = bend;
    this.bristleData = [];
  }

  // place individual fibres in window [x0, x1] (world x along the +z brush)
  setBristleWindow(x0, x1, pitch = 0.0009, rows = 5) {
    const s = 1; const d = new THREE.Object3D();
    const list = [];
    const i0 = Math.ceil(x0 / pitch), i1 = Math.floor(x1 / pitch);
    for (let i = i0; i <= i1; i++) for (let r = 0; r < rows; r++) {
      if (list.length >= 9000) break;
      const h = Math.sin(i * 12.9898 + r * 78.233) * 43758.5453; const rnd = h - Math.floor(h);
      const h2 = Math.sin(i * 39.3468 + r * 11.135) * 24634.6345; const rnd2 = h2 - Math.floor(h2);
      const x = i * pitch + (rnd - 0.5) * pitch * 0.8;
      const v = (r - (rows - 1) / 2) * (0.006 / rows) + (rnd2 - 0.5) * 0.0008;
      const y = this.brushY(x) + v;
      const ang = Math.atan2(this.brushY(x + 0.01) - this.brushY(x - 0.01), 0.02);
      d.position.set(x, y, s * (G.skirtZ - 0.019));
      // local +y -> world -z ; local z -> world +y ; small random fan
      d.rotation.set(-Math.PI / 2 + v * 9 + (rnd2 - 0.5) * 0.06, 0, ang * 0 + (rnd - 0.5) * 0.08, 'XYZ');
      const sc = 0.95 + rnd * 0.1; d.scale.set(1, sc, 1);
      d.updateMatrix();
      this.bristles.setMatrixAt(list.length, d.matrix);
      list.push({ x, y, z: s * (G.skirtZ - 0.019 - 0.05 * sc), rnd, rnd2 });
    }
    this.bristles.count = list.length; this.bristles.instanceMatrix.needsUpdate = true;
    this.bristleData = list;
    this.brushU.uWin0.value = x0 + 0.004; this.brushU.uWin1.value = x1 - 0.004;
    this.bristleBend.array.fill(0); this.bristleBend.needsUpdate = true;
  }
  clearBristles() { this.bristles.count = 0; this.brushU.uWin0.value = 1e3; this.brushU.uWin1.value = -1e3; this.bristleData = []; }
  // fn(tip) -> [dx, dy] world displacement of the tip (x along travel, y up)
  bendBristles(fn) {
    const a = this.bristleBend.array;
    for (let k = 0; k < this.bristleData.length; k++) { const r = fn(this.bristleData[k]); a[k * 2] = r ? r[0] : 0; a[k * 2 + 1] = r ? r[1] : 0; }
    this.bristleBend.needsUpdate = true;
  }

  // screws: extra inward offset (exploded view) and spin about their own axis
  setScrews(offset, spin) {
    const d = new THREE.Object3D();
    for (const b of this.brushGroups) {
      b.screwPos.forEach(([x, y], i) => {
        d.position.set(x, y, b.side * (G.skirtZ - 0.0045 - offset)); d.rotation.set(0, 0, spin); d.updateMatrix(); b.heads.setMatrixAt(i, d.matrix);
        d.position.z = b.side * (G.skirtZ - 0.0050 - offset); d.updateMatrix(); b.socks.setMatrixAt(i, d.matrix);
      });
      b.heads.instanceMatrix.needsUpdate = true; b.socks.instanceMatrix.needsUpdate = true;
    }
  }

  // ---------------- landings: floor plates and comb plates ----------------
  _buildLandings() {
    const M = this.M; const lp = this.L;
    this.landing = [];
    const top = 0.012;
    // lower: floor plate from newel area to comb plate
    const cL = lp.combLowerX, cU = lp.combUpperX, yU = G.rise;
    const lenL = (cL - 0.12) - this.xSkirt0, lenU = this.xSkirt1 - (cU + 0.12);
    const fpL = new THREE.Mesh(box(lenL + 0.02, 0.02, 1.6, cL - 0.12 - lenL / 2, top - 0.01, 0), M.floorPlate);
    const fpU = new THREE.Mesh(box(lenU, 0.02, 1.0, cU + 0.12 + lenU / 2, yU + top - 0.01, 0), M.floorPlate);
    this.pitEnd = lp.upperTurn.x + 2.35;
    const fpP = new THREE.Mesh(box(this.pitEnd - this.xSkirt1, 0.02, 1.6, (this.pitEnd + this.xSkirt1) / 2, yU + top - 0.01, 0), M.floorPlate);
    for (const m of [fpL, fpU, fpP]) { m.receiveShadow = true; this.group.add(m); this.landing.push(m); }
    // comb plates (yellow) + teeth meshing with tread cleats
    const nRib = Math.floor((G.stepWidth - 0.008) / RIB_PITCH); const z0 = -((nRib - 1) * RIB_PITCH) / 2;
    const tooth = new THREE.BufferGeometry();
    {
      // tapered tooth pointing +x, from comb edge (x=0,y=top) down to tip (x=0.05, y=0.002)
      const w0 = 0.0036, w1 = 0.0022;
      const v = [[0, top, -w0 / 2], [0, top, w0 / 2], [0.05, 0.004, w1 / 2], [0.05, 0.004, -w1 / 2], [0, top - 0.01, -w0 / 2], [0, top - 0.01, w0 / 2], [0.05, 0.0, w1 / 2], [0.05, 0.0, -w1 / 2]];
      const f = [[0, 1, 2, 3], [7, 6, 5, 4], [0, 3, 7, 4], [1, 5, 6, 2], [3, 2, 6, 7], [0, 4, 5, 1]];
      const g = new THREE.BufferGeometry(); const pos = [];
      for (const q of f) { const [a, b, c, d] = q.map((i) => v[i]); pos.push(...a, ...b, ...c, ...a, ...c, ...d); }
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.computeVertexNormals();
      tooth.copy(g);
    }
    for (const [cx, y, dir] of [[cL, 0, 1], [cU, yU, -1]]) {
      const plate = new THREE.Mesh(box(0.12, 0.02, 1.0, cx - dir * 0.06, y + top - 0.01, 0), M.combYellow);
      plate.receiveShadow = true; this.group.add(plate); this.landing.push(plate);
      const teeth = new THREE.InstancedMesh(tooth, M.combYellow, nRib - 1);
      const d = new THREE.Object3D();
      for (let i = 0; i < nRib - 1; i++) { d.position.set(cx, y, z0 + (i + 0.5) * RIB_PITCH); d.rotation.set(0, dir > 0 ? 0 : Math.PI, 0); d.updateMatrix(); teeth.setMatrixAt(i, d.matrix); }
      teeth.castShadow = true; this.group.add(teeth); this.landing.push(teeth);
    }
  }

  // ---------------- truss ----------------
  _buildTruss() {
    const M = this.M; const lp = this.L;
    const x0 = lp.combLowerX - 0.4, x1 = lp.combUpperX + 0.4;
    const topY = (x) => this.noseY(x) - 0.36, botY = (x) => this.noseY(x) - 1.45;
    const chordProf = (s) => rect(-0.03, 0.03, s * 0.72 - 0.03, s * 0.72 + 0.03);
    this.trussSides = {};
    for (const s of [-1, 1]) {
      const parts = [];
      parts.push(sweep(curvePts(x0, x1, topY, 0.1), chordProf(s)));
      parts.push(sweep(curvePts(x0, x1, botY, 0.1), chordProf(s)));
      let prev = null;
      for (let x = x0 + 0.2; x <= x1 - 0.1; x += 1.25) {
        const a = { x, y: botY(x) }, b = { x, y: topY(x) };
        parts.push(sweep(polyPts([a, b]), rect(-0.022, 0.022, s * 0.72 - 0.022, s * 0.72 + 0.022)));
        if (prev) parts.push(sweep(polyPts([{ x: prev.x, y: botY(prev.x) }, { x, y: topY(x) }]), rect(-0.018, 0.018, s * 0.72 - 0.018, s * 0.72 + 0.018)));
        prev = { x };
      }
      const m = new THREE.Mesh(mergeGeometries(parts.map(stripUV)), M.truss); m.castShadow = m.receiveShadow = true; this.group.add(m);
      this.trussSides[s] = m;
    }
    const cross = [];
    for (let x = x0 + 0.2; x <= x1 - 0.1; x += 1.25) cross.push(box(0.05, 0.05, 1.44, x, botY(x) + 0.03, 0));
    this.trussCross = new THREE.Mesh(mergeGeometries(cross.map(stripUV)), M.truss); this.trussCross.receiveShadow = true; this.group.add(this.trussCross);
  }

  // ---------------- drive machinery & controller (upper pit) ----------------
  _buildMachinery() {
    const M = this.M; const c = this.L.upperTurn;
    const xg = c.x + 1.18, yg = c.y + 0.02;
    this.mach = new THREE.Group(); this.group.add(this.mach);
    const add = (g, m) => { const me = new THREE.Mesh(g, m); me.castShadow = me.receiveShadow = true; this.mach.add(me); return me; };
    // gearbox
    add(box(0.36, 0.40, 0.34, xg, yg, 0.05), M.motorPaint);
    add(box(0.40, 0.05, 0.38, xg, yg - 0.22, 0.05), M.paintGrey);
    add(cylZ(0.05, 0.16, xg, yg, -0.18, 20), M.steel);
    // motor (axis along z) with cooling fins
    const mx = xg, my = yg + 0.06;
    add(cylZ(0.135, 0.40, mx, my, 0.42, 40), M.motorPaint);
    const fins = []; for (let k = 0; k < 18; k++) { const a = k * Math.PI * 2 / 18; fins.push(box(0.012, 0.03, 0.34, mx + Math.cos(a) * 0.145, my + Math.sin(a) * 0.145, 0.42).rotateZ ? (() => { const g = new THREE.BoxGeometry(0.03, 0.01, 0.34); g.rotateZ(a); g.translate(mx + Math.cos(a) * 0.148, my + Math.sin(a) * 0.148, 0.42); return g; })() : null); }
    add(mergeGeometries(fins.map(stripUV)), M.motorPaint);
    add(box(0.16, 0.06, 0.14, mx, my + 0.16, 0.44), M.paintGrey); // terminal box
    add(cylZ(0.03, 0.12, mx, my, 0.66, 16), M.steel); // shaft
    // brake drum + shoes
    this.brakeDrum = new THREE.Group(); this.brakeDrum.position.set(mx, my, 0.69); this.mach.add(this.brakeDrum);
    const drum = new THREE.Mesh(cylZ(0.105, 0.06, 0, 0, 0, 40), M.steel); drum.castShadow = true; this.brakeDrum.add(drum);
    for (let k = 0; k < 6; k++) { const a = k * Math.PI / 3; const mark = new THREE.Mesh(box(0.02, 0.012, 0.004, Math.cos(a) * 0.07, Math.sin(a) * 0.07, 0.032), M.steelDark); this.brakeDrum.add(mark); }
    this.brakeShoes = [];
    for (const s of [-1, 1]) {
      const g = new THREE.Group(); g.position.set(mx, my, 0.69); this.mach.add(g);
      const shoeShape = new THREE.Shape(); shoeShape.absarc(0, 0, 0.125, -0.7, 0.7, false); shoeShape.absarc(0, 0, 0.108, 0.7, -0.7, true);
      const sg = new THREE.ExtrudeGeometry(shoeShape, { depth: 0.05, bevelEnabled: false }); sg.translate(0, 0, -0.025);
      const shoe = new THREE.Mesh(stripUV(sg), M.brakePad); shoe.rotation.z = s > 0 ? 0 : Math.PI; g.add(shoe);
      const arm = new THREE.Mesh(box(0.03, 0.34, 0.04, s * 0.14, 0.02, 0), M.paintGrey); g.add(arm);
      this.brakeShoes.push({ g, s });
    }
    add(box(0.1, 0.1, 0.08, mx, my + 0.24, 0.69), M.paintGrey); // solenoid
    add(cylZ(0.012, 0.32, mx, my + 0.19, 0.69, 10).rotateY ? (() => { const g = new THREE.CylinderGeometry(0.008, 0.008, 0.3, 8); g.rotateZ(Math.PI / 2); g.translate(mx, my + 0.19, 0.69); return g; })() : null, M.steel); // spring rod
    // drive chain: gearbox output sprocket (r1) -> main-shaft drive sprocket (r2) at z = -0.18
    const r1 = 0.09, r2 = 0.26; const zc = -0.18;
    this.driveSprockets = [];
    for (const [x, y, r, n] of [[xg, yg, r1, 11], [c.x, c.y, r2, 32]]) {
      const pc = 2 * Math.PI * r / n;
      const m = new THREE.Mesh(sprocketGeom(r, n, 0.016), M.steelDark); m.position.set(x, y, zc); m.castShadow = true; this.mach.add(m); this.driveSprockets.push({ m, r });
    }
    // drive chain loop path (external tangents)
    const A = { x: xg, y: yg, r: r1 }, B = { x: c.x, y: c.y, r: r2 };
    const dx = A.x - B.x, dy = A.y - B.y, dist = Math.hypot(dx, dy);
    const base = Math.atan2(dy, dx), phi = Math.acos((B.r - A.r) / dist);
    const loopPts = [];
    // around B (big) from angle base+phi to base-phi going the long way, around A from base-phi to base+phi short way
    const arcPts = (C, a0, a1, n) => { for (let i = 0; i <= n; i++) { const a = a0 + (a1 - a0) * i / n; loopPts.push({ x: C.x + C.r * Math.cos(a), y: C.y + C.r * Math.sin(a) }); } };
    arcPts(B, base + phi, base - phi + 2 * Math.PI, 60);
    arcPts(A, base - phi, base + phi, 20);
    loopPts.push(loopPts[0]);
    const cum = [0]; for (let i = 1; i < loopPts.length; i++) cum.push(cum[i - 1] + Math.hypot(loopPts[i].x - loopPts[i - 1].x, loopPts[i].y - loopPts[i - 1].y));
    this.driveLoop = { pts: loopPts, cum, total: cum[cum.length - 1], z: zc };
    const dpc = 2 * Math.PI * r2 / 32; this.drivePitch = dpc;
    const nl = Math.floor(this.driveLoop.total / dpc);
    const plateShape = new THREE.Shape(); const pr = 0.011, l = dpc / 2;
    plateShape.absarc(l, 0, pr, -Math.PI / 2, Math.PI / 2, false); plateShape.absarc(-l, 0, pr, Math.PI / 2, 1.5 * Math.PI, false);
    const pg = new THREE.ExtrudeGeometry(plateShape, { depth: 0.003, bevelEnabled: false, curveSegments: 6 }); pg.translate(0, 0, -0.0015);
    this.driveChain = new THREE.InstancedMesh(stripUV(pg), M.chain, nl * 3); this.driveChain.frustumCulled = false; this.driveChain.castShadow = true; this.mach.add(this.driveChain);
    this.driveLinks = nl;
    // controller cabinet
    const cx = xg + 0.62, cy = 3.62, cz = 0.30;
    this.cabinet = new THREE.Group(); this.cabinet.position.set(cx, cy, cz); this.mach.add(this.cabinet);
    const cab = new THREE.Mesh(box(0.42, 0.56, 0.24, 0, 0, -0.12), M.cabinet); cab.castShadow = true; this.cabinet.add(cab);
    this.cabinetDoor = new THREE.Mesh(box(0.42, 0.56, 0.015, 0, 0, 0.008), M.cabinet); this.cabinet.add(this.cabinetDoor);
    const inner = new THREE.Group(); inner.position.z = 0.0; this.cabinet.add(inner); this.cabinetInner = inner;
    inner.add(new THREE.Mesh(box(0.38, 0.52, 0.004, 0, 0, -0.005), M.plasticGrey));
    inner.add(new THREE.Mesh(box(0.34, 0.025, 0.01, 0, 0.12, -0.002), M.steel)); // DIN rail
    this.relays = [];
    for (let k = 0; k < 4; k++) {
      const rg = new THREE.Group(); rg.position.set(-0.12 + k * 0.08, 0.12, 0.02); inner.add(rg);
      rg.add(new THREE.Mesh(box(0.055, 0.08, 0.045, 0, 0, 0), M.plasticBlack));
      const led = new THREE.Mesh(box(0.008, 0.008, 0.004, 0.018, 0.03, 0.024), k === 0 ? M.ledGreen.clone() : M.ledGreen);
      rg.add(led);
      const armature = new THREE.Mesh(box(0.03, 0.012, 0.01, 0, -0.025, 0.026), M.copper); rg.add(armature);
      this.relays.push({ rg, led, armature });
    }
    const pcb = new THREE.Mesh(box(0.26, 0.16, 0.006, 0, -0.1, 0.0), M.pcb); inner.add(pcb);
    this.statusLed = new THREE.Mesh(box(0.018, 0.018, 0.006, 0.09, -0.06, 0.006), M.ledRed); inner.add(this.statusLed);
    for (let k = 0; k < 6; k++) inner.add(new THREE.Mesh(box(0.02, 0.02, 0.01, -0.09 + k * 0.032, -0.13, 0.006), M.plasticBlack));
  }

  // ---------------- skirt safety switches + cable ----------------
  _buildSensors() {
    const M = this.M;
    this.sensors = [];
    for (const xs of [this.xSensor, this.xSensorLow]) {
      const y = this.noseY(xs) - 0.03;
      const grp = new THREE.Group(); grp.position.set(xs, y, 0); this.group.add(grp);
      // bracket fixed to truss side (not to the skirt), body, plunger touching skirt back
      grp.add(new THREE.Mesh(box(0.05, 0.012, 0.16, 0, -0.03, 0.62), M.steel));
      const body = new THREE.Mesh(box(0.085, 0.06, 0.042, 0, 0, 0.549), new THREE.MeshStandardMaterial({ color: 0x2b2e33, roughness: 0.45, metalness: 0.2 })); grp.add(body);
      grp.add(new THREE.Mesh(box(0.086, 0.012, 0.043, 0, 0.024, 0.549), M.yellow));
      const plunger = new THREE.Mesh(cylZ(0.006, 0.024, 0, 0, 0.52, 12), M.steel); grp.add(plunger);
      const cap = new THREE.Mesh(cylZ(0.011, 0.005, 0, 0, 0.5098, 16), M.yellow); grp.add(cap);
      // internal contacts (visible when body is see-through)
      const fixedA = new THREE.Mesh(box(0.012, 0.004, 0.006, -0.018, 0.012, 0.55), M.copper);
      const fixedB = new THREE.Mesh(box(0.012, 0.004, 0.006, 0.018, 0.012, 0.55), M.copper);
      const bridge = new THREE.Mesh(box(0.05, 0.004, 0.006, 0, 0.007, 0.55), M.copper);
      grp.add(fixedA, fixedB, bridge);
      this.sensors.push({ grp, body, plunger, cap, bridge, x: xs, y });
    }
    // cable from upper sensor to controller (inside the truss, +z side)
    const s0 = this.sensors[0];
    const cab = this.cabinet.position;
    const pts = [new THREE.Vector3(s0.x, s0.y, 0.575), new THREE.Vector3(s0.x + 0.05, s0.y - 0.12, 0.66), new THREE.Vector3(s0.x + 0.5, this.noseY(s0.x + 0.5) - 0.33, 0.68)];
    for (let x = s0.x + 1.0; x < this.L.carryEndX - 0.4; x += 0.5) pts.push(new THREE.Vector3(x, this.noseY(x) - 0.34 - (x > this.L.upperFloorX ? 0.25 : 0), 0.68));
    pts.push(new THREE.Vector3(cab.x - 0.3, cab.y - 0.25, 0.45), new THREE.Vector3(cab.x - 0.1, cab.y - 0.30, 0.28), new THREE.Vector3(cab.x, cab.y - 0.28, 0.24));
    const curve = new THREE.CatmullRomCurve3(pts);
    this.cableCurve = curve;
    const cable = new THREE.Mesh(new THREE.TubeGeometry(curve, 300, 0.006, 8), M.cable); cable.castShadow = true; this.group.add(cable);
    const glowG = new THREE.TubeGeometry(curve, 300, 0.011, 8);
    this.cableGlow = new THREE.Mesh(glowG, M.signal); this.cableGlow.renderOrder = 6; this.group.add(this.cableGlow);
    this.cableGlowSegs = 300; this.cableGlow.geometry.setDrawRange(0, 0);
  }
  setSignal(p, width = 0.12) {
    // p in [0,1] position of the pulse head along the cable
    const segs = this.cableGlowSegs, per = 8 * 6;
    const head = Math.round(p * segs), len = Math.round(width * segs);
    const start = Math.max(0, head - len);
    this.cableGlow.geometry.setDrawRange(start * per, Math.max(0, head - start) * per);
  }

  // ---------------- per-frame update ----------------
  update(D) {
    this.D = D;
    const N = this.N; const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), v = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1);
    const spin = new THREE.Matrix4();
    for (let i = 0; i < N; i++) {
      const p = this.stepPose(i, D);
      m4.makeRotationZ(p.orient); m4.setPosition(p.x, p.y, 0);
      this.stepMatrices[i].copy(m4);
      for (const sm of this.stepAlways) sm.setMatrixAt(i, m4);
      // rollers
      const aMain = -(p.s) / 0.05, aTr = -(p.s) / 0.038;
      for (let k = 0; k < 2; k++) {
        const z = (k ? 1 : -1) * 0.64;
        const mm = new THREE.Matrix4().makeRotationZ(aMain); mm.setPosition(p.x, p.y, z);
        this.rollerMain[0].setMatrixAt(i * 2 + k, mm); this.rollerMain[1].setMatrixAt(i * 2 + k, mm);
        const c = Math.cos(p.orient), s = Math.sin(p.orient);
        const ox = -0.33 * c - (-0.16) * s, oy = -0.33 * s + (-0.16) * c;
        const mt = new THREE.Matrix4().makeRotationZ(aTr); mt.setPosition(p.x + ox, p.y + oy, (k ? 1 : -1) * 0.555);
        this.rollerTrail[0].setMatrixAt(i * 2 + k, mt); this.rollerTrail[1].setMatrixAt(i * 2 + k, mt);
      }
    }
    for (const sm of [...this.stepAlways, ...this.rollerMain, ...this.rollerTrail]) sm.instanceMatrix.needsUpdate = true;
    this.lod(null);
    // chain
    const pc = G.chainPitch; let pi = 0, bi = 0;
    for (let j = 0; j < this.nLinks; j++) {
      const a = this.L.at(D + j * pc), b = this.L.at(D + (j + 1) * pc);
      const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2, ang = Math.atan2(b.y - a.y, b.x - a.x);
      const outer = j % 2 === 0; const dz = outer ? 0.017 : 0.0105;
      for (const sd of [-1, 1]) {
        for (const pz of [-dz, dz]) { m4.makeRotationZ(ang); m4.setPosition(mx, my, sd * this.chainZ + pz); this.chainPlates.setMatrixAt(pi++, m4); }
        m4.makeRotationZ(0); m4.setPosition(a.x, a.y, sd * this.chainZ); this.chainPins.setMatrixAt(bi, m4); this.chainBush.setMatrixAt(bi, m4); bi++;
      }
    }
    this.chainPlates.instanceMatrix.needsUpdate = true; this.chainPins.instanceMatrix.needsUpdate = true; this.chainBush.instanceMatrix.needsUpdate = true;
    // sprockets: clockwise rotation following the chain
    this.sprocketAngle = -D / G.Rs;
    for (const sp of this.sprockets) sp.grp.rotation.z = this.sprocketAngle + (sp.which === 'upper' ? Math.PI / 2 + this.sUpper0 / G.Rs : -Math.PI / 2 + this.sLower0 / G.Rs);
    // drive train
    const ratioVisual = 4.0;
    for (const ds of this.driveSprockets) ds.m.rotation.z = -D / ds.r;
    this.brakeDrum.rotation.z = -D / 0.26 * ratioVisual;
    const dl = this.driveLoop; let k = 0;
    for (let j = 0; j < this.driveLinks; j++) {
      const sa = (D + j * this.drivePitch) % dl.total, sb = (sa + this.drivePitch) % dl.total;
      const pa = this._drivePt(sa), pb = this._drivePt(sb);
      const ang = Math.atan2(pb.y - pa.y, pb.x - pa.x);
      for (const pz of [-0.012, 0, 0.012]) { m4.makeRotationZ(ang); m4.setPosition((pa.x + pb.x) / 2, (pa.y + pb.y) / 2, dl.z + pz); this.driveChain.setMatrixAt(k++, m4); }
    }
    this.driveChain.instanceMatrix.needsUpdate = true;
    // handrail texture moves with the steps
    this.handrailMat.roughnessMap.offset.x = -D * 0.5;
  }
  _drivePt(s) {
    const dl = this.driveLoop; let lo = 0, hi = dl.cum.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (dl.cum[m] <= s) lo = m; else hi = m; }
    const f = (s - dl.cum[lo]) / Math.max(1e-9, dl.cum[hi] - dl.cum[lo]);
    return { x: dl.pts[lo].x + (dl.pts[hi].x - dl.pts[lo].x) * f, y: dl.pts[lo].y + (dl.pts[hi].y - dl.pts[lo].y) * f };
  }

  // choose near/far step geometry by distance to the camera (null = all far)
  lod(camPos) {
    let n = 0, f = 0; const c = new THREE.Vector3();
    for (let i = 0; i < this.N; i++) {
      const m = this.stepMatrices[i]; c.set(-0.2, 0, 0).applyMatrix4(m);
      const near = camPos && c.distanceTo(camPos) < this.lodDist;
      if (near) { for (const sm of this.stepNear) sm.setMatrixAt(n, m); n++; }
      else { for (const sm of this.stepFar) sm.setMatrixAt(f, m); f++; }
    }
    for (const sm of this.stepNear) { sm.count = n; sm.instanceMatrix.needsUpdate = true; }
    for (const sm of this.stepFar) { sm.count = f; sm.instanceMatrix.needsUpdate = true; }
  }

  // brake: 0 = released, 1 = applied
  setBrake(b) { for (const { g, s } of this.brakeShoes) g.position.x = this.brakeDrum.position.x + s * (0.012 * (1 - b)); }
}
