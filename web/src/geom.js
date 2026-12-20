// Geometry helpers: sweeping 2D profiles along paths that lie in the xy-plane.
import * as THREE from 'three';

// pts: [{x, y, ang}] (ang = tangent angle in xy). profile: [[u, w], ...] closed polygon,
// u along the left normal n = (-sin ang, cos ang), w along +z. Options: z offset, caps, smooth.
export function sweep(pts, profile, { z = 0, caps = true, smooth = false, uScale = 1 } = {}) {
  const pos = [], nor = [], uv = [], idx = [];
  const P = profile.length;
  // cumulative length for uv
  const cum = [0];
  for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y));

  const world = (p, u, w) => {
    const nx = -Math.sin(p.ang), ny = Math.cos(p.ang);
    return [p.x + u * nx, p.y + u * ny, z + w];
  };
  const edgeNormal2 = (a, b) => { const du = b[0] - a[0], dw = b[1] - a[1]; const l = Math.hypot(du, dw) || 1; return [dw / l, -du / l]; };
  // orientation of profile (signed area) to get outward normals
  let area = 0; for (let j = 0; j < P; j++) { const a = profile[j], b = profile[(j + 1) % P]; area += a[0] * b[1] - b[0] * a[1]; }
  const sgn = area > 0 ? 1 : -1;
  const n3 = (p, nu, nw) => { const nx = -Math.sin(p.ang), ny = Math.cos(p.ang); return [nu * nx * sgn, nu * ny * sgn, nw * sgn]; };

  const pushTri = (a, b, c, want) => {
    // ensure winding matches desired normal
    const A = pos.slice(a * 3, a * 3 + 3), B = pos.slice(b * 3, b * 3 + 3), C = pos.slice(c * 3, c * 3 + 3);
    const e1 = [B[0] - A[0], B[1] - A[1], B[2] - A[2]], e2 = [C[0] - A[0], C[1] - A[1], C[2] - A[2]];
    const cr = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]];
    if (cr[0] * want[0] + cr[1] * want[1] + cr[2] * want[2] < 0) idx.push(a, c, b); else idx.push(a, b, c);
  };

  if (smooth) {
    const vn = profile.map((p, j) => {
      const a = edgeNormal2(profile[(j - 1 + P) % P], p), b = edgeNormal2(p, profile[(j + 1) % P]);
      const s = [a[0] + b[0], a[1] + b[1]]; const l = Math.hypot(s[0], s[1]) || 1; return [s[0] / l, s[1] / l];
    });
    for (let i = 0; i < pts.length; i++) for (let j = 0; j < P; j++) {
      pos.push(...world(pts[i], profile[j][0], profile[j][1])); nor.push(...n3(pts[i], vn[j][0], vn[j][1]));
      uv.push(cum[i] * uScale, j / P);
    }
    for (let i = 0; i < pts.length - 1; i++) for (let j = 0; j < P; j++) {
      const a = i * P + j, b = i * P + (j + 1) % P, c = (i + 1) * P + j, d = (i + 1) * P + (j + 1) % P;
      const want = nor.slice(a * 3, a * 3 + 3);
      pushTri(a, b, d, want); pushTri(a, d, c, want);
    }
  } else {
    for (let j = 0; j < P; j++) {
      const pa = profile[j], pb = profile[(j + 1) % P]; const en = edgeNormal2(pa, pb);
      const base = pos.length / 3;
      for (let i = 0; i < pts.length; i++) {
        pos.push(...world(pts[i], pa[0], pa[1])); nor.push(...n3(pts[i], en[0], en[1])); uv.push(cum[i] * uScale, j / P);
        pos.push(...world(pts[i], pb[0], pb[1])); nor.push(...n3(pts[i], en[0], en[1])); uv.push(cum[i] * uScale, (j + 1) / P);
      }
      for (let i = 0; i < pts.length - 1; i++) {
        const a = base + i * 2, b = a + 1, c = a + 2, d = a + 3;
        const want = nor.slice(a * 3, a * 3 + 3);
        pushTri(a, b, d, want); pushTri(a, d, c, want);
      }
    }
  }
  if (caps) {
    const tris = THREE.ShapeUtils.triangulateShape(profile.map(([u, w]) => new THREE.Vector2(u, w)), []);
    for (const [end, dir] of [[0, -1], [pts.length - 1, 1]]) {
      const p = pts[end]; const t = [Math.cos(p.ang) * dir, Math.sin(p.ang) * dir, 0];
      const base = pos.length / 3;
      for (const [u, w] of profile) { pos.push(...world(p, u, w)); nor.push(...t); uv.push(0, 0); }
      for (const tr of tris) pushTri(base + tr[0], base + tr[1], base + tr[2], t);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  return g;
}

export function rect(u0, u1, w0, w1) { return [[u0, w0], [u1, w0], [u1, w1], [u0, w1]]; }

export function roundedRect(cx, cy, w, h, r, seg = 4) {
  const pts = [];
  const corners = [[cx + w / 2 - r, cy + h / 2 - r, 0], [cx - w / 2 + r, cy + h / 2 - r, Math.PI / 2], [cx - w / 2 + r, cy - h / 2 + r, Math.PI], [cx + w / 2 - r, cy - h / 2 + r, 1.5 * Math.PI]];
  for (const [x, y, a0] of corners) for (let i = 0; i <= seg; i++) { const a = a0 + (i / seg) * Math.PI / 2; pts.push([x + r * Math.cos(a), y + r * Math.sin(a)]); }
  return pts;
}

// Resample a function-defined curve y(x) on [x0, x1] into sweep points
export function curvePts(x0, x1, fy, step = 0.02) {
  const n = Math.max(2, Math.ceil((x1 - x0) / step));
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const x = x0 + (x1 - x0) * i / n; const y = fy(x);
    const h = 1e-3; const ang = Math.atan2(fy(x + h) - fy(x - h), 2 * h);
    pts.push({ x, y, ang });
  }
  return pts;
}

// closed polyline -> sweep points with tangents
export function polyPts(arr) {
  return arr.map((p, i) => {
    const a = arr[Math.max(0, i - 1)], b = arr[Math.min(arr.length - 1, i + 1)];
    return { x: p.x, y: p.y, ang: Math.atan2(b.y - a.y, b.x - a.x) };
  });
}

export function box(w, h, d, x = 0, y = 0, z = 0) { const g = new THREE.BoxGeometry(w, h, d); g.translate(x, y, z); return g; }
export function cylZ(r, len, x = 0, y = 0, z = 0, seg = 24) { const g = new THREE.CylinderGeometry(r, r, len, seg); g.rotateX(Math.PI / 2); g.translate(x, y, z); return g; }
