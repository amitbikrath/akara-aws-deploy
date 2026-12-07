// Local preview of frontend/public/ that routes like the live CloudFront site:
// /rudrashtakam serves rudrashtakam.html, / serves akara/index.html, and every file kind
// gets the same Content-Type ship.sh uploads. Used by launch.json "public-static".
//   node scripts/serve-public.mjs [port]
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';

const pub = path.resolve(import.meta.dirname, '../frontend/public');
const port = Number(process.argv[2] || 4321);
const TYPES = {
  html: 'text/html; charset=utf-8', js: 'text/javascript; charset=utf-8', jsx: 'text/babel; charset=utf-8',
  css: 'text/css; charset=utf-8', json: 'application/json', xml: 'application/xml',
  webp: 'image/webp', jpg: 'image/jpeg', jpeg: 'image/jpeg', png: 'image/png', svg: 'image/svg+xml',
  woff2: 'font/woff2', mp3: 'audio/mpeg', mp4: 'video/mp4',
};

function resolve(urlPath) {
  const p = path.join(pub, decodeURIComponent(urlPath));
  if (!p.startsWith(pub)) return null;
  for (const c of urlPath === '/' ? [path.join(pub, 'akara/index.html')] : [p, p + '.html', path.join(p, 'index.html')])
    if (fs.existsSync(c) && fs.statSync(c).isFile()) return c;
  return null;
}

http.createServer((req, res) => {
  const file = resolve(req.url.split('?')[0]);
  if (!file) { res.writeHead(404, { 'Content-Type': 'text/plain' }); return res.end('not found'); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(file).slice(1)] || 'application/octet-stream', 'Cache-Control': 'no-cache' });
  fs.createReadStream(file).pipe(res);
}).listen(port, () => console.log(`frontend/public on http://localhost:${port}`));
