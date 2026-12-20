// Small deterministic helpers shared by the whole project.
import * as THREE from 'three';

export function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
export const smoother = (t) => { t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10); };
export const easeOut = (t) => { t = clamp(t); return 1 - Math.pow(1 - t, 3); };
export const easeIn = (t) => { t = clamp(t); return t * t * t; };
// 0 -> 1 between a and b (seconds) with smoothstep
export const ramp = (t, a, b) => smooth((t - a) / (b - a));
export const ramp2 = (t, a, b) => smoother((t - a) / (b - a));
// rises over [a,b], falls over [c,d]
export const window4 = (t, a, b, c, d) => Math.min(ramp(t, a, b), 1 - ramp(t, c, d));

export const V = (x, y, z) => new THREE.Vector3(x, y, z);

// Camera path: keys = [{t, pos:[x,y,z], tgt:[x,y,z], fov}], t in seconds (local).
// Interpolates with smoother easing between consecutive keys (piecewise),
// using Catmull-Rom on positions so that multi-key moves stay continuous.
export function camPath(keys, t, ease = 0.6) {
  const t0 = keys[0].t, tN = keys[keys.length - 1].t;
  if (t <= t0) return keyOut(keys[0]);
  if (t >= tN) return keyOut(keys[keys.length - 1]);
  // global easing over the whole move, then Catmull-Rom through the keys
  const u = (t - t0) / (tN - t0);
  const te = t0 + (tN - t0) * ((1 - ease) * u + ease * smoother(u));
  let i = 0;
  while (i < keys.length - 2 && te > keys[i + 1].t) i++;
  const k0 = keys[Math.max(0, i - 1)], k1 = keys[i], k2 = keys[i + 1], k3 = keys[Math.min(keys.length - 1, i + 2)];
  const e = (te - k1.t) / (k2.t - k1.t);
  return {
    pos: cr(k0.pos, k1.pos, k2.pos, k3.pos, e),
    tgt: cr(k0.tgt, k1.tgt, k2.tgt, k3.tgt, e),
    fov: lerp(k1.fov ?? 40, k2.fov ?? 40, e),
  };
}
function keyOut(k) { return { pos: k.pos.slice(), tgt: k.tgt.slice(), fov: k.fov ?? 40 }; }
function cr(p0, p1, p2, p3, t) {
  const out = [0, 0, 0];
  const t2 = t * t, t3 = t2 * t;
  for (let j = 0; j < 3; j++) {
    out[j] = 0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3);
  }
  return out;
}

// piecewise-constant time-rate integrator: segs = [[t0, rate], [t1, rate], ...]
export function warp(t, segs) {
  let tau = 0;
  for (let i = 0; i < segs.length; i++) {
    const [ts, r] = segs[i];
    const te = i + 1 < segs.length ? segs[i + 1][0] : Infinity;
    if (t <= ts) break;
    tau += (Math.min(t, te) - ts) * r;
  }
  return tau;
}
