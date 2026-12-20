// Explanatory props: ghost shoe (no human body), fabric hem, shoelace, feeler gauge, force arrows, glows.
import * as THREE from 'three';
import { ParametricGeometry } from 'three/addons/geometries/ParametricGeometry.js';
import { box, cylZ } from './geom.js';

// Shoe in its own frame: x forward (toe), y up, z across. Heel at x=0, sole bottom at y=0.
export const SHOE_L = 0.28;
export const shoeWidth = (u) => 0.098 * Math.pow(Math.sin(Math.PI * Math.min(1, 0.08 + u * 0.92)), 0.45) * (u < 0.3 ? 0.78 + u * 0.73 : 1);
export const shoeHeight = (u) => (u < 0.42 ? 0.115 - u * 0.04 : 0.098 - (u - 0.42) * 0.09) * (u > 0.93 ? Math.sqrt(Math.max(0, (1 - u) / 0.07)) * 0.6 + 0.4 : 1);
function shoeGeometry() {
  const L = SHOE_L, width = shoeWidth, height = shoeHeight;
  const upper = new ParametricGeometry((u, v, t) => {
    const x = u * L; const w = width(u), h = height(u);
    const a = v * Math.PI; // 0..PI over the top
    t.set(x, 0.02 + h * Math.sin(a) * (u > 0.97 ? 0.5 : 1), (w / 2) * Math.cos(a));
  }, 48, 24);
  const soleShape = new THREE.Shape();
  const N = 40;
  for (let i = 0; i <= N; i++) { const u = i / N; const p = [u * L, width(u) / 2 + 0.004]; if (i === 0) soleShape.moveTo(p[0], p[1]); else soleShape.lineTo(p[0], p[1]); }
  for (let i = N; i >= 0; i--) { const u = i / N; soleShape.lineTo(u * L, -width(u) / 2 - 0.004); }
  const sole = new THREE.ExtrudeGeometry(soleShape, { depth: 0.022, bevelEnabled: true, bevelSize: 0.003, bevelThickness: 0.003, bevelSegments: 2 });
  sole.rotateX(Math.PI / 2); sole.translate(0, 0.022 + 0.0, 0);
  return { upper, sole, L };
}

export function buildProps(scene, M) {
  const P = {};
  const g = shoeGeometry();
  P.shoe = new THREE.Group();
  M.ghost.side = THREE.DoubleSide;
  const up = new THREE.Mesh(g.upper, M.ghost); up.renderOrder = 8; P.shoe.add(up);
  const so = new THREE.Mesh(g.sole, M.ghostSole); so.renderOrder = 7; P.shoe.add(so);
  // collar opening rim
  const rim = new THREE.Mesh(new THREE.TorusGeometry(0.035, 0.004, 8, 32), M.ghostSole); rim.rotation.x = Math.PI / 2; rim.scale.set(1.5, 1, 1); rim.position.set(0.07, 0.125, 0); P.shoe.add(rim);
  P.shoe.userData = { L: g.L, halfW: 0.053 };
  P.shoe2 = P.shoe.clone(); // second shoe for the split-screen comparison
  scene.add(P.shoe, P.shoe2);

  // fabric hem: a strip whose lower edge is drawn into the gap (deformed per frame)
  const cg = new THREE.PlaneGeometry(0.16, 0.22, 24, 30);
  P.clothBase = cg.attributes.position.array.slice();
  P.cloth = new THREE.Mesh(cg, M.fabric); P.cloth.castShadow = true; scene.add(P.cloth);

  // shoelace: tube along a curve that is rebuilt per frame
  P.laceMat = M.lace;
  P.lace = new THREE.Mesh(new THREE.BufferGeometry(), M.lace); P.lace.castShadow = true; scene.add(P.lace);
  P.aglet = new THREE.Mesh(new THREE.CylinderGeometry(0.0022, 0.0022, 0.018, 10), M.plasticGrey); scene.add(P.aglet);

  // feeler gauge: handle + fan of leaves; leaf 0 is the measuring leaf (vertical, thin across z)
  P.gauge = new THREE.Group();
  const handle = new THREE.Mesh(box(0.014, 0.075, 0.012, 0, 0.12, 0), M.gaugeHandle); P.gauge.add(handle);
  P.gaugeLeaf = new THREE.Mesh(box(0.012, 0.095, 0.0034, 0, 0.035, 0), M.gauge); P.gauge.add(P.gaugeLeaf);
  for (let k = 1; k < 6; k++) { const l = new THREE.Mesh(box(0.012, 0.08, 0.001, 0, 0.04, 0), M.gauge); l.position.set(0, 0.11, 0); l.geometry.translate(0, 0, 0); l.rotation.z = k * 0.16; l.position.x = Math.sin(k * 0.16) * 0.05; l.position.y = 0.075 + Math.cos(k * 0.16) * 0.0; P.gauge.add(l); }
  const pivot = new THREE.Mesh(cylZ(0.004, 0.02, 0, 0.13, 0, 12), M.steel); P.gauge.add(pivot);
  scene.add(P.gauge);

  // force arrows
  const arrow = (mat) => {
    const grp = new THREE.Group();
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.0045, 0.0045, 1, 12), mat); shaft.position.y = 0.5; grp.add(shaft);
    const head = new THREE.Mesh(new THREE.ConeGeometry(0.013, 0.035, 16), mat); grp.add(head);
    grp.userData = { shaft, head };
    grp.setLen = (len) => { shaft.scale.y = Math.max(0.001, len - 0.03); shaft.position.y = (len - 0.03) / 2; head.position.y = len - 0.0175; };
    scene.add(grp); return grp;
  };
  P.arrowMove = arrow(M.arrowWhite); P.arrowFric = arrow(M.arrowAmber);
  P.arrowMove2 = arrow(M.arrowWhite);

  // glow decals
  const radial = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'); const gr = x.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.5, 'rgba(255,255,255,0.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = gr; x.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
  const glow = (color) => { const m = new THREE.MeshBasicMaterial({ color, map: radial, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }); const me = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), m); me.renderOrder = 9; scene.add(me); return me; };
  P.danger = glow(0xff4030); P.danger2 = glow(0xff4030); P.safe = glow(0xfff2d0);
  P.glowA = glow(0xffd070); P.glowB = glow(0xffd070); P.glowC = glow(0xffd070); P.glowD = glow(0xffd070);

  // thin highlight line inside the gap (scene 16) and distance line (scene 9)
  P.gapLine = new THREE.Mesh(new THREE.BoxGeometry(1, 0.003, 0.0025), new THREE.MeshBasicMaterial({ color: 0xffb040, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
  P.gapLine.renderOrder = 9; scene.add(P.gapLine);
  P.distLine = new THREE.Mesh(new THREE.BoxGeometry(0.0015, 0.0015, 1), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthWrite: false }));
  P.distLine.renderOrder = 9; scene.add(P.distLine);

  // transparent probe rod used to press bristles (scene 8)
  P.probe = new THREE.Mesh(new THREE.CylinderGeometry(0.0035, 0.0035, 0.09, 24).rotateX(Math.PI / 2), new THREE.MeshPhysicalMaterial({ color: 0xe8eef4, roughness: 0.08, transparent: true, opacity: 0.45, depthWrite: false, clearcoat: 1 }));
  P.probe.renderOrder = 8; scene.add(P.probe);

  P.all = [P.shoe, P.shoe2, P.cloth, P.lace, P.aglet, P.gauge, P.arrowMove, P.arrowFric, P.arrowMove2, P.danger, P.danger2, P.safe, P.glowA, P.glowB, P.glowC, P.glowD, P.gapLine, P.distLine, P.probe];
  return P;
}

