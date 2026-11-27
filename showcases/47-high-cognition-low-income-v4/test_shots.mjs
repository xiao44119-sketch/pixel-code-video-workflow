import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const require = createRequire('/Users/mlx/Desktop/IP/finn-video-v2/package.json');
const { chromium } = require('playwright');
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const meta = JSON.parse(fs.readFileSync(path.join(__dirname, 'timeline_meta.json'), 'utf8'));
const shotsDir = path.join(__dirname, 'shots');
fs.mkdirSync(shotsDir, { recursive: true });

const browser = await chromium.launch({ executablePath: CHROME, headless: true, args: ['--no-sandbox'] });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
const errs = [];
page.on('pageerror', e => errs.push(e.message));
await page.goto(`file://${path.join(__dirname, 'index.html')}`, { waitUntil: 'load' });
await page.waitForFunction(() => window.__ready === true, { timeout: 20000 });

const targets = meta.beats.map(b => {
  const frac = b.id === 'B18' ? 0.90 : (b.id === 'B11' ? 0.50 : (b.id === 'B04' ? 0.85 : 0.72));
  return [b.id, +(b.start + (b.end - b.start) * frac).toFixed(2)];
});
targets.push(['B11_dianpao', +(meta.cues.dianpao_t + 0.18).toFixed(2)]);

for (const [name, t] of targets) {
  await page.evaluate(ts => window.renderFrame(ts), t);
  const out = path.join(shotsDir, `${name}.jpg`);
  await page.screenshot({ path: out, type: 'jpeg', quality: 92 });
  console.log(`📸 ${name.padEnd(11)} t=${String(t).padStart(6)}s -> ${out}`);
}
await browser.close();
if (errs.length) { console.error('❌ JS ERRORS:', errs); process.exit(1); }
console.log(`✅ All ${targets.length} V4 keyframes captured cleanly with ZERO errors!`);
