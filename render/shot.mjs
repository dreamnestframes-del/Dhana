// Quick still renderer for checking frames: node render/shot.mjs out.png t1 t2 ...
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [out, ...times] = process.argv.slice(2);
const port = process.env.PORT || 8123;
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') console.log('[page]', m.type(), m.text()); });
page.on('pageerror', (e) => console.log('[pageerror]', e.message));
await page.goto(`http://localhost:${port}/web/index.html?export=1`);
await page.waitForFunction(() => window.READY || window.INIT_ERROR, null, { timeout: 180000 });
const err = await page.evaluate(() => window.INIT_ERROR);
if (err) { console.log('INIT ERROR', err); process.exit(1); }
for (const t of times) {
  const t0 = Date.now();
  await page.evaluate((t) => window.seek(t), parseFloat(t));
  const f = out.replace('.png', `_${t}.jpg`);
  await page.screenshot({ path: f, type: 'jpeg', quality: 85 });
  console.log(f, (Date.now() - t0) + 'ms', await page.evaluate(() => JSON.stringify(window.CURRENT)));
}
await browser.close();
