// Copies the shop v3 design (juice-store-designs/shop-v3, outside this repo) into
// frontend/public/akara/shop-v3/ for go-live, with asset paths made absolute so the
// page works at /shop, /shop/{handle} and /products/{handle}.
//   node scripts/build-shop-v3.mjs          write the copy
//   node scripts/build-shop-v3.mjs --check  exit 1 if the copy is missing or stale
import fs from 'node:fs';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '..');
const src = path.resolve(root, '../juice-store-designs');
const out = path.join(root, 'frontend/public/akara/shop-v3');
const BASE = '/akara/shop-v3/';
const check = process.argv.includes('--check');

export function transform(html) {
  return html
    .replaceAll('const ART="../deities/web/";', `const ART="${BASE}deities/";`)
    .replaceAll('"brand/', `"${BASE}brand/`);
}

const files = [];
const html = transform(fs.readFileSync(path.join(src, 'shop-v3/index.html'), 'utf8'));
if (/["(]brand\/|\.\.\/deities\//.test(html)) { console.error('build-shop-v3: a relative asset path is left'); process.exit(1); }
files.push(['index.html', Buffer.from(html)]);
for (const f of fs.readdirSync(path.join(src, 'shop-v3/brand')))
  files.push([`brand/${f}`, fs.readFileSync(path.join(src, 'shop-v3/brand', f))]);
// Only the art the page asks for: {theme}-{deity}.webp for the Murti themes (+ rudra fallback), and thumbs.
for (const f of fs.readdirSync(path.join(src, 'deities/web')))
  if (/^(astro|astrodark|rudra|bagla|thumb)-[a-z]+\.webp$/.test(f))
    files.push([`deities/${f}`, fs.readFileSync(path.join(src, 'deities/web', f))]);

let stale = [];
for (const [rel, buf] of files) {
  const dest = path.join(out, rel);
  const same = fs.existsSync(dest) && fs.readFileSync(dest).equals(buf);
  if (same) continue;
  if (check) { stale.push(rel); continue; }
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  fs.writeFileSync(dest, buf);
}
if (check && stale.length) { console.error(`shop-v3 copy is stale (run node scripts/build-shop-v3.mjs): ${stale.join(', ')}`); process.exit(1); }
console.log(check ? `shop-v3 copy current (${files.length} files)` : `shop-v3 copy written to ${path.relative(root, out)} (${files.length} files)`);
