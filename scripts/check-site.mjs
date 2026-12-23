// Static checks for the live jsx site. Run via scripts/check.sh.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { OWNER_NAME } from './owner-name.mjs';
const ts = createRequire(import.meta.url)('typescript');

const root = path.resolve(import.meta.dirname, '..');
const pub = path.join(root, 'frontend/public');
const fail = [];

// 1. The ordered script list must match in all three shells.
const layout = fs.readFileSync(path.join(root, 'frontend/src/app/layout.tsx'), 'utf8');
const block = layout.match(/AKARA_SCRIPTS = \[([\s\S]*?)\]/)?.[1] ?? '';
const fromLayout = [...block.matchAll(/'\/akara\/(js\/[^']+\.js)'/g)].map(m => m[1]);
const fromHtml = f => [...fs.readFileSync(path.join(pub, 'akara', f), 'utf8')
  .matchAll(/<script src="(js\/[^"]+\.js)"/g)].map(m => m[1]);
for (const f of ['index.html', 'akara.html']) {
  const list = fromHtml(f);
  if (list.join() !== fromLayout.join())
    fail.push(`script list mismatch: layout.tsx AKARA_SCRIPTS vs akara/${f}\n  layout: ${fromLayout.join(' ')}\n  ${f}: ${list.join(' ')}`);
}
if (!fromLayout.length) fail.push('could not read AKARA_SCRIPTS from layout.tsx');

// 2. Every jsx under public/ must parse.
const walk = d => fs.readdirSync(d, { withFileTypes: true }).flatMap(e =>
  e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]);
const files = walk(pub);
for (const f of files.filter(f => f.endsWith('.jsx'))) {
  const out = ts.transpileModule(fs.readFileSync(f, 'utf8'), {
    fileName: f, reportDiagnostics: true,
    compilerOptions: { jsx: ts.JsxEmit.Preserve, allowJs: true, target: ts.ScriptTarget.ES2022 },
  });
  for (const d of out.diagnostics ?? []) {
    const { line } = d.file ? d.file.getLineAndCharacterOfPosition(d.start) : { line: -1 };
    fail.push(`${path.relative(root, f)}:${line + 1} ${ts.flattenDiagnosticMessageText(d.messageText, ' ')}`);
  }
}

// 3. Every local .jsx/.js an html page loads must exist on disk.
for (const f of files.filter(f => f.endsWith('.html'))) {
  const html = fs.readFileSync(f, 'utf8');
  for (const [, src] of html.matchAll(/<script[^>]*\ssrc="([^"]+\.jsx?)"/g)) {
    if (/^(https?:)?\/\//.test(src) || src.startsWith('/_next/')) continue;
    const p = src.startsWith('/') ? path.join(pub, src) : path.join(path.dirname(f), src);
    if (!fs.existsSync(p)) fail.push(`${path.relative(root, f)} loads missing ${src}`);
  }
}

// 4. The boot rescue must be inlined, unchanged, in every shell (before the scripts it watches).
const rescue = fs.readFileSync(path.join(root, 'frontend/src/app/boot-rescue.js'), 'utf8');
if (!/BOOT_RESCUE[\s\S]*__html: BOOT_RESCUE/.test(layout)) fail.push('layout.tsx does not inline BOOT_RESCUE');
for (const f of ['index.html', 'akara.html']) {
  const html = fs.readFileSync(path.join(pub, 'akara', f), 'utf8');
  const at = html.indexOf('<script>\n' + rescue + '</script>');
  if (at < 0) fail.push(`akara/${f}: boot-rescue copy missing or differs from src/app/boot-rescue.js`);
  else if (at > html.indexOf('<script src="vendor/')) fail.push(`akara/${f}: boot-rescue must come before the vendor scripts`);
}

