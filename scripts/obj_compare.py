#!/usr/bin/env python3
"""Compare ELF objects of one source before and after a change that should not change the code.

    obj_compare.py BASE.o NEW.o        two objects
    obj_compare.py BASE_DIR NEW_DIR    every *.o of two build folders, paired by path

Compares what the linker uses: each loaded section's bytes, size and alignment, where each global
symbol lies, common symbols, and each relocation's offset, type, addend and target. Ignores debug
sections and file symbols. A symbol that has another name everywhere is listed as renamed and does
not count as a difference: check that it is the rename you made. Any ELF class and byte order; needs
no binutils. Exit status: 0 the same, 1 different, 2 cannot compare.
"""
import struct
import sys
from pathlib import Path

ALLOC, NOBITS, SYMTAB, RELA, REL, COMMON, MIPS = 2, 8, 2, 4, 9, 0xFFF2, 8


class CannotCompare(Exception):
    pass


def name_at(table, at):
    return table[at:table.index(b'\0', at)].decode(errors='replace')


def read(path):
    """The sections, symbols, common symbols and relocations of an object."""
    data = Path(path).read_bytes()
    if data[:4] != b'\x7fELF' or data[4] not in (1, 2) or data[5] not in (1, 2):
        raise CannotCompare(f'{path}: not an ELF object')
    wide, order = data[4] == 2, '<' if data[5] == 1 else '>'
    kind, machine = struct.unpack_from(order + 'HH', data, 16)
    if kind != 1:
        raise CannotCompare(f'{path}: not a relocatable object')
    table = struct.unpack_from(order + ('Q' if wide else 'I'), data, 40 if wide else 32)[0]
    entry, count, names = struct.unpack_from(order + 'HHH', data, 58 if wide else 46)
    # name, type, flags, addr, offset, size, link, info, align, entry size
    heads = [struct.unpack_from(order + ('IIQQQQIIQQ' if wide else '10I'), data, table + i * entry) for i in range(count)]
    body = [b'' if h[1] == NOBITS else data[h[4]:h[4] + h[5]] for h in heads]
    label = [name_at(body[names], h[0]) for h in heads]
    key, seen = [], {}
    for text in label:      # same-named sections are told apart by their order
        seen[text] = seen.get(text, 0) + 1
        key.append(text if seen[text] == 1 else f'{text}#{seen[text]}')

    sections = {key[i]: (h[5], h[8], body[i]) for i, h in enumerate(heads) if h[2] & ALLOC and (h[5] or h[1] != NOBITS)}
    symbols, placed, common = [], {}, {}
    for i, h in enumerate(heads):
        if h[1] != SYMTAB:
            continue
        layout = struct.Struct(order + ('IBBHQQ' if wide else 'IIIBBH'))
        for fields in layout.iter_unpack(body[i]):
            if wide:
                name, info, _, where, value, size = fields
            else:
                name, value, size, info, _, where = fields
            name = name_at(body[h[6]], name)
            inside = 0 < where < count
            symbols.append((name or (key[where] if inside else ''), (key[where], value) if inside else None))
            if where == COMMON:
                common[name] = (size, value)
            elif inside and info >> 4 and heads[where][2] & ALLOC:
                placed.setdefault((key[where], value), set()).add(name)

    relocations = {}
    for i, h in enumerate(heads):
        if h[1] not in (REL, RELA) or not heads[h[7]][2] & ALLOC:
            continue
        layout = struct.Struct(order + ('QQ' if wide else 'II') + (('q' if wide else 'i') if h[1] == RELA else ''))
        rows = relocations.setdefault(key[h[7]], [])
        for offset, info, *addend in layout.iter_unpack(body[i]):
            if not wide:
                symbol, code = info >> 8, info & 0xFF
            elif machine == MIPS and order == '<':
                symbol, code = info & 0xFFFFFFFF, info >> 32
            else:
                symbol, code = info >> 32, info & 0xFFFFFFFF
            rows.append(((offset, code, *addend), *symbols[symbol]))
    return sections, placed, common, relocations


