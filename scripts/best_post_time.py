#!/usr/bin/env python3
"""Best hour to post on X, from our own tweet history (stotra-post step 7).

Usage: best_post_time.py [--day Sun] [--json scan.json]
Reads DynamoDB akara-analytics (tweetId + snapshotAt; hourOfDay in IST, dayOfWeek Mon=0,
impressions, likes), keeps each tweet's latest snapshot, and prints median views and likes
per IST hour, best first. Scanning needs dynamodb:Scan: akara-cloud-deployer has no such
right, so it runs with the root keys (owner OK each time) or on a saved scan:
  aws dynamodb scan --table-name akara-analytics --region us-east-1 --output json > scan.json
SAB 2026-12: the first pick (9 AM) was a guess; this data said 12-1 PM (2,831 median views).
"""
import json, statistics, subprocess, sys
from collections import defaultdict

DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']


def val(a):
    """One DynamoDB-JSON attribute to a Python value."""
    (t, v), = a.items()
    return float(v) if t == 'N' else v


def main():
    args = sys.argv[1:]
    day = args[args.index('--day') + 1] if '--day' in args else None
    if '--json' in args:
        raw = json.load(open(args[args.index('--json') + 1]))
    else:
        out = subprocess.run(['aws', 'dynamodb', 'scan', '--table-name', 'akara-analytics',
                              '--region', 'us-east-1', '--output', 'json'], capture_output=True, text=True)
        if out.returncode:
            sys.exit('best_post_time: scan failed (the deployer keys cannot scan; ask the owner for root keys)\n'
                     + out.stderr.strip()[:300])
        raw = json.loads(out.stdout)
    latest = {}
    for it in raw['Items']:
        r = {k: val(v) for k, v in it.items()}
        if 'hourOfDay' not in r or 'impressions' not in r:
            continue
        if r['tweetId'] not in latest or r['snapshotAt'] > latest[r['tweetId']]['snapshotAt']:
            latest[r['tweetId']] = r
    rows = list(latest.values())
    if day:
        rows = [r for r in rows if DAYS[int(r.get('dayOfWeek', -1))] == day] if day in DAYS else sys.exit(f'--day is one of {DAYS}')
    by = defaultdict(list)
    for r in rows:
        by[int(r['hourOfDay'])].append(r)
    table = sorted(((statistics.median(x['impressions'] for x in v), statistics.median(x.get('likes', 0) for x in v), h, len(v))
                    for h, v in by.items()), reverse=True)
    print(f'{len(rows)} tweets' + (f' on {day}' if day else '') + ' · IST hour · median views · median likes · tweets')
    for views, likes, h, n in table:
        print(f'{h:02d}:00  {views:8,.0f}  {likes:6,.0f}  {n:4d}' + ('   (few tweets: weak signal)' if n < 10 else ''))


if __name__ == '__main__':
    main()
