#!/usr/bin/env python3
"""Build the static /journal pages from content/journal/*.md.

Each essay is one Markdown file with a front-matter block. Writes:
  frontend/public/{prefix}.html           -> /{prefix}         (index of essays)
  frontend/public/{prefix}/{slug}.html    -> /{prefix}/{slug}  (CloudFront adds .html)

Usage: python3 -I scripts/journal_build.py [--prefix journal-test] [--check]
  --prefix  default is journal-test: a staging copy, marked noindex, that never touches /journal.
            Only --prefix journal builds the live, indexable pages.
  --check   build in memory and fail if a page on disk differs (for check.sh).

Markdown subset: ## and ### headings, paragraphs, "- " lists, "> " quotes (a quote line in
Devanagari is set as a verse), **bold**, *italic*, [text](url), {{image2}}.
The section "## Short answers" is read as question/answer pairs and also becomes FAQ JSON-LD.
Never link a site path with a trailing slash: /x/ becomes /x/.html on CloudFront.
"""
import argparse, glob, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, 'frontend', 'public')
SRC = os.path.join(ROOT, 'content', 'journal')
SITE = 'https://www.akara.studio'
LIVE = 'journal'
DEV = re.compile(r'[\u0900-\u097f]')
MONTHS = 'January February March April May June July August September October November December'.split()

CSS = """
:root{--paper:#f4ede1;--ink:#1a1510;--muted:#6b6052;--gold:#9c6f2b;--rule:rgba(26,21,16,.18);--ease:cubic-bezier(.22,.61,.36,1);
--serif:'Instrument Serif',Georgia,serif;--mono:'JetBrains Mono',ui-monospace,'SF Mono',Menlo,monospace;--dev:'Tiro Devanagari Sanskrit','Noto Serif Devanagari',serif}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:#0b0b0a;color:var(--ink);font-family:'Iowan Old Style',Georgia,'Times New Roman',serif;line-height:1.68}
a{color:var(--gold)}
.wrap{max-width:1240px;width:94%;margin:0 auto;background:var(--paper);min-height:100vh;padding:0 clamp(18px,4vw,64px) 96px;box-shadow:0 0 150px rgba(0,0,0,.55)}
.masthead{text-align:center;padding:38px 0 16px;border-bottom:3px double var(--ink)}
.masthead a{color:inherit;text-decoration:none}
.masthead .title{font-family:var(--serif);font-style:italic;font-size:clamp(44px,7vw,92px);line-height:.92}
.masthead .sub{font:11px/1.5 var(--mono);letter-spacing:.3em;text-transform:uppercase;color:var(--muted);margin-top:10px}
.crumbs{font:11px/1.6 var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--muted);padding:18px 0 0}
.crumbs a{text-decoration:none}
.kicker{font:11px/1.6 var(--mono);letter-spacing:.3em;text-transform:uppercase;color:var(--gold);margin:24px 0 8px}
h1{font-family:var(--serif);font-weight:400;font-size:clamp(38px,6vw,80px);line-height:1.02;letter-spacing:-.015em;margin:0 0 18px;text-wrap:balance;max-width:19ch}
.dek{font-family:var(--serif);font-style:italic;font-size:clamp(19px,2.4vw,29px);line-height:1.38;color:#3a3228;margin:0 0 22px;text-wrap:balance;max-width:56ch}
.byline{font:11px/1.6 var(--mono);letter-spacing:.16em;text-transform:uppercase;color:var(--muted);border-top:1px solid var(--rule);border-bottom:1px solid var(--rule);padding:14px 0;margin:0 0 34px;display:flex;flex-wrap:wrap;gap:8px 24px;justify-content:space-between}
.cols{display:grid;grid-template-columns:minmax(0,1.75fr) minmax(0,1fr);gap:clamp(28px,4vw,60px);align-items:start}
.body{font-size:19px;min-width:0}
.body p{margin:0 0 18px}
.body>p:first-of-type::first-letter{font-family:var(--serif);font-size:4.5em;line-height:.8;float:left;padding:.06em .1em 0 0;color:var(--gold)}
.body h2{font-family:var(--serif);font-weight:400;font-size:clamp(28px,3vw,38px);line-height:1.12;margin:36px 0 14px;border-top:1px solid var(--rule);padding-top:20px;text-wrap:balance}
.body h3{font:12px/1.5 var(--mono);letter-spacing:.22em;text-transform:uppercase;color:var(--gold);margin:26px 0 10px}
.body ul{margin:0 0 18px;padding-left:20px}
.body li{margin:0 0 9px}
.body blockquote{margin:28px 0;padding:6px 0 6px 24px;border-left:3px solid var(--gold)}
.body blockquote p{margin:0 0 6px}
.body .verse{font-family:var(--dev);font-size:clamp(20px,2.3vw,27px);line-height:1.7}
.body blockquote em{font-family:var(--serif);font-size:clamp(20px,2.2vw,25px);line-height:1.36;color:#2a241c;display:block;margin-top:10px}
.faq h3{font:400 23px/1.25 var(--serif);letter-spacing:0;text-transform:none;color:var(--ink);margin:22px 0 6px}
figure{margin:0 0 30px}
figure img{width:100%;height:auto;display:block;border:1px solid var(--rule)}
figcaption{font:11px/1.5 var(--mono);letter-spacing:.1em;color:var(--muted);padding-top:10px;text-transform:uppercase}
.rail{position:sticky;top:24px}
.card{border:1px solid var(--rule);padding:18px;background:rgba(255,255,255,.34)}
.card .label{font:11px/1.5 var(--mono);letter-spacing:.24em;text-transform:uppercase;color:var(--gold)}
.card .name{font:400 28px/1.15 var(--serif);margin:6px 0 6px}
.card .line{font-size:15px;color:var(--muted);margin:0 0 16px}
.btn{display:block;text-align:center;background:var(--ink);color:var(--paper);text-decoration:none;font:12px/1 var(--mono);letter-spacing:.2em;text-transform:uppercase;padding:17px 14px;transition:background 1s var(--ease),color 1s var(--ease)}
.btn:hover,.btn:focus-visible{background:var(--gold);color:#fff}
.endbuy{margin-top:40px}
.note{font:11px/1.6 var(--mono);letter-spacing:.08em;color:var(--muted);margin-top:34px;border-top:1px solid var(--rule);padding-top:14px}
.list{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);gap:clamp(24px,4vw,56px);padding-top:34px}
.item{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.5fr);gap:22px;border-bottom:1px solid var(--rule);padding:0 0 26px;margin:0 0 26px;color:inherit;text-decoration:none}
.item img{width:100%;height:auto;aspect-ratio:1/1;object-fit:cover;border:1px solid var(--rule);display:block}
.item h2{font:400 clamp(26px,3vw,38px)/1.1 var(--serif);margin:6px 0 10px;text-wrap:balance}
.item p{margin:0;font-size:17px;color:#3a3228}
.about p{font:italic 21px/1.45 var(--serif);color:#3a3228;margin:0 0 14px}
.foot{font:11px/1.6 var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--muted);text-align:center;margin-top:60px;border-top:3px double var(--ink);padding-top:18px}
.foot a{text-decoration:none}
.r{animation:rise 1.2s var(--ease) both}
.r2{animation-delay:.14s}.r3{animation-delay:.28s}.r4{animation-delay:.42s}
@keyframes rise{from{opacity:0;transform:translateY(14px)}}
@media (max-width:860px){.cols,.list{grid-template-columns:1fr}.rail{position:static;order:-1}.rail .card{display:none}.body{font-size:18px}.item{grid-template-columns:1fr}}
@media (prefers-reduced-motion:reduce){.r{animation:none}.btn{transition:none}}
"""

