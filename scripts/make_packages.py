#!/usr/bin/env python3
"""Split a source tree into balanced agent packages, printed as JSON.

    make_packages.py [--target LINES] PATHSPEC...

A source file larger than 1.4 x TARGET is split by function range into parts of about TARGET lines;
part 1 owns the file's top (includes, declarations, types, data). Smaller files are bin-packed. Files
with no detected function are kept whole: data-only files need the pass too.
"""
import argparse
import json

from _source import end_with_pipe, functions, read_tree


def main():
    end_with_pipe()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('paths', nargs='+')
    ap.add_argument('--target', type=int, default=3000)
    a = ap.parse_args()

    packages, bins = [], []
    tree = read_tree(None, a.paths, ('.c', '.cc', '.cpp', '.cxx'))
    for path, text in sorted(tree.items(), key=lambda f: -f[1].count('\n')):
        size, spans = text.count('\n') + 1, functions(text)
        if size > 1.4 * a.target and len(spans) > 1:
            per = size / max(2, round(size / a.target))
            parts = {}
            for name, first, _ in spans:
                parts.setdefault(int(first / per), []).append(name)
            for i, names in enumerate(parts.values(), 1):
                packages.append({'files': [path], 'part': i, 'parts': len(parts), 'owns_top': i == 1,
                                 'range': f'{names[0]} through {names[-1]} ({len(names)} functions)'})
            continue
        for b in bins:
            if b['lines'] + size <= a.target:
                b['files'].append(path)
                b['lines'] += size
                break
        else:
            bins.append({'files': [path], 'lines': size})
    print(json.dumps(packages + bins, indent=1))


if __name__ == '__main__':
    main()
