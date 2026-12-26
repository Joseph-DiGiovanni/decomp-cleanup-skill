#!/usr/bin/env python3
"""Find identifiers that the code lost since a revision but comments and other files still use.

    stale_names.py REV --source PATHSPEC... [--in PATHSPEC...]

Compares the identifiers of the source's code (comments left out) at REV and in the working tree, and
prints each line that still has one that is gone: in the source's comments, and in the other files
(--in; default: every tracked file outside the source). Only names with an underscore or an inner
capital count. Search the plain words of an old name ("rider", "period") by hand. A hit is a hint: a
log of old experiments may name old things on purpose. Exit status 1 when there are hits.
"""
import argparse
import re

from _source import end_with_pipe, git, read_tree, split_comments

WORD = re.compile(r'\b[A-Za-z_]\w{3,}\b')
CODE_LIKE = re.compile(r'[a-z0-9][A-Z]|\w_\w')


def main():
    end_with_pipe()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('rev')
    ap.add_argument('--source', nargs='+', required=True)
    ap.add_argument('--in', nargs='+', dest='where', default=[])
    a = ap.parse_args()

    then = set()
    for text in read_tree(a.rev, a.source).values():
        then.update(WORD.findall(split_comments(text)[0]))
    now, lines = set(), []
    for path, text in read_tree(None, a.source).items():
        code, comments = split_comments(text)
        now.update(WORD.findall(code))
        lines += [(path, n, line) for n, line in enumerate(comments.split('\n'), 1) if line.strip()]
    where = a.where or [':/', *(f':(exclude){p}' for p in a.source)]
    for hit in git('grep', '-nIz', '-e', '', '--', *where, ok=(0, 1)).decode(errors='replace').split('\n'):
        if hit.count('\0') >= 2:
            path, n, line = hit.split('\0', 2)
            lines.append((path, n, line))

    gone, hits = {w for w in then - now if CODE_LIKE.search(w)}, 0
    for path, n, line in lines:
        for w in sorted(set(WORD.findall(line)) & gone):
            hits += 1
            print(f'{path}:{n}: {w}: {line.strip()[:120]}')
    print(f'{len(gone)} names gone since {a.rev}, {hits} uses left')
    raise SystemExit(1 if hits else 0)


if __name__ == '__main__':
    main()
