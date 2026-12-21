// node tools/snap.mjs out_prefix t1 t2 ...   -> screenshots at given times
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright'); import { serve } from './server.mjs';
const [prefix, ...times] = process.argv.slice(2);
const srv = await serve(8124);
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
page.on('console', m => { if (m.type() !== 'debug') console.log('[page]', m.text()); });
page.on('pageerror', e => console.log('[pageerror]', e.message));
const t0 = Date.now();
await page.goto('http://localhost:8124/web/index.html?msaa=' + (process.env.MSAA ?? 4) + '&em=' + (process.env.EM ?? 1));
await page.waitForFunction(() => window.READY === true, null, { timeout: 900000 });
console.log('ready after', (Date.now() - t0) / 1000, 's');
for (const t of times) {
  const s = Date.now();
  await page.evaluate((t) => window.renderAt(t), Number(t));
  await page.screenshot({ path: `${prefix}_${String(t).padStart(6, '0')}.jpg`, type: 'jpeg', quality: 85 });
  console.log('t', t, ((Date.now() - s) / 1000).toFixed(2), 's');
}
await browser.close(); srv.close();
