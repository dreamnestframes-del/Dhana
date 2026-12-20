// 2D annotation layer. Arrows are computed every frame by projecting the
// component's anchor (a real point on the 3D part) through the active camera,
// so an arrow always lands on the physical component even while it moves.
import * as THREE from 'three';
import { clamp, smooth } from './util.js';

const EN = '"Inter", sans-serif';
const TA = '"Noto Sans Tamil", "Inter", sans-serif';
const v = new THREE.Vector3();

export function project(anchor, camera, anchors, W, H) {
  if (Array.isArray(anchor)) v.fromArray(anchor);
  else { const o = anchors[anchor]; if (!o) return null; o.updateWorldMatrix(true, false); o.getWorldPosition(v); }
  v.project(camera);
  if (v.z > 1) return null;
  return { x: (v.x * 0.5 + 0.5) * W, y: (-v.y * 0.5 + 0.5) * H, inView: Math.abs(v.x) < 0.98 && Math.abs(v.y) < 0.98 };
}

function roundRect(c, x, y, w, h, r) {
  c.beginPath(); c.moveTo(x + r, y); c.lineTo(x + w - r, y); c.quadraticCurveTo(x + w, y, x + w, y + r);
  c.lineTo(x + w, y + h - r); c.quadraticCurveTo(x + w, y + h, x + w - r, y + h); c.lineTo(x + r, y + h);
  c.quadraticCurveTo(x, y + h, x, y + h - r); c.lineTo(x, y + r); c.quadraticCurveTo(x, y, x + r, y); c.closePath();
}

function drawLabel(c, it, cam, anchors, W, H) {
  const p = project(it.anchor, cam, anchors, W, H);
  if (!p || !p.inView) return;
  const prog = clamp(it.p ?? 1), a = (it.a ?? 1);
  if (prog <= 0 || a <= 0) return;
  const fs = it.small ? 27 : 33;
  c.font = `600 ${fs}px ${EN}`;
  const text = it.text;
  const tw = c.measureText(text).width + (text.length - 1) * 1.5;
  const padX = 16, bh = fs + 22, bw = tw + padX * 2;
  // label box position, clamped to the safe area (Shorts UI margins)
  let bx = p.x + (it.dx ?? -260), by = p.y + (it.dy ?? -140);
  bx = clamp(bx, 48, W - 150 - bw); by = clamp(by, 220, H - 420);
  // leader line: from nearest box edge midpoint to the anchor
  const cx = bx + bw / 2, cy = by + bh / 2;
  let sx = p.x < bx ? bx : p.x > bx + bw ? bx + bw : cx;
  let sy = p.y < by ? by + bh : p.y > by + bh ? by + bh : cy;
  if (sx === cx && sy === cy) sy = by + bh;
  if (p.x >= bx && p.x <= bx + bw) { sx = clamp(p.x, bx + 10, bx + bw - 10); sy = p.y < cy ? by : by + bh; }
  const lp = smooth(prog / 0.6);
  const ex = sx + (p.x - sx) * lp, ey = sy + (p.y - sy) * lp;
  c.save();
  c.globalAlpha = a;
  c.lineCap = 'round';
  // dark under-stroke keeps the thin line readable on bright metal
  c.strokeStyle = 'rgba(0,0,0,0.45)'; c.lineWidth = 5.5;
  c.beginPath(); c.moveTo(sx, sy); c.lineTo(ex, ey); c.stroke();
  c.strokeStyle = 'rgba(248,248,244,0.96)'; c.lineWidth = 2.6;
  c.beginPath(); c.moveTo(sx, sy); c.lineTo(ex, ey); c.stroke();
  if (lp > 0.98) {
    const ang = Math.atan2(p.y - sy, p.x - sx), L = 17, Wd = 7.5;
    c.fillStyle = 'rgba(248,248,244,0.98)'; c.strokeStyle = 'rgba(0,0,0,0.45)'; c.lineWidth = 1.5;
    c.beginPath(); c.moveTo(p.x, p.y);
    c.lineTo(p.x - Math.cos(ang) * L - Math.sin(ang) * Wd, p.y - Math.sin(ang) * L + Math.cos(ang) * Wd);
    c.lineTo(p.x - Math.cos(ang) * L + Math.sin(ang) * Wd, p.y - Math.sin(ang) * L - Math.cos(ang) * Wd);
    c.closePath(); c.stroke(); c.fill();
  }
  // text box
  const ta = smooth((prog - 0.35) / 0.5);
  c.globalAlpha = a * ta;
  roundRect(c, bx, by, bw, bh, 8);
  c.fillStyle = 'rgba(16,18,20,0.72)'; c.fill();
  c.strokeStyle = 'rgba(255,255,255,0.32)'; c.lineWidth = 1.5; c.stroke();
  c.fillStyle = it.small ? 'rgba(236,236,232,0.95)' : '#f6f5f1';
  c.textBaseline = 'middle';
  if ('letterSpacing' in c) c.letterSpacing = '1.5px';
  c.fillText(text, bx + padX, by + bh / 2 + 1);
  if ('letterSpacing' in c) c.letterSpacing = '0px';
  // accent tick at box left
  c.fillStyle = 'rgba(214,170,60,0.95)'; c.fillRect(bx, by + 8, 4, bh - 16);
  c.restore();
}

