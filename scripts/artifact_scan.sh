#!/usr/bin/env bash
# Counts decompilation artefacts in C/C++ sources tracked by git (needs git grep -P).
# Usage: artifact_scan.sh [PATHSPEC ...]   (default: src include)
# Adapt through the environment:
#   GENERATED  a generated file to skip (e.g. the readable-name header)      default: none
#   ADDR_DATA  regex of address-named data                                   default: D_\w*[0-9A-F]{8}
#   ADDR_FUNC  regex of address-named functions                              default: func_\w*[0-9A-F]{8}
#   MARKERS    regex of lines that must keep address names (asm includes)     default: INCLUDE_\w+\(|ASM_\w+\(
#   LIFETIME   regex of the value class's hand-written lifetime functions    default: (Init|Destroy|CopyConstruct|Assign)Value
#   CASTTYPES  regex of types used in reinterpret casts                       default: common scalar/vector names
set -u
paths=("$@")
[ ${#paths[@]} -eq 0 ] && paths=(src include)
GENERATED=${GENERATED:-}
ADDR_DATA=${ADDR_DATA:-'\bD_\w*[0-9A-F]{8}\b'}
ADDR_FUNC=${ADDR_FUNC:-'\bfunc_\w*[0-9A-F]{8}\b'}
MARKERS=${MARKERS:-'INCLUDE_\w+\(|ASM_\w+\('}
LIFETIME=${LIFETIME:-'(Init|Destroy|CopyConstruct|Assign)Value'}
CASTTYPES=${CASTTYPES:-'u?int\d*_t|[us]\d+|f32|float|double|int|unsigned|\w*Vec\w*|\w*Quad\w*'}

exclude=()
[ -n "$GENERATED" ] && exclude=(":!$GENERATED")

# count PATTERN [EXCLUDE]: matching lines, minus lines matching EXCLUDE.
count() {
    git grep -nIP "$1" -- "${paths[@]}" "${exclude[@]}" 2>/dev/null \
        | grep -vP "${2:-^\$}" | wc -l
}
show() { printf '%-52s %6s\n' "$1" "$2"; }

comment_line='^[^:]+:[0-9]+:\s*//'

show "matching narration comments" \
  "$(count '//.*(?i:\bretail\b|original (binary|code|does)|tried|changes the code|compiles? (to|differently)|\bGCC\b|the compiler|register alloc|stack frame)')"
show "constant-holding locals (one/zero/half/...)" \
  "$(count '\b(f32|float|double|s32|u32|int|unsigned)\s+(one|zero|two|none|never|minusOne|negOne|half|on|off|unset)\s*=')"
show "(void) before a call" \
  "$(count '^\s*\(void\)\s*[A-Za-z_]\w*\(')"
show "cast copies *(T*)&a = *(T*)..." \
  "$(count '\*\((struct\s+)?\w+\s*\*\)&[^=;]+=\s*\*\((struct\s+)?\w+\s*\*\)')"
show "reinterpret casts *(T*)&x" \
  "$(count "\\*\\(($CASTTYPES)\\s*\\*\\)&")"
show "byte-offset arithmetic (char*)p + 0x.." \
  "$(count '\((u8|char|unsigned char|uint8_t)\s*\*\)\s*[\w>.-]+\s*\+\s*0x[0-9A-Fa-f]+')"
show "address-named data in code" \
  "$(count "$ADDR_DATA" "$MARKERS|$comment_line")"
show "address-named functions in code (not markers)" \
  "$(count "$ADDR_FUNC" "$MARKERS|$comment_line")"
show "offset-named fields (f2C, w4, q600, word04 ...)" \
  "$(count '^\s+[A-Za-z_][\w\s\*]*?\s\**(f|w|q|b|word)[0-9A-F]{1,4}(\[[^]]*\])?;' 'pad')"
show "placeholder constants (UNNAMED, _BITnn, _KIND_n)" \
  "$(count '(UNNAMED|_BIT[0-9]+\b|_KIND_[0-9]+\b)')"
show "hand-written lifetimes" \
  "$(count "\\b$LIFETIME\\(")"
show "*& stores" \
  "$(count '^\s*\*&')"
show "pointers held as integers ((int)&x, *(int*)&p)" \
  "$(count '\((s32|u32|int|unsigned|intptr_t|uintptr_t|long)\)\s*&\w|\*\((s32|u32|int)\s*\*\)\s*&\w+(->|\.)')"
show "raw method-slot calls (vtbl[n], methods[n])" \
  "$(count '\b(vtbl|vtable|methods|vt)\s*\[\s*\w+\s*\]\s*\(|->\s*(vtbl|vtable)\s*\[' "$comment_line")"
show "calls through a cast function pointer" \
  "$(count '\(\(\s*\w+\s*\)\s*[\w>.-]+\)\s*\(|\(\(\s*\w+\s*\(\*\)\s*\([^)]*\)\)\s*\w+\)\s*\(')"
show "function declarations at file scope in .c/.cpp" \
  "$(count '^(extern\s+)?[A-Za-z_][\w\s\*&:<>]*\s\**[A-Za-z_]\w*\s*\([^;{]*\)\s*;' '\.h:|^[^:]+:[0-9]+:\s*(return|typedef|static|using)\b')"
show "initialized arrays with a literal size" \
  "$(count '\w\[(0x[0-9A-Fa-f]+|[0-9]+)\](\[[^]]*\])*\s*=\s*[{"]')"
show "goto" \
  "$(count '\bgoto\s+\w+\s*;')"
show "scalar parameters or locals by const reference" \
  "$(count '\bconst\s+(f32|float|double|[su](8|16|32|64)|int|unsigned)\s*&')"
show "comments on forced oddities (unused, always true ..)" \
  "$(count '//.*\b(?i:not used|unused|always (true|set|false)|never true|written again|branches are the same)\b')"
show "assignments inside a condition" \
  "$(count '\b(if|while)\s*\((.*[^=!<>])?\(\s*[\w>.\-\[\]]+\s*=[^=]')"
show "64-bit hex initializers (packed floats?)" \
  "$(count '=\s*\{*\s*0x[0-9A-Fa-f]{16}(ULL|ull|LL)?\s*\}')"
