// Render selected times to PNG for checking: node render/snap.mjs out_dir t1 t2 ...
import { chromium } from './pw.mjs';
import { startServer } from './server.mjs';
import fs from 'node:fs';
const [outDir, ...times] = process.argv.slice(2);
fs.mkdirSync(outDir, { recursive: true });
const srv = await startServer(0); const port = srv.address().port;
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
p.on('console', (m) => { const t = m.text(); if (!t.includes('GPU stall')) console.log('console:', t); });
p.on('pageerror', (e) => console.log('pageerror:', e.message));
await p.goto(`http://127.0.0.1:${port}/index.html`);
await p.waitForFunction(() => window.READY === true, null, { timeout: 600000 });
for (const t of times) {
  const t0 = Date.now();
  await p.evaluate((t) => window.renderFrame(t), Number(t));
  await p.screenshot({ path: `${outDir}/t${String(t).padStart(6, '0')}.jpg`, type: 'jpeg', quality: 88 });
  console.log('t', t, (Date.now() - t0) + 'ms');
}
await b.close(); srv.close();
