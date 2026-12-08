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
const ROOT = path.resolve(__dirname, '..');
const CHROME = process.env.CHROME_BIN || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const GEN_DIR = path.join(ROOT, 'assets/generated');
fs.mkdirSync(GEN_DIR, { recursive: true });

const browser = await chromium.launch({
  ...(fs.existsSync(CHROME) ? { executablePath: CHROME } : {}),
  headless: true,
  args: ['--no-sandbox'],
});

for (const [mode, w, h, fname] of [
  ['9x16', 1080, 1920, 'cover_9x16.png'],
  ['16x9', 1920, 1080, 'cover_16x9.png'],
]) {
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 2 });
  await page.goto(`file://${path.join(ROOT, 'src/cover_v2_pro.html')}?mode=${mode}`, { waitUntil: 'load' });
  await page.waitForFunction(() => window.__coverReady === true, { timeout: 15000 });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(150);
  const out = path.join(GEN_DIR, fname);
  await page.screenshot({ path: out, type: 'png' });
  await page.close();
  console.log(`✅ ${mode} Wizard Cover saved -> ${out}`);
}
await browser.close();
