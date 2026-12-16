// Link previews for shop product links (X, WhatsApp, Facebook, Pinterest, Slack...).
// /shop/{handle} serves one shared page, so every product link showed the shop's T-shirt picture.
// This writes one small page per product with that product's title, text and picture:
//   frontend/public/akara/shop-v3/og/{handle}.html
// The CloudFront Function akara-www-url-rewrite sends link-preview bots (only bots) to it.
//   node scripts/shop-og-pages.mjs           write the pages for every product on the shop
//   node scripts/shop-og-pages.mjs --check   exit 1 if a product has no page or a page is stale
// Run it after adding a product, then ship the new pages with ship.sh.
import fs from 'node:fs';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '..');
const out = path.join(root, 'frontend/public/akara/shop-v3/og');
const page = fs.readFileSync(path.join(root, 'frontend/public/akara/shop-v3/index.html'), 'utf8');
const m = page.match(/const SHOP=\{domain:"([^"]+)",version:"([^"]+)",token:"([^"]+)"\}/);
if (!m) { console.error('shop-og-pages: SHOP config not found in shop-v3/index.html'); process.exit(1); }
const [, domain, version, token] = m;
const check = process.argv.includes('--check');

async function products() {
  const all = [];
  let after = null;
  for (;;) {
    const r = await fetch(`https://${domain}/api/${version}/graphql.json`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Shopify-Storefront-Access-Token': token },
      body: JSON.stringify({
        query: `query($after:String){products(first:100,after:$after){pageInfo{hasNextPage endCursor}
          nodes{handle title description featuredImage{url altText}}}}`,
        variables: { after },
      }),
    });
    const j = await r.json();
    if (j.errors) throw new Error(JSON.stringify(j.errors));
    all.push(...j.data.products.nodes);
    if (!j.data.products.pageInfo.hasNextPage) return all;
    after = j.data.products.pageInfo.endCursor;
  }
}

const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const short = (s, n) => { s = String(s ?? '').replace(/\s+/g, ' ').trim(); return s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : s; };

export function html(p) {
  const url = `https://www.akara.studio/shop/${p.handle}`;
  const img = p.featuredImage ? p.featuredImage.url + (p.featuredImage.url.includes('?') ? '&' : '?') + 'width=1200' : '';
  const title = `${p.title} | AKARA`;
  const desc = short(p.description, 200) || 'Devotional art to wear and to live with.';
  return `<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>${esc(title)}</title>
<meta name="description" content="${esc(desc)}">
<link rel="canonical" href="${url}">
<meta property="og:type" content="product">
<meta property="og:site_name" content="AKARA">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(desc)}">
<meta property="og:url" content="${url}">
${img ? `<meta property="og:image" content="${esc(img)}">
<meta property="og:image:alt" content="${esc(p.featuredImage.altText || p.title)}">
` : ''}<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@Akara__1">
<meta name="twitter:title" content="${esc(title)}">
<meta name="twitter:description" content="${esc(desc)}">
${img ? `<meta name="twitter:image" content="${esc(img)}">
` : ''}<meta http-equiv="refresh" content="0;url=/shop#/p/${p.handle}">
</head><body><a href="/shop#/p/${p.handle}">${esc(p.title)}</a></body></html>
`;
}

const list = await products();
fs.mkdirSync(out, { recursive: true });
const stale = [];
for (const p of list) {
  const dest = path.join(out, `${p.handle}.html`);
  const body = html(p);
  if (fs.existsSync(dest) && fs.readFileSync(dest, 'utf8') === body) continue;
  if (check) { stale.push(p.handle); continue; }
  fs.writeFileSync(dest, body);
  stale.push(p.handle);
}
console.log(`${list.length} products, ${stale.length} ${check ? 'stale or missing' : 'written'}`);
if (check && stale.length) { console.log(stale.join('\n')); process.exit(1); }