// place an arrow from point a along unit direction dir with length len
export function placeArrow(arrow, a, dir, len, opacity = 1) {
  arrow.position.copy(a);
  arrow.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.clone().normalize());
  arrow.setLen(len);
  arrow.visible = opacity > 0.001;
  arrow.traverse((o) => { if (o.material) o.material.opacity = opacity; });
}

// glow decal facing a given normal
export function placeGlow(glow, pos, normal, w, h, opacity) {
  glow.position.copy(pos);
  glow.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), normal.clone().normalize());
  glow.scale.set(w, h, 1);
  glow.material.opacity = opacity; glow.visible = opacity > 0.001;
}

// deform the cloth strip: hangs at x along the skirt; `pull` 0..1 draws its lower edge into the gap
export function poseCloth(P, origin, skirtZ, pull, sway, slope = 0) {
  const pos = P.cloth.geometry.attributes.position; const base = P.clothBase;
  for (let i = 0; i < pos.count; i++) {
    const bx = base[i * 3], by = base[i * 3 + 1];
    const v = (0.11 - by) / 0.22; // 0 top .. 1 bottom
    const u = bx / 0.16;          // -0.5 .. 0.5 along x
    let x = origin.x + bx;
    let y = origin.y + by;
    // hem leans toward the skirt; the bottom part lies against it, then gets drawn in
    let z = origin.z + (skirtZ - origin.z) * Math.pow(v, 1.4) + Math.sin(u * 9 + sway) * 0.004 * (1 - v);
    const pv = Math.max(0, v - 0.72) / 0.28; // lowest band
    const drag = pull * pv;
    x -= drag * 0.05 * (0.6 + 0.4 * Math.cos(u * 3));          // held back by friction (relative to the moving step)
    y -= drag * 0.03;
    z = z + (skirtZ - 0.0025 - z) * Math.min(1, drag * 1.6);   // tucked toward/into the gap line
    y += slope * bx;
    pos.setXYZ(i, x, y, z);
  }
  pos.needsUpdate = true; P.cloth.geometry.computeVertexNormals();
}

export function poseLace(P, pts) {
  const curve = new THREE.CatmullRomCurve3(pts);
  P.lace.geometry.dispose();
  P.lace.geometry = new THREE.TubeGeometry(curve, 60, 0.0016, 8);
  const end = pts[pts.length - 1], prev = curve.getPoint(0.97);
  P.aglet.position.copy(end);
  P.aglet.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), end.clone().sub(prev).normalize());
}
