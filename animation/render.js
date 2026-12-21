// usage: node render.js <startFrame> <endFrame> <out.mp4|dir-for-stills> [step]
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const root = __dirname;
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2' };
const [s0, s1, out, stepArg] = process.argv.slice(2); const step = +(stepArg || 1);
const srv = http.createServer((q, r) => { const p = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!p.startsWith(root) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': types[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); });
srv.listen(0, async () => {
  const port = srv.address().port;
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('pageerror', e => console.error('PAGEERR', e.message)); p.on('console', m => { if (m.type() === 'error') console.error('CONSOLE', m.text()); });
  await p.goto(`http://127.0.0.1:${port}/${process.env.PAGE || "index.html"}`);
  await p.waitForFunction(() => window.__ready, null, { timeout: 60000 });
  const still = !out.endsWith('.mp4');
  let ff;
  if (!still) ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  else fs.mkdirSync(out, { recursive: true });
  const t0 = Date.now();
  for (let f = +s0; f < +s1; f += step) {
    await p.evaluate(f => window.__frame(f), f);
    const buf = await p.screenshot({ type: 'jpeg', quality: 94 });
    if (still) fs.writeFileSync(path.join(out, `f${String(f).padStart(5, '0')}.jpg`), buf);
    else if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if ((f - s0) % 150 === 0) console.log(`frame ${f} ${((Date.now() - t0) / 1000 / ((f - s0) / step + 1)).toFixed(2)}s/frame`);
  }
  if (ff) { ff.stdin.end(); await new Promise(r => ff.on('close', r)); }
  await b.close(); srv.close(); console.log('done', ((Date.now() - t0) / 1000).toFixed(1) + 's');
});
