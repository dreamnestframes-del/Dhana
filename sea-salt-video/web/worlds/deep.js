import * as THREE from 'three';
import { makeIon, makeArrow, makePuffSystem, makeGradientBackdrop, makeMotes, SOFT, PUFFS } from '../lib/props.js';
import { rng, fbm2, ridged2, fbm3, noise2, canvasTex, clamp, smooth } from '../lib/util.js';

export function buildDeepWorld(ctx) {
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(55, 1080 / 1920, 0.05, 5000);
  const back = makeGradientBackdrop(0x0a3a5c, 0x00060c, { caustics: 0.35 }); scene.add(back);
  scene.fog = new THREE.FogExp2(0x03243c, 0.018);
  const key = new THREE.DirectionalLight(0x9fd4ff, 1.4); key.position.set(10, 60, 20); scene.add(key);
  const hemi = new THREE.HemisphereLight(0x5a9ccc, 0x0a0c10, 1.5); scene.add(hemi);
  const P = {};
  const r = rng(41);

  // ---------------- seafloor
  const geo = new THREE.PlaneGeometry(500, 500, 300, 300); geo.rotateX(-Math.PI / 2);
  const pa = geo.attributes.position; const col = new Float32Array(pa.count * 3);
  const fh = (x, z) => {
    let h = fbm2(x / 40, z / 40, 5) * 4 + ridged2(x / 90 + 3, z / 90, 4) * 6;
    h += Math.max(0, 1 - Math.hypot(x + 40, z + 75) / 60) ** 2 * 32; // seamount (volcano)
    const crack = Math.abs(z + 2 + noise2(x / 25, 0) * 4 - x * 0.08); // fissure line
    if (crack < 2.2) h -= (2.2 - crack) * 1.6;
    return h;
  };
  for (let i = 0; i < pa.count; i++) {
    const x = pa.getX(i), z = pa.getZ(i); const h = fh(x, z); pa.setY(i, h);
    const n = fbm2(x / 8, z / 8, 3) * 0.5 + 0.5;
    col.set([0.11 + n * 0.08, 0.1 + n * 0.07, 0.1 + n * 0.06], i * 3);
  }
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.computeVertexNormals();
  const floor = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1 })); scene.add(floor);
  P.fh = fh;
  // hot glow inside the fissure
  const glowMat = new THREE.MeshBasicMaterial({ color: 0xff6a1a, transparent: true, opacity: 0.0, blending: THREE.AdditiveBlending, depthWrite: false, fog: false });
  const fis = []; for (let i = 0; i < 40; i++) { const x = -40 + i * 2.2; const z = -2 + x * 0.08 - noise2(x / 25, 0) * 4; const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: SOFT(), color: 0xff5a10, transparent: true, opacity: 0.0, blending: THREE.AdditiveBlending, depthWrite: false })); s.position.set(x, fh(x, z) + 0.3, z); s.scale.setScalar(3 + r() * 2); scene.add(s); fis.push(s); }
  P.fissure = fis;

  // ---------------- chimneys (black smokers)
  const vents = []; const ventPos = [[6, -8], [11, -4], [2.5, -12]];
  for (let k = 0; k < 3; k++) {
    const [x, z] = ventPos[k]; const H = [9, 6, 5][k]; const pts = [];
    for (let i = 0; i <= 30; i++) { const y = i / 30 * H; const rad = (1.4 - i / 30 * 0.8) * (1 + 0.25 * noise2(i * 0.6, k * 3)) * [1, 0.8, 0.7][k]; pts.push(new THREE.Vector2(Math.max(0.25, rad), y)); }
    const lg = new THREE.LatheGeometry(pts, 40);
    const lp = lg.attributes.position; const lc = new Float32Array(lp.count * 3);
    for (let i = 0; i < lp.count; i++) {
      const vx = lp.getX(i), vy = lp.getY(i), vz = lp.getZ(i); const n = fbm3(vx * 0.6, vy * 0.5 + k * 9, vz * 0.6, 3);
      const s = 1 + n * 0.22; lp.setX(i, vx * s); lp.setZ(i, vz * s);
      const mineral = clamp(n * 2 + 0.3); lc.set([0.08 + mineral * 0.38, 0.06 + mineral * 0.22, 0.05 + mineral * 0.08], i * 3);
    }
    lg.setAttribute('color', new THREE.BufferAttribute(lc, 3)); lg.computeVertexNormals();
    const m = new THREE.Mesh(lg, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95 }));
    const y0 = fh(x, z) - 0.5; m.position.set(x, y0, z); scene.add(m);
    const top = new THREE.Vector3(x, y0 + H, z);
    const light = new THREE.PointLight(0xff7a2a, 30, 18, 2); light.position.copy(top).add(new THREE.Vector3(0, 0.2, 0)); scene.add(light);
    // smoke plume
    const smoke = makePuffSystem({
      count: 70, color: 0x15120f, life: 5.5, opacity: 0.85, seed: 50 + k,
      emit: (age, rn, t) => ({ p: new THREE.Vector3(top.x + Math.sin(age * 4 + rn[0] * 6) * age * 1.4 + age * 2.5, top.y + age * 16 * (0.8 + rn[1] * 0.4), top.z + Math.cos(age * 3 + rn[2] * 6) * age * 1.2), size: 0.9 + age * 7, a: Math.min(1, age * 8) * (1 - age) }),
    });
    scene.add(smoke);
    const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: SOFT(), color: 0xff8a3a, transparent: true, opacity: 0.8, blending: THREE.AdditiveBlending, depthWrite: false })); glow.position.copy(top); glow.scale.setScalar(2.4); scene.add(glow);
    vents.push({ m, top, light, smoke, glow });
  }
  P.vents = vents;
  // volcano glow on the seamount
  const vtop = new THREE.Vector3(-40, fh(-40, -75) + 1, -75);
  const vglow = new THREE.Sprite(new THREE.SpriteMaterial({ map: SOFT(), color: 0xff5010, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false })); vglow.position.copy(vtop); vglow.scale.setScalar(26); scene.add(vglow);
  const vlight = new THREE.PointLight(0xff5a1a, 400, 120, 2); vlight.position.copy(vtop).add(new THREE.Vector3(0, 4, 0)); scene.add(vlight);
  const vsmoke = makePuffSystem({ count: 60, color: 0x3a3532, life: 8, opacity: 0.55, seed: 61, emit: (age, rn) => ({ p: new THREE.Vector3(vtop.x + (rn[0] - 0.5) * 6 + age * 10, vtop.y + age * 50, vtop.z + (rn[1] - 0.5) * 6), size: 5 + age * 30, a: Math.min(1, age * 6) * (1 - age) }) });
  scene.add(vsmoke); P.vsmoke = vsmoke; P.vtop = vtop;

  // ---------------- seep arrows (cold water down into crack, hot water out of the vent)
  const down = makeArrow([new THREE.Vector3(-6, 9, 2), new THREE.Vector3(-4, 4, 0.5), new THREE.Vector3(-2, fh(-2, 0) - 0.5, -0.2), new THREE.Vector3(0, fh(0, 0) - 3, -0.5)], { color: 0x3fb6ff, radius: 0.18 });
  const up = makeArrow([new THREE.Vector3(1.5, fh(1.5, -2) - 3, -2), new THREE.Vector3(4.5, fh(4, -6) - 1, -6.5), new THREE.Vector3(6, vents[0].top.y + 0.5, -8), new THREE.Vector3(6.5, vents[0].top.y + 6, -8)], { color: 0xff6a2a, radius: 0.2 });
  scene.add(down, up); P.down = down; P.up = up;

  // ---------------- chloride / mineral ions rising
  const ions = []; const ionG = new THREE.Group(); scene.add(ionG);
  for (let i = 0; i < 22; i++) { const sym = i % 3 === 2 ? (i % 2 ? 'Ca²⁺' : 'Mg²⁺') : 'Cl⁻'; const ion = makeIon(sym, sym === 'Cl⁻' ? 0.42 : 0.3); ion.userData.o = r(); ion.userData.src = i % 4; ion.userData.rn = [r(), r(), r()]; ions.push(ion); ionG.add(ion); }
  P.ions = ions; P.ionG = ionG;
  const minerals = makePuffSystem({ count: 140, tex: SOFT(), color: 0xffc070, life: 4, opacity: 0.9, blending: THREE.AdditiveBlending, seed: 71,
    emit: (age, rn) => { const v = vents[Math.floor(rn[3] * 3)]; return { p: new THREE.Vector3(v.top.x + (rn[0] - 0.5) * age * 6 + age * 2, v.top.y + age * 12, v.top.z + (rn[1] - 0.5) * age * 6), size: 0.12 + rn[2] * 0.15, a: (1 - age) }; } });
  scene.add(minerals); P.minerals = minerals;

  // ---------------- cutaway sediment block (shot 17)
  const cut = new THREE.Group(); scene.add(cut);
  const strata = canvasTex(512, 512, (g, w, h) => {
    let y = 0; const cols = ['#5a4a3a', '#6e5c46', '#4a4038', '#7a6a52', '#3e3630', '#665846', '#54483c', '#837259'];
    let k = 0; while (y < h) { const t = 18 + Math.random() * 46; g.fillStyle = cols[k++ % cols.length]; g.fillRect(0, y, w, t + 1); y += t; }
    const im = g.getImageData(0, 0, w, h); for (let i = 0; i < w * h; i++) { const n = (Math.random() - 0.5) * 26; im.data[i * 4] += n; im.data[i * 4 + 1] += n; im.data[i * 4 + 2] += n; }
    g.putImageData(im, 0, 0);
    for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(255,255,255,${0.3 + Math.random() * 0.6})`; g.fillRect(Math.random() * w, Math.random() * h, 2, 2); }
  });
  const topTex = canvasTex(256, 256, (g, w, h) => { g.fillStyle = '#8a7a62'; g.fillRect(0, 0, w, h); for (let i = 0; i < 3000; i++) { const v = 100 + Math.random() * 80; g.fillStyle = `rgb(${v},${v * 0.9},${v * 0.75})`; g.fillRect(Math.random() * w, Math.random() * h, 2, 2); } });
  const sm = new THREE.MeshStandardMaterial({ map: strata, roughness: 1 });
  const block = new THREE.Mesh(new THREE.BoxGeometry(16, 7, 16), [sm, sm, new THREE.MeshStandardMaterial({ map: topTex, roughness: 1 }), sm, sm, sm]);
  block.position.y = -3.5; cut.add(block);
  const settle = makePuffSystem({ count: 160, tex: SOFT(), color: 0xf2f6ff, life: 7, opacity: 0.95, blending: THREE.AdditiveBlending, seed: 81,
    emit: (age, rn) => ({ p: new THREE.Vector3((rn[0] - 0.5) * 14, 14 * (1 - age) + 0.15, (rn[1] - 0.5) * 14), size: 0.16 + rn[2] * 0.12, a: Math.min(1, age * 5) }) });
  cut.add(settle); P.settle = settle;
  const downArrow = makeArrow([new THREE.Vector3(-9, 14, 3), new THREE.Vector3(-8, 8, 3), new THREE.Vector3(-6, 1.2, 3)], { color: 0x6dd3ff, radius: 0.22 });
  cut.add(downArrow); P.cutArrow = downArrow;
  cut.position.set(120, fh(120, 60) + 3.4, 60); P.cut = cut;
  const spot = new THREE.SpotLight(0xcfeaff, 900, 80, 0.7, 0.6, 1.6); spot.position.set(8, 30, 14); spot.target = block; cut.add(spot);
  const fill = new THREE.PointLight(0x7fc4ff, 120, 60, 1.5); fill.position.set(-10, 6, 18); cut.add(fill);

  // ---------------- marine snow + god-ray planes
  const motes = makeMotes(2500, 70, 0.07, 0xcfe8ff, 0.55, 3); scene.add(motes.obj); P.motes = motes;
  const rayTex = canvasTex(128, 512, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, 'rgba(160,220,255,0.55)'); gr.addColorStop(1, 'rgba(160,220,255,0)'); g.fillStyle = gr; const hg = g.createLinearGradient(0, 0, w, 0); g.fillRect(0, 0, w, h); g.globalCompositeOperation = 'destination-in'; hg.addColorStop(0, 'rgba(0,0,0,0)'); hg.addColorStop(0.5, 'rgba(0,0,0,1)'); hg.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = hg; g.fillRect(0, 0, w, h); });
  const rays = []; for (let i = 0; i < 9; i++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(8 + r() * 10, 90), new THREE.MeshBasicMaterial({ map: rayTex, transparent: true, opacity: 0.18, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false })); m.userData = { x: (r() - 0.5) * 80, z: (r() - 0.5) * 60, ph: r() * 6 }; m.rotation.z = 0.25; scene.add(m); rays.push(m); }
  P.rays = rays;

  const W = {
    name: 'deep', scene, camera, P,
    hideAll() { [down, up, ionG, minerals, cut].forEach(o => (o.visible = false)); },
    update(t) {
      back.material.uniforms.uTime.value = t;
      motes.mat.uniforms.uTime.value = t; motes.mat.uniforms.uCenter.value.copy(camera.position);
      vents.forEach((v, k) => { v.smoke.update(t); v.light.intensity = 26 + Math.sin(t * 7 + k) * 5 + Math.sin(t * 13.1 + k) * 3; v.glow.material.opacity = 0.65 + 0.15 * Math.sin(t * 5 + k); });
      vsmoke.update(t); vglow.material.opacity = 0.75 + 0.15 * Math.sin(t * 2.3);
      rays.forEach(m => { m.position.set(camera.position.x + m.userData.x, camera.position.y + 30, camera.position.z + m.userData.z - 20); m.lookAt(camera.position.x, m.position.y, camera.position.z); m.rotateZ(0.2); m.material.opacity = 0.13 + 0.07 * Math.sin(t * 0.4 + m.userData.ph); });
    },
  };
  return W;
}
