#!/usr/bin/env python3
"""Fail when a page, deck or poster carries Devanagari that is not in a checked source.

Usage: check_sanskrit.py FILE [FILE...]
Sources: every akara/content/sanskrit/*.txt: published texts (*.sa.txt, with a '# source:' line)
and allow.txt (titles, mantras, phrases the owner approved).
Each Devanagari run of 6+ letters in FILE must appear inside a source after normalising
spaces, danda, digits and anusvara/class-nasal spelling. Hindi/Avadhī texts (Tulsīdās) are
also checked: candrabindu (ँ) reads as anusvara (ं) and nukta letters (ड़ ढ़) read as plain letters,
because editions print these both ways.
- NOT IN SOURCE: text no source has (invented, misspelt, or a missing source). Exit 1.
- SPLIT SANDHI: the source's words with their joins split (परेशं अखण्डं for
  परेशमखण्डं). Printed as a warning; the owner decides which form to use.
"""
import glob, html, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'content', 'sanskrit')
DEV = re.compile(r'[ऀ-ॿ][ऀ-ॿ\s‌‍।॥ऽ]*[ऀ-ॿ]')
NASAL = re.compile(r'[ङञणनम]्(?=[क-ह])')
LETTER = re.compile(r'[ऀ-ॣॱ-ॿ]')
MATRA = {'अ': '', 'आ': 'ा', 'इ': 'ि', 'ई': 'ी', 'उ': 'ु', 'ऊ': 'ू', 'ए': 'े', 'ऐ': 'ै', 'ओ': 'ो', 'औ': 'ौ'}
SPLIT = re.compile(r'([ं्])([अआइईउऊएऐओऔ])')


HINDI = str.maketrans({'\u0901': '\u0902', '\u093c': None, '\u095c': '\u0921', '\u095d': '\u0922'})  # ँ→ं, drop nukta, ड़→ड, ढ़→ढ


def norm(s):
    s = re.sub(r'[\s‌‍।॥०-९]', '', s).translate(HINDI)
    return NASAL.sub('ं', s)


def join(s):
    """Undo a sandhi split: परेशंअखण्डं -> परेशमखण्डं, यावद्उमा -> यावदुमा."""
    return SPLIT.sub(lambda m: ('म' if m.group(1) == 'ं' else '') + MATRA[m.group(2)], s)


def sources():
    out = []
    for p in sorted(glob.glob(os.path.join(SRC, '*.txt'))):
        for line in open(p, encoding='utf-8'):
            if not line.startswith('#') and line.strip():
                out.append(norm(line))
    return '\n'.join(out)


def runs(text):
    text = html.unescape(re.sub(r'<[^>]+>', ' ', text))
    for m in DEV.finditer(text):
        for part in re.split(r'[।॥]', m.group()):
            if len(LETTER.findall(part)) >= 6:
                yield ' '.join(part.split())


def main(files):
    known = sources()
    joined = join(known)
    bad, split = [], []
    for f in files:
        for r in runs(open(f, encoding='utf-8').read()):
            n = norm(r)
            if not n or n in known:
                continue
            # A line can also end or start at a join: परेशं | अखण्डं on two poster lines.
            j = join(n)
            forms = {j, j[:-1] + 'म' if j.endswith('ं') else j}
            forms |= {x[1:] if x[:1] == 'अ' else MATRA.get(x[:1], x[:1]) + x[1:] for x in list(forms)}
            (split if any(x in joined for x in forms) else bad).append((f, r))
    for f, r in split:
        print(f'SPLIT SANDHI   {os.path.basename(f)}: {r}')
    for f, r in bad:
        print(f'NOT IN SOURCE  {os.path.basename(f)}: {r}')
    print(f'{len(bad)} not in source, {len(split)} split sandhi, {len(files)} file(s)')
    return 1 if bad else 0


if __name__ == '__main__':
    if not sys.argv[1:]:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1:]))
