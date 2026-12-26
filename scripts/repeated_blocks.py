#!/usr/bin/env python3
"""Find passages of function bodies written out more than once in C/C++ sources tracked by git.

    repeated_blocks.py [--min LINES] [--top N] [--within] PATHSPEC...

Two passages are the same when their code is, comments and layout aside, after a consistent renaming of
locals and constants; functions, members and types must agree. Prints the passages with the most lines to
save, each with its places and its first lines. --within lists only those repeated inside one file. A hit is a
candidate for a helper, a macro or a table, not an order: twins may differ on purpose.
"""
import argparse
import re

from _source import end_with_pipe, functions, read_tree, split_comments

TOKEN = re.compile(r'(->|\.)?\s*([A-Za-z_]\w*)(\s*\()?|\d[\w.]*|"(?:\\.|[^"\\\n])*"')
KEYWORDS = {'if', 'else', 'for', 'while', 'do', 'switch', 'case', 'default', 'return', 'break', 'continue', 'goto', 'const',
            'static', 'struct', 'sizeof', 'NULL', 'int', 'unsigned', 'float', 'char', 'void', 'inline', 'extern', 'template'}


def shape(lines):
    """The lines with each local and constant replaced by the order of its first use."""
    seen = {}

    def name(m):
        word = m.group(2)
        if word and (m.group(1) or m.group(3) or word in KEYWORDS):
            return m.group()
        text = word or m.group()
        return (m.group(1) or '') + f'${seen.setdefault(text, len(seen))}'
    return tuple(TOKEN.sub(name, line) for line in lines)


def main():
    end_with_pipe()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('paths', nargs='+')
    ap.add_argument('--min', type=int, default=5, metavar='LINES')
    ap.add_argument('--top', type=int, default=25, metavar='N')
    ap.add_argument('--within', action='store_true')
    a = ap.parse_args()

    files = {}
    for path, text in read_tree(None, a.paths).items():
        lines = split_comments(text)[0].split('\n')
        rows = ((n, ' '.join(lines[n].split())) for _, first, last in functions(text) for n in range(first, last))
        files[path] = [(n + 1, line) for n, line in rows if line.strip('{} ') and not line.startswith('#')]

    windows = {}
    for path, rows in files.items():
        for i in range(len(rows) - a.min + 1):
            lines = [line for _, line in rows[i:i + a.min]]
            if sum(';' in line for line in lines) >= a.min / 2 and sum('(' in line or '=' in line for line in lines) >= a.min / 2:
                windows.setdefault(shape(lines), []).append((path, i))

    found, covered = [], set()
    for places in sorted((p for p in windows.values() if len(p) > 1), key=lambda p: (p[0][0], p[0][1])):
        if a.within:
            places = [p for p in places if sum(q[0] == p[0] for q in places) > 1]
        apart, last = [], {}
        for path, i in places:      # copies of one file must not overlap
            if (path, i) not in covered and i >= last.get(path, -1):
                apart.append((path, i))
                last[path] = i + a.min
        if len(apart) < 2:
            continue
        size = a.min
        while True:                 # grow while every copy still agrees
            grown = [[line for _, line in files[p][i:i + size + 1]] for p, i in apart]
            if any(len(g) <= size for g in grown) or len({shape(g) for g in grown}) > 1:
                break
            if any(p == q and i < j < i + size + 1 for p, i in apart for q, j in apart):
                break
            size += 1
        covered.update((p, i + k) for p, i in apart for k in range(size - a.min + 1))
        found.append((size * (len(apart) - 1), size, apart))

    found.sort(key=lambda f: -f[0])
    for _, size, places in found[:a.top]:
        shown = ', '.join(f'{p}:{files[p][i][0]}' for p, i in places[:6]) + (f' and {len(places) - 6} more' if len(places) > 6 else '')
        print(f'{size} lines x {len(places)}: {shown}')
        path, i = places[0]
        for _, line in files[path][i:i + 3]:
            print(f'        {line[:110]}')
    print(f'{len(found)} passages of {a.min} lines or more, {sum(f[0] for f in found)} lines to save at most')


if __name__ == '__main__':
    main()