function drawPill(c, text, x, y, a, { font = `500 30px ${TA}`, align = 'left', bg = 'rgba(14,16,18,0.66)', fg = '#efeee9', accent = null } = {}) {
  c.save(); c.globalAlpha = a; c.font = font;
  const tw = c.measureText(text).width, bh = 54, bw = tw + 36;
  const bx = align === 'center' ? x - bw / 2 : x;
  roundRect(c, bx, y, bw, bh, 27); c.fillStyle = bg; c.fill();
  if (accent) { c.fillStyle = accent; c.beginPath(); c.arc(bx + 22, y + bh / 2, 7, 0, Math.PI * 2); c.fill(); }
  c.fillStyle = fg; c.textBaseline = 'middle'; c.fillText(text, bx + (accent ? 38 : 18), y + bh / 2 + 1);
  c.restore();
}

function drawMotion(c, it, cam, anchors, W, H) {
  const p = project(it.anchor, cam, anchors, W, H); if (!p || !p.inView) return;
  const a = it.a ?? 1; if (a <= 0) return;
  let dir = it.dir === 'up' ? [0, -1] : it.dir === 'down' ? [0, 1] : it.dir === 'left' ? [-1, 0] : it.dir === 'right' ? [1, 0] : it.dir;
  if (it.dir3) {
    // direction given in world space: project a short step along it
    const base = Array.isArray(it.anchor) ? it.anchor : (() => { const o = anchors[it.anchor]; const w = new THREE.Vector3(); o.getWorldPosition(w); return w.toArray(); })();
    const q = project([base[0] + it.dir3[0] * 0.05, base[1] + it.dir3[1] * 0.05, base[2] + it.dir3[2] * 0.05], cam, anchors, W, H);
    if (q) { const dx = q.x - p.x, dy = q.y - p.y, l = Math.hypot(dx, dy) || 1; dir = [dx / l, dy / l]; }
  }
  const len = it.len ?? 120, ox = (it.off?.[0] ?? 0), oy = (it.off?.[1] ?? 0);
  const x0 = p.x + ox - dir[0] * len / 2, y0 = p.y + oy - dir[1] * len / 2, x1 = p.x + ox + dir[0] * len / 2, y1 = p.y + oy + dir[1] * len / 2;
  c.save(); c.globalAlpha = a; c.lineCap = 'round'; c.lineJoin = 'round';
  const col = it.color || 'rgba(248,248,244,0.95)';
  for (const [w, s] of [[9, 'rgba(0,0,0,0.4)'], [4.5, col]]) {
    c.strokeStyle = s; c.lineWidth = w; c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1);
    const ang = Math.atan2(y1 - y0, x1 - x0);
    c.moveTo(x1 - Math.cos(ang - 0.5) * 24, y1 - Math.sin(ang - 0.5) * 24); c.lineTo(x1, y1); c.lineTo(x1 - Math.cos(ang + 0.5) * 24, y1 - Math.sin(ang + 0.5) * 24);
    c.stroke();
  }
  if (it.text) { c.font = `600 26px ${it.ta ? TA : EN}`; c.fillStyle = col; c.textBaseline = 'middle'; c.shadowColor = 'rgba(0,0,0,0.7)'; c.shadowBlur = 6; c.fillText(it.text, Math.max(x0, x1) + 16, (y0 + y1) / 2); }
  c.restore();
}

