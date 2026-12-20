// Builds the complete elevator installation procedurally and exposes
// update(S): every visible property is a pure function of the state S.
import * as THREE from 'three';
import { CLIP, clipWith } from './materials.js';
import { mulberry32, clamp, lerp } from './util.js';

// ---------------- dimensions (metres, model values - never shown on screen) -------------
export const D = {
  FLOOR_H: 3.5, FLOORS: 8,
  PIT: -1.6,
  CAR_H: 2.33,
  SHAFT_X: 1.35, SHAFT_ZB: -1.5, SHAFT_ZF: 0.9, WALL: 0.25,
  RAIL_X: 1.10, // back face of car rail base
  BLADE_TIP: 1.038,
  CWT_Z: -1.1, CWT_H: 3.0, CWT_RAIL_X: 0.56,
  ROPE_R: 0.0065, ROPE_XS: [-0.15, -0.09, -0.03, 0.03, 0.09, 0.15],
  SHEAVE_R: 0.32, DEF_R: 0.25,
  GOV_X: 1.0, GOV_Z: 0.45, GOV_R: 0.16,
  LAY: 0.085,
};
D.TOP = (D.FLOORS - 1) * D.FLOOR_H;          // top landing
D.MR = D.TOP + 4.6;                          // machine room floor (top of slab)
D.SHEAVE_Y = D.MR + 0.85; D.SHEAVE_Z = -D.SHEAVE_R;
D.DEF_Y = D.MR + 0.36; D.DEF_Z = D.CWT_Z + D.DEF_R;
D.GOV_Y = D.MR + 0.62;
D.CWT_K = 24.0; // cwtBottom = CWT_K - carY
D.HITCH = 3.15; // rope hitch top above car floor
D.GOV_ATTACH = 2.70;

export function cwtBottomFor(carY) { return D.CWT_K - carY; }

// ---------------- helpers ----------------
function scaleBoxUV(geo, w, h, d, s) {
  // BoxGeometry face order: +x,-x,+y,-y,+z,-z (4 verts each)
  const uv = geo.attributes.uv; const dims = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]];
  for (let f = 0; f < 6; f++) for (let k = 0; k < 4; k++) {
    const i = f * 4 + k; uv.setXY(i, uv.getX(i) * dims[f][0] / s, uv.getY(i) * dims[f][1] / s);
  }
  uv.needsUpdate = true; return geo;
}
function mesh(geo, mat, parent, x = 0, y = 0, z = 0, cast = true, recv = true) {
  const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = cast; m.receiveShadow = recv;
  if (parent) parent.add(m); return m;
}
function box(w, h, d, mat, parent, x, y, z, uvScale) {
  const g = new THREE.BoxGeometry(w, h, d); if (uvScale) scaleBoxUV(g, w, h, d, uvScale);
  return mesh(g, mat, parent, x, y, z);
}
// box from min/max corners
function boxMM(x0, y0, z0, x1, y1, z1, mat, parent, uvScale) {
  return box(x1 - x0, y1 - y0, z1 - z0, mat, parent, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, uvScale);
}
function cylX(r, len, mat, parent, x, y, z, seg = 40, open = false) {
  const g = new THREE.CylinderGeometry(r, r, len, seg, 1, open); g.rotateZ(Math.PI / 2); return mesh(g, mat, parent, x, y, z);
}
function cylY(r, len, mat, parent, x, y, z, seg = 32) { return mesh(new THREE.CylinderGeometry(r, r, len, seg), mat, parent, x, y, z); }
function cylZ(r, len, mat, parent, x, y, z, seg = 32) { const g = new THREE.CylinderGeometry(r, r, len, seg); g.rotateX(Math.PI / 2); return mesh(g, mat, parent, x, y, z); }
function anchor(parent, name, x, y, z, registry) { const o = new THREE.Object3D(); o.position.set(x, y, z); o.name = name; parent.add(o); registry[name] = o; return o; }

function helixGeo(radius, wire, length, turns, seg = 180) {
  const pts = []; for (let i = 0; i <= seg; i++) { const t = i / seg, a = t * turns * Math.PI * 2; pts.push(new THREE.Vector3(Math.cos(a) * radius, t * length, Math.sin(a) * radius)); }
  return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), seg, wire, 8, false);
}
// lathe around X axis from a (r, x) profile
function latheX(profile, seg = 64) {
  const g = new THREE.LatheGeometry(profile.map(([r, x]) => new THREE.Vector2(r, x)), seg);
  g.rotateZ(-Math.PI / 2); return g;
}
function sheaveProfile(R, width, grooves, grooveR) {
  // outer rim with U-grooves, hub faces; returns [r,x] list from -width/2 to +width/2
  const p = []; const hw = width / 2; const pitch = width / (grooves + 1);
  p.push([0.04, -hw - 0.02]); p.push([R * 0.55, -hw - 0.02]); p.push([R * 0.62, -hw]); p.push([R + 0.006, -hw]);
  for (let g = 0; g < grooves; g++) {
    const cx = -hw + pitch * (g + 1);
    p.push([R + 0.0016, cx - grooveR - 0.004]);
    for (let k = 0; k <= 10; k++) { const a = Math.PI * (k / 10); p.push([R + 0.0016 - Math.sin(a) * grooveR * 1.15, cx - Math.cos(a) * grooveR]); }
    p.push([R + 0.0016, cx + grooveR + 0.004]);
  }
  p.push([R + 0.006, hw]); p.push([R * 0.62, hw]); p.push([R * 0.55, hw + 0.02]); p.push([0.04, hw + 0.02]);
  return p;
}
// prism: polygon in (y,z) extruded along x from x0 to x1
function prismX(yz, x0, x1) {
  const shape = new THREE.Shape(); shape.moveTo(yz[0][0], yz[0][1]); for (let i = 1; i < yz.length; i++) shape.lineTo(yz[i][0], yz[i][1]); shape.closePath();
  const g = new THREE.ExtrudeGeometry(shape, { depth: x1 - x0, bevelEnabled: false });
  const m = new THREE.Matrix4().set(0, 0, 1, x0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1);
  g.applyMatrix4(m); g.computeVertexNormals(); return g;
}
function tubeAlong(points, r, mat, parent, seg = 64) {
  const curve = new THREE.CatmullRomCurve3(points, false, 'centripetal');
  return mesh(new THREE.TubeGeometry(curve, seg, r, 8, false), mat, parent);
}
function textSprite(text, { size = 128, color = 'rgba(230,230,225,0.85)', font = '700 100px Inter', w = 256, h = 160 } = {}) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d');
  x.fillStyle = color; x.font = font; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(text, w / 2, h / 2);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

