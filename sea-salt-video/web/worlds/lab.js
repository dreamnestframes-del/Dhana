import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { makeIon, makeGradientBackdrop, makeMotes, SOFT } from '../lib/props.js';
import { rng, clamp, smooth, ease, lerp } from '../lib/util.js';

export function buildLabWorld(ctx) {
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(42, 1080 / 1920, 0.1, 5000);
  const back = makeGradientBackdrop(0x0d4f78, 0x010812, { caustics: 0.5 }); scene.add(back);
  scene.fog = new THREE.FogExp2(0x03223a, 0.012);
  const pmrem = new THREE.PMREMGenerator(ctx.renderer);
  const env = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environment = env;
  const key = new THREE.DirectionalLight(0xffffff, 2.2); key.position.set(5, 8, 6); scene.add(key);
  const rim = new THREE.DirectionalLight(0x66ccff, 2.0); rim.position.set(-6, 3, -8); scene.add(rim);
  scene.add(new THREE.HemisphereLight(0x88bbdd, 0x061018, 0.6));
  const P = {}; const r = rng(91);

  // ---------------- lattice (4x4x4 rock-salt structure)
  const N = 4, a = 1.25; const ions = [];
  const latG = new THREE.Group(); scene.add(latG);
  for (let x = 0; x < N; x++) for (let y = 0; y < N; y++) for (let z = 0; z < N; z++) {
    const na = (x + y + z) % 2 === 0; const sym = na ? 'Na⁺' : 'Cl⁻';
    const ion = makeIon(sym, na ? 0.36 : 0.56, { label: true, glow: 0.25 });
    const home = new THREE.Vector3((x - (N - 1) / 2) * a, (y - (N - 1) / 2) * a, (z - (N - 1) / 2) * a);
    const free = new THREE.Vector3((r() - 0.5) * 16, (r() - 0.5) * 22, (r() - 0.5) * 10 - 2);
    ion.userData = { ...ion.userData, home, free, ph: r() * 6, d: r() * 0.35 };
    latG.add(ion); ions.push(ion);
  }
  // bonds-ish faint grid lines
  const lineMat = new THREE.LineBasicMaterial({ color: 0xbfe6ff, transparent: true, opacity: 0 });
  const lp = [];
  for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
    const o = (N - 1) / 2 * a;
    lp.push(-o, (i - (N - 1) / 2) * a, (j - (N - 1) / 2) * a, o, (i - (N - 1) / 2) * a, (j - (N - 1) / 2) * a);
    lp.push((i - (N - 1) / 2) * a, -o, (j - (N - 1) / 2) * a, (i - (N - 1) / 2) * a, o, (j - (N - 1) / 2) * a);
    lp.push((i - (N - 1) / 2) * a, (j - (N - 1) / 2) * a, -o, (i - (N - 1) / 2) * a, (j - (N - 1) / 2) * a, o);
  }
  const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute(lp, 3));
  const lines = new THREE.LineSegments(lg, lineMat); latG.add(lines);
  // crystal shell (the grain of salt you know)
  const crystal = new THREE.Mesh(new THREE.BoxGeometry(5.6, 5.6, 5.6), new THREE.MeshPhysicalMaterial({ color: 0xf7fbff, roughness: 0.12, metalness: 0, transparent: true, opacity: 0, clearcoat: 1, envMapIntensity: 1.6, side: THREE.DoubleSide, depthWrite: false }));
  const edges = new THREE.LineSegments(new THREE.EdgesGeometry(crystal.geometry), new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0 }));
  latG.add(crystal, edges);
  P.lattice = latG; P.ions = ions;
  P.setLattice = (k, t, show = 1) => {
    // k: 0 free-floating -> 1 locked lattice
    for (const ion of ions) {
      const d = ion.userData; const kk = smooth((k - d.d) / (1 - 0.35));
      const wob = new THREE.Vector3(Math.sin(t * 0.7 + d.ph) * 0.6, Math.cos(t * 0.5 + d.ph * 1.3) * 0.6, Math.sin(t * 0.4 + d.ph * 0.7) * 0.6);
      ion.position.copy(d.free).add(wob).lerp(d.home, kk);
      ion.setOpacity(show);
    }
    lineMat.opacity = smooth((k - 0.85) / 0.15) * 0.35 * show;
  };
  P.setCrystal = (k) => { crystal.material.opacity = 0.28 * k; edges.material.opacity = 0.8 * k; crystal.visible = edges.visible = k > 0.01; };

  // ---------------- ring chart (share of dissolved ions, by number)
  const ring = new THREE.Group(); scene.add(ring);
  const shares = [{ k: 'Cl⁻', v: 48.9, c: 0x4fdc7c }, { k: 'Na⁺', v: 42.0, c: 0xa77cff }, { k: 'other', v: 9.1, c: 0x9aa7b4 }];
  let acc = 0; const segs = [];
  for (const s of shares) {
    const arc = s.v / 100 * Math.PI * 2;
    const g = new THREE.TorusGeometry(3.2, 0.75, 32, 160, arc - 0.03);
    const m = new THREE.Mesh(g, new THREE.MeshPhysicalMaterial({ color: s.c, roughness: 0.25, clearcoat: 1, emissive: s.c, emissiveIntensity: 0.12, envMapIntensity: 1.2 }));
    m.rotation.z = Math.PI / 2 - acc - arc; // clockwise from the top
    m.userData = { arc, start: acc, mid: acc + arc / 2 };
    acc += arc; ring.add(m); segs.push(m);
  }
  P.ring = ring; P.ringSegs = segs;
  P.ringAnchor = (i, rad = 3.2) => { const m = segs[i].userData.mid; const v = new THREE.Vector3(Math.sin(m) * rad, Math.cos(m) * rad, 0.8); return ring.localToWorld(v); };
  P.setRing = (k) => {
    segs.forEach((m, i) => { const kk = smooth(k * 3 - i * 0.6); m.scale.setScalar(0.001 + kk); m.visible = kk > 0.01; });
  };

  const motes = makeMotes(1400, 40, 0.09, 0x9fd8ff, 0.5, 13); scene.add(motes.obj);

  const W = {
    name: 'lab', scene, camera, P,
    hideAll() { latG.visible = false; ring.visible = false; },
    update(t) { back.material.uniforms.uTime.value = t; motes.mat.uniforms.uTime.value = t; motes.mat.uniforms.uCenter.value.copy(camera.position); },
  };
  return W;
}
