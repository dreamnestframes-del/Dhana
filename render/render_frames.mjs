// Export every frame of the 180 s timeline as JPEG using headless Chromium.
// usage: node render/render_frames.mjs [--workers 3] [--fps 30] [--from 0] [--to 5400] [--out render/frames]
// Resumable: frames that already exist are skipped.
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
const { chromium } = createRequire(import.meta.url)('playwright');

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const WORKERS = parseInt(arg('workers', '3')), FPS = parseInt(arg('fps', '30'));
const OUT = arg('out', 'render/frames'); const PORT = process.env.PORT || 8123;
fs.mkdirSync(OUT, { recursive: true });
const URL = `http://localhost:${PORT}/web/index.html?export=1`;
const launchArgs = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];

async function openPage() {
  const browser = await chromium.launch({ args: launchArgs });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('pageerror', (e) => console.log('[pageerror]', e.message));
  await page.goto(URL);
  await page.waitForFunction(() => window.READY || window.INIT_ERROR, null, { timeout: 300000 });
  const err = await page.evaluate(() => window.INIT_ERROR); if (err) throw new Error(err);
  return { browser, page };
}

const { browser: b0, page: p0 } = await openPage();
const total = await p0.evaluate(() => window.TOTAL);
const plan = await p0.evaluate(() => window.getAudioPlan());
fs.writeFileSync('render/audio_plan.json', JSON.stringify(plan));
fs.writeFileSync('render/timeline.json', JSON.stringify(await p0.evaluate(() => window.getTimeline()), null, 1));
await b0.close();
const N = Math.round(total * FPS);
const from = parseInt(arg('from', '0')), to = Math.min(N, parseInt(arg('to', String(N))));
console.log(`total ${total}s -> ${N} frames; rendering ${from}..${to - 1} with ${WORKERS} workers`);
const todo = []; for (let i = from; i < to; i++) if (!fs.existsSync(path.join(OUT, `f_${String(i).padStart(5, '0')}.jpg`))) todo.push(i);
console.log(`${todo.length} frames to render`);
let next = 0, done = 0; const t0 = Date.now();
async function worker(w) {
  const { browser, page } = await openPage();
  while (next < todo.length) {
    const i = todo[next++];
    await page.evaluate((t) => window.seek(t), i / FPS);
    const f = path.join(OUT, `f_${String(i).padStart(5, '0')}.jpg`);
    await page.screenshot({ path: f + '.tmp', type: 'jpeg', quality: 93 });
    fs.renameSync(f + '.tmp', f);
    done++;
    if (done % 100 === 0) { const el = (Date.now() - t0) / 1000; console.log(`${done}/${todo.length}  ${(el / done).toFixed(2)} s/frame  eta ${((todo.length - done) * el / done / 60).toFixed(1)} min`); }
  }
  await browser.close();
}
await Promise.all(Array.from({ length: WORKERS }, (_, w) => worker(w)));
console.log('done in', ((Date.now() - t0) / 60000).toFixed(1), 'min');