// ---------------- world ----------------
export function buildWorld(scene, M) {
  const A = {}; // anchors for annotations
  const W = { anchors: A };
  const root = new THREE.Group(); scene.add(root);

  // =========== SHAFT ===========
  const shaft = new THREE.Group(); root.add(shaft); W.shaft = shaft;
  const yBot = D.PIT - 0.3, yTop = D.MR - 0.35, hS = yTop - yBot;
  const wallMat = M.concrete;
  const wallMatT = M.concrete.clone(); wallMatT.transparent = true; wallMatT.opacity = 1; wallMatT.depthWrite = true;
  W.wallMats = [wallMatT];
  const X = D.SHAFT_X, T = D.WALL;
  W.wallBack = boxMM(-X - T, yBot, D.SHAFT_ZB - T, X + T, yTop, D.SHAFT_ZB, wallMatT, shaft, 3);
  W.wallLeft = boxMM(-X - T, yBot, D.SHAFT_ZB - T, -X, yTop, D.SHAFT_ZF + T, wallMatT, shaft, 3);
  W.wallRight = boxMM(X, yBot, D.SHAFT_ZB - T, X + T, yTop, D.SHAFT_ZF + T, wallMatT, shaft, 3);
  // pit floor
  boxMM(-X - T, yBot, D.SHAFT_ZB - T, X + T, D.PIT, D.SHAFT_ZF + T, M.concreteFloor, shaft, 2);

  // front wall with landing openings and landing doors (seen from inside the shaft)
  const front = new THREE.Group(); shaft.add(front); W.wallFront = front;
  const ZF = D.SHAFT_ZF, OW = 0.55, OH = 2.2;
  boxMM(-X - T, yBot, ZF, -OW, yTop, ZF + T, wallMatT, front, 3);
  boxMM(OW, yBot, ZF, X + T, yTop, ZF + T, wallMatT, front, 3);
  boxMM(-OW, yBot, ZF, OW, 0, ZF + T, wallMatT, front, 3);
  W.landingDoors = [];
  for (let f = 0; f < D.FLOORS; f++) {
    const y = f * D.FLOOR_H, yNext = f === D.FLOORS - 1 ? yTop : (f + 1) * D.FLOOR_H;
    boxMM(-OW, y + OH, ZF, OW, yNext, ZF + T, wallMatT, front, 3);
    // landing sill (aluminium) projecting into shaft
    boxMM(-0.62, y - 0.02, ZF - 0.07, 0.62, y, ZF + T, M.zinc, front);
    // door panels + header with door hangers and interlock
    const dl = boxMM(-0.52, y + 0.005, ZF + 0.03, 0.0, y + OH - 0.005, ZF + 0.055, M.stainless, front);
    const dr = boxMM(0.0, y + 0.005, ZF + 0.03, 0.52, y + OH - 0.005, ZF + 0.055, M.stainless, front);
    W.landingDoors.push({ dl, dr, y });
    boxMM(-1.0, y + OH, ZF - 0.12, 1.0, y + OH + 0.16, ZF + 0.0, M.darkPaint, front); // header / track
    boxMM(-0.95, y + OH + 0.02, ZF - 0.14, 0.95, y + OH + 0.04, ZF - 0.12, M.machined, front); // track bar
    // interlock box (door lock) at header right
    const lock = boxMM(0.12, y + OH + 0.04, ZF - 0.2, 0.3, y + OH + 0.2, ZF - 0.12, M.blackPlastic, front);
    boxMM(0.15, y + OH - 0.02, ZF - 0.2, 0.2, y + OH + 0.06, ZF - 0.15, M.safetyYellow, front); // latch hook
    if (f <= 1) anchor(front, f === 0 ? 'doorLock' : 'doorLock1', 0.21, y + OH + 0.12, ZF - 0.2, A);
    // painted floor number on the side wall, near the landing
    const st = new THREE.Mesh(new THREE.PlaneGeometry(0.4, 0.25), new THREE.MeshStandardMaterial({ map: textSprite(String(f === 0 ? 'G' : f), { color: 'rgba(235,235,230,0.8)' }), transparent: true, roughness: 0.9 }));
    st.position.set(X - 0.002, y + 1.4, 0.55); st.rotation.y = -Math.PI / 2; shaft.add(st);
    // shaft light fixture on back wall
    boxMM(-0.5, y + 2.9, D.SHAFT_ZB, 0.5, y + 2.98, D.SHAFT_ZB + 0.06, M.darkPaint, shaft);
    boxMM(-0.46, y + 2.91, D.SHAFT_ZB + 0.055, 0.46, y + 2.97, D.SHAFT_ZB + 0.07, M.lampTube, shaft);
  }
  // cable trunking along the back wall (realistic detail)
  boxMM(-1.25, yBot, D.SHAFT_ZB, -1.15, yTop, D.SHAFT_ZB + 0.06, M.zinc, shaft);
  // pit ladder
  for (let i = 0; i < 6; i++) boxMM(-1.25, D.PIT + 0.3 + i * 0.28, 0.55, -0.95, D.PIT + 0.33 + i * 0.28, 0.58, M.safetyYellow, shaft);
  boxMM(-1.27, D.PIT, 0.55, -1.25, D.PIT + 1.9, 0.6, M.safetyYellow, shaft);
  boxMM(-0.95, D.PIT, 0.55, -0.93, D.PIT + 1.9, 0.6, M.safetyYellow, shaft);

  // =========== GUIDE RAILS ===========
  const railLen = yTop - D.PIT;
  function tRail(scale, sideSign, x, z, len, y0) {
    // base flange (rolled, painted) + machined blade, blade points toward -sideSign*x
    const g = new THREE.Group();
    const bw = 0.09 * scale, bt = 0.012 * scale, sh = 0.052 * scale, st = 0.016 * scale;
    const base = box(bt, len, bw, M.rail, g, -bt / 2, len / 2, 0);
    const blade = box(sh, len, st, M.railBlade, g, -bt - sh / 2, len / 2, 0);
    base.castShadow = blade.castShadow = true;
    g.position.set(x, y0, z); if (sideSign < 0) g.scale.x = -1; shaft.add(g);
    g.userData.blade = blade;
    return g;
  }
  const railRight = tRail(1, 1, D.RAIL_X, 0, railLen, D.PIT);
  railRight.userData.blade.material = clipWith(M.railBlade, CLIP.safety); railRight.userData.blade.material.side = THREE.FrontSide;
  tRail(1, -1, -D.RAIL_X, 0, railLen, D.PIT);
  tRail(0.7, 1, D.CWT_RAIL_X + 0.04, D.CWT_Z, railLen, D.PIT);
  tRail(0.7, -1, -D.CWT_RAIL_X - 0.04, D.CWT_Z, railLen, D.PIT);
  for (let y = 0.4; y < railLen; y += 2.5) {
    for (const s of [1, -1]) {
      boxMM(s > 0 ? D.RAIL_X : -X, D.PIT + y, -0.06, s > 0 ? X : -D.RAIL_X, D.PIT + y + 0.12, 0.06, M.zinc, shaft);
      boxMM(s > 0 ? D.CWT_RAIL_X + 0.04 : -X, D.PIT + y + 0.6, D.CWT_Z - 0.05, s > 0 ? X : -D.CWT_RAIL_X - 0.04, D.PIT + y + 0.68, D.CWT_Z + 0.05, M.zinc, shaft);
      // clips holding rail to bracket
      boxMM(s > 0 ? D.RAIL_X - 0.025 : -D.RAIL_X, D.PIT + y + 0.02, -0.06, s > 0 ? D.RAIL_X : -D.RAIL_X + 0.025, D.PIT + y + 0.1, -0.035, M.steelDark, shaft);
      boxMM(s > 0 ? D.RAIL_X - 0.025 : -D.RAIL_X, D.PIT + y + 0.02, 0.035, s > 0 ? D.RAIL_X : -D.RAIL_X + 0.025, D.PIT + y + 0.1, 0.06, M.steelDark, shaft);
    }
  }
  anchor(shaft, 'railR', D.BLADE_TIP + 0.01, 0, 0, A); // y set per frame
  anchor(shaft, 'railL', -D.BLADE_TIP - 0.01, 0, 0, A);

  // =========== CAR ===========
  const car = new THREE.Group(); root.add(car); W.car = car;
  // platform + sill
  boxMM(-0.86, -0.17, -0.76, 0.86, 0, 0.76, M.darkPaint, car);
  boxMM(-0.55, -0.02, 0.7, 0.55, 0.0, 0.8, M.zinc, car);
  // interior floor
  boxMM(-0.8, 0, -0.7, 0.8, 0.012, 0.7, M.stone, car);
  // walls (brushed stainless)
  boxMM(-0.83, 0, -0.73, 0.83, D.CAR_H, -0.7, M.stainless, car);
  boxMM(-0.83, 0, -0.73, -0.8, D.CAR_H, 0.7, M.stainless, car);
  boxMM(0.8, 0, -0.73, 0.83, D.CAR_H, 0.7, M.stainless, car);
  boxMM(-0.83, 0, 0.67, -0.5, D.CAR_H, 0.7, M.stainless, car);
  boxMM(0.5, 0, 0.67, 0.83, D.CAR_H, 0.7, M.stainless, car);
  boxMM(-0.5, 2.1, 0.67, 0.5, D.CAR_H, 0.7, M.stainless, car);
  // roof + ceiling light panel
  boxMM(-0.85, D.CAR_H, -0.75, 0.85, D.CAR_H + 0.04, 0.75, M.darkPaint, car);
  boxMM(-0.6, D.CAR_H - 0.03, -0.5, 0.6, D.CAR_H - 0.01, 0.45, M.lightPanel, car);
  // handrail + control panel (COP)
  boxMM(-0.79, 0.9, -0.55, -0.76, 0.93, 0.5, M.stainlessPolished, car);
  boxMM(0.76, 0.9, -0.55, 0.79, 0.93, 0.5, M.stainlessPolished, car);
  boxMM(0.52, 0.9, 0.64, 0.76, 1.6, 0.67, M.stainlessDark, car);
  for (let i = 0; i < 8; i++) cylZ(0.012, 0.01, M.buttonLit, car, 0.6 + (i % 2) * 0.08, 1.0 + Math.floor(i / 2) * 0.12, 0.635, 16);
  // car doors (center opening, 2 panels)
  W.carDoorL = boxMM(-0.52, 0.01, 0.71, 0.0, 2.1, 0.735, M.stainless, car);
  W.carDoorR = boxMM(0.0, 0.01, 0.71, 0.52, 2.1, 0.735, M.stainless, car);
  boxMM(-1.05, 2.1, 0.7, 1.05, 2.3, 0.82, M.darkPaint, car); // door operator header
  cylX(0.05, 0.2, M.blackPlastic, car, -0.8, 2.2, 0.76); // door motor
  // car frame (sling)
  for (const s of [1, -1]) boxMM(s * 0.86, -0.64, -0.08, s * 0.94, 2.78, 0.08, M.darkPaint, car);
  boxMM(-0.97, 2.58, -0.09, 0.97, 2.78, 0.09, M.darkPaint, car); // crosshead
  boxMM(-0.86, -0.38, -0.09, 0.86, -0.17, 0.09, M.darkPaint, car); // safety plank
  anchor(car, 'car', 0, 1.3, 0.75, A);
  anchor(car, 'carSide', 0.84, 1.4, 0.3, A);
  // car top balustrade
  for (const s of [1, -1]) { boxMM(s * 0.8, D.CAR_H + 0.04, -0.72, s * 0.82, D.CAR_H + 1.1, -0.7, M.safetyYellow, car); boxMM(s * 0.8, D.CAR_H + 1.08, -0.72, s * 0.82, D.CAR_H + 1.1, 0.4, M.safetyYellow, car); }
  boxMM(-0.82, D.CAR_H + 1.08, -0.73, 0.82, D.CAR_H + 1.1, -0.7, M.safetyYellow, car);
  // rope hitch: plate, threaded rods, compression springs, wedge sockets
  boxMM(-0.24, 2.78, -0.07, 0.24, 2.81, 0.07, M.steelDark, car);
  W.hitchSprings = [];
  for (const rx of D.ROPE_XS) {
    cylY(0.006, 0.2, M.machined, car, rx, 2.9, 0);
    const sp = mesh(helixGeo(0.018, 0.0035, 0.13, 6), M.spring, car, rx, 2.82, 0); W.hitchSprings.push(sp);
    cylY(0.012, 0.012, M.machined, car, rx, 2.96, 0, 6);
    const sock = mesh(new THREE.CylinderGeometry(0.011, 0.018, 0.15, 12), M.castIron, car, rx, 3.06, 0);
    sock.scale.z = 0.6;
  }
  anchor(car, 'hitch', 0.15, 3.0, 0, A);
  anchor(car, 'ropesAboveCar', 0.15, 4.2, 0, A);

  // roller guide shoes (top and bottom, both sides)
  W.rollers = [];
  for (const s of [1, -1]) for (const yy of [2.68, -0.56]) {
    const g = new THREE.Group(); g.position.set(s * 0.94, yy, 0); if (s < 0) g.scale.x = -1; car.add(g);
    boxMM(0.0, -0.06, -0.09, 0.05, 0.06, 0.09, M.darkPaint, g);
    const r1 = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.025, 24), M.polyurethane); r1.rotation.x = Math.PI / 2; r1.position.set(D.BLADE_TIP - 0.94 - 0.036, 0, 0); g.add(r1);
    const r2 = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.022, 24), M.polyurethane); r2.rotation.z = Math.PI / 2; r2.position.set(D.BLADE_TIP - 0.94 + 0.02, 0, 0.008 + 0.031); g.add(r2);
    const r3 = r2.clone(); r3.position.z = -0.039; g.add(r3);
    boxMM(0.04, -0.012, -0.075, D.BLADE_TIP - 0.94 + 0.04, 0.012, -0.068, M.steelDark, g);
    boxMM(0.04, -0.012, 0.068, D.BLADE_TIP - 0.94 + 0.04, 0.012, 0.075, M.steelDark, g);
    W.rollers.push({ r1, r2, r3 });
  }
  anchor(car, 'guideShoe', 0.98, 2.68, 0.05, A);

  // safety gear (progressive wedge type), both sides, with cutaway material
  const safMat = clipWith(M.safetyYellow, CLIP.safety);
  const safSteel = clipWith(M.machined, CLIP.safety);
  const safSerr = clipWith(M.steelDark, CLIP.safety);
  const safRod = clipWith(M.machined, CLIP.safety);
  W.wedges = [];
  for (const s of [1, -1]) {
    const g = new THREE.Group(); g.position.set(s * 0.94, -0.24, 0); if (s < 0) g.scale.x = -1; car.add(g);
    // housing: two cheeks whose inner faces are tapered (pocket narrows upward)
    const bx = D.BLADE_TIP - 0.94; // blade tip x in local
    const TAPER = 0.133, ZC = 0.0335;
    for (const zs of [1, -1]) {
      const yz = [[-0.11, ZC + TAPER * 0.11], [0.11, ZC - TAPER * 0.11], [0.11, 0.07], [-0.11, 0.07]].map(([y, z]) => [y, zs * z]);
      mesh(prismX(yz, 0.005, bx - 0.012 + 0.059), safMat, g);
    }
    // re-do housing transform more simply: top/bottom plates
    boxMM(0.005, 0.11, -0.07, bx + 0.047, 0.13, 0.07, safMat, g);
    boxMM(0.005, -0.13, -0.07, bx + 0.047, -0.11, 0.07, safMat, g);
    boxMM(0.005, -0.13, -0.07, 0.03, 0.13, 0.07, safMat, g);
    // wedges (machined, serrated faces) in the tapered pockets
    const wedges = [];
    for (const zs of [1, -1]) {
      const wg = new THREE.Group(); g.add(wg);
      // wedge: blade face vertical at |z| = 0.014, back face follows the housing taper
      const z0 = 0.014, yz = [[-0.08, z0], [0.08, z0], [0.08, ZC - TAPER * 0.08], [-0.08, ZC + TAPER * 0.08]].map(([y, z]) => [y, zs * z]);
      mesh(prismX(yz, bx + 0.001, bx + 0.044), safSteel, wg);
      // serrations
      for (let k = -6; k <= 6; k++) { const a = zs * 0.0125, b = zs * 0.0142; boxMM(bx + 0.002, k * 0.012 - 0.0015, Math.min(a, b), bx + 0.043, k * 0.012 + 0.0015, Math.max(a, b), safSerr, wg); }
      wedges.push({ g: wg, zs });
      if (s > 0 && zs < 0) anchor(wg, 'wedge', bx + 0.022, 0.03, -0.014, A);
    }
    // label anchor on the housing cheek itself (right-hand gear, the one shown in section)
    if (s > 0) anchor(g, 'safetyGearBody', 0.5 * (0.005 + bx), 0.02, -0.05, A);
    // pull rod from linkage
    const rod = cylY(0.007, 1.0, M.machined, g, 0.05, 0.6, 0.1); rod.material = safRod;
    W.wedges.push({ wedges, rod, s });
  }
  anchor(car, 'safetyGear', 0.975, -0.06, 0.0, A);

  // safety linkage on crosshead: cross shaft + lever + rods
  cylX(0.012, 1.9, M.machined, car, 0, 2.7, 0.12);
  const lever = new THREE.Group(); lever.position.set(0.97, 2.7, 0.12); car.add(lever); W.lever = lever;
  boxMM(-0.012, -0.015, 0, 0.012, 0.015, 0.2, M.safetyYellow, lever);
  cylX(0.01, 0.06, M.machined, lever, 0.03, 0, 0.17);
  anchor(lever, 'lever', 0.03, 0, 0.17, A);
  // vertical pull rods down the stiles (one each side)
  W.pullRods = [];
  for (const s of [1, -1]) { const r = cylY(0.007, 2.85, M.machined, car, s * 0.95, 1.27, 0.11); W.pullRods.push(r); }

  // =========== ROPES (car side, counterweight side, arcs over sheaves) ===========
  const ropes = new THREE.Group(); root.add(ropes); W.ropes = ropes;
  W.ropeMeshes = D.ROPE_XS.map(() => ({ stub: null, upper: null, cwt: null }));
  // Arc portion over traction sheave and deflector (static path)
  const M0 = new THREE.Vector2(D.SHEAVE_Z, D.SHEAVE_Y), D0 = new THREE.Vector2(D.DEF_Z, D.DEF_Y);
  // solve (D-M).n = rM - rD with n = (cos a, sin a), a in (pi/2, pi) ; coordinates (z, y)
  let alpha = Math.PI * 0.75;
  for (let it = 0; it < 60; it++) {
    const f = (D0.x - M0.x) * Math.cos(alpha) + (D0.y - M0.y) * Math.sin(alpha) - (D.SHEAVE_R - D.DEF_R);
    const df = -(D0.x - M0.x) * Math.sin(alpha) + (D0.y - M0.y) * Math.cos(alpha);
    alpha -= f / df;
  }
  W.alpha = alpha;
  function arcPts() {
    const pts = [];
    for (let i = 0; i <= 24; i++) { const a = (alpha * i) / 24; pts.push([M0.x + D.SHEAVE_R * Math.cos(a), M0.y + D.SHEAVE_R * Math.sin(a)]); }
    for (let i = 0; i <= 10; i++) { const a = alpha + ((Math.PI - alpha) * i) / 10; pts.push([D0.x + D.DEF_R * Math.cos(a), D0.y + D.DEF_R * Math.sin(a)]); }
    return pts;
  }
  const ap = arcPts();
  // arc length for texture repeat
  let arcLen = 0; for (let i = 1; i < ap.length; i++) arcLen += Math.hypot(ap[i][0] - ap[i - 1][0], ap[i][1] - ap[i - 1][1]);
  W.arcLen = arcLen;
  W.ropeArcs = [];
  const ropeArcMat = clipWith(M.ropeStatic, CLIP.sheave); ropeArcMat.side = THREE.FrontSide;
  W.ropeCaps = new THREE.Group(); ropes.add(W.ropeCaps);
  for (const rx of D.ROPE_XS) { const c = new THREE.Mesh(new THREE.CircleGeometry(D.ROPE_R * 0.98, 16), M.machined); c.position.set(rx, D.SHEAVE_Y + D.SHEAVE_R, D.SHEAVE_Z + 0.0005); W.ropeCaps.add(c);
    for (let k = 0; k < 7; k++) { const a = (k / 7) * Math.PI * 2; const w = new THREE.Mesh(new THREE.CircleGeometry(D.ROPE_R * 0.22, 8), M.steelDark); w.position.set(rx + Math.cos(a) * D.ROPE_R * 0.62, D.SHEAVE_Y + D.SHEAVE_R + Math.sin(a) * D.ROPE_R * 0.62, D.SHEAVE_Z + 0.0008); W.ropeCaps.add(w); } }
  for (const rx of D.ROPE_XS) {
    const pts = ap.map(([z, y]) => new THREE.Vector3(rx, y, z));
    const path = new THREE.CurvePath(); for (let i = 1; i < pts.length; i++) path.add(new THREE.LineCurve3(pts[i - 1], pts[i]));
    const m = mesh(new THREE.TubeGeometry(path, 200, D.ROPE_R, 8, false), ropeArcMat, ropes);
    W.ropeArcs.push(m);
  }
  M.ropeStatic.map.repeat.set(arcLen / D.LAY, 1); M.ropeStatic.bumpMap.repeat.copy(M.ropeStatic.map.repeat);
  W.cwtRopeTopY = D.DEF_Y; // rope leaves deflector vertically at (z = DEF_Z - DEF_R)

  // frayed wire ends (pre-break detail)
  const fray = new THREE.Group(); ropes.add(fray); W.fray = fray;
  const frnd = mulberry32(3);
  for (let i = 0; i < 9; i++) {
    const a = frnd() * Math.PI * 2, len = 0.02 + frnd() * 0.035;
    const pts = [new THREE.Vector3(0, 0, 0), new THREE.Vector3(Math.cos(a) * 0.006, 0.004, Math.sin(a) * 0.006), new THREE.Vector3(Math.cos(a) * len, 0.01 + frnd() * 0.02, Math.sin(a) * len)];
    tubeAlong(pts, 0.0009, M.wire, fray, 8);
  }

  // =========== COUNTERWEIGHT ===========
  const cwt = new THREE.Group(); root.add(cwt); W.cwt = cwt;
  for (const s of [1, -1]) boxMM(s * 0.42, 0, D.CWT_Z - 0.1, s * 0.5, D.CWT_H, D.CWT_Z + 0.1, M.darkPaint, cwt);
  boxMM(-0.5, D.CWT_H - 0.14, D.CWT_Z - 0.1, 0.5, D.CWT_H, D.CWT_Z + 0.1, M.darkPaint, cwt);
  boxMM(-0.5, 0, D.CWT_Z - 0.1, 0.5, 0.16, D.CWT_Z + 0.1, M.darkPaint, cwt);
  const plateRnd = mulberry32(9);
  for (let y = 0.17; y < D.CWT_H - 0.2; y += 0.062) {
    const p = boxMM(-0.415, y, D.CWT_Z - 0.085, 0.415, y + 0.058, D.CWT_Z + 0.085, M.castIron, cwt);
    p.position.x += (plateRnd() - 0.5) * 0.004;
  }
  // tie rods holding plates
  for (const s of [1, -1]) cylY(0.01, D.CWT_H, M.machined, cwt, s * 0.3, D.CWT_H / 2, D.CWT_Z + 0.09);
  for (const s of [1, -1]) for (const yy of [0.1, D.CWT_H - 0.08]) boxMM(s * 0.5, yy - 0.05, D.CWT_Z - 0.05, s * (D.CWT_RAIL_X + 0.04 - 0.045) * 1.0, yy + 0.05, D.CWT_Z + 0.05, M.polyurethane, cwt);
  boxMM(-0.24, D.CWT_H, D.CWT_Z - 0.06, 0.24, D.CWT_H + 0.03, D.CWT_Z + 0.06, M.steelDark, cwt);
  for (const rx of D.ROPE_XS) {
    mesh(helixGeo(0.018, 0.0035, 0.13, 6), M.spring, cwt, rx, D.CWT_H + 0.03, D.CWT_Z);
    const sock = mesh(new THREE.CylinderGeometry(0.011, 0.018, 0.15, 12), M.castIron, cwt, rx, D.CWT_H + 0.27, D.CWT_Z); sock.scale.z = 0.6;
  }
  boxMM(-0.4, 0, D.CWT_Z - 0.04, 0.4, -0.05, D.CWT_Z + 0.04, M.steelDark, cwt); // striker
  anchor(cwt, 'cwt', -0.42, 1.6, D.CWT_Z + 0.1, A);

  // =========== PIT: buffers + governor tension sheave ===========
  const pit = new THREE.Group(); root.add(pit); W.pit = pit;
  const bufMat = clipWith(M.safetyYellow, CLIP.buffer), bufChrome = clipWith(M.stainlessPolished, CLIP.buffer), bufOil = clipWith(M.oil, CLIP.buffer);
  W.carBuffers = [];
  for (const bx of [-0.45, 0.45]) {
    const g = new THREE.Group(); g.position.set(bx, D.PIT, 0); pit.add(g);
    boxMM(-0.14, 0, -0.14, 0.14, 0.02, 0.14, M.steelDark, g);
    mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.6, 32, 1, true), bufMat, g, 0, 0.32, 0);
    mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.01, 32), bufMat, g, 0, 0.62, 0);
    const oil = mesh(new THREE.CylinderGeometry(0.068, 0.068, 0.5, 32), bufOil, g, 0, 0.27, 0);
    // orifice tube (inner, stepped)
    mesh(new THREE.CylinderGeometry(0.02, 0.026, 0.5, 16), clipWith(M.machined, CLIP.buffer), g, 0, 0.27, 0);
    const plunger = new THREE.Group(); g.add(plunger);
    mesh(new THREE.CylinderGeometry(0.045, 0.045, 0.62, 32), bufChrome, plunger, 0, 0.62, 0);
    mesh(new THREE.CylinderGeometry(0.066, 0.066, 0.04, 32), clipWith(M.steelDark, CLIP.buffer), plunger, 0, 0.32, 0); // piston head
    mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.06, 32), M.rubber, plunger, 0, 0.96, 0);
    W.carBuffers.push({ g, plunger, oil });
  }
  anchor(pit, 'buffer', 0.52, D.PIT + 0.55, 0.07, A);
  // counterweight buffer
  cylY(0.07, 0.45, M.safetyYellow, pit, 0, D.PIT + 0.25, D.CWT_Z);
  cylY(0.08, 0.05, M.rubber, pit, 0, D.PIT + 0.5, D.CWT_Z);
  // governor tension sheave
  const tens = new THREE.Group(); tens.position.set(D.GOV_X, D.PIT + 0.6, D.GOV_Z); pit.add(tens); W.tension = tens;
  const tSheave = mesh(latheX(sheaveProfile(D.GOV_R, 0.05, 1, 0.006)), M.castIron, tens); W.tensionSheave = tSheave;
  boxMM(-0.08, -0.6, -0.04, -0.06, 0.05, 0.04, M.darkPaint, tens);
  boxMM(-0.08, -0.1, -0.35, -0.06, -0.05, 0.2, M.darkPaint, tens); // weighted arm
  boxMM(-0.12, -0.2, -0.38, 0.0, -0.02, -0.25, M.castIron, tens);
  anchor(pit, 'tensionSheave', D.GOV_X - 0.06, D.PIT + 0.6, D.GOV_Z, A);

  // =========== MACHINE ROOM ===========
  const mr = new THREE.Group(); root.add(mr); W.mr = mr;
  const MR = D.MR;
  const mrMat = M.concrete.clone(); mrMat.color.set(0xd8d6cf);
  boxMM(-3.2, MR - 0.35, -2.6, 3.2, MR, 2.4, M.paintedFloor, mr, 2.5); // slab
  W.mrWallBack = boxMM(-3.2, MR, -2.85, 3.2, MR + 3.3, -2.6, mrMat, mr, 3);
  W.mrWallLeft = boxMM(-3.45, MR, -2.85, -3.2, MR + 3.3, 2.65, mrMat, mr, 3);
  W.mrWallRight = boxMM(3.2, MR, -2.85, 3.45, MR + 3.3, 2.65, mrMat, mr, 3);
  W.mrWallFront = boxMM(-3.45, MR, 2.4, 3.45, MR + 3.3, 2.65, mrMat, mr, 3);
  W.mrCeil = boxMM(-3.45, MR + 3.3, -2.85, 3.45, MR + 3.5, 2.65, mrMat, mr, 3);
  // hoisting beam
  boxMM(-0.1, MR + 3.05, -2.6, 0.1, MR + 3.3, 2.4, M.safetyYellow, mr);
  // ceiling light fixtures
  for (const lx of [-1.6, 1.6]) { boxMM(lx - 0.6, MR + 3.22, -0.1, lx + 0.6, MR + 3.3, 0.1, M.darkPaint, mr); boxMM(lx - 0.56, MR + 3.2, -0.06, lx + 0.56, MR + 3.22, 0.06, M.lampTube, mr); }
  // controller cabinet
  boxMM(-2.9, MR, -2.6, -1.9, MR + 2.0, -2.15, M.cabinet, mr);
  boxMM(-2.42, MR + 0.2, -2.152, -2.38, MR + 1.8, -2.148, M.darkPaint, mr);
  boxMM(-2.7, MR + 1.6, -2.152, -2.55, MR + 1.75, -2.148, M.redPaint, mr);
  // main switch
  boxMM(-1.6, MR + 1.2, -2.6, -1.3, MR + 1.6, -2.45, M.cabinet, mr);
  boxMM(-1.5, MR + 1.3, -2.45, -1.4, MR + 1.5, -2.38, M.redPaint, mr);
  // floor rope holes (dark rims)
  boxMM(-0.25, MR - 0.001, -0.05, 0.25, MR + 0.002, 0.05, M.blackPlastic, mr);
  boxMM(-0.25, MR - 0.001, D.CWT_Z - 0.05, 0.25, MR + 0.002, D.CWT_Z + 0.05, M.blackPlastic, mr);

  // ---- traction machine (gearless): bedplate, sheave, brake drum, motor ----
  const mach = new THREE.Group(); mr.add(mach); W.machine = mach;
  boxMM(-0.85, MR, -1.2, 1.1, MR + 0.06, 0.18, M.darkPaint, mach);
  for (const zz of [-1.15, 0.13]) boxMM(-0.85, MR + 0.06, zz - 0.05, 1.1, MR + 0.18, zz + 0.05, M.darkPaint, mach);
  // rubber isolation pads
  for (const xx of [-0.75, 1.0]) for (const zz of [-1.15, 0.13]) boxMM(xx - 0.06, MR - 0.0, zz - 0.06, xx + 0.06, MR + 0.02, zz + 0.06, M.rubber, mach);
  // pedestals
  for (const xx of [-0.68, 0.98]) {
    boxMM(xx - 0.07, MR + 0.18, D.SHEAVE_Z - 0.18, xx + 0.07, D.SHEAVE_Y - 0.05, D.SHEAVE_Z + 0.18, M.machinePaint, mach);
    cylX(0.11, 0.16, M.machinePaint, mach, xx, D.SHEAVE_Y, D.SHEAVE_Z);
  }
  cylX(0.055, 1.75, M.machined, mach, 0.15, D.SHEAVE_Y, D.SHEAVE_Z);
  // rotating assembly: sheave + brake drum + rotor
  const spin = new THREE.Group(); spin.position.set(0, D.SHEAVE_Y, D.SHEAVE_Z); mach.add(spin); W.spin = spin;
  const sheaveMat = clipWith(M.castIron, CLIP.sheave);
  const sheave = mesh(latheX(sheaveProfile(D.SHEAVE_R, 0.42, 6, D.ROPE_R * 1.08), 96), sheaveMat, spin);
  // bolt circles on both sheave faces (make rotation readable)
  for (let i = 0; i < 10; i++) { const a = (i / 10) * Math.PI * 2; for (const fx of [-0.235, 0.235]) cylX(0.012, 0.02, M.steelDark, spin, fx, Math.cos(a) * 0.12, Math.sin(a) * 0.12, 6); }
  for (const fx of [-0.23, 0.23]) cylX(0.085, 0.012, M.machined, spin, fx, 0, 0, 32);
  anchor(spin, 'sheave', -0.21, 0, -D.SHEAVE_R * 0.4, A); // will be re-positioned to world-fixed point below
  A.sheave.parent.remove(A.sheave); anchor(mach, 'sheave', -0.22, D.SHEAVE_Y + D.SHEAVE_R * 0.75, D.SHEAVE_Z + D.SHEAVE_R * 0.4, A);
  anchor(mach, 'sheaveGroove', -0.15, D.SHEAVE_Y + D.SHEAVE_R + 0.005, D.SHEAVE_Z + 0.02, A);
  // brake drum
  const drum = cylX(0.29, 0.18, M.machined, spin, -0.4, 0, 0, 64);
  cylX(0.12, 0.2, M.castIron, spin, -0.4, 0, 0);
  // motor rotor (inside housing) with surface magnets
  const rotor = new THREE.Group(); spin.add(rotor); W.rotor = rotor;
  cylX(0.27, 0.48, M.steelDark, rotor, 0.55, 0, 0, 64);
  for (let i = 0; i < 16; i++) {
    const a = (i / 16) * Math.PI * 2;
    const mg = boxMM(0.32, -0.04, 0.272, 0.78, 0.04, 0.29, i % 2 ? M.magnet : M.steel, rotor);
    mg.geometry.translate(0, 0, 0); const g2 = new THREE.Group(); g2.rotation.x = a; g2.add(mg); rotor.add(g2);
  }
  anchor(mach, 'rotor', 0.6, D.SHEAVE_Y - 0.12, D.SHEAVE_Z + 0.26, A);
  // stator (static): laminated core with copper windings - clipped in cutaway
  const statMat = clipWith(M.lamination, CLIP.motorA, CLIP.motorB);
  const copperMat = clipWith(M.copper, CLIP.motorA, CLIP.motorB);
  for (const m of [statMat, copperMat]) m.clipIntersection = true;
  const stator = new THREE.Group(); stator.position.set(0, D.SHEAVE_Y, D.SHEAVE_Z); mach.add(stator);
  const statorRing = new THREE.Mesh(latheX([[0.3, 0.3], [0.385, 0.3], [0.385, 0.8], [0.3, 0.8], [0.3, 0.3]], 96), statMat); stator.add(statorRing);
  W.coilMats = [];
  for (let i = 0; i < 24; i++) {
    const a = (i / 24) * Math.PI * 2; const g = new THREE.Group(); g.rotation.x = a; stator.add(g);
    const cm = copperMat.clone(); cm.clippingPlanes = copperMat.clippingPlanes; cm.clipIntersection = true; cm.emissive = new THREE.Color(0xff9a5a); cm.emissiveIntensity = 0; W.coilMats.push({ m: cm, a });
    mesh(new THREE.BoxGeometry(0.52, 0.03, 0.05), cm, g, 0.55, 0, 0.33);
    // end-turns
    const et = new THREE.Mesh(new THREE.TorusGeometry(0.028, 0.011, 8, 16, Math.PI), cm); et.rotation.y = Math.PI / 2; et.position.set(0.81, 0, 0.33); et.rotation.z = 0; g.add(et);
    const et2 = et.clone(); et2.position.x = 0.29; et2.rotation.y = -Math.PI / 2; g.add(et2);
  }
  anchor(mach, 'stator', 0.62, D.SHEAVE_Y + 0.34, D.SHEAVE_Z + 0.06, A);
  // motor housing (clipped quarter in cutaway)
  const housMat = clipWith(M.machinePaint, CLIP.motorA, CLIP.motorB); housMat.clipIntersection = true;
  W.housingMat = housMat;
  const hous = new THREE.Group(); hous.position.set(0, D.SHEAVE_Y, D.SHEAVE_Z); mach.add(hous);
  hous.add(new THREE.Mesh(latheX([[0.43, 0.26], [0.43, 0.84]], 96), housMat));
  hous.add(new THREE.Mesh(latheX([[0.06, 0.26], [0.43, 0.26]], 96), housMat));
  hous.add(new THREE.Mesh(latheX([[0.43, 0.84], [0.33, 0.9], [0.08, 0.9]], 96), housMat));
  for (let i = 0; i < 20; i++) { const g = new THREE.Group(); g.rotation.x = (i / 20) * Math.PI * 2; hous.add(g); mesh(new THREE.BoxGeometry(0.5, 0.012, 0.03), housMat, g, 0.55, 0, 0.44); }
  // terminal box + encoder
  boxMM(0.45, D.SHEAVE_Y + 0.42, D.SHEAVE_Z - 0.1, 0.68, D.SHEAVE_Y + 0.56, D.SHEAVE_Z + 0.1, M.darkPaint, mach);
  cylX(0.06, 0.08, M.blackPlastic, mach, 1.1, D.SHEAVE_Y, D.SHEAVE_Z);
  anchor(mach, 'motor', 0.7, D.SHEAVE_Y + 0.3, D.SHEAVE_Z + 0.3, A);
  // machine brake: two arms with shoes, compression springs, electromagnet on top
  const brake = new THREE.Group(); brake.position.set(-0.4, D.SHEAVE_Y, D.SHEAVE_Z); mach.add(brake); W.brake = brake;
  W.brakeArms = [];
  for (const s of [1, -1]) {
    const pivot = new THREE.Group(); pivot.position.set(0, -0.42, s * 0.36); brake.add(pivot);
    const arm = new THREE.Group(); pivot.add(arm);
    boxMM(-0.05, 0, -0.025, 0.05, 0.78, 0.025, M.darkPaint, arm);
    // shoe (curved) with lining
    const shoe = new THREE.Mesh(new THREE.CylinderGeometry(0.312, 0.312, 0.15, 32, 1, true, s > 0 ? -0.55 : Math.PI - 0.55, 1.1), M.darkPaint);
    shoe.rotation.z = Math.PI / 2; shoe.position.set(0, 0.42, -s * 0.36); shoe.material = M.steelDark.clone(); shoe.material.side = THREE.DoubleSide; arm.add(shoe);
    const lining = new THREE.Mesh(new THREE.CylinderGeometry(0.293, 0.293, 0.15, 32, 1, true, s > 0 ? -0.5 : Math.PI - 0.5, 1.0), M.brakeLining);
    lining.material = M.brakeLining.clone(); lining.material.side = THREE.DoubleSide;
    lining.rotation.z = Math.PI / 2; lining.position.set(0, 0.42, -s * 0.36); arm.add(lining);
    for (let k = 1; k < 4; k++) { const rr = 0.293 + k * 0.006; const ring = new THREE.Mesh(new THREE.CylinderGeometry(rr, rr, 0.15, 32, 1, true, s > 0 ? -0.5 : Math.PI - 0.5, 1.0), lining.material); ring.rotation.z = Math.PI / 2; ring.position.copy(lining.position); arm.add(ring); }
    // rotate shoes so they face drum: CylinderGeometry thetaStart around Y; after rotZ the axis is X.
    cylX(0.02, 0.14, M.machined, pivot, 0, 0, 0);
    boxMM(-0.05, -0.04, -0.04, 0.05, 0.0, 0.04, M.darkPaint, pivot);
    W.brakeArms.push({ pivot, s });
  }
  // spring rod across the top with two springs, and the magnet
  W.brakeSprings = [];
  cylZ(0.01, 0.95, M.machined, brake, 0, 0.38, 0);
  for (const s of [1, -1]) { const sp = mesh(helixGeo(0.03, 0.006, 0.14, 7), M.spring, brake, 0, 0.38, s * 0.42); sp.rotation.x = s > 0 ? Math.PI / 2 : -Math.PI / 2; W.brakeSprings.push({ sp, s }); }
  boxMM(-0.09, 0.3, -0.13, 0.09, 0.48, 0.13, M.darkPaint, brake); // electromagnet housing
  boxMM(-0.095, 0.48, -0.06, 0.095, 0.52, 0.06, M.redPaint, brake);
  W.brakePlunger = boxMM(-0.03, 0.26, -0.03, 0.03, 0.31, 0.03, M.machined, brake);
  anchor(brake, 'brake', 0, 0.5, 0.15, A);
  anchor(brake, 'brakeShoe', 0, 0.0, 0.31, A);
  anchor(brake, 'brakeMagnet', 0, 0.45, 0.13, A);
  anchor(brake, 'brakeSpring', 0, 0.38, 0.45, A);
  // deflector sheave on brackets
  const defl = new THREE.Group(); defl.position.set(0, D.DEF_Y, D.DEF_Z); mach.add(defl); W.deflector = defl;
  mesh(latheX(sheaveProfile(D.DEF_R, 0.42, 6, D.ROPE_R * 1.08), 64), M.castIron, defl);
  for (const xx of [-0.3, 0.3]) boxMM(xx - 0.03, MR + 0.18 - D.DEF_Y, -0.08, xx + 0.03, 0.04, 0.08, M.machinePaint, defl);
  cylX(0.04, 0.66, M.machined, defl, 0, 0, 0);
  anchor(mach, 'deflector', -0.22, D.DEF_Y, D.DEF_Z - 0.1, A);

  // ---- overspeed governor (centrifugal, crescent flyweights on the sheave face) ----
  const gov = new THREE.Group(); gov.position.set(D.GOV_X, D.GOV_Y, D.GOV_Z); mr.add(gov); W.gov = gov;
  const govClip = clipWith(M.redPaint, CLIP.gov); W.govCoverMat = govClip;
  const baseY = MR - D.GOV_Y;
  boxMM(-0.09, baseY, -0.26, 0.12, baseY + 0.03, 0.26, M.darkPaint, gov); // base plate
  for (const zz of [-0.2, 0.2]) cylY(0.008, 0.012, M.steelDark, gov, 0.1, baseY + 0.036, zz, 6); // anchor bolts
  // cast frame (A-shape) behind the wheel, carrying the shaft
  const frameShape = [[baseY + 0.03, -0.12], [baseY + 0.03, 0.12], [0.03, 0.035], [0.03, -0.035]];
  mesh(prismX(frameShape, 0.035, 0.065), M.castIron, gov);
  cylX(0.03, 0.04, M.castIron, gov, 0.05, 0, 0, 24); // bearing boss
  cylX(0.014, 0.13, M.machined, gov, 0.01, 0, 0, 16); // shaft
  const gw = new THREE.Group(); gov.add(gw); W.govWheel = gw;
  mesh(latheX(sheaveProfile(D.GOV_R, 0.05, 1, 0.0072), 72), M.castIron, gw);
  cylX(0.035, 0.07, M.machined, gw, -0.005, 0, 0, 24); // hub
  // crescent flyweights: annular sectors pivoted near one end
  W.flyweights = [];
  const FX0 = -0.046, FX1 = -0.032;
  for (let k = 0; k < 2; k++) {
    const holder = new THREE.Group(); holder.rotation.x = k * Math.PI; gw.add(holder);
    const a0 = 0.35, a1 = a0 + 1.75, r0 = 0.074, r1 = 0.124;
    const pa = a0 + 0.12, pr = 0.099; const py = Math.cos(pa) * pr, pz = Math.sin(pa) * pr;
    const poly = [];
    for (let i = 0; i <= 16; i++) { const a = a0 + (a1 - a0) * i / 16; poly.push([Math.cos(a) * r1 - py, Math.sin(a) * r1 - pz]); }
    for (let i = 16; i >= 0; i--) { const a = a0 + (a1 - a0) * i / 16; poly.push([Math.cos(a) * r0 - py, Math.sin(a) * r0 - pz]); }
    const piv = new THREE.Group(); piv.position.set(0, py, pz); holder.add(piv);
    const arm = new THREE.Group(); piv.add(arm);
    mesh(prismX(poly, FX0, FX1), M.machined, arm);
    // weight bulge at the free end
    const fa = a1 - 0.25; cylX(0.017, 0.02, M.steel, arm, (FX0 + FX1) / 2 - 0.002, Math.cos(fa) * 0.1 - py, Math.sin(fa) * 0.1 - pz, 20);
    cylX(0.008, 0.03, M.steelDark, piv, (FX0 + FX1) / 2, 0, 0, 12); // pivot pin
    // choose the rotation sign that moves the free end outward
    const fe = new THREE.Vector2(Math.cos(a1) * 0.1 - py, Math.sin(a1) * 0.1 - pz);
    const rot = (v, phi) => new THREE.Vector2(v.x * Math.cos(phi) - v.y * Math.sin(phi), v.x * Math.sin(phi) + v.y * Math.cos(phi));
    const test = rot(fe, 0.2).add(new THREE.Vector2(py, pz)).length() > fe.clone().add(new THREE.Vector2(py, pz)).length() ? 1 : -1;
    W.flyweights.push({ arm, s: test });
    // tension spring from free end to the hub (stretches as weights open)
    const sp = mesh(helixGeo(0.006, 0.0014, 1, 9), M.spring, holder); W.flyweights[W.flyweights.length - 1].spring = sp;
    W.flyweights[W.flyweights.length - 1].geo = { py, pz, fa: a1 - 0.12 };
  }
  // trip pawl above the wheel (struck by an opened flyweight)
  const latch = new THREE.Group(); latch.position.set(-0.04, D.GOV_R + 0.035, -0.05); gov.add(latch); W.govLatch = latch;
  boxMM(-0.006, -0.006, 0.0, 0.006, 0.006, 0.1, M.safetyYellow, latch);
  boxMM(-0.006, -0.03, 0.0, 0.006, 0.0, 0.012, M.safetyYellow, latch);
  boxMM(-0.012, 0.0, 0.085, 0.07, 0.012, 0.11, M.castIron, gov).position.set(0.03, D.GOV_R + 0.04, 0.05);
  // rope gripping jaws on the car-side run (z = -GOV_R), below the wheel
  boxMM(-0.025, -0.27, -D.GOV_R - 0.034, 0.025, -0.12, -D.GOV_R - 0.008, M.steelDark, gov);
  const jaw = new THREE.Group(); jaw.position.set(0, -0.12, -D.GOV_R + 0.02); gov.add(jaw); W.govJaw = jaw;
  boxMM(-0.025, -0.15, 0.0, 0.025, 0.0, 0.026, M.machined, jaw);
  boxMM(-0.03, -0.16, 0.026, 0.03, 0.01, 0.038, M.safetyYellow, jaw);
  boxMM(-0.03, -0.29, -D.GOV_R - 0.05, 0.065, -0.1, -D.GOV_R - 0.034, M.castIron, gov); // jaw bracket
  // electrical overspeed switch (small box with roller lever) on the frame side
  boxMM(0.02, 0.02, D.GOV_R + 0.045, 0.07, 0.075, D.GOV_R + 0.085, M.blackPlastic, gov);
  boxMM(-0.03, 0.04, D.GOV_R + 0.055, 0.02, 0.048, D.GOV_R + 0.065, M.steelDark, gov);
  // guard: sheet-metal hood over the upper rim only (face stays visible); removed in cutaway
  const hood = new THREE.Mesh(new THREE.CylinderGeometry(D.GOV_R + 0.03, D.GOV_R + 0.03, 0.08, 48, 1, true, -Math.PI / 2 + 0.15, Math.PI - 0.3), govClip);
  hood.rotation.z = Math.PI / 2; hood.position.x = -0.005; gov.add(hood);
  for (const hx of [-0.045, 0.035]) { const ring = new THREE.Mesh(new THREE.RingGeometry(D.GOV_R - 0.01, D.GOV_R + 0.03, 48, 1, 0.15, Math.PI - 0.3), govClip); ring.rotation.y = -Math.PI / 2; ring.rotation.z = 0; ring.position.x = hx; gov.add(ring); }
  W.govCover = [hood];
  anchor(gov, 'governor', -0.05, D.GOV_R * 0.55, D.GOV_R * 0.55, A);
  anchor(gov, 'flyweightHub', -0.05, 0, 0, A);
  anchor(gw, 'flyweight', -0.05, 0.1, -0.05, A);
  anchor(gov, 'govJaw', 0, -0.17, -D.GOV_R + 0.035, A);

  // governor ropes (rebuilt per frame)
  W.govRopes = { upper: null, lower: null, free: null };

  // =========== LOBBY (ground floor, outside the front wall) ===========
  const lobby = new THREE.Group(); root.add(lobby); W.lobby = lobby;
  const ZL = D.SHAFT_ZF + D.WALL;
  boxMM(-5, -0.05, ZL, 5, 0, 9, M.stone, lobby, 1.2);
  boxMM(-5, 3.2, ZL, 5, 3.3, 9, M.ceiling, lobby);
  // finished wall around landing door
  boxMM(-5, 0, ZL, -0.68, 3.2, ZL + 0.03, M.wallPanel, lobby, 1.2);
  boxMM(0.68, 0, ZL, 5, 3.2, ZL + 0.03, M.wallPanel, lobby, 1.2);
  boxMM(-0.68, 2.35, ZL, 0.68, 3.2, ZL + 0.03, M.wallPanel, lobby, 1.2);
  // stainless architrave
  boxMM(-0.68, 0, ZL, -0.55, 2.35, ZL + 0.05, M.stainless, lobby);
  boxMM(0.55, 0, ZL, 0.68, 2.35, ZL + 0.05, M.stainless, lobby);
  boxMM(-0.68, 2.2, ZL, 0.68, 2.35, ZL + 0.05, M.stainless, lobby);
  // hall call buttons + hall lantern + floor indicator
  boxMM(0.85, 1.0, ZL + 0.03, 0.97, 1.3, ZL + 0.045, M.stainlessDark, lobby);
  cylZ(0.018, 0.012, M.buttonLit, lobby, 0.91, 1.2, ZL + 0.05, 20); cylZ(0.018, 0.012, M.stainlessPolished, lobby, 0.91, 1.1, ZL + 0.05, 20);
  boxMM(-0.2, 2.45, ZL + 0.03, 0.2, 2.6, ZL + 0.045, M.glassDark, lobby);
  W.lantern = boxMM(-0.05, 2.49, ZL + 0.046, 0.05, 2.56, ZL + 0.05, M.buttonLit.clone(), lobby);
  // ceiling downlights (emissive discs) + one practical light
  for (const lx of [-2, 0, 2]) for (const lz of [2.5, 5]) { const d = new THREE.Mesh(new THREE.CircleGeometry(0.1, 24), M.lightPanel); d.rotation.x = Math.PI / 2; d.position.set(lx, 3.199, lz); lobby.add(d); }
  anchor(lobby, 'landingDoor', 0.3, 1.2, ZL + 0.05, A);

  // =========== MACRO ROPE STAGE (rope construction, x = -40) ===========
  const macro = new THREE.Group(); macro.position.set(-40, 10, 0); root.add(macro); W.macro = macro;
  buildMacroRope(macro, M, A);

  // =========== HYDRAULIC vs TRACTION STAGE (x = 40) ===========
  const cmp = new THREE.Group(); cmp.position.set(40, 0, 0); root.add(cmp); W.cmp = cmp;
  W.cmpParts = buildComparison(cmp, M, A);

  // =========== TECHNICIAN (translucent stand-in figure) ===========
  W.tech = buildTechnician(M); root.add(W.tech.g);

  // flashlight beam cone
  const beamMat = new THREE.MeshBasicMaterial({ color: 0xfff4dc, transparent: true, opacity: 0.12, depthWrite: false, side: THREE.DoubleSide });
  const beam = new THREE.Mesh(new THREE.ConeGeometry(0.22, 1.2, 32, 1, true), beamMat); beam.geometry.translate(0, -0.6, 0); beam.geometry.rotateX(-Math.PI / 2);
  W.beam = beam; root.add(beam); beam.visible = false;

  // inspection gauge (rope caliper)
  const gauge = new THREE.Group(); root.add(gauge); W.gauge = gauge; gauge.visible = false;
  boxMM(-0.01, -0.06, -0.004, 0.01, 0.06, 0.004, M.stainlessPolished, gauge);
  boxMM(-0.01, 0.05, -0.004, 0.05, 0.06, 0.004, M.stainlessPolished, gauge);
  boxMM(-0.01, -0.06, -0.004, 0.05, -0.05, 0.004, M.stainlessPolished, gauge);

  // ---------------- per-frame update ----------------
  const tmpV = new THREE.Vector3();
  function ropeTube(points, mat, seg = 24) {
    const curve = new THREE.CatmullRomCurve3(points, false, 'centripetal');
    return new THREE.TubeGeometry(curve, seg, D.ROPE_R, 8, false);
  }
  function setGeo(m, geo) { if (m.geometry) m.geometry.dispose(); m.geometry = geo; }
  function ensure(obj, key, mat, parent) { if (!obj[key]) { obj[key] = new THREE.Mesh(new THREE.BufferGeometry(), mat); obj[key].castShadow = true; obj[key].receiveShadow = true; parent.add(obj[key]); } return obj[key]; }
  function setRepeat(mat, len, offset) {
    mat.map.repeat.set(len / D.LAY, 1); mat.bumpMap.repeat.set(len / D.LAY, 1);
    mat.map.offset.set(offset, 0); mat.bumpMap.offset.set(offset, 0);
  }

  W.update = function (S) {
    // ---- car ----
    const carY = S.carY;
    car.position.set(S.carShakeX || 0, carY, 0);
    const cwtB = S.cwtY ?? cwtBottomFor(carY);
    cwt.position.y = cwtB;
    // travel since reference (for rope textures and sheave rotation)
    const travel = S.ropeTravel ?? carY;
    spin.rotation.x = -travel / D.SHEAVE_R;
    defl.rotation.x = -travel / D.DEF_R;
    for (const r of W.rollers) { r.r1.rotation.y = 0; r.r1.rotation.z = 0; r.r1.rotation.x = Math.PI / 2; r.r1.rotateY(carY / 0.035); r.r2.rotation.x = carY / 0.03; r.r3.rotation.x = carY / 0.03; }

    // ---- suspension ropes ----
    const hitchY = carY + D.HITCH;
    const topY = D.SHEAVE_Y;
    const br = S.ropeBreak; // null or {stubLen, upperEndY, whip, droop}
    D.ROPE_XS.forEach((rx, i) => {
      const rm = W.ropeMeshes[i];
      const stub = ensure(rm, 'stub', M.ropeCar, ropes);
      const upper = ensure(rm, 'upper', M.ropeCarUpper || (M.ropeCarUpper = M.ropeCar.clone()), ropes);
      const cw = ensure(rm, 'cwt', M.ropeCwt, ropes);
      const brk = br ? br.y0 : hitchY + 1.2; // break point height (on the car-side run)
      if (!br) {
        const stubLen = 1.2;
        setGeo(stub, ropeTube([new THREE.Vector3(rx, hitchY, 0), new THREE.Vector3(rx, hitchY + stubLen, 0)], null, 2));
        setGeo(upper, ropeTube([new THREE.Vector3(rx, hitchY + stubLen, 0), new THREE.Vector3(rx, topY, 0)], null, 2));
      } else {
        const ph = i * 0.9;
        const stubLen = br.stubLen;
        // car stub: droops sideways as it loses tension
        const pts = [];
        for (let k = 0; k <= 6; k++) { const u = k / 6; const bend = br.droop * u * u; pts.push(new THREE.Vector3(rx + Math.sin(ph) * bend * 0.35, hitchY + stubLen * u * (1 - 0.25 * br.droop), 0.12 * bend + Math.cos(ph) * bend * 0.2)); }
        setGeo(stub, ropeTube(pts, null, 18));
        // upper free end recoils upward and whips
        const ue = br.upperEndY + i * 0.03 * br.spread;
        const up = [];
        for (let k = 0; k <= 8; k++) { const u = k / 8; const y = lerp(ue, topY, u); const amp = br.whip * (1 - u) * (1 - u); up.push(new THREE.Vector3(rx + Math.sin(ph + u * 6 + br.phase) * amp * 0.5, y, Math.cos(ph * 1.7 + u * 5 + br.phase) * amp)); }
        setGeo(upper, ropeTube(up, null, 24));
      }
      const cTop = cwtB + D.CWT_H + 0.35;
      const cz = D.CWT_Z;
      setGeo(cw, ropeTube([new THREE.Vector3(rx, cTop, cz), new THREE.Vector3(rx, D.DEF_Y, cz)], null, 2));
    });
    const stubL = br ? br.stubLen : 1.2;
    setRepeat(M.ropeCar, stubL, 0);
    setRepeat(M.ropeCarUpper, topY - hitchY - stubL, 0);
    setRepeat(M.ropeCwt, D.DEF_Y - (cwtB + D.CWT_H + 0.35), 0);
    M.ropeStatic.map.offset.x = -travel / D.LAY; M.ropeStatic.bumpMap.offset.x = M.ropeStatic.map.offset.x;
    fray.visible = (S.fray || 0) > 0.001;
    if (fray.visible) { fray.position.set(D.ROPE_XS[2], (br ? br.y0 : hitchY + 1.2), 0); fray.scale.setScalar(S.fray); }

    // ---- governor + governor rope ----
    const gTravel = S.govTravel ?? travel;
    gw.rotation.x = S.govAngle ?? (-gTravel / D.GOV_R);
    tSheave.rotation.x = -gTravel / D.GOV_R;
    const fo = clamp(S.flyOpen || 0);
    for (const f of W.flyweights) {
      f.arm.rotation.x = f.s * fo * 0.32;
      // spring from free end (rotated) to hub
      const { py, pz, fa } = f.geo; const fx = Math.cos(fa) * 0.1 - py, fz = Math.sin(fa) * 0.1 - pz; const ph = f.s * fo * 0.32;
      const ex = py + fx * Math.cos(ph) - fz * Math.sin(ph), ez = pz + fx * Math.sin(ph) + fz * Math.cos(ph);
      const hx = 0.035 * Math.cos(fa + 1.2), hz = 0.035 * Math.sin(fa + 1.2);
      const len = Math.hypot(ex - hx, ez - hz);
      f.spring.position.set(-0.039, hx, hz); f.spring.scale.set(1, len, 1);
      f.spring.rotation.set(Math.atan2(ez - hz, ex - hx) - Math.PI / 2, 0, 0);
    }
    latch.rotation.x = (S.govTrip || 0) * 0.5;
    jaw.position.z = -D.GOV_R + 0.02 - (S.govTrip || 0) * 0.0125;
    // lever + linkage
    const lift = clamp(S.leverLift || 0);
    lever.rotation.x = -lift * 0.32;
    for (const r of W.pullRods) r.position.y = 1.27 + lift * 0.04;
    const wl = clamp(S.wedgeLift || 0);
    for (const w of W.wedges) {
      for (const wd of w.wedges) { wd.g.position.y = wl * 0.045; wd.g.position.z = -wd.zs * wl * 0.006; }
      w.rod.position.y = 0.6 + wl * 0.045;
    }
    // governor ropes
    const attachY = carY + D.GOV_ATTACH + lift * 0.054;
    const gz1 = D.GOV_Z - D.GOV_R, gz2 = D.GOV_Z + D.GOV_R, gx = D.GOV_X;
    const ropesG = W.govRopes;
    const gu = ensure(ropesG, 'upper', M.ropeGov, ropes);
    const gl = ensure(ropesG, 'lower', M.ropeGov, ropes);
    const gf = ensure(ropesG, 'free', M.ropeGovFree, ropes);
    setGeo(gu, ropeTube([new THREE.Vector3(gx, attachY, gz1 - 0.0), new THREE.Vector3(gx, D.GOV_Y, gz1)], null, 2));
    setGeo(gl, ropeTube([new THREE.Vector3(gx, D.PIT + 0.6, gz1), new THREE.Vector3(gx, attachY, gz1)], null, 2));
    setGeo(gf, ropeTube([new THREE.Vector3(gx, D.PIT + 0.6, gz2), new THREE.Vector3(gx, D.GOV_Y, gz2)], null, 2));
    setRepeat(M.ropeGov, D.GOV_Y - attachY, -(gTravel - carY) / D.LAY);
    setRepeat(M.ropeGovFree, D.GOV_Y - D.PIT - 0.6, -gTravel / D.LAY);
    // the rope-to-lever connection bar
    // ---- brake ----
    const bo = clamp(S.brakeOpen ?? 1);
    for (const a of W.brakeArms) a.pivot.rotation.x = a.s * bo * 0.035;
    for (const s of W.brakeSprings) s.sp.scale.y = 1 - bo * 0.12;
    W.brakePlunger.position.y = bo * 0.03;
    // ---- cutaways ----
    const cut = S.cut || {};
    // three.js keeps fragments with n.p + c >= 0. Inactive planes use c = 1e6.
    // Motor: remove the quarter where y > axis AND z > axis (clipIntersection).
    CLIP.motorA.normal.set(0, -1, 0); CLIP.motorA.constant = cut.motor ? D.SHEAVE_Y + (1 - cut.motor) * 0.6 : 1e6;
    CLIP.motorB.normal.set(0, 0, -1); CLIP.motorB.constant = cut.motor ? D.SHEAVE_Z : 1e6;
    // Sheave: remove the half in front of the axis (z > axis) to reveal groove sections.
    CLIP.sheave.normal.set(0, 0, -1); CLIP.sheave.constant = cut.sheave ? D.SHEAVE_Z + (1 - cut.sheave) * 0.5 : 1e6;
    W.ropeCaps.visible = (cut.sheave || 0) > 0.98;
    // Governor guard: wipe away everything with x < threshold.
    CLIP.gov.normal.set(1, 0, 0); CLIP.gov.constant = cut.gov ? -(D.GOV_X - 0.2 + cut.gov * 0.32) : 1e6;
    // Safety gear and buffers: remove the half with z > 0.
    CLIP.safety.normal.set(0, 0, -1); CLIP.safety.constant = cut.safety ? lerp(0.15, 0.0, cut.safety) : 1e6;
    CLIP.buffer.normal.set(0, 0, -1); CLIP.buffer.constant = cut.buffer ? lerp(0.25, 0.0, cut.buffer) : 1e6;
    CLIP.rope.normal.set(1, 0, 0); CLIP.rope.constant = 1e6;
    for (const c of W.coilMats) { const ph = Math.cos(c.a * 2 - (S.coilPhase || 0) * 2); c.m.emissiveIntensity = (S.coilGlow || 0) * 0.32 * Math.max(0, ph) ** 2; }
    // ---- buffers ----
    const bc = clamp(S.bufferComp || 0);
    for (const b of W.carBuffers) { b.plunger.position.y = -bc * 0.3; }
    // ---- doors ----
    const dc = clamp(S.carDoors || 0), dlnd = clamp(S.landingDoors || 0);
    W.carDoorL.position.x = -0.26 - dc * 0.5; W.carDoorR.position.x = 0.26 + dc * 0.5;
    W.landingDoors.forEach((d, i) => { const o = i === (S.landingFloor ?? 0) ? dlnd : 0; d.dl.position.x = -0.26 - o * 0.5; d.dr.position.x = 0.26 + o * 0.5; });
    // ---- walls ----
    const wv = S.walls || {};
    W.wallBack.visible = wv.back !== false; W.wallLeft.visible = wv.left !== false; W.wallRight.visible = wv.right !== false;
    front.visible = !!wv.front;
    wallMatT.opacity = wv.opacity ?? 1; wallMatT.transparent = (wv.opacity ?? 1) < 0.999; wallMatT.depthWrite = !wallMatT.transparent;
    const mw = S.mrWalls || {};
    W.mrWallFront.visible = !!mw.front; W.mrWallRight.visible = mw.right !== false; W.mrWallLeft.visible = mw.left !== false; W.mrCeil.visible = mw.ceil !== false; W.mrWallBack.visible = mw.back !== false;
    lobby.visible = !!S.lobby;
    // ---- comparison stage ----
    W.cmpParts.update(S.cmpT || 0);
    // ---- technician ----
    W.tech.update(S.tech);
    beam.visible = !!(S.beam);
    if (S.beam) { beam.position.fromArray(S.beam.from); beam.lookAt(tmpV.fromArray(S.beam.to)); beam.scale.set(1, 1, Math.max(0.3, beam.position.distanceTo(tmpV) / 1.2)); beam.material.opacity = 0.16 * (S.beam.o ?? 1); }
    gauge.visible = !!S.gauge; if (S.gauge) { gauge.position.fromArray(S.gauge.pos); gauge.rotation.y = S.gauge.ry || 0; }
    // anchors that track moving objects
    A.railR.position.set(D.BLADE_TIP + 0.005, S.railAnchorY ?? carY + 4.5, 0.0);
    A.railL.position.set(-D.BLADE_TIP - 0.005, S.railAnchorY ?? carY + 4.5, 0.0);
    if (A.govRope) A.govRope.position.set(D.GOV_X, S.govRopeAnchorY ?? carY + 5, D.GOV_Z - D.GOV_R);
  };
  anchor(root, 'govRope', D.GOV_X, 10, D.GOV_Z - D.GOV_R, A);
  anchor(root, 'cwtRopes', 0.15, 20, D.CWT_Z, A);
  return W;
}

