// Europe side of the shop (juice-store-designs/shop-v3). Read-only: no deploy, no order, no real tracking.
//   node scripts/shop-europe-check.mjs [folder for screenshots]
// Three states, because Europe must stay hidden until the Shopify Europe market is active:
//   closed   akara.studio host, Shopify's real answer changed to "IN and US only"
//   preview  localhost, same closed answer: Europe can be seen, checkout is blocked
//   open     akara.studio host, Shopify's answer changed to include DE; DE calls are answered with USA stock
// The open state is a stand-in. Real stock and the real checkout need the active market.
import fs from 'node:fs'; import path from 'node:path'; import http from 'node:http'; import os from 'node:os';
import { spawn } from 'node:child_process';
const root = path.resolve(import.meta.dirname, '..'), designs = path.join(root, 'juice-store-designs'), shots = process.argv[2];
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
let fails = 0, passes = 0;
const check = (c, name, d = '') => { c ? passes++ : fails++; console.log(`${c ? 'PASS' : 'FAIL'}  ${name}${d ? ' — ' + d : ''}`); };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const MIME = { '.html': 'text/html; charset=utf-8', '.webp': 'image/webp', '.png': 'image/png' };
const server = http.createServer((q, res) => {
  const p = decodeURIComponent(q.url.split('?')[0]); let f = null;
  if (/\/brand\/[^/]+$/.test(p)) f = path.join(designs, 'shop-v3/brand', path.basename(p));
  else if (/\/deities\/web\/[^/]+$/.test(p)) f = path.join(designs, 'deities/web', path.basename(p));
  else if (/^\/(shop|products)(\/|$)/.test(p)) f = process.env.SHOP_HTML || path.join(designs, 'shop-v3/index.html');
  if (!f || !fs.existsSync(f)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const PORT = server.address().port, LOCAL = `http://127.0.0.1:${PORT}`, SITE = `http://check.akara.studio:${PORT}`;
const dport = 9960 + Math.floor(Math.random() * 30), prof = fs.mkdtempSync(path.join(os.tmpdir(), 'shop-eu-'));
const ch = spawn(CHROME, ['--headless=new', '--disable-gpu', '--host-resolver-rules=MAP check.akara.studio 127.0.0.1', `--remote-debugging-port=${dport}`, `--user-data-dir=${prof}`, 'about:blank'], { stdio: 'ignore' });
// Runs in the page before its own script. mode is read from the page's window name.
const STUB = open => `(()=>{const real=window.fetch;window.__calls=[];window.fetch=async(u,o)=>{
  if(!/myshopify\\.com\\/api\\//.test(String(u)))return real(u,o);
  const body=JSON.parse(o.body),cc=(body.query.match(/country: (\\w+)/)||[])[1];window.__calls.push({cc,vars:JSON.stringify(body.variables),q:body.query.slice(0,60)});
  if(cc==="DE"){if(!${open})return new Response(JSON.stringify({errors:[{message:"DE asked while closed"}]}));body.query=body.query.replace("country: DE","country: US");if(body.variables.bi)body.variables.bi.countryCode="US";}
  if(/slowtext/.test(location.search)&&/descriptionHtml/.test(body.query)){while(!(window.__shop&&__shop.st.complete))await new Promise(z=>setTimeout(z,50));await new Promise(z=>setTimeout(z,400));}
  const r=await real(u,{...o,body:JSON.stringify(body)}),j=await r.json();
  if(j.data&&j.data.localization)j.data.localization.availableCountries=[{isoCode:"IN"},{isoCode:"US"}${open ? ',{isoCode:"DE"}' : ''}];
  return new Response(JSON.stringify(j),{status:r.status});};})();`;
try {
  let wsUrl; for (let i = 0; i < 120 && !wsUrl; i++) { try { wsUrl = (await (await fetch(`http://127.0.0.1:${dport}/json/list`)).json()).find(t => t.type === 'page')?.webSocketDebuggerUrl; } catch {} if (!wsUrl) await sleep(250); }
  if (!wsUrl) throw new Error('headless Chrome did not open');
  const ws = new WebSocket(wsUrl); await new Promise(r => (ws.onopen = r));
  let id = 0, errors = [], navs = []; const pend = new Map();
  const send = (method, params = {}) => new Promise(r => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  ws.onmessage = e => { const m = JSON.parse(e.data); if (pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); return; }
    if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description?.split('\n')[0] || m.params.exceptionDetails.text);
    if (m.method === 'Fetch.requestPaused') { navs.push(m.params.request.url); send('Fetch.failRequest', { requestId: m.params.requestId, errorReason: 'Aborted' }); } };
  const ev = async x => (await send('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: true })).result?.result?.value;
  const wait = async (x, ms = 15000) => { for (let t = 0; t < ms; t += 200) { if (await ev(x)) return true; await sleep(200); } return false; };
  const size = (w, h = 844) => send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: w < 800 ? 2 : 1, mobile: w < 800 });
  const go = async u => { await send('Page.navigate', { url: u }); await sleep(500); };
  const shot = async n => { if (!shots) return; await sleep(1800); const r = await send('Page.captureScreenshot', { format: 'jpeg', quality: 82 }); fs.writeFileSync(path.join(shots, n + '.jpg'), Buffer.from(r.result.data, 'base64')); };
  let stub; const mode = async open => { if (stub) await send('Page.removeScriptToEvaluateOnNewDocument', { identifier: stub }); stub = (await send('Page.addScriptToEvaluateOnNewDocument', { source: STUB(open) })).result.identifier; };
  const ready = 'window.__shop&&__shop.st.complete&&document.querySelectorAll(".card").length>4';
  const regs = '[...document.querySelectorAll(".rsw [data-reg]")].map(b=>b.dataset.reg).join()';
  const fresh = async base => { await go(base + '/shop'); await ev('localStorage.clear();sessionStorage.clear();true'); };
  const text = '(document.querySelector("#view").innerText+document.querySelector("#topbar .tbt").innerText)';
  await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
  await send('Network.setBlockedURLs', { urls: ['*googletagmanager*', '*google-analytics*', '*facebook*', '*ak-track*', '*execute-api*'] });
  await send('Fetch.enable', { patterns: [{ urlPattern: '*/cart/c/*' }] });

  console.log('\n# Closed (akara.studio today)'); await mode(false); await size(390);
  await fresh(SITE); await go(SITE + '/shop'); check(await wait(ready), 'shop loads');
  check(await ev(regs) === 'IN,US', 'only India and USA in the switch', await ev(regs));
  check(!await ev('/Europe|€/.test(document.body.innerText)'), 'no Europe word and no € on the page');
  await ev('document.querySelector("#menuBtn").click();true'); check(await ev('[...document.querySelectorAll("#mmenu [data-reg]")].map(b=>b.dataset.reg).join()') === 'IN,US', 'phone menu: only India and USA');
  await go(SITE + '/shop?region=eu'); check(await wait(ready + '&&__shop.st.region==="IN"'), '?region=eu falls back to India');
  check(await ev('localStorage.getItem("akara_region")') !== 'EU' && await ev(regs) === 'IN,US', '?region=eu is not saved');
  await ev('localStorage.setItem("akara_region","EU");true'); await go(SITE + '/shop'); check(await wait(ready + '&&__shop.st.region==="IN"'), 'a saved Europe choice falls back to India if Europe closes');

  console.log('\n# Preview (localhost)'); await fresh(LOCAL); await go(LOCAL + '/shop?region=eu'); check(await wait(ready + '&&__shop.st.region==="EU"'), 'Europe opens');
  const st = JSON.parse(await ev('JSON.stringify({n:__shop.st.products.length,mats:[...new Set(__shop.st.products.flatMap(p=>p.options.filter(o=>o.name==="Material").flatMap(o=>o.values)))],handles:__shop.st.products.flatMap(p=>p.group?p.group.members.map(m=>m.handle):[p.handle]),types:[...new Set(__shop.st.products.map(p=>p.type))]})'));
  check(st.handles.length >= 96, 'at least 96 Shopify products in the shelf', `${st.handles.length} products, ${st.n} pictures`);
  check(st.types.join() === 'wall' && st.mats.every(m => /canvas|framed/i.test(m)), 'only canvas and framed', st.mats.join(', '));
  const prices = JSON.parse(await ev('JSON.stringify([...document.querySelectorAll(".card .p")].map(e=>e.textContent))'));
  check(prices.length > 40 && prices.every(p => /€\d/.test(p) && !/[$₹]/.test(p)), 'every card price is in €', [...new Set(prices)].join(' '));
  const eu = await ev(text); check(!/free shipping|\$|₹|\btees?\b|hoodie|cotton|desk mat|metal|acrylic|7 days|Printed to order in/i.test(eu), 'no India or USA words on the Europe home', (eu.match(/.{0,20}(free shipping|\$|₹|\btees?\b|hoodie|cotton|desk mat|metal|acrylic|7 days|Printed to order in).{0,20}/i) || [''])[0]);
  check(await ev('[...document.querySelectorAll(".nav a,footer a")].filter(a=>getComputedStyle(a).display!=="none"&&/#\\/c\\//.test(a.href)).every(a=>/wall/.test(a.href))'), 'menu and footer link only to Wall Art');
  await shot('eu-phone-home');
  for (const w of [360, 390, 1440]) { await size(w); await sleep(400); check(await ev(`document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll(".rsw [data-reg]")].length===3&&[...document.querySelectorAll(".rsw [data-reg]")].every(b=>{const r=b.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth+1&&r.height<34})`), `three country buttons fit at ${w}px`); }
  await size(1440, 900); await ev('scrollTo(0,0);true'); await shot('eu-desktop-home'); await size(390);
  const canvas = st.handles.find(h => /-canvas-print$/.test(h));
  await go(LOCAL + '/shop?region=eu#/p/' + canvas); await ev('location.reload();true'); await sleep(600);
  check(await wait('document.querySelector("#pdp.on h3")&&__shop.st.complete&&/Details/.test(document.querySelector("#pdp").innerText)'), "product page opens with its text", canvas + " " + await ev("JSON.stringify([!!document.querySelector(\"#pdp.on h3\"),__shop.st.complete,__shop.st.region,document.querySelectorAll(\"#pdp details\").length,location.hash])"));
  check(await ev('__shop.st.region') === 'EU', 'a canvas link keeps the buyer in Europe');
  // The product text arrives after the product list: it must still show (it holds the EU safety text).
  await go('about:blank'); await go(LOCAL + '/shop?region=eu&slowtext=1#/p/' + canvas); check(await wait('/EU representative/.test((document.querySelector("#pdp.on details")||{}).textContent||"")'), 'slow product text still shows');
  const pickSize = '(()=>{const b=[...document.querySelectorAll("#pdp [data-opt=Size]")].find(x=>!x.disabled);if(b)b.click();return b&&b.textContent})()';
  const label = await ev(pickSize); check(/^\d+ × \d+ cm$/.test(label || ''), 'sizes show in cm', label);
  await ev('document.querySelector("#pdp details").open=true;true'); const pd = await ev('document.querySelector("#pdp .info").innerText');
  check(!/free shipping|\$|₹|metal|acrylic|\d x \d+ in\b|7-day|Made in|in the USA/i.test(pd), 'product text has no USA-only lines', (pd.match(/.{0,30}(free shipping|\$|₹|metal|acrylic|\d x \d+ in\b|7-day|in the USA).{0,30}/i) || [''])[0]);
  check(/EU representative/.test(pd) && /€\d/.test(pd), 'EU safety text and € price are on the product'); await shot('eu-phone-product');
  await ev('document.querySelector("#addBtn").click();true'); check(await wait('document.querySelector("#cart.on .line")', 4000), 'add to bag works');
  const bag = await ev('document.querySelector("#cart").innerText'); check(/€\d/.test(bag) && /Shipping is added at checkout/.test(bag) && !/free shipping|\$|₹/i.test(bag), 'bag shows € and says shipping is extra'); await shot('eu-phone-bag');
  await ev('document.querySelector("#checkout").click();true'); await sleep(1500);
  check(!navs.length && !await ev('__calls.some(c=>/cartCreate/.test(c.q)||/countryCode/.test(c.vars))'), 'preview checkout is blocked');
  // The same variant can sit in the USA bag and in the Europe bag.
  await ev('document.querySelector("#cart [data-close],#scrim").click();document.querySelector(\'.rsw [data-reg="US"]\').click();true'); await wait(ready + '&&__shop.st.region==="US"');
  check(await ev('document.querySelector("#cartCount").textContent') === '0', 'the Europe bag does not show in the USA shop');
  await ev('location.hash="#/p/' + canvas + '";true'); await wait('document.querySelector("#pdp.on [data-opt=Size]")'); await ev(pickSize); await ev('document.querySelector("#addBtn").click();true'); await sleep(400);
  check(await ev('JSON.stringify(__shop.st.cart.map(l=>[l.reg,l.q]))') === '[["EU",1],["US",1]]', 'the same print in the USA shop makes its own bag line', await ev('JSON.stringify(__shop.st.cart.map(l=>[l.reg,l.q]))'));
  // Links to things Europe does not sell
  for (const [t, suf] of [['metal', '-metal-art-sign'], ['paper', '-art-print']]) { const h = canvas.replace(/-canvas-print$/, suf);
    await go('about:blank'); await go(LOCAL + '/shop/' + h + '?region=eu'); check(await wait('document.querySelector("#pdp.on h3")&&__shop.st.region==="EU"&&__shop.st.complete&&/canvas-print|framed/.test(location.hash)'), `a ${t} link opens the canvas or framed print`, `${h} → ${await ev('location.hash+" "+__shop.st.region')}`); }
  await go('about:blank'); await go(LOCAL + '/shop/sankat-mochan-hanuman-premium-oversized-t-shirt-french-terry-cotton-240-gsm?region=eu'); check(await wait('document.querySelector("#pdp.on h3")&&__shop.st.region==="IN"'), 'an India tee link shows the India shop');

  console.log('\n# Open (stand-in for the active market)'); await mode(true); await fresh(SITE); await go(SITE + '/shop'); await wait(ready);
  check(await ev(regs) === 'IN,US,EU', 'the Europe button shows by itself', await ev(regs)); check(await ev('__shop.st.region') === 'IN', 'nobody is moved to Europe without a tap');
  await ev('document.querySelector(\'.rsw [data-reg="EU"]\').click();true'); check(await wait(ready + '&&__shop.st.region==="EU"&&/€/.test(document.querySelector(".card .p").textContent)'), 'a tap opens Europe in €');
  check(await ev('__calls.some(c=>c.cc==="DE")'), 'Shopify is asked as Germany'); await go(SITE + '/shop'); check(await wait(ready + '&&__shop.st.region==="EU"'), 'the choice is remembered');
  await ev('location.hash="#/p/' + canvas + '";true'); await wait('document.querySelector("#pdp.on [data-opt=Size]")'); await ev(pickSize); await ev('document.querySelector("#addBtn").click();true'); await wait('document.querySelector("#cart.on #checkout")', 4000); await ev('document.querySelector("#checkout").click();true');
  for (let t = 0; t < 50 && !navs.length; t++) await sleep(200);
  check(await ev('__calls.some(c=>/"countryCode":"DE"/.test(c.vars))'), 'the checkout is made for Germany'); check(navs.length === 1 && /shop\.akara\.studio\/cart\/c\//.test(navs[0]), 'Checkout opens the Shopify checkout (stopped there)');
  check(!errors.length, 'no script errors in any state', errors.slice(0, 3).join(' | ')); ws.close();
} catch (e) { check(false, 'run', e.message); } finally { ch.kill(); server.close(); }
console.log(`\n${passes} passed, ${fails} failed`); process.exit(fails ? 1 : 0);
