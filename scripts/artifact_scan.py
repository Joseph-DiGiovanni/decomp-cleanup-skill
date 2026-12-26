#!/usr/bin/env python3
"""Count the traces of decompilation in C/C++ sources tracked by git.

    artifact_scan.py [--since REV] [--samples N] [--only TEXT] [--skip TEXT] [--by-file N] PATHSPEC...

Counts are heuristics: read a sample of the hits before acting on them. --since adds the counts at a
revision. --samples prints the first N hits of each kind. --only and --skip (repeatable) choose the kinds
by a part of their label. --by-file lists the N files with the most hits and what they are. --pattern 'LABEL=REGEX' adds a kind or replaces one, for a project's own spellings.
--code-range START:END (two addresses) also counts integer literals that fall in the program's code: function
addresses stored as numbers, which break when the program is linked elsewhere. Exclude generated
files with a pathspec such as ':!include/generated'.
"""
import argparse
import re

from _source import end_with_pipe, read_tree, split_comments

SCALAR = (r'(?:f32|f64|float|double|[su](?:8|16|32|64)|u?int(?:8|16|32|64)_t|int|unsigned(?: int| char| short| long)?'
          r'|short|long|char|bool|BOOL|BYTE|WORD|DWORD)')
WORD = r'(?:s32|u32|int|unsigned(?: int)?|long|u?int32_t|u?intptr_t|DWORD)'
BYTE = r'(?:u8|s8|char|unsigned char|uint8_t|BYTE)'
PLACE = r'[A-Za-z_][\w.\[\]]*(?:->[\w.\[\]]+)*'