TRACK = """<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-BQEB260FD7"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-BQEB260FD7');
</script>
<script async src="/akara/ak-track.js"></script>"""


def esc(s):
    return html.escape(s, quote=True)


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', lambda m: '<a href="%s"%s>%s</a>' % (
        esc(m.group(2)), ' rel="noopener" target="_blank"' if m.group(2).startswith('http') else '', m.group(1)), s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
    return re.sub(r'\*([^*]+)\*', r'<em>\1</em>', s)


def plain(s):
    return re.sub(r'\*+|\[([^\]]+)\]\([^)]+\)', lambda m: m.group(1) or '', s)


def load(path):
    text = open(path, encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---\n(.*)', text, re.S)
    if not m:
        sys.exit(f'{path}: no front-matter block')
    meta = dict((k.strip(), v.strip()) for k, v in (l.split(':', 1) for l in m.group(1).splitlines() if l.strip()))
    for k in ('slug', 'title', 'headline', 'description', 'dek', 'date', 'image', 'image_alt', 'og'):
        if not meta.get(k):
            sys.exit(f'{path}: front-matter has no "{k}"')
    if meta['slug'] != os.path.basename(path)[:-3]:
        sys.exit(f'{path}: slug must equal the file name')
    meta['body'] = m.group(2)
    return meta


def figure(src, alt, cap, eager=False):
    return ('<figure><img src="%s" width="1200" height="1200" alt="%s" loading="%s">%s</figure>'
            % (esc(src), esc(alt), 'eager' if eager else 'lazy', '<figcaption>%s</figcaption>' % esc(cap) if cap else ''))


def render(meta):
    """Markdown body -> (html, faq pairs)."""
    out, faq, in_faq = [], [], False
    blocks = [b for b in re.split(r'\n\s*\n', meta['body'].strip()) if b.strip()]
    for b in blocks:
        lines = b.split('\n')
        if b.startswith('## '):
            in_faq = b[3:].strip().lower() == 'short answers'
            out.append(('<div class="faq">' if in_faq else '') + '<h2>%s</h2>' % inline(b[3:].strip()))
        elif b.startswith('### '):
            out.append('<h3>%s</h3>' % inline(b[4:].strip()))
        elif b.strip() == '{{image2}}':
            if meta.get('image2'):
                out.append(figure(meta['image2'], meta.get('image2_alt', ''), meta.get('image2_caption', '')))
        elif all(l.startswith('- ') for l in lines):
            out.append('<ul>%s</ul>' % ''.join('<li>%s</li>' % inline(l[2:]) for l in lines))
        elif all(l.startswith('>') for l in lines):
            ps = []
            for l in (l[1:].strip() for l in lines):
                ps.append('<p class="verse" lang="sa">%s</p>' % inline(l) if DEV.search(l) else '<p>%s</p>' % inline(l))
            out.append('<blockquote>%s</blockquote>' % ''.join(ps))
        elif in_faq and re.match(r'\*\*[^*]+\*\*$', lines[0]) and len(lines) > 1:
            q, a = lines[0][2:-2], ' '.join(lines[1:])
            faq.append((q, plain(a)))
            out.append('<h3>%s</h3><p>%s</p>' % (inline(q), inline(a)))
        else:
            out.append('<p>%s</p>' % inline(' '.join(lines)))
    if any('<div class="faq">' in o for o in out):
        out.append('</div>')
    return '\n'.join(out), faq


def nice_date(d):
    y, m, dd = d.split('-')
    return f'{int(dd)} {MONTHS[int(m) - 1]} {y}'


def head(title, desc, url, og, og_alt, kind, live, extra=''):
    robots = 'index, follow, max-image-preview:large, max-snippet:-1' if live else 'noindex, nofollow'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · Akara Journal</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{kind}">
<meta property="og:site_name" content="Akara Journal">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="en_IN">
<meta property="og:image" content="{SITE}{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@Akara__1">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE}{og}">
<meta name="theme-color" content="#f4ede1">
<link rel="icon" href="/favicon.ico">
<link href="/akara/rudrashtakam/fonts/fonts.css" rel="stylesheet">
{extra}<style>{CSS}</style>
{TRACK}
</head>
"""


def masthead(prefix):
    return f"""<header class="masthead">
