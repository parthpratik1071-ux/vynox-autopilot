import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '../..');
const require = createRequire(path.join(REPO_ROOT, 'engine3d/vfx_mesh/package.json'));
const puppeteer = require('puppeteer-core');

const MIME = { '.html': 'text/html', '.js': 'application/javascript', '.glb': 'model/gltf-binary', '.png': 'image/png', '.jpg': 'image/jpeg' };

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

const browser = await puppeteer.launch({
  executablePath: '/usr/bin/google-chrome',
  headless: 'new',
  args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-webgl', '--window-size=1080,1920']
});

try {
  const page = await browser.newPage();
  await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
  await page.goto(`http://127.0.0.1:${port}/shakti_3d_stage.html`, { waitUntil: 'networkidle0' });
  await page.waitForFunction(() => window.STAGE_READY === true);
  const anims = await page.evaluate(() => window.ANIMATIONS);
  console.log('Loaded Soldier.glb animations:', anims);

  const outDir = path.join(__dirname, 'output/snapshots');
  fs.mkdirSync(outDir, { recursive: true });
  for (const t of [7, 14, 27, 37, 45, 57]) {
    const dataUrl = await page.evaluate((ts) => {
      window.RENDER_AT_TIME(ts);
      return document.querySelector('canvas').toDataURL('image/jpeg', 0.92);
    }, t);
    const b64 = dataUrl.split(',')[1];
    fs.writeFileSync(path.join(outDir, `snap_${t}s.jpg`), Buffer.from(b64, 'base64'));
    console.log(`Saved snap_${t}s.jpg`);
  }
} finally {
  await browser.close();
  server.close();
}
