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
  "verse": built from fields (kick, num, dev lines, iast, meaning, deeper; optional
           "refrain": lines of a repeated last line, shown in the accent colour under the verse).
"layout" (optional, per frame or per set): extra class on the deck frame, styled by deck_css (e.g. "mist").
"deck_css" / "page_css" (optional): extra CSS for this work's deck / page only (shared templates stay unchanged).
Art: "file" is the master the fact ledger names (ICON rows); optional "src" is a smaller
copy of the same picture for the deck (e.g. "deck/<id>.jpg"), so 4K masters render fast.
  "html":  free text column: "deck" (inside .txt) and "page" (inside .leaf).
           {{n}} and {{N}} become this frame's number and the frame count.
Verse Devanagari must still come from content/sanskrit/<work>.sa.txt:
check_sanskrit.py checks both outputs in check.sh.

"sets" (required, the owner's answer at G1): ["mixed"] builds one deck.html where each
frame keeps its own "theme". ["dark", "light"] builds deck-dark.html (every frame night)
and deck-light.html (every frame paper). A frame may change per set with
"set": {"dark": {"art": {...}, "flip": true, "bleed": false, "style": "--acc:#c8a15a"}}.
The web page always uses each frame's own "theme".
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


ASK = ('stotra_build: work.json has no "sets". Ask the owner at G1: "One deck with mixed '
       'night/paper frames, or two full sets, dark and light?" Then write "sets": ["mixed"] '
       'or "sets": ["dark", "light"] in work.json.')
SETS = ({'mixed'}, {'dark', 'light'}, {'dark'}, {'light'})


def frame_for(f, s):
    """The frame as it shows in set s: theme forced, per-set overrides merged."""
    if s == 'mixed':
        return f
    o = (f.get('set') or {}).get(s, {})
    g = dict(f, theme='night' if s == 'dark' else 'paper', art={**f['art'], **o.get('art', {})})
    for k in ('flip', 'bleed', 'style', 'layout'):
        if k in o:
            g[k] = o[k]
    return g


def deck_name(s):
    return 'deck.html' if s == 'mixed' else f'deck-{s}.html'


def deck_frame(f, n, total):
    cls = ['frame', f['theme']] + (['flip'] if f.get('flip') else []) + (['bleed'] if f.get('bleed') else []) + ([f['layout']] if f.get('layout') else [])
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
               + (f'    <div class="refrain">' + ''.join(f'<span>{l}</span>' for l in v['refrain']) + '</div>\n' if v.get('refrain') else '') +
               f'    <div class="foot"><span>{n} / {total}</span><span class="brand">akara.studio</span></div>\n')
    else:
        txt = fill(f['deck'], n, total)
    veil = '<div class="veil"></div>' if a.get('vh') else ''
    return (f'<!-- {n:02d} {f["label"]} -->\n'
            f'<section class="{" ".join(cls)}" id="f{n}"' + (f' style="{f["style"]}"' if f.get('style') else '') + '>\n'
            f'  <div class="art" style="{art_style(a)}"><img src="art/{a.get("src") or a["file"]}">{veil}</div>\n'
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
                + (f'  <div class="refrain r" lang="sa">' + ''.join(f'<span>{l}</span>' for l in v['refrain']) + '</div>\n' if v.get('refrain') else '') +
                f'  <div class="pg r">{n} / {total}</div>\n')
    else:
        body = fill(f['page'], n, total)
    return f'<!-- {n:02d} {f["label"]} -->\n<section class="leaf" {attrs}>\n{body}</section>\n'


def q(s):
    return urllib.parse.quote(s, safe='')


def build(work):
    sets = work.get('sets')
    if not sets or set(sets) not in SETS:
        sys.exit(ASK)
    frames, total = work['frames'], len(work['frames'])
    w = dict(work['page'])
    w.update(slug=work['slug'], title=work['title'], N=str(total), first_art=frames[0]['art']['id'],
             url=q(f'https://www.akara.studio/{work["slug"]}'))
    tpl = open(os.path.join(TPL, 'deck.html'), encoding='utf-8').read()
    if work.get('deck_css'):  # per-work size tuning for the deck only, e.g. 6-line verses
        tpl = tpl.replace('</style>', work['deck_css'] + '\n</style>', 1)
    page = open(os.path.join(TPL, 'page.html'), encoding='utf-8').read()
    if work.get('page_css'):
        page = page.replace('</style>', work['page_css'] + '\n</style>', 1)
    decks = {s: tpl.replace('{{FRAMES}}', '\n'.join(deck_frame(frame_for(f, s), i + 1, total) for i, f in enumerate(frames)))
             for s in sets}
    page = page.replace('{{LEAVES}}', '\n'.join(page_leaf(f, i + 1, total) for i, f in enumerate(frames)))
    for k, v in w.items():
        if isinstance(v, str):
            decks = {s: d.replace('{{' + k + '}}', v) for s, d in decks.items()}
            page = page.replace('{{' + k + '}}', v)
    for name, s in [(deck_name(k), d) for k, d in decks.items()] + [('page', page)]:
        if '{{' in s:
            sys.exit(f'stotra_build: unfilled token in {name}: ' + s[s.index('{{'):s.index('{{') + 30])
    return decks, page


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1:
        sys.exit(__doc__)
    path = os.path.abspath(args[0])
    work = json.load(open(path, encoding='utf-8'))
    decks, page = build(work)
    outs = {os.path.join(os.path.dirname(path), deck_name(k)): d for k, d in decks.items()}
    outs.update({(os.path.join(ROOT, 'frontend', 'public', work['slug'] + '.html') if work.get('page_public', True)
             else os.path.join(os.path.dirname(path), 'page.html')): page})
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
        print(f'stotra_build: {work["slug"]} {" + ".join(deck_name(k) for k in decks)} + page match work.json')


if __name__ == '__main__':
    main()
