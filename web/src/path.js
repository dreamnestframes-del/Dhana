// Escalator geometry in the side plane (x = horizontal travel, y = up). z is across the width.
// The closed loop is the path of the step-chain axles (chain roller centres).
// Steps stay level on the carrying run, turn over at the upper sprocket, run inverted on
// the return run and turn back at the lower end.

export const G = {
  stepWidth: 1.0,        // tread width
  gap: 0.004,            // step-to-skirt clearance in the model (never shown as a number)
  pitch: 0.4,            // step pitch along the chain = tread depth
  hT: 0.10,              // tread top above axle
  rise: 4.5,             // floor-to-floor
  incline: Math.PI / 6,  // 30 degrees
  R1: 1.0,               // lower transition radius (axle path)
  R2: 1.6,               // upper transition radius
  chainPitch: 0.4 / 3,   // three chain links per step
  sprocketTeeth: 16,
  lowerFlat: 2.0,        // axle-path flat length at the lower landing (before adjustment)
  upperFlat: 2.0,
};
G.skirtZ = G.stepWidth / 2 + G.gap;                    // inner face of the skirt
G.Rs = G.sprocketTeeth * G.chainPitch / (2 * Math.PI); // sprocket pitch radius (matches chain)

const S30 = Math.sin(G.incline), C30 = Math.cos(G.incline);

function arcLen(r, a) { return r * a; }

