#!/usr/bin/env python3
"""Find identifiers that the source lost since a revision but other files still use.

    stale_names.py REV --source PATHSPEC... [--in PATHSPEC...]

Compares the identifiers of the tracked source at REV and in the working tree, comments included, and
prints each line of the other files (default: every tracked file outside the source) that still has
one that is gone. Only names with an underscore or an inner capital count, so plain words do not.
A hit is a hint: a log of old experiments may name old things on purpose.
"""
import argparse
import re
import subprocess

WORD = re.compile(r'\b[A-Za-z_]\w{3,}\b')
CODE_LIKE = re.compile(r'[a-z0-9][A-Z]|\w_\w')


def git(*args, ok=(0,)):
    p = subprocess.run(['git', *args], capture_output=True, text=True, errors='replace')
    if p.returncode not in ok:
        raise SystemExit(f'git {" ".join(args[:3])}: {p.stderr.strip()}')
    return p.stdout


def words(rev, paths):
    text = git('grep', '-hI', '-e', '', *([rev] if rev else []), '--', *paths, ok=(0, 1))
    if not text:
        raise SystemExit(f'no source at {rev or "the working tree"} under {" ".join(paths)}')
    return set(WORD.findall(text))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('rev')
    ap.add_argument('--source', nargs='+', required=True)
    ap.add_argument('--in', nargs='+', dest='where', default=[])
    a = ap.parse_args()

    gone = {w for w in words(a.rev, a.source) - words(None, a.source) if CODE_LIKE.search(w)}
    where = a.where or ['.', *(f':(exclude){p}' for p in a.source)]
    hits = 0
    for line in git('grep', '-nI', '-e', '', '--', *where, ok=(0, 1)).splitlines():
        path, number, text = line.split(':', 2)
        for w in sorted(set(WORD.findall(text)) & gone):
            hits += 1
            print(f'{path}:{number}: {w}: {text.strip()[:120]}')
    print(f'{len(gone)} names gone since {a.rev}, {hits} uses left')
    raise SystemExit(1 if hits else 0)


if __name__ == '__main__':
    main()
