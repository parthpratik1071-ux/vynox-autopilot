#!/usr/bin/env node
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '../..');

const MIME_TYPES = {
  '.html': 'text/html',
  '.js': 'application/javascript',
  '.mjs': 'application/javascript',
  '.json': 'application/json',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.wasm': 'application/wasm'
};

function startStaticServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const cleanUrl = (req.url || '/').split('?')[0];
      let filePath;
      if (cleanUrl === '/' || cleanUrl === '/vfx_stage.html') {
        filePath = path.join(__dirname, 'vfx_stage.html');
      } else if (cleanUrl.startsWith('/three/')) {
        filePath = path.join(__dirname, 'node_modules/three', cleanUrl.slice('/three/'.length));
      } else if (cleanUrl.startsWith('/models/')) {
        filePath = path.join(__dirname, 'models', cleanUrl.slice('/models/'.length));
      } else if (cleanUrl.startsWith('/repo/')) {
        filePath = path.join(REPO_ROOT, cleanUrl.slice('/repo/'.length));
      } else {
        filePath = path.join(__dirname, cleanUrl.replace(/^\/+/, ''));
      }

      if (!fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
        res.writeHead(404);
        res.end('Not Found');
        return;
      }

      const ext = path.extname(filePath).toLowerCase();
      res.writeHead(200, { 'Content-Type': MIME_TYPES[ext] || 'application/octet-stream' });
      fs.createReadStream(filePath).pipe(res);
    });

    server.listen(0, '127.0.0.1', () => {
      const addr = server.address();
      resolve({ server, port: addr.port });
    });
  });
}

function toStageUrl(p) {
  if (!p) return null;
  if (p.startsWith('http://') || p.startsWith('https://') || p.startsWith('/')) {
    return p;
  }
  const abs = path.resolve(REPO_ROOT, p);
  const modelsDir = path.join(__dirname, 'models');
  if (abs.startsWith(modelsDir)) {
    return '/models/' + path.relative(modelsDir, abs).replace(/\\/g, '/');
  }
  return '/repo/' + path.relative(REPO_ROOT, abs).replace(/\\/g, '/');
}

async function main() {
  const args = process.argv.slice(2);
  if (args.length < 1) {
    console.error('Usage: node render_vfx.mjs <config.json>');
    process.exit(1);
  }

  const rawCfg = JSON.parse(fs.readFileSync(args[0], 'utf8'));
  const width = rawCfg.width || 1080;
  const height = rawCfg.height || 1920;
  const fps = rawCfg.fps || 30;
  const duration = rawCfg.duration || 5.0;
  const totalFrames = Math.round(duration * fps);
  const outMp4 = path.resolve(REPO_ROOT, rawCfg.output || 'engine3d/vfx_mesh/vfx_output.mp4');
  fs.mkdirSync(path.dirname(outMp4), { recursive: true });

  // Normalize asset paths to local server URLs
  const stageCfg = { ...rawCfg, width, height };
  if (stageCfg.bg) stageCfg.bgUrl = toStageUrl(stageCfg.bg);
  if (stageCfg.depth) stageCfg.depthUrl = toStageUrl(stageCfg.depth);
  if (stageCfg.model) stageCfg.modelUrl = toStageUrl(stageCfg.model);
  if (Array.isArray(stageCfg.models)) {
    stageCfg.models = stageCfg.models.map((m) => ({
      ...m,
      url: toStageUrl(m.url || m.model)
    }));
  }

  const { server, port } = await startStaticServer();
  console.log(`🌐 Local Three.js 3D server on http://127.0.0.1:${port}`);

  const chromePath = process.env.CHROME_BIN || '/usr/bin/google-chrome';
  const browser = await puppeteer.launch({
    executablePath: chromePath,
    headless: 'new',
    args: [
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--use-gl=angle',
      '--use-angle=swiftshader',
      '--enable-unsafe-swiftshader',
      '--enable-webgl',
      '--ignore-gpu-blocklist',
      `--window-size=${width},${height}`
    ]
  });

  try {
    const page = await browser.newPage();
    await page.setViewport({ width, height, deviceScaleFactor: 1 });
    page.on('console', (msg) => {
      if (msg.type() === 'error') console.error('[WebGL Console Error]', msg.text());
    });
    page.on('pageerror', (err) => console.error('[WebGL Page Error]', err.message));

    await page.goto(`http://127.0.0.1:${port}/vfx_stage.html`, { waitUntil: 'networkidle0' });
    const state = await page.evaluate(async (cfg) => {
      return await window.INIT_STAGE(cfg);
    }, stageCfg);

    console.log(`🦴 Three.js Stage Ready! Actor animations:`, JSON.stringify(state.animations));

    // Pipe PNG frames directly to FFmpeg
    const ffmpegArgs = [
      '-y',
      '-f', 'image2pipe',
      '-vcodec', 'png',
      '-r', String(fps),
      '-i', 'pipe:0',
      '-c:v', 'libx264',
      '-preset', 'medium',
      '-crf', '18',
      '-pix_fmt', 'yuv420p',
      outMp4
    ];

    const ffmpeg = spawn('ffmpeg', ffmpegArgs, { stdio: ['pipe', 'ignore', 'pipe'] });
    let ffErr = '';
    ffmpeg.stderr.on('data', (d) => { ffErr += d.toString(); });

    const canvasEl = await page.$('canvas');
    for (let i = 0; i < totalFrames; i++) {
      const t = i / fps;
      const progress = totalFrames > 1 ? i / (totalFrames - 1) : 0;
      await page.evaluate((timeSec, prog) => {
        window.RENDER_FRAME(timeSec, prog);
      }, t, progress);

      const pngBuf = await canvasEl.screenshot({ type: 'png', omitBackground: !!stageCfg.transparentBg });
      const ok = ffmpeg.stdin.write(pngBuf);
      if (!ok) {
        await new Promise((res) => ffmpeg.stdin.once('drain', res));
      }
      if ((i + 1) % 30 === 0 || i === totalFrames - 1) {
        console.log(`🎞️ Rendered 3D frame ${i + 1}/${totalFrames}`);
      }
    }

    ffmpeg.stdin.end();
    await new Promise((resolve, reject) => {
      ffmpeg.on('close', (code) => {
        if (code === 0) resolve();
        else reject(new Error(`FFmpeg exited ${code}: ${ffErr.slice(-500)}`));
      });
    });

    console.log(`✅ 3D Skeletal/VFX MP4 rendered: ${outMp4}`);
  } finally {
    await browser.close();
    server.close();
  }
}

main().catch((err) => {
  console.error('❌ render_vfx.mjs failed:', err);
  process.exit(1);
});
