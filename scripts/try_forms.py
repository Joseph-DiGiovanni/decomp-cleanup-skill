#!/usr/bin/env python3
"""Compile combinations of rewrites of one source file and rank them by distance from its present code.

    try_forms.py FILE FORMS --compile 'COMMAND {src} {obj}' [--compile ...] [--base OBJ ...] [options]

FORMS lists places in FILE, each with its present text and any number of alternatives, as whole lines or as a
part of one line:

    <<< loop
        for (i = n; --i >= 0; ) {
    ===
        for (int i = 0; i < n; i++) {
    ===
        while (n--) {
    >>>

Blocks with the same label are one choice: a helper's definition and its calls change together, alternative by
alternative. '<<< label all' replaces every occurrence of its text; otherwise the text must be there exactly once.

Every combination is compiled (--changes K: at most K choices away from the present text; --limit N: a random
sample of N). COMMAND runs in the current folder once per version of the program, {src} being a copy of FILE
under its own name in a temporary folder and {obj} the object to write. Make sure that it uses FILE's own compiler
and flags for a copy elsewhere: give --base, the project's object of FILE for each command in turn, and the tool
stops if the unchanged file does not reproduce it. Without --base it compares with FILE as the command compiles it.

The distance is the number of differing instructions (--unit bytes each, 4 by default) over all functions,
relocated fields left out; a branch across a change counts too. EXACT means no difference in any version. Exact
results with the most changes come first. Each change is named label:alternative. --out DIR keeps the sources of the
results shown; --diff OBJDUMP prints the difference of the nearest result that is not exact.
"""
import argparse
import difflib
import itertools
import os
import random
import re
import shlex
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from _source import end_with_pipe
from obj_compare import CannotCompare, compare, parts, print_difference, read

BLOCK = re.compile(r'^<<<[ \t]*(\S*)[ \t]*(all)?[ \t]*\n(.*?)^>>>[ \t]*$', re.S | re.M)


def read_forms(path, text):
    """[(label, number of alternatives, [(start, end, texts)])]: texts[0] is the present text of each place."""
    choices = {}
    for number, m in enumerate(BLOCK.finditer(Path(path).read_text()), 1):
        label = m.group(1) or str(number)
        texts = re.split(r'^===[ \t]*\n', m.group(3), flags=re.M)
        if texts[0] not in text and texts[0][:-1] in text:      # a part of a line
            texts = [x[:-1] for x in texts]
        found = [x.start() for x in re.finditer(re.escape(texts[0]), text)] if texts[0] else []
        if not found or len(found) > 1 and not m.group(2):
            raise SystemExit(f'{label}: its text is in the file {len(found)} times' + ('' if found else ': nothing would change'))
        choices.setdefault(label, []).append((len(texts) - 1, [(at, at + len(texts[0]), texts) for at in found]))
    out = []
    for label, blocks in choices.items():
        count, places = blocks[0][0], [p for _, found in blocks for p in found]
        if not count or any(n != count for n, _ in blocks):
            raise SystemExit(f'{label}: needs alternatives, and as many in each of its blocks')
        for n in range(1, count + 1):
            if all(texts[n] == texts[0] for _, _, texts in places):
                raise SystemExit(f'{label}: alternative {n} changes nothing')
        out.append((label, count, places))
    spans = sorted((start, end) for _, _, places in out for start, end, _ in places)
    if not spans or any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        raise SystemExit('no place given' if not spans else 'two places overlap: '
                         + ' and '.join(repr(text[s:e][:50]) for a, b in zip(spans, spans[1:]) if a[1] > b[0] for s, e in (a, b)))
    return out


def build(text, choices, combo):
    """The text with alternative n of each choice (0: as it stands)."""
    out, at = [], 0
    for start, end, new in sorted((start, end, texts[n]) for (_, _, places), n in zip(choices, combo) for start, end, texts in places):
        out += [text[at:start], new]
        at = end
    return ''.join(out) + text[at:]


def distances(base, new, unit):
    """{function or object: differing instructions}"""
    a, b = (parts(sections, relocations, spans) for sections, _, _, relocations, spans in (read(base), read(new)))
    out = {}
    for name in a.keys() | b.keys():
        if a.get(name) == b.get(name):
            continue
        x, y = ([p[1][i:i + unit] for i in range(0, len(p[1]), unit)] if p else [] for p in (a.get(name), b.get(name)))
        blocks = difflib.SequenceMatcher(None, x, y, autojunk=False).get_opcodes()
        out[name] = max(1, sum(max(j - i, l - k) for tag, i, j, k, l in blocks if tag != 'equal'))
    return out


def compile_one(command, source, obj):
    run = subprocess.run(command.format(src=shlex.quote(str(source)), obj=shlex.quote(str(obj))), shell=True,
                         capture_output=True, text=True, errors='replace')
    return None if run.returncode == 0 and obj.exists() else (run.stderr + run.stdout).strip() or 'no object written'


