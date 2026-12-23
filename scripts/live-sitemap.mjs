// Is each page in the LIVE sitemap? check-site.mjs only reads our copy of the list; the live one is
// written by the akara-times-daily Lambda, which can run older code or fail (2026-12-21: both).
//   node scripts/live-sitemap.mjs <keys under frontend/public>   check those pages (ship.sh does this)
//   node scripts/live-sitemap.mjs                                check every indexable page
// Exit 0 = all listed. Exit 4 = the page is live but Google's list does not have it.
import fs from 'node:fs';
import path from 'node:path';

const pub = path.resolve(import.meta.dirname, '../frontend/public');
const SITE = 'https://www.akara.studio';
const args = process.argv.slice(2);
const keys = (args.length ? args : fs.readdirSync(pub, { recursive: true })).filter(k =>
  k.endsWith('.html') && k !== 'index.html' && !/^(akara|auth)\//.test(k) && !/^google[0-9a-f]{16}\.html$/.test(k)
  && !/noindex/i.test(fs.readFileSync(path.join(pub, k), 'utf8')));
if (!keys.length) process.exit(0);

const locs = async f => {
  const r = await fetch(`${SITE}/${f}?v=${Date.now()}`);
  const body = await r.text();
  if (!r.ok || !/<urlset/.test(body)) { console.error(`cannot read the live ${f}`); process.exit(4); }
  return [...body.matchAll(/<loc>([^<]+)/g)].map(m => m[1]);
};
const listed = new Set([...await locs('sitemap.xml'), ...await locs('sitemap-darshan.xml')]);
const missing = keys.map(k => `${SITE}/${k.slice(0, -5)}`).filter(u => !listed.has(u));
for (const u of missing) console.error(`NOT IN LIVE SITEMAP  ${u}`);
if (missing.length) {
  console.error('The files are live, but Google\'s list misses them. /darshan/* comes from lambdas/darshan_snapshot/pages.js; '
    + 'every other page from the akara-times-daily Lambda (patch the downloaded LIVE zip, memory: project_akara_times_daily).');
  process.exit(4);
}
console.log(`live sitemap ok: ${keys.length} page(s) listed`);