// ---------------- macro rope (strands of helically wound wires) ----------------
function buildMacroRope(g, M, A) {
  // a rope at large scale (unit = rope radius 0.5 m) with a stepped cutaway end
  const R = 0.5, strands = 8, Lfull = 6;
  const layStrand = 3.6; // lay length of strands along rope
  const strandR = R * 0.29, coreR = R - 2 * strandR + 0.02;
  const core = new THREE.Mesh(new THREE.CylinderGeometry(coreR * 0.98, coreR * 0.98, Lfull + 1.2, 32), M.fiberCore); core.rotation.z = Math.PI / 2; core.position.x = 0.6; g.add(core);
  const wireSeg = 140;
  for (let s = 0; s < strands; s++) {
    const a0 = (s / strands) * Math.PI * 2;
    const rc = R - strandR;
    const strandCenter = (x) => { const a = a0 + (x / layStrand) * Math.PI * 2; return new THREE.Vector3(x, Math.cos(a) * rc, Math.sin(a) * rc); };
    // wires: center + 6 inner + 9 outer, each a helix around the strand centre (opposite lay)
    const layers = [[0, 1, strandR * 0.17], [strandR * 0.34, 6, strandR * 0.16], [strandR * 0.73, 9, strandR * 0.2]];
    layers.forEach(([lr, n, wr], li) => {
      // stepped cutaway: outer wires stop earlier than inner wires
      const xEnd = Lfull / 2 - (2 - li) * 0.35;
      for (let k = 0; k < n; k++) {
        const pts = [];
        for (let i = 0; i <= wireSeg; i++) {
          const x = -Lfull / 2 + (i / wireSeg) * (xEnd + Lfull / 2);
          const c = strandCenter(x);
          if (lr === 0) { pts.push(c); continue; }
          const b = (k / n) * Math.PI * 2 - (x / 1.4) * Math.PI * 2;
          // local frame around strand: radial (from rope axis) and tangential
          const ar = a0 + (x / layStrand) * Math.PI * 2;
          const rad = new THREE.Vector3(0, Math.cos(ar), Math.sin(ar)), tan = new THREE.Vector3(0, -Math.sin(ar), Math.cos(ar));
          pts.push(c.clone().addScaledVector(rad, Math.cos(b) * lr).addScaledVector(tan, Math.sin(b) * lr));
        }
        const geo = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), wireSeg, wr, 6, false);
        const m = new THREE.Mesh(geo, li === 2 ? M.wire : M.wireInner); m.castShadow = true; m.receiveShadow = true; g.add(m);
        // end cap
        const cap = new THREE.Mesh(new THREE.CircleGeometry(wr, 8), M.machined); cap.position.copy(pts[pts.length - 1]); cap.rotation.y = Math.PI / 2; g.add(cap);
      }
    });
  }
  const a = new THREE.Object3D(); a.position.set(Lfull / 2 - 0.5, R * 0.9, 0); g.add(a); A.macroStrand = a;
  const b = new THREE.Object3D(); b.position.set(Lfull / 2 + 0.5, 0, coreR * 0.6); g.add(b); A.macroCore = b;
  const c = new THREE.Object3D(); c.position.set(Lfull / 2 - 0.1, R * 0.55, R * 0.3); g.add(c); A.macroWire = c;
  // studio floor + backdrop for the macro view
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.MeshStandardMaterial({ color: 0x2a2c2f, roughness: 0.7 })); floor.rotation.x = -Math.PI / 2; floor.position.y = -1.4; floor.receiveShadow = true; g.add(floor);
}

