import { createRequire } from 'module';
import fs from 'fs';
import os from 'os';
import path from 'path';
import { fileURLToPath } from 'url';

let chromium;
try {
  ({ chromium } = await import('playwright'));
} catch {
  const pkg = process.env.PLAYWRIGHT_PKG || path.join(os.homedir(), 'Desktop/IP/finn-video-v2/package.json');
  ({ chromium } = createRequire(pkg)('playwright'));
}
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const CHROME = process.env.CHROME_BIN || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const meta = JSON.parse(fs.readFileSync(path.join(__dirname, 'timeline_meta.json'), 'utf8'));
const byId = Object.fromEntries(meta.lines.map(l => [l.id, l]));
const SHOTS_DIR = path.join(__dirname, 'shots');
fs.mkdirSync(SHOTS_DIR, { recursive: true });

const POINTS = [
  ['01_st1_myth',       byId.S01.start + 2.2],
  ['02_st1_truth',      byId.S02.start + 4.5],
  ['03_st2_weaktie',    byId.S05.start + 5.2],
  ['04_st3_tacit',      byId.S08.start + 3.2],
  ['05_st4_deeptalk',   byId.S11.start + 8.5],
  ['06_st5_map',        byId.S14.start + 6.5],
  ['07_st6_rules',      byId.S17.start + 4.2],
  ['08_st7_sunset',     byId.S18.start + 5.0],
];

const browser = await chromium.launch({
  ...(fs.existsSync(CHROME) ? { executablePath: CHROME } : {}), headless: true,
  args: ['--no-sandbox', '--use-gl=angle', '--use-angle=metal']
});
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
await page.goto(`file://${path.join(__dirname, 'index.html')}`, { waitUntil: 'load' });
await page.waitForFunction(() => window.__ready === true, { timeout: 15000 });

for (const [name, ts] of POINTS) {
  const b64 = await page.evaluate((t) => {
    window.renderFrame(t);
    return document.getElementById('out').toDataURL('image/jpeg', 0.92).slice(23);
  }, ts);
  const out = path.join(SHOTS_DIR, `${name}.jpg`);
  fs.writeFileSync(out, Buffer.from(b64, 'base64'));
  console.log(`✓ QC Shot ${name} @ ${ts.toFixed(2)}s -> ${out}`);
}
await browser.close();
