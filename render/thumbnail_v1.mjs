// YouTube Shorts thumbnail (1080x1920, 9:16) rendered from the film's own 3D scene + Tamil title overlay.
//   node render/thumbnail.mjs output/thumbnail_9x16.png
// Frame: scene 9 (shoe meets the bristles) with the camera pulled back; text drawn on the overlay canvas.
import { chromium } from './pw.mjs';
import { startServer } from './server.mjs';

const out = process.argv[2] || 'output/thumbnail_9x16.png';
const srv = await startServer(0);
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
p.on('pageerror', (e) => console.log('pageerror', e.message));
p.on('console', (m) => { if (!m.text().includes('GPU stall')) console.log('console:', m.text()); });
await p.goto(`http://127.0.0.1:${srv.address().port}/index.html?nowarm=1`);
await p.waitForFunction(() => window.READY === true, null, { timeout: 600000 });

const info = await p.evaluate(async () => {
  const { camera, renderScene, esc, P } = window.DBG;
  window.renderFrame(84.0);
  // pull the camera back and up along its view line so the brush runs through the lower half
  const look = new camera.position.constructor(); camera.getWorldDirection(look);
  const target = camera.position.clone().add(look.clone().multiplyScalar(camera.userData.focusDist || 1));
  const off = camera.position.clone().sub(target);
  camera.position.copy(target.clone().add(off.multiplyScalar(1.06)));
  camera.position.y += 0.10;
  target.y -= 0.03;
  camera.lookAt(target); camera.fov = 44; camera.updateProjectionMatrix();
  P.danger.visible = false;
  renderScene(8, null);
  // project the brush contact point (where the shoe touches) for the circle + arrow
  // find the point on the brush line that sits beside the shoe on screen (y ~ 900 px) and the brush's screen angle
  const proj = (x) => { const v = new target.constructor(x, esc.brushY(x) - 0.004, 0.468).project(camera); return [(v.x * 0.5 + 0.5) * 1080, (-v.y * 0.5 + 0.5) * 1920]; };
  let best = null;
  for (let x = target.x - 1.5; x < target.x + 1.5; x += 0.005) { const q = proj(x); if (!best || Math.abs(q[1] - 900) < Math.abs(best.q[1] - 900)) best = { x, q }; }
  const a = proj(best.x - 0.05), c = proj(best.x + 0.05);
  return { hx: best.q[0], hy: best.q[1], ang: Math.atan2(c[1] - a[1], c[0] - a[0]) };
});
console.log('hit point', info);

await p.evaluate(({ hx, hy, ang }) => {
  const c = document.querySelectorAll('canvas')[1];
  const g = c.getContext('2d');
  g.clearRect(0, 0, 1080, 1920);
  const F = "'Noto Sans Tamil'";
  // contrast: dark top and bottom gradients
  let gr = g.createLinearGradient(0, 0, 0, 820); gr.addColorStop(0, 'rgba(8,10,14,0.88)'); gr.addColorStop(0.7, 'rgba(8,10,14,0.55)'); gr.addColorStop(1, 'rgba(8,10,14,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 1080, 820);
  gr = g.createLinearGradient(0, 1450, 0, 1920); gr.addColorStop(0, 'rgba(8,10,14,0)'); gr.addColorStop(1, 'rgba(8,10,14,0.85)');
  g.fillStyle = gr; g.fillRect(0, 1450, 1080, 470);

  const text = (s, x, y, size, color, weight = 700, stroke = 10) => {
    g.font = `${weight} ${size}px ${F}`; g.textAlign = 'center'; g.textBaseline = 'alphabetic';
    g.lineJoin = 'round'; g.lineWidth = stroke; g.strokeStyle = 'rgba(0,0,0,0.85)'; g.strokeText(s, x, y);
    g.shadowColor = 'rgba(0,0,0,0.6)'; g.shadowBlur = 18; g.fillStyle = color; g.fillText(s, x, y); g.shadowBlur = 0;
  };
  text('நகரும் படிக்கட்டில்', 540, 190, 76, '#ffffff', 600, 8);
  text('இந்த பிரஷ்', 540, 350, 138, '#ffffff', 700, 12);
  text('எதுக்கு?', 540, 530, 176, '#ffd24a', 700, 14);

  // red ring around the contact point + curved arrow from the title
  g.lineWidth = 14; g.strokeStyle = '#ff3b30'; g.shadowColor = 'rgba(0,0,0,0.5)'; g.shadowBlur = 12;
  g.beginPath(); g.ellipse(hx, hy, 190, 80, ang, 0, Math.PI * 2); g.stroke();
  const ax0 = 880, ay0 = 610, ax1 = hx + 95, ay1 = hy - 95;
  g.beginPath(); g.moveTo(ax0, ay0); g.quadraticCurveTo(ax0 + 90, (ay0 + ay1) / 2, ax1, ay1); g.stroke();
  const ah = Math.atan2(ay1 - ((ay0 + ay1) / 2), ax1 - (ax0 + 90));
  g.fillStyle = '#ff3b30'; g.beginPath();
  g.moveTo(ax1 + Math.cos(ah) * 30, ay1 + Math.sin(ah) * 30);
  g.lineTo(ax1 + Math.cos(ah + 2.5) * 46, ay1 + Math.sin(ah + 2.5) * 46);
  g.lineTo(ax1 + Math.cos(ah - 2.5) * 46, ay1 + Math.sin(ah - 2.5) * 46);
  g.closePath(); g.fill(); g.shadowBlur = 0;

  // badge: "not for cleaning shoes!" with a drawn X
  const bx = 540, by = 1600, bw = 940, bh = 130;
  g.fillStyle = 'rgba(200,24,24,0.95)'; g.beginPath(); g.roundRect(bx - bw / 2, by - bh / 2, bw, bh, 30); g.fill();
  g.strokeStyle = '#fff'; g.lineWidth = 12; g.lineCap = 'round';
  const xx = bx - bw / 2 + 85; g.beginPath(); g.moveTo(xx - 26, by - 26); g.lineTo(xx + 26, by + 26); g.moveTo(xx + 26, by - 26); g.lineTo(xx - 26, by + 26); g.stroke();
  g.font = `700 56px ${F}`; g.textAlign = 'left'; g.textBaseline = 'middle'; g.fillStyle = '#fff';
  const msg = 'ஷூ சுத்தம் செய்ய அல்ல!';
  const tw = g.measureText(msg).width;
  g.fillText(msg, Math.max(xx + 55, bx + bw / 2 - 40 - tw), by + 4);

  // bottom hook
  g.font = `600 54px ${F}`; g.textAlign = 'center'; g.fillStyle = '#ffd24a';
  g.fillText('உண்மையான காரணம்  ▶', 540, 1790);
}, info);

await p.screenshot({ path: out, type: 'png' });
await b.close(); srv.close();
console.log('wrote', out);
