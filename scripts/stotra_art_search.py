#!/usr/bin/env python3
"""Find art for a stotra run in every place Akara art is kept. Prints a ranked pick list.

Usage: stotra_art_search.py WORD [WORD ...] [--limit 40] [--refresh]
  e.g. stotra_art_search.py bhairava dog trident

Sources, in this order:
  darshan  Darśana gallery catalog (deity tags, form, caption) from the site bucket
  mj       Midjourney jobs: prompts, profile and moodboard codes. Local cache.
  style    Style library prompts (watermark app akara/intelligence/.data/style-library)
  print    Print originals: T Shirt Printing/01_bronze/originals (file names hold the prompt and job id)
The Midjourney cache is posts/_cache/mj_jobs.json if present, else the intelligence copy (stops 2026-10-04).
--refresh scans the live DynamoDB table akara-mj-jobs into posts/_cache/mj_jobs.json. That scan needs the
account root keys: get the owner's OK first, then run it with
  unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY && python3 -I stotra_art_search.py --refresh
Every pick shows its Midjourney job id when one is known, so the original prompt can be reused.
"""
import glob, json, os, re, subprocess, sys

HOME = os.path.expanduser('~')
AKARA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS = os.path.join(os.path.dirname(AKARA), 'posts')
CACHE = os.path.join(POSTS, '_cache')
INTEL = os.path.join(HOME, 'watermark app akara', 'intelligence', '.data')
PRINT = '/Volumes/AKARA SSD/T Shirt Printing/01_bronze/originals'
BUCKET = 'akara-frontend-738983679688-us-east-1'
UUID = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')


def stems(words):
    # bhairava / bhairav / bhairavā all match: drop a final vowel, ignore case and diacritics
    out = []
    for w in words:
        w = w.lower().translate(str.maketrans('āīūṛṣśṇṭḍṃḥ', 'aiursnntdmh'))
        out.append(w[:-1] if len(w) > 4 and w[-1] in 'aeiou' else w)
    return out


def norm(s):
    return (s or '').lower().translate(str.maketrans('āīūṛṣśṇṭḍṃḥ', 'aiursnntdmh'))


def score(text, keys):
    t = norm(text)
    return sum(1 for k in keys if k in t)


def darshan():
    f = os.path.join(CACHE, 'darshan_catalog.json')
    os.makedirs(CACHE, exist_ok=True)
    subprocess.run(['aws', 's3', 'cp', f's3://{BUCKET}/akara/darshan/catalog.json', f, '--quiet'], check=False)
    if not os.path.exists(f):
        print('darshan: catalog not fetched (aws keys?)', file=sys.stderr)
        return
    for it in json.load(open(f, encoding='utf-8'))['items']:
        text = ' '.join([it.get('title', ''), it.get('form', ''), it.get('caption', ''), ' '.join(it.get('deities', []))])
        yield 'darshan', text, {'ratio': it.get('ratio'), 'where': f'https://www.akara.studio/darshan/art/{it.get("slug")}',
                                'file': it.get('fileKey'), 'job': None}


def mj():
    f = os.path.join(CACHE, 'mj_jobs.json')
    if not os.path.exists(f):
        f = os.path.join(INTEL, 'mj_jobs.json')
    print(f'mj: using {f}', file=sys.stderr)
    for j in json.load(open(f, encoding='utf-8')):
        cmd = j.get('full_command') or j.get('prompt') or ''
        codes = ' '.join(c.get('code', '') for c in (j.get('personalization_codes') or []))
        yield 'mj', cmd, {'ratio': f'{j.get("width")}x{j.get("height")}', 'job': j.get('id') or j.get('jobId'),
                          'where': f'https://alpha.midjourney.com/jobs/{j.get("id") or j.get("jobId")}', 'codes': codes}


def style():
    f = os.path.join(INTEL, 'style-library', 'manifest.json')
    if not os.path.exists(f):
        return
    for e in json.load(open(f, encoding='utf-8'))['entries']:
        yield 'style', f'{e.get("title", "")} {e.get("prompt", "")}', {'ratio': e.get('params'), 'where': e.get('id'),
                                                                        'job': None}


def prints():
    for p in glob.glob(os.path.join(PRINT, '*')):
        n = os.path.basename(p)
        m = UUID.search(n)
        yield 'print', n.replace('_', ' '), {'where': p, 'job': m.group(0) if m else None, 'ratio': ''}


def refresh():
    os.makedirs(CACHE, exist_ok=True)
    items, tok = [], None
    while True:
        cmd = ['aws', 'dynamodb', 'scan', '--table-name', 'akara-mj-jobs', '--output', 'json']
        if tok:
            cmd += ['--starting-token', tok]
        r = json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout)
        for it in r.get('Items', []):
            row = {k: list(v.values())[0] for k, v in it.items()}
            raw = row.get('raw') or row.get('json')
            items.append(json.loads(raw) if isinstance(raw, str) and raw.startswith('{') else row)
        tok = r.get('NextToken')
        if not tok:
            break
    json.dump(items, open(os.path.join(CACHE, 'mj_jobs.json'), 'w'), ensure_ascii=False)
    print(f'refresh: {len(items)} Midjourney jobs cached in {CACHE}/mj_jobs.json')


def main():
    a = sys.argv[1:]
    if '--refresh' in a:
        return refresh()
    limit = 40
    if '--limit' in a:
        i = a.index('--limit'); limit = int(a[i + 1]); del a[i:i + 2]
    words = [w for w in a if not w.startswith('--')]
    if not words:
        sys.exit(__doc__)
    keys = stems(words)
    hits = []
    for src in (darshan, mj, style, prints):
        for name, text, meta in src():
            s = score(text, keys)
            if s:
                hits.append((s, name, text, meta))
    order = {'darshan': 0, 'mj': 1, 'style': 2, 'print': 3}
    hits.sort(key=lambda h: (-h[0], order[h[1]]))
    seen = set()
    shown = 0
    for s, name, text, meta in hits:
        k = meta.get('job') or meta.get('where')
        if k in seen:
            continue
        seen.add(k)
        print(f'{s}/{len(keys)} {name:7} {meta.get("ratio") or "":>10}  job={meta.get("job") or "-"}  {meta.get("where")}')
        print(f'          {text[:150]}' + (f'  [codes: {meta["codes"]}]' if meta.get('codes') else ''))
        shown += 1
        if shown >= limit:
            break
    by = {}
    for _, name, _, _ in hits:
        by[name] = by.get(name, 0) + 1
    print(f'art search: {len(hits)} hits ' + ', '.join(f'{k} {v}' for k, v in by.items()), file=sys.stderr)


if __name__ == '__main__':
    main()
