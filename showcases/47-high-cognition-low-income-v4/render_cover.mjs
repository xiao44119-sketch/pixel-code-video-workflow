import { createRequire } from 'module';
import path from 'path';
import { fileURLToPath } from 'url';

const require = createRequire('/Users/mlx/Desktop/IP/finn-video-v2/package.json');
const { chromium } = require('playwright');
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const browser = await chromium.launch({ executablePath: CHROME, headless: true, args: ['--no-sandbox'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 2 });
await page.goto(`file://${path.join(__dirname, 'cover_9x16.html')}`, { waitUntil: 'load' });
await page.waitForFunction(() => window.__coverReady === true, { timeout: 15000 });
await page.evaluate(() => document.fonts.ready);
await page.waitForTimeout(150);

const out = path.join(__dirname, 'cover.png');
await page.screenshot({ path: out, type: 'png' });
await browser.close();
console.log(`✅ V4 9:16 Vertical Cover saved -> ${out}`);
