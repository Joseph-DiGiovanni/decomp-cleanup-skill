#!/usr/bin/env python3
"""List the functions with long bodies in C/C++ sources tracked by git.

    long_functions.py [--min LINES] [--since REV] PATHSPEC...

Counts the lines from a definition's opening brace to its closing brace, which must be in column 0.
With --since, also gives each length at REV and lists the ones that were long there and are not now.
Code for several versions of a program counts together.
"""
import argparse

from _source import end_with_pipe, functions, read_tree


def lengths(rev, paths):
    """{(file, function): lines of its longest body}"""
    out = {}
    for path, text in read_tree(rev, paths).items():
        for name, first, last in functions(text):
            out[path, name] = max(out.get((path, name), 0), last - first + 1)
    return out


def main():
    end_with_pipe()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('paths', nargs='+')
    ap.add_argument('--min', type=int, default=110)
    ap.add_argument('--since', metavar='REV')
    a = ap.parse_args()

    now = lengths(None, a.paths)
    before = lengths(a.since, a.paths) if a.since else {}
    keys = {k for k, n in now.items() if n >= a.min} | {k for k, n in before.items() if n >= a.min}
    for f, name in sorted(keys, key=lambda k: -max(now.get(k, 0), before.get(k, 0))):
        n = now.get((f, name))
        old = f'{before.get((f, name), "-"):>6} -> ' if a.since else ''
        print(f'{old}{"-" if n is None else n:>6}  {f}  {name}')
    print(f'{sum(n >= a.min for n in now.values())} functions of {a.min} lines or more')


if __name__ == '__main__':
    main()
