// Shop v3 go-live preflight. Read-only: it never deploys, never writes to Shopify admin,
// never places an order. It creates throwaway Shopify carts (they expire by themselves)
// and opens checkout only as far as the page loading.
//   node scripts/shop-preflight.mjs            all checks (needs network + Google Chrome)
//   node scripts/shop-preflight.mjs --no-browser
// Exit 0 = every check passed. Exit 1 = at least one FAIL. Keys and tokens are never printed.
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import vm from 'node:vm';
import { spawn, spawnSync } from 'node:child_process';
import os from 'node:os';
import { OWNER_NAME } from './owner-name.mjs';

const root = path.resolve(import.meta.dirname, '..');
const designs = path.resolve(root, 'juice-store-designs');
const protoFile = path.join(designs, 'shop-v3/index.html');
const libFile = path.join(root, 'frontend/public/akara/lib.jsx');
const SITE = 'https://www.akara.studio';
const NO_BROWSER = process.argv.includes('--no-browser');
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

let fails = 0, passes = 0;
const ok = (name, detail = '') => { passes++; console.log(`PASS  ${name}${detail ? ' — ' + detail : ''}`); };
const bad = (name, detail = '') => { fails++; console.log(`FAIL  ${name}${detail ? ' — ' + detail : ''}`); };
const check = (cond, name, detail) => (cond ? ok(name, detail) : bad(name, detail));
const hide = s => String(s).replace(/[0-9a-f]{32}/g, '<token>').replace(/key=[A-Za-z0-9]+/g, 'key=<key>');
async function step(name, fn) { try { await fn(); } catch (e) { bad(name, hide(e && e.message || e)); } }

