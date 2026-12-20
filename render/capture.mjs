// Render a frame range of the film and encode it to an H.264 segment.
//   node render/capture.mjs <startFrame> <endFrameExclusive> <out.mp4> [fps=30] [--sync timeline/voice_sync.json]
// With --sync, output frame f is at tau = f/fps of the voice-synced cut: scene k's 10 s animation is
// stretched over [o0, o1] of the plan and neighbouring scenes dissolve across each boundary.
// Each frame is rendered deterministically by window.renderFrame(t) and screenshotted (WebGL + Tamil overlay),
// then piped as JPEG into ffmpeg. Segments are joined losslessly by render/assemble.sh.
import { chromium } from './pw.mjs';
import { startServer } from './server.mjs';
import { spawn } from 'node:child_process';

import fs from 'node:fs';
const argv = process.argv.slice(2);
let plan = null;
const si = argv.indexOf('--sync');
if (si >= 0) { plan = JSON.parse(fs.readFileSync(argv[si + 1], 'utf8')); argv.splice(si, 2); }
const [f0s, f1s, out, fpsS] = argv;
const XF = 0.5, L = 10;
function mapped(tau) {
  const S = plan.scenes;
  let k = S.findIndex((s) => tau < s.o1); if (k < 0) k = S.length - 1;
  const lt = (j) => Math.min(L + 0.3, Math.max(-0.3, (tau - S[j].o0) * L / (S[j].o1 - S[j].o0)));
  if (k > 0 && tau - S[k].o0 < XF / 2) return [k - 1, lt(k - 1), k, lt(k), 0.5 + (tau - S[k].o0) / XF];
  if (k < S.length - 1 && S[k].o1 - tau < XF / 2) return [k, lt(k), k + 1, lt(k + 1), 0.5 - (S[k].o1 - tau) / XF];
  return [k, lt(k), null, 0, 0];
}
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
  if (plan) await p.evaluate((a) => window.renderPair(...a), mapped(f / fps));
  else await p.evaluate((t) => window.renderFrame(t), f / fps);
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
