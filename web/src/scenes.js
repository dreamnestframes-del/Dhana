// The 18 ten-second scenes. Each scene owns a paused GSAP timeline that drives a plain state object
// (camera + animation parameters); apply(lt) seeks it and poses the shared world deterministically.
import * as THREE from 'three';
import gsap from 'gsap';
import { G } from './path.js';
import { placeArrow, placeGlow, poseCloth, poseLace, SHOE_L, shoeWidth, shoeHeight } from './props.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

export function buildScenes(ctx) {
  const { camera, esc, env, P, M, clip, renderer, scene, W, H, Dat, setProp } = ctx;
  const SKZ = G.skirtZ;
  const travel = V(Math.cos(G.incline), Math.sin(G.incline), 0);

  // timeline helper: sequential fromTo segments on a state object
  function timeline(S, segs) {
    const tl = gsap.timeline({ paused: true });
    const cur = { ...S };
    for (const sg of segs) {
      const from = {}; for (const k of Object.keys(sg.to)) from[k] = cur[k];
      tl.fromTo(S, from, { ...sg.to, duration: sg.dur, ease: sg.ease || 'power2.inOut', immediateRender: false }, sg.at);
      Object.assign(cur, sg.to);
    }
    tl.set({}, {}, 10);
    return tl;
  }
  function cam(S) {
    camera.position.set(S.px, S.py, S.pz); camera.lookAt(S.tx, S.ty, S.tz);
    camera.userData.focusDist = Math.hypot(S.px - S.tx, S.py - S.ty, S.pz - S.tz);
    camera.fov = S.fov; camera.updateProjectionMatrix();
  }
  const camState = (p, t, fov) => ({ px: p[0], py: p[1], pz: p[2], tx: t[0], ty: t[1], tz: t[2], fov });
  const camTo = (p, t, fov) => ({ px: p[0], py: p[1], pz: p[2], tx: t[0], ty: t[1], tz: t[2], ...(fov ? { fov } : {}) });
  const ny = (x) => esc.noseY(x), by = (x) => esc.brushY(x);

  // a step that is at axle-x = x0 at global time T
  const stepAt = (x0, T) => esc.stepIndexAtX(x0, Dat(T));
  const pose = (i) => esc.stepPose(i);

  // place the ghost shoe on step i: heel at local x=-0.37, centre z = zc, small yaw
  function placeShoe(shoe, i, zc, yaw = 0) {
    const p = pose(i);
    shoe.visible = true;
    shoe.position.set(p.x - 0.37, p.y + G.hT, zc);
    shoe.rotation.set(0, yaw, 0);
    shoe.updateMatrixWorld(true);
    return p;
  }
  // bristle deflection caused by the shoe
  const inv = new THREE.Matrix4(), tmp = new THREE.Vector3();
  function shoeBend(shoe) {
    inv.copy(shoe.matrixWorld).invert();
    return (tip) => {
      tmp.set(tip.x, tip.y, tip.z).applyMatrix4(inv);
      const u = tmp.x / SHOE_L; if (u < -0.02 || u > 1.02) return null;
      const uu = clamp(u, 0, 1); const hw = shoeWidth(uu) / 2 + 0.004, h = shoeHeight(uu);
      const yy = (tmp.y - 0.02) / h; if (tmp.y < -0.002 || yy > 1.05) return null;
      const surf = hw * Math.sqrt(Math.max(0, 1 - clamp(yy, 0, 1) ** 2));
      const pen = surf - Math.abs(tmp.z) + 0.003;
      if (pen <= 0) return null;
      const d = pen * 1.35 * (0.85 + tip.rnd * 0.3);
      return [d * 0.72, d * 0.7];
    };
  }
  const brushWin = (x, back = 0.8, fwd = 0.3, pitch = 0.0011, rows = 4) => esc.setBristleWindow(x - back, x + fwd, pitch, rows);

  const scenes = [];
  const T0 = (k) => (k - 1) * 10; // global start of scene k (1-based)

  // ---------------- 1: opening question ----------------
  {
    const S = camState([-8.2, 1.65, 0.35], [3.0, 1.6, 0.0], 46);
    const tl = timeline(S, [
      { at: 0, dur: 6.0, to: camTo([-4.4, 1.6, 0.12], [1.6, 0.9, 0.22], 40) },
      { at: 6.0, dur: 4.0, ease: 'power1.inOut', to: camTo([-2.6, 1.15, 0.05], [0.7, 0.42, 0.46], 34) },
    ]);
    scenes.push({
      apply(lt) { tl.seek(clamp(lt, 0, 10)); cam(S); env.setShadowFocus(V(1, 1, 0), 7); },
      anchors: {},
      overlay(lt, ov, a) {
        const ta = smooth(0.3, 1.0, lt) * (1 - smooth(3.6, 4.4, lt));
        ov.title([{ text: 'நகரும் படிக்கட்டின் ஓரத்தில்', size: 62 }, { text: 'ஏன் பிரஷ்?', size: 84, color: '#ffd24a' }], ta * a, 260);
        ov.tag('கல்வி நோக்கத்திற்கான முப்பரிமாண மாதிரி', W / 2, H - 150, ta * a * 0.9, { size: 28, align: 'center' });
      },
    });
  }

  // ---------------- 2: whole machine ----------------
  {
    const S = camState([-5.6, 2.0, 4.4], [2.6, 1.6, 0.0], 50);
    const tl = timeline(S, [{ at: 0, dur: 10, ease: 'sine.inOut', to: camTo([-3.6, 4.6, 7.4], [3.6, 2.2, -0.2], 48) }]);
    let iStep = null;
    scenes.push({
      apply(lt, t) {
        tl.seek(clamp(lt, 0, 10)); cam(S); env.setShadowFocus(V(3.5, 2, 0), 9);
        iStep = stepAt(0.2, T0(2) + 2.4);
      },
      anchors: {
        stepTread: () => { const p = pose(iStep); return V(p.x - 0.2, p.y + G.hT, -0.05); },
        skirtMid: () => V(3.4, ny(3.4) + 0.14, -SKZ),
      },
      labelOpts: { stepTread: { side: 'right', dy: 190, dx: 120 }, skirtMid: { side: 'left', dy: -230 } },
    });
  }

  // ---------------- 3: the small gap ----------------
  {
    // ride along with one step: the step stays still in frame while the stationary skirt slides past;
    // the narrow gap between the step's side edge and the skirt reads as a dark line
    const S = { ox: -1.05, oy: 0.95, oz: -0.10, ax: -0.22, ay: 0.0, az: 0.46, fov: 44 };
    const tl = timeline(S, [
      { at: 0, dur: 7.0, ease: 'power2.inOut', to: { ox: -0.46, oy: 0.40, oz: 0.43, ax: -0.16, ay: -0.01, az: 0.502, fov: 34 } },
      { at: 7.0, dur: 3.0, ease: 'sine.inOut', to: { ox: -0.42, oy: 0.36, oz: 0.44, fov: 32 } },
    ]);
    let i = null;
    scenes.push({
      apply(lt) {
        tl.seek(clamp(lt, 0, 10));
        if (i === null) i = stepAt(0.8, T0(3));
        for (const b of esc.brushGroups) b.grp.visible = false;
        const p = pose(i);
        const focus = V(p.x + S.ax, p.y + G.hT + S.ay, S.az);
        camera.position.set(p.x + S.ox, p.y + G.hT + S.oy, S.oz); camera.lookAt(focus);
        camera.userData.focusDist = camera.position.distanceTo(focus); camera.fov = S.fov; camera.updateProjectionMatrix();
        env.setShadowFocus(focus, 0.9);
      },
      anchors: { gapClose: () => { const p = pose(i); return V(p.x - 0.16, p.y + G.hT - 0.012, SKZ - 0.002); } },
      labelOpts: { gapClose: { side: 'left', dy: -300 } },
    });
  }

  // ---------------- 4: shoe approaches the edge (figurative, no body) ----------------
  {
    const S = { zc: 0.34, glow: 0, fric: 0, yaw: 0, ox: -1.25, oy: 1.05, oz: -0.12, fov: 40 };
    const tl = timeline(S, [
      { at: 0.6, dur: 3.6, ease: 'power1.inOut', to: { zc: SKZ - 0.053 - 0.0008 } },
      { at: 4.2, dur: 1.2, to: { glow: 0.85 } },
      { at: 5.6, dur: 2.0, ease: 'power1.out', to: { fric: 1, yaw: 0.05 } },
      { at: 0, dur: 10, ease: 'sine.inOut', to: { ox: -0.95, oy: 0.78, oz: 0.02, fov: 36 } },
    ]);
    let i = null;
    scenes.push({
      apply(lt) {
        tl.seek(clamp(lt, 0, 10));
        if (i === null) i = stepAt(0.9, T0(4));
        for (const b of esc.brushGroups) b.grp.visible = false;
        const p = placeShoe(P.shoe, i, S.zc, S.yaw);
        const focus = V(p.x - 0.24, p.y + G.hT + 0.05, 0.42);
        camera.position.set(p.x + S.ox, p.y + S.oy, S.oz); camera.lookAt(focus); camera.userData.focusDist = camera.position.distanceTo(focus); camera.fov = S.fov; camera.updateProjectionMatrix();
        placeGlow(P.danger, V(p.x - 0.28, p.y + G.hT + 0.05, SKZ - 0.0015), V(0, 0, -1), 0.22, 0.11, S.glow);
        const c = V(p.x - 0.22, p.y + G.hT + 0.12, SKZ - 0.012);
        placeArrow(P.arrowFric, c, travel.clone().negate(), 0.12, S.fric * 0.95);
        placeArrow(P.arrowMove, c.clone().add(V(0, 0.05, -0.02)), travel, 0.12, S.fric * 0.95);
        env.setShadowFocus(focus, 0.8);
      },
      anchors: { shoeContact: () => { const p = pose(i); return V(p.x - 0.30, p.y + G.hT + 0.03, SKZ - 0.002); } },
      labelOpts: { shoeContact: { side: 'left', dy: -300 } },
      overlay(lt, ov, a) { ov.tag('உருவகக் காட்சி', 60, H - 160, a * 0.85 * smooth(0.3, 0.9, lt), { size: 28 }); },
    });
  }

  // ---------------- 5: entrapment mechanics – cut-away section tracking the step ----------------
  {
    const S = { pull: 0, ar: 0, ox: -0.85, oy: 0.40, oz: 0.05, sway: 0 };
    const tl = timeline(S, [
      { at: 0, dur: 10, ease: 'sine.inOut', to: { ox: -0.72, oy: 0.44, oz: 0.20, sway: 6 } },
      { at: 3.2, dur: 1.0, to: { ar: 1 } },
      { at: 4.6, dur: 4.4, ease: 'power1.in', to: { pull: 1 } },
    ]);
    let i = null;
    scenes.push({
      apply(lt) {
        tl.seek(clamp(lt, 0, 10));
        if (i === null) i = stepAt(1.0, T0(5));
        for (const b of esc.brushGroups) b.grp.visible = false;
        const p = pose(i);
        const cx = p.x - 0.15;
        clip.normal.set(1, 0, 0); clip.constant = -cx;
        const ty = p.y + G.hT;
        camera.position.set(cx + S.ox, ty + S.oy, S.oz); camera.lookAt(cx + 0.06, ty + 0.0, 0.47); camera.userData.focusDist = 0.6; camera.fov = 40; camera.updateProjectionMatrix();
        P.cloth.visible = true;
        poseCloth(P, V(cx + 0.09, ty + 0.115, 0.462), SKZ, S.pull, S.sway);
        const base = V(cx + 0.05, ty + 0.035, 0.478);
        placeArrow(P.arrowMove, base, travel, 0.14, S.ar);
        placeArrow(P.arrowFric, V(cx + 0.19, ty + 0.06, SKZ - 0.006), travel.clone().negate(), 0.12, S.ar);
        env.setShadowFocus(V(cx, ty, 0.45), 0.7);
        this._p = { cx, ty };
      },
      anchors: {
        arrowStep: function () { const q = scenes[4]._p; return V(q.cx + 0.05, q.ty + 0.035, 0.478).addScaledVector(travel, 0.13); },
        arrowSkirt: function () { const q = scenes[4]._p; return V(q.cx + 0.001, q.ty + 0.16, SKZ + 0.0015); },
      },
      labelOpts: { arrowStep: { side: 'left', dy: 260 }, arrowSkirt: { side: 'left', dy: -260 } },
    });
  }

  // ---------------- 6: the idea – brush appears along the whole skirt ----------------
  {
    const S = { rev: esc.brushX0 - 0.05, ...camState([-1.1, 1.25, -0.10], [1.3, ny(1.3) + 0.10, 0.48], 46) };
    const tl = timeline(S, [
      { at: 0.6, dur: 6.6, ease: 'power1.inOut', to: { rev: esc.brushX1 + 0.05 } },
      { at: 0, dur: 10, ease: 'sine.inOut', to: camTo([3.4, ny(3.4) + 1.05, -0.12], [5.8, ny(5.8) + 0.08, 0.48], 44) },
    ]);
    scenes.push({
      apply(lt) { tl.seek(clamp(lt, 0, 10)); cam(S); esc.brushU.uReveal.value = S.rev; env.setShadowFocus(V(S.tx - 1, S.ty, 0.3), 2.5); },
      anchors: {},
    });
  }

  // ---------------- 7: mounting – holder, screws, bristles ----------------
  {
    const x = 3.0;
    const S = { off: 0.055, soff: 0.11, spin: 0, ...camState([2.62, ny(2.62) + 0.15, 0.27], [3.0, by(3.0) - 0.01, 0.49], 34) };
    const tl = timeline(S, [
      { at: 1.0, dur: 2.2, ease: 'power2.inOut', to: { off: 0 } },
      { at: 2.6, dur: 2.0, ease: 'power2.inOut', to: { soff: 0, spin: 9 } },
      { at: 0, dur: 5.6, ease: 'sine.inOut', to: camTo([2.66, ny(2.66) + 0.11, 0.33], [3.02, by(3.02), 0.495], 30) },
      { at: 5.6, dur: 4.4, ease: 'power1.inOut', to: camTo([2.72, ny(2.72) + 0.20, 0.25], [3.06, by(3.06) - 0.05, 0.455], 34) },
    ]);
    scenes.push({
      apply(lt) {
        tl.seek(clamp(lt, 0, 10)); cam(S);
        esc.brushGroups[1].grp.position.z = -S.off;
        esc.setScrews(0, 0);
        const b = esc.brushGroups[1];
        // screws only on the right side move (exploded); offset relative to the holder
        const d = new THREE.Object3D();
        b.screwPos.forEach(([sx, sy], k) => {
          d.position.set(sx, sy, SKZ - 0.0045 - S.soff); d.rotation.set(0, 0, S.spin); d.updateMatrix(); b.heads.setMatrixAt(k, d.matrix);
          d.position.z = SKZ - 0.0050 - S.soff; d.updateMatrix(); b.socks.setMatrixAt(k, d.matrix);
        });
        b.heads.instanceMatrix.needsUpdate = true; b.socks.instanceMatrix.needsUpdate = true;
        esc.setBristleWindow(x - 0.42, x + 0.42, 0.0010, 5);
        env.setShadowFocus(V(x, by(x), 0.45), 0.6);
      },
      anchors: {
        holder: () => V(x + 0.02, by(x + 0.02) - 0.0125, SKZ - 0.004 - S.off),
        bristleTips: () => V(x + 0.10, by(x + 0.10), SKZ - 0.064),
      },
      labelOpts: { holder: { side: 'left', dy: -280 }, bristleTips: { side: 'right', dy: 260, dx: 60 } },
    });
  }

  // ---------------- 8: one bristle – bend and recover ----------------
  {
    const x = 4.10;
    const S = { press: 0, ...camState([3.985, by(3.985) + 0.055, 0.405], [4.09, by(4.09) - 0.004, 0.462], 32) };
    const tl = timeline(S, [
      { at: 2.4, dur: 1.4, ease: 'power2.inOut', to: { press: 1 } },
      { at: 0, dur: 10, ease: 'sine.inOut', to: camTo([4.0, by(4.0) + 0.04, 0.41], [4.095, by(4.095) - 0.006, 0.462], 28) },
    ]);
    const release = 5.6;
    scenes.push({
      apply(lt) {
        tl.seek(clamp(lt, 0, 10)); cam(S);
        esc.setBristleWindow(x - 0.16, x + 0.16, 0.0008, 6);
        // probe rod across the bristles near their tips
        let depth;
        if (lt < release) depth = 0.0075 * S.press;
        else { const tt = lt - release; depth = 0.0075 * Math.exp(-tt * 2.2) * Math.cos(tt * 2 * Math.PI * 1.25); }
        const probeDown = lt < release ? 0.0075 * S.press : Math.min(0.0075, 0.0075 * Math.exp(-(lt - release) * 6));
        P.probe.visible = lt > 1.4 && lt < release + 1.6;
        P.probe.rotation.set(0, Math.PI / 2, 0);
        const lift = lt < release ? (1 - smooth(1.4, 2.4, lt)) * 0.03 : smooth(release, release + 0.4, lt) * 0.03;
        P.probe.position.set(x, by(x) + 0.0035 - probeDown + lift, SKZ - 0.060);
        P.probe.material.opacity = 0.45 * (lt < release + 1.0 ? 1 : 1 - smooth(release + 1.0, release + 1.6, lt));
        esc.bendBristles((tip) => {
          const wx = Math.exp(-(((tip.x - x) / 0.034) ** 6));
          if (wx < 0.01) return null;
          const dy = -depth * wx * 1.2;
          return [0, dy];
        });
        env.setShadowFocus(V(x, by(x), 0.46), 0.25);
      },
      anchors: { bristleMacro: () => V(x - 0.05, by(x - 0.05), SKZ - 0.055) },
      labelOpts: { bristleMacro: { side: 'left', dy: -320 } },
      overlay(lt, ov, a) { ov.tag('மெதுவாக்கப்பட்ட காட்சி', W - 60, H - 160, a * smooth(release, release + 0.3, lt) * (1 - smooth(9.0, 9.6, lt)), { size: 28, align: 'right' }); },
    });
  }

  // ---------------- 9: soft barrier and reminder ----------------
  {
    const zmax = 0.399;
    const S = { zc: 0.33, dist: 0, ox: -1.25, oy: 1.05, oz: -0.12, fov: 40 };
    const tl = timeline(S, [
      { at: 0.8, dur: 2.4, ease: 'power1.inOut', to: { zc: zmax } },
      { at: 5.4, dur: 2.2, ease: 'power2.inOut', to: { zc: 0.325 } },
      { at: 7.2, dur: 0.6, to: { dist: 1 } },
      { at: 0, dur: 10, ease: 'sine.inOut', to: { ox: -0.92, oy: 0.74, oz: 0.04, fov: 36 } },
    ]);
    let i = null;
    scenes.push({
      apply(lt) {
        tl.seek(clamp(lt, 0, 10));
        if (i === null) i = stepAt(0.9, T0(9));
        const p = placeShoe(P.shoe, i, S.zc, 0);
        brushWin(p.x - 0.2, 0.75, 0.45);
        esc.bendBristles(shoeBend(P.shoe));
        const focus = V(p.x - 0.24, p.y + G.hT + 0.05, 0.42);
        camera.position.set(p.x + S.ox, p.y + S.oy, S.oz); camera.lookAt(focus); camera.userData.focusDist = camera.position.distanceTo(focus); camera.fov = S.fov; camera.updateProjectionMatrix();
        // distance from shoe side to the gap
        if (S.dist > 0) {
          const z0 = S.zc + 0.05, z1 = SKZ - 0.001;
          P.distLine.visible = true; P.distLine.position.set(p.x - 0.30, p.y + G.hT + 0.012, (z0 + z1) / 2); P.distLine.scale.set(1, 1, z1 - z0); P.distLine.material.opacity = 0.9 * S.dist;
        }
        env.setShadowFocus(focus, 0.8);
      },
      anchors: {},
    });
  }

  // ---------------- 10: comparison – split screen ----------------
  {
    const S = { zA: 0.33, zB: 0.33, glow: 0 };
    const tl = timeline(S, [
      { at: 0.6, dur: 2.6, ease: 'power1.inOut', to: { zA: SKZ - 0.053 - 0.0008 } },
      { at: 2.8, dur: 1.0, to: { glow: 0.8 } },
      { at: 3.6, dur: 2.4, ease: 'power1.inOut', to: { zB: 0.399 } },
      { at: 6.6, dur: 2.0, ease: 'power2.inOut', to: { zB: 0.33 } },
    ]);
    let i = null;
    const half = H / 2;
    const camFor = (p) => { camera.position.set(p.x - 0.62, p.y + 0.78, 0.36); camera.up.set(0, 1, 0); camera.lookAt(p.x - 0.16, p.y + G.hT, 0.40); camera.userData.focusDist = 0.9; camera.fov = 44; camera.aspect = W / half; camera.updateProjectionMatrix(); };
    const sc = {
      apply(lt) {
        tl.seek(clamp(lt, 0, 10));
        if (i === null) i = stepAt(1.2, T0(10));
        this._lt = lt; const p = pose(i); this._p = p; camFor(p);
        env.setShadowFocus(V(p.x - 0.2, p.y, 0.4), 0.9);
      },
      render(target) {
        const p = this._p; const s = target ? 1 : 1;
        renderer.setScissorTest(true);
        // top: no brush
        for (const b of esc.brushGroups) b.grp.visible = false;
        esc.clearBristles();
        placeShoe(P.shoe, i, S.zA, 0); P.shoe2.visible = false;
        placeGlow(P.danger, V(p.x - 0.28, p.y + G.hT + 0.05, SKZ - 0.0015), V(0, 0, -1), 0.22, 0.11, S.glow);
        const vw = renderer.domElement.width, vh = renderer.domElement.height;
        const hh = vh / 2;
        renderer.setViewport(0, hh, vw, hh); renderer.setScissor(0, hh, vw, hh); renderer.clear(); renderer.render(scene, camera);
        // bottom: with brush
        for (const b of esc.brushGroups) b.grp.visible = true;
        P.danger.visible = false;
        placeShoe(P.shoe, i, S.zB, 0);
        brushWin(p.x - 0.2, 0.75, 0.45);
        esc.bendBristles(shoeBend(P.shoe));
        renderer.setViewport(0, 0, vw, hh); renderer.setScissor(0, 0, vw, hh); renderer.clear(); renderer.render(scene, camera);
        renderer.setScissorTest(false); renderer.setViewport(0, 0, vw, vh);
      },
      anchors: {},
      overlay(lt, ov, a) {
        ov.divider(half, a);
        ov.tag('பிரஷ் இல்லாமல்', 50, 210, a * smooth(0.2, 0.7, lt), { size: 40 });
        ov.tag('பிரஷ் உடன்', 50, half + 110, a * smooth(0.2, 0.7, lt), { size: 40, color: '#ffd24a' });
      },
    };
    scenes.push(sc);
  }

  // ---------------- 11: the brush alone is not enough ----------------
  {
    const S = { lace: 0, ox: -0.62, oy: 0.46, oz: 0.16, tdx: -0.20, tdy: 0.05, tz: 0.46, fov: 40 };
    const tl = timeline(S, [
      { at: 1.6, dur: 3.6, ease: 'power1.inOut', to: { lace: 1 } },
      { at: 0, dur: 4.5, ease: 'sine.inOut', to: { ox: -0.56, oy: 0.40, oz: 0.20 } },
      { at: 4.5, dur: 5.5, ease: 'power2.inOut', to: { ox: -0.44, oy: 0.26, oz: 0.33, tdx: -0.14, tdy: 0.0, tz: 0.50, fov: 34 } },
    ]);
    let i = null;
    scenes.push({
      apply(lt) {
        tl.seek(clamp(lt, 0, 10));
        if (i === null) i = stepAt(1.3, T0(11));
        const p = placeShoe(P.shoe, i, 0.36, 0);
        brushWin(p.x - 0.2, 0.7, 0.45);
        const ty = p.y + G.hT;
        // lace from the shoe's eyelets, over its side, along the tread and under the bristles towards the gap
        const L = S.lace;
        const hx = p.x - 0.37;
        const ex = hx + 0.13 - 0.03 * smooth(0.8, 1, L);
        const pts = [V(hx + 0.16, ty + 0.095, 0.395), V(hx + 0.15, ty + 0.06, 0.418), V(hx + 0.14, ty + 0.012, 0.425), V(hx + 0.135, ty + 0.003, 0.44)];
        const endZ = 0.44 + (SKZ - 0.0015 - 0.44) * L;
        for (let k = 1; k <= 4; k++) { const f = k / 4; pts.push(V(hx + 0.135 + (ex - hx - 0.135) * f, ty + 0.003 - (L > 0.92 ? 0.012 * smooth(0.92, 1, L) * f : 0), 0.44 + (endZ - 0.44) * f)); }
        P.lace.visible = true; P.aglet.visible = true; poseLace(P, pts);
        camera.position.set(p.x + S.ox, p.y + S.oy, S.oz); camera.lookAt(p.x + S.tdx, ty + S.tdy, S.tz); camera.userData.focusDist = 0.4; camera.fov = S.fov; camera.updateProjectionMatrix();
        this._end = pts[pts.length - 1];
        env.setShadowFocus(V(p.x - 0.2, ty, 0.45), 0.7);
      },
      anchors: { gapClose: function () { return scenes[10]._end.clone(); } },
      labelOpts: { gapClose: { side: 'left', dy: -300 } },
    });
  }

  // ---------------- 12: measuring the clearance (escalator stopped) ----------------
  {
    const xt = [1.40, 4.05, 6.75];
    let xs = null; // resolved on first apply (steps are stationary in this scene): a point mid-tread
    const resolve = () => {
      if (xs) return xs;
      xs = xt.map((x0) => {
        for (let x = x0 - 0.25; x < x0 + 0.25; x += 0.005) { const d = ny(x) - esc.treadTopAt(x); if (d > 0.13 && d < 0.16) return x; }
        return x0;
      });
      return xs;
    };
    const camFor = (x, tt) => camTo([x - 0.30, tt + 0.085, 0.235], [x + 0.03, tt + 0.006, 0.50]);
    let S = null, tl = null;
    const build = () => {
      const X = resolve(), T = X.map((x) => esc.treadTopAt(x));
      S = { k: 0, ins: 0, ...camState([X[0] - 0.30, T[0] + 0.085, 0.235], [X[0] + 0.03, T[0] + 0.006, 0.50], 38) };
      const segs = [];
      X.forEach((x, k) => {
        const at = k * 3.0;
        if (k > 0) segs.push({ at: at - 0.5, dur: 1.3, ease: 'power2.inOut', to: camFor(x, T[k]) });
        segs.push({ at: at + 0.9, dur: 0.9, ease: 'power2.out', to: { ins: k + 1 } });
      });
      segs.push({ at: 8.8, dur: 1.2, ease: 'sine.inOut', to: camTo([X[2] - 0.36, T[2] + 0.11, 0.22], [X[2] + 0.03, T[2] + 0.01, 0.50], 40) });
      tl = timeline(S, segs);
    };
    scenes.push({
      apply(lt) {
        if (!tl) build();
        tl.seek(clamp(lt, 0, 10)); cam(S);
        const k = clamp(Math.floor((lt + 0.4) / 3.0), 0, 2); const x = xs[k];
        const tt = esc.treadTopAt(x);
        const insert = clamp(S.ins - k, 0, 1);
        const withdraw = smooth(k * 3 + 2.35, k * 3 + 2.75, lt);
        const depth = insert * (1 - withdraw);
        P.gauge.visible = true;
        P.gauge.position.set(x, tt - 0.035 + 0.12 * (1 - depth), SKZ - 0.002);
        P.gauge.rotation.set(0, 0, 0);
        this._g = { x, y: P.gauge.position.y + 0.03 };
        this._k = k;
        env.setShadowFocus(V(x, tt, 0.45), 0.6);
      },
      anchors: { gaugeTip: function () { const g = scenes[11]._g; return V(g.x, g.y, SKZ - 0.002); } },
      labelOpts: { gaugeTip: { side: 'left', dy: -360 } },
      overlay(lt, ov, a) {
        ov.tag('பராமரிப்புச் சோதனை — இயந்திரம் நிறுத்தப்பட்டுள்ளது', W / 2, H - 150, a * smooth(0.2, 0.7, lt), { size: 28, align: 'center' });
        const k = clamp(Math.floor(lt / 3.0), 0, 2);
        const ok = smooth(k * 3 + 1.8, k * 3 + 2.3, lt) * (1 - smooth(k * 3 + 2.7, k * 3 + 3.0, lt) * (k < 2 ? 1 : 0));
        ov.check(W - 140, 420, a * ok, (lt - (k * 3 + 1.8)) / 0.5);
      },
    });
  }

  // ---------------- 13: inside – chain and rollers ----------------
  {
    const S = camState([2.6, ny(2.6) - 0.58, 1.62], [3.0, ny(3.0) - 0.52, 0.55], 44);
    const tl = timeline(S, [
      { at: 0, dur: 5.5, ease: 'sine.inOut', to: camTo([5.6, ny(5.6) - 0.55, 1.55], [6.1, ny(6.1) - 0.48, 0.55], 44) },
      { at: 5.5, dur: 4.5, ease: 'power1.inOut', to: camTo([9.35, 3.86, 1.55], [10.35, 4.0, 0.5], 46) },
    ]);
    let jPin = null, iR = null;
    const hideNear = () => { esc.trussSides[1].visible = false; esc.cladding[1].visible = false; esc.soffit.visible = false; env.nearBlock.visible = false; env.pitWallR.visible = false; };
    scenes.push({
      apply(lt, t) {
        tl.seek(clamp(lt, 0, 10)); cam(S); hideNear();
        if (jPin === null) {
          const D = Dat(T0(13) + 2.2); const s = esc.carryS(3.55);
          jPin = Math.round((s - D) / G.chainPitch);
          iR = stepAt(5.6, T0(13) + 6.0);
        }
        env.setShadowFocus(V(S.tx, S.ty, 0.5), 2.0);
      },
      anchors: {
        chainLink: () => { const p = esc.L.at(esc.D + jPin * G.chainPitch); return V(p.x, p.y, 0.585 + 0.019); },
        roller: () => { const p = pose(iR); return V(p.x, p.y, 0.656); },
      },
      labelOpts: { chainLink: { side: 'left', dy: -330 }, roller: { side: 'right', dy: 300, dx: 80 } },
    });
  }

  // ---------------- 14: the skirt safety switch ----------------
  {
    const xsn = esc.xSensor;
    const s0 = esc.sensors[0];
    const S = { bulge: 0, see: 0, open: 0, ...camState([xsn - 0.62, s0.y + 0.85, 1.10], [xsn + 0.04, s0.y + 0.10, 0.46], 42) };
    const tl = timeline(S, [
      { at: 0, dur: 6, ease: 'sine.inOut', to: camTo([xsn - 0.45, s0.y + 0.66, 0.95], [xsn + 0.03, s0.y + 0.08, 0.48], 38) },
      { at: 6, dur: 4, ease: 'sine.inOut', to: camTo([xsn - 0.36, s0.y + 0.55, 0.88], [xsn + 0.02, s0.y + 0.05, 0.50], 35) },
      { at: 2.6, dur: 0.8, to: { see: 1 } },
      { at: 5.6, dur: 1.8, ease: 'power2.in', to: { bulge: 1 } },
      { at: 7.3, dur: 0.15, ease: 'none', to: { open: 1 } },
    ]);
    scenes.push({
      apply(lt) {
        tl.seek(clamp(lt, 0, 10)); cam(S);
        esc.trussSides[1].visible = false; esc.cladding[1].visible = false; esc.soffit.visible = false; env.nearBlock.visible = false;
        esc.deck[3].visible = false; esc.deck[4].visible = false; esc.deck[5].visible = false; esc.glass[1].visible = false; esc.handrail[1].visible = false;
        const amp = 0.007 * S.bulge;
        esc.skirtUniforms.uBulgeX.value = xsn; esc.skirtUniforms.uBulgeY.value = s0.y; esc.skirtUniforms.uBulgeAmp.value = amp;
        s0.plunger.position.z = amp; s0.cap.position.z = amp;
        setProp(s0.body.material, 'transparent', S.see > 0); s0.body.material.opacity = 1 - 0.65 * S.see; s0.body.material.depthWrite = S.see === 0;
        s0.bridge.position.y = 0.006 * S.open;
        // trapped hem at the gap, in front of the skirt
        P.cloth.visible = true;
        poseCloth(P, V(xsn - 0.04, s0.y + 0.26, 0.475), SKZ, 0.7 + 0.3 * S.bulge, 1.0, 0);
        env.setShadowFocus(V(xsn, s0.y, 0.55), 0.6);
      },
      anchors: { sensor: () => V(xsn + 0.01, s0.y + 0.01, 0.566) },
      labelOpts: { sensor: { side: 'right', dy: 300, dx: 60 } },
      overlay(lt, ov, a) { ov.tag('வளைவு காட்சிக்காக மிகைப்படுத்தப்பட்டது', W / 2, H - 150, a * smooth(5.8, 6.3, lt), { size: 28, align: 'center' }); },
    });
  }

  // ---------------- 15: signal -> controller -> motor off -> brake -> controlled stop ----------------
  {
    const s0 = esc.sensors[0];
    const cab = esc.cabinet.position, drum = esc.brakeDrum.position;
    const curve = esc.cableCurve;
    const S = { sig: 0, relay: 0, brake: 0, flow: 0, ...camState([esc.xSensor - 0.3, s0.y + 0.1, 0.86], [esc.xSensor, s0.y, 0.55], 34) };
    const cp = (u) => curve.getPoint(u);
    const tl = timeline(S, [
      { at: 0.9, dur: 1.4, ease: 'power1.in', to: { sig: 1 } },
      { at: 0.9, dur: 0.8, ease: 'power1.inOut', to: camTo([cp(0.35).x - 0.3, cp(0.35).y + 0.45, 1.6], [cp(0.45).x, cp(0.45).y, 0.6], 40) },
      { at: 1.7, dur: 1.0, ease: 'power2.inOut', to: camTo([cab.x - 0.15, cab.y + 0.15, cab.z + 0.85], [cab.x, cab.y, cab.z], 38) },
      { at: 2.2, dur: 0.15, ease: 'none', to: { relay: 1 } },
      { at: 3.0, dur: 0.8, ease: 'power2.inOut', to: camTo([drum.x - 0.45, drum.y + 0.22, drum.z + 0.75], [drum.x, drum.y, drum.z - 0.05], 38) },
      { at: 3.6, dur: 0.25, ease: 'power2.in', to: { brake: 1 } },
      { at: 6.0, dur: 4.0, ease: 'power2.inOut', to: camTo([7.4, 5.6, 2.6], [6.2, 3.7, 0.0], 46) },
      { at: 0.2, dur: 9.0, ease: 'none', to: { flow: 4 } },
    ]);
    scenes.push({
      apply(lt) {
        tl.seek(clamp(lt, 0, 10)); cam(S);
        esc.trussSides[1].visible = false; esc.cladding[1].visible = false; esc.soffit.visible = false; env.nearBlock.visible = false; env.pitWallR.visible = false;
        s0.bridge.position.y = 0.006; setProp(s0.body.material, 'transparent', true); s0.body.material.opacity = 0.3; s0.body.material.depthWrite = false;
        esc.cabinetDoor.visible = false;
        esc.cableGlow.visible = S.sig > 0 && S.sig < 1;
        esc.setSignal(S.sig, 0.14);
        const r = esc.relays[0];
        r.armature.position.y = 0.008 * S.relay;
        r.led.material.emissive.setHex(S.relay > 0.5 ? 0x000000 : 0x22ff44);
        M.ledRed.emissiveIntensity = S.relay > 0.5 ? 2.0 : 0;
        esc.setBrake(S.brake);
        env.setShadowFocus(V(S.tx, S.ty, S.tz), lt < 6 ? 1.0 : 5);
      },
      anchors: {},
      overlay(lt, ov, a) {
        const items = ['உணரி', 'பாதுகாப்புச் சுற்று', 'கட்டுப்பாடு', 'மோட்டார் நிறுத்தம்', 'பிரேக்'];
        const g = ov.g; g.save();
        const times = [0.6, 1.2, 2.2, 3.2, 3.7];
        let y = H - 520;
        items.forEach((txt, k) => {
          const al = a * smooth(times[k], times[k] + 0.35, lt) * (1 - smooth(9.2, 9.7, lt));
          ov.tag((k ? '↓  ' : '') + txt, 60, y + k * 78, al, { size: 30, bg: k === items.length - 1 ? 'rgba(120,40,20,0.7)' : 'rgba(12,14,18,0.6)' });
        });
        g.restore();
      },
    });
  }

  // ---------------- 16: layers of protection (section at the switch) ----------------
  {
    const xc = esc.xSensor - 0.06;
    const S = { l1: 0, l2: 0, l3: 0, l4: 0, ...camState([xc - 0.62, ny(xc) + 0.18, 0.12], [xc + 0.05, ny(xc) - 0.08, 0.48], 40) };
    const tl = timeline(S, [
      { at: 0, dur: 10, ease: 'sine.inOut', to: camTo([xc - 0.46, ny(xc) + 0.12, 0.22], [xc + 0.06, ny(xc) - 0.08, 0.5], 36) },
      { at: 1.5, dur: 0.6, to: { l1: 1 } }, { at: 3.3, dur: 0.6, to: { l2: 1 } }, { at: 4.9, dur: 0.6, to: { l3: 1 } }, { at: 7.1, dur: 0.6, to: { l4: 1 } },
    ]);
    const s0 = esc.sensors[0];
    scenes.push({
      apply(lt) {
        tl.seek(clamp(lt, 0, 10)); cam(S);
        clip.normal.set(1, 0, 0); clip.constant = -xc;
        esc.setBristleWindow(xc - 0.05, xc + 0.5, 0.0011, 4);
        const tt = esc.treadTopAt(xc + 0.03);
        const pulse = (v, t0) => v * (0.75 + 0.25 * Math.cos((lt - t0) * 4));
        // 1 gap: vertical glowing slit
        P.gapLine.visible = S.l1 > 0; P.gapLine.material.opacity = pulse(S.l1, 1.5) * 0.9;
        P.gapLine.position.set(xc + 0.02, tt - 0.12, SKZ - 0.002); P.gapLine.rotation.set(0, 0, Math.PI / 2); P.gapLine.scale.set(0.24, 1, 1);
        // 2 rigid skirt
        placeGlow(P.glowB, V(xc + 0.15, ny(xc) + 0.05, SKZ - 0.0012), V(0, 0, -1), 0.5, 0.42, pulse(S.l2, 3.3) * 0.55);
        // 3 brush
        placeGlow(P.glowC, V(xc + 0.12, by(xc + 0.12), SKZ - 0.04), V(0, 1, 0), 0.3, 0.09, pulse(S.l3, 4.9) * 0.7);
        // 4 switch
        s0.body.material.emissive?.setHex(0x000000);
        placeGlow(P.glowD, V(esc.xSensor, s0.y, 0.548), V(-1, 0.2, 0), 0.16, 0.12, pulse(S.l4, 7.1) * 0.9);
        env.setShadowFocus(V(xc, ny(xc), 0.45), 0.7);
      },
      anchors: {
        layerBrush: () => V(xc + 0.10, by(xc + 0.10), SKZ - 0.06),
        layerSensor: () => V(esc.xSensor - 0.03, s0.y, 0.55),
      },
      labelOpts: { layerBrush: { side: 'left', dy: -330 }, layerSensor: { side: 'right', dy: 280, dx: 40 } },
      overlay(lt, ov, a) {
        const items = ['சிறிய, சீரான இடைவெளி', 'உறுதியான பலகை', 'விலக்கும் பிரஷ்', 'நிறுத்தும் உணரி'];
        const times = [1.5, 3.3, 4.9, 7.1];
        items.forEach((txt, k) => ov.tag(`${k + 1}   ${txt}`, 60, H - 470 + k * 78, a * smooth(times[k], times[k] + 0.4, lt), { size: 30 }));
      },
    });
  }

  // ---------------- 17: orbit around the whole machine ----------------
  {
    const path = new THREE.CatmullRomCurve3([V(-6.2, 2.4, -3.6), V(-3.4, 3.0, 4.2), V(2.2, 3.4, 4.7), V(6.6, 5.2, 4.5), V(11.6, 7.6, 3.6), V(12.4, 8.6, -1.6)], false, 'centripetal');
    const look = new THREE.CatmullRomCurve3([V(2.0, 1.1, 0), V(2.4, 1.5, 0), V(3.4, 1.7, 0), V(6.6, 3.2, 0), V(7.4, 3.6, 0), V(5.6, 2.8, 0)], false, 'centripetal');
    const S = { u: 0 };
    const tl = timeline(S, [{ at: 0, dur: 10, ease: 'sine.inOut', to: { u: 1 } }]);
    const pulses = [['steps', 2.0], ['chain', 2.7], ['rollers', 3.3], ['skirt', 4.0], ['brush', 4.6], ['sensor', 5.2]];
    scenes.push({
      apply(lt) {
        tl.seek(clamp(lt, 0, 10));
        const pp = path.getPoint(S.u), tt = look.getPoint(S.u);
        camera.position.copy(pp); camera.lookAt(tt); camera.userData.focusDist = pp.distanceTo(tt); camera.fov = 54; camera.updateProjectionMatrix();
        setProp(M.cladding, 'transparent', true); M.cladding.opacity = 0.16; M.cladding.depthWrite = false;
        env.nearBlock.visible = false; env.pitWallR.visible = false; esc.trussSides[1].visible = false;
        const em = (name) => { const p = pulses.find((q) => q[0] === name)[1]; return Math.max(0, 1 - Math.abs(lt - p - 0.3) / 0.45) * 0.35; };
        const col = (m, v) => m.emissive.setRGB(v, v * 0.75, v * 0.3);
        col(M.stepAlu, em('steps')); col(M.chain, em('chain')); col(M.rollerTyre, em('rollers'));
        col(esc.skirtMatR, em('skirt')); col(M.stainless, em('skirt')); col(esc.holderMat, em('brush')); col(M.plasticGrey, em('sensor') * 2);
        env.setShadowFocus(V(4.5, 2, 0), 9);
      },
      anchors: {},
    });
  }

  // ---------------- 18: conclusion ----------------
  {
    const x = 0.25;
    const S = { ...camState([0.06, by(0.06) + 0.05, 0.395], [0.26, by(0.26) - 0.005, 0.47], 32), y: 0 };
    const tl = timeline(S, [
      { at: 0, dur: 8.2, ease: 'power2.inOut', to: camTo([-5.0, 1.62, 0.85], [1.6, 1.05, 0.15], 44) },
      { at: 8.2, dur: 1.8, ease: 'sine.out', to: camTo([-5.15, 1.62, 0.86], [1.6, 1.07, 0.15], 44) },
      { at: 6.0, dur: 1.2, to: { y: 1 } },
    ]);
    scenes.push({
      apply(lt) {
        tl.seek(clamp(lt, 0, 10)); cam(S);
        if (lt < 4.0) esc.setBristleWindow(x - 0.35, x + 0.35, 0.0010, 5);
        const v = S.y * (0.5 + 0.5 * Math.sin(lt * 3.2)) * 0.6; M.yellow.emissive.setRGB(v, v * 0.7, 0);
        env.setShadowFocus(V(S.tx, S.ty, S.tz), lt < 3 ? 0.8 : 6);
      },
      anchors: {},
      overlay(lt, ov, a) {
        const ta = smooth(8.0, 8.7, lt);
        ov.title([{ text: 'பிரஷ் = சிறிய', size: 60 }, { text: 'பொறியியல் பாதுகாப்பு', size: 72, color: '#ffd24a' }], ta * a, 300);
        ov.tag('மஞ்சள் கோட்டுக்குள் நில்லுங்கள்', W / 2, H - 170, ta * a, { size: 34, align: 'center' });
      },
    });
  }

  return scenes;
}
