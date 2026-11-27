import { createRequire } from 'module';
import path from 'path';
import { fileURLToPath } from 'url';

const require = createRequire('/Users/mlx/Desktop/IP/finn-video-v2/package.json');
const { chromium } = require('playwright');
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const browser = await chromium.launch({ executablePath: CHROME, headless: true, args: ['--no-sandbox'] });

for (const [mode, w, h, fname] of [
  ['9x16', 1080, 1920, 'cover_9x16_v2_pro.png'],
  ['16x9', 1920, 1080, 'cover_16x9_v2_pro.png'],
]) {
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 2 });
  await page.goto(`file://${path.join(__dirname, 'cover_v2_pro.html')}?mode=${mode}`, { waitUntil: 'load' });
  await page.waitForFunction(() => window.__coverReady === true, { timeout: 15000 });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(150);
  const out = path.join(__dirname, fname);
  await page.screenshot({ path: out, type: 'png' });
  await page.close();
  console.log(`✅ ${mode} Museum-Grade Viral Cover saved -> ${out}`);
}
await browser.close();
