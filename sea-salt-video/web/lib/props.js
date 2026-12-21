import * as THREE from 'three';
import { rng, noise3, fbm3, canvasTex, softDotTex, puffTex } from './util.js';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';

// ---------------------------------------------------------------- text sprite (latin / formula text on ions)
export function textSprite(text, { color = '#ffffff', size = 1, font = '800 150px Inter, "Noto Sans Tamil", sans-serif', stroke = 'rgba(0,0,0,0.55)' } = {}) {
  const tex = canvasTex(512, 256, (g, w, h) => {
    g.font = font; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.lineWidth = 14; g.strokeStyle = stroke; g.strokeText(text, w / 2, h / 2 + 6);
    g.fillStyle = color; g.fillText(text, w / 2, h / 2 + 6);
  });
  const m = new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, depthTest: false, fog: false });
  const s = new THREE.Sprite(m); s.scale.set(size * 2, size, 1); s.renderOrder = 20;
  return s;
}

// ---------------------------------------------------------------- ion: glossy glowing sphere + symbol
export const ION_COLORS = {
  'Na⁺': '#b98cff', 'Cl⁻': '#6dff9a', 'Ca²⁺': '#f2f2f2', 'Mg²⁺': '#5ee0ff', 'K⁺': '#ffb347', 'SO₄²⁻': '#ffe066',
};
export function makeIon(sym, r = 0.5, { label = true, glow = 0.6 } = {}) {
  const col = new THREE.Color(ION_COLORS[sym] || '#ffffff');
  const g = new THREE.Group();
  const mat = new THREE.MeshPhysicalMaterial({ color: col, emissive: col, emissiveIntensity: glow, roughness: 0.18, metalness: 0.0, clearcoat: 1, clearcoatRoughness: 0.1, transparent: true });
  const m = new THREE.Mesh(new THREE.SphereGeometry(r, 40, 24), mat); g.add(m);
  const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: SOFT(), color: col, transparent: true, opacity: 0.45, blending: THREE.AdditiveBlending, depthWrite: false, fog: false }));
  halo.scale.setScalar(r * 4.2); g.add(halo);
  if (label) { const t = textSprite(sym, { size: r * 1.15, color: '#ffffff' }); t.position.set(0, 0, 0); g.add(t); g.userData.text = t; }
  g.userData = { ...g.userData, mat, halo, sym, r };
  g.setOpacity = (o) => { mat.opacity = o; halo.material.opacity = 0.45 * o; if (g.userData.text) g.userData.text.material.opacity = o; g.visible = o > 0.01; };
  return g;
}
let _soft; export const SOFT = () => (_soft ||= softDotTex(128));
let _puffs; export const PUFFS = () => (_puffs ||= [puffTex(256, 1), puffTex(256, 2), puffTex(256, 3), puffTex(256, 4)]);

// ---------------------------------------------------------------- CO2 molecule
export function makeCO2(scale = 1) {
  const g = new THREE.Group();
  const c = new THREE.Mesh(new THREE.SphereGeometry(0.07 * scale, 32, 20), new THREE.MeshPhysicalMaterial({ color: 0x2a2a2e, roughness: 0.25, clearcoat: 1 }));
  const om = new THREE.MeshPhysicalMaterial({ color: 0xe0362f, roughness: 0.25, clearcoat: 1 });
  const o1 = new THREE.Mesh(new THREE.SphereGeometry(0.062 * scale, 32, 20), om); o1.position.x = 0.11 * scale;
  const o2 = o1.clone(); o2.position.x = -0.11 * scale;
  const bm = new THREE.MeshStandardMaterial({ color: 0xcccccc, roughness: 0.4 });
  const b = new THREE.Mesh(new THREE.CylinderGeometry(0.014 * scale, 0.014 * scale, 0.22 * scale, 12), bm); b.rotation.z = Math.PI / 2;
  g.add(c, o1, o2, b);
  return g;
}

