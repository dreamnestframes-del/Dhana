// Render a frame range of the film and encode it to an H.264 segment.
//   node render/capture.mjs <startFrame> <endFrameExclusive> <out.mp4> [fps=30]
// Each frame is rendered deterministically by window.renderFrame(t) and screenshotted (WebGL + Tamil overlay),
// then piped as JPEG into ffmpeg. Segments are joined losslessly by render/assemble.sh.
import { chromium } from './pw.mjs';
import { startServer } from './server.mjs';
import { spawn } from 'node:child_process';

const [f0s, f1s, out, fpsS] = process.argv.slice(2);
const f0 = Number(f0s), f1 = Number(f1s), fps = Number(fpsS || 30);
if (!out || !(f1 > f0)) { console.error('usage: capture.mjs start end out.mp4 [fps]'); process.exit(1); }

const srv = await startServer(0); const port = srv.address().port;
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
p.on('pageerror', (e) => console.log('pageerror:', e.message));
await p.goto(`http://127.0.0.1:${port}/index.html`);
await p.waitForFunction(() => window.READY === true, null, { timeout: 900000 });

const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
  '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-r', String(fps), '-movflags', '+faststart', out],
  { stdio: ['pipe', 'inherit', 'inherit'] });
const ffDone = new Promise((res, rej) => ff.on('close', (c) => (c === 0 ? res() : rej(new Error('ffmpeg exit ' + c)))));

const t0 = Date.now();
for (let f = f0; f < f1; f++) {
  await p.evaluate((t) => window.renderFrame(t), f / fps);
  const buf = await p.screenshot({ type: 'jpeg', quality: 95 });
  if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
  if ((f - f0) % 60 === 0) {
    const done = f - f0 + 1, el = (Date.now() - t0) / 1000;
    console.log(`[${out}] frame ${f} (${done}/${f1 - f0}) ${(el / done).toFixed(2)} s/frame, eta ${((f1 - f0 - done) * el / done / 60).toFixed(1)} min`);
  }
}
ff.stdin.end();
await ffDone;
await b.close(); srv.close();
console.log(`[${out}] done in ${((Date.now() - t0) / 60000).toFixed(1)} min`);
