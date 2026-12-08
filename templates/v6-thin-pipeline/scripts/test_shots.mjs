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
const argv = process.argv.slice(2);
const rootIdx = argv.indexOf('--root');
const ROOT = rootIdx !== -1 && argv[rootIdx + 1]
  ? path.resolve(argv[rootIdx + 1])
  : path.resolve(__dirname, '..');
const STRICT = argv.includes('--strict');
const CHROME = process.env.CHROME_BIN || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const meta = JSON.parse(fs.readFileSync(path.join(ROOT, 'src/timeline_meta.json'), 'utf8'));
const W = Number(meta.width || 1920);
const H = Number(meta.height || 1080);
const H_SAFE = Math.round(H * 0.80); // Clean Feed: bottom 20% reserved for JianYing subtitles
const SHOTS_DIR = path.join(ROOT, 'assets/scratch/shots');
fs.mkdirSync(SHOTS_DIR, { recursive: true });

// 1. Build shot inspection list (custom qc_points OR auto-derived across lines + blackouts + slams)
const points = [];
if (Array.isArray(meta.qc_points) && meta.qc_points.length > 0) {
  for (const qp of meta.qc_points) {
    points.push({ name: qp.name, ts: Number(qp.ts), kind: qp.kind || 'shot' });
  }
} else {
  for (const st of meta.stages || []) {
    if (st.slam_at > st.silence_start) {
      points.push({ name: `st${st.stage}_${st.code.toLowerCase()}_blackout`, ts: (st.silence_start + st.slam_at) * 0.5, kind: 'blackout' });
      points.push({ name: `st${st.stage}_${st.code.toLowerCase()}_slam`, ts: st.slam_at + 0.26, kind: 'slam' });
    }
  }
  if (Array.isArray(meta.finale_silence) && meta.finale_silence.length === 2) {
    points.push({ name: 'finale_blackout', ts: (meta.finale_silence[0] + meta.finale_silence[1]) * 0.5, kind: 'blackout' });
  }
  for (const ln of meta.lines || []) {
    points.push({ name: `${ln.id.toLowerCase()}`, ts: ln.start + ln.duration * 0.78, kind: 'shot' });
  }
  points.sort((a, b) => a.ts - b.ts);
}

// 2. Chief-Editor Pacing Audit (flag >9s holds)
const longHolds = (meta.lines || []).filter((l) => Number(l.duration) > 9.0);
if (longHolds.length > 0) {
  console.log(`⏱  Pacing Audit: ${longHolds.length} line(s) > 9.0s — ensure mid-line sub-cuts or Kit.stepIndex() progression:`);
  for (const l of longHolds) {
    console.log(`   - ${l.id}: ${Number(l.duration).toFixed(2)}s (${l.tts.slice(0, 28)}...)`);
  }
}

const browser = await chromium.launch({
  ...(fs.existsSync(CHROME) ? { executablePath: CHROME } : {}),
  headless: true,
  args: ['--no-sandbox', '--use-gl=angle', '--use-angle=metal'],
});
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
await page.goto(`file://${path.join(ROOT, 'src/index.html')}`, { waitUntil: 'load' });
await page.waitForFunction(() => window.__ready === true, { timeout: 20000 });

let boundsErrors = 0;
let blackoutErrors = 0;

for (let idx = 0; idx < points.length; idx++) {
  const pt = points[idx];
  const { b64, issues, meanLuma } = await page.evaluate(({ t, w, h, hSafe, kind }) => {
    window.__qcBounds = [];
    window.renderFrame(t);
    const issues = window.Kit.checkOverlaps(w, hSafe, 24);
    window.__qcBounds = null;

    let meanLuma = null;
    if (kind === 'blackout') {
      const cv = document.getElementById('out');
      const g = cv.getContext('2d');
      const cols = 16, rows = 9;
      let sum = 0, cnt = 0;
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const px = Math.round(((c + 0.5) / cols) * w);
          const py = Math.round(((r + 0.5) / rows) * h);
          const d = g.getImageData(px, py, 1, 1).data;
          sum += 0.2126 * d[0] + 0.7152 * d[1] + 0.0722 * d[2];
          cnt++;
        }
      }
      meanLuma = sum / (cnt || 1);
    }

    return {
      b64: document.getElementById('out').toDataURL('image/jpeg', 0.92).slice(23),
      issues,
      meanLuma,
    };
  }, { t: pt.ts, w: W, h: H, hSafe: H_SAFE, kind: pt.kind });

  const fname = `${String(idx + 1).padStart(2, '0')}_${pt.name}.jpg`;
  const out = path.join(SHOTS_DIR, fname);
  fs.writeFileSync(out, Buffer.from(b64, 'base64'));

  if (issues.length > 0) {
    boundsErrors += issues.length;
    console.log(`⚠️  [${fname}] @ ${pt.ts.toFixed(2)}s -> ${issues.length} Clean-Feed/overlap issue(s):`, JSON.stringify(issues));
  }
  if (pt.kind === 'blackout' && meanLuma !== null && meanLuma > 12) {
    blackoutErrors += 1;
    console.log(`⚠️  [${fname}] @ ${pt.ts.toFixed(2)}s -> Blackout NOT pure black! meanLuma=${meanLuma.toFixed(1)} (must <= 12)`);
  }
  if (issues.length === 0 && (pt.kind !== 'blackout' || (meanLuma !== null && meanLuma <= 12))) {
    const extra = pt.kind === 'blackout' ? ` | blackout luma=${meanLuma.toFixed(1)}` : '';
    console.log(`✓ [${fname}] @ ${pt.ts.toFixed(2)}s (0 issues${extra})`);
  }
}

await browser.close();
console.log(`\nQC Summary: ${points.length} frames inspected | bounds/CleanFeed issues: ${boundsErrors} | blackout leaks: ${blackoutErrors}`);
if (STRICT && (boundsErrors > 0 || blackoutErrors > 0)) {
  process.exit(1);
}
