// node tools/thumb.mjs <out.png> [w] [h] [extra query]
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const [out, w = 1280, h = 720, extra = ''] = process.argv.slice(2);
import { serve } from './server.mjs';
const port = Number(process.env.PORT ?? 8765); const srv = await serve(port);
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: 1 });
page.on('console', (m) => m.type() === 'error' && console.log('console:', m.text()));
page.on('pageerror', (e) => console.log('pageerror:', e.message));
await page.goto(`http://localhost:${port}/web/thumb.html?w=${w}&h=${h}${extra ? '&' + extra : ''}`);
await page.waitForFunction('window.READY === true', null, { timeout: 300000 });
await page.screenshot({ path: out });
await browser.close(); srv.close();
console.log('wrote', out);