<a href="/{prefix}"><div class="title">Akara Journal</div></a>
<div class="sub">Essays on the art · Pune</div>
</header>"""


FOOT = '<footer class="foot"><a href="/">akara.studio</a> · <a href="/shop">Shop</a> · <a href="/darshan">Darśana</a></footer>'


def ld(obj):
    return '<script type="application/ld+json">%s</script>\n' % json.dumps(obj, ensure_ascii=False).replace('</', '<\\/')


def essay_page(meta, prefix):
    live = prefix == LIVE
    url = f"{SITE}/{prefix}/{meta['slug']}"
    body, faq = render(meta)
    shop = f"/shop/{meta['product_handle']}" if meta.get('product_handle') else ''
    graph = [{
        '@type': 'Article', 'headline': meta['headline'], 'description': meta['description'],
        'image': [SITE + meta['image']], 'datePublished': meta['date'], 'dateModified': meta.get('updated', meta['date']),
        'author': {'@type': 'Organization', 'name': 'Akara Studio', 'url': SITE},
        'publisher': {'@type': 'Organization', 'name': 'Akara', 'url': SITE},
        'mainEntityOfPage': url, 'keywords': meta.get('keywords', ''), 'inLanguage': 'en-IN',
    }, {
        '@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Journal', 'item': f'{SITE}/{prefix}'},
            {'@type': 'ListItem', 'position': 3, 'name': meta['headline'], 'item': url}]}]
    if faq:
        graph.append({'@type': 'FAQPage', 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]})
    extra = ld({'@context': 'https://schema.org', '@graph': graph})
    extra += f'<meta property="article:published_time" content="{meta["date"]}">\n'
    extra += f'<link rel="preload" as="image" href="{esc(meta["image"])}">\n'
    card = ''
    if shop:
        card = f"""<div class="card">
