#!/usr/bin/env python3
"""Fail when a lesson in content/stotra/LESSONS.md has no working check or no real commit.

A lesson that is only a note does not count. Each row must name a file that exists
(and, after '#', a phrase that is still in it) and a commit that exists in that repo.
Usage: lessons_check.py [LESSONS.md]
"""
import os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
AKARA = os.path.dirname(HERE)
HOME = os.path.expanduser('~')
REPOS = {
    'akara': AKARA,
    'print': '/Volumes/AKARA SSD/T Shirt Printing',
    'reelify': os.path.join(HOME, 'watermark app akara'),
    'remotion': os.path.join(HOME, 'remotion-video'),
    'home': HOME,
    'project': os.path.dirname(AKARA),
}
NO_GIT = {'home', 'project'}


def rows(path):
    for line in open(path, encoding='utf-8'):
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) == 5 and cells[0].isdigit():
            yield cells


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AKARA, 'content', 'stotra', 'LESSONS.md')
    bad = n = 0
    for num, lesson, incident, check, commit in rows(path):
        n += 1
        err = []
        if not lesson or not incident:
            err.append('no lesson or no incident')
        m = re.fullmatch(r'(\w+):([^#]+)(?:#(.+))?', check)
        if not m or m.group(1) not in REPOS:
            err.append(f'check "{check}" is not repo:path[#phrase]')
        else:
            repo, rel, phrase = m.groups()
            f = os.path.join(REPOS[repo], rel.strip())
            if not os.path.isfile(f):
                err.append(f'check file missing: {f}')
            elif phrase and phrase.strip() not in open(f, encoding='utf-8', errors='replace').read():
                err.append(f'phrase "{phrase.strip()}" no longer in {f}')
            if commit in ('—', '-', ''):
                if repo not in NO_GIT:
                    err.append('no commit (only home/project checks may skip it)')
            else:
                c = re.fullmatch(r'(\w+)@([0-9a-f]{7,40})', commit)
                if not c or c.group(1) not in REPOS or c.group(1) in NO_GIT:
                    err.append(f'commit "{commit}" is not repo@hash')
                elif subprocess.run(['git', '-C', REPOS[c.group(1)], 'cat-file', '-e', c.group(2) + '^{commit}'],
                                    capture_output=True).returncode:
                    err.append(f'commit {commit} not found')
        if err:
            bad += 1
            print(f'LESSON {num} FAIL: ' + '; '.join(err))
    if n == 0:
        sys.exit(f'lessons_check: no rows in {path}')
    if bad:
        sys.exit(f'lessons_check: {bad} of {n} lessons have no working check')
    print(f'lessons ok: {n} lessons, each with a check and a commit')


if __name__ == '__main__':
    main()
