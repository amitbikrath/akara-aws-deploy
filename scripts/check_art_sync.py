#!/usr/bin/env python3
"""Fail when a site page's art differs from the art its carousel deck uses.

Usage: check_art_sync.py DECK_ART_DIR PAGE_ART_DIR
Pairs deck `<id>.jpg` / `<id>-clean.jpg` with page `<id>.webp` (a `-clean` deck file wins),
shrinks both to 64x64 grey with ffmpeg, and compares. A fix made to one copy only
(fake letters painted out, a border cropped) shows as a difference. Needs ffmpeg.
"""
import glob, os, re, subprocess, sys

SIZE = 64
PIXEL = 40   # a grey step this big at 64x64 is a real change, not re-encoding
LIMIT = 4    # more changed pixels than this = out of sync (a painted-out word is ~10+)


def thumb(path):
    raw = subprocess.run(
        ['ffmpeg', '-v', 'error', '-i', path, '-vf', f'scale={SIZE}:{SIZE}:flags=area,format=gray',
         '-frames:v', '1', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    return raw[:SIZE * SIZE]


def ratio(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                          'stream=width,height', '-of', 'csv=p=0', path],
                         capture_output=True, text=True, check=True).stdout.strip().split(',')
    return int(out[0]) / int(out[1])


def main(deck_dir, page_dir):
    deck = {}
    for p in sorted(glob.glob(os.path.join(deck_dir, '*.jpg'))):
        m = re.match(r'([0-9a-f]{6})(-clean)?\.jpg$', os.path.basename(p))
        if m and (m.group(2) or m.group(1) not in deck):
            deck[m.group(1)] = p
    bad = 0
    for pid, dp in sorted(deck.items()):
        pp = os.path.join(page_dir, pid + '.webp')
        if not os.path.exists(pp):
            continue
        a, b = thumb(dp), thumb(pp)
        diff = sum(1 for x, y in zip(a, b) if abs(x - y) > PIXEL)
        shape = abs(ratio(dp) - ratio(pp)) > 0.02
        if diff > LIMIT or shape:
            bad += 1
            why = 'shape differs' if shape else f'{diff} of {SIZE * SIZE} pixels differ'
            print(f'OUT OF SYNC  {pid}: {why}  deck={os.path.basename(dp)} page={os.path.basename(pp)}')
    print(f'{bad} of {len(deck)} art file(s) out of sync')
    return 1 if bad else 0


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(*sys.argv[1:]))