def trial(job):
    """(distance or None, what differs) of one source text."""
    text, name, commands, bases, unit = job
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder, name)
        source.write_text(text)
        for i, (command, base) in enumerate(zip(commands, bases)):
            obj = Path(folder, f'{i}.o')
            error = compile_one(command, source, obj)
            if error:
                lines = error.splitlines()
                return None, next((x for x in lines if 'error' in x.lower()), lines[0])[-150:]
            if compare(base, obj)[0]:
                where = distances(base, obj, unit)
                listed = ', '.join(f'{n if len(n) < 44 else n[:40] + ".."} {d}' for n, d in sorted(where.items(), key=lambda w: -w[1])[:4])
                return sum(where.values()) or 1, (f'version {i + 1}: ' if i else '') + (listed or 'data or symbols')
    return 0, ''


def show_difference(objdump, text, name, commands, bases):
    """Prints the changed functions of the first version that differs."""
    with tempfile.TemporaryDirectory() as folder:
        source, obj = Path(folder, name), Path(folder, 'new.o')
        source.write_text(text)
        for command, base in zip(commands, bases):
            compile_one(command, source, obj)
            if compare(base, obj)[0]:
                print_difference(objdump, base, obj)
                return


def main():
    end_with_pipe()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file')
    ap.add_argument('forms')
    ap.add_argument('--compile', action='append', required=True, metavar='COMMAND')
    ap.add_argument('--base', action='append', default=[], metavar='OBJ')
    ap.add_argument('--changes', type=int, metavar='K')
    ap.add_argument('--limit', type=int, default=2000, metavar='N')
    ap.add_argument('--show', type=int, default=12, metavar='N')
    ap.add_argument('--unit', type=int, default=4, metavar='BYTES')
    ap.add_argument('--jobs', type=int, default=os.cpu_count() or 1)
    ap.add_argument('--out', metavar='DIR')
    ap.add_argument('--diff', metavar='OBJDUMP')
    a = ap.parse_args()
    if a.base and len(a.base) != len(a.compile):
        ap.error('give one --base for each --compile')

    source = Path(a.file)
    text = source.read_text()
    choices = read_forms(a.forms, text)
    combos = [c for c in itertools.product(*(range(count + 1) for _, count, _ in choices)) if any(c)]
    if a.changes:
        combos = [c for c in combos if sum(map(bool, c)) <= a.changes]
    total = len(combos)
    if total > a.limit:
        combos = random.Random(1).sample(combos, a.limit)

    with tempfile.TemporaryDirectory() as folder:
        bases = []
        copy = Path(folder, source.name)
        copy.write_text(text)
        for i, command in enumerate(a.compile):
            obj = Path(folder, f'base{i}.o')
            error = compile_one(command, copy, obj)
            if error:
                raise SystemExit(f'the file as it stands does not compile:\n{error}')
            if a.base and compare(a.base[i], obj)[0]:
                raise SystemExit(f'the unchanged file does not give {a.base[i]} with\n    {command}\n'
                                 'The command uses another compiler or other flags, or the object is not of this text.')
            bases.append(str(obj))
        jobs = [(build(text, choices, c), source.name, a.compile, bases, a.unit) for c in combos]
        with ProcessPoolExecutor(a.jobs) as pool:
            results = list(pool.map(trial, jobs, chunksize=1))
        near = min((i for i in range(len(jobs)) if results[i][0]), key=lambda i: (results[i][0], sum(map(bool, combos[i]))), default=None)
        if a.diff and near is not None:
            show_difference(a.diff, jobs[near][0], source.name, a.compile, bases)

    def rank_of(i):     # exact: the most places changed first; else the nearest, then the fewest changes
        distance, changes = results[i][0], sum(map(bool, combos[i]))
        return distance is None, distance or 0, changes if distance else -changes
    order = sorted(range(len(combos)), key=rank_of)
    exact, failed = (sum(r[0] == x for r in results) for x in (0, None))
    print(f'{len(combos)} of {total} combinations: {exact} exact, {failed} do not compile')
    for rank, i in enumerate(order[:a.show], 1):
        distance, what = results[i]
        chosen = ' '.join(f'{p[0]}:{n}' for p, n in zip(choices, combos[i]) if n)
        print(f'{"ERROR" if distance is None else distance or "EXACT":>6}  {chosen}' + (f'   ({what})' if what else ''))
        if a.out:
            Path(a.out, str(rank)).mkdir(parents=True, exist_ok=True)
            Path(a.out, str(rank), source.name).write_text(jobs[i][0])
    print('best distance with each alternative (0: as it stands):')
    for p, (label, count, _) in enumerate(choices):
        best = [min((results[i][0] for i, c in enumerate(combos) if c[p] == n and results[i][0] is not None), default='-')
                for n in range(count + 1)]
        print(f'  {label}: ' + ', '.join(f'{n}: {b}' for n, b in enumerate(best)))
    return 0 if exact else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (CannotCompare, OSError) as error:
        sys.exit(f'try_forms: {error}')
