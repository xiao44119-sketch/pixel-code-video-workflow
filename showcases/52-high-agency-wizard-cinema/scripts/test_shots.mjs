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

const meta = JSON.parse(fs.readFileSync(path.join(ROOT, 'src/timeline_meta.json'), 'utf8'));
const byId = Object.fromEntries(meta.lines.map((l) => [l.id, l]));
const stById = Object.fromEntries(meta.stages.map((s) => [s.stage, s]));
const SHOTS_DIR = path.join(ROOT, 'assets/scratch/shots');
fs.mkdirSync(SHOTS_DIR, { recursive: true });

const POINTS = [
  ['01_s01_stamp',          byId.S01.start + byId.S01.duration * 0.88],
  ['02_s02_anxiety_shield', byId.S02.start + byId.S02.duration * 0.72],
  ['03_s03_high_agency',    byId.S03.start + byId.S03.duration * 0.72],
  ['04_ch01_blackout',      stById[1].silence_start + 0.14],
  ['05_ch01_slam',          stById[1].slam_at + 0.28],
  ['06_s04_50pct_cord',     byId.S04.start + byId.S04.duration * 0.74],
  ['07_s05_prussian_paper', byId.S05.start + byId.S05.duration * 0.65],
  ['08_s06_seligman_cage',  byId.S06.start + byId.S06.duration * 0.72],
  ['09_s07_claw_gauge',     byId.S07.start + byId.S07.duration * 0.80],
  ['10_s08_chief_sci',      byId.S08.start + byId.S08.duration * 0.78],
  ['11_s10_ai_average',     byId.S10.start + byId.S10.duration * 0.82],
  ['12_s11_spotlight',      byId.S11.start + byId.S11.duration * 0.75],
  ['13_s12_shakespeare',    byId.S12.start + byId.S12.duration * 0.80],
  ['14_s13_niche_cards',    byId.S13.start + byId.S13.duration * 0.85],
  ['15_s14_agi_question',   byId.S14.start + byId.S14.duration * 0.62],
  ['16_s16_rocket_time',    byId.S16.start + byId.S16.duration * 0.78],
  ['17_s17_5engines_sweep', byId.S17.start + byId.S17.duration * 0.72],
  ['18_s18_game_art',       byId.S18.start + byId.S18.duration * 0.82],
  ['19_s19_lv10_mobius',    byId.S19.start + byId.S19.duration * 0.76],
  ['20_s20_flywheel_step3', byId.S20.start + byId.S20.duration * 0.60],
  ['21_s21_all_active',     byId.S21.start + byId.S21.duration * 0.65],
  ['22_s22_finale_subject', byId.S22.start + byId.S22.duration * 0.82],
];

const browser = await chromium.launch({
  ...(fs.existsSync(CHROME) ? { executablePath: CHROME } : {}),
  headless: true,
  args: ['--no-sandbox', '--use-gl=angle', '--use-angle=metal'],
});
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
await page.goto(`file://${path.join(ROOT, 'src/index.html')}`, { waitUntil: 'load' });
await page.waitForFunction(() => window.__ready === true, { timeout: 15000 });

let totalIssues = 0;
for (const [name, ts] of POINTS) {
  const { b64, issues } = await page.evaluate((t) => {
    window.__qcBounds = [];
    window.renderFrame(t);
    const issues = window.Kit.checkOverlaps(1920, 865, 24);
    window.__qcBounds = null;
    return {
      b64: document.getElementById('out').toDataURL('image/jpeg', 0.92).slice(23),
      issues,
    };
  }, ts);
  const out = path.join(SHOTS_DIR, `${name}.jpg`);
  fs.writeFileSync(out, Buffer.from(b64, 'base64'));
  if (issues.length > 0) {
    totalIssues += issues.length;
    console.log(`⚠️  QC Shot ${name} @ ${ts.toFixed(2)}s -> ${issues.length} text issues:`, JSON.stringify(issues));
  } else {
    console.log(`✓ QC Shot ${name} @ ${ts.toFixed(2)}s (0 collisions) -> ${out}`);
  }
}
await browser.close();
console.log(`\nQC Summary: ${POINTS.length} keyframes inspected | Total bounds/overlap issues: ${totalIssues}`);