// ---------------- traction vs hydraulic comparison models ----------------
function buildComparison(g, M, A) {
  const P = {};
  const floorH = 3.0, floors = 3;
  // ground + cut section
  // ground shown as a cut section: slab on top, soil block behind the hydraulic cylinder
  const ground = new THREE.Mesh(new THREE.BoxGeometry(16, 4.2, 2.2), M.concreteFloor); ground.position.set(0, -2.1, -1.4); ground.receiveShadow = true; g.add(ground);
  const slabG = new THREE.Mesh(new THREE.BoxGeometry(16, 0.3, 4.4), M.concreteFloor); slabG.position.set(0, -0.15, 0.0); slabG.receiveShadow = true; g.add(slabG);
  const bore = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.3, 3.9, 32, 1, true, Math.PI / 2, Math.PI), new THREE.MeshStandardMaterial({ color: 0x3b3833, roughness: 1, side: THREE.DoubleSide })); bore.position.set(3.4, -2.1, 0); g.add(bore);
  const soilFront = new THREE.Mesh(new THREE.BoxGeometry(16, 3.9, 0.02), new THREE.MeshStandardMaterial({ color: 0x4a443b, roughness: 1 })); soilFront.position.set(0, -2.25, -0.3); g.add(soilFront);
  const backdrop = new THREE.Mesh(new THREE.PlaneGeometry(40, 30), new THREE.MeshStandardMaterial({ color: 0x2b2d30, roughness: 0.9 })); backdrop.position.set(0, 10, -3); g.add(backdrop);
  function shaftFrame(cx, railXs = [-1.05, 1.05]) {
    const sf = new THREE.Group(); sf.position.x = cx; g.add(sf);
    const h = floors * floorH + 2.6;
    const back = new THREE.Mesh(new THREE.BoxGeometry(2.8, h, 0.2), M.concrete); back.position.set(0, h / 2, -1.3); back.receiveShadow = true; sf.add(back);
    for (const s of [1, -1]) { const w = new THREE.Mesh(new THREE.BoxGeometry(0.2, h, 2.6), M.concrete); w.position.set(s * 1.5, h / 2, -0.1); w.receiveShadow = true; sf.add(w); }
    for (let f = 0; f <= floors; f++) { const sl = new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.25, 2.6), M.concreteFloor); sl.position.set(1.9, f * floorH - 0.125, -0.1); sf.add(sl); const sl2 = sl.clone(); sl2.position.x = -1.9; sf.add(sl2); }
    for (const rx of railXs) { const r = new THREE.Mesh(new THREE.BoxGeometry(0.05, h, 0.08), M.railBlade); r.position.set(rx, h / 2, 0); sf.add(r); }
    return sf;
  }
  function miniCar(parent, w = 1.7) {
    const c = new THREE.Group(); parent.add(c);
    const body = new THREE.Mesh(new THREE.BoxGeometry(w, 2.3, 1.5), M.stainless); body.position.y = 1.15; body.castShadow = true; c.add(body);
    const fr = new THREE.Mesh(new THREE.BoxGeometry(w + 0.25, 0.15, 0.18), M.darkPaint); fr.position.y = 2.65; c.add(fr);
    for (const s of [1, -1]) { const st = new THREE.Mesh(new THREE.BoxGeometry(0.08, 3.0, 0.16), M.darkPaint); st.position.set(s * (w / 2 + 0.08), 1.2, 0); c.add(st); }
    const pl = new THREE.Mesh(new THREE.BoxGeometry(w + 0.25, 0.2, 0.18), M.darkPaint); pl.position.y = -0.2; c.add(pl);
    const door = new THREE.Mesh(new THREE.BoxGeometry(Math.min(1.0, w - 0.4), 2.1, 0.03), M.stainlessDark); door.position.set(0, 1.05, 0.77); c.add(door);
    return c;
  }
  // ---- traction (left, x = -3.4): side-mounted counterweight + deflector sheave ----
  const CX = -0.42, CWX = 0.92; // car centre, counterweight centre (local x)
  const tl = shaftFrame(-3.4, [CX - 0.82, CX + 0.82]); P.tl = tl;
  const topH = floors * floorH + 2.6;
  const tCar = miniCar(tl, 1.4); tCar.position.x = CX; P.tCar = tCar;
  const slab = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.25, 2.8), M.paintedFloor); slab.position.set(0, topH + 0.125, -0.1); tl.add(slab);
  const MRr = 0.32, DRr = 0.24;
  const Mc = new THREE.Vector2(CX + MRr, topH + 0.75), Dc = new THREE.Vector2(CWX - DRr, topH + 0.42);
  const sh = new THREE.Mesh(latheX(sheaveProfile(MRr, 0.3, 4, 0.012), 64), M.castIron); sh.rotation.y = Math.PI / 2; sh.position.set(Mc.x, Mc.y, 0); tl.add(sh); P.tSheave = sh;
  const dfl = new THREE.Mesh(latheX(sheaveProfile(DRr, 0.3, 4, 0.012), 48), M.castIron); dfl.rotation.y = Math.PI / 2; dfl.position.set(Dc.x, Dc.y, 0); tl.add(dfl); P.tDefl = dfl;
  const mot = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.4, 0.55, 48), M.machinePaint); mot.rotation.x = Math.PI / 2; mot.position.set(Mc.x, Mc.y, -0.5); mot.castShadow = true; tl.add(mot);
  const drum = new THREE.Mesh(new THREE.CylinderGeometry(0.27, 0.27, 0.14, 48), M.machined); drum.rotation.x = Math.PI / 2; drum.position.set(Mc.x, Mc.y, 0.3); tl.add(drum);
  const bed = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.12, 1.3), M.darkPaint); bed.position.set(0.2, topH + 0.31, -0.15); tl.add(bed);
  for (const zz of [-0.25, 0.25]) { const ped = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.42, 0.12), M.machinePaint); ped.position.set(Mc.x, topH + 0.55, zz); tl.add(ped); }
  // rope path: up at CX, over the sheave (clockwise), tangent to deflector, down at CWX
  let beta = 0.6;
  for (let it = 0; it < 60; it++) { const f = (Dc.x - Mc.x) * Math.cos(beta) + (Dc.y - Mc.y) * Math.sin(beta) - (MRr - DRr); const df = -(Dc.x - Mc.x) * Math.sin(beta) + (Dc.y - Mc.y) * Math.cos(beta); beta -= f / df; }
  const arc = [];
  for (let i = 0; i <= 20; i++) { const a = Math.PI + (beta - Math.PI) * i / 20; arc.push([Mc.x + MRr * Math.cos(a), Mc.y + MRr * Math.sin(a)]); }
  for (let i = 0; i <= 8; i++) { const a = beta + (0 - beta) * i / 8; arc.push([Dc.x + DRr * Math.cos(a), Dc.y + DRr * Math.sin(a)]); }
  const ropeZ = [-0.09, -0.03, 0.03, 0.09];
  P.tRopes = [];
  for (const rz of ropeZ) {
    const pts = arc.map(([x, y]) => new THREE.Vector3(x, y, rz));
    const path = new THREE.CurvePath(); for (let i = 1; i < pts.length; i++) path.add(new THREE.LineCurve3(pts[i - 1], pts[i]));
    tl.add(new THREE.Mesh(new THREE.TubeGeometry(path, 80, 0.012, 6), M.steel));
    const r = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 1, 8), M.steel); tl.add(r);
    const r2 = r.clone(); tl.add(r2); P.tRopes.push([r, r2, rz]);
  }
  const tCwt = new THREE.Group(); tl.add(tCwt); P.tCwt = tCwt;
  const cw = new THREE.Mesh(new THREE.BoxGeometry(0.42, 2.6, 0.5), M.castIron); cw.position.set(CWX, 1.3, 0); cw.castShadow = true; tCwt.add(cw);
  for (let y = 0.1; y < 2.6; y += 0.09) { const l = new THREE.Mesh(new THREE.BoxGeometry(0.43, 0.006, 0.51), M.steelDark); l.position.set(CWX, y, 0); tCwt.add(l); }
  for (const s of [1, -1]) { const u = new THREE.Mesh(new THREE.BoxGeometry(0.04, 2.7, 0.52), M.darkPaint); u.position.set(CWX + s * 0.23, 1.3, 0); tCwt.add(u); }
  for (const rx of [CWX - 0.28, CWX + 0.28]) { const r = new THREE.Mesh(new THREE.BoxGeometry(0.04, topH, 0.06), M.railBlade); r.position.set(rx, topH / 2, 0); tl.add(r); }
  A.cmpMotor = new THREE.Object3D(); A.cmpMotor.position.set(Mc.x - 0.2, Mc.y + 0.3, -0.3); tl.add(A.cmpMotor);
  A.cmpRopes = new THREE.Object3D(); tl.add(A.cmpRopes);
  A.cmpCwt = new THREE.Object3D(); A.cmpCwt.position.set(CWX - 0.21, 1.6, 0.2); tCwt.add(A.cmpCwt);
  P.topH = topH; P.CX = CX; P.CWX = CWX; P.Mc = Mc; P.Dc = Dc; P.MRr = MRr; P.DRr = DRr;
  // ---- hydraulic (right, x = +3.4) ----
  const hr = shaftFrame(3.4); P.hr = hr;
  const hCar = miniCar(hr); P.hCar = hCar;
  // cylinder in the ground below the pit, piston (ram) under the car
  const cylMat = M.darkPaint;
  const cyl = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 3.6, 32), cylMat); cyl.position.set(0, -1.8 - 0.0, 0); hr.add(cyl);
  const cylCut = new THREE.Mesh(new THREE.CylinderGeometry(0.19, 0.19, 0.12, 32), M.steelDark); cylCut.position.set(0, 0.0, 0); hr.add(cylCut);
  const ram = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 1, 32), M.stainlessPolished); hr.add(ram); P.ram = ram;
  // pump unit beside the shaft at ground level: tank + motor + valve + pipe
  const pu = new THREE.Group(); pu.position.set(2.9, 0, 0.4); hr.add(pu);
  const tank = new THREE.Mesh(new THREE.BoxGeometry(1.0, 0.8, 0.7), M.machinePaint); tank.position.y = 0.4; tank.castShadow = true; pu.add(tank);
  const pm = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.4, 24), M.darkPaint); pm.position.set(0, 0.95, 0); pm.rotation.z = Math.PI / 2; pu.add(pm);
  const valve = new THREE.Mesh(new THREE.BoxGeometry(0.25, 0.25, 0.25), M.redPaint); valve.position.set(-0.45, 0.95, 0); pu.add(valve);
  const pipePts = [new THREE.Vector3(2.9 - 0.45, 0.85, 0.4), new THREE.Vector3(2.9 - 0.45, 0.15, 0.4), new THREE.Vector3(1.2, 0.15, 0.4), new THREE.Vector3(0.3, 0.15, 0.25), new THREE.Vector3(0.2, -0.15, 0.1)];
  const pipe = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pipePts), 40, 0.035, 10), M.steel); hr.add(pipe);
  // oil flow indicator dashes along the pipe (move when pumping)
  P.flow = [];
  const flowMat = new THREE.MeshStandardMaterial({ color: 0x8a5a12, emissive: 0x2a1600, roughness: 0.4 });
  const flowCurve = new THREE.CatmullRomCurve3(pipePts);
  for (let i = 0; i < 10; i++) { const d = new THREE.Mesh(new THREE.SphereGeometry(0.028, 10, 8), flowMat); hr.add(d); P.flow.push(d); }
  A.cmpPump = new THREE.Object3D(); A.cmpPump.position.set(2.5, 0.9, 0.75); hr.add(A.cmpPump);
  A.cmpCylinder = new THREE.Object3D(); A.cmpCylinder.position.set(0.17, -1.6, 0.1); hr.add(A.cmpCylinder);
  A.cmpPiston = new THREE.Object3D(); hr.add(A.cmpPiston);
  A.cmpTractionTitle = new THREE.Object3D(); A.cmpTractionTitle.position.set(-3.4, topH + 1.8, 0); g.add(A.cmpTractionTitle);
  A.cmpHydraulicTitle = new THREE.Object3D(); A.cmpHydraulicTitle.position.set(3.4, topH + 1.8, 0); g.add(A.cmpHydraulicTitle);

  P.update = (t) => {
    // both cars travel from floor 0 to floor 2 and back, gently
    const u = 0.5 - 0.5 * Math.cos(Math.min(1, t / 7) * Math.PI);
    const y = u * floorH * 1.6 + 0.1;
    tCar.position.y = y; hCar.position.y = y;
    const cwtY = topH - 3.7 - y; tCwt.position.y = cwtY;
    sh.rotation.x = 0; sh.rotation.set(0, Math.PI / 2, 0); sh.rotateX(-y / MRr);
    dfl.rotation.set(0, Math.PI / 2, 0); dfl.rotateX(-y / DRr);
    P.tRopes.forEach(([r, r2, rz]) => {
      const a = y + 2.75, b = Mc.y; r.scale.y = b - a; r.position.set(CX, (a + b) / 2, rz);
      const c = cwtY + 2.6, d = Dc.y; r2.scale.y = d - c; r2.position.set(CWX, (c + d) / 2, rz);
    });
    A.cmpRopes.position.set(CX + 0.012, Math.min(Mc.y - 0.6, y + 4.6), 0.09);
    // ram: top attached under car platform (car y - 0.3), bottom inside cylinder
    const top = y - 0.3, bot = -3.4; ram.scale.y = top - bot; ram.position.set(0, (top + bot) / 2, 0);
    A.cmpPiston.position.set(0.12, Math.max(0.3, top - 0.6), 0.1);
    const pumping = t < 7 ? 1 : 0;
    P.flow.forEach((d, i) => { const s = ((((i / P.flow.length) + Math.max(0, t) * 0.35 * pumping) % 1) + 1) % 1; d.position.copy(flowCurve.getPointAt(s)); d.visible = pumping > 0; });
  };
  return P;
}

