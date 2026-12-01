import { createRequire } from 'module';
import { spawn } from 'child_process';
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

const LOCAL_FFMPEG = path.join(os.homedir(), '.local/bin/ffmpeg');
const FFMPEG = process.env.FFMPEG_BIN || (fs.existsSync(LOCAL_FFMPEG) ? LOCAL_FFMPEG : 'ffmpeg');
const CHROME = process.env.CHROME_BIN || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const NUM_WORKERS = Number(process.env.RENDER_WORKERS || 6);

const metaPath = path.join(ROOT, 'src/timeline_meta.json');
const meta = JSON.parse(fs.readFileSync(metaPath, 'utf8'));
const FPS = Number(meta.fps || 60);
const W = Number(meta.width || 1920);
const H = Number(meta.height || 1080);
const TOTAL = Number(meta.total_duration);
const TOTAL_FRAMES = Math.ceil(TOTAL * FPS);
const OUT_NAME = (meta.output_name || meta.title || path.basename(ROOT)).replace(/[^\w\u4e00-\u9fff-]+/g, '_');

const SCRATCH_DIR = path.join(ROOT, 'assets/scratch');
const OUT_DIR = path.join(ROOT, 'out');
fs.mkdirSync(SCRATCH_DIR, { recursive: true });
fs.mkdirSync(OUT_DIR, { recursive: true });

const CLEAN_MP4 = path.join(SCRATCH_DIR, 'master_clean.mp4');
const FINAL_MP4 = path.join(OUT_DIR, `${OUT_NAME}.mp4`);
const AUDIO_WAV = path.join(ROOT, 'assets/generated/master_audio_48k.wav');

async function main() {
  console.log(`🎬 V6 Renderer: ${NUM_WORKERS} workers | ${W}x${H} @ ${FPS}fps | ${TOTAL_FRAMES} frames (${TOTAL}s)`);
  const browser = await chromium.launch({
    ...(fs.existsSync(CHROME) ? { executablePath: CHROME } : {}),
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--use-gl=angle', '--use-angle=metal'],
  });
  const pages = [];
  for (let w = 0; w < NUM_WORKERS; w++) {
    const p = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
    await p.goto(`file://${path.join(ROOT, 'src/index.html')}`, { waitUntil: 'load' });
    await p.waitForFunction(() => window.__ready === true, { timeout: 25000 });
    pages.push(p);
  }

  const ff = spawn(FFMPEG, [
    '-y', '-f', 'image2pipe', '-vcodec', 'mjpeg', '-r', String(FPS), '-i', '-',
    '-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,format=yuv420p',
    '-c:v', 'libx264', '-preset', 'fast', '-crf', '18',
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
    '-r', String(FPS), CLEAN_MP4,
  ], { stdio: ['pipe', 'inherit', 'pipe'] });

  let ffErr = '';
  ff.stderr.on('data', (d) => { ffErr += d.toString().slice(-500); });

  const t0 = Date.now();
  const BATCH = NUM_WORKERS * 2;
  for (let base = 0; base < TOTAL_FRAMES; base += BATCH) {
    const count = Math.min(BATCH, TOTAL_FRAMES - base);
    const promises = Array.from({ length: count }, (_, idx) => {
      const f = base + idx;
      const p = pages[idx % NUM_WORKERS];
      return p.evaluate((ts) => {
        window.renderFrame(ts);
        return document.getElementById('out').toDataURL('image/jpeg', 0.96).slice(23);
      }, f / FPS);
    });
    const b64s = await Promise.all(promises);
    for (const b64 of b64s) {
      if (!ff.stdin.write(Buffer.from(b64, 'base64'))) {
        await new Promise((r) => ff.stdin.once('drain', r));
      }
    }
    const done = base + count;
    if (done % 600 === 0 || done === TOTAL_FRAMES) {
      const el = (Date.now() - t0) / 1000;
      console.log(`  Frame ${done}/${TOTAL_FRAMES} (${((done / TOTAL_FRAMES) * 100).toFixed(1)}%) | ${el.toFixed(1)}s | ${(done / el).toFixed(1)} fps`);
    }
  }
  ff.stdin.end();
  await new Promise((res, rej) => ff.on('close', (c) => (c === 0 ? res() : rej(new Error(ffErr)))));
  await browser.close();

  if (fs.existsSync(AUDIO_WAV)) {
    const mux = spawn(FFMPEG, [
      '-y', '-i', CLEAN_MP4, '-i', AUDIO_WAV,
      '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000',
      '-movflags', '+faststart', '-shortest', FINAL_MP4,
    ], { stdio: 'inherit' });
    await new Promise((res, rej) => mux.on('close', (c) => (c === 0 ? res() : rej(new Error(`mux ${c}`)))));
    fs.unlinkSync(CLEAN_MP4);
  } else {
    fs.renameSync(CLEAN_MP4, FINAL_MP4);
  }

  const mb = (fs.statSync(FINAL_MP4).size / 1024 / 1024).toFixed(1);
  console.log(`🎉 Master MP4 ready (${mb} MB, ${FPS}fps, BT.709): ${FINAL_MP4}`);
}

main().catch((e) => { console.error(e); process.exit(1); });