// ---------------------------------------------------------------- raindrop (refractive look, env-cube based)
export function dropMaterial(cube) {
  return new THREE.ShaderMaterial({
    transparent: true,
    uniforms: { uSky: { value: cube }, uTint: { value: new THREE.Color(1, 1, 1) }, uAcid: { value: 0 }, uOpacity: { value: 1 } },
    vertexShader: `varying vec3 vN; varying vec3 vW; void main(){ vec4 w = modelMatrix*vec4(position,1.0); vW=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }`,
    fragmentShader: `uniform samplerCube uSky; uniform vec3 uTint; uniform float uAcid, uOpacity; varying vec3 vN; varying vec3 vW;
      void main(){ vec3 V=normalize(cameraPosition-vW); vec3 n=normalize(vN); float ndv=clamp(dot(n,V),0.0,1.0);
        vec3 rf=refract(-V,n,1.0/1.33); vec3 rl=reflect(-V,n);
        vec3 refr=textureCube(uSky, rf).rgb; vec3 refl=textureCube(uSky, rl).rgb;
        float F=0.02+0.98*pow(1.0-ndv,5.0);
        vec3 col=mix(refr*uTint*vec3(0.42,0.47,0.52), refl*1.15, clamp(F*1.6,0.0,1.0));
        col += vec3(0.75,1.0,0.35)*uAcid*(0.15+0.6*pow(1.0-ndv,2.0));
        float edge = pow(1.0-ndv, 3.0);
        col += vec3(1.0)*pow(max(dot(rl, normalize(vec3(0.3,0.8,0.4))),0.0),60.0)*1.5;
        gl_FragColor=vec4(col, uOpacity*(0.82+0.18*edge));
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
}

// ---------------------------------------------------------------- rain streaks (GPU, deterministic in time)
export function makeRain(count = 9000, box = new THREE.Vector3(60, 40, 60), len = 0.9, speed = 13) {
  const r = rng(77);
  const pos = new Float32Array(count * 2 * 3), seed = new Float32Array(count * 2 * 4);
  for (let i = 0; i < count; i++) {
    const x = (r() - 0.5) * box.x, y = r() * box.y, z = (r() - 0.5) * box.z, s = 0.7 + r() * 0.6;
    for (let k = 0; k < 2; k++) { pos.set([x, y, z], (i * 2 + k) * 3); seed.set([x, y, z, s], (i * 2 + k) * 4); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('aSeed', new THREE.BufferAttribute(seed, 4));
  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, fog: false,
    uniforms: { uTime: { value: 0 }, uCenter: { value: new THREE.Vector3() }, uBox: { value: box }, uLen: { value: len }, uSpeed: { value: speed }, uOpacity: { value: 0.35 }, uWind: { value: new THREE.Vector2(1.5, 0.4) }, uColor: { value: new THREE.Color(0.75, 0.8, 0.88) } },
    vertexShader: `attribute vec4 aSeed; uniform float uTime,uLen,uSpeed; uniform vec3 uCenter,uBox; uniform vec2 uWind; varying float vK;
      void main(){ float k = mod(float(gl_VertexID), 2.0); float s = aSeed.w;
        float y = mod(aSeed.y - uTime*uSpeed*s - uCenter.y, uBox.y) + uCenter.y - uBox.y*0.5;
        vec3 p = vec3(mod(aSeed.x - uCenter.x + uBox.x*0.5, uBox.x) + uCenter.x - uBox.x*0.5, y, mod(aSeed.z - uCenter.z + uBox.z*0.5, uBox.z) + uCenter.z - uBox.z*0.5);
        vec3 dir = normalize(vec3(uWind.x, -uSpeed, uWind.y));
        p -= dir * uLen * k * s; vK = k;
        gl_Position = projectionMatrix*viewMatrix*vec4(p,1.0); }`,
    fragmentShader: `uniform float uOpacity; uniform vec3 uColor; varying float vK; void main(){ gl_FragColor = vec4(uColor, uOpacity*(1.0-vK*0.85));
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const lines = new THREE.LineSegments(g, mat); lines.frustumCulled = false; lines.renderOrder = 5;
  return { obj: lines, mat };
}

// ---------------------------------------------------------------- rock (displaced icosahedron with vertex colours)
export function makeRock({ radius = 2, detail = 5, seed = 1, flat = 0.7, colA = [0.36, 0.33, 0.3], colB = [0.2, 0.19, 0.18], rough = 0.85 } = {}) {
  let g = new THREE.IcosahedronGeometry(radius, detail); g.deleteAttribute('normal'); g.deleteAttribute('uv'); g = mergeVertices(g);
  const p = g.attributes.position; const col = new Float32Array(p.count * 3);
  const v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i); const n = v.clone().normalize();
    const big = fbm3(n.x * 1.2 + seed, n.y * 1.2, n.z * 1.2 - seed, 4);
    const sm = fbm3(n.x * 6 + seed * 3, n.y * 6, n.z * 6, 3);
    const fine = fbm3(n.x * 22 + seed, n.y * 22, n.z * 22, 3);
    const crack = Math.pow(Math.max(0, 1 - Math.abs(fbm3(n.x * 4 - seed, n.y * 4 + 2, n.z * 4, 3)) * 9), 4);
    let d = 1 + big * 0.35 + sm * 0.09 + fine * 0.025 - crack * 0.03;
    // facet-like flattening (cut planes)
    v.copy(n).multiplyScalar(radius * d); v.y *= flat;
    if (v.y < -radius * 0.3) v.y = -radius * 0.3 + (v.y + radius * 0.3) * 0.2;
    p.setXYZ(i, v.x, v.y, v.z);
    const t = Math.min(1, Math.max(0, 0.5 + sm * 1.5 + big * 0.5 + fine * 1.2)) * (1 - crack * 0.6);
    const vein = Math.pow(Math.max(0, 1 - Math.abs(fbm3(n.x * 3 + 9, n.y * 9, n.z * 3, 2)) * 6), 3) * 0.25;
    col[i * 3] = colA[0] * t + colB[0] * (1 - t) + vein; col[i * 3 + 1] = colA[1] * t + colB[1] * (1 - t) + vein; col[i * 3 + 2] = colA[2] * t + colB[2] * (1 - t) + vein;
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.computeVertexNormals();
  const m = rockDetail(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: rough, metalness: 0 }), 1.5 / Math.max(0.5, radius * 0.5), 0.3, 0.5);
  return new THREE.Mesh(g, m);
}

