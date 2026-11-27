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
const shotsDir = path.join(__dirname, 'shots');
fs.mkdirSync(shotsDir, { recursive: true });

const browser = await chromium.launch({ executablePath: CHROME, headless: true, args: ['--no-sandbox'] });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
const errs = [];
page.on('pageerror', e => errs.push(e.message));
await page.goto(`file://${path.join(__dirname, 'index.html')}`, { waitUntil: 'load' });
await page.waitForFunction(() => window.__ready === true, { timeout: 20000 });

const targets = [
  ['C01_cold_open',    1.45],
  ['C02_lost_slam',    +(C.lost_slam_t + 0.35).toFixed(2)],
  ['C03_chapter_slam', +(C.chapter_t + 0.65).toFixed(2)],
  ['C04_firehose',     +(C.montage_start_t + 0.95).toFixed(2)],
  ['C05_montage_1',    +(C.montage_ticks[0] + 0.30).toFixed(2)],
  ['C06_montage_3',    +(C.montage_ticks[2] + 0.30).toFixed(2)],
  ['C07_illusion',     +(C.illusion_t + 0.55).toFixed(2)],
  ['C08_rock_slam',    +(C.rock_slam_t + 0.40).toFixed(2)],
  ['C09_scissors',     +(C.scissor_slam_t + 0.65).toFixed(2)],
  ['C10_cliffhanger',  +(C.stamp2_t + 0.65).toFixed(2)],
];

for (const [name, t] of targets) {
  await page.evaluate(ts => window.renderFrame(ts), t);
  const out = path.join(shotsDir, `${name}.jpg`);
  await page.screenshot({ path: out, type: 'jpeg', quality: 92 });
  console.log(`📸 ${name.padEnd(16)} t=${String(t).padStart(5)}s -> ${out}`);
}
await browser.close();
if (errs.length) { console.error('❌ JS ERRORS:', errs); process.exit(1); }
console.log('✅ All 10 V5 fast-cut keyframes captured with ZERO errors!');
