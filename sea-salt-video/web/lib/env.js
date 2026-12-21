import * as THREE from 'three';
import { Sky } from 'three/addons/objects/Sky.js';

const NOISE_GLSL = /* glsl */`
float hash12(vec2 p){ vec3 p3=fract(vec3(p.xyx)*.1031); p3+=dot(p3,p3.yzx+33.33); return fract((p3.x+p3.y)*p3.z); }
float vnoise(vec2 p){ vec2 i=floor(p), f=fract(p); vec2 u=f*f*(3.0-2.0*f);
  return mix(mix(hash12(i),hash12(i+vec2(1,0)),u.x), mix(hash12(i+vec2(0,1)),hash12(i+vec2(1,1)),u.x), u.y); }
float fbm(vec2 p){ float a=0.5, s=0.0; mat2 m=mat2(1.6,1.2,-1.2,1.6); for(int i=0;i<6;i++){ s+=a*vnoise(p); p=m*p; a*=0.5; } return s; }
`;
export { NOISE_GLSL };

// ---------------------------------------------------------------- sky + clouds
export function makeSky() {
  const sky = new Sky();
  sky.scale.setScalar(20000);
  sky.material.fog = false;
  sky.renderOrder = -10;
  sky.frustumCulled = false;

  const cloudMat = new THREE.ShaderMaterial({
    side: THREE.BackSide, transparent: true, depthWrite: false, fog: false,
    uniforms: {
      uTime: { value: 0 }, uCoverage: { value: 0.4 }, uOpacity: { value: 1 },
      uSunDir: { value: new THREE.Vector3(0, 0.3, -1).normalize() },
      uLit: { value: new THREE.Color(1.6, 1.55, 1.5) }, uShadow: { value: new THREE.Color(0.45, 0.5, 0.6) },
      uScale: { value: 1.0 },
    },
    vertexShader: `varying vec3 vDir; void main(){ vDir = position; vec4 p = projectionMatrix*modelViewMatrix*vec4(position,1.0); gl_Position = p.xyww; }`,
    fragmentShader: NOISE_GLSL + `
      varying vec3 vDir; uniform float uTime,uCoverage,uOpacity,uScale; uniform vec3 uSunDir,uLit,uShadow;
      void main(){
        vec3 d = normalize(vDir);
        if (d.y < 0.0) discard;
        vec2 p = d.xz/(d.y+0.08)*uScale;
        vec2 q = p*0.85 + vec2(uTime*0.012, uTime*0.004);
        float n = fbm(q*1.3) + 0.35*fbm(q*4.0+3.1) - 0.17;
        float thr = 1.0 - uCoverage*0.92;
        float dens = smoothstep(thr - 0.12, thr + 0.16, n);
        vec2 so = normalize(uSunDir.xz+1e-4)*0.06;
        float n2 = fbm((q+so)*1.3) + 0.35*fbm((q+so)*4.0+3.1) - 0.17;
        float light = clamp(0.55 + (n - n2)*5.0, 0.0, 1.0);
        light = mix(light, 1.0, (1.0-dens)*0.6);
        vec3 col = mix(uShadow, uLit, light);
        float sunAmt = pow(max(dot(d, normalize(uSunDir)), 0.0), 12.0);
        col += uLit * sunAmt * 0.9 * (1.0 - dens*0.7);
        float hz = smoothstep(0.0, 0.12, d.y);
        gl_FragColor = vec4(col, dens*hz*uOpacity);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const clouds = new THREE.Mesh(new THREE.SphereGeometry(15000, 64, 32), cloudMat);
  clouds.renderOrder = -9; clouds.frustumCulled = false;
  return { sky, clouds, cloudMat };
}

export function setSun(skyObj, elevDeg, azimDeg, opts = {}) {
  const phi = THREE.MathUtils.degToRad(90 - elevDeg);
  const theta = THREE.MathUtils.degToRad(azimDeg);
  const sun = new THREE.Vector3().setFromSphericalCoords(1, phi, theta);
  const u = skyObj.sky.material.uniforms;
  u.sunPosition.value.copy(sun);
  u.turbidity.value = opts.turbidity ?? 2.0;
  u.rayleigh.value = opts.rayleigh ?? 1.0;
  u.mieCoefficient.value = opts.mie ?? 0.003;
  u.mieDirectionalG.value = opts.mieG ?? 0.8;
  skyObj.cloudMat.uniforms.uSunDir.value.copy(sun);
  return sun;
}

// ---------------------------------------------------------------- ocean
function radialGrid(rings = 300, segs = 360, r0 = 0.6, r1 = 6000) {
  const pos = [], idx = [];
  pos.push(0, 0, 0);
  for (let i = 0; i < rings; i++) {
    const t = i / (rings - 1);
    const r = r0 * Math.pow(r1 / r0, t);
    for (let j = 0; j < segs; j++) {
      const a = j / segs * Math.PI * 2;
      pos.push(Math.cos(a) * r, 0, Math.sin(a) * r);
    }
  }
  for (let j = 0; j < segs; j++) idx.push(0, 1 + (j + 1) % segs, 1 + j);
  for (let i = 0; i < rings - 1; i++) for (let j = 0; j < segs; j++) {
    const a = 1 + i * segs + j, b = 1 + i * segs + (j + 1) % segs, c = a + segs, d = b + segs;
    idx.push(a, b, c, b, d, c);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  return g;
}

export function makeWaves(windDeg = 30, baseL = 60, steep = 0.6, seed = 1) {
  const out = [];
  let s = seed * 9.13;
  const rnd = () => { s = (s * 16807 + 0.37) % 1; s = Math.abs(Math.sin(s * 12.9898 + 78.233) * 43758.5453) % 1; return s; };
  for (let i = 0; i < 8; i++) {
    const a = THREE.MathUtils.degToRad(windDeg + (rnd() - 0.5) * 80);
    const L = baseL * Math.pow(0.68, i) * (0.85 + rnd() * 0.3);
    out.push(new THREE.Vector4(Math.cos(a), Math.sin(a), steep / 8 * (1.2 - i * 0.04), L));
  }
  return out;
}

export function makeOcean() {
  const uniforms = {
    uTime: { value: 0 }, uAmp: { value: 1 },
    uW: { value: makeWaves() },
    uCam: { value: new THREE.Vector3() },
    uSky: { value: null },
    uSunDir: { value: new THREE.Vector3(0, 0.3, -1).normalize() },
    uSunColor: { value: new THREE.Color(1, 0.95, 0.85) },
    uSunSpec: { value: 40 },
    uDeep: { value: new THREE.Color(0.0, 0.02, 0.045) },
    uScatter: { value: new THREE.Color(0.0, 0.18, 0.2) },
    uDetail: { value: 1.0 },
    uFoamAmt: { value: 0.8 }, uFoamThr: { value: 0.55 },
    uFogDensity: { value: 0.00045 },
    uFlow: { value: new THREE.Vector2(0, 0) },
    uTint: { value: new THREE.Color(1, 1, 1) },
  };
  const mat = new THREE.ShaderMaterial({
    uniforms,
    vertexShader: /* glsl */`
      uniform float uTime, uAmp; uniform vec4 uW[8]; uniform vec3 uCam;
      varying vec3 vWP; varying vec3 vN; varying float vH; varying float vJ;
      void main(){
        vec4 wp = modelMatrix*vec4(position,1.0);
        vec3 p = wp.xyz; vec2 xz = p.xz;
        float dist = length(xz - uCam.xz);
        float fade = uAmp * clamp(1.0 - dist/2500.0, 0.0, 1.0);
        vec3 T = vec3(1.0,0.0,0.0), B = vec3(0.0,0.0,1.0), disp = vec3(0.0);
        for (int i=0;i<8;i++){
          vec4 w = uW[i]; vec2 d = normalize(w.xy); float k = 6.28318/w.w; float c = sqrt(9.81/k);
          float wa = w.z*fade*clamp(1.0 - dist/(w.w*40.0), 0.0, 1.0); float a = wa/k; float f = k*(dot(d,xz) - c*uTime) + float(i)*1.7;
          float cf = cos(f), sf = sin(f);
          disp += vec3(d.x*a*cf, a*sf, d.y*a*cf);
          T += vec3(-d.x*d.x*wa*sf, d.x*wa*cf, -d.x*d.y*wa*sf);
          B += vec3(-d.x*d.y*wa*sf, d.y*wa*cf, -d.y*d.y*wa*sf);
        }
        p += disp; vH = disp.y; vN = normalize(cross(B,T)); vWP = p;
        vJ = T.x*B.z - T.z*B.x;
        gl_Position = projectionMatrix*viewMatrix*vec4(p,1.0);
      }`,
    fragmentShader: NOISE_GLSL + /* glsl */`
      uniform samplerCube uSky; uniform vec3 uSunDir, uSunColor, uDeep, uScatter, uTint;
      uniform float uTime, uDetail, uFoamAmt, uFoamThr, uSunSpec, uFogDensity; uniform vec2 uFlow;
      varying vec3 vWP; varying vec3 vN; varying float vH; varying float vJ;
      vec2 detailGrad(vec2 p, float t, float dist){
        vec2 g = vec2(0.0); float L = 11.0; float ang = 0.4;
        for (int i=0;i<22;i++){
          vec2 d = vec2(cos(ang), sin(ang)); float k = 6.28318/L; float c = sqrt(9.81/k);
          float fade = clamp(1.0 - dist/(L*90.0), 0.0, 1.0);
          float f = k*(dot(d,p - uFlow*t) - c*t) + float(i)*2.1;
          g += d * (0.05 * cos(f) * fade);
          L *= 0.86; ang += 2.39996;
        }
        return g;
      }
      void main(){
        vec3 toCam = cameraPosition - vWP; float dist = length(toCam); vec3 V = toCam/dist;
        vec2 g = detailGrad(vWP.xz, uTime, dist) * uDetail;
        vec3 n = normalize(vN + vec3(-g.x, 0.0, -g.y));
        float ndv = clamp(dot(n,V), 0.0, 1.0);
        vec3 R = reflect(-V, n); R.y = abs(R.y) + 0.01;
        vec3 refl = textureCube(uSky, R).rgb;
        float F = 0.02 + 0.98*pow(1.0-ndv, 5.0);
        vec3 L = normalize(uSunDir);
        float sunUp = clamp(L.y*3.0, 0.15, 1.0);
        float crest = clamp(vH*0.6 + 0.4, 0.0, 1.6);
        float sss = pow(max(dot(-V, L), 0.0), 4.0) * crest;
        vec3 body = uDeep + uScatter*(0.35*crest + 1.6*sss + 0.25*max(dot(n,L),0.0))*sunUp;
        vec3 col = mix(body*uTint, refl, F);
        float s = pow(max(dot(R, L), 0.0), 900.0)*uSunSpec + pow(max(dot(R, L), 0.0), 90.0)*uSunSpec*0.03;
        col += uSunColor * s;
        float fn = vnoise(vWP.xz*0.9 + uTime*0.25)*0.6 + vnoise(vWP.xz*3.1 - uTime*0.3)*0.4;
        float foam = smoothstep(uFoamThr, uFoamThr - 0.35, vJ) * smoothstep(0.25, 0.75, fn) * uFoamAmt;
        foam *= clamp(1.0 - dist/600.0, 0.0, 1.0);
        vec3 amb = textureCube(uSky, vec3(0.0,1.0,0.0)).rgb;
        col = mix(col, amb*0.9 + uSunColor*0.25*sunUp, foam);
        vec3 hz = textureCube(uSky, normalize(vec3(-V.x, 0.015, -V.z))).rgb;
        float fogF = 1.0 - exp(-dist*uFogDensity);
        col = mix(col, hz, clamp(fogF, 0.0, 1.0));
        gl_FragColor = vec4(min(col, vec3(40.0)), 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const mesh = new THREE.Mesh(radialGrid(), mat);
  mesh.frustumCulled = false;
  return { mesh, mat, uniforms };
}

// ---------------------------------------------------------------- environment capture
export class EnvCapture {
  constructor(renderer) {
    this.renderer = renderer;
    this.rt = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    this.cam = new THREE.CubeCamera(1, 40000, this.rt);
    this.pmrem = new THREE.PMREMGenerator(renderer);
    this.scene = new THREE.Scene();
    this.envRT = null;
  }
  capture(objects, bgColor = null) {
    const s = this.scene;
    while (s.children.length) s.remove(s.children[0]);
    const parents = objects.map(o => o.parent);
    objects.forEach(o => s.add(o));
    s.background = bgColor;
    this.cam.update(this.renderer, s);
    objects.forEach((o, i) => { s.remove(o); if (parents[i]) parents[i].add(o); });
    if (this.envRT) this.envRT.dispose();
    this.envRT = this.pmrem.fromCubemap(this.rt.texture);
    return { cube: this.rt.texture, env: this.envRT.texture };
  }
}

// CPU copy of the Gerstner displacement (for floating props)
export function waveHeight(waves, amp, x, z, t) {
  let y = 0;
  for (let i = 0; i < waves.length; i++) {
    const w = waves[i]; const len = Math.hypot(w.x, w.y); const dx = w.x / len, dz = w.y / len;
    const k = 2 * Math.PI / w.w; const c = Math.sqrt(9.81 / k); const a = w.z * amp / k;
    y += a * Math.sin(k * (dx * x + dz * z - c * t) + i * 1.7);
  }
  return y;
}
