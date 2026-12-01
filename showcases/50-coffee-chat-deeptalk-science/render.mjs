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

const LOCAL_FFMPEG = path.join(os.homedir(), '.local/bin/ffmpeg');
const FFMPEG = process.env.FFMPEG_BIN || (fs.existsSync(LOCAL_FFMPEG) ? LOCAL_FFMPEG : 'ffmpeg');
const CHROME = process.env.CHROME_BIN || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const FPS = 60;
const NUM_WORKERS = 6;

const meta = JSON.parse(fs.readFileSync(path.join(__dirname, 'timeline_meta.json'), 'utf8'));
const TOTAL = meta.total_duration;
const TOTAL_FRAMES = Math.ceil(TOTAL * FPS);
const CLEAN_MP4 = path.join(__dirname, 'master_clean.mp4');
const FINAL_MP4 = path.join(__dirname, 'Vibe知识大赏_为什么都在约CoffeeChat_DeepTalk的价值_骁清Finn.mp4');
const AUDIO_WAV = path.join(__dirname, 'audio_fish/master_audio_48k.wav');

async function main() {
  console.log(`🎬 Café Cinema 60fps Renderer: ${NUM_WORKERS} workers | ${TOTAL_FRAMES} frames (${TOTAL}s @ ${FPS}fps)...`);
  const browser = await chromium.launch({
    ...(fs.existsSync(CHROME) ? { executablePath: CHROME } : {}), headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--use-gl=angle', '--use-angle=metal']
  });
  const pages = [];
  for (let w = 0; w < NUM_WORKERS; w++) {
    const p = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
    await p.goto(`file://${path.join(__dirname, 'index.html')}`, { waitUntil: 'load' });
    await p.waitForFunction(() => window.__ready === true, { timeout: 25000 });
    pages.push(p);
  }

  const ff = spawn(FFMPEG, [
    '-y', '-f', 'image2pipe', '-vcodec', 'mjpeg', '-r', String(FPS), '-i', '-',
    '-vf', 'noise=alls=3:allf=t+u',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
    '-r', String(FPS), CLEAN_MP4
  ], { stdio: ['pipe', 'inherit', 'pipe'] });
  let ffErr = '';
  ff.stderr.on('data', d => { ffErr += d.toString().slice(-400); });

  const t0 = Date.now();
  const BATCH = NUM_WORKERS * 2;
  for (let base = 0; base < TOTAL_FRAMES; base += BATCH) {
    const count = Math.min(BATCH, TOTAL_FRAMES - base);
    const promises = Array.from({ length: count }, (_, idx) => {
      const f = base + idx;
      const p = pages[idx % NUM_WORKERS];
      return p.evaluate((ts) => {
        window.renderFrame(ts);
        return document.getElementById('out').toDataURL('image/jpeg', 0.91).slice(23);
      }, f / FPS);
    });
    const b64s = await Promise.all(promises);
    for (const b64 of b64s) {
      if (!ff.stdin.write(Buffer.from(b64, 'base64'))) {
        await new Promise(r => ff.stdin.once('drain', r));
      }
    }
    const done = base + count;
    if (done % 600 === 0 || done === TOTAL_FRAMES) {
      const el = (Date.now() - t0) / 1000;
      console.log(`  Frame ${done}/${TOTAL_FRAMES} (${(done / TOTAL_FRAMES * 100).toFixed(1)}%) | ${el.toFixed(1)}s | ${(done / el).toFixed(1)} fps`);
    }
  }
  ff.stdin.end();
  await new Promise((res, rej) => ff.on('close', c => c === 0 ? res() : rej(new Error(ffErr))));
  await browser.close();

  const mux = spawn(FFMPEG, [
    '-y', '-i', CLEAN_MP4, '-i', AUDIO_WAV,
    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000',
    '-movflags', '+faststart', '-shortest', FINAL_MP4
  ], { stdio: 'inherit' });
  await new Promise((res, rej) => mux.on('close', c => c === 0 ? res() : rej(new Error(`mux ${c}`))));

  const mb = (fs.statSync(FINAL_MP4).size / 1024 / 1024).toFixed(1);
  console.log(`🎉 Coffee Chat & Deep Talk Master MP4 ready (${mb} MB, Native 60fps): ${FINAL_MP4}`);
}
main().catch(e => { console.error(e); process.exit(1); });
