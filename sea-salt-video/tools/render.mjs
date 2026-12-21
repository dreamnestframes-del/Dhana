// Render every frame of the film with headless Chromium and encode it.
//   node tools/render.mjs [workers=4] [fps=30] [from=0] [to=end]
// Each worker renders a contiguous block of frames into output/parts/part_N.mp4 (H.264, CRF 16).
import { createRequire } from 'module'; import { spawn } from 'child_process'; import fs from 'fs'; import path from 'path';
import { serve } from './server.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const [W = 4, FPS = 30, FROM, TO] = process.argv.slice(2).map(Number);
const TL = JSON.parse(fs.readFileSync(path.join(ROOT, 'web/timeline.json')));
const total = Math.round(TL.duration * FPS);
const f0 = Number.isFinite(FROM) ? FROM : 0, f1 = Number.isFinite(TO) ? TO : total;
const parts = path.join(ROOT, 'output/parts'); fs.mkdirSync(parts, { recursive: true });
const srv = await serve(8125);
const per = Math.ceil((f1 - f0) / W);
const t0 = Date.now(); const done = new Array(W).fill(0);
setInterval(() => { const d = done.reduce((a, b) => a + b, 0); const el = (Date.now() - t0) / 1000; process.stdout.write(`\r${d}/${f1 - f0} frames  ${el.toFixed(0)}s  eta ${d ? ((f1 - f0 - d) * el / d).toFixed(0) : '?'}s   `); }, 15000).unref();

async function worker(k) {
  const a = f0 + k * per, b = Math.min(f1, a + per); if (a >= b) return;
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('pageerror', e => console.log(`[w${k}] pageerror`, e.message));
  await page.goto('http://localhost:8125/web/index.html');
  await page.waitForFunction(() => window.READY === true, null, { timeout: 1200000 });
  const out = path.join(parts, `part_${String(k).padStart(2, '0')}.mp4`);
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', '-r', String(FPS), out], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = a; f < b; f++) {
    await page.evaluate((t) => window.renderAt(t), f / FPS);
    const buf = await page.screenshot({ type: 'jpeg', quality: 94 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    done[k]++;
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  await browser.close();
}
await Promise.all([...Array(W).keys()].map(worker));
fs.writeFileSync(path.join(parts, 'list.txt'), [...Array(W).keys()].filter(k => f0 + k * per < f1).map(k => `file 'part_${String(k).padStart(2, '0')}.mp4'`).join('\n') + '\n');
console.log(`\nrendered ${f1 - f0} frames in ${((Date.now() - t0) / 60000).toFixed(1)} min`);
srv.close(); process.exit(0);