const proto = fs.readFileSync(protoFile, 'utf8');
const lib = fs.readFileSync(libFile, 'utf8');
const js = [...proto.matchAll(/<script>([\s\S]*?)<\/script>/g)].pop()[1];
const TOKEN = (lib.match(/AKARA_SHOPIFY = \{[\s\S]*?token: "([0-9a-f]{32})"/) || [])[1];
const DOMAIN = (lib.match(/domain: "([a-z0-9-]+\.myshopify\.com)"/) || [])[1];
// Since 2026-12-12 shop.akara.studio is the store's primary domain: checkout and Shopify pages live there.
const STORE_HOST = 'shop.akara.studio';
const VERSION = (lib.match(/AKARA_SHOPIFY = \{[\s\S]*?version: "([0-9-]+)"/) || [])[1];

// ───────────── 1. Static: the design agrees with the live shop ─────────────
console.log('\n# Static');
await step('design script parses', () => { new vm.Script(js); ok('design script parses'); });
const P = (proto.match(/const SHOP=\{domain:"([^"]+)",version:"([^"]+)",token:"([0-9a-f]{32})"\}/) || []);
check(P[1] === DOMAIN, 'same Shopify store as live', DOMAIN);
check(P[2] === VERSION, 'same Storefront API version as live', VERSION);
check(P[3] === TOKEN, 'same Storefront token as live (not printed)');
check(/REGION_KEY="akara_region"/.test(js) && /"akara_region"/.test(lib), 'country choice uses the live key akara_region');
check(/IN:"akara_shopify_cart_id",US:"akara_shopify_cart_id_us"/.test(js) && /CART_KEY = "akara_shopify_cart_id"/.test(fs.readFileSync(path.join(root, 'frontend/public/akara/shop-page.jsx'), 'utf8')), 'old bags (live cart keys) are brought over');
const rate = (lib.match(/usdRate: ([0-9.]+)/) || [])[1];
check(rate && new RegExp('USD_RATE=' + rate.replace('.', '\\.') + '\\b').test(js), 'USD rate matches live', rate);
check(!/querySelector[^;]*:has\(/.test(js), 'no :has() in querySelector (old Android Chrome throws)');
check(!/scrollTo\(\{top:0,behavior:"instant"\}\);/.test(js.replace(/const top0=[^\n]*/, '')), 'scrollTo "instant" only inside a try (old Safari throws)');
check(/prefers-reduced-motion:reduce\)\{html\{scroll-behavior:auto\}/.test(proto), 'reduced motion turns off smooth scroll and skeleton shimmer');
check(/-webkit-backdrop-filter/.test(proto) && (proto.match(/backdrop-filter:/g) || []).length <= (proto.match(/-webkit-backdrop-filter:/g) || []).length * 2, 'every backdrop-filter has the -webkit- copy (Safari)');
check(/withheld|ON_SITE\|\|window.__akShopTags|if\(!ON_SITE/.test(js) && /G-BQEB260FD7/.test(js) && /\/akara\/ak-track\.js/.test(js), 'GA4 + Meta pixel + ak-track.js start on akara.studio only');
const deities = [...js.matchAll(/\{id:"([a-z]+)",label:"[A-Za-z]+",dv:/g)].map(m => m[1]);
const missingArt = [];
for (const th of ['astro', 'astrodark']) for (const d of deities) if (!fs.existsSync(path.join(designs, 'deities/web', `${th}-${d}.webp`))) missingArt.push(`${th}-${d}`);
check(deities.length >= 10 && !missingArt.length, 'deity art exists for light + dark', missingArt.join(', ') || `${deities.length} deities`);
for (const f of ['brand/main-144.webp', 'brand/favicon-64.png', 'brand/apple-touch-180.png'])
  check(fs.existsSync(path.join(designs, 'shop-v3', f)), `brand file ${f}`);
const built = spawnSync('node', [path.join(root, 'scripts/build-shop-v3.mjs'), '--check'], { encoding: 'utf8' });
check(built.status === 0, 'go-live copy frontend/public/akara/shop-v3 matches the design', (built.stdout + built.stderr).trim());
const typeNames = new Set([...js.matchAll(/match:\[("[A-Z][^\]]*)\]\}/g)].flatMap(m => [...m[1].matchAll(/"([^"]+)"/g)].map(x => x[1])));

// ───────────── 2. Shopify Storefront (read-only + throwaway carts) ─────────────
console.log('\n# Shopify');
async function sf(query, variables = {}, country = 'IN') {
  const i = query.indexOf('{'); const head = query.slice(0, i);
  query = (head.trim() ? head : 'query') + ` @inContext(country: ${country}) ` + query.slice(i);
  const r = await fetch(`https://${DOMAIN}/api/${VERSION}/graphql.json`, { method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Shopify-Storefront-Access-Token': TOKEN }, body: JSON.stringify({ query, variables }) });
  if (!r.ok) throw new Error('storefront http ' + r.status);
  const j = await r.json(); if (j.errors) throw new Error(j.errors[0].message); return j.data;
}
const shelf = {};
for (const C of ['IN', 'US']) await step(`${C} shelf`, async () => {
  let out = [], after = null, pages = 0;
  do {
    const d = (await sf(`query($a:String,$q:String){products(first:100,after:$a,query:$q){pageInfo{hasNextPage endCursor} nodes{handle title productType tags availableForSale images(first:1){nodes{url}} variants(first:100){nodes{id availableForSale price{amount currencyCode}}}}}}`, { a: after, q: C === 'US' ? 'tag:US' : '-tag:US' }, C)).products;
    out = out.concat(d.nodes); pages++; after = d.pageInfo.hasNextPage ? d.pageInfo.endCursor : null;
  } while (after && pages < 10);
  shelf[C] = out;
  const wrongMarket = out.filter(p => p.tags.some(t => t.trim() === 'US') !== (C === 'US'));
  check(out.length > 0 && !wrongMarket.length, `${C} shelf loads by tag`, `${out.length} products, ${pages} page(s)`);
  const noImg = out.filter(p => !p.images.nodes.length).map(p => p.handle);
  check(!noImg.length, `${C}: every product has a photo`, noImg.slice(0, 5).join(', '));
  const unmapped = out.filter(p => !typeNames.has(p.productType)).map(p => p.productType);
  check(!unmapped.length, `${C}: every product type has a shop section`, [...new Set(unmapped)].join(', ') || `${typeNames.size} types known`);
  const soldOut = out.filter(p => !p.variants.nodes.some(v => v.availableForSale)).map(p => p.handle);
  check(!soldOut.length, `${C}: no fully sold-out product on the shelf`, soldOut.slice(0, 5).join(', '));
  const cur = new Set(out.flatMap(p => p.variants.nodes.map(v => v.price.currencyCode)));
  check(cur.size === 1 && cur.has('INR'), `${C}: Shopify prices are INR (design converts US to $)`, [...cur].join(','));
  const zero = out.filter(p => p.variants.nodes.some(v => !(+v.price.amount > 0))).map(p => p.handle);
  check(!zero.length, `${C}: no zero price`, zero.slice(0, 5).join(', '));
});
const HERO = (js.match(/handle:"([a-z0-9-]+)"\};/) || [])[1];
await step('hero product', async () => {
  const p = (shelf.IN || []).find(x => x.handle === HERO);
  check(p && p.availableForSale, 'hero product is on the India shelf and in stock', HERO);
  for (const u of [...js.matchAll(/(https:\/\/cdn\.shopify\.com\/[^"?]+\.jpg)/g)].map(m => m[1]).filter((v, i, a) => a.indexOf(v) === i)) {
    const r = await fetch(u + '?width=600', { method: 'HEAD' }); check(r.ok, 'hero/story photo loads', u.split('/').pop());
  }
});
// The owner stays invisible: no name or own mailbox on any page a buyer can open. Shopify's
// automated Privacy page prints the store contact email, so a settings change can bring it back.
await step('owner name on Shopify pages', async () => {
  const get = async u => { const r = await fetch(u); if (!r.ok) throw new Error(`${r.status} ${u}`); return r.text(); };
  const base = `https://${STORE_HOST}`;
  const map = (await get(`${base}/sitemap.xml`)).match(/https:[^<]*sitemap_pages[^<]*/);
  if (!map) throw new Error('no pages sitemap');
  const pages = [...(await get(map[0].replaceAll('&amp;', '&'))).matchAll(/<loc>([^<]+)/g)].map(m => m[1]);
  const urls = [...new Set([base + '/', ...pages, ...['privacy-policy', 'refund-policy', 'shipping-policy', 'terms-of-service', 'contact-information', 'legal-notice'].map(p => `${base}/policies/${p}`)])];
  const named = [];
  for (const u of urls) if (OWNER_NAME.test(await get(u))) named.push(u.slice(base.length));
  check(!named.length, 'no owner name or mailbox on Shopify pages', named.join(', ') || `${urls.length} pages read`);
});
let freshCartId = null, pickIN = null, pickUS = null;
await step('cart + checkout', async () => {
  pickIN = (shelf.IN || []).flatMap(p => p.variants.nodes.filter(v => v.availableForSale).map(v => ({ v, h: p.handle })))[0];
  pickUS = (shelf.US || []).flatMap(p => p.variants.nodes.filter(v => v.availableForSale).map(v => ({ v, h: p.handle })))[0];
  const M = `mutation($l:[CartLineInput!]!,$c:CountryCode,$a:[AttributeInput!]){cartCreate(input:{lines:$l,buyerIdentity:{countryCode:$c},attributes:$a}){cart{id checkoutUrl attributes{key value} lines(first:5){nodes{quantity}}} userErrors{code message} warnings{code message}}}`;
  for (const [C, pick] of [['IN', pickIN], ['US', pickUS]]) {
    const r = (await sf(M, { l: [{ merchandiseId: pick.v.id, quantity: 1 }], c: C, a: [{ key: 'source', value: 'akara.studio/shop' }, { key: 'utm_source', value: 'preflight' }] }, C)).cartCreate;
    check(r.cart && !r.userErrors.length && !r.warnings.length, `${C}: cartCreate (same mutation as the design)`, r.userErrors.concat(r.warnings).map(e => e.code).join(','));
    check(r.cart && r.cart.attributes.some(a => a.key === 'utm_source' && a.value === 'preflight'), `${C}: UTM cart attribute kept`);
    const host = new URL(r.cart.checkoutUrl).host;
    check(host === STORE_HOST, `${C}: checkout is on the store's primary domain (Razorpay runs there)`, host);
    const u = new URL(r.cart.checkoutUrl); u.searchParams.set('utm_source', 'preflight');
    const g = await fetch(u, { redirect: 'manual' });
    const loc = g.headers.get('location') || '';
    check(g.status === 302 && /\/checkouts\//.test(loc), `${C}: checkout link with UTM added opens the checkout`, `${g.status}`);
    // The checkout page itself sits behind Shopify's bot shield (a script gets 403). The 302 above is the
    // last step a script may check; a person opens one checkout by hand before go-live (step list).
    if (C === 'IN') freshCartId = r.cart.id;
  }
  const crossed = (await sf(M, { l: [{ merchandiseId: pickIN.v.id, quantity: 1 }], c: 'US', a: [] }, 'US')).cartCreate;
  check(crossed.warnings.length > 0 || crossed.userErrors.length > 0, 'an India item in a US cart is refused or warned (design catches warnings)', crossed.warnings.concat(crossed.userErrors).map(e => e.code).join(','));
  const badV = (await sf(M, { l: [{ merchandiseId: 'gid://shopify/ProductVariant/1', quantity: 1 }], c: 'IN', a: [] })).cartCreate;
  check(!badV.cart && badV.userErrors.length, 'a deleted variant gives a userError (design drops it and asks again)');
  const gone = await sf(`query($id:ID!){cart(id:$id){id}}`, { id: 'gid://shopify/Cart/expired-preflight?key=x' });
  check(gone.cart === null, 'an expired cart id returns nothing (design ignores it)');
});
await step('reviews', async () => {
  const jt = (lib.match(/AKARA_JUDGEME = \{\s*token: "([^"]+)"/) || [])[1];
  const r = await fetch(`https://judge.me/api/v1/widgets/all_reviews_count?shop_domain=${DOMAIN}&api_token=${jt}`);
  const n = r.ok ? (await r.json()).all_reviews_count : null;
  check(Number.isFinite(n), 'Judge.me review count readable', `${n} review(s); stars stay hidden until 5, same as live`);
  check(/#judgeme_product_reviews/.test(js), 'product sheet keeps a "write a review" link');
});

// ───────────── 3. Live site and Shopify pages ─────────────
console.log('\n# Live site');
await step('live urls', async () => {
  const h = (shelf.IN || [])[0]?.handle || 'satyam-shivam-sundaram-shiva-tee';
  for (const u of ['/shop', `/shop/${h}`, `/products/${h}?utm_source=x`, '/shop?region=us', '/shop?aisle=clothing', '/checkout.html']) {
    const r = await fetch(SITE + u); check(r.ok && /text\/html/.test(r.headers.get('content-type')), `live ${u} answers`, String(r.status));
  }
  const r = await fetch(SITE + '/shop');
  check(!r.headers.get('content-security-policy'), 'no Content-Security-Policy that would block the inline script or Google Fonts');
  const t = await fetch(SITE + '/akara/ak-track.js'); check(t.ok && /javascript/.test(t.headers.get('content-type')), 'shared tracker /akara/ak-track.js is live');
  for (const pth of ['shipping-policy', 'refund-policy', 'privacy-policy', 'terms-of-service']) {
    const p = await fetch(`https://${DOMAIN}/policies/${pth}`); check(p.ok, `policy page ${pth}`);
  }
  const pg = await fetch(`https://${STORE_HOST}/products/${h}`, { redirect: 'manual' });
  check(pg.status === 200, 'Shopify product page (Judge.me review form) opens without a redirect loop', String(pg.status));
  for (const f of ['css2?family=Inter:wght@400;500;600;700&family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@400;500&family=Tiro+Devanagari+Sanskrit&display=swap']) {
    const g = await fetch('https://fonts.googleapis.com/' + f); check(g.ok, 'Google Fonts stylesheet loads');
  }
});

// ───────────── 4. Browser: the real page in headless Chrome ─────────────
if (NO_BROWSER) { console.log('\n# Browser: skipped (--no-browser)'); }
else if (!fs.existsSync(CHROME)) bad('browser checks', 'Google Chrome not found');
else {
  console.log('\n# Browser (headless Chrome, page served at /shop like go-live)');
  const MIME = { '.html': 'text/html; charset=utf-8', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg' };
  const server = http.createServer((req, res) => {
    const p = decodeURIComponent(req.url.split('?')[0]);
    let file = null;
    if (/\/brand\/[^/]+$/.test(p)) file = path.join(designs, 'shop-v3/brand', path.basename(p));
    else if (/\/deities\/web\/[^/]+$/.test(p)) file = path.join(designs, 'deities/web', path.basename(p));
    else if (/^\/(shop|products)(\/|$)/.test(p)) file = protoFile;
    if (!file || !fs.existsSync(file)) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(file)] || 'application/octet-stream' }); fs.createReadStream(file).pipe(res);
  });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const BASE = `http://127.0.0.1:${server.address().port}`;
  const port = 9800 + Math.floor(Math.random() * 150);
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'shop-preflight-'));
  const ch = spawn(CHROME, ['--headless=new', '--disable-gpu', `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, 'about:blank'], { stdio: 'ignore' });
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  try {
    let wsUrl;
    for (let i = 0; i < 240 && !wsUrl; i++) { try { const j = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); wsUrl = j.find(t => t.type === 'page')?.webSocketDebuggerUrl; } catch {} if (!wsUrl) await sleep(250); }
    if (!wsUrl) throw new Error('headless Chrome did not open in 60 s (is the machine busy?)');
    const ws = new WebSocket(wsUrl); await new Promise(r => (ws.onopen = r));
    let id = 0; const pend = new Map(); const handlers = [];
    ws.onmessage = ev => { const m = JSON.parse(ev.data); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } else if (m.method) handlers.forEach(h => h(m)); };
    const send = (method, params = {}) => new Promise(r => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
    const ev = async e => { const r = await send('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true }); return r.result?.result?.value; };
    const errors = []; let block = null; const navs = [];
    handlers.push(m => {
      if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description?.split('\n')[0] || m.params.exceptionDetails.text);
      if (m.method === 'Fetch.requestPaused') {
        const u = m.params.request.url;
        if (/(myshopify\.com|shop\.akara\.studio)\/cart\/c\//.test(u)) { navs.push(u); send('Fetch.failRequest', { requestId: m.params.requestId, errorReason: 'Aborted' }); }
        else if (block && block.test(u)) send('Fetch.failRequest', { requestId: m.params.requestId, errorReason: 'ConnectionRefused' });
        else send('Fetch.continueRequest', { requestId: m.params.requestId });
      }
    });
    await send('Page.enable'); await send('Runtime.enable');
    await send('Fetch.enable', { patterns: [{ urlPattern: '*myshopify.com*' }, { urlPattern: '*shop.akara.studio/cart/*' }] });
    await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
    // Spy on analytics: the page calls window.akTrack when it exists (on akara.studio ak-track.js provides it).
    await send('Page.addScriptToEvaluateOnNewDocument', { source: `window.__ev=[];window.akTrack=function(n,p){window.__ev.push([n,p&&p.currency,p&&p.value])};` });
    const go = async (url, wait = 4500) => { await send('Page.navigate', { url: BASE + url }); await sleep(wait); };
    const waitFor = async (expr, ms = 12000) => { for (let t = 0; t < ms; t += 250) { if (await ev(expr)) return true; await sleep(250); } return false; };
    const reset = async () => { await go('/shop', 800); await ev('localStorage.clear();sessionStorage.clear();true'); };
    const hIN = pickIN?.h, hUS = pickUS?.h;

    await reset();
    await go('/shop', 1000);
    check(await waitFor('document.querySelectorAll(".card").length>8'), 'home shows product cards');
    check(await ev('/₹/.test(document.querySelector(".card .p").textContent)'), 'India prices show ₹');

    await go(`/shop/${hIN}?utm_source=ig&utm_campaign=pf`, 600);
    check(await waitFor('document.querySelector("#pdp.on h3")'), 'old link /shop/{handle} opens the product', hIN);
    check(await ev(`location.pathname==="/shop"&&location.hash==="#/p/${hIN}"&&/utm_source=ig/.test(location.search)`), 'URL becomes /shop#/p/{handle}, UTM kept', await ev('location.pathname+location.search+location.hash'));
    check(await ev(`document.querySelector('link[rel=canonical]').href==="${SITE}/shop/${hIN}"`), 'canonical = https://www.akara.studio/shop/{handle}');
    check(await ev(`/AKARA Shop/.test(document.title)&&!!document.getElementById("ld-product")&&JSON.parse(document.getElementById("ld-product").textContent).offers.priceCurrency==="INR"`), 'product title + JSON-LD Product');
    check(await ev('window.__ev.some(e=>e[0]==="view_item"&&e[1]==="INR")'), 'view_item sent in INR');

    await go(`/products/${hIN}`, 600);
    check(await waitFor('document.querySelector("#pdp.on h3")'), 'Meta/ads link /products/{handle} opens the product');

    await go('/shop?aisle=clothing', 3000);
    check(await ev('location.hash==="#/c/clothing"'), 'old /shop?aisle=clothing opens Clothing');
    await go('/shop?deity=shiva', 3000);
    check(await ev('location.hash==="#/d/shiva"'), 'old /shop?deity=shiva opens Shiva');

    // Country switch (owner-flagged): visible on phone and desktop, flips the shelf, bags stay apart
    for (const w of [360, 1440]) {
      await send('Emulation.setDeviceMetricsOverride', { width: w, height: 844, deviceScaleFactor: 2, mobile: w < 800 });
      await go('/shop', 2500);
      check(await ev(`[...document.querySelectorAll('.rsw button[data-reg]')].filter(b=>{const r=b.getBoundingClientRect();const cs=getComputedStyle(b);return r.width>20&&r.height>18&&r.right<=innerWidth+1&&r.top>=0&&r.bottom<=innerHeight&&cs.visibility!=='hidden'&&+cs.opacity>0.3}).length===3`), `country switch India/USA/Europe (preview) visible at ${w}px`);
    }
    await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
    await reset(); await go('/shop', 1000); await waitFor('document.querySelectorAll(".card").length>4');
    await ev(`localStorage.setItem("ak3.cart",JSON.stringify([{v:${JSON.stringify(pickIN.v.id)},h:${JSON.stringify(hIN)},t:"India piece",vt:"",pr:${+pickIN.v.price.amount},cur:"INR",img:"",q:1,reg:"IN"}]));true`);
    await go('/shop', 1000); await waitFor('document.querySelectorAll(".card").length>4');
    await ev('document.querySelector(\'.rsw button[data-reg="US"]\').click();true');
    check(await waitFor('localStorage.getItem("akara_region")==="US"&&/\\$/.test((document.querySelector(".card .p")||{}).textContent||"")'), 'switch to USA: saved as akara_region=US, prices in $');
    check(await ev('document.querySelector("#cartCount").textContent==="0"'), 'an India bag is not shown or checked out in the USA shop');
    await ev('document.querySelector(\'.rsw button[data-reg="IN"]\').click();true');
    check(await waitFor('localStorage.getItem("akara_region")==="IN"&&document.querySelector("#cartCount").textContent==="1"'), 'switch back to India: India bag returns');

    await reset();
    await go('/shop?region=us', 1000);
    check(await waitFor('document.querySelectorAll(".card").length>4'), '?region=us loads the USA shelf');
    check(await ev('localStorage.getItem("akara_region")==="US"&&/\\$/.test(document.querySelector(".card .p").textContent)'), '?region=us saves akara_region and shows $', await ev('document.querySelector(".card .p")?.textContent'));

    await reset();
    await go(`/shop/${hUS}`, 600);
    check(await waitFor(`document.querySelector("#pdp.on h3")&&document.body.textContent.includes("USA")`), 'a USA-only product link switches to the USA shop', hUS);

    // Old bag: a Shopify cart id saved by the live shop
    await reset();
    await ev(`localStorage.setItem("akara_shopify_cart_id",${JSON.stringify(freshCartId)});true`);
    await go('/shop', 1000);
    check(await waitFor('JSON.parse(localStorage.getItem("ak3.cart")||"[]").length===1'), 'bag from the live shop is brought over');
    await ev(`localStorage.setItem("ak3.migrated.IN","");true`); await go('/shop', 3000);
    check(await ev('JSON.parse(localStorage.getItem("ak3.cart")).length===1'), 'bringing it over twice does not double the bag');

    // Checkout: add, then Checkout → Shopify link with UTM
    await reset();
    await go(`/shop/${hIN}?utm_source=preflight&fbclid=pf123`, 600);
    await waitFor('document.querySelector("#pdp.on #addBtn")');
    await ev(`(()=>{document.querySelectorAll("#pdp .opt .vals").forEach(g=>{if(!g.querySelector("[aria-pressed=true]")){const b=[...g.querySelectorAll("button")].find(x=>!x.disabled);b&&b.click();}});document.querySelector("#addBtn").click();return true})()`);
    check(await waitFor('document.querySelector("#cart.on #checkout")', 4000), 'add to bag opens the bag');
    check(await ev('window.__ev.some(e=>e[0]==="add_to_cart"&&e[1]==="INR")'), 'add_to_cart sent in INR');
    await ev('document.querySelector("#checkout").click();true');
    for (let t = 0; t < 40 && !navs.length; t++) await sleep(250);
    const nav = navs[0] ? new URL(navs[0]) : null;
    check(nav && nav.host === STORE_HOST, 'Checkout goes to Shopify checkout', nav ? nav.host : 'no navigation');
    check(nav && nav.searchParams.get('utm_source') === 'preflight' && nav.searchParams.get('fbclid') === 'pf123', 'utm_* and fbclid ride on the checkout link (Meta ties sales to ads)');
    check(await ev('window.__ev.some(e=>e[0]==="begin_checkout"&&e[1]==="INR")'), 'begin_checkout sent in INR');

    // Stale bag: a variant that no longer exists is dropped, not a dead checkout button
    await reset();
    await ev(`localStorage.setItem("ak3.cart",JSON.stringify([{v:"gid://shopify/ProductVariant/1",h:"gone",t:"Gone piece",vt:"",pr:999,cur:"INR",img:"",q:1,reg:"IN"}]));true`);
    await go('/shop', 1000);
    check(await waitFor('JSON.parse(localStorage.getItem("ak3.cart")).length===0'), 'a deleted product is removed from a saved bag');

    // Broken storage
    await reset();
    await ev('localStorage.setItem("ak3.cart","{}");true'); await go('/shop', 1000);
    check(await waitFor('document.querySelectorAll(".card").length>4'), 'a corrupt saved bag does not break the shop');
    errors.length = 0;
    await send('Page.addScriptToEvaluateOnNewDocument', { source: `if(location.search.includes("nostore")){Object.defineProperty(window,"localStorage",{get(){throw new DOMException("blocked","SecurityError")}});Object.defineProperty(window,"sessionStorage",{get(){throw new DOMException("blocked","SecurityError")}});}` });
    await go('/shop?nostore=1', 1000);
    check(await waitFor('document.querySelectorAll(".card").length>4') && !errors.length, 'storage blocked (private mode): shop still works', errors[0] || '');

    // Shopify down
    block = /myshopify\.com\/api\//; errors.length = 0;
    await go('/shop', 1000);
    check(await waitFor('/did not load/.test(document.body.textContent)&&!!document.querySelector("[data-retry]")', 20000), 'Shopify down: a "did not load / Try again" message, not a blank page');
    check(!errors.length, 'Shopify down: no script crash', errors[0] || '');
    block = null;
    await ev('document.querySelector("[data-retry]").click();true');
    check(await waitFor('document.querySelectorAll(".card").length>4', 15000), 'Try again recovers when Shopify is back');

    // Empty catalog (Shopify answers with no products)
    errors.length = 0;
    await send('Fetch.disable'); await send('Fetch.enable', { patterns: [{ urlPattern: '*myshopify.com/api/*', requestStage: 'Request' }] });
    handlers.unshift(m => { if (m.method === 'Fetch.requestPaused' && /myshopify\.com\/api\//.test(m.params.request.url) && globalThis.__empty) {
      const body = Buffer.from(JSON.stringify({ data: { products: { pageInfo: { hasNextPage: false, endCursor: null }, nodes: [] }, product: null } })).toString('base64');
      send('Fetch.fulfillRequest', { requestId: m.params.requestId, responseCode: 200, responseHeaders: [{ name: 'Content-Type', value: 'application/json' }, { name: 'Access-Control-Allow-Origin', value: '*' }], body }); m.params.requestId = null; } });
    globalThis.__empty = true;
    await go('/shop', 6000);
    check(await ev('/Nothing here yet/.test(document.body.textContent)') && !errors.length, 'empty catalog: a calm empty state, no crash', errors[0] || '');
    globalThis.__empty = false;

    // Reduced motion
    await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] });
    await go('/shop', 5000);
    check(await ev('[...document.querySelectorAll(".rv")].every(e=>e.classList.contains("in"))&&getComputedStyle(document.documentElement).scrollBehavior==="auto"'), 'reduced motion: everything shown at once, no smooth scroll');
    await send('Emulation.setEmulatedMedia', { features: [] });

    // Dark toggle survives a reload
    await ev('document.querySelector("#modeBtn").click();true'); await go('/shop', 2500);
    check(await ev('document.body.dataset.theme==="murti-dark"'), 'dark mode is remembered');
    ws.close();
  } finally { ch.kill(); server.close(); }

  // Cut-off text and stretched images (the design's own check), phone + desktop
  const clip = path.join(designs, 'shop-v3/clip-check.mjs');
  const srv2 = http.createServer((req, res) => {
    const p = decodeURIComponent(req.url.split('?')[0]); const f = path.join(designs, p);
    if (!f.startsWith(designs) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'Content-Type': ({ '.html': 'text/html', '.webp': 'image/webp', '.png': 'image/png' })[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(res);
  });
  await new Promise(r => srv2.listen(0, '127.0.0.1', r));
  for (const w of [360, 390, 1440]) {
    // async spawn: spawnSync would freeze this process, and with it the page server the check reads from.
    const r = await new Promise(res => { const c = spawn('node', [clip, `http://127.0.0.1:${srv2.address().port}/shop-v3/index.html`, String(w)]); let stdout = '', stderr = '';
      const t = setTimeout(() => c.kill(), 240000); c.stdout.on('data', d => stdout += d); c.stderr.on('data', d => stderr += d);
      c.on('close', status => { clearTimeout(t); res({ status, stdout, stderr }); }); });
    const out = (r.stdout || '').trim();
    check(r.status === 0 && !out, `clip-check ${w}px: no cut-off text or stretched photos`, (out || `exit ${r.status} ${(r.stderr||'').trim().split('\n').pop()}`).split('\n').slice(0, 3).join(' | '));
  }
  srv2.close();
}

console.log(`\n${passes} passed, ${fails} failed`);
process.exit(fails ? 1 : 0);
