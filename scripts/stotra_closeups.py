#!/usr/bin/env python3
"""Edge close-up sheet for a stotra carousel: look at the art edges before the owner does.

Usage: stotra_closeups.py posts/<work>/work.json
Reads the rendered frames posts/<work>/frames/<slug>-NN.png and writes
posts/<work>/closeups/fNN.jpg (one per frame) and closeups/all-1.jpg, all-2.jpg (8 frames each).
With "sets": ["dark", "light"] it does both sets: frames/<slug>-dark-NN.png -> closeups/dark/.
Each frame sheet stacks, at full size, the art box's:
  1. top band   2. bottom band   3. outer side band (turned flat; the top of the art is on the left)
The inner side is skipped: it fades into the text. Faces: look at the full frame too.
Send the sheets with the frames at gate G2. Done when every sheet is checked for a cut
nose, hand or crown, grey borders, stray marks, fake letters and artist seals. Needs ffmpeg.
"""
import json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stotra_build import frame_for  # same per-set art box as the deck

W, H, BAND = 1080, 1350, 160


def px(v, default):
    m = re.match(r'(\d+)px', v or '')
    return int(m.group(1)) if m else default


def box(f):
    a = f['art']
    if f.get('bleed'):
        x0 = px(a.get('ax'), 0)
        return x0, W - x0, 'right'
    w = px(a.get('aw'), 480)
    return (W - w, w, 'right') if f.get('flip') else (0, w, 'left')


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    wp = os.path.abspath(sys.argv[1])
    work = json.load(open(wp, encoding='utf-8'))
    d = os.path.dirname(wp)
    for s in work.get('sets') or ['mixed']:
        sheet_set(work, d, s)


def sheet_set(work, d, s):
    tag = '' if s == 'mixed' else f'-{s}'
    out = os.path.join(d, 'closeups', '' if s == 'mixed' else s)
    os.makedirs(out, exist_ok=True)
    sheets = []
    for i, f in enumerate(work['frames'], 1):
        f = frame_for(f, s)
        src = os.path.join(d, 'frames', f'{work["slug"]}{tag}-{i:02d}.png')
        if not os.path.exists(src):
            sys.exit(f'missing frame {src}: render it first (stotra_render.sh)')
        x0, w, side = box(f)
        sx = x0 if side == 'left' else x0 + w - BAND
        fc = (f'[0]split=3[a][b][c];'
              f'[a]crop={w}:{BAND}:{x0}:0,pad={H}:{BAND}:0:0:white[t];'
              f'[b]crop={w}:{BAND}:{x0}:{H - BAND},pad={H}:{BAND}:0:0:white[m];'
              f'[c]crop={BAND}:{H}:{sx}:0,transpose=2[s];'
              f'[t]pad={H}:{BAND + 8}:0:0:red[t2];[m]pad={H}:{BAND + 8}:0:0:red[m2];'
              f'[t2][m2][s]vstack=3')
        o = os.path.join(out, f'f{i:02d}.jpg')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-filter_complex', fc, '-q:v', '3', o], check=True)
        sheets.append(o)
    for k in range(0, len(sheets), 8):
        part = sheets[k:k + 8]
        args = ['ffmpeg', '-v', 'error', '-y']
        for s in part:
            args += ['-i', s]
        fc = ''.join(f'[{j}]pad={H}:{3 * BAND + 16 + 24}:0:0:black[p{j}];' for j in range(len(part)))
        fc += ''.join(f'[p{j}]' for j in range(len(part))) + f'vstack={len(part)}' if len(part) > 1 else f'[p0]null'
        o = os.path.join(out, f'all-{k // 8 + 1}.jpg')
        subprocess.run(args + ['-filter_complex', fc, '-q:v', '4', o], check=True)
        print('wrote', o)
    print(f'closeups: {len(sheets)} frame sheets in {out}')


if __name__ == '__main__':
    main()
