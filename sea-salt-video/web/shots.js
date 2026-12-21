import * as THREE from 'three';
import { clamp, smooth, ease, lerp, range } from './lib/util.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const lookFrom = (cam, p, t) => { cam.position.copy(p); cam.lookAt(t); };
const mixV = (a, b, k) => a.clone().lerp(b, k);

export const CHAPTERS = {
  q: [1, 'கேள்வி'], rain: [2, 'மழையும் பாறையும்'], river: [3, 'ஆறுகள்'], deep: [4, 'கடலுக்கு அடியில்'],
  chem: [5, 'உப்பின் வேதியியல்'], evap: [6, 'ஆவியாதல்'], bal: [7, 'சமநிலை'], end: [8, 'முடிவுரை'],
};

// sea + sky presets
const DAY = (W) => { W.setSun(14, 172, { sunI: 3.2 }); W.setClouds(0.36); W.setSea({ L: 48, steep: 0.62, wind: 75, scatter: 0x0c5560, deep: 0x00070f, spec: 30 }); };

export const SHOTS = [
  // 1 ─ opening
  {
    world: 'ocean', ch: 'q', exposure: 0.5,
    apply(W, T, D) {
      W.hideAll(); DAY(W);
      const z = 30 - T * 1.6; const bob = Math.sin(T * 0.9) * 0.25;
      lookFrom(W.camera, V(0, 2.4 + bob, z), V(Math.sin(T * 0.15) * 6, 2.0, z - 60));
      W.camera.rotateZ(Math.sin(T * 0.7) * 0.012);
    },
    ui: (S) => [
      { cls: 'title', at: 0.25, until: S.D - 0.6, html: `<h1>கடல் நீர் ஏன்<br><span class="hl">உப்பாக</span> இருக்கிறது?</h1><div class="tagline">கல்வி நோக்கத்திற்கான முப்பரிமாண மாதிரி</div>` },
    ],
  },
  // 2 ─ 35 g per litre
  {
    world: 'ocean', ch: 'q', exposure: 0.5, honest: 'சராசரி அளவு — இடத்துக்கு இடம் சிறிது மாறுபடும்',
    apply(W, T, D, S) {
      W.hideAll(); W.P.rockGroup.visible = true;
      W.setSun(22, 150, { sunI: 3.4 }); W.setClouds(0.3); W.setSea({ L: 30, steep: 0.35, wind: 80, amp: 0.55, scatter: 0x0c5560, spec: 20, foam: 0.4 });
      const k = ease(T / D); const a = lerp(0.55, 0.25, k);
      const c = V(0.02, 1.13, -5.27);
      lookFrom(W.camera, V(c.x + Math.sin(a) * 0.95, c.y + 0.32 - k * 0.05, c.z + Math.cos(a) * 0.95), V(c.x, c.y + 0.02, c.z));
      W.P.setHeap(smooth((T - S.kw('முப்பத்தஞ்சு') + 0.2) / 2.2));
    },
    ui: (S) => [
      { lbl: '1 லிட்டர் கடல் நீர்', c: 'c1', at: S.kw('லிட்டர்') - 0.2, until: S.kw('மூன்றரை') - 0.3, anchor: (W) => V(-0.08, 1.27, -5.25), side: 'left', dy: -260 },
      { lbl: '≈ 35 கிராம் உப்பு', c: 'c2', at: S.kw('முப்பத்தஞ்சு'), anchor: (W) => V(0.12, 1.1, -5.28), side: 'right', dy: 260 },
      { cls: 'card', at: S.kw('மூன்றரை') - 0.3, html: `<div class="h">எடையில் ≈ 3.5% உப்பு</div>` },
    ],
  },
  // 3 ─ 150 m salt layer
  {
    world: 'ocean', ch: 'q', exposure: 0.48, honest: 'உருவகக் காட்சி — அளவு ஒப்பீட்டுக்காக மட்டும்',
    apply(W, T, D, S) {
      W.hideAll(); W.P.dio.visible = true;
      W.setSun(30, 135, { sunI: 3.4 }); W.setClouds(0.32); W.setSea({ L: 60, steep: 0.5, wind: 60, scatter: 0x0c5560, spec: 30 });
      const k = ease(T / D); const a = lerp(0.75, 0.5, k); const R = lerp(980, 860, k);
      const c = V(0, 60, -1400);
      lookFrom(W.camera, V(c.x + Math.sin(a) * R, lerp(330, 380, k), c.z + Math.cos(a) * R), V(c.x + 10, 55, c.z));
      W.P.setSaltLayer(ease((T - S.kw('பரப்பினா') + 0.3) / 3.5));
    },
    ui: (S) => [
      { lbl: 'உப்புப் படலம்: 150+ மீட்டர்', c: 'c2', at: S.kw('நூத்தம்பது') - 0.2, anchor: (W) => V(-75, 177, -1400 + 210), side: 'left', dy: -240 },
      { lbl: '≈ 40 மாடிக் கட்டிட உயரம்', c: 'c1', at: S.kw('உயரமா') - 0.2, anchor: (W) => V(135, 178, -1400), side: 'right', dy: -300 },
    ],
  },
  // 4 ─ where does it come from?
  {
    world: 'ocean', ch: 'q', exposure: 0.5,
    apply(W, T, D) {
      W.hideAll(); W.setSun(10, 190, { turbidity: 5, sunI: 3, sunColor: 0xffe2c0 }); W.setClouds(0.45); W.setSea({ L: 55, steep: 0.6, wind: 40, scatter: 0x0b4a52 });
      const k = ease(T / D);
      lookFrom(W.camera, V(0, lerp(3, 140, k), lerp(0, -120, k)), V(0, lerp(2, 160, k), -600));
    },
    ui: (S) => [
      { cls: 'card', at: S.kw('எங்கிருந்து') - 0.4, html: `<div class="h">இந்த உப்பு<br>எங்கிருந்து வருகிறது?</div>` },
      { cls: 'card low', at: S.kw('ஸ்டெப்') - 0.3, html: `<div class="s" style="margin:0">படிப்படியாகப் பார்ப்போம்</div>` },
    ],
  },
  // 5 ─ rain dissolves CO2
  {
    world: 'land', ch: 'rain', exposure: 0.85, honest: 'உருவகக் காட்சி — மெதுவாக்கப்பட்டு, பெரிதாகக் காட்டப்பட்டுள்ளது', env: 'storm',
    apply(W, T, D, S) { stormDrops(W, T, D, S, 0, S.kw('கரைச்சுக்குது') - 1.6); },
    ui: (S) => [
      { lbl: 'மழைத் துளி', c: 'c1', at: S.kw('துளிகள்') - 0.2, anchor: (W) => W.P.drops[0].getWorldPosition(new THREE.Vector3()), side: 'left', dy: -330 },
      { lbl: 'கார்பன் டை ஆக்சைடு', sub: 'CO₂', c: 'c4', at: S.kw('கார்பன்') - 0.2, anchor: (W) => W.P.mols[1].getWorldPosition(new THREE.Vector3()), side: 'right', dy: 330 },
    ],
  },
  // 6 ─ carbonic acid
  {
    world: 'land', ch: 'rain', exposure: 0.85, honest: 'உருவகக் காட்சி — மெதுவாக்கப்பட்டு, பெரிதாகக் காட்டப்பட்டுள்ளது', env: 'storm',
    apply(W, T, D, S) { stormDrops(W, T + 7, D, S, 1, -10, smooth((T - S.kw('கார்பானிக்') + 0.3) / 1.5), T / D); },
    ui: (S) => [
      { cls: 'card', at: S.kw('கார்பானிக்') - 0.4, html: `<div class="f">CO₂ + H₂O → <b>H₂CO₃</b></div><div class="s">லேசான கார்பானிக் அமிலம்</div>` },
      { lbl: 'பாறைகளைக் கரைக்கும் தன்மை', c: 'c2', at: S.kw('பாறைகளையே') - 0.2, anchor: (W) => W.P.drops[2].getWorldPosition(new THREE.Vector3()), side: 'left', dy: 260 },
    ],
  },
  // 7 ─ weathering over mountains
  {
    world: 'land', ch: 'rain', exposure: 0.8, honest: 'காலம் வேகப்படுத்தப்பட்டது — உண்மையில் ஆயிரக்கணக்கான ஆண்டுகள்', env: 'storm',
    apply(W, T, D) {
      storm(W); W.P.rain.obj.visible = true; W.P.rain.mat.uniforms.uOpacity.value = 0.3;
      const k = ease(T / D);
      lookFrom(W.camera, V(lerp(-520, -330, k), lerp(760, 560, k), lerp(380, -150, k)), V(-170, lerp(330, 300, k), -950));
    },
    ui: (S) => [
      { lbl: 'மலைப் பாறைகள்', c: 'c2', at: S.kw('மலைகள்') - 0.2, anchor: (W) => peak(W), side: 'left', dy: -250 },
      { cls: 'card low', at: S.kw('அரிப்புன்னு') - 0.6, html: `<div class="h">பாறை அரிப்பு</div><div class="s">Weathering</div>` },
    ],
  },
  // 8 ─ ions released from the rock
  {
    world: 'land', ch: 'rain', exposure: 0.85, honest: 'உருவகக் காட்சி — அயனிகள் பெரிதாகக் காட்டப்பட்டுள்ளன', env: 'storm2',
    apply(W, T, D, S) {
      storm(W); W.setFog(0x8d969f, 0.0045);
      const P = W.P; P.rain.obj.visible = true; P.rain.mat.uniforms.uOpacity.value = 0.32; P.ionG.visible = true;
      const k = ease(T / D); const b = P.bpos;
      const dir = new THREE.Vector3(0.35, 0, 1).normalize();
      lookFrom(W.camera, b.clone().addScaledVector(dir, lerp(10.5, 8, k)).add(V(lerp(-1.2, 0.6, k), lerp(3.4, 2.8, k), 0)), b.clone().add(V(0, 1.6, 0)));
      const t0 = S.kw('மினரல்கள்') - 0.4;
      P.ions.forEach((ion, i) => {
        const e = clamp((T - t0 - ion.userData.t0 * 3.2) / 4.5);
        const st = ion.userData.start; const d = ion.userData.dir;
        ion.position.copy(st).addScaledVector(d, 0.25 + e * 1.6).add(V(0, 0.25 - e * e * 2.6 + Math.sin(e * 6 + i) * 0.1, 0));
        ion.setOpacity(e > 0 ? Math.min(1, e * 6) * (1 - smooth((e - 0.85) / 0.15)) : 0);
      });
      P.splashes.forEach((s, i) => { s.visible = true; const ph = ((T * 2.2 + s.userData.o * 7) % 1); s.position.copy(s.userData.p).add(V(0, 0.05 + ph * 0.12, 0)); s.scale.setScalar(0.08 + ph * 0.25); s.material.opacity = (1 - ph) * 0.55; });
    },
    ui: (S) => [
      { lbl: 'பாறையில் உள்ள தாதுக்கள்', c: 'c2', at: 0.4, anchor: (W) => W.P.bpos.clone().add(V(0, 2.4, 0)), side: 'left', dy: -300 },
      { lbl: 'அயனிகள்', sub: 'Na⁺ · Ca²⁺ · Mg²⁺ · K⁺', c: 'c5', at: S.kw('அயனிகளா') - 0.2, anchor: (W) => W.P.ions[2].position, side: 'right', dy: 280 },
    ],
  },
  // 9 ─ rivers carry ions
  {
    world: 'land', ch: 'river', exposure: 0.5, honest: 'உருவகக் காட்சி — அயனிகள் பெரிதாகக் காட்டப்பட்டுள்ளன', env: 'clear',
    apply(W, T, D, S) {
      clear(W); const P = W.P; P.riverIons.visible = true; P.updateRiverIons(T + 30, 0.9);
      const s = lerp(0.42, 0.86, T / D); const p = P.path.getPointAt(s); const tg = P.path.getTangentAt(s);
      const ahead = P.path.getPointAt(Math.min(1, s + 0.08));
      const cam = p.clone().addScaledVector(tg, -60).add(V(0, Math.max(P.bedAt(s), 0) + 70, 0));
      lookFrom(W.camera, cam, ahead.clone().setY(Math.max(P.bedAt(s + 0.08), 0)));
    },
    ui: (S) => [
      { lbl: 'ஆறு', sub: 'கரைந்த அயனிகளுடன்', c: 'c3', at: S.kw('ஆறுகளும்') - 0.2, until: S.kw('நானூறு') + 0.2, anchor: (W) => { const s = lerp(0.42, 0.86, S.T / S.D) + 0.035; const p = W.P.path.getPointAt(Math.min(1, s)); return p.setY(Math.max(W.P.bedAt(s), 0) + 1); }, side: 'left', dy: 250 },
      { cls: 'card', at: S.kw('நானூறு') - 0.4, html: `<div class="h">ஆண்டுக்கு ≈ 400 கோடி டன்</div><div class="s">கரைந்த உப்புகள் கடலுக்குச் செல்கின்றன</div>` },
    ],
  },
  // 10 ─ why river water is not salty (split comparison)
  {
    world: 'split', ch: 'river', exposure: 0.5,
    top: { world: 'land', env: 'clear', apply(W, T, D) { clear(W); W.P.riverIons.visible = true; W.P.updateRiverIons(T + 50, 0.16, 0.55, 0.8); const s = 0.62 + T * 0.004; const p = W.P.path.getPointAt(s); const tg = W.P.path.getTangentAt(s); lookFrom(W.camera, p.clone().addScaledVector(tg, -18).add(V(4, W.P.bedAt(s) + 6, 0)), W.P.path.getPointAt(s + 0.03).setY(W.P.bedAt(s + 0.03) + 1)); } },
    bottom: { world: 'ocean', env: 'day', apply(W, T, D) { W.hideAll(); DAY(W); const z = -T * 1.2; lookFrom(W.camera, V(0, 3.2, z), V(0, 1.5, z - 60)); } },
    ui: (S) => [
      { cls: 'split-line', at: 0 },
      { cls: 'split-tag river', at: S.kw('ஆத்துல') - 0.3, html: `<span class="k">ஆறு</span>உப்பு மிகக் குறைவு<br>நீர் ஓடிக்கொண்டே இருக்கிறது` },
      { cls: 'split-tag sea', at: S.kw('தங்கறதில்ல') - 1.2, html: `<span class="k">கடல்</span>உப்பு சேர்ந்து தங்குகிறது` },
    ],
  },
  // 11 ─ hydrothermal vents
  {
    world: 'deep', ch: 'deep', exposure: 1.0, honest: 'எளிமைப்படுத்தப்பட்ட காட்சி',
    apply(W, T, D, S) {
      W.hideAll(); const P = W.P; P.down.visible = P.up.visible = true; W.scene.fog.density = 0.02;
      P.down.setProgress(clamp((T - S.kw('விரிசல்கள்') + 0.3) / 2.0)); P.down.setOpacity(1);
      P.up.setProgress(clamp((T - S.kw('சூடான') + 0.2) / 2.2)); P.up.setOpacity(1);
      P.fissure.forEach((f, i) => (f.material.opacity = 0.35 + 0.15 * Math.sin(T * 3 + i)));
      const k = ease(T / D);
      lookFrom(W.camera, V(lerp(-16, -9, k), lerp(26, 10, k), lerp(30, 21, k)), V(1, lerp(0, 3, k), -3));
    },
    ui: (S) => [
      { lbl: 'கடல் தரை விரிசல்', c: 'c1', at: S.kw('விரிசல்கள்') - 0.2, anchor: (W) => V(-2, W.P.fh(-2, 0) + 0.2, 0), side: 'left', dy: 300 },
      { lbl: 'வெந்நீர் ஊற்று', sub: 'Hydrothermal vent', c: 'c4', at: S.kw('வெந்நீர்') - 0.3, anchor: (W) => W.P.vents[0].top, side: 'right', dy: -300 },
    ],
  },
  // 12 ─ minerals + chloride from vents / volcanic gases
  {
    world: 'deep', ch: 'deep', exposure: 1.0, honest: 'உருவகக் காட்சி — அயனிகள் பெரிதாகக் காட்டப்பட்டுள்ளன',
    apply(W, T, D, S) {
      W.hideAll(); const P = W.P; P.minerals.visible = true; P.minerals.update(T); P.ionG.visible = true; W.scene.fog.density = 0.013;
      P.fissure.forEach((f, i) => (f.material.opacity = 0.3 + 0.15 * Math.sin(T * 3 + i)));
      const k = ease(T / D);
      lookFrom(W.camera, V(lerp(18, 26, k), lerp(8, 16, k), lerp(10, 22, k)), V(lerp(6, -10, k), lerp(8, 13, k), lerp(-8, -34, k)));
      const t0 = S.kw('எரிமலைகளோட') - 0.6;
      P.ions.forEach((ion, i) => {
        const d = ion.userData; const e = clamp((T - t0 - d.o * 2.5) / 5.5);
        const src = d.src === 0 ? P.vtop : P.vents[d.src - 1].top;
        ion.position.copy(src).add(V((d.rn[0] - 0.5) * 4 + e * 6, 1 + e * (d.src === 0 ? 26 : 12), (d.rn[1] - 0.5) * 4 + e * 4));
        ion.setOpacity(e > 0 ? Math.min(1, e * 5) * (1 - smooth((e - 0.85) / 0.15)) : 0);
      });
    },
    ui: (S) => [
      { lbl: 'கரைந்த தாதுக்கள்', c: 'c2', at: S.kw('மினரல்களைக்') - 0.2, until: S.kw('எரிமலைகளோட') + 0.6, anchor: (W) => W.P.vents[0].top.clone().add(V(1.5, 4, 0)), side: 'left', dy: -280 },
      { lbl: 'குளோரைடு அயனிகள்', sub: 'Cl⁻', c: 'c3', at: S.kw('குளோரைடையும்') - 0.3, anchor: (W) => W.P.ions[5].position, side: 'right', dy: 280 },
    ],
  },
  // 13 ─ Na+ + Cl- -> NaCl
  {
    world: 'lab', ch: 'chem', exposure: 0.9, honest: 'கடல் நீரில் இவை தனித்தனி அயனிகளாகவே கரைந்திருக்கும்; நீர் ஆவியானால் உப்புப் படிகம் உருவாகும்',
    apply(W, T, D, S) {
      W.hideAll(); const P = W.P; P.lattice.visible = true;
      const k = smooth((T - S.kw('சேர்ந்தா') + 0.6) / 3.0);
      P.setLattice(k, T); P.setCrystal(smooth((T - S.kw('சமையல்') + 0.2) / 1.2));
      P.lattice.rotation.set(0.35 * k, T * 0.25, 0);
      const a = 0.4 + T * 0.04; const R = lerp(19, 15, ease(T / D));
      lookFrom(W.camera, V(Math.sin(a) * R, 2.5, Math.cos(a) * R), V(0, 0.5, 0));
    },
    ui: (S) => [
      { lbl: 'சோடியம்', sub: 'Na⁺', c: 'c5', at: S.kw('சோடியமும்') - 0.3, until: S.kw('சேர்ந்தா') + 0.8, anchor: (W) => W.P.ions[0].getWorldPosition(new THREE.Vector3()), side: 'left', dy: -320 },
      { lbl: 'குளோரைடு', sub: 'Cl⁻', c: 'c3', at: S.kw('குளோரைடும்') - 0.3, until: S.kw('சேர்ந்தா') + 0.8, anchor: (W) => W.P.ions[63].getWorldPosition(new THREE.Vector3()), side: 'right', dy: 320 },
      { cls: 'card', at: S.kw('சோடியம் குளோரைடு') - 0.3, html: `<div class="f">Na⁺ + Cl⁻ → <b>NaCl</b></div><div class="s">சோடியம் குளோரைடு = சமையல் உப்பு</div>` },
    ],
  },
  // 14 ─ share of ions
  {
    world: 'lab', ch: 'chem', exposure: 0.9, honest: 'கரைந்த அயனிகளின் எண்ணிக்கை அடிப்படையில்',
    apply(W, T, D, S) {
      W.hideAll(); const P = W.P; P.ring.visible = true; P.setRing(clamp((T - 0.2) / 2.2));
      P.ring.rotation.set(-0.25 + Math.sin(T * 0.3) * 0.05, Math.sin(T * 0.4) * 0.15, 0);
      lookFrom(W.camera, V(0, 0.6, 19 - T * 0.12), V(0, 0.4, 0));
    },
    ui: (S) => [
      { cls: 'ringc', at: S.kw('தொண்ணூறு') - 0.3, html: `<div class="v">90%+</div><div class="s">Na⁺ + Cl⁻</div>` },
      { lbl: 'குளோரைடு Cl⁻', sub: '≈ 49%', c: 'c3', at: 0.8, anchor: (W) => W.P.ringAnchor(0, 3.9), side: 'right', dy: -300 },
      { lbl: 'சோடியம் Na⁺', sub: '≈ 42%', c: 'c5', at: 1.4, anchor: (W) => W.P.ringAnchor(1, 3.9), side: 'left', dy: 330 },
      { cls: 'other', at: S.kw('மீதி') - 0.3, html: `மற்றவை ≈ 9%: Mg²⁺ · SO₄²⁻ · Ca²⁺ · K⁺` },
    ],
  },
  // 15 ─ evaporation
  {
    world: 'ocean', ch: 'evap', exposure: 0.45, honest: 'உருவகக் காட்சி — உப்புத் துகள்கள் பெரிதாகக் காட்டப்பட்டுள்ளன',
    apply(W, T, D, S) {
      W.hideAll(); const P = W.P; P.vapour.visible = true; P.grains.visible = true;
      W.setSun(38, 168, { sunI: 3.8 }); W.setClouds(0.25); W.setSea({ L: 26, steep: 0.4, wind: 70, amp: 0.7, scatter: 0x0e6068, spec: 35, foam: 0.3 });
      P.vapour.update(T + 20, smooth(T / 1.5)); P.updateGrains(T, 0.7);
      const k = ease(T / D);
      lookFrom(W.camera, V(0, lerp(1.6, 2.6, k), 4), V(0, lerp(1.2, 9, k), -26));
    },
    ui: (S) => [
      { cls: 'card', at: 0.3, until: S.kw('சூரிய') + 1.0, html: `<div class="h">ஆவியாதல்</div><div class="s">Evaporation</div>` },
      { lbl: 'நீர் மட்டும் ஆவியாகிறது', sub: 'H₂O ↑', c: 'c1', at: S.kw('ஆவியாகி') - 0.2, anchor: (W) => V(-3, 9, -30), side: 'left', dy: -250 },
      { lbl: 'உப்பு கடலிலேயே தங்குகிறது', c: 'c2', at: S.kw('ஆவியாகாது') - 0.8, anchor: (W) => W.P.grains.children[3].position, side: 'right', dy: 260 },
    ],
  },
  // 16 ─ the cycle repeats
  {
    world: 'ocean', ch: 'evap', exposure: 0.48, honest: 'காலம் வேகப்படுத்தப்பட்டது',
    apply(W, T, D, S) {
      W.hideAll(); const P = W.P; P.vapour.visible = true; P.growCloud.visible = P.cloud2.visible = true; P.shaft.visible = true; P.island.visible = true;
      W.setSun(30, 160, { sunI: 3.4 }); W.setClouds(0.3); W.setSea({ L: 50, steep: 0.55, wind: 60, scatter: 0x0c5560 });
      P.vapour.update(T + 27, 1 - smooth((T - 2) / 3));
      const g = smooth(T / 4); P.growCloud.scale.setScalar(0.4 + g * 0.6); P.growCloud.setOpacity(g); P.cloud2.setOpacity(smooth((T - 1) / 4));
      P.shaft.material.opacity = 0.55 * smooth((T - S.kw('மழையா') + 0.3) / 2); P.shaft.lookAt(W.camera.position.x, P.shaft.position.y, W.camera.position.z);
      const k = ease(T / D);
      lookFrom(W.camera, V(0, lerp(18, 240, k), lerp(10, 300, k)), V(lerp(0, 150, k), lerp(60, 260, k), -2500));
    },
    ui: (S) => [
      { cls: 'chain', at: 0.3, html: chain(), step: (el, T) => { const on = [0, S.kw('மேகமா'), S.kw('மழையா'), S.kw('மினரல்களைக்'), S.kw('மினரல்களைக்') + 0.6, S.kw('கடலுக்குக்')]; el.querySelectorAll('.st').forEach((s, i) => s.classList.toggle('on', T >= on[i] - 0.2)); } },
    ],
  },
  // 17 ─ balance: some salt is buried in sediments
  {
    world: 'deep', ch: 'bal', exposure: 1.05, honest: 'எளிமைப்படுத்தப்பட்ட காட்சி',
    apply(W, T, D, S) {
      W.hideAll(); const P = W.P; P.cut.visible = true; P.settle.update(T + 10); W.scene.fog.density = 0.012;
      P.cutArrow.setProgress(clamp((T - S.kw('சேர்ற') + 0.3) / 1.6)); P.cutArrow.setOpacity(1);
      const c = P.cut.position; const a = 0.7 + T * 0.035;
      lookFrom(W.camera, V(c.x + Math.sin(a) * 28, c.y + 10, c.z + Math.cos(a) * 28), V(c.x, c.y - 2, c.z));
    },
    ui: (S) => [
      { cls: 'balance', at: S.kw('சேர்ற') - 0.3, html: `<div class="bx in">கடலுக்குச்<br>சேரும் உப்பு</div><div class="eq">≈</div><div class="bx out">படிவுகளில்<br>சிக்கும் உப்பு</div>` },
      { cls: 'gauge', at: S.kw('உப்புத்தன்மை') - 0.3, html: `<div class="t">கடலின் உப்புத்தன்மை</div><div class="v">≈ 3.5%</div><div class="t">நீண்ட காலமாக ஏறக்குறைய நிலையானது</div>${flatChart()}` },
      { lbl: 'கடல் தரைப் படிவுகள்', c: 'c2', at: S.kw('படிஞ்சு') - 0.2, anchor: (W) => W.P.cut.position.clone().add(V(0, -3.5, 7.5)), side: 'left', dy: 230 },
    ],
  },
  // 18 ─ conclusion
  {
    world: 'ocean', ch: 'end', exposure: 0.66,
    apply(W, T, D) {
      W.hideAll(); W.setSun(2.6, 182, { turbidity: 8, rayleigh: 2.2, mie: 0.006, sunI: 2.2, sunColor: 0xffb070, hemi: 0.5 });
      W.setClouds(0.42, { lit: [2.0, 1.25, 0.7], shadow: [0.35, 0.28, 0.32] }); W.setSea({ L: 55, steep: 0.6, wind: 70, scatter: 0x0a3a40, spec: 60 });
      const k = ease(T / D);
      lookFrom(W.camera, V(0, lerp(5, 34, k), lerp(0, 40, k)), V(0, lerp(4, 22, k), -700));
    },
    ui: (S) => [
      { cls: 'recap', at: 0.3, until: S.kw('அடுத்த') - 0.2, html: `<div class="hd">சுருக்கமாக</div><ol>
        <li>மழை நீர், கார்பன் டை ஆக்சைடைக் கரைக்கிறது</li><li>பாறைகள் அரிக்கப்பட்டு அயனிகள் வெளியாகின்றன</li>
        <li>ஆறுகள் அவற்றைக் கடலுக்குக் கொண்டு செல்கின்றன</li><li>கடலடி வெந்நீர் ஊற்றுகளும் சேர்க்கின்றன</li><li>நீர் ஆவியாகிறது; உப்பு தங்குகிறது</li></ol>` },
      { cls: 'endt', at: S.kw('அடுத்த') - 0.1, html: `<h2>கடல் உப்பு =<br><span class="hl">பூமியின் நீண்ட கதை</span></h2>` },
      { cls: 'safety', at: S.kw('அடுத்த') + 1.2, html: `கடல் நீரைக் குடிக்காதீர்கள் —<br>அது உடலின் நீர்ச்சத்தைக் குறைக்கும்` },
    ],
  },
];

