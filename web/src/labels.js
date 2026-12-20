// 2D overlay: arrow callouts anchored to 3D points, chapter chip, small tags. Drawn on a canvas above WebGL.
import * as THREE from 'three';

export const FONT = "'Noto Sans Tamil', 'Noto Sans', 'DejaVu Sans', sans-serif";

export class Overlay {
  constructor(canvas, W, H) {
    this.c = canvas; this.g = canvas.getContext('2d'); this.W = W; this.H = H;
    canvas.width = W; canvas.height = H;
  }
  clear() { this.g.clearRect(0, 0, this.W, this.H); }

  project(v, camera, vp = { x: 0, y: 0, w: this.W, h: this.H }) {
    const p = v.clone().project(camera);
    return { x: vp.x + (p.x * 0.5 + 0.5) * vp.w, y: vp.y + (-p.y * 0.5 + 0.5) * vp.h, behind: p.z > 1 };
  }

  // callout: dot on the anchor, leader to a label box. side: 'auto' | 'left' | 'right'; prog 0..1 animates in.
  callout(text, anchor, camera, alpha, { prog = 1, side = 'auto', dx = null, dy = -170, vp } = {}) {
    if (alpha <= 0.001) return;
    const a = this.project(anchor, camera, vp);
    if (a.behind) return;
    const g = this.g; g.save(); g.globalAlpha = alpha;
    const W = this.W;
    let s = side; if (s === 'auto') s = a.x > W * 0.55 ? 'left' : 'right';
    const ox = dx !== null ? dx : (s === 'right' ? 150 : -150);
    let bx = a.x + ox, by = a.y + dy;
    g.font = `600 44px ${FONT}`;
    const tw = g.measureText(text).width; const padX = 26, bh = 76; const bw = tw + padX * 2;
    let boxX = s === 'right' ? bx : bx - bw;
    // keep inside safe area
    const m = 54; boxX = Math.min(Math.max(boxX, m), W - m - bw); by = Math.min(Math.max(by, 230), this.H - 260);
    const lx = s === 'right' ? boxX : boxX + bw, ly = by;
    // leader line (draws in with prog)
    const p1 = Math.min(1, prog * 1.6);
    const ex = a.x + (lx - a.x) * p1, ey = a.y + (ly - a.y) * p1;
    g.lineCap = 'round';
    g.strokeStyle = 'rgba(0,0,0,0.45)'; g.lineWidth = 7; g.beginPath(); g.moveTo(a.x, a.y); g.lineTo(ex, ey); g.stroke();
    g.strokeStyle = '#ffffff'; g.lineWidth = 3.5; g.beginPath(); g.moveTo(a.x, a.y); g.lineTo(ex, ey); g.stroke();
    // anchor marker: ring + dot
    g.fillStyle = 'rgba(0,0,0,0.35)'; g.beginPath(); g.arc(a.x, a.y, 15, 0, 7); g.fill();
    g.strokeStyle = '#ffffff'; g.lineWidth = 3.5; g.beginPath(); g.arc(a.x, a.y, 13, 0, 7); g.stroke();
    g.fillStyle = '#ffd24a'; g.beginPath(); g.arc(a.x, a.y, 6, 0, 7); g.fill();
    // label box
    const bp = Math.max(0, Math.min(1, (prog - 0.45) / 0.55));
    if (bp > 0) {
      g.globalAlpha = alpha * bp;
      g.fillStyle = 'rgba(14,16,20,0.78)';
      this.round(boxX, by - bh / 2, bw, bh, 14); g.fill();
      g.fillStyle = '#ffd24a'; g.fillRect(s === 'right' ? boxX : boxX + bw - 6, by - bh / 2 + 12, 6, bh - 24);
      g.fillStyle = '#ffffff'; g.textBaseline = 'middle'; g.textAlign = 'left';
      g.fillText(text, boxX + padX, by + 3);
    }
    g.restore();
  }

  round(x, y, w, h, r) { const g = this.g; g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }

  chip(text, alpha, y = 120) {
    if (alpha <= 0.001) return;
    const g = this.g; g.save(); g.globalAlpha = alpha;
    g.font = `500 34px ${FONT}`; const tw = g.measureText(text).width;
    const w = tw + 52, h = 58, x = (this.W - w) / 2;
    g.fillStyle = 'rgba(12,14,18,0.55)'; this.round(x, y - h / 2, w, h, h / 2); g.fill();
    g.fillStyle = 'rgba(255,255,255,0.92)'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, this.W / 2, y + 2);
    g.restore();
  }

  tag(text, x, y, alpha, { size = 36, align = 'left', bg = 'rgba(12,14,18,0.6)', color = '#fff' } = {}) {
    if (alpha <= 0.001) return;
    const g = this.g; g.save(); g.globalAlpha = alpha; g.font = `600 ${size}px ${FONT}`;
    const tw = g.measureText(text).width; const w = tw + 36, h = size * 1.7;
    const bx = align === 'center' ? x - w / 2 : align === 'right' ? x - w : x;
    g.fillStyle = bg; this.round(bx, y - h / 2, w, h, 12); g.fill();
    g.fillStyle = color; g.textAlign = 'left'; g.textBaseline = 'middle'; g.fillText(text, bx + 18, y + 2);
    g.restore();
  }

  title(lines, alpha, y = 300) {
    if (alpha <= 0.001) return;
    const g = this.g; g.save(); g.globalAlpha = alpha; g.textAlign = 'center'; g.textBaseline = 'middle';
    lines.forEach((ln, i) => {
      g.font = `700 ${ln.size || 64}px ${FONT}`;
      g.fillStyle = 'rgba(0,0,0,0.35)'; g.fillText(ln.text, this.W / 2 + 2, y + i * (ln.size || 64) * 1.45 + 3);
      g.fillStyle = ln.color || '#ffffff'; g.fillText(ln.text, this.W / 2, y + i * (ln.size || 64) * 1.45);
    });
    g.restore();
  }

  check(x, y, alpha, prog = 1) {
    if (alpha <= 0.001) return;
    const g = this.g; g.save(); g.globalAlpha = alpha;
    g.fillStyle = 'rgba(12,14,18,0.6)'; g.beginPath(); g.arc(x, y, 34, 0, 7); g.fill();
    g.strokeStyle = '#ffd24a'; g.lineWidth = 7; g.lineCap = 'round'; g.lineJoin = 'round';
    g.beginPath(); const p = Math.min(1, prog);
    g.moveTo(x - 15, y + 1);
    if (p < 0.4) g.lineTo(x - 15 + 9 * p / 0.4, y + 1 + 11 * p / 0.4);
    else { g.lineTo(x - 6, y + 12); g.lineTo(x - 6 + 22 * (p - 0.4) / 0.6, y + 12 - 26 * (p - 0.4) / 0.6); }
    g.stroke(); g.restore();
  }

  divider(y, alpha) {
    if (alpha <= 0.001) return;
    const g = this.g; g.save(); g.globalAlpha = alpha; g.fillStyle = 'rgba(255,255,255,0.9)'; g.fillRect(0, y - 3, this.W, 6); g.restore();
  }
}
