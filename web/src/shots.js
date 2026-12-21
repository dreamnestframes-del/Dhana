// The 180-second documentary as a list of shots. Every shot is a pure
// function of its local time: apply(t, S) fills the state S (camera, car
// position, mechanism states, overlays). Sound cues live next to the visuals
// they belong to, so picture and SFX can never drift apart.
import { camPath, ramp, ramp2, clamp, lerp, smooth, smoother, warp, easeOut } from './util.js';

// ---------------- scene durations (s) ----------------
// Scene 1 is the hook (20 s); scenes 2-17 are 9.25 s; scene 18 is 12 s. Total 180 s.
export const SCENE_DUR = [20, ...Array(16).fill(9.25), 12];

const G = 9.81;

// sceneDur (optional): per-scene durations from script/voice_timing.json.
// Each scene is then time-scaled uniformly (picture, labels, SFX cues and
// audio automation together), so arrows stay with their spoken words.
export function buildTimeline(Wd, D, sceneDur = null) {
  const F = (f) => f * D.FLOOR_H;
  const SY = D.SHEAVE_Y, SZ = D.SHEAVE_Z, MR = D.MR;
  const GX = D.GOV_X, GY = D.GOV_Y, GZ = D.GOV_Z, GR = D.GOV_R;

  // ---------- overlay helpers ----------
  const label = (S, t, text, anchor, tIn, tOut = 1e9, o = {}) => {
    if (t < tIn || t > tOut + 0.5) return;
    S.overlay.push({ k: 'label', text, anchor, p: clamp((t - tIn) / 0.9), a: 1 - ramp(t, tOut, tOut + 0.45), ...o });
  };
  const motion = (S, t, anchor, dir, tIn, tOut, o = {}) => {
    if (t < tIn || t > tOut + 0.4) return;
    S.overlay.push({ k: 'motion', anchor, dir, a: ramp(t, tIn, tIn + 0.4) * (1 - ramp(t, tOut, tOut + 0.4)), ...o });
  };
  const tag = (S, t, text, tIn, tOut = 1e9, y) => {
    if (t < tIn || t > tOut + 0.5) return;
    S.overlay.push({ k: 'tag', text, a: ramp(t, tIn, tIn + 0.4) * (1 - ramp(t, tOut, tOut + 0.4)), y });
  };
  const chapter = (S, text) => S.overlay.push({ k: 'chapter', text, a: 1 });
  const cam = (S, keys, t, ease) => { S.cam = camPath(keys, t, ease); };

  const defaults = () => ({
    carY: F(3),
    cam: { pos: [0, 12, 6], tgt: [0, 12, 0], fov: 40 },
    light: { keyDir: [-0.55, 0.75, 0.9], key: 2.4, fill: 0.6, hemi: 0.55, env: 0.55, shadowSize: 6, fog: [30, 90], bg: 0x15171a, exposure: 1.0 },
    walls: { back: true, left: true, right: true, front: false, opacity: 1 },
    mrWalls: { front: false, right: true, left: true, ceil: true, back: true },
    brakeOpen: 1, cut: {}, overlay: [], lobby: false,
  });
  const mrLight = (S, extra = {}) => { Object.assign(S.light, { keyDir: [-0.35, 0.45, 1.0], key: 2.2, hemi: 0.7, env: 0.7, fill: 0.5, shadowSize: 3, practical: { pos: [0, MR + 2.9, 0.6], i: 6, d: 9 }, ...extra }); };
  const shaftLight = (S, y, extra = {}) => { Object.assign(S.light, { keyDir: [-0.5, 0.65, 1.0], key: 2.3, hemi: 0.5, env: 0.55, shadowSize: 4, practical: { pos: [0.4, y + 1.2, 1.4], i: 4, d: 8 }, ...extra }); };

  // ===================================================================
  // HOOK physics (scene 1). Ropes part at TS; the car free-falls; the
  // overspeed governor trips, grips its rope, the rope lifts the safety
  // lever, the wedges bite the rails and the car decelerates to a stop.
  // Screen time is slowed with a piecewise time warp (labelled on screen).
  // ===================================================================
  const TS = 5.6, V0 = 1.6, Y0 = 18.7;
  const SEGS = [[0, 1.0], [0.4, 0.06], [2.2, 0.02], [5.0, 0.02], [6.2, 0.04], [7.0, 0.5], [9.6, 1.0]];
  const T_TRIP = 0.540, T_JAW = 0.548, T_LEV0 = 0.566, T_LEV1 = 0.586, T_E = 0.600, DEC = 0.6 * G;
  const YS = Y0 - V0 * TS;
  const fall = (tau) => {
    if (tau <= T_E) return { y: YS - (V0 * tau + 0.5 * G * tau * tau), v: V0 + G * tau };
    const vE = V0 + G * T_E, yE = YS - (V0 * T_E + 0.5 * G * T_E * T_E);
    const td = Math.min(tau - T_E, vE / DEC);
    return { y: yE - (vE * td - 0.5 * DEC * td * td), v: vE - DEC * td };
  };
  const V_TRIP = V0 + G * T_TRIP;
  const hook = (t) => {
    if (t < TS) return { y: Y0 - V0 * t, v: V0, tau: -1 };
    const tau = warp(t - TS, SEGS);
    return { ...fall(tau), tau };
  };
  const CWT0 = D.CWT_K - YS;
  const cwtAfter = (tau) => Math.max(-1.025, CWT0 + V0 * tau - 0.5 * G * tau * tau);
  function hookState(t, S) {
    const h = hook(t);
    S.carY = h.y;
    S.hookV = h.v; S.hookTau = h.tau;
    if (h.tau < 0) { S.ropeTravel = h.y; S.govTravel = h.y; S.fray = ramp(t, 3.8, 4.7); return h; }
    const tau = h.tau;
    S.ropeTravel = YS; // traction sheave no longer drives the car
    const yJ = fall(T_JAW).y;
    S.govTravel = tau < T_JAW ? h.y : yJ;
    S.cwtY = cwtAfter(tau);
    const brk = YS + D.HITCH + 1.2;
    S.ropeBreak = {
      y0: brk, stubLen: 1.2,
      upperEndY: Math.min(SY - 0.45, brk + (CWT0 - S.cwtY) + 0.05),
      whip: 0.22 * Math.exp(-tau * 2.5) * (1 - Math.exp(-tau * 30)), phase: tau * 24, spread: 1,
      droop: smooth(tau / 0.5),
    };
    S.fray = 1;
    // governor: flyweights open with speed; trip at overspeed threshold
    const vRatio = clamp((h.v - 3.0) / (V_TRIP - 3.0));
    S.flyOpen = tau < T_TRIP ? vRatio * 0.82 : 0.82 + 0.18 * ramp(tau, T_TRIP, T_TRIP + 0.004);
    S.govTrip = ramp(tau, T_TRIP, T_JAW);
    S.leverLift = ramp(tau, T_LEV0, T_LEV1);
    S.wedgeLift = ramp(tau, T_LEV1, T_E);
    // braking vibration while the wedges slide on the rail
    if (tau > T_E && h.v > 0.05) S.carShakeX = Math.sin(t * 157) * 0.0012 * clamp(h.v / 3);
    return h;
  }
  // time (hook-global) at which tau first reaches a value
  const tAtTau = (target) => { let lo = TS, hi = 20; for (let i = 0; i < 50; i++) { const m = (lo + hi) / 2; if (warp(m - TS, SEGS) < target) lo = m; else hi = m; } return hi; };
  const tStop = tAtTau(T_E + (V0 + G * T_E) / DEC);
  const tWedge = tAtTau(T_E), tTrip = tAtTau(T_TRIP), tJaw = tAtTau(T_JAW), tLev = tAtTau(T_LEV0);
  const tCwtLand = tAtTau((V0 + Math.sqrt(V0 * V0 + 2 * G * (CWT0 + 1.025))) / G);
  const yStop = fall(10).y;

  const question = (S, T) => {
    const a = ramp(T, 0.3, 0.9) * (1 - ramp(T, 5.0, 5.5));
    if (a > 0) S.overlay.push({ k: 'title', a, y: 380, lines: [{ text: 'லிஃப்ட் கயிறு அறுந்தால்', size: 70 }, { text: 'என்ன ஆகும்?', size: 82, color: '#e8c35a', dy: 104 }] });
  };
  const dramatized = (S, T) => tag(S, T, 'உருவகக் காட்சி · நிஜத்தில் இது மிக அரிது', 3.2, 9.6, 1380);
  const slowmo = (S, T, a0, a1) => tag(S, T, 'மெதுவாக்கப்பட்ட காட்சி', a0, a1, 1460);

  const scenes = [];
  // ------------------------------------------------------------------ S1
  scenes.push({ n: 1, shots: [
    { name: '1a hook establish', dur: 3.0,
      apply(t, S) {
        const T = t; hookState(T, S); shaftLight(S, S.carY - 2, { keyDir: [-0.4, 0.3, 1.0], key: 2.0, fog: [12, 45] });
        S.walls.front = false;
        cam(S, [{ t: 0, pos: [-0.95, 12.4, 4.8], tgt: [0.05, 16.4, -0.2], fov: 50 }, { t: 3, pos: [-0.7, 12.3, 4.0], tgt: [0.05, 15.0, -0.1], fov: 48 }], t, 0.5);
        question(S, T);
      },
      sfx: [[0, 'shaftAmbience', 0.6, { dur: 6 }]],
      aud: (t) => ({ room_shaft: 1, travel: 0.6, motor: 0.15, motorSpeed: 1.6 }) },
    { name: '1b ropes fray and snap', dur: 3.0, cut: true,
      apply(t, S) {
        const T = 3 + t; const h = hookState(T, S); shaftLight(S, S.carY + 4, { keyDir: [-0.3, 0.5, 1.0], key: 2.4, shadowSize: 2 });
        const yC = T < TS ? h.y : YS;
        const bp = yC + D.HITCH + 1.2;
        cam(S, [{ t: 0, pos: [0.52, bp - 0.12, 0.72], tgt: [0.0, bp - 0.02, 0], fov: 38 }, { t: 2.6, pos: [0.4, bp - 0.05, 0.5], tgt: [0.0, bp, 0], fov: 34 }, { t: 3, pos: [0.42, bp - 0.04, 0.52], tgt: [0.0, bp + 0.02, 0], fov: 36 }], t, 0.3);
        question(S, T); dramatized(S, T);
      },
      sfx: [[0.0, 'ropeCreak', 0.45, { dur: 1.2 }], [0.9, 'wirePing', 0.55], [1.45, 'wirePing', 0.5, { f: 1.2 }], [1.8, 'ropeCreak', 0.7, { dur: 0.9 }], [2.1, 'wirePing', 0.7, { f: 0.9 }], [2.35, 'wirePing', 0.6, { f: 1.4 }],
        [2.6, 'ropeSnap', 1.0], [2.63, 'ropeSnap', 0.7, { f: 1.15 }], [2.67, 'ropeSnap', 0.6, { f: 0.9 }], [2.62, 'ropeWhip', 0.8], [2.62, 'fallWhoosh', 0.9, { dur: 2.2 }]],
      aud: (t) => ({ room_shaft: 1, travel: 3 + t < TS ? 0.6 : 0, motor: 0.12, motorSpeed: 1.6 }) },
    { name: '1c falling car', dur: 1.8, cut: true,
      apply(t, S) {
        const T = 6 + t; hookState(T, S); const y = S.carY; shaftLight(S, y + 1, { keyDir: [-0.6, 0.6, 0.8], shadowSize: 4 });
        cam(S, [{ t: 0, pos: [1.25, y + 0.1, 6.2], tgt: [0.25, y + 1.6, 0.0], fov: 44 }, { t: 1.8, pos: [1.25, y - 0.05, 5.8], tgt: [0.25, y + 1.55, 0.0], fov: 44 }], t, 0.2);
        slowmo(S, T, 6.0, 15.0); dramatized(S, T);
      },
      sfx: [[0, 'slowRumble', 0.8, { dur: 9 }]],
      aud: (t) => ({ room_shaft: 0.6, fall: 0.6 }) },
    { name: '1d governor trips', dur: 2.8, cut: true,
      apply(t, S) {
        const T = 7.8 + t; hookState(T, S); mrLight(S); S.cut.gov = 1;
        cam(S, [{ t: 0, pos: [GX - 1.05, GY + 0.22, GZ + 0.42], tgt: [GX, GY - 0.03, GZ - 0.01], fov: 36 }, { t: 2.8, pos: [GX - 0.85, GY + 0.16, GZ + 0.3], tgt: [GX, GY - 0.03, GZ - 0.02], fov: 34 }], t, 0.4);
        label(S, t, 'OVERSPEED GOVERNOR', 'governor', 0.4, 2.4, { dx: -300, dy: -260 });
        slowmo(S, T, 6.0, 15.0);
      },
      sfx: [[tTrip - 7.8, 'govClick', 0.9], [tJaw - 7.8, 'jawClamp', 0.9]],
      aud: (t) => { const T = 7.8 + t; const tr = T > tJaw ? 0.15 : 1; return { room_mr: 1, gov: 0.9 * tr, govSpeed: 0.4 + 0.6 * ramp(T, 7.8, tTrip) }; } },
    { name: '1e lever pulled', dur: 1.2, cut: true,
      apply(t, S) {
        const T = 10.6 + t; hookState(T, S); const y = S.carY; shaftLight(S, y + 2.7, { shadowSize: 2 });
        cam(S, [{ t: 0, pos: [0.42, y + 3.1, 1.25], tgt: [0.96, y + 2.72, 0.2], fov: 42 }, { t: 1.2, pos: [0.46, y + 3.05, 1.15], tgt: [0.96, y + 2.74, 0.21], fov: 40 }], t, 0.3);
        motion(S, t, 'lever', 'up', 0.15, 1.2, { len: 90, off: [55, -20] });
        slowmo(S, T, 6.0, 15.0);
      },
      sfx: [[tLev - 10.6 + 0.05, 'leverClack', 0.8]],
      aud: () => ({ room_shaft: 0.6, fall: 0.4 }) },
    { name: '1f safety gear bites', dur: 3.4, cut: true,
      apply(t, S) {
        const T = 11.8 + t; hookState(T, S); const y = S.carY; shaftLight(S, y, { shadowSize: 1.5, keyDir: [-0.4, 0.5, 1.0] });
        S.cut.safety = 1;
        cam(S, [{ t: 0, pos: [1.26, y + 0.12, 1.0], tgt: [1.02, y - 0.2, -0.01], fov: 37 }, { t: 3.4, pos: [1.2, y - 0.08, 0.68], tgt: [1.03, y - 0.24, -0.01], fov: 32 }], t, 0.3);
        const tw = tWedge - 11.8;
        label(S, t, 'SAFETY GEAR', 'safetyGearBody', 0.1, Math.max(1.4, tw + 0.5), { dx: -330, dy: -330 });
        label(S, t, 'WEDGE', 'wedge', tw + 0.1, 99, { dx: -300, dy: 230, small: true });
        S.railAnchorY = y + 0.3;
        motion(S, t, 'wedge', 'up', tw - 0.35, tw + 0.9, { len: 90, off: [-90, 0] });
        motion(S, t, 'wedge', [0, 0], tw + 0.1, 3.4, { dir3: [0, 0, 1], len: 70, off: [-40, 110], text: 'GRIP' });
        slowmo(S, T, 6.0, tStop - 0.3);
      },
      sfx: [[tWedge - 11.8, 'wedgeBite', 1.0], [tWedge - 11.8 + 0.02, 'screech', 0.85, { dur: tStop - tWedge, f0: 1.0, f1: 0.55 }], [tStop - 11.8, 'heavyStop', 1.0], [tStop - 11.8 + 0.15, 'settleRattle', 0.6]],
      aud: (t) => ({ room_shaft: 0.8, fall: 0.3 * (1 - ramp(11.8 + t, tWedge, tStop)) }) },
    { name: '1g held - why?', dur: 4.8, cut: true,
      apply(t, S) {
        const T = 15.2 + t; hookState(T, S); const y = S.carY; shaftLight(S, y + 1, { shadowSize: 4, keyDir: [-0.5, 0.6, 0.9] });
        S.cut.safety = 1 - ramp(t, 2.2, 3.6);
        cam(S, [{ t: 0, pos: [1.2, y - 0.08, 0.68], tgt: [1.03, y - 0.24, -0.01], fov: 32 }, { t: 4.8, pos: [1.2, y + 1.9, 5.2], tgt: [0.3, y + 1.1, 0], fov: 46 }], t, 0.7);
        const a = ramp(t, 1.1, 1.7);
        if (a > 0) S.overlay.push({ k: 'title', a, y: 360, lines: [{ text: 'லிஃப்ட் ஏன்', size: 76 }, { text: 'விழவில்லை?', size: 90, color: '#e8c35a', dy: 108 }] });
        tag(S, t, 'கல்வி நோக்கத்திற்கான முப்பரிமாண மாதிரி', 1.6, 99, 1460);
      },
      sfx: [[tCwtLand - 15.2, 'distantThud', 0.7], [1.1, 'titleHit', 0.55]],
      aud: () => ({ room_shaft: 1 }) },
  ] });

  // ------------------------------------------------------------------ S2 Suspension ropes
  scenes.push({ n: 2, shots: [
    { name: '2a ropes on car', dur: 4.6,
      apply(t, S) {
        S.carY = F(3) + t * 0.25; const y = S.carY; shaftLight(S, y + 3, { shadowSize: 2.5 });
        cam(S, [{ t: 0, pos: [1.1, y + 2.6, 2.6], tgt: [0, y + 3.3, 0], fov: 42 }, { t: 4.6, pos: [0.44, y + 3.85, 0.98], tgt: [0, y + 4.0, 0], fov: 36 }], t);
        chapter(S, 'இயக்கம் · TRACTION SYSTEM');
        label(S, t, 'STEEL SUSPENSION ROPES', 'ropesAboveCar', 1.6, 4.3, { dx: -380, dy: -220 });
      },
      sfx: [[0, 'shaftAmbience', 0.5, { dur: 5 }]],
      aud: () => ({ room_shaft: 1, travel: 0.25, motor: 0.1, motorSpeed: 0.25 }) },
    { name: '2b rope macro', dur: 4.65,
      apply(t, S) {
        const x0 = -37;
        Object.assign(S.light, { keyDir: [-0.5, 0.8, 0.6], key: 2.6, hemi: 0.35, env: 0.8, fill: 0.9, fillDir: [0.7, 0.2, -0.6], shadowSize: 5, bg: 0x1b1d20, fog: [20, 60], target: [x0, 10, 0] });
        cam(S, [{ t: 0, pos: [x0 + 2.4, 11.2, 3.2], tgt: [x0 - 0.4, 10, 0], fov: 38 }, { t: 4.65, pos: [x0 + 2.9, 10.55, 2.0], tgt: [x0 - 0.15, 10.0, 0], fov: 36 }], t);
        chapter(S, 'இயக்கம் · TRACTION SYSTEM');
        label(S, t, 'STRAND', 'macroStrand', 0.7, 99, { dx: -260, dy: -260 });
        label(S, t, 'STEEL WIRES', 'macroWire', 1.7, 99, { dx: 40, dy: 260 });
        tag(S, t, 'பெரிதாக்கப்பட்ட மாதிரி', 0.3, 99, 1460);
      },
      sfx: [[0, 'whooshSoft', 0.35], [1.0, 'wireStretch', 0.35, { dur: 3 }]],
      aud: () => ({ room_studio: 1 }) },
  ] });

  // ------------------------------------------------------------------ S3 Traction sheave
  scenes.push({ n: 3, shots: [
    { name: '3a sheave', dur: 4.8,
      apply(t, S) {
        S.carY = F(2) + t * 1.0; mrLight(S);
        cam(S, [{ t: 0, pos: [-0.55, MR + 1.85, 2.3], tgt: [0, SY, SZ + 0.05], fov: 40 }, { t: 4.8, pos: [-0.35, MR + 1.5, 1.55], tgt: [0, SY + 0.05, SZ + 0.08], fov: 36 }], t);
        chapter(S, 'இயக்கம் · TRACTION SYSTEM');
        label(S, t, 'TRACTION SHEAVE', 'sheave', 0.9, 99, { dx: -330, dy: -300 });
      },
      sfx: [[0, 'mrAmbience', 0.5, { dur: 10 }]],
      aud: () => ({ room_mr: 1, motor: 0.7, motorSpeed: 1.0, sheave: 0.6 }) },
    { name: '3b groove cutaway', dur: 4.45,
      apply(t, S) {
        S.carY = F(2) + 4.8 + t * 1.0; mrLight(S, { keyDir: [-0.3, 0.6, 1.0], shadowSize: 1.5, practical: { pos: [0.2, SY + 0.6, SZ + 0.8], i: 3, d: 4 } });
        S.cut.sheave = ramp(t, 0.2, 1.4);
        cam(S, [{ t: 0, pos: [0.25, SY + 1.1, SZ + 1.15], tgt: [0.0, SY + 0.2, SZ], fov: 36 }, { t: 4.45, pos: [0.18, SY + 0.85, SZ + 0.85], tgt: [0.0, SY + 0.25, SZ], fov: 34 }], t);
        chapter(S, 'இயக்கம் · TRACTION SYSTEM');
        label(S, t, 'ROPE GROOVES', 'sheaveGroove', 1.4, 99, { dx: -300, dy: -280 });
        motion(S, t, 'sheaveGroove', [0, -1], 2.2, 99, { dir3: [0, 0, 1], len: 110, off: [120, 60], text: 'உராய்வு', ta: true });
        tag(S, t, 'வெட்டுக் காட்சி (Cutaway)', 0.6, 99, 1460);
      },
      sfx: [[0.2, 'cutawayWhoosh', 0.35]],
      aud: () => ({ room_mr: 1, motor: 0.7, motorSpeed: 1.0, sheave: 0.8 }) },
  ] });

  // ------------------------------------------------------------------ S4 Electric motor
  scenes.push({ n: 4, shots: [
    { name: '4a motor', dur: 3.4,
      apply(t, S) {
        S.carY = F(2) + 9.25 + t; mrLight(S, { keyDir: [0.3, 0.5, 1.0] });
        cam(S, [{ t: 0, pos: [1.85, SY + 0.8, 1.55], tgt: [0.55, SY, SZ], fov: 40 }, { t: 3.4, pos: [1.55, SY + 0.62, 1.15], tgt: [0.56, SY, SZ], fov: 38 }], t);
        chapter(S, 'இயக்கம் · TRACTION SYSTEM');
        label(S, t, 'ELECTRIC MOTOR', 'motor', 0.5, 99, { dx: -360, dy: -320 });
      },
      sfx: [],
      aud: () => ({ room_mr: 1, motor: 0.9, motorSpeed: 1.0, sheave: 0.4 }) },
    { name: '4b motor cutaway', dur: 5.85,
      apply(t, S) {
        S.carY = F(2) + 12.65 + t; mrLight(S, { keyDir: [0.2, 0.7, 1.0], shadowSize: 1.5 });
        S.cut.motor = ramp(t, 0.1, 1.5);
        S.coilGlow = ramp(t, 1.8, 2.6); S.coilPhase = t * 3.1;
        cam(S, [{ t: 0, pos: [1.75, SY + 1.0, 1.25], tgt: [0.55, SY + 0.05, SZ + 0.05], fov: 38 }, { t: 5.85, pos: [1.45, SY + 0.82, 0.95], tgt: [0.56, SY + 0.04, SZ + 0.04], fov: 36 }], t);
        chapter(S, 'இயக்கம் · TRACTION SYSTEM');
        label(S, t, 'STATOR', 'stator', 1.7, 99, { dx: -300, dy: -260, small: true });
        label(S, t, 'ROTOR', 'rotor', 3.0, 99, { dx: -320, dy: 220, small: true });
        tag(S, t, 'வெட்டுக் காட்சி (Cutaway)', 0.4, 99, 1460);
      },
      sfx: [[0.1, 'cutawayWhoosh', 0.35]],
      aud: () => ({ room_mr: 1, motor: 1.0, motorSpeed: 1.0, sheave: 0.3 }) },
  ] });

  // ------------------------------------------------------------------ S5 Counterweight
  scenes.push({ n: 5, shots: [
    { name: '5a counterweight', dur: 4.4,
      apply(t, S) {
        S.carY = F(5); shaftLight(S, 8, { shadowSize: 3, keyDir: [-0.4, 0.6, 1.0] });
        cam(S, [{ t: 0, pos: [1.0, 8.95, 2.6], tgt: [0, 8.0, -1.1], fov: 42 }, { t: 4.4, pos: [0.72, 8.45, 1.6], tgt: [0, 7.9, -1.1], fov: 38 }], t);
        chapter(S, 'இயக்கம் · TRACTION SYSTEM');
        label(S, t, 'COUNTERWEIGHT', 'cwt', 0.7, 99, { dx: -150, dy: -330 });
      },
      sfx: [[0, 'shaftAmbience', 0.5, { dur: 10 }]],
      aud: () => ({ room_shaft: 1 }) },
    { name: '5b car up / cwt down', dur: 4.85,
      apply(t, S) {
        const u = smoother(clamp((t - 0.5) / 4.0));
        S.carY = F(3) + u * 3.5; shaftLight(S, 13, { keyDir: [1.0, 0.6, 0.3], shadowSize: 6 });
        S.walls.right = false;
        cam(S, [{ t: 0, pos: [10.5, 13.4, 0.6], tgt: [0, 13.2, -0.3], fov: 40 }, { t: 4.85, pos: [10.0, 13.3, 1.2], tgt: [0, 13.2, -0.3], fov: 40 }], t);
        chapter(S, 'இயக்கம் · TRACTION SYSTEM');
        const mv = clamp((t - 0.5) / 4.0) > 0 && t < 4.6;
        if (mv) { motion(S, t, [0.9, S.carY + 1.2, 0.0], 'up', 0.6, 4.4, { len: 150, off: [90, 0], text: 'CAR' }); motion(S, t, [0.5, (D.CWT_K - S.carY) + 1.5, D.CWT_Z], 'down', 0.6, 4.4, { len: 150, off: [-120, 0], text: 'COUNTERWEIGHT' }); }
      },
      sfx: [[0.4, 'motorStart', 0.4]],
      aud: (t) => { const v = 3.5 * 1.875 / 4.0 * (1 - Math.abs(2 * clamp((t - 0.5) / 4) - 1)); return { room_shaft: 1, travel: 0.6 * v / 1.6, motor: 0.15 * v, motorSpeed: v }; } },
  ] });

  // ------------------------------------------------------------------ S6 Complete traction system
  scenes.push({ n: 6, shots: [
    { name: '6 complete traction', dur: 9.25,
      apply(t, S) {
        S.carY = 9.0 + t * 0.6; const yc = S.carY;
        cam(S, [{ t: 0, pos: [-2.7, MR + 1.3, 4.3], tgt: [0.2, SY - 0.25, -0.4], fov: 42 }, { t: 3.0, pos: [-2.7, 22, 5.2], tgt: [0, 19.5, -0.5], fov: 42 }, { t: 6.0, pos: [-2.5, 14.6, 6.4], tgt: [0, 13.6, -0.5], fov: 42 }, { t: 9.25, pos: [-3.2, 15.0, 7.8], tgt: [0, 13.9, -0.4], fov: 42 }], t, 0.5);
        const ty = S.cam.tgt[1];
        Object.assign(S.light, { keyDir: [-0.6, 0.6, 0.9], key: 2.3, hemi: 0.6, env: 0.6, shadowSize: 6, target: S.cam.tgt, practical: { pos: [-1, ty + 1, 2], i: 5, d: 10 } });
        chapter(S, 'இயக்கம் · TRACTION SYSTEM');
        label(S, t, 'ELECTRIC MOTOR', 'motor', 0.3, 2.4, { dx: 60, dy: -260, small: true });
        label(S, t, 'TRACTION SHEAVE', 'sheave', 0.9, 2.6, { dx: -360, dy: -200, small: true });
        label(S, t, 'SUSPENSION ROPES', [0.15, ty + 0.4, 0], 2.6, 5.2, { dx: 120, dy: -120, small: true });
        label(S, t, 'ELEVATOR CAR', 'car', 5.0, 99, { dx: 90, dy: 200, small: true });
        label(S, t, 'COUNTERWEIGHT', [0.42, (D.CWT_K - yc) + 1.8, D.CWT_Z + 0.1], 5.6, 99, { dx: 120, dy: -260, small: true });
        S.railAnchorY = ty - 2.4;
        label(S, t, 'GUIDE RAILS', 'railL', 6.4, 99, { dx: -60, dy: 300, small: true });
      },
      sfx: [[0, 'mrAmbience', 0.4, { dur: 3 }], [2.5, 'shaftAmbience', 0.5, { dur: 7 }]],
      aud: (t) => ({ room_mr: 1 - ramp(t, 1.5, 3.5), room_shaft: ramp(t, 1.5, 3.5), motor: 0.6 * (1 - ramp(t, 1.5, 3.5)) + 0.08, motorSpeed: 0.6, sheave: 0.5 * (1 - ramp(t, 1.5, 3.5)), travel: 0.35 }) },
  ] });

  // ------------------------------------------------------------------ S7 Machine brake
  const brakeTravel = (t) => { const tc = 4.45; if (t < tc) return 10 + t; const td = Math.min(t - tc, 0.5); return 10 + tc + td - td * td; };
  scenes.push({ n: 7, shots: [
    { name: '7 machine brake', dur: 9.25,
      apply(t, S) {
        S.carY = brakeTravel(t); S.ropeTravel = S.carY; mrLight(S, { keyDir: [-0.6, 0.6, 0.9], shadowSize: 1.6 });
        S.brakeOpen = 1 - ramp(t, 4.45, 4.53);
        cam(S, [{ t: 0, pos: [-1.35, SY + 0.5, 1.7], tgt: [-0.4, SY - 0.03, SZ], fov: 40 }, { t: 9.25, pos: [-1.1, SY + 0.35, 1.3], tgt: [-0.4, SY - 0.03, SZ + 0.02], fov: 36 }], t);
        chapter(S, 'பாதுகாப்பு அமைப்புகள்');
        label(S, t, 'MACHINE BRAKE', 'brakeShoe', 0.5, 99, { dx: -380, dy: 330 });
        label(S, t, 'SPRING', 'brakeSpring', 1.1, 99, { dx: 70, dy: -220, small: true });
        label(S, t, 'ELECTROMAGNET', 'brakeMagnet', 2.7, 99, { dx: -380, dy: -260, small: true });
        S.overlay.push({ k: 'power', text: t < 4.45 ? 'POWER ON' : 'POWER OFF', on: t < 4.45, a: ramp(t, 0.3, 0.7) });
        motion(S, t, [-0.4, SY, SZ + 0.36], [0, 0], 4.45, 7.5, { dir3: [0, 0, -1], len: 80, off: [0, 0] });
        motion(S, t, [-0.4, SY, SZ - 0.36], [0, 0], 4.45, 7.5, { dir3: [0, 0, 1], len: 80, off: [0, 0] });
        tag(S, t, 'இடைவெளி காட்சிக்காக மிகைப்படுத்தப்பட்டது', 4.9, 99, 1460);
      },
      sfx: [[0, 'mrAmbience', 0.5, { dur: 10 }], [0, 'solenoidHum', 0.35, { dur: 4.45 }], [4.45, 'brakeClack', 1.0], [4.47, 'solenoidOff', 0.6], [4.45, 'motorStop', 0.6]],
      aud: (t) => ({ room_mr: 1, motor: t < 4.45 ? 0.8 : 0, motorSpeed: 1.0, sheave: t < 4.45 ? 0.5 : 0.5 * (1 - ramp(t, 4.45, 4.95)) }) },
  ] });

  // ------------------------------------------------------------------ S8 Overspeed governor
  scenes.push({ n: 8, shots: [
    { name: '8 governor', dur: 9.25,
      apply(t, S) {
        S.carY = 20 - t * 1.5; mrLight(S, { keyDir: [-0.5, 0.6, 1.0], shadowSize: 2 });
        cam(S, [{ t: 0, pos: [-0.6, MR + 1.8, 2.5], tgt: [GX, GY - 0.3, GZ], fov: 42 }, { t: 9.25, pos: [0.0, GY + 0.35, 1.5], tgt: [GX, GY - 0.05, GZ], fov: 38 }], t);
        chapter(S, 'பாதுகாப்பு அமைப்புகள்');
        label(S, t, 'OVERSPEED GOVERNOR', 'governor', 3.6, 99, { dx: -340, dy: -320 });
        const a = ramp(t, 0.3, 0.8) * (1 - ramp(t, 3.4, 3.9));
        if (a > 0) S.overlay.push({ k: 'list', a, x: 70, y: 1180, w: 900, lh: 70, title: 'இரண்டு வெவ்வேறு நிலைமைகள்', items: [{ text: 'Machine Brake  →  மின்சாரம் போனால்' }, { text: 'Overspeed Governor  →  அளவுக்கு மீறிய வேகம்' }] });
      },
      sfx: [[0, 'mrAmbience', 0.5, { dur: 10 }]],
      aud: () => ({ room_mr: 1, gov: 0.4, govSpeed: 0.25, motor: 0.4, motorSpeed: 1.5, sheave: 0.25 }) },
  ] });

  // ------------------------------------------------------------------ S9 Flyweights
  const omega = (t) => 1.2 + 4.8 * ramp2(t, 1.6, 6.3);
  const govAngle9 = (t) => { let a = 0; const dt = 1 / 240; const tt = Math.min(t, 6.5); for (let x = 0; x < tt; x += dt) a += omega(x) * dt; if (t > 6.5) { const td = Math.min(t - 6.5, 0.25); a += omega(6.5) * (td - td * td / 0.5); } return -a; };
  scenes.push({ n: 9, shots: [
    { name: '9 flyweights', dur: 9.25,
      apply(t, S) {
        S.carY = 12; mrLight(S, { keyDir: [-0.7, 0.5, 0.8], shadowSize: 1 });
        S.cut.gov = ramp(t, 0.2, 1.5);
        S.govAngle = govAngle9(t);
        S.flyOpen = t < 6.45 ? 0.82 * clamp((omega(t) - 1.2) / 4.8) : 1;
        S.govTrip = ramp(t, 6.45, 6.7);
        cam(S, [{ t: 0, pos: [GX - 0.95, GY + 0.16, GZ + 0.34], tgt: [GX, GY - 0.02, GZ], fov: 36 }, { t: 9.25, pos: [GX - 0.78, GY + 0.1, GZ + 0.22], tgt: [GX, GY - 0.03, GZ - 0.01], fov: 34 }], t);
        chapter(S, 'பாதுகாப்பு அமைப்புகள்');
        label(S, t, 'CENTRIFUGAL FLYWEIGHTS', 'flyweightHub', 1.6, 99, { dx: -380, dy: -360 });
        motion(S, t, [GX - 0.06, GY, GZ], [0, 0], 3.0, 6.3, { dir3: [0, 0, -1], len: 70, off: [-120, 0] });
        motion(S, t, [GX - 0.06, GY, GZ], [0, 0], 3.0, 6.3, { dir3: [0, 0, 1], len: 70, off: [120, 0] });
        label(S, t, 'ROPE GRIP JAW', 'govJaw', 6.6, 99, { dx: 60, dy: 240, small: true });
        tag(S, t, 'உருவகக் காட்சி · அதிக வேகம்', 1.0, 99, 1460);
      },
      sfx: [[0, 'mrAmbience', 0.4, { dur: 10 }], [6.45, 'govClick', 1.0], [6.55, 'jawClamp', 1.0]],
      aud: (t) => ({ room_mr: 1, gov: t < 6.5 ? 0.9 : 0.9 * (1 - ramp(t, 6.5, 6.8)), govSpeed: clamp((omega(t) - 1.2) / 4.8) }) },
  ] });

  // ------------------------------------------------------------------ S10 Governor rope
  const car10 = (t) => 15.0 - 0.5 * t;
  scenes.push({ n: 10, shots: [
    { name: '10 governor rope', dur: 9.25,
      apply(t, S) {
        S.carY = car10(t); const y = S.carY;
        S.govTravel = t < 4.6 ? y : car10(4.6);
        S.govTrip = ramp(t, 4.45, 4.6); S.flyOpen = 0.82 + 0.18 * S.govTrip;
        S.leverLift = ramp(t, 5.0, 6.6);
        const yc = y + 2.72;
        cam(S, [
          { t: 0, pos: [GX - 0.9, GY + 0.05, GZ + 0.7], tgt: [GX, GY - 0.25, GZ - GR], fov: 40 },
          { t: 1.2, pos: [GX - 0.2, GY - 0.6, 2.9], tgt: [GX, GY - 1.4, GZ - GR], fov: 40 },
          { t: 2.6, pos: [0.6, (GY + yc) / 2, 2.9], tgt: [GX, (GY + yc) / 2 - 1.5, GZ - GR], fov: 42 },
          { t: 3.8, pos: [0.5, yc + 0.35, 1.15], tgt: [0.99, yc - 0.02, 0.27], fov: 40 },
          { t: 9.25, pos: [0.56, yc + 0.28, 0.95], tgt: [0.99, yc + 0.0, 0.27], fov: 38 },
        ], t, 0.35);
        const ty = S.cam.tgt[1];
        Object.assign(S.light, { keyDir: [-0.5, 0.6, 1.0], key: 2.3, hemi: 0.6, env: 0.6, shadowSize: 2.5, target: S.cam.tgt, practical: { pos: [0.4, ty + 0.8, 1.4], i: 4, d: 8 } });
        if (t < 1.3) Object.assign(S.light, { practical: { pos: [0, MR + 2.9, 0.6], i: 6, d: 9 } });
        chapter(S, 'பாதுகாப்பு அமைப்புகள்');
        S.govRopeAnchorY = Math.min(GY - 0.4, Math.max(y + 3.2, ty + 0.25));
        label(S, t, 'GOVERNOR ROPE', 'govRope', 1.3, 4.6, { dx: -360, dy: -240 });
        label(S, t, 'SAFETY LEVER', 'lever', 4.9, 99, { dx: -330, dy: 230, small: true });
        motion(S, t, 'carSide', 'down', 4.4, 8.6, { len: 120, off: [-200, 120], text: 'CAR' });
        motion(S, t, 'lever', 'up', 5.0, 7.4, { len: 90, off: [60, -30] });
        tag(S, t, 'மெதுவாக்கப்பட்ட காட்சி', 3.8, 99, 1460);
      },
      sfx: [[4.45, 'jawClamp', 0.8], [5.05, 'leverClack', 0.7], [1.0, 'whooshSoft', 0.3]],
      aud: (t) => ({ room_mr: 1 - ramp(t, 0.8, 1.6), room_shaft: ramp(t, 0.8, 1.6), fall: 0.25 * ramp(t, 2.5, 3.5), gov: 0.6 * (1 - ramp(t, 0.8, 1.8)), govSpeed: 0.8 }) },
  ] });

  // ------------------------------------------------------------------ S11 Safety gear
  const car11 = (t) => { const v = 0.45, tc = 3.4, td = 3.0; if (t < tc) return 12 - v * t; const u = Math.min(t - tc, td); return 12 - v * tc - (v * u - v * u * u / (2 * td)); };
  scenes.push({ n: 11, shots: [
    { name: '11 safety gear', dur: 9.25,
      apply(t, S) {
        S.carY = car11(t); const y = S.carY; S.govTravel = 0; S.govTrip = 1; S.flyOpen = 1;
        S.leverLift = 1; S.wedgeLift = ramp(t, 2.6, 3.4);
        S.cut.safety = ramp(t, 0.5, 1.7);
        if (t > 3.4 && t < 6.4) S.carShakeX = Math.sin(t * 157) * 0.0008;
        shaftLight(S, y, { shadowSize: 1.2, keyDir: [-0.4, 0.5, 1.0] });
        cam(S, [{ t: 0, pos: [1.24, y + 0.1, 0.95], tgt: [1.02, y - 0.22, -0.01], fov: 36 }, { t: 9.25, pos: [1.17, y - 0.16, 0.52], tgt: [1.03, y - 0.25, -0.01], fov: 30 }], t);
        chapter(S, 'பாதுகாப்பு அமைப்புகள்');
        label(S, t, 'SAFETY GEAR', 'safetyGearBody', 0.7, 99, { dx: -330, dy: -330 });
        label(S, t, 'WEDGE', 'wedge', 2.9, 99, { dx: -300, dy: 230, small: true });
        label(S, t, 'GUIDE RAIL', 'railR', 4.4, 99, { dx: 60, dy: -260, small: true });
        S.railAnchorY = y + 0.3;
        motion(S, t, 'wedge', 'up', 2.5, 3.9, { len: 90, off: [-90, 0] });
        motion(S, t, 'wedge', [0, 0], 3.3, 6.6, { dir3: [0, 0, 1], len: 70, off: [-40, 110], text: 'GRIP' });
        tag(S, t, 'வெட்டுக் காட்சி · மெதுவாக்கப்பட்டது', 0.8, 99, 1460);
      },
      sfx: [[0, 'shaftAmbience', 0.4, { dur: 10 }], [0.5, 'cutawayWhoosh', 0.3], [3.35, 'wedgeBite', 0.9], [3.4, 'screech', 0.7, { dur: 3.0, f0: 0.9, f1: 0.5 }], [6.4, 'heavyStop', 0.8]],
      aud: (t) => ({ room_shaft: 1, fall: t < 3.4 ? 0.2 : 0 }) },
  ] });

  // ------------------------------------------------------------------ S12 Guide rails
  scenes.push({ n: 12, shots: [
    { name: '12 guide rails', dur: 9.25,
      apply(t, S) {
        S.carY = F(1) + t * 0.9; shaftLight(S, 10, { shadowSize: 3, keyDir: [-0.5, 0.4, 1.0], practical: { pos: [0.4, 10, 1.4], i: 5, d: 8 } });
        cam(S, [{ t: 0, pos: [0.76, 9.0, 0.92], tgt: [1.04, 11.6, 0.0], fov: 46 }, { t: 9.25, pos: [0.7, 9.35, 0.74], tgt: [1.04, 11.0, 0.0], fov: 46 }], t);
        chapter(S, 'பாதுகாப்பு அமைப்புகள்');
        S.railAnchorY = 11.2;
        label(S, t, 'GUIDE RAILS', 'railR', 0.5, 99, { dx: -380, dy: -120 });
        label(S, t, 'GUIDE SHOE', 'guideShoe', 1.9, 4.4, { dx: -360, dy: 160, small: true });
        label(S, t, 'SAFETY GEAR', 'safetyGear', 6.2, 99, { dx: -360, dy: 200, small: true });
      },
      sfx: [[0, 'shaftAmbience', 0.5, { dur: 10 }], [1.7, 'rollerPass', 0.6], [6.6, 'rollerPass', 0.5]],
      aud: () => ({ room_shaft: 1, travel: 0.6, motor: 0.08, motorSpeed: 0.9 }) },
  ] });

  // ------------------------------------------------------------------ S13 Buffer
  const contact = -0.23;
  const car13 = (t) => { const v = 0.35, t0 = (1.2 - contact) / v; if (t < t0) return 1.2 - v * t; const T = 2 * 0.3 / v; const u = Math.min(t - t0, T); return contact - (v * u - v * u * u / (2 * T)); };
  scenes.push({ n: 13, shots: [
    { name: '13 buffer', dur: 9.25,
      apply(t, S) {
        S.carY = car13(t); S.bufferComp = clamp((contact - S.carY) / 0.3);
        S.cut.buffer = ramp(t, 1.2, 2.4);
        Object.assign(S.light, { keyDir: [-0.5, 0.7, 1.0], key: 2.1, hemi: 0.55, env: 0.6, shadowSize: 2, target: [0.2, -0.9, 0], practical: { pos: [-0.6, -0.2, 1.2], i: 4, d: 6 } });
        cam(S, [{ t: 0, pos: [-0.75, -0.7, 2.3], tgt: [0.3, -0.85, 0], fov: 44 }, { t: 9.25, pos: [-0.35, -0.85, 1.55], tgt: [0.38, -0.95, 0], fov: 40 }], t);
        chapter(S, 'பாதுகாப்பு அமைப்புகள்');
        label(S, t, 'ELEVATOR BUFFER', 'buffer', 0.7, 99, { dx: -360, dy: -340 });
        const t0 = (1.2 - contact) / 0.35;
        motion(S, t, [0.45, D.PIT + 1.0, 0.1], 'down', t0, t0 + 1.7, { len: 100, off: [120, -40] });
        tag(S, t, 'உருவகக் காட்சி · கீழ் எல்லையைத் தாண்டுதல்', 0.5, 99, 1460);
      },
      sfx: [[0, 'pitAmbience', 0.5, { dur: 10 }], [1.2, 'cutawayWhoosh', 0.3], [(1.2 - contact) / 0.35, 'bufferHit', 0.9], [(1.2 - contact) / 0.35 + 0.05, 'oilHiss', 0.7, { dur: 1.7 }]],
      aud: (t) => ({ room_shaft: 0.7, travel: t < (1.2 - contact) / 0.35 ? 0.25 : 0 }) },
  ] });

  // ------------------------------------------------------------------ S14 Complete safety system
  scenes.push({ n: 14, shots: [
    { name: '14 complete safety', dur: 9.25,
      apply(t, S) {
        S.carY = F(1);
        S.walls.opacity = 0.2;
        cam(S, [{ t: 0, pos: [-3.7, MR + 1.0, 6.4], tgt: [0.1, MR + 0.3, -0.3], fov: 42 }, { t: 2.6, pos: [-3.7, MR - 0.6, 6.4], tgt: [0.2, MR - 1.4, -0.2], fov: 42 }, { t: 4.8, pos: [-3.6, 11, 6.6], tgt: [0.2, 9.5, -0.1], fov: 42 }, { t: 6.8, pos: [-3.5, 4.6, 6.6], tgt: [0.3, 3.6, 0], fov: 42 }, { t: 9.25, pos: [-3.3, 1.0, 6.4], tgt: [0.3, 0.2, 0], fov: 42 }], t, 0.25);
        Object.assign(S.light, { keyDir: [-0.6, 0.5, 0.9], key: 2.3, hemi: 0.65, env: 0.6, shadowSize: 6, target: S.cam.tgt, practical: { pos: [-1, S.cam.tgt[1] + 1, 2], i: 5, d: 10 } });
        chapter(S, 'பாதுகாப்பு அமைப்புகள்');
        const ty = S.cam.tgt[1];
        label(S, t, 'MULTIPLE ROPES', [0.0, SY - 0.4, 0.0], 0.3, 2.2, { dx: 120, dy: 160, small: true });
        label(S, t, 'MACHINE BRAKE', 'brake', 0.9, 2.6, { dx: -330, dy: -230, small: true });
        label(S, t, 'OVERSPEED GOVERNOR', 'governor', 1.6, 3.2, { dx: 40, dy: -260, small: true });
        S.govRopeAnchorY = ty + 0.4;
        label(S, t, 'GOVERNOR ROPE', 'govRope', 3.2, 5.0, { dx: 60, dy: -160, small: true });
        label(S, t, 'SAFETY GEAR', 'safetyGear', 5.2, 7.8, { dx: 80, dy: 160, small: true });
        S.railAnchorY = 5.5;
        label(S, t, 'GUIDE RAILS', 'railL', 5.9, 8.2, { dx: -330, dy: -220, small: true });
        label(S, t, 'BUFFER', 'buffer', 7.0, 99, { dx: 90, dy: -220, small: true });
        tag(S, t, 'ஒளிபுகும் சுவர் · முழுப் பார்வை', 0.4, 99, 1460);
      },
      sfx: [[0, 'mrAmbience', 0.35, { dur: 3 }], [2.0, 'shaftAmbience', 0.5, { dur: 7.5 }]],
      aud: (t) => ({ room_mr: 1 - ramp(t, 1.8, 3.4), room_shaft: ramp(t, 1.8, 3.4) }) },
  ] });

  // ------------------------------------------------------------------ S15 Traction vs hydraulic
  scenes.push({ n: 15, shots: [
    { name: '15 traction vs hydraulic', dur: 9.25,
      apply(t, S) {
        S.cmpT = t; S.carY = F(3);
        cam(S, [{ t: 0, pos: [40, 7.6, 31], tgt: [40, 6.3, 0], fov: 38 }, { t: 1.8, pos: [40, 7.4, 29], tgt: [40, 6.2, 0], fov: 38 }, { t: 4.0, pos: [36.6, 9.5, 15], tgt: [36.6, 8.0, 0], fov: 38 }, { t: 5.0, pos: [36.8, 9.0, 14.5], tgt: [36.8, 7.6, 0], fov: 38 }, { t: 7.4, pos: [44.2, 2.2, 15.5], tgt: [44.2, 1.4, 0], fov: 40 }, { t: 9.25, pos: [40.4, 6.6, 29], tgt: [40.4, 5.6, 0], fov: 38 }], t, 0.3);
        Object.assign(S.light, { keyDir: [-0.5, 0.75, 0.8], key: 2.5, hemi: 0.6, env: 0.7, fill: 0.8, shadowSize: 12, target: [40, 5, 0], bg: 0x1b1d20, fog: [40, 120] });
        chapter(S, 'ஒப்பீடு');
        label(S, t, 'TRACTION', 'cmpTractionTitle', 0.2, 2.3, { dx: -120, dy: -120 });
        label(S, t, 'HYDRAULIC', 'cmpHydraulicTitle', 0.4, 2.3, { dx: -60, dy: -120 });
        label(S, t, 'MOTOR', 'cmpMotor', 2.2, 5.0, { dx: 80, dy: -220, small: true });
        label(S, t, 'ROPES', 'cmpRopes', 2.7, 5.0, { dx: 100, dy: -40, small: true });
        label(S, t, 'COUNTERWEIGHT', 'cmpCwt', 3.2, 5.0, { dx: -330, dy: 160, small: true });
        label(S, t, 'HYDRAULIC PUMP', 'cmpPump', 5.4, 8.0, { dx: -380, dy: -260, small: true });
        label(S, t, 'CYLINDER', 'cmpCylinder', 6.0, 8.0, { dx: 90, dy: 160, small: true });
        label(S, t, 'PISTON', 'cmpPiston', 6.6, 8.0, { dx: -330, dy: -120, small: true });
        label(S, t, 'TRACTION', 'cmpTractionTitle', 8.3, 99, { dx: -120, dy: -120 });
        label(S, t, 'HYDRAULIC', 'cmpHydraulicTitle', 8.4, 99, { dx: -60, dy: -120 });
      },
      sfx: [[0, 'studioAmbience', 0.4, { dur: 10 }]],
      aud: (t) => ({ room_studio: 1, motor: t < 7 ? 0.35 * (1 - ramp(t, 5, 6)) : 0, motorSpeed: 0.8, pump: t < 7 ? 0.6 * ramp(t, 4.6, 5.6) : 0.6 * (1 - ramp(t, 7, 7.4)) }) },
  ] });

  // ------------------------------------------------------------------ S16 Why elevators are safe
  scenes.push({ n: 16, shots: [
    { name: '16a many ropes', dur: 4.6,
      apply(t, S) {
        S.carY = F(2) + t * 0.6; const y = S.carY; shaftLight(S, y + 3, { shadowSize: 2.5 });
        const a = 0.4 + t * 0.09;
        cam(S, [{ t: 0, pos: [Math.sin(a) * 1.4, y + 3.4, Math.cos(a) * 1.4], tgt: [0, y + 3.55, 0], fov: 40 }, { t: 4.6, pos: [Math.sin(a) * 1.15, y + 3.6, Math.cos(a) * 1.15], tgt: [0, y + 3.7, 0], fov: 38 }], t);
        chapter(S, 'ஏன் பாதுகாப்பானது?');
        const la = ramp(t, 0.3, 0.8);
        S.overlay.push({ k: 'list', a: la, x: 70, y: 300, w: 760, lh: 74, items: [{ text: 'ஒரே ஒரு கயிறு', cross: true, show: ramp(t, 0.4, 0.9) }, { text: 'பல Suspension Ropes', done: ramp(t, 1.6, 2.4), show: ramp(t, 1.4, 1.9) }] });
      },
      sfx: [[0, 'shaftAmbience', 0.5, { dur: 10 }], [0.5, 'uiTick', 0.4], [1.7, 'uiTick', 0.45]],
      aud: () => ({ room_shaft: 1, travel: 0.4, motor: 0.08, motorSpeed: 0.6 }) },
    { name: '16b layered protection', dur: 4.65,
      apply(t, S) {
        S.carY = F(2) + 2.76 + t * 0.6; const y = S.carY;
        cam(S, [{ t: 0, pos: [-3.0, y + 3.0, 6.6], tgt: [0, y + 1.6, -0.3], fov: 42 }, { t: 4.65, pos: [-3.4, y + 3.4, 7.6], tgt: [0, y + 1.9, -0.3], fov: 42 }], t);
        Object.assign(S.light, { keyDir: [-0.6, 0.6, 0.9], key: 2.3, hemi: 0.6, env: 0.6, shadowSize: 6, target: S.cam.tgt });
        chapter(S, 'ஏன் பாதுகாப்பானது?');
        S.overlay.push({ k: 'list', a: ramp(t, 0.1, 0.5), x: 70, y: 330, w: 760, lh: 70, title: 'அடுக்கடுக்கான பாதுகாப்பு', items: [
          { num: 1, text: 'பல Suspension Ropes', show: ramp(t, 0.3, 0.7) }, { num: 2, text: 'Machine Brake', show: ramp(t, 0.8, 1.2) },
          { num: 3, text: 'Governor + Safety Gear', show: ramp(t, 1.3, 1.7) }, { num: 4, text: 'Buffer', show: ramp(t, 1.8, 2.2) }] });
        tag(S, t, 'பழுதே ஆகாத இயந்திரம் இல்லை · பராமரிப்பு அவசியம்', 2.6, 99, 1460);
      },
      sfx: [[0.3, 'uiTick', 0.35], [0.8, 'uiTick', 0.35], [1.3, 'uiTick', 0.35], [1.8, 'uiTick', 0.35]],
      aud: () => ({ room_shaft: 1, travel: 0.35, motor: 0.08, motorSpeed: 0.6 }) },
  ] });

  // ------------------------------------------------------------------ S17 Maintenance
  const checklist = (S, t0, t) => {
    const done = [1.9, 3.3, 5.0, 7.0, 8.6].map((x) => ramp(t0 + t, x, x + 0.5));
    S.overlay.push({ k: 'list', a: ramp(t0 + t, 0.2, 0.7), x: 70, y: 330, w: 640, lh: 66, title: 'பராமரிப்புச் சோதனை', items: ['Suspension Ropes', 'Machine Brake', 'Overspeed Governor', 'Safety Gear', 'Door Locks'].map((s, i) => ({ text: s, en: true, done: done[i] })) });
    tag(S, t0 + t, 'பராமரிப்பு நேரம் · லிஃப்ட் சேவையில் இல்லை', 0.5, 99, 1460);
    chapter(S, 'பராமரிப்பு');
  };
  scenes.push({ n: 17, shots: [
    { name: '17a ropes + brake', dur: 3.6,
      apply(t, S) {
        S.carY = 1.2; mrLight(S, { keyDir: [-0.5, 0.6, 1.0], shadowSize: 2.5 });
        const toBrake = ramp(t, 2.3, 2.8);
        S.tech = { pos: [-1.05, MR, 0.42], ry: lerp(1.75, 2.2, toBrake), armR: -1.2, armRz: 0.25 };
        const hand = [-0.78, MR + 1.15, 0.35];
        S.beam = { from: hand, to: [lerp(0.0, -0.4, toBrake), lerp(MR + 0.45, SY, toBrake), lerp(0.0, SZ + 0.3, toBrake)] };
        S.gauge = t < 2.2 ? { pos: [0.03, MR + 0.55, 0.0], ry: 0 } : null;
        cam(S, [{ t: 0, pos: [-2.7, MR + 2.1, 3.5], tgt: [-0.25, MR + 0.8, -0.1], fov: 42 }, { t: 3.6, pos: [-2.5, MR + 2.0, 3.2], tgt: [-0.3, MR + 0.85, -0.12], fov: 40 }], t);
        checklist(S, 0, t);
      },
      sfx: [[0, 'mrAmbience', 0.5, { dur: 6 }], [0.2, 'flashClick', 0.6], [0.6, 'footstep', 0.4], [1.1, 'gaugeClick', 0.6], [1.9, 'uiTick', 0.4], [3.3, 'uiTick', 0.4]],
      aud: () => ({ room_mr: 1 }) },
    { name: '17b governor', dur: 2.4,
      apply(t, S) {
        S.carY = 1.2; mrLight(S, { keyDir: [-0.5, 0.6, 1.0], shadowSize: 2.5 });
        S.tech = { pos: [1.65, MR, 0.85], ry: -Math.PI / 2 - 0.45, armR: -1.25, armRz: 0.2 };
        S.beam = { from: [1.42, MR + 1.15, 0.72], to: [GX, GY, GZ] };
        cam(S, [{ t: 0, pos: [-1.5, MR + 2.0, 3.6], tgt: [0.7, MR + 0.75, 0.6], fov: 42 }, { t: 2.4, pos: [-1.35, MR + 1.9, 3.3], tgt: [0.75, MR + 0.72, 0.55], fov: 40 }], t);
        checklist(S, 3.6, t);
      },
      sfx: [[0.3, 'footstep', 0.4], [0.7, 'footstep', 0.35], [1.4, 'uiTick', 0.4]],
      aud: () => ({ room_mr: 1 }) },
    { name: '17c pit - safety gear', dur: 1.6,
      apply(t, S) {
        S.carY = 1.2; Object.assign(S.light, { keyDir: [-0.5, 0.7, 1.0], key: 2.0, hemi: 0.5, env: 0.55, shadowSize: 2.5, target: [0.3, 0.0, 0], practical: { pos: [-0.4, 0.4, 1.0], i: 3, d: 5 } });
        S.tech = { pos: [-0.3, D.PIT, 0.5], ry: 0.9, armR: -2.2, armRz: 0.3 };
        S.beam = { from: [-0.1, D.PIT + 1.45, 0.45], to: [0.99, 0.96, 0.07] };
        cam(S, [{ t: 0, pos: [-1.15, -0.1, 3.4], tgt: [0.3, 0.2, 0.1], fov: 46 }, { t: 1.6, pos: [-1.05, -0.1, 3.1], tgt: [0.35, 0.25, 0.1], fov: 44 }], t);
        checklist(S, 6.0, t);
      },
      sfx: [[0.0, 'pitAmbience', 0.4, { dur: 2 }], [1.0, 'uiTick', 0.4]],
      aud: () => ({ room_shaft: 0.6 }) },
    { name: '17d door lock', dur: 1.65,
      apply(t, S) {
        S.carY = 1.2; const yl = F(1) + 2.36;
        shaftLight(S, yl, { shadowSize: 1.5, keyDir: [-0.3, 0.6, 1.0] });
        S.tech = { pos: [-0.25, 1.2 + D.CAR_H + 0.04, -0.15], ry: 0.4, armR: -2.0, armRz: 0.1 };
        S.beam = { from: [-0.1, 1.2 + D.CAR_H + 1.5, 0.0], to: [0.21, yl - 0.04, 0.7] };
        cam(S, [{ t: 0, pos: [-0.35, yl + 0.4, 0.15], tgt: [0.2, yl - 0.1, 0.72], fov: 46 }, { t: 1.65, pos: [-0.3, yl + 0.35, 0.22], tgt: [0.2, yl - 0.08, 0.72], fov: 42 }], t);
        S.walls.front = true;
        checklist(S, 7.6, t);
        label(S, t, 'DOOR LOCK', 'doorLock1', 0.2, 99, { dx: -330, dy: 180, small: true });
      },
      sfx: [[0.3, 'latchClick', 0.6], [1.0, 'uiTick', 0.4]],
      aud: () => ({ room_shaft: 0.8 }) },
  ] });

  // ------------------------------------------------------------------ S18 Final reveal
  const car18 = (t) => 14 * (1 - smoother(clamp(t / 9.4)));
  scenes.push({ n: 18, shots: [
    { name: '18a continuous reveal', dur: 8.4,
      apply(t, S) {
        S.carY = car18(t); const y = S.carY;
        cam(S, [
          { t: 0, pos: [-1.8, MR + 1.95, 3.5], tgt: [0.35, SY - 0.15, -0.2], fov: 42 },
          { t: 2.4, pos: [1.7, 17.5, 3.3], tgt: [0, 15.2, -0.8], fov: 44 },
          { t: 4.6, pos: [0.15, car18(4.6) + 0.25, 3.3], tgt: [0.85, car18(4.6) - 0.2, 0], fov: 44 },
          { t: 6.6, pos: [1.0, 0.35, 2.8], tgt: [0.4, -0.85, 0], fov: 46 },
          { t: 8.4, pos: [0.4, 1.0, 3.4], tgt: [0, 1.05, 0.2], fov: 44 },
        ], t, 0.2);
        const ty = S.cam.tgt[1];
        Object.assign(S.light, { keyDir: [-0.5, 0.6, 1.0], key: 2.3, hemi: 0.6, env: 0.6, shadowSize: 5, target: S.cam.tgt, practical: { pos: [0.5, ty + 1.2, 2.0], i: 5, d: 10 } });
        chapter(S, 'முழுமையான பார்வை');
        label(S, t, 'TRACTION MACHINE', 'motor', 0.2, 1.7, { dx: -330, dy: -260, small: true });
        label(S, t, 'OVERSPEED GOVERNOR', 'governor', 0.6, 2.0, { dx: -100, dy: 240, small: true });
        label(S, t, 'COUNTERWEIGHT', [0.42, (D.CWT_K - y) + 1.6, D.CWT_Z + 0.1], 2.2, 3.7, { dx: -330, dy: -220, small: true });
        label(S, t, 'SAFETY GEAR', 'safetyGear', 4.1, 5.5, { dx: -330, dy: 200, small: true });
        S.railAnchorY = ty + 0.6;
        label(S, t, 'GUIDE RAILS', 'railR', 4.4, 5.7, { dx: 40, dy: -260, small: true });
        label(S, t, 'BUFFER', 'buffer', 6.1, 7.6, { dx: -300, dy: -220, small: true });
      },
      sfx: [[0, 'mrAmbience', 0.35, { dur: 2.5 }], [1.8, 'shaftAmbience', 0.5, { dur: 7 }]],
      aud: (t) => { const v = 14 * 1.875 / 9.4 * Math.max(0, 1 - Math.pow(2 * clamp(t / 9.4) - 1, 2)); return { room_mr: 1 - ramp(t, 1.2, 2.6), room_shaft: ramp(t, 1.2, 2.6), motor: 0.7 * (1 - ramp(t, 1.2, 2.6)) + 0.06, motorSpeed: v, sheave: 0.4 * (1 - ramp(t, 1.2, 2.6)), travel: 0.5 * v / 2.6 }; } },
    { name: '18b doors open in lobby', dur: 3.6,
      apply(t, S) {
        const T = 8.4 + t; S.carY = car18(T);
        S.lobby = true; S.walls.front = true; S.landingFloor = 0;
        const o = ramp2(T, 9.85, 11.25); S.carDoors = o; S.landingDoors = o; S.carLight = 1.1 * ramp(T, 9.6, 10.0);
        cam(S, [{ t: 0, pos: [0.55, 1.6, 5.9], tgt: [0.0, 1.3, 1.0], fov: 42 }, { t: 3.6, pos: [0.15, 1.55, 3.9], tgt: [0.0, 1.25, 0.6], fov: 40 }], t, 0.6);
        Object.assign(S.light, { keyDir: [0.3, 0.9, 1.0], key: 1.4, hemi: 0.9, env: 0.9, fill: 0.6, shadowSize: 4, target: [0, 1.2, 1.5], practical: { pos: [0, 3.0, 3.0], i: 9, d: 12 }, bg: 0x2a2a28, fog: [30, 90], exposure: 1.05 });
        chapter(S, 'முழுமையான பார்வை');
      },
      sfx: [[0, 'lobbyAmbience', 0.5, { dur: 4 }], [1.25, 'carArrive', 0.5], [1.15, 'chime', 0.75], [1.45, 'doorOpen', 0.6, { dur: 1.5 }]],
      aud: (t) => ({ room_lobby: 1 }) },
  ] });

  // ---------- flatten ----------
  const shots = [];
  let tc = 0;
  // timing: null (natural), an array of scene durations, or the object written by
  // tools/sync_voice.py: { sceneDur, sceneWarp } where sceneWarp[k] is a list of
  // [picture time, voice time] breakpoints (scene-local, monotone).
  const tm = Array.isArray(sceneDur) ? { sceneDur } : (sceneDur || {});
  const DUR = (tm.sceneDur && tm.sceneDur.length === SCENE_DUR.length) ? tm.sceneDur : SCENE_DUR;
  const interp = (x, xs, ys) => {
    if (x <= xs[0]) return ys[0] + (x - xs[0]) * (ys[1] - ys[0]) / (xs[1] - xs[0]);
    for (let i = 1; i < xs.length; i++) if (x <= xs[i] || i === xs.length - 1) return ys[i - 1] + (x - xs[i - 1]) * (ys[i] - ys[i - 1]) / Math.max(1e-9, xs[i] - xs[i - 1]);
  };
  scenes.forEach((sc, k) => {
    const sum = sc.shots.reduce((a, s) => a + s.dur, 0);
    if (Math.abs(sum - SCENE_DUR[k]) > 1e-6) console.warn(`scene ${sc.n} shots sum ${sum} != ${SCENE_DUR[k]}`);
    let w = tm.sceneWarp && tm.sceneWarp[k];
    if (!w || w.length < 2 || Math.abs(w[w.length - 1][0] - sum) > 0.05) w = [[0, 0], [sum, DUR[k]]];
    const wn = w.map((p) => p[0]), wv = w.map((p) => p[1]);
    const V = (n) => interp(n, wn, wv);       // picture -> screen (voice) time
    const Wi = (v) => interp(v, wv, wn);      // screen -> picture time
    const ident = w.length === 2 && Math.abs(wv[1] - wn[1]) < 1e-9;
    let n0 = 0;
    sc.shots.forEach((s) => {
      const n1 = n0 + s.dur, s0 = V(n0), s1 = V(n1), d = s1 - s0, base = n0;
      const sh = { ...s, scene: sc.n, t0: tc + s0, t1: tc + s1, dur: d, nat: [n0, n1] };
      if (!ident) {
        sh.apply = (t, S) => s.apply(Wi(s0 + t) - base, S);
        if (s.aud) sh.aud = (t) => s.aud(Wi(s0 + t) - base);
        if (s.sfx) sh.sfx = s.sfx.map(([t, nm, g, o]) => {
          const a = V(base + t) - s0;
          return [a, nm, g, o && o.dur ? { ...o, dur: V(base + t + o.dur) - V(base + t) } : o];
        });
      }
      shots.push(sh); n0 = n1;
    });
    tc += V(sum);
  });
  const total = tc;

  function audioPlan() {
    const events = [];
    for (const s of shots) for (const [t, name, gain, opts] of s.sfx || []) events.push({ t: +(s.t0 + t).toFixed(4), name, gain, ...(opts || {}) });
    events.sort((a, b) => a.t - b.t);
    const fps = 30, n = Math.round(total * fps), auto = {};
    const chans = ['room_shaft', 'room_mr', 'room_lobby', 'room_studio', 'motor', 'motorSpeed', 'sheave', 'travel', 'gov', 'govSpeed', 'pump', 'fall'];
    for (const c of chans) auto[c] = new Array(n).fill(0);
    let si = 0;
    for (let i = 0; i < n; i++) {
      const t = i / fps; while (si < shots.length - 1 && t >= shots[si].t1) si++;
      const s = shots[si]; const a = s.aud ? s.aud(t - s.t0) : {};
      for (const c of chans) auto[c][i] = +(a[c] ?? 0).toFixed(4);
    }
    const scenesOut = []; let acc = 0; DUR.forEach((d, i) => { scenesOut.push({ n: i + 1, t0: acc, t1: acc + d }); acc += d; });
    return { fps, total, events, auto, scenes: scenesOut };
  }

  return { shots, total, defaults, audioPlan, info: { tStop, tWedge, tTrip, yStop } };
}
