#!/usr/bin/env python3
"""Build a stotra's carousel and web page from one work.json.

Usage: stotra_build.py posts/<work>/work.json [--check]

Writes posts/<work>/deck.html (rendered by stotra_render.sh) and
akara/frontend/public/<slug>.html (shipped by ship.sh). With --check it writes
nothing and fails when either file differs from what work.json would build.
"page_public": false in work.json keeps the page at posts/<work>/page.html until
the owner approves it (G3); set it true then, add the sitemap line, and ship.

Templates: akara/content/stotra/templates/{deck,page}.html.
Frame kinds in work.json:
  "verse": built from fields (kick, num, dev lines, iast, meaning, deeper).
  "html":  free text column: "deck" (inside .txt) and "page" (inside .leaf).
           {{n}} and {{N}} become this frame's number and the frame count.
Verse Devanagari must still come from content/sanskrit/<work>.sa.txt:
check_sanskrit.py checks both outputs in check.sh.
"""
import json, os, shutil, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(ROOT, 'content', 'stotra', 'templates')
ASSETS = os.path.join(ROOT, 'content', 'stotra', 'assets')


def ensure_assets(work_dir, slug):
    """Shared fonts and the AKARA seal crystals: copy them in where missing, never overwrite."""
    page_dir = os.path.join(ROOT, 'frontend', 'public', 'akara', slug)
    pairs = [(os.path.join(ASSETS, 'fonts'), os.path.join(work_dir, 'fonts')),
             (os.path.join(ASSETS, 'fonts'), os.path.join(page_dir, 'fonts'))]
    for c in ('gold', 'vermilion'):
        pairs.append((os.path.join(ASSETS, 'brand', f'crystal-{c}-tight.png'), os.path.join(work_dir, 'brand', f'crystal-{c}-tight.png')))
    pairs.append((os.path.join(ASSETS, 'brand', 'crystal-gold-tight.png'), os.path.join(page_dir, 'crystal-gold-tight.png')))
    for src, dst in pairs:
        if os.path.exists(dst):
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, dst)
        print(f'copied {dst}')


def art_style(a):
    parts = []
    for k in ('aw', 'ax', 'ap', 'af', 'fs', 'vh'):
        if a.get(k):
            parts.append(f'--{k}:{a[k]}')
    return ';'.join(parts)


def fill(s, n, total):
    return s.replace('{{n}}', str(n)).replace('{{N}}', str(total))


def deck_frame(f, n, total):
    cls = ['frame', f['theme']] + (['flip'] if f.get('flip') else []) + (['bleed'] if f.get('bleed') else [])
    a = f['art']
    if f['kind'] == 'verse':
        v = f['verse']
        dev = ''.join(f'<span>{l}</span>' for l in v['dev'])
        txt = (f'    <div class="kick"><b>{v["kick_b"]}</b> · {v["kick"]}</div>\n'
               f'    <div class="num">{v["num"]}</div>\n'
               f'    <div class="dev">{dev}</div>\n'
               f'    <div class="iast">{v["iast"]}</div>\n'
               f'    <div class="rule"></div>\n'
               f'    <div class="lab">Meaning</div>\n'
               f'    <div class="mean">{v["meaning"]}</div>\n'
               f'    <div class="rule"></div>\n'
               f'    <div class="lab">Deeper</div>\n'
               f'    <div class="deep">{v["deeper"]}</div>\n'
               f'    <div class="foot"><span>{n} / {total}</span><span class="brand">akara.studio</span></div>\n')
    else:
        txt = fill(f['deck'], n, total)
    veil = '<div class="veil"></div>' if a.get('vh') else ''
    return (f'<!-- {n:02d} {f["label"]} -->\n'
            f'<section class="{" ".join(cls)}" id="f{n}">\n'
            f'  <div class="art" style="{art_style(a)}"><img src="art/{a["file"]}">{veil}</div>\n'
            f'  <div class="txt">\n{txt}  </div>\n</section>\n')


def page_leaf(f, n, total):
    a = f['art']
    attrs = f'data-art="{a["id"]}" data-pos="{a.get("page_pos") or a["ap"]}" data-theme="{f["theme"]}"'
    if a.get('af'):
        attrs += f' data-filter="{a["af"]}"'
    if f['kind'] == 'verse':
        v = f['verse']
        dev = ''.join(f'<span>{l}</span>' for l in v['dev'])
        body = (f'  <div class="kick r"><b>{v["kick_b"]}</b> · {v["kick"]}</div>\n'
                f'  <div class="num r">{v["num"]}</div>\n'
                f'  <div class="dev r" lang="sa">{dev}</div>\n'
                f'  <div class="iast r">{v["iast"]}</div>\n'
                f'  <div class="rule r"></div>\n'
                f'  <div class="lab r">Meaning</div>\n'
                f'  <p class="mean r">{v["meaning"]}</p>\n'
                f'  <div class="rule r"></div>\n'
                f'  <div class="lab r">Deeper</div>\n'
                f'  <p class="deep r">{v["deeper"]}</p>\n'
                f'  <div class="pg r">{n} / {total}</div>\n')
    else:
        body = fill(f['page'], n, total)
    return f'<!-- {n:02d} {f["label"]} -->\n<section class="leaf" {attrs}>\n{body}</section>\n'


def q(s):
    return urllib.parse.quote(s, safe='')


def build(work):
    frames, total = work['frames'], len(work['frames'])
    w = dict(work['page'])
    w.update(slug=work['slug'], title=work['title'], N=str(total), first_art=frames[0]['art']['id'],
             url=q(f'https://www.akara.studio/{work["slug"]}'))
    deck = open(os.path.join(TPL, 'deck.html'), encoding='utf-8').read()
    page = open(os.path.join(TPL, 'page.html'), encoding='utf-8').read()
    deck = deck.replace('{{FRAMES}}', '\n'.join(deck_frame(f, i + 1, total) for i, f in enumerate(frames)))
    page = page.replace('{{LEAVES}}', '\n'.join(page_leaf(f, i + 1, total) for i, f in enumerate(frames)))
    for k, v in w.items():
        if isinstance(v, str):
            deck = deck.replace('{{' + k + '}}', v)
            page = page.replace('{{' + k + '}}', v)
    for name, s in (('deck', deck), ('page', page)):
        if '{{' in s:
            sys.exit(f'stotra_build: unfilled token in {name}: ' + s[s.index('{{'):s.index('{{') + 30])
    return deck, page


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1:
        sys.exit(__doc__)
    path = os.path.abspath(args[0])
    work = json.load(open(path, encoding='utf-8'))
    deck, page = build(work)
    outs = {os.path.join(os.path.dirname(path), 'deck.html'): deck,
            (os.path.join(ROOT, 'frontend', 'public', work['slug'] + '.html') if work.get('page_public', True)
             else os.path.join(os.path.dirname(path), 'page.html')): page}
    bad = 0
    if '--check' not in sys.argv:
        ensure_assets(os.path.dirname(path), work['slug'])
    for out, s in outs.items():
        if '--check' in sys.argv:
            old = open(out, encoding='utf-8').read() if os.path.exists(out) else ''
            if old != s:
                bad += 1
                print(f'STALE {out}: differs from work.json (run stotra_build.py without --check)')
        else:
            open(out, 'w', encoding='utf-8').write(s)
            print(f'wrote {out}')
    if bad:
        sys.exit(1)
    if '--check' in sys.argv:
        print(f'stotra_build: {work["slug"]} deck + page match work.json')


if __name__ == '__main__':
    main()