// ---------------- translucent technician figure ----------------
function buildTechnician(M) {
  const g = new THREE.Group();
  const mat = M.ghost;
  const part = (geo, x, y, z) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); g.add(m); return m; };
  part(new THREE.CapsuleGeometry(0.19, 0.5, 6, 16), 0, 1.25, 0); // torso
  part(new THREE.SphereGeometry(0.12, 20, 16), 0, 1.72, 0); // head
  const hat = new THREE.Mesh(new THREE.SphereGeometry(0.135, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), M.hardHat); hat.position.set(0, 1.76, 0); g.add(hat);
  const brim = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.012, 24), M.hardHat); brim.position.set(0, 1.765, 0.02); g.add(brim);
  const legs = []; for (const s of [1, -1]) legs.push(part(new THREE.CapsuleGeometry(0.075, 0.68, 4, 12), s * 0.1, 0.48, 0));
  const armR = new THREE.Group(); armR.position.set(0.25, 1.48, 0); g.add(armR);
  const ar = new THREE.Mesh(new THREE.CapsuleGeometry(0.055, 0.5, 4, 12), mat); ar.position.y = -0.28; armR.add(ar);
  const armL = new THREE.Group(); armL.position.set(-0.25, 1.48, 0); g.add(armL);
  const al = new THREE.Mesh(new THREE.CapsuleGeometry(0.055, 0.5, 4, 12), mat); al.position.y = -0.28; armL.add(al);
  // hi-vis vest band (subtle)
  const vest = new THREE.Mesh(new THREE.CylinderGeometry(0.205, 0.2, 0.05, 20, 1, true), new THREE.MeshStandardMaterial({ color: 0xc9c9c0, emissive: 0x222218, transparent: true, opacity: 0.6, roughness: 0.3 })); vest.position.y = 1.2; g.add(vest);
  g.visible = false;
  return {
    g, armR, armL,
    update(T) {
      if (!T) { g.visible = false; return; }
      g.visible = true; g.position.fromArray(T.pos); g.rotation.y = T.ry || 0;
      mat.opacity = 0.42 * (T.o ?? 1); hat.material.opacity = T.o ?? 1; hat.material.transparent = (T.o ?? 1) < 1;
      armR.rotation.x = T.armR ?? -1.0; armL.rotation.x = T.armL ?? -0.3; armR.rotation.z = T.armRz ?? 0.2;
      g.scale.setScalar(1);
    },
  };
}