// 5. Every public page (top-level *.html, not noindex) must be in a sitemap. The main sitemap
//    list lives in the akara-times-daily Lambda (lambdas/times_daily/index.js), which rewrites
//    sitemap.xml every day; that Lambda must be redeployed after you add a line.
const OWN_SITEMAP = { darshan: 'sitemap-darshan.xml, written by lambdas/darshan_snapshot/pages.js' };
const timesSrc = fs.readFileSync(path.join(root, 'lambdas/times_daily/index.js'), 'utf8');
const inSitemap = new Set([...timesSrc.matchAll(/loc: `\$\{SITE\}\/([a-z0-9-]*)`/g)].map(m => m[1]));
// google<hex>.html is Google Search Console's ownership proof, not a page. Never delete it.
const pages = fs.readdirSync(pub).filter(f => f.endsWith('.html') && f !== 'index.html' && !/^google[0-9a-f]{16}\.html$/.test(f));
for (const f of pages) {
  const name = f.slice(0, -5);
  if (/noindex/i.test(fs.readFileSync(path.join(pub, f), 'utf8')) || OWN_SITEMAP[name]) continue;
  if (!inSitemap.has(name)) fail.push(`frontend/public/${f} is a public page but /${name} is not in the sitemap list in lambdas/times_daily/index.js (add a loc line, then redeploy that Lambda)`);
}

// 6. The owner's name and own mailbox stay off every public file (contact = hello@akara1.com, legal = Anvita Khare).
const text = files.filter(f => /\.(html|jsx?|json|xml|txt|css|svg|webmanifest)$/.test(f));
for (const f of text) {
  const m = fs.readFileSync(f, 'utf8').match(OWNER_NAME);
  if (m) fail.push(`${path.relative(root, f)} shows the owner's name or mailbox`);
}

// 7. Every link goes somewhere. CloudFront answers 200 for any address, so a dead link never shows as a 404.
//    "#" is fine only when the link has an onClick (jsx) or an id that a script fills in (html).
const mock = path.join(pub, 'akara/mock') + path.sep;
const linkFiles = files.filter(f => /\.(html|jsx)$/.test(f) && !f.startsWith(mock));
const isPage = p => p === '' || /^(shop|times|_next)(\/|$)/.test(p) || fs.existsSync(path.join(pub, p + '.html'))
  || fs.existsSync(path.join(pub, p, 'index.html')) || p.startsWith('darshan/art/') // written by a Lambda, not on disk
  || p.startsWith('oauth2/'); // a path on the sign-in host, not a page of this site
for (const f of linkFiles) {
  const src = fs.readFileSync(f, 'utf8');
  const at = i => `${path.relative(root, f)}:${src.slice(0, i).split('\n').length}`;
  for (const m of src.matchAll(/<a\s[\s\S]*?<\/a>/g)) {
    if (!/\bhref=[^\n]{0,80}?(["'`])#\1/.test(m[0])) continue;
    if (f.endsWith('.jsx') ? /\bonClick=/.test(m[0]) : /^<a\s[^>]*\bid=/.test(m[0])) continue;
    fail.push(`${at(m.index)} link goes nowhere (href "#")`);
  }
  // href="/x", and in jsx also a list of addresses such as ["Journal", "/journal"].
  for (const m of src.matchAll(/(?:\bhref=|: ?|, ?)(["'])\/(?!\/)([^"'#?$]*)[^"']*\1(?!\s*\+)/g)) {
    const p = m[2].replace(/\/$/, '');
    if (/\.[a-z0-9]+$/i.test(p) || isPage(p)) continue;
    fail.push(`${at(m.index)} links to /${p}, but no such page exists`);
  }
}

if (fail.length) { console.error('check FAILED\n- ' + fail.join('\n- ')); process.exit(1); }
console.log(`check ok: ${fromLayout.length} scripts in lockstep, ${files.filter(f => f.endsWith('.jsx')).length} jsx parse, html script refs resolve, ${pages.length} pages sitemap-checked, ${text.length} files free of the owner's name, links in ${linkFiles.length} files lead somewhere`);
