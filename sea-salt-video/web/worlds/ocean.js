import * as THREE from 'three';
import { makeSky, setSun, makeOcean, makeWaves, waveHeight } from '../lib/env.js';
import { makeRock, makeCloudMass, makePuffSystem, PUFFS, SOFT } from '../lib/props.js';
import { rng, canvasTex, fbm2, ridged2, clamp, smooth } from '../lib/util.js';

export function buildOceanWorld(ctx) {
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(55, 1080 / 1920, 0.05, 30000);
  const sky = makeSky(); scene.add(sky.sky, sky.clouds);
  const ocean = makeOcean(); scene.add(ocean.mesh);
  const sun = new THREE.DirectionalLight(0xffffff, 3); scene.add(sun, sun.target);
  const hemi = new THREE.HemisphereLight(0xcfe6ff, 0x1a2a33, 0.7); scene.add(hemi);
  const P = {};

  // ---- shot 2: rock with beaker + salt heap
  const rockGroup = new THREE.Group(); scene.add(rockGroup);
  const rock = makeRock({ radius: 2.2, detail: 6, seed: 4, flat: 0.45, colA: [0.16, 0.15, 0.14], colB: [0.05, 0.05, 0.05], rough: 0.55 });
  rock.position.set(0, 0.05, 0); rockGroup.add(rock);
  // flat top slab for the props
  const slab = makeRock({ radius: 0.7, detail: 5, seed: 8, flat: 0.18, colA: [0.3, 0.28, 0.26], colB: [0.14, 0.13, 0.12], rough: 0.6 });
  slab.position.set(0.1, 0.92, 0.6); rockGroup.add(slab);
  const glass = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.04, metalness: 0, transparent: true, opacity: 0.22, clearcoat: 1, clearcoatRoughness: 0.02, envMapIntensity: 2.5, side: THREE.DoubleSide });
  const prof = []; for (let i = 0; i <= 20; i++) { const y = i / 20 * 0.2; prof.push(new THREE.Vector2(0.065 + (i > 18 ? 0.006 : 0), y)); }
  const beaker = new THREE.Mesh(new THREE.LatheGeometry(prof, 64), glass);
  const base = new THREE.Mesh(new THREE.CircleGeometry(0.065, 48), glass); base.rotation.x = -Math.PI / 2; base.position.y = 0.002;
  const water = new THREE.Mesh(new THREE.CylinderGeometry(0.061, 0.061, 0.16, 64), new THREE.MeshPhysicalMaterial({ color: 0x2c8fa8, roughness: 0.05, transparent: true, opacity: 0.6, clearcoat: 1, envMapIntensity: 1.5 }));
  water.position.y = 0.082;
  const bk = new THREE.Group(); bk.add(beaker, base, water); bk.position.set(-0.08, 1.05, 0.75); rockGroup.add(bk);
  // graduation ticks
  const tickMat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.7 });
  for (let i = 1; i < 8; i++) { const tk = new THREE.Mesh(new THREE.BoxGeometry(i % 2 ? 0.012 : 0.022, 0.0016, 0.001), tickMat); tk.position.set(-0.03, i * 0.022, 0.0655); bk.add(tk); }
  // salt heap (instanced cubes)
  const r = rng(11); const N = 900;
  const saltMat = new THREE.MeshPhysicalMaterial({ color: 0xf4f6f8, roughness: 0.35, transmission: 0, clearcoat: 0.6, sheen: 0.5, envMapIntensity: 1.4 });
  const heap = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), saltMat, N);
  const heapData = [];
  for (let i = 0; i < N; i++) {
    const a = r() * Math.PI * 2, rr = Math.sqrt(r()) * 0.07; const hmax = 0.055 * (1 - rr / 0.07);
    heapData.push({ x: Math.cos(a) * rr, z: Math.sin(a) * rr, y: r() * hmax, s: 0.004 + r() * 0.004, rx: r() * 6, ry: r() * 6, rz: r() * 6 });
  }
  const heapG = new THREE.Group(); heapG.position.set(0.12, 1.06, 0.72); heapG.add(heap); rockGroup.add(heapG);
  const dummy = new THREE.Object3D();
  P.setHeap = (u) => {
    for (let i = 0; i < N; i++) {
      const d = heapData[i]; const on = clamp(u * 1.15 - (d.y / 0.055) * 0.9 - 0.05) ; const sc = on > 0 ? d.s : 0.00001;
      dummy.position.set(d.x, d.y * Math.min(1, u * 1.2), d.z); dummy.rotation.set(d.rx, d.ry, d.rz); dummy.scale.setScalar(sc); dummy.updateMatrix(); heap.setMatrixAt(i, dummy.matrix);
    }
    heap.instanceMatrix.needsUpdate = true;
  };
  P.setHeap(1);
  rockGroup.position.set(0, 0, -6);
  P.rockGroup = rockGroup; P.beaker = bk; P.heap = heapG;

  // ---- shot 3: diorama (land block + salt layer + skyscraper)
  const dio = new THREE.Group(); scene.add(dio);
  const blk = 420; // metres
  const soilTex = canvasTex(256, 512, (g, w, h) => {
    for (let y = 0; y < h; y++) { const v = 0.5 + 0.5 * fbm2(0, y / 40, 3); const c = [Math.floor(80 + v * 50), Math.floor(58 + v * 35), Math.floor(40 + v * 25)]; g.fillStyle = `rgb(${c})`; g.fillRect(0, y, w, 1); }
  });
  const land = new THREE.Mesh(new THREE.BoxGeometry(blk, 90, blk), [
    new THREE.MeshStandardMaterial({ map: soilTex, roughness: 1 }), new THREE.MeshStandardMaterial({ map: soilTex, roughness: 1 }),
    new THREE.MeshStandardMaterial({ color: 0x4d6b35, roughness: 1 }), new THREE.MeshStandardMaterial({ color: 0x3b2a1e }),
    new THREE.MeshStandardMaterial({ map: soilTex, roughness: 1 }), new THREE.MeshStandardMaterial({ map: soilTex, roughness: 1 })]);
  land.position.y = -20; dio.add(land);
  // a few trees (cones) on the land
  const treeMat = new THREE.MeshStandardMaterial({ color: 0x2f4f24, roughness: 1 });
  const trees = new THREE.InstancedMesh(new THREE.ConeGeometry(4, 14, 7), treeMat, 160);
  for (let i = 0; i < 160; i++) { dummy.position.set((r() - 0.5) * blk * 0.9, 25 + 7, (r() - 0.5) * blk * 0.9); dummy.rotation.set(0, 0, 0); dummy.scale.setScalar(0.7 + r() * 0.8); dummy.updateMatrix(); trees.setMatrixAt(i, dummy.matrix); }
  dio.add(trees);
  // skyscraper ~ 150 m (about 40 storeys)
  const winTex = canvasTex(256, 1024, (g, w, h) => {
    g.fillStyle = '#4a5560'; g.fillRect(0, 0, w, h);
    for (let y = 0; y < 40; y++) for (let x = 0; x < 8; x++) { const lit = (x * 7 + y * 13) % 5 === 0; g.fillStyle = lit ? '#c9d6e0' : '#20303d'; g.fillRect(6 + x * 31, 6 + y * 25.4, 24, 17); }
  });
  const tower = new THREE.Mesh(new THREE.BoxGeometry(30, 152, 30), new THREE.MeshStandardMaterial({ map: winTex, roughness: 0.35, metalness: 0.4 }));
  tower.position.set(135, 25 + 76, 0); dio.add(tower);
  const saltLayerMat = new THREE.MeshPhysicalMaterial({ color: 0xf6f7f9, roughness: 0.55, transparent: true, opacity: 0.88, clearcoat: 0.3, sheen: 1, sheenColor: new THREE.Color(0xffffff) });
  const sparkle = canvasTex(512, 512, (g, w, h) => {
    const im = g.createImageData(w, h); for (let i = 0; i < w * h; i++) { const v = 225 + Math.random() * 30; im.data[i * 4] = im.data[i * 4 + 1] = im.data[i * 4 + 2] = v; im.data[i * 4 + 3] = 255; } g.putImageData(im, 0, 0);
  });
  sparkle.wrapS = sparkle.wrapT = THREE.RepeatWrapping; sparkle.repeat.set(6, 6);
  saltLayerMat.map = sparkle; saltLayerMat.bumpMap = sparkle; saltLayerMat.bumpScale = 0.6;
  const saltLayer = new THREE.Mesh(new THREE.BoxGeometry(270, 1, blk + 0.5), saltLayerMat); saltLayer.position.x = -75; dio.add(saltLayer);
  P.setSaltLayer = (u) => { const h = Math.max(0.01, 152 * u); saltLayer.scale.y = h; saltLayer.position.y = 25 + h / 2; };
  P.setSaltLayer(0);
  dio.position.set(0, 0, -1400); P.dio = dio; P.tower = tower;

  // ---- shot 15/16: vapour + floating salt grains
  const vapour = makePuffSystem({
    count: 260, color: 0xffffff, life: 7, opacity: 0.32, seed: 21,
    emit: (age, rn) => {
      const x = (rn[0] - 0.5) * 70, z = -10 - rn[1] * 70; const y = 0.3 + age * age * 26 + age * 4;
      return { p: new THREE.Vector3(x + Math.sin(age * 3 + rn[2] * 6) * 1.5, y, z), size: 2.5 + age * 9, a: Math.sin(Math.PI * Math.min(1, age * 1.4)) * (1 - age) };
    },
  });
  scene.add(vapour); P.vapour = vapour;
  const grains = []; const grainMat = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.3, clearcoat: 1, sheen: 1, emissive: 0x223344, emissiveIntensity: 0.2 });
  const grainG = new THREE.Group(); scene.add(grainG);
  for (let i = 0; i < 46; i++) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.32, 0.32), grainMat);
    m.userData = { x: (r() - 0.5) * 16, z: -6 - r() * 22, rx: r() * 6, ry: r() * 6, sp: 0.3 + r() * 0.5 };
    grains.push(m); grainG.add(m);
  }
  P.grains = grainG;
  P.updateGrains = (t, amp) => {
    for (const m of grains) { const d = m.userData; const y = waveHeight(ocean.uniforms.uW.value, amp, d.x, d.z, t); m.position.set(d.x, y + 0.08, d.z); m.rotation.set(d.rx + t * d.sp * 0.4, d.ry + t * d.sp, 0); }
  };
  // cloud that grows (shot 16)
  const growCloud = makeCloudMass(40, 160, 31, 0xffffff); growCloud.position.set(-40, 420, -900); scene.add(growCloud); P.growCloud = growCloud;
  const cloud2 = makeCloudMass(30, 130, 32, 0xffffff); cloud2.position.set(260, 470, -1300); scene.add(cloud2); P.cloud2 = cloud2;
  // distant island with mountains (rain falls there in shot 16)
  const isl = new THREE.PlaneGeometry(1600, 1000, 160, 100); isl.rotateX(-Math.PI / 2);
  const ip = isl.attributes.position; const icol = new Float32Array(ip.count * 3);
  for (let i = 0; i < ip.count; i++) {
    const x = ip.getX(i), z = ip.getZ(i); const e = Math.max(0, 1 - Math.pow(Math.hypot(x / 800, z / 500), 2));
    const h = e * (ridged2(x / 380 + 3, z / 380, 5) * 420 + 20) - 15; ip.setY(i, h);
    const t = clamp(h / 300); icol.set([0.16 + t * 0.2, 0.22 + t * 0.12, 0.12 + t * 0.12], i * 3);
  }
  isl.setAttribute('color', new THREE.BufferAttribute(icol, 3)); isl.computeVertexNormals();
  const island = new THREE.Mesh(isl, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1 }));
  island.position.set(300, 0, -3800); scene.add(island); P.island = island;
  // rain shaft (soft vertical veil)
  const shaftTex = canvasTex(256, 512, (g, w, h) => {
    const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, 'rgba(200,205,215,0.9)'); gr.addColorStop(1, 'rgba(200,205,215,0)');
    for (let i = 0; i < 400; i++) { const x = Math.random() * w; g.fillStyle = gr; g.globalAlpha = 0.05 + Math.random() * 0.1; g.fillRect(x, 0, 1 + Math.random() * 2, h); }
    g.globalAlpha = 1; const hr = g.createLinearGradient(0, 0, w, 0); hr.addColorStop(0, 'rgba(0,0,0,1)'); hr.addColorStop(0.2, 'rgba(0,0,0,0)'); hr.addColorStop(0.8, 'rgba(0,0,0,0)'); hr.addColorStop(1, 'rgba(0,0,0,1)');
    g.globalCompositeOperation = 'destination-out'; g.fillStyle = hr; g.fillRect(0, 0, w, h);
  });
  const shaft = new THREE.Mesh(new THREE.PlaneGeometry(700, 700), new THREE.MeshBasicMaterial({ map: shaftTex, transparent: true, depthWrite: false, opacity: 0, color: 0x9aa3ad }));
  shaft.position.set(330, 420, -3700); shaft.scale.set(0.45, 1, 1); scene.add(shaft); P.shaft = shaft;

  // -------- state helpers
  const W = {
    name: 'ocean', scene, camera, sky, ocean, sun, hemi, P,
    setSun(elev, az, o = {}) {
      const s = setSun(sky, elev, az, o);
      sun.position.copy(s).multiplyScalar(1000); sun.target.position.set(0, 0, 0);
      ocean.uniforms.uSunDir.value.copy(s);
      sun.intensity = o.sunI ?? 3; sun.color.set(o.sunColor ?? 0xfff2df);
      ocean.uniforms.uSunColor.value.set(o.sunColor ?? 0xfff2df);
      hemi.intensity = o.hemi ?? 0.7;
      return s;
    },
    setClouds(cov, o = {}) {
      const u = sky.cloudMat.uniforms; u.uCoverage.value = cov; u.uLit.value.setRGB(...(o.lit ?? [1.6, 1.55, 1.5])); u.uShadow.value.setRGB(...(o.shadow ?? [0.45, 0.5, 0.6]));
    },
    setSea(o = {}) {
      const u = ocean.uniforms;
      u.uW.value = makeWaves(o.wind ?? 30, o.L ?? 45, o.steep ?? 0.6, o.seed ?? 1);
      u.uAmp.value = o.amp ?? 1; u.uDeep.value.set(o.deep ?? 0x00060d); u.uScatter.value.set(o.scatter ?? 0x0b4a52);
      u.uFoamAmt.value = o.foam ?? 0.7; u.uSunSpec.value = o.spec ?? 40; u.uFogDensity.value = o.fog ?? 0.00035;
    },
    hideAll() { [rockGroup, dio, vapour, grainG, growCloud, cloud2, shaft, island].forEach(o => (o.visible = false)); },
    update(t) {
      ocean.uniforms.uTime.value = t; sky.cloudMat.uniforms.uTime.value = t;
      ocean.uniforms.uCam.value.copy(camera.position);
      ocean.mesh.position.set(camera.position.x, 0, camera.position.z);
    },
  };
  return W;
}
