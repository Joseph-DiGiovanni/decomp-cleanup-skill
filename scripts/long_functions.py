#!/usr/bin/env python3
"""List the functions with long bodies in C/C++ sources tracked by git.

    long_functions.py [--min LINES] [--since REV] PATHSPEC...

Counts the lines from a definition's opening brace to its closing brace, both in column 0 (or the
brace at the end of the header line). With --since, also gives each function's length at REV, and
lists the ones that were long there and are not now. Conditional code of several versions of a
program counts together.
"""
import argparse
import re
import subprocess

NAME = re.compile(r'([A-Za-z_~][\w:~]*)\s*\(')
SUFFIXES = ('.c', '.cc', '.cpp', '.cxx', '.h', '.hpp')
TYPE = re.compile(r'\s*(struct|class|union|enum|typedef)\b[^(]*$')
SCOPE = re.compile(r'\s*(namespace\b[^(]*|extern\s*"C(\+\+)?"\s*)$')
ATTRIBUTE = re.compile(r'__attribute__\s*\(\(.*?\)\)')


def functions(text):
    """{name: longest body} of each function definition in the text."""
    out, start, name, header = {}, None, None, []
    for i, line in enumerate(text.split('\n')):
        if start is not None:
            if line.startswith('}'):
                if name:
                    out[name] = max(out.get(name, 0), i - start + 1)
                start, header = None, []
            continue
        if not line.strip() or line.startswith(('#', '//', '/*', ' *')) or line.rstrip().endswith((';', '}')):
            header = []
            continue
        header.append(line)
        if line.rstrip().endswith('{'):
            head = ATTRIBUTE.sub('', ' '.join(header).rstrip()[:-1])
            header = []
            if SCOPE.match(head):
                continue
            m = None if TYPE.match(head) or '=' in head.split('(')[0] else NAME.search(head)
            start, name = i, m.group(1) if m else None
    return out


def git(*args):
    return subprocess.run(['git', *args], capture_output=True, text=True, errors='replace', check=True).stdout


def lengths(rev, paths):
    """{(file, function): lines} at a revision, or in the working tree when rev is None."""
    names = git('ls-files', '--', *paths) if rev is None else git('ls-tree', '-r', '--name-only', rev, '--', *paths)
    out = {}
    for f in names.splitlines():
        if not f.endswith(SUFFIXES):
            continue
        if rev is None:
            try:
                with open(f, errors='replace') as stream:
                    text = stream.read()
            except FileNotFoundError:
                continue
        else:
            text = git('show', f'{rev}:{f}')
        for name, n in functions(text).items():
            out[f, name] = n
    return out


def main():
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
