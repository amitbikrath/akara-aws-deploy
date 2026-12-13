#!/usr/bin/env python3
"""Gate G2: fail unless every claim in posts/<work>/FACTS.md has a source and the fresh checker's OK.

Usage: facts_check.py posts/<work>/work.json
FACTS.md table columns: | # | Frame | Claim | Source | Label | Checker |
- Source or Label must be filled (Label = text that goes on the frame: "folk belief", "one reading").
- No row may say [memory]. Checker must start with "OK " and name the reference used.
- No deity age: "is 3,000", "3000 years old" and the like fail.
- Every frame except the first and the last needs at least one row.
- Iconography: every art file the frames use needs ICON rows, one per figure, animal and
  held object in it: | ICON | <art file> | <what is drawn> | <dhyāna line or source> | | OK ... |
  An element with no source is removed from the art first (SAB 2026-12: a mongoose).
- Post copy: every "## " section of posts/<work>/*POST*.md needs a line "Facts: 3, 12"
  naming fact rows (or "Facts: none" for a section with no claim). SAB 2026-12: a reply
  invented "Lakṣmī comes to stay".
The checker prompt is content/stotra/FACT_CHECKER.md.
"""
import json, os, re, sys

AGE = re.compile(r'\b\d[\d,]{2,}\s*(years?|yrs)\b|\bis\s+\d[\d,]{2,}\b', re.I)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    wp = os.path.abspath(sys.argv[1])
    work = json.load(open(wp, encoding='utf-8'))
    facts = os.path.join(os.path.dirname(wp), 'FACTS.md')
    if not os.path.exists(facts):
        sys.exit(f'facts_check: {facts} is missing (stotra-post step 2)')
    bad, rows, framed, nums, iconed = [], 0, set(), set(), set()
    for line in open(facts, encoding='utf-8'):
        c = [x.strip() for x in line.strip().strip('|').split('|')]
        if len(c) == 6 and c[0].upper() == 'ICON':
            iconed.add(c[1])
            if not c[3]:
                bad.append(f'ICON {c[1]} "{c[2]}": no dhyāna line or source (take it out of the art)')
            if not re.match(r'OK\s+\S', c[5]):
                bad.append(f'ICON {c[1]} "{c[2]}": checker says "{c[5] or "nothing"}"')
            continue
        if len(c) != 6 or not c[0].isdigit():
            continue
        nums.add(int(c[0]))
        rows += 1
        num, frame, claim, source, label, checker = c
        framed.update(int(x) for x in re.findall(r'\d+', frame))
        why = []
        if '[memory]' in line.lower():
            why.append('[memory] row')
        if not source and not label:
            why.append('no source and no label')
        if AGE.search(claim) and not label:
            why.append('looks like a deity age or date')
        if not re.match(r'OK\s+\S', checker):
            why.append(f'checker says "{checker or "nothing"}"')
        if why:
            bad.append(f'row {num} (frame {frame}): ' + '; '.join(why))
    arts = sorted({f['art']['file'] for f in work['frames'] if not f['art']['file'].startswith('tbd')} |
                  {o['art']['file'] for f in work['frames'] for o in (f.get('set') or {}).values() if 'file' in o.get('art', {})})
    no_icon = [a for a in arts if a not in iconed]
    if no_icon:
        bad.append('art with no ICON rows: ' + ', '.join(no_icon))
    for post in sorted(x for x in os.listdir(os.path.dirname(wp)) if 'POST' in x and x.endswith('.md')):
        sec = None
        for line in open(os.path.join(os.path.dirname(wp), post), encoding='utf-8').read().split('\n## ')[1:]:
            sec = line.split('\n', 1)[0][:50]
            m = re.search(r'^Facts:\s*(.*)$', line, re.M)
            if not m:
                bad.append(f'{post} "{sec}": no "Facts:" line')
                continue
            ids = {int(x) for x in re.findall(r'\d+', m.group(1))}
            if not ids and 'none' not in m.group(1).lower():
                bad.append(f'{post} "{sec}": "Facts:" names no rows')
            if ids - nums:
                bad.append(f'{post} "{sec}": Facts rows not in FACTS.md: ' + ', '.join(map(str, sorted(ids - nums))))
    n = len(work['frames'])
    missing = [i for i in range(2, n) if i not in framed]
    if missing:
        bad.append('frames with no fact row: ' + ', '.join(map(str, missing)))
    for b in bad:
        print('FACT FAIL', b)
    if not rows:
        sys.exit('facts_check: no rows in FACTS.md')
    if bad:
        sys.exit(f'facts_check: {len(bad)} problems; G2 is blocked')
    print(f'facts ok: {rows} rows, every frame covered, all checked by the fresh checker')


if __name__ == '__main__':
    main()
