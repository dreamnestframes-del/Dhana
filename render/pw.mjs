// Load Playwright: local install if present, otherwise the machine's global one.
import { createRequire } from 'node:module';
import { execSync } from 'node:child_process';
let pw;
try { pw = createRequire(import.meta.url)('playwright'); }
catch { pw = createRequire(execSync('npm root -g').toString().trim() + '/')('playwright'); }
export const chromium = pw.chromium;