def compare(base, new):
    """(differences, renames) of two objects."""
    (sec_a, placed_a, common_a, rel_a), (sec_b, placed_b, common_b, rel_b) = read(base), read(new)
    diffs, renames = [], {}
    for s in dict.fromkeys([*sec_a, *sec_b]):
        a, b = sec_a.get(s), sec_b.get(s)
        if a is None or b is None:
            diffs.append(f'{s}: only in {"NEW" if a is None else "BASE"}')
        elif a[0] != b[0]:
            diffs.append(f'{s}: {a[0]} -> {b[0]} bytes')
        elif a[2] != b[2]:
            at = next(i for i, (x, y) in enumerate(zip(a[2], b[2])) if x != y)
            diffs.append(f'{s}: {sum(x != y for x, y in zip(a[2], b[2]))} bytes differ, the first at {at:#x}')
        elif a[1] != b[1]:
            diffs.append(f'{s}: alignment {a[1]} -> {b[1]}')
    for at in sorted(set(placed_a) | set(placed_b)):
        a, b = placed_a.get(at, set()), placed_b.get(at, set())
        if not a or not b:
            diffs.append(f'{at[0]}+{at[1]:#x}: symbol {", ".join(sorted(a or b))} only in {"NEW" if b else "BASE"}')
        elif a != b:
            renames[', '.join(sorted(a - b)) or '-'] = ', '.join(sorted(b - a)) or '-'
    only_a, only_b = (sorted(set(x) - set(y)) for x, y in ((common_a, common_b), (common_b, common_a)))
    changed = [n for n in common_a if n in common_b and common_a[n] != common_b[n]]
    if sorted(common_a[n] for n in only_a) != sorted(common_b[n] for n in only_b):
        changed += only_a + only_b
    if changed:
        diffs.append(f'common symbols: {", ".join(changed)}')
    forward, back = {}, {}
    for s in dict.fromkeys([*rel_a, *rel_b]):
        a, b = rel_a.get(s, []), rel_b.get(s, [])
        if [r[0] for r in a] != [r[0] for r in b]:
            diffs.append(f'{s}: relocations differ ({len(a)} -> {len(b)})')
            continue
        for (where, name_a, at_a), (_, name_b, at_b) in zip(a, b):
            if at_a != at_b:
                diffs.append(f'{s}+{where[0]:#x}: refers to {name_a} {at_a or ""} -> {name_b} {at_b or ""}')
            elif at_a is None and (forward.setdefault(name_a, name_b) != name_b or back.setdefault(name_b, name_a) != name_a):
                diffs.append(f'{s}+{where[0]:#x}: refers to {name_a} -> {name_b}, elsewhere {name_a} -> {forward[name_a]}')
    renames.update({a: b for a, b in forward.items() if a != b})
    return diffs, renames


def main():
    if len(sys.argv) != 3 or sys.argv[1].startswith('-'):
        print(__doc__.strip())
        return 0 if {'-h', '--help'} & set(sys.argv) else 2
    base, new = Path(sys.argv[1]), Path(sys.argv[2])
    pairs, missing = [(base, new, str(new))], []
    if base.is_dir() and new.is_dir():
        a, b = ({p.relative_to(d) for p in d.rglob('*.o')} for d in (base, new))
        pairs, missing = [(base / p, new / p, str(p)) for p in sorted(a & b)], sorted(a ^ b)
        if not pairs:
            raise CannotCompare('no object is in both folders')
    different = 0
    for old, now, title in pairs:
        diffs, renames = compare(old, now)
        different += bool(diffs)
        if diffs or renames:
            print(f'{"DIFFERS" if diffs else "same"}  {title}')
        for line in diffs[:12] + ([f'.. {len(diffs) - 12} more'] if len(diffs) > 12 else []):
            print(f'    {line}')
        for a, b in renames.items():
            print(f'    renamed: {a} -> {b}')
    for p in missing:
        print(f'MISSING  {p}: in one folder only')
    print(f'{len(pairs)} objects: {len(pairs) - different} same, {different} differ, {len(missing)} missing')
    return 1 if different or missing else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (CannotCompare, OSError, struct.error, ValueError, IndexError) as error:
        print(f'obj_compare: {error}', file=sys.stderr)
        sys.exit(2)