// Build the carrying run as analytic segments, then sample the whole loop.
export function buildLoop(extraIn = null) {
  const y0 = -G.hT; // axle height on the lower flat so tread tops sit at y = 0
  const Linc = (G.rise - (G.R1 + G.R2) * (1 - C30)) / S30;

  // first pass to compute loop length, then extend both flats so the loop is N whole pitches
  const segsFor = (lf, uf) => {
    const segs = [];
    let p = { x: -lf, y: y0 };
    segs.push({ type: 'line', p0: { ...p }, ang: 0, len: lf });
    p = { x: 0, y: y0 };
    segs.push({ type: 'arc', c: { x: 0, y: y0 + G.R1 }, r: G.R1, a0: -Math.PI / 2, da: G.incline, ccw: true });
    p = { x: G.R1 * S30, y: y0 + G.R1 * (1 - C30) };
    segs.push({ type: 'line', p0: { ...p }, ang: G.incline, len: Linc });
    p = { x: p.x + Linc * C30, y: p.y + Linc * S30 };
    // upper transition: centre below path
    const c2 = { x: p.x + G.R2 * S30, y: p.y - G.R2 * C30 };
    segs.push({ type: 'arc', c: c2, r: G.R2, a0: Math.PI / 2 + G.incline, da: -G.incline, ccw: false });
    p = { x: c2.x, y: c2.y + G.R2 };
    segs.push({ type: 'line', p0: { ...p }, ang: 0, len: uf });
    return { segs, upperStart: p, Linc };
  };

  const extra = extraIn ?? 0;
  let segs;
  const built = segsFor(G.lowerFlat + extra, G.upperFlat + extra);
  segs = built.segs;

  // sample carrying run densely
  const ds = 0.004;
  const carry = [];
  for (const s of segs) {
    if (s.type === 'line') {
      const n = Math.max(1, Math.round(s.len / ds));
      for (let i = 0; i < n; i++) {
        const t = (i / n) * s.len;
        carry.push({ x: s.p0.x + Math.cos(s.ang) * t, y: s.p0.y + Math.sin(s.ang) * t, ang: s.ang });
      }
    } else {
      const L = arcLen(s.r, Math.abs(s.da));
      const n = Math.max(1, Math.round(L / ds));
      for (let i = 0; i < n; i++) {
        const a = s.a0 + s.da * (i / n);
        const x = s.c.x + s.r * Math.cos(a), y = s.c.y + s.r * Math.sin(a);
        const tang = s.ccw ? a + Math.PI / 2 : a - Math.PI / 2;
        carry.push({ x, y, ang: tang });
      }
    }
  }
  const lastSeg = segs[segs.length - 1];
  const carryEnd = { x: lastSeg.p0.x + lastSeg.len, y: lastSeg.p0.y, ang: 0 };
  carry.push(carryEnd);

  // full loop: carry (orient 0) -> upper semicircle -> return (offset by 2Rs, reversed, orient -PI) -> lower semicircle
  const loop = [];
  for (const c of carry) loop.push({ x: c.x, y: c.y, tang: c.ang, orient: 0 });
  const upC = { x: carryEnd.x, y: carryEnd.y - G.Rs };
  const nSemi = Math.round(Math.PI * G.Rs / ds);
  for (let i = 1; i < nSemi; i++) {
    const a = Math.PI / 2 - Math.PI * (i / nSemi);
    const tang = a - Math.PI / 2; // clockwise
    loop.push({ x: upC.x + G.Rs * Math.cos(a), y: upC.y + G.Rs * Math.sin(a), tang, orient: tang });
  }
  const off = 2 * G.Rs;
  for (let i = carry.length - 1; i >= 0; i--) {
    const c = carry[i];
    const nx = Math.sin(c.ang), ny = -Math.cos(c.ang);
    loop.push({ x: c.x + nx * off, y: c.y + ny * off, tang: c.ang - Math.PI, orient: -Math.PI });
  }
  const first = carry[0];
  const loC = { x: first.x, y: first.y - G.Rs };
  for (let i = 1; i < nSemi; i++) {
    const a = -Math.PI / 2 - Math.PI * (i / nSemi);
    const tang = a - Math.PI / 2;
    loop.push({ x: loC.x + G.Rs * Math.cos(a), y: loC.y + G.Rs * Math.sin(a), tang, orient: tang });
  }

  // cumulative arc length
  const sArr = new Float64Array(loop.length + 1);
  for (let i = 1; i <= loop.length; i++) {
    const a = loop[i - 1], b = loop[i % loop.length];
    sArr[i] = sArr[i - 1] + Math.hypot(b.x - a.x, b.y - a.y);
  }
  const total = sArr[loop.length];
  if (extraIn === null) {
    // extend the four flat runs so the loop holds a whole number of steps
    const N = Math.ceil(total / G.pitch - 1e-6);
    return buildLoop((N * G.pitch - total) / 4);
  }
  const nSteps = Math.round(total / G.pitch);

  // unwrap orientation for smooth interpolation
  for (let i = 1; i < loop.length; i++) {
    while (loop[i].orient - loop[i - 1].orient > Math.PI) loop[i].orient -= 2 * Math.PI;
    while (loop[i].orient - loop[i - 1].orient < -Math.PI) loop[i].orient += 2 * Math.PI;
  }

  function at(s) {
    s = ((s % total) + total) % total;
    // binary search
    let lo = 0, hi = loop.length;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (sArr[m] <= s) lo = m; else hi = m; }
    const a = loop[lo], b = loop[(lo + 1) % loop.length];
    const f = (s - sArr[lo]) / Math.max(1e-9, sArr[lo + 1] - sArr[lo]);
    let ob = b.orient;
    if (lo + 1 === loop.length) ob = a.orient; // wrap: lower semicircle ends at -2PI ≡ 0
    let ta = a.tang, tb = b.tang;
    while (tb - ta > Math.PI) tb -= 2 * Math.PI; while (tb - ta < -Math.PI) tb += 2 * Math.PI;
    return { x: a.x + (b.x - a.x) * f, y: a.y + (b.y - a.y) * f, orient: a.orient + (ob - a.orient) * f, tang: ta + (tb - ta) * f };
  }

  // carry-run helpers (axle path), parameterised by x
  function carryAtX(x) {
    // carry is monotonic in x
    let lo = 0, hi = carry.length - 1;
    if (x <= carry[0].x) return { ...carry[0], y: carry[0].y };
    if (x >= carry[hi].x) return { ...carry[hi] };
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (carry[m].x <= x) lo = m; else hi = m; }
    const a = carry[lo], b = carry[hi]; const f = (x - a.x) / (b.x - a.x);
    return { x, y: a.y + (b.y - a.y) * f, ang: a.ang + (b.ang - a.ang) * f };
  }

  // "nose line": envelope through step noses (tread rear edges) on the carrying run.
  // For a level step with axle at (ax, ay), its nose is at (ax - pitch, ay + hT).
  function noseYAtX(x) { return carryAtX(x + G.pitch).y + G.hT; }

  return {
    loop, total, nSteps, at, carry, carryAtX, noseYAtX,
    upperTurn: upC, lowerTurn: loC, carryStartX: carry[0].x, carryEndX: carryEnd.x,
    // landing x positions (comb lines) – where tread surfaces disappear under the comb
    combLowerX: -1.25, combUpperX: carryEnd.x - 1.25,
    upperFloorX: built.upperStart.x, Linc: built.Linc,
  };
}