// ---------------------------------------------------------------- cloud mass from puff sprites
export function makeCloudMass(n = 26, size = 80, seed = 1, color = 0xffffff) {
  const g = new THREE.Group(); const r = rng(seed); const P = PUFFS();
  for (let i = 0; i < n; i++) {
    const m = new THREE.SpriteMaterial({ map: P[i % 4], color, transparent: true, depthWrite: false, opacity: 0.9, fog: false });
    const s = new THREE.Sprite(m);
    const a = r() * Math.PI * 2, rr = Math.pow(r(), 0.6);
    s.position.set(Math.cos(a) * rr * size, (r() - 0.3) * size * 0.35 * (1 - rr * 0.5), Math.sin(a) * rr * size * 0.6);
    const sc = size * (0.55 + r() * 0.6) * (1 - rr * 0.35); s.scale.set(sc, sc * 0.8, 1);
    s.userData.base = s.position.clone(); s.userData.sc = sc;
    g.add(s);
  }
  g.setOpacity = (o) => g.children.forEach(s => { s.material.opacity = 0.9 * o; });
  g.setColor = (c) => g.children.forEach(s => s.material.color.set(c));
  return g;
}

// ---------------------------------------------------------------- 3D arrow (tube + cone along a curve)
export function makeArrow(points, { color = 0x4fc3ff, radius = 0.15, emissive = 0.8 } = {}) {
  const curve = new THREE.CatmullRomCurve3(points);
  const mat = new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: emissive, roughness: 0.4, transparent: true });
  const tubeGeo = new THREE.TubeGeometry(curve, 64, radius, 10, false);
  const tube = new THREE.Mesh(tubeGeo, mat);
  const cone = new THREE.Mesh(new THREE.ConeGeometry(radius * 2.6, radius * 6, 20), mat);
  const g = new THREE.Group(); g.add(tube, cone);
  const total = tubeGeo.index.count;
  g.setProgress = (u) => {
    u = Math.max(0.001, Math.min(1, u));
    tube.geometry.setDrawRange(0, Math.floor(total * u / 6) * 6);
    const p = curve.getPointAt(u), t = curve.getTangentAt(u);
    cone.position.copy(p); cone.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), t);
  };
  g.setOpacity = (o) => { mat.opacity = o; g.visible = o > 0.01; };
  g.curve = curve;
  return g;
}

