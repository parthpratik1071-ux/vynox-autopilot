#!/usr/bin/env node
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '../..');
const require = createRequire(path.join(REPO_ROOT, 'engine3d/vfx_mesh/package.json'));
const puppeteer = require('puppeteer-core');

const MIME = { '.html': 'text/html', '.js': 'application/javascript', '.glb': 'model/gltf-binary', '.png': 'image/png', '.jpg': 'image/jpeg' };
const FPS = 24;
const TOTAL_SECONDS = 60;

const server = http.createServer((req, res) => {
  const url = (req.url || '/').split('?')[0];
  let fp;
  if (url === '/' || url === '/shakti_3d_stage.html') fp = path.join(__dirname, 'shakti_3d_stage.html');
  else if (url.startsWith('/three/')) fp = path.join(REPO_ROOT, 'engine3d/vfx_mesh/node_modules/three', url.slice(7));
  else if (url.startsWith('/models/')) fp = path.join(REPO_ROOT, 'engine3d/vfx_mesh/models', url.slice(8));
  else { res.writeHead(404); return res.end('404'); }
  if (!fs.existsSync(fp)) { res.writeHead(404); return res.end('404'); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(fp)] || 'application/octet-stream' });
  fs.createReadStream(fp).pipe(res);
});

await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;
console.log(`🌐 Shakti 3D Studio server listening on http://127.0.0.1:${port}`);

const outDir = path.join(__dirname, 'output');
fs.mkdirSync(outDir, { recursive: true });

const browser = await puppeteer.launch({
  executablePath: '/usr/bin/google-chrome',
  headless: 'new',
  args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-webgl', '--window-size=1080,1920']
});

async function renderClip(clipIdx, startSec, durSec) {
  const clipMp4 = path.join(outDir, `clip_${clipIdx}.mp4`);
  const frames = Math.round(durSec * FPS);
  const page = await browser.newPage();
  await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
  await page.goto(`http://127.0.0.1:${port}/shakti_3d_stage.html`, { waitUntil: 'networkidle0' });
  await page.waitForFunction(() => window.STAGE_READY === true);

  const ff = spawn('ffmpeg', [
    '-y', '-f', 'image2pipe', '-vcodec', 'mjpeg', '-r', String(FPS), '-i', 'pipe:0',
    '-c:v', 'libx264', '-preset', 'fast', '-crf', '17', '-pix_fmt', 'yuv420p',
    clipMp4
  ], { stdio: ['pipe', 'ignore', 'pipe'] });

  let ffErr = '';
  ff.stderr.on('data', d => ffErr += d.toString());

  for (let i = 0; i < frames; i++) {
    const t = startSec + i / FPS;
    const dataUrl = await page.evaluate((ts) => {
      window.RENDER_AT_TIME(ts);
      return document.querySelector('canvas').toDataURL('image/jpeg', 0.92);
    }, t);
    const buf = Buffer.from(dataUrl.split(',')[1], 'base64');
    if (!ff.stdin.write(buf)) {
      await new Promise(r => ff.stdin.once('drain', r));
    }
    if ((i + 1) % 60 === 0 || i === frames - 1) {
      console.log(`🎬 [Clip ${clipIdx}/6] Rendered frame ${i + 1}/${frames}`);
    }
  }
  ff.stdin.end();
  await new Promise((resolve, reject) => {
    ff.on('close', c => c === 0 ? resolve() : reject(new Error(`FFmpeg clip ${clipIdx} exit ${c}: ${ffErr.slice(-300)}`)));
  });
  await page.close();
  return clipMp4;
}

try {
  // Render in 2 parallel batches of 3 clips so CPU renders 3x faster smoothly
  console.log('🚀 Batch 1: Rendering Clips 1, 2, 3 in parallel...');
  const b1 = await Promise.all([
    renderClip(1, 0, 10),
    renderClip(2, 10, 10),
    renderClip(3, 20, 10),
  ]);
  console.log('🚀 Batch 2: Rendering Clips 4, 5, 6 in parallel...');
  const b2 = await Promise.all([
    renderClip(4, 30, 10),
    renderClip(5, 40, 10),
    renderClip(6, 50, 10),
  ]);
  console.log('✅ All 6 3D Clips rendered:', [...b1, ...b2].map(p => path.basename(p)).join(', '));
} finally {
  await browser.close();
  server.close();
}
