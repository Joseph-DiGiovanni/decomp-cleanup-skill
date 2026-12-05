#!/usr/bin/env python3
"""Split a source tree into balanced agent packages.

    make_packages.py [--target LINES] [--extra-root DIR] PATHSPEC... > packages.json

Every git-tracked .c/.cpp file under the pathspecs is counted (plus, with --extra-root, the lines
of files under EXTRA_ROOT/<file path without extension>/, e.g. another version's own definitions
of that file's functions). A file larger than 1.4 x TARGET is split by function range into parts
of about TARGET lines; part 1 owns the file's top. Smaller files are bin-packed. Files with no
detected function are kept (data-only and C files still need the pass).
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

FUNC_OPEN = re.compile(r'([A-Za-z_][\w:~]*)\s*\(')


def functions(lines):
    """(line index, name) of each function definition: an identifier line ending in ')' then '{'."""
    out = []
    for i, line in enumerate(lines):
        if line == '{' and i > 0:
            prev = lines[i - 1].rstrip()
            if prev[:1].isalpha() and prev.endswith(')'):
                m = FUNC_OPEN.search(prev)
                out.append((i, m.group(1) if m else '?'))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('paths', nargs='+')
    ap.add_argument('--target', type=int, default=3000)
    ap.add_argument('--extra-root')
    a = ap.parse_args()

    files = [f for f in subprocess.run(['git', 'ls-files', *a.paths], capture_output=True,
                                       text=True, check=True).stdout.split()
             if f.endswith(('.c', '.cpp'))]
    rows = []
    for f in files:
        lines = Path(f).read_text(errors='replace').split('\n')
        extra = 0
        if a.extra_root:
            d = Path(a.extra_root, Path(f).with_suffix('').as_posix().split('/', 1)[-1])
            if d.is_dir():
                extra = sum(len(p.read_text(errors='replace').split('\n')) for p in d.rglob('*.c*'))
        rows.append((f, len(lines) + extra, lines))

    packages, small = [], []
    for f, size, lines in sorted(rows, key=lambda r: -r[1]):
        if size > 1.4 * a.target:
            fs = functions(lines)
            k = max(2, round(size / a.target))
            per = len(lines) / k
            parts = []
            for c in range(k):
                ch = [x for x in fs if c * per <= x[0] < (c + 1) * per]
                if ch:
                    parts.append((ch[0][1], ch[-1][1], len(ch)))
            for idx, (first, last, n) in enumerate(parts):
                packages.append({'files': [f], 'part': idx + 1, 'parts': len(parts),
                                 'range': f'functions {first} through {last} ({n} functions)',
                                 'owns_top': idx == 0})
        else:
            small.append((f, size))

    bins = []
    for f, s in sorted(small, key=lambda x: -x[1]):
        for b in bins:
            if b['size'] + s <= a.target:
                b['files'].append(f)
                b['size'] += s
                break
        else:
            bins.append({'files': [f], 'size': s})
    packages += [{'files': b['files'], 'lines': b['size']} for b in bins]
    print(json.dumps(packages, indent=1))


if __name__ == '__main__':
    main()