# label: (part of the text, files: any, h(eaders) or c (sources), pattern)
KINDS = {
    # shapes of compiled code
    'goto': ('code', 'any', r'\bgoto\s+\w+\s*;'),
    'loop as if around do-while': ('code', 'any', r'\bif\s*\([^;{}]*\)\s*\{\s*do\s*\{'),
    'negated comparison !(a < b)': ('code', 'any', r'!\(\s*[^()&|!=]+[<>]=?[^()&|]+\)'),
    'constant first in a comparison': (
        'code', 'any', r'(?:[(&|]|\breturn)\s*(?:-?\d[\w.]*|[A-Z][A-Z0-9_]{2,})\s*(?:[=!<>]=|[<>])\s*[a-z_*(]'),
    'range test by unsigned subtraction': ('code', 'any', r'\(\s*u\w*(?: int)?\s*\)\s*\([^()]*-[^()]*\)\s*<'),
    'x = x op y': ('code', 'any', rf'(?m)(?:^|[;{{(])\s*({PLACE})\s*=\s*\1\s*(?:[-+*/|&^]|<<|>>)\s'),
    'doubling written x + x': ('code', 'any', r'(?<![\w.>*/])([A-Za-z_]\w*)\s*\+\s*\1\b(?!\s*(?:[*/\[(.]|->))'),
    '? 1 : 0': ('code', 'any', r'\?\s*(?:1\s*:\s*0|0\s*:\s*1)\b'),
    'assignment inside a condition': ('code', 'any', r'\bif\s*\((?:.*[^=!<>])?\(\s*[\w>.\-\[\]]+\s*=[^=]'),
    'loop counter declared elsewhere': ('code', 'any', r'\bfor\s*\(\s*\w+\s*='),
    'loop counting down': ('code', 'any', r'\bfor\s*\([^;]*;\s*(?:--\w+\s*>=|\w+--\s*>|\w+\s*>=?\s*0\s*;\s*(?:--\w+|\w+--))'),
    'sign extension by a pair of shifts': ('code', 'any', r'<<\s*(\d+)\s*\)\s*>>\s*(?:16|24|48|56)\b'),
    'scalar declared without a value': ('code', 'c', rf'(?m)^[ \t]+{SCALAR}\s+\w+(?:\s*,\s*\w+)*;'),
    'constant-holding local (one, zero, half ..)': (
        'code', 'any', rf'\b{SCALAR}\s+(?:one|zero|two|none|never|minusOne|negOne|half|on|off|unset)\s*='),
    'one-letter local (not i, j, k, n, t, x, y, z)': (
        'code', 'any', r'(?m)^[ \t]+(?!return\b|goto\b|else\b|case\b|delete\b)[A-Za-z_]\w*[ \t*&]+(?![ijkntxyz]\b)[a-z]\s*(?:=[^=]|;)'),
    'local array with a bare size': ('code', 'c', r'(?m)^[ \t]+[A-Za-z_]\w*[ \t*]+\w+\[(?:0x[0-9A-Fa-f]+|\d{2,})\]\s*;'),
    '(void) before a call': ('code', 'any', r'(?m)^\s*\(void\)\s*[A-Za-z_]\w*\('),
    'register, volatile or asm': ('code', 'any', r'\b(?:register|volatile|asm|__asm__)\b'),
    # types and casts
    'cast copy *(T*)&a = *(T*)&b': ('code', 'any', r'\*\((?:struct\s+)?\w+\s*\*\)&?[^=;]+=\s*\*\((?:struct\s+)?\w+\s*\*\)'),
    'reinterpreting read *(T*)&x': ('code', 'any', r'\*\(\s*(?:const\s+)?\w+\s*\*\s*\)\s*&'),
    'masked read of several fields at once': (
        'code', 'any', r'\*\(\s*(?:const\s+)?(?:u32|u64|u?int32_t|u?int64_t|unsigned(?: int| long)?)\s*\*\s*\)\s*[^;=&|]*&\s*(?:0x|[A-Z])'),
    'store through *&': ('code', 'any', r'(?m)^\s*\*&'),
    'byte offset (char*)p + 0x..': ('code', 'any', rf'\({BYTE}\s*\*\)\s*[\w>.-]+\s*\+\s*(?:0x)?[0-9A-Fa-f]+'),
    'pointer held as an integer': ('code', 'any', rf'\({WORD}\)\s*&\s*\w|\*\({WORD}\s*\*\)\s*&\w+(?:->|\.)'),
    'call through a method slot number': (
        'code', 'any', r'\b(?:vtbl|vtable|methods|vt)\s*\[\s*\w+\s*\]\s*\)?\s*\('),
    'call through a cast function pointer': (
        'code', 'any', r'\(\(\s*\w+\s*\)\s*[\w>.-]+\)\s*\(|\(\(\s*[\w ]+\**\s*\(\*\)\s*\([^)]*\)\)\s*[\w>.-]+\)\s*\('),
    'void* field or global': ('code', 'h', r'(?m)^\s+(?:const\s+)?void\s*\*+\s*\w+(?:\[[^]]*\])?;'),
    'type defined in a source file': ('code', 'c', r'(?m)^(?:typedef\s+)?(?:struct|union|enum|class)\b[^;(){}=]*\{'),
    'type that opens with padding (a view)': (
        'code', 'any', rf'\b(?:struct|union)\b[^;(){{}}=]*\{{\s*{BYTE}\s+\w+\s*\['),
    'union': ('code', 'any', r'\bunion\b[^;(){}=]*\{'),
    'packed type': ('code', 'any', r'__attribute__\s*\(\(\s*packed|#\s*pragma\s+pack'),
    'scalar by const reference': ('code', 'any', rf'\bconst\s+{SCALAR}\s*&'),
    'hand-written lifetime call': ('code', 'any', r'\b(?:Destroy|Destruct|CopyConstruct|Construct)\w*\(\s*&'),
    'function declared in a source file': (
        'code', 'c', r'(?m)^(?!\s*(?:return|typedef|static|using|else)\b)(?:extern\s+)?[A-Za-z_][\w \t*&:<>]*[\s*&][A-Za-z_]\w*\([^;{}=]*\)\s*;'),
    # names
    'address-named symbol': ('code', 'any', r'\b(?:func|sub|fn|FUN|D|DAT|dword|byte|word|unk|off|lbl)_\w*[0-9A-Fa-f]{6,8}\b'),
    'decompiler local (var_v0, iVar1 ..)': (
        'code', 'any', r'\b(?:(?:var|temp|phi)_\w+|[a-z]{1,3}Var\d+|param_\d+|local_[0-9a-f]+|arg\d+|sp[0-9A-F]{2,3})\b'),
    'offset-named field (f2C, unk14 ..)': (
        'code', 'any', r'(?m)^\s+[A-Za-z_][\w\s*]*?[\s*](?:f|w|q|b|word|unk_?|field_?(?:0x)?)[0-9A-Fa-f]{1,4}(?:\[[^]]*\])?;'),
    'placeholder constant': ('code', 'any', r'\w*UNNAMED\w*|\w+_BIT_?[0-9]+\b|\w+_KIND_[0-9]+\b'),
    # numbers and data
    'initialized array with a literal size': (
        'code', 'any', r'\w\[(?:0x[0-9A-Fa-f]+|[0-9]+)\](?:\[[^]]*\])*\s*=\s*[{"]'),
    'long hex initializer (packed floats?)': ('code', 'any', r'=\s*\{*\s*0x[0-9A-Fa-f]{16}'),
    'float with 8 digits or more': ('code', 'any', r'(?<![\w.])\d+\.\d{8,}f?'),
    # comments
    'comment on matching': (
        'comment', 'any', r'(?i)\b(?:retail|original (?:binary|code|does)|tried|(?:changes|keeps) the code|compiles? (?:to|differently)'
                          r'|the compiler|register alloc\w*|stack frame|decomp\w*)\b'),
    'comment on a forced oddity': (
        'comment', 'any', r'(?i)\b(?:not used|unused|always (?:true|set|false)|never true|written again|branches are the same)\b'),
    'offset or slot number in a comment': (
        'comment', 'any', r'(?:/\*|//)\s*0x[0-9A-Fa-f]+\s*(?:\*/|\n)|(?i:\bslot \d+)|\bat 0x[0-9A-Fa-f]+'),
}
QUOTED = re.compile(r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'')