// ---------------------------------------------------------------- particle puffs (smoke / vapour) deterministic in time
export function makePuffSystem({ count = 120, tex = null, color = 0xffffff, blending = THREE.NormalBlending, life = 6, emit, opacity = 0.6, seed = 5 }) {
  const g = new THREE.Group(); const r = rng(seed); const P = PUFFS();
  const items = [];
  for (let i = 0; i < count; i++) {
    const m = new THREE.SpriteMaterial({ map: tex || P[i % 4], color, transparent: true, depthWrite: false, blending, opacity: 0 });
    const s = new THREE.Sprite(m); g.add(s);
    items.push({ s, off: r() * life, rnd: [r(), r(), r(), r()], rot: (r() - 0.5) });
  }
  g.update = (t, k = 1) => {
    for (const it of items) {
      const age = ((t + it.off) % life) / life; // 0..1
      const st = emit(age, it.rnd, t);
      it.s.position.copy(st.p); it.s.scale.setScalar(st.size); it.s.material.rotation = it.rot * t + it.rnd[3] * 6;
      it.s.material.opacity = st.a * opacity * k;
      if (st.color) it.s.material.color.copy(st.color);
    }
  };
  return g;
}

// ---------------------------------------------------------------- gradient backdrop sphere
export function makeGradientBackdrop(top, bottom, { radius = 3000, caustics = 0 } = {}) {
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { uTop: { value: new THREE.Color(top) }, uBot: { value: new THREE.Color(bottom) }, uTime: { value: 0 }, uC: { value: caustics } },
    vertexShader: `varying vec3 vD; void main(){ vD = position; vec4 p = projectionMatrix*modelViewMatrix*vec4(position,1.0); gl_Position = p.xyww; }`,
    fragmentShader: `uniform vec3 uTop,uBot; uniform float uTime,uC; varying vec3 vD;
      void main(){ vec3 d = normalize(vD); float h = d.y*0.5+0.5; vec3 c = mix(uBot, uTop, pow(clamp(h,0.0,1.0),1.6));
        float rays = 0.0; if (uC > 0.0) { float a = atan(d.x, d.z); rays = pow(max(0.0, sin(a*9.0 + uTime*0.15)*sin(a*5.3 - uTime*0.1)), 3.0) * smoothstep(0.2, 1.0, d.y); }
        c += uTop * rays * uC;
        gl_FragColor = vec4(c,1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const m = new THREE.Mesh(new THREE.SphereGeometry(radius, 48, 24), mat); m.renderOrder = -10; m.frustumCulled = false;
  return m;
}

// ---------------------------------------------------------------- floating motes (marine snow / bokeh)
export function makeMotes(count = 1500, box = 60, size = 0.08, color = 0xcfe8ff, opacity = 0.6, seed = 9) {
  const r = rng(seed); const pos = new Float32Array(count * 3); const sd = new Float32Array(count);
  for (let i = 0; i < count; i++) { pos.set([(r() - 0.5) * box, (r() - 0.5) * box, (r() - 0.5) * box], i * 3); sd[i] = r(); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aS', new THREE.BufferAttribute(sd, 1));
  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { uTime: { value: 0 }, uMap: { value: SOFT() }, uSize: { value: size * 1000 }, uColor: { value: new THREE.Color(color) }, uOp: { value: opacity }, uBox: { value: box }, uCenter: { value: new THREE.Vector3() } },
    vertexShader: `attribute float aS; uniform float uTime,uSize,uBox; uniform vec3 uCenter; varying float vA;
      void main(){ vec3 p = position + vec3(sin(uTime*0.3+aS*30.0)*0.6, -uTime*(0.08+aS*0.12), cos(uTime*0.25+aS*20.0)*0.6);
        p = mod(p - uCenter + uBox*0.5, uBox) + uCenter - uBox*0.5;
        vec4 mv = modelViewMatrix*vec4(p,1.0); gl_Position = projectionMatrix*mv;
        gl_PointSize = uSize*(0.4+aS)/max(-mv.z, 0.5); vA = smoothstep(uBox*0.5, uBox*0.2, length(p-uCenter)); }`,
    fragmentShader: `uniform sampler2D uMap; uniform vec3 uColor; uniform float uOp; varying float vA;
      void main(){ vec4 t = texture2D(uMap, gl_PointCoord); gl_FragColor = vec4(uColor, t.a*uOp*vA); }`,
  });
  const pts = new THREE.Points(g, mat); pts.frustumCulled = false;
  return { obj: pts, mat };
}

// ---------------------------------------------------------------- world-space rock grain + bump (no UVs needed)
export function rockDetail(mat, freq = 3.0, bump = 0.6, tint = 0.35) {
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uRF = { value: freq }; sh.uniforms.uRB = { value: bump }; sh.uniforms.uRT = { value: tint };
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vRW;')
      .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvRW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vRW; uniform float uRF, uRB, uRT;
      float rh3(vec3 p){ p = fract(p*0.3183099 + 0.1); p *= 17.0; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
      float rn3(vec3 x){ vec3 i = floor(x), f = fract(x); f = f*f*(3.0-2.0*f);
        return mix(mix(mix(rh3(i), rh3(i+vec3(1,0,0)), f.x), mix(rh3(i+vec3(0,1,0)), rh3(i+vec3(1,1,0)), f.x), f.y),
                   mix(mix(rh3(i+vec3(0,0,1)), rh3(i+vec3(1,0,1)), f.x), mix(rh3(i+vec3(0,1,1)), rh3(i+vec3(1,1,1)), f.x), f.y), f.z); }
      float rfbm(vec3 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 5; i++) { s += a*rn3(p); p = p*2.07 + 1.3; a *= 0.5; } return s; }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
      float rH = rfbm(vRW*uRF); float rH2 = rfbm(vRW*uRF*6.0);
      diffuseColor.rgb *= mix(1.0 - uRT, 1.0 + uRT*0.6, rH) * (0.85 + 0.3*rH2);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      { float hh = rfbm(vRW*uRF*2.0)*0.75 + rfbm(vRW*uRF*6.0)*0.25; vec2 dh = vec2(dFdx(hh), dFdy(hh)) * uRB * 12.0;
        vec3 vSigmaX = dFdx(-vViewPosition), vSigmaY = dFdy(-vViewPosition); vec3 vN = normal;
        vec3 R1 = cross(vSigmaY, vN), R2 = cross(vN, vSigmaX); float fDet = dot(vSigmaX, R1);
        vec3 vGrad = sign(fDet) * (dh.x * R1 + dh.y * R2); normal = normalize(abs(fDet) * vN - vGrad); }`);
  };
  return mat;
}
