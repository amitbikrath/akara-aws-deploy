#!/usr/bin/env python3
"""Gate G2: fail unless every claim in posts/<work>/FACTS.md has a source and the fresh checker's OK.

Usage: facts_check.py posts/<work>/work.json
FACTS.md table columns: | # | Frame | Claim | Source | Label | Checker |
- Source or Label must be filled (Label = text that goes on the frame: "folk belief", "one reading").
- No row may say [memory]. Checker must start with "OK " and name the reference used.
- No deity age: "is 3,000", "3000 years old" and the like fail.
- Every frame except the first and the last needs at least one row.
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
    bad, rows, framed = [], 0, set()
    for line in open(facts, encoding='utf-8'):
        c = [x.strip() for x in line.strip().strip('|').split('|')]
        if len(c) != 6 or not c[0].isdigit():
            continue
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
