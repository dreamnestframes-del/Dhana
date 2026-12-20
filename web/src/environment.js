// Shopping-mall surroundings and lighting.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { box } from './geom.js';
import { G } from './path.js';

export function buildEnvironment(scene, renderer, M, esc) {
  // Image-based lighting: procedural interior environment (no external HDR file available here)
  const pm = new THREE.PMREMGenerator(renderer);
  const envScene = new RoomEnvironment();
  scene.environment = pm.fromScene(envScene, 0.035).texture;
  scene.environmentIntensity = 0.85;
  scene.background = new THREE.Color(0xd9d6d0);
  scene.fog = new THREE.Fog(0xd9d6d0, 18, 60);

  const env = new THREE.Group(); scene.add(env);
  const lp = esc.L;
  const add = (g, m, cast = false) => { const me = new THREE.Mesh(g, m); me.receiveShadow = true; me.castShadow = cast; env.add(me); return me; };

  // lower floor with an opening for the escalator's lower landing / truss
  const fl = new THREE.Shape(); fl.moveTo(-30, -30); fl.lineTo(40, -30); fl.lineTo(40, 30); fl.lineTo(-30, 30); fl.lineTo(-30, -30);
  const hole = new THREE.Path(); const hx0 = esc.xSkirt0, hx1 = 2.6;
  hole.moveTo(hx0, -0.80); hole.lineTo(hx1, -0.80); hole.lineTo(hx1, 0.80); hole.lineTo(hx0, 0.80); hole.lineTo(hx0, -0.80); fl.holes.push(hole);
  const fg = new THREE.ShapeGeometry(fl); fg.rotateX(-Math.PI / 2);
  // ShapeGeometry uv = xy; rotate maps y->-z; uv scale for tiles (1 tile = 1.2 m)
  const uv = fg.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) / 4.8, uv.getY(i) / 4.8);
  const floor = add(fg, M.tile); floor.position.y = 0.012; M.tile.map.repeat.set(1, 1);
  // lower pit liner (dark) so nothing looks hollow under the landing
  add(box(hx1 - hx0, 0.02, 1.6, (hx0 + hx1) / 2, -1.6, 0), M.steelDark);

  // upper floor slab with balcony edge (atrium void over the incline)
  const xe = lp.upperFloorX + 0.35; // slab edge
  const slabT = 0.55, yU = G.rise + 0.012;
  const pitEnd = esc.pitEnd;
  const slabParts = [
    box(30, slabT, 7.6, xe + 15, yU - slabT / 2, 2.4 + 3.8),          // +z far
    box(30 - 5, slabT, 1.6, xe + 5 + 12.5, yU - slabT / 2, 1.6),       // +z near, beyond the pit
    box(30, slabT, 9.2, xe + 15, yU - slabT / 2, -0.80 - 4.6),         // -z
    box(30 - (pitEnd - xe), slabT, 1.6, (pitEnd + xe + 30) / 2, yU - slabT / 2, 0),
  ];
  const slabMeshes = slabParts.map((g) => add(g, M.slab, true));
  // +z near block next to the machine pit (hidden in cut-away views)
  const nearBlock = add(box(5, slabT, 1.6, xe + 2.5, yU - slabT / 2, 1.6), M.slab, true);
  // machine pit under the upper landing (concrete box hanging below the slab)
  const pitY0 = 2.9, pitX0 = xe - 0.2;
  const pit = new THREE.Group(); env.add(pit);
  const pitWallR = new THREE.Mesh(box(pitEnd - pitX0, yU - slabT - pitY0 + 0.02, 0.1, (pitX0 + pitEnd) / 2, (pitY0 + yU - slabT) / 2, 0.86), M.slab);
  const pitWallL = new THREE.Mesh(box(pitEnd - pitX0, yU - slabT - pitY0 + 0.02, 0.1, (pitX0 + pitEnd) / 2, (pitY0 + yU - slabT) / 2, -0.86), M.slab);
  const pitFloor = new THREE.Mesh(box(pitEnd - pitX0, 0.1, 1.82, (pitX0 + pitEnd) / 2, pitY0 - 0.05, 0), M.slab);
  const pitEndW = new THREE.Mesh(box(0.1, yU - pitY0, 1.82, pitEnd + 0.05, (pitY0 + yU) / 2, 0), M.slab);
  for (const m of [pitWallR, pitWallL, pitFloor, pitEndW]) { m.receiveShadow = true; m.castShadow = true; pit.add(m); }
  // tiled top surface of the upper floor
  const up = new THREE.Shape(); up.moveTo(xe, -14); up.lineTo(xe + 30, -14); up.lineTo(xe + 30, 14); up.lineTo(xe, 14); up.lineTo(xe, -14);
  const uh = new THREE.Path(); uh.moveTo(xe - 0.1, -0.80); uh.lineTo(pitEnd, -0.80); uh.lineTo(pitEnd, 0.80); uh.lineTo(xe - 0.1, 0.80); up.holes.push(uh);
  const ug = new THREE.ShapeGeometry(up); ug.rotateX(-Math.PI / 2);
  const uuv = ug.attributes.uv; for (let i = 0; i < uuv.count; i++) uuv.setXY(i, uuv.getX(i) / 4.8, uuv.getY(i) / 4.8);
  const upper = add(ug, M.tile); upper.position.y = yU + 0.001;
  // balcony glass along the slab edge (not across the escalator)
  for (const s of [-1, 1]) {
    const g = add(box(0.02, 1.05, 12, xe + 0.05, yU + 0.52, s * (0.95 + 6)), M.glass); g.renderOrder = 5;
    add(box(0.07, 0.05, 12, xe + 0.05, yU + 1.07, s * (0.95 + 6)), M.stainlessDark);
    add(box(0.06, 0.08, 12, xe + 0.05, yU + 0.02, s * (0.95 + 6)), M.stainlessDark);
  }
  // slab edge fascia
  add(box(0.02, slabT + 0.1, 28, xe - 0.01, yU - slabT / 2, 0), M.wall).visible = false;

  // columns
  for (const [x, z] of [[-8, -7.5], [-8, 7.5], [-1, -7.5], [-1, 7.5], [11, -7.5], [11, 7.5], [19, -7.5], [19, 7.5], [27, -7.5], [27, 7.5]]) {
    add(new THREE.CylinderGeometry(0.38, 0.38, 9.6, 32).translate(x, 4.8, z), M.column, true);
  }
  // shopfronts: lower level along z = ±11, upper level along z = ±11 and far wall
  const shop = (x, y, z, w, h, rotY, warm) => {
    const grp = new THREE.Group(); grp.position.set(x, y, z); grp.rotation.y = rotY; env.add(grp);
    const frame = new THREE.Mesh(box(w + 0.3, h + 0.6, 0.3, 0, h / 2 + 0.15, -0.15), M.wall); grp.add(frame);
    const win = new THREE.Mesh(box(w, h, 0.05, 0, h / 2, 0.02), warm ? M.shopGlow : M.shopGlowCool); grp.add(win);
    const fascia = new THREE.Mesh(box(w + 0.3, 0.45, 0.06, 0, h + 0.35, 0.03), M.plasticBlack); grp.add(fascia);
    for (let k = -1; k <= 1; k++) grp.add(new THREE.Mesh(box(0.05, h, 0.07, k * w / 3, h / 2, 0.05), M.stainlessDark));
  };
  for (let i = 0; i < 6; i++) {
    shop(-12 + i * 6.2, 0, -11, 5.2, 3.0, 0, i % 2 === 0);
    shop(-12 + i * 6.2, 0, 11, 5.2, 3.0, Math.PI, i % 2 === 1);
    shop(xe + 3 + i * 5.2, yU, -11, 4.4, 2.8, 0, i % 2 === 1);
    shop(xe + 3 + i * 5.2, yU, 11, 4.4, 2.8, Math.PI, i % 2 === 0);
  }
  for (let i = 0; i < 4; i++) shop(xe + 26, yU, -6 + i * 4, 3.4, 2.8, -Math.PI / 2, i % 2 === 0);
  // back wall of lower level (behind camera in scene 1) and far wall
  add(box(0.3, 9.6, 30, -20, 4.8, 0), M.wall);
  add(box(0.3, 4.4, 30, xe + 27, 2.2, 0), M.wall);
  // ceiling with light panels
  const ceilY = 9.6;
  add(box(70, 0.2, 40, 5, ceilY + 0.1, 0), M.ceiling);
  for (let x = -16; x <= 30; x += 4) for (const z of [-6, -2, 2, 6]) add(box(2.6, 0.03, 0.5, x, ceilY - 0.02, z), M.lightPanel);
  // a few planters on the lower floor for scale
  for (const [x, z] of [[-4.5, -3.2], [-4.5, 3.2], [6.5, -3.4]]) {
    add(new THREE.CylinderGeometry(0.45, 0.4, 0.55, 28).translate(x, 0.28, z), M.stainlessDark, true);
    add(new THREE.SphereGeometry(0.55, 20, 14).scale(1, 0.9, 1).translate(x, 1.0, z), new THREE.MeshStandardMaterial({ color: 0x3d5a35, roughness: 0.9 }), true);
  }

  // lights: soft hemisphere fill + key light with shadows
  const hemi = new THREE.HemisphereLight(0xfff8ef, 0x8a857c, 0.55); scene.add(hemi);
  const key = new THREE.DirectionalLight(0xfff3e2, 2.3);
  key.position.set(-3, 12, 6); key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0002; key.shadow.normalBias = 0.01;
  scene.add(key); scene.add(key.target);
  const fill = new THREE.DirectionalLight(0xe6eef8, 0.6); fill.position.set(8, 6, -8); scene.add(fill);

  return {
    env, key, hemi, fill, slabMeshes, upperFloor: upper, floor, nearBlock, pitWallR,
    // fit shadow camera around a focus point
    setShadowFocus(center, radius) {
      const dir = new THREE.Vector3(-3, 12, 6).normalize();
      key.position.copy(center).addScaledVector(dir, 20);
      key.target.position.copy(center);
      const c = key.shadow.camera; c.left = -radius; c.right = radius; c.top = radius; c.bottom = -radius; c.near = 1; c.far = 45;
      c.updateProjectionMatrix();
      key.shadow.radius = 3;
    },
  };
}