function drawList(c, it, W, H) {
  const a = it.a ?? 1; if (a <= 0) return;
  const x = it.x ?? 60, y0 = it.y ?? 260, lh = it.lh ?? 70;
  c.save(); c.globalAlpha = a;
  const width = it.w ?? 640, n = it.items.length;
  roundRect(c, x - 20, y0 - 24 - (it.title ? 62 : 0), width, n * lh + 30 + (it.title ? 62 : 0), 18);
  c.fillStyle = 'rgba(14,16,18,0.66)'; c.fill();
  if (it.title) { c.font = `600 32px ${TA}`; c.fillStyle = '#d9b14a'; c.textBaseline = 'middle'; c.fillText(it.title, x + 6, y0 - 34); }
  it.items.forEach((row, i) => {
    const ra = clamp(row.show ?? 1); if (ra <= 0) return;
    const y = y0 + i * lh + lh / 2 - 8;
    c.globalAlpha = a * ra;
    if (row.num != null) { c.font = `700 30px ${EN}`; c.fillStyle = '#d9b14a'; c.fillText(String(row.num), x + 6, y); }
    c.font = `500 30px ${row.en ? EN : TA}`; c.fillStyle = '#efeee9'; c.textBaseline = 'middle';
    c.fillText(row.text, x + (row.num != null ? 48 : 6), y);
    const d = clamp(row.done ?? 0);
    if (d > 0) {
      const cx = x + width - 70, cy = y;
      c.strokeStyle = 'rgba(120,190,120,0.95)'; c.lineWidth = 6; c.lineCap = 'round';
      c.beginPath(); c.moveTo(cx - 14, cy); const k = Math.min(1, d * 2);
      c.lineTo(cx - 14 + 10 * k, cy + 10 * k); if (d > 0.5) { const k2 = (d - 0.5) * 2; c.lineTo(cx - 4 + 22 * k2, cy + 10 - 24 * k2); } c.stroke();
    }
    if (row.cross) { const cx = x + width - 70, cy = y; c.strokeStyle = 'rgba(205,90,80,0.95)'; c.lineWidth = 6; c.beginPath(); c.moveTo(cx - 12, cy - 12); c.lineTo(cx + 12, cy + 12); c.moveTo(cx + 12, cy - 12); c.lineTo(cx - 12, cy + 12); c.stroke(); }
  });
  c.restore();
}

function drawTitle(c, it, W, H) {
  const a = it.a ?? 1; if (a <= 0) return;
  c.save(); c.globalAlpha = a; c.textAlign = 'center'; c.textBaseline = 'middle';
  const y = it.y ?? H * 0.3;
  // soft dark band for legibility
  const g = c.createLinearGradient(0, y - 220, 0, y + 220);
  g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(0.5, 'rgba(0,0,0,0.42)'); g.addColorStop(1, 'rgba(0,0,0,0)');
  c.fillStyle = g; c.fillRect(0, y - 220, W, 440);
  c.shadowColor = 'rgba(0,0,0,0.75)'; c.shadowBlur = 18;
  (it.lines || []).forEach((ln, i) => {
    c.font = ln.font || `700 ${ln.size || 74}px ${TA}`;
    c.fillStyle = ln.color || '#f7f6f2';
    c.fillText(ln.text, W / 2, y + (ln.dy ?? i * 96));
  });
  c.restore();
}

export function drawOverlay(c, items, cam, anchors, W, H, alpha = 1) {
  c.save(); c.globalAlpha = 1;
  for (const it of items) {
    const a0 = it.a ?? 1; const it2 = { ...it, a: a0 * alpha };
    if (it.k === 'label') drawLabel(c, it2, cam, anchors, W, H);
    else if (it.k === 'motion') drawMotion(c, it2, cam, anchors, W, H);
    else if (it.k === 'chapter') drawPill(c, it.text, 48, 120, it2.a, { font: `600 28px ${TA}`, accent: 'rgba(214,170,60,0.95)' });
    else if (it.k === 'tag') drawPill(c, it.text, W / 2, it.y ?? (H - 520), it2.a, { font: `500 28px ${TA}`, align: 'center', bg: 'rgba(14,16,18,0.6)', fg: '#e9e7df' });
    else if (it.k === 'power') drawPill(c, it.text, W - 380, 120, it2.a, { font: `600 28px ${EN}`, accent: it.on ? 'rgba(110,190,110,1)' : 'rgba(205,80,70,1)' });
    else if (it.k === 'list') drawList(c, it2, W, H);
    else if (it.k === 'title') drawTitle(c, it2, W, H);
  }
  c.restore();
}

// subtle lens vignette, drawn once per frame on top of the image
export function drawVignette(c, W, H) {
  const g = c.createRadialGradient(W / 2, H * 0.48, H * 0.32, W / 2, H * 0.5, H * 0.78);
  g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,0.38)');
  c.fillStyle = g; c.fillRect(0, 0, W, H);
}