// ───────── helpers used by several shots
function storm(W) {
  W.hideAll();
  W.setSun(9, 210, { turbidity: 12, rayleigh: 3.5, mie: 0.02, sunI: 0.9, hemi: 1.0, hemiSky: 0x9aa6b4, spec: 4 });
  W.setClouds(0.97, { lit: [0.75, 0.78, 0.82], shadow: [0.2, 0.22, 0.25] });
  W.setFog(0x7d868f, 0.0016);
  W.P.terrainMat.color.setScalar(0.72);
}
function clear(W) {
  W.hideAll();
  W.setSun(30, 145, { sunI: 3.2, hemi: 0.8, spec: 30 });
  W.setClouds(0.45); W.setFog(0xb8c6d4, 0.00028); W.P.terrainMat.color.setScalar(1);
}
function stormDrops(W, T, D, S, phase, tAbsorb, acid = 0, pan = 0) {
  storm(W); const P = W.P;
  P.rain.obj.visible = true; P.rain.mat.uniforms.uOpacity.value = 0.22; P.dropG.visible = true;
  const cam = V(-150, 330, 260 - T * 0.4); const tgt = V(-150, lerp(315, 290, pan * pan), -600);
  lookFrom(W.camera, cam, tgt);
  const fwd = tgt.clone().sub(cam).normalize(); const right = new THREE.Vector3().crossVectors(fwd, V(0, 1, 0)).normalize();
  const base = cam.clone().addScaledVector(fwd, 2.6);
  P.drops.forEach((d, i) => {
    const u = d.userData; const y = 1.2 - ((T * u.sp + u.ph) % 1) * 2.6;
    d.position.copy(base).addScaledVector(right, u.x).add(V(0, y, 0)).addScaledVector(fwd, u.z);
    d.material.uniforms.uAcid.value = acid;
  });
  P.mols.forEach((m, i) => {
    const u = m.userData; const d = P.drops[u.target];
    const free = base.clone().addScaledVector(right, Math.sin(u.a + T * 0.3) * 1.1).add(V(Math.cos(u.b * 6 + T * 0.4) * 0.2, Math.sin(u.c * 6 + T * 0.5) * 1.0, 0)).addScaledVector(fwd, -u.b * 2);
    const k = phase ? 1 : smooth((T - tAbsorb - u.c * 1.2) / 1.4);
    m.position.copy(free).lerp(d.position, k); m.scale.setScalar(lerp(1, 0.55, k));
    m.rotation.set(T * (0.5 + u.a * 0.1), T * 0.7 + u.b * 6, u.c * 6);
  });
  P.nearCloud.position.copy(cam).addScaledVector(fwd, 40).add(V(0, 9, 0));
}
function peak(W) { const x = -150, z = -930; return V(x, W.P.height(x, z) + 10, z); }
function chain() {
  const s = ['ஆவியாதல்', 'மேகம்', 'மழை', 'பாறை அரிப்பு', 'ஆறு', 'கடல்'];
  return s.map((x, i) => `<span class="st">${x}</span>${i < s.length - 1 ? '<span class="ar">→</span>' : '<span class="ar">↺</span>'}`).join('');
}
function flatChart() {
  return `<svg width="760" height="110" viewBox="0 0 760 110"><line x1="20" y1="95" x2="740" y2="95" stroke="rgba(255,255,255,.4)" stroke-width="3"/>
    <path d="M20 52 C120 48 200 56 300 51 S500 47 600 53 S700 50 740 51" fill="none" stroke="#7fe3ff" stroke-width="6" stroke-linecap="round"/>
    <text x="20" y="22" fill="#cfe8ff" font-size="24" font-family="Noto Sans Tamil">உப்புத்தன்மை</text><text x="740" y="22" fill="#cfe8ff" font-size="24" text-anchor="end" font-family="Noto Sans Tamil">காலம் →</text></svg>`;
}