<div class="label">The print</div>
<div class="name">{esc(meta.get('product_name', 'See the print'))}</div>
<p class="line">{esc(meta.get('product_line', ''))}</p>
<a class="btn" href="{shop}" data-track="journal_buy">See it in the shop →</a>
</div>"""
    return head(meta['title'], meta['description'], url, meta['og'], meta['image_alt'], 'article', live, extra) + f"""<body>
<div class="wrap">
{masthead(prefix)}
<nav class="crumbs"><a href="/">Home</a> → <a href="/{prefix}">Journal</a> → <span>{esc(meta.get('deity', 'Essay'))}</span></nav>
<article>
<div class="kicker r">{esc(meta.get('kicker', 'Essay'))}</div>
<h1 class="r r2">{esc(meta['headline'])}</h1>
<p class="dek r r3">{esc(meta['dek'])}</p>
<div class="byline r r4"><span>By the Akara Studio Desk</span><time datetime="{meta['date']}">{nice_date(meta['date'])}</time><span>Pune</span></div>
<div class="cols">
<div class="body">
{body}
<div class="endbuy">{card}</div>
<p class="note">Vastu and astrology on this page are household custom, set down as custom. Nothing here is a promise of wealth or health.</p>
</div>
<aside class="rail">
{figure(meta['image'], meta['image_alt'], meta.get('image_caption', ''), eager=True)}
{card}
</aside>
</div>
</article>
{FOOT}
</div>
</body>
</html>
"""


def index_page(metas, prefix):
    live = prefix == LIVE
    url = f'{SITE}/{prefix}'
    desc = 'Essays on Akara devotional art: what each picture means, the verse behind it, and where it can hang in a home.'
    items = ''.join(f"""<a class="item" href="/{prefix}/{m['slug']}">
<img src="{esc(m['image'])}" width="1200" height="1200" alt="{esc(m['image_alt'])}" loading="lazy">
<div><div class="kicker" style="margin-top:0">{esc(m.get('kicker', 'Essay'))} · {nice_date(m['date'])}</div>
<h2>{esc(m['headline'])}</h2><p>{esc(m['dek'])}</p></div>
</a>""" for m in metas)
    extra = ld({'@context': 'https://schema.org', '@type': 'Blog', 'name': 'Akara Journal', 'url': url, 'description': desc,
                'blogPost': [{'@type': 'BlogPosting', 'headline': m['headline'], 'url': f"{url}/{m['slug']}",
                              'datePublished': m['date']} for m in metas]})
    og = metas[0]['og'] if metas else '/akara/rudrashtakam/og.jpg'
    return head('Essays on devotional art', desc, url, og, 'Akara Journal', 'website', live, extra) + f"""<body>
<div class="wrap">
{masthead(prefix)}
<div class="list">
<main>{items}</main>
<aside class="about">
<div class="kicker" style="margin-top:0">About this journal</div>
<p>One picture, one essay.</p>
<p>What the image means, the verse behind it, and where it can hang in a home.</p>
<p>Custom is called custom. Scripture is quoted from the text.</p>
</aside>
</div>
{FOOT}
</div>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--prefix', default='journal-test')
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    if not re.fullmatch(r'journal(-[a-z0-9]+)?', args.prefix):
        sys.exit('prefix must be journal or journal-<name>')
    metas = sorted((load(p) for p in glob.glob(os.path.join(SRC, '*.md'))), key=lambda m: m['date'], reverse=True)
    pages = {os.path.join(PUB, f'{args.prefix}.html'): index_page(metas, args.prefix)}
    for m in metas:
        pages[os.path.join(PUB, args.prefix, f"{m['slug']}.html")] = essay_page(m, args.prefix)
    stale = 0
    for path, text in pages.items():
        if re.search(r'href="/[^"]+/"', text):
            sys.exit(f'{path}: a site link ends with "/" (CloudFront would serve /x/.html)')
        rel = os.path.relpath(path, ROOT)
        if args.check:
            if not os.path.exists(path) or open(path, encoding='utf-8').read() != text:
                print('STALE', rel); stale = 1
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'w', encoding='utf-8').write(text)
        print('wrote', rel)
    if args.check:
        print('journal_build: %s' % ('STALE pages, run scripts/journal_build.py --prefix %s' % args.prefix if stale else f'{len(pages)} pages ok'))
        sys.exit(stale)


if __name__ == '__main__':
    main()
