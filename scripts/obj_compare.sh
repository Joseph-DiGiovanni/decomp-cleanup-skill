#!/usr/bin/env bash
# Compares two relocatable objects for a code-neutral change: the bytes of their code and data
# sections, and their relocations as (offset, type) pairs. Ignores what legitimately differs
# between compiles of the same code: debug sections (temporary file paths), the symbol table
# (local static name counters, mangled names after a signature change).
#
# Usage: obj_compare.sh BASE.o NEW.o [SECTION ...]
#   default sections: .text .data .rodata .sdata .sbss .bss
# Tools: set CROSS to a cross binutils prefix (CROSS=<target>-) or OBJCOPY / READELF individually.
# Exit status 0 when everything compared is the same, 1 otherwise.
set -u
base=$1 new=$2
shift 2
sections=("$@")
[ ${#sections[@]} -eq 0 ] && sections=(.text .data .rodata .sdata .sbss .bss)
OBJCOPY=${OBJCOPY:-${CROSS:-}objcopy}
READELF=${READELF:-${CROSS:-}readelf}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
status=0

for s in "${sections[@]}"; do
    "$OBJCOPY" -O binary -j "$s" "$base" "$tmp/a" 2>/dev/null || : > "$tmp/a"
    "$OBJCOPY" -O binary -j "$s" "$new" "$tmp/b" 2>/dev/null || : > "$tmp/b"
    if cmp -s "$tmp/a" "$tmp/b"; then
        echo "same    $s"
    else
        echo "DIFFERS $s ($(stat -c %s "$tmp/a") -> $(stat -c %s "$tmp/b") bytes)"
        status=1
    fi
done

# Relocation offset and type per relocation section; symbol names are left out on purpose.
relocs() {
    "$READELF" -rW "$1" | awk '
        /^Relocation section/ { sec = $3; next }
        NF >= 3 && $1 ~ /^[0-9a-f]+$/ { print sec, $1, $3 }'
}
relocs "$base" > "$tmp/ra"
relocs "$new" > "$tmp/rb"
if cmp -s "$tmp/ra" "$tmp/rb"; then
    echo "same    relocations"
else
    echo "DIFFERS relocations ($(wc -l < "$tmp/ra") -> $(wc -l < "$tmp/rb"))"
    status=1
fi
exit $status
