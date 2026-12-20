// YouTube Shorts thumbnail (1080x1920, 9:16) composed from the film's own 3D renders + Tamil title.
//   node render/thumbnail.mjs output/thumbnail_9x16.png
// Hook: "4 hidden safety secrets" (the video's four protection layers). The brush is only a small clue,
// so the answer the video opens with is not given away. (First design: render/thumbnail_v1.mjs)
import { chromium } from './pw.mjs';
import { startServer } from './server.mjs';

const out = process.argv[2] || 'output/thumbnail_9x16.png';
const srv = await startServer(0);
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
p.on('pageerror', (e) => console.log('pageerror', e.message));
await p.goto(`http://127.0.0.1:${srv.address().port}/index.html?nowarm=1`);
await p.waitForFunction(() => window.READY === true, null, { timeout: 600000 });

await p.evaluate(async () => {
  const gl = document.querySelectorAll('canvas')[0];
  const ov = document.querySelectorAll('canvas')[1];
  const grab = async (t) => {
    window.renderFrame(t);
    const img = new Image(); img.src = gl.toDataURL('image/png'); await img.decode(); return img;
  };
  const bg = await grab(166.0);      // scene 17: transparent cladding, the hidden machinery inside
  const brush = await grab(84.0);    // scene 9: the bristles beside the step edge (shown small, as a clue)
  const sensor = await grab(138.5);  // scene 14: the skirt safety switch behind the panel

  const g = ov.getContext('2d');
  const W = 1080, H = 1920, F = "'Noto Sans Tamil', 'DejaVu Sans', sans-serif";
  g.clearRect(0, 0, W, H);
  g.drawImage(bg, 0, 0, W, H);
  g.fillStyle = 'rgba(10,14,22,0.18)'; g.fillRect(0, 0, W, H);
  let gr = g.createLinearGradient(0, 0, 0, 860); gr.addColorStop(0, 'rgba(6,8,12,0.92)'); gr.addColorStop(0.75, 'rgba(6,8,12,0.6)'); gr.addColorStop(1, 'rgba(6,8,12,0)');
  g.fillStyle = gr; g.fillRect(0, 0, W, 860);
  gr = g.createLinearGradient(0, 1380, 0, H); gr.addColorStop(0, 'rgba(6,8,12,0)'); gr.addColorStop(0.45, 'rgba(6,8,12,0.75)'); gr.addColorStop(1, 'rgba(6,8,12,0.92)');
  g.fillStyle = gr; g.fillRect(0, 1380, W, H - 1380);

  const fit = (s, size, weight, maxW) => { let z = size; do { g.font = `${weight} ${z}px ${F}`; z -= 2; } while (g.measureText(s).width > maxW && z > 20); return z + 2; };
  const text = (s, x, y, size, color, weight = 700, stroke = 10, maxW = 990) => {
    fit(s, size, weight, maxW);
    g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.lineJoin = 'round';
    g.lineWidth = stroke; g.strokeStyle = 'rgba(0,0,0,0.9)'; g.strokeText(s, x, y);
    g.shadowColor = 'rgba(0,0,0,0.6)'; g.shadowBlur = 18; g.fillStyle = color; g.fillText(s, x, y); g.shadowBlur = 0;
  };
  text('நகரும் படிக்கட்டில்', 540, 175, 78, '#ffffff', 600, 8);
  text('மறைந்திருக்கும்', 540, 320, 120, '#ffffff', 700, 12);
  // big "4" in a yellow disc + "safety secrets"
  g.fillStyle = '#ffd24a'; g.shadowColor = 'rgba(0,0,0,0.6)'; g.shadowBlur = 20;
  g.beginPath(); g.arc(165, 485, 105, 0, Math.PI * 2); g.fill(); g.shadowBlur = 0;
  g.font = `700 160px ${F}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#111'; g.fillText('4', 165, 498);
  g.textAlign = 'left'; g.textBaseline = 'alphabetic';
  const line = (s, y, size, color) => { const z = fit(s, size, 700, 740); g.font = `700 ${z}px ${F}`; g.lineJoin = 'round'; g.lineWidth = 12; g.strokeStyle = 'rgba(0,0,0,0.9)'; g.strokeText(s, 300, y); g.fillStyle = color; g.fillText(s, 300, y); };
  line('பாதுகாப்பு', 470, 104, '#ffd24a');
  line('ரகசியங்கள்!', 590, 104, '#ffd24a');

  // two round "clue" insets: the brush (small, not explained) and the hidden sensor
  const inset = (img, sx, sy, sw, cx, cy, r, num) => {
    g.save(); g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.closePath();
    g.shadowColor = 'rgba(0,0,0,0.7)'; g.shadowBlur = 30; g.fillStyle = '#000'; g.fill(); g.shadowBlur = 0;
    g.clip(); g.drawImage(img, sx, sy, sw, sw, cx - r, cy - r, 2 * r, 2 * r); g.restore();
    g.lineWidth = 12; g.strokeStyle = '#ffffff'; g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.stroke();
    const bx = cx + r * 0.68, by = cy - r * 0.68;
    g.fillStyle = '#ff3b30'; g.beginPath(); g.arc(bx, by, 58, 0, Math.PI * 2); g.fill();
    g.lineWidth = 6; g.strokeStyle = '#fff'; g.stroke();
    g.font = `700 80px ${F}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#fff'; g.fillText('?', bx, by + 4);
    g.fillStyle = 'rgba(0,0,0,0.75)'; g.beginPath(); g.roundRect(cx - 70, cy + r - 30, 140, 64, 32); g.fill();
    g.font = `700 44px ${F}`; g.fillStyle = '#ffd24a'; g.fillText(num, cx, cy + r + 3);
  };
  inset(brush, 380, 560, 640, 300, 1160, 185, '#3');
  inset(sensor, 262, 838, 700, 790, 1100, 215, '#4');

  // bottom hook (true: the sensor layer can stop the whole machine)
  const bw = 980, bh = 128, by = 1610;
  g.fillStyle = 'rgba(205,26,26,0.96)'; g.beginPath(); g.roundRect(540 - bw / 2, by - bh / 2, bw, bh, 30); g.fill();
  const msg = 'கடைசி ரகசியம் இயந்திரத்தையே நிறுத்தும்!';
  const z = fit(msg, 54, 700, bw - 60); g.font = `700 ${z}px ${F}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#fff';
  g.fillText(msg, 540, by + 3);
  g.font = `600 52px ${F}`; g.fillStyle = '#ffd24a'; g.fillText('முழுசா பாருங்க  ▶', 540, 1785);
});

await p.screenshot({ path: out, type: 'png' });
await b.close(); srv.close();
console.log('wrote', out);
