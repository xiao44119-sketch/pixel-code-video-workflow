import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const require = createRequire('/Users/mlx/Desktop/IP/finn-video-v2/package.json');
const { chromium } = require('playwright');
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const meta = JSON.parse(fs.readFileSync(path.join(__dirname, 'timeline_meta.json'), 'utf8'));
const C = meta.cues;
const S = meta.stages;
const shotsDir = path.join(__dirname, 'shots');
fs.mkdirSync(shotsDir, { recursive: true });

const browser = await chromium.launch({ executablePath: CHROME, headless: true, args: ['--no-sandbox'] });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
const errs = [];
page.on('pageerror', e => errs.push(e.message));
await page.goto(`file://${path.join(__dirname, 'index.html')}`, { waitUntil: 'load' });
await page.waitForFunction(() => window.__ready === true, { timeout: 20000 });

const targets = [
  ['01_hook_catch',   +(C.hook_catch_t + 0.55).toFixed(2)],
  ['02_coords',       +(S[1].start + (S[1].end - S[1].start) * 0.80).toFixed(2)],
  ['03_torque_flip',  +(C.torque_flip_t + 1.40).toFixed(2)],
  ['04_carve_60deg',  +(C.angle_ticks[2] + 1.20).toFixed(2)],
  ['05_fall_wrong',   +(S[4].start + 2.50).toFixed(2)],
  ['06_fall_aligned', +(C.zero_drift_t + 1.50).toFixed(2)],
  ['07_panic_rear',   +(S[5].start + 2.80).toFixed(2)],
  ['08_front_60pct',  +(C.front_press_t + 2.20).toFixed(2)],
  ['09_finale_rules', +(S[6].start + (S[6].end - S[6].start) * 0.85).toFixed(2)],
];

for (const [name, t] of targets) {
  await page.evaluate(ts => window.renderFrame(ts), t);
  const out = path.join(shotsDir, `${name}.jpg`);
  await page.screenshot({ path: out, type: 'jpeg', quality: 92 });
  console.log(`📸 ${name.padEnd(16)} t=${String(t).padStart(6)}s -> ${out}`);
}
await browser.close();
if (errs.length) { console.error('❌ JS ERRORS:', errs); process.exit(1); }
console.log(`✅ All ${targets.length} Alpine Ski Physics keyframes captured with ZERO errors!`);