def closing(code, at):
    """The index of the bracket that closes the one at `at`, or -1."""
    pairs, depth = {'(': 1, '{': 1, ')': -1, '}': -1}, 0
    for i in range(at, len(code)):
        depth += pairs.get(code[i], 0)
        if depth == 0:
            return i
    return -1


def lone_ifs(code):
    """(else blocks holding one if chain, ifs holding one if where neither has an else): match offsets."""
    code = QUOTED.sub(lambda m: ' ' * len(m.group()), code)
    in_else, nested = [], []
    for m in re.finditer(r'\{\s*if\s*\(', code):
        outer, at, chained = closing(code, m.start()), m.end() - 1, False
        while True:
            body = re.compile(r'\s*\{').match(code, closing(code, at) + 1)
            end = closing(code, body.end() - 1) if body else -1
            if end < 0:
                break
            more = re.compile(r'\s*else\b\s*(if\s*\()?').match(code, end + 1)
            if not more:
                break
            chained = True
            if more.group(1):
                at = more.end() - 1
                continue
            last = re.compile(r'\s*\{').match(code, more.end())
            end = closing(code, last.end() - 1) if last else -1
            break
        if end < 0 or outer < 0 or code[end + 1:outer].strip():
            continue
        head = code[max(0, m.start() - 400):m.start()].rstrip()
        if re.search(r'\belse$', head):
            in_else.append(m.start())
        elif not chained and re.search(r'\bif\s*\([^;{}]*\)$', head) and not re.match(r'\s*else\b', code[outer + 1:outer + 40]):
            nested.append(m.start())
    return in_else, nested


def scan(tree, kinds, code_range):
    """{label: [(path, line, text)]}"""
    hits = {label: [] for label in kinds}
    lone = ('else holding one if', 'if holding one if')
    hits.update({label: [] for label in lone})
    if code_range:
        hits['literal in the code range'] = []
    for path, text in tree.items():
        code, comments = split_comments(text)
        lines = text.split('\n')

        def add(label, offset):
            n = text.count('\n', 0, offset)
            hits[label].append((path, n + 1, lines[n].strip()))
        side = 'h' if path.endswith(('.h', '.hh', '.hpp', '.inc')) else 'c'
        for label, (part, files, pattern) in kinds.items():
            if files in ('any', side):
                for m in pattern.finditer(comments if part == 'comment' else code):
                    first = m.start() + len(m.group()) - len(m.group().lstrip())
                    add(label, first)
        for label, found in zip(lone, lone_ifs(code)):
            for offset in found:
                add(label, offset)
        if code_range:
            for m in re.finditer(r'\b(0x[0-9A-Fa-f]{5,16}|[1-9]\d{4,19})[uUlL]*\b', code):
                if code_range[0] <= int(m.group(1), 0) < code_range[1]:
                    add('literal in the code range', m.start())
    return hits


def main():
    end_with_pipe()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('paths', nargs='+')
    ap.add_argument('--since', metavar='REV')
    ap.add_argument('--samples', type=int, default=0, metavar='N')
    ap.add_argument('--only', action='append', default=[], metavar='TEXT')
    ap.add_argument('--skip', action='append', default=[], metavar='TEXT')
    ap.add_argument('--by-file', type=int, default=0, metavar='N')
    ap.add_argument('--pattern', action='append', default=[], metavar='LABEL=REGEX')
    ap.add_argument('--code-range', metavar='START:END')
    a = ap.parse_args()

    kinds = {label: (part, files, re.compile(p)) for label, (part, files, p) in KINDS.items()}
    for extra in a.pattern:
        label, _, pattern = extra.partition('=')
        part, files, _ = kinds.get(label, ('code', 'any', None))
        kinds[label] = (part, files, re.compile(pattern))
    code_range = tuple(int(x, 0) for x in a.code_range.split(':')) if a.code_range else None

    now = scan(read_tree(None, a.paths), kinds, code_range)
    before = scan(read_tree(a.since, a.paths), kinds, code_range) if a.since else None
    now = {label: found for label, found in now.items()
           if (not a.only or any(x in label for x in a.only)) and not any(x in label for x in a.skip)}
    if a.by_file:
        files = {}
        for label, found in now.items():
            for path, _, _ in found:
                files.setdefault(path, {}).setdefault(label, 0)
                files[path][label] += 1
        for path, kindred in sorted(files.items(), key=lambda f: -sum(f[1].values()))[:a.by_file]:
            top = sorted(kindred.items(), key=lambda k: -k[1])
            print(f'{sum(kindred.values()):>5}  {path}: ' + ', '.join(f'{n} {label}' for label, n in top[:5]))
        return
    for label, found in now.items():
        print(f'{label:<44}' + (f'{len(before[label]):>7} ->' if before else '') + f'{len(found):>7}')
        for path, line, text in found[:a.samples]:
            print(f'    {path}:{line}: {text[:120]}')


if __name__ == '__main__':
    main()
