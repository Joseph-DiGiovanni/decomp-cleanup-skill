# Compiled shapes → written code

Thousands of small rewrites, each trivial, together decide whether the code looks written.

## Method

1. **Settle the final style first** (null tests, braces, line width). Otherwise the same thousands of lines change
   twice.
2. **Find sites in a syntax tree** (libclang, `clang -ast-dump=json`), not by text. Only types tell a null pointer from an
   integer 0, or a cast that changes nothing.
3. In C before C99, declarations stay at the top of a block: use the innermost one, and no `for (int i ..)`.
4. One rule at a time: apply it everywhere, compare all objects in every version, put back the sites that changed.
5. Commit per rule, with the count, the exceptions and why they stay. Do the cast rule again after each round of
   retyping.

## Control flow

| Compiled | Written |
|---|---|
| `if (c) { do { .. } while (c); }` | `while (c)` or `for` |
| `for (;;) { if (!c) break; ..` | `while (c)` |
| `if (a) { if (b) { .. } }`, no `else` on either | `if (a && b)`; parenthesize `\|\|` and `?:` |
| `else { if (c) .. }` | `else if (c)` |
| a flag or `goto` past the rest of a loop body | `continue`, or an early `return` |
| `r = F(); return r;` | `return F();` |
| a function body nested in `if (a) { .. if (b) { ..` to its end | early `return`s |
| `if (a) { ..; return; } else if (b) { return; }` | separate `if`s |
| `if (k != A) { if (k == B) y } else x` | a `switch` |
| the counter declared at the top | in the `for`, unless it is read after the loop or shared by several (hard-cases.md) |
| a loop counting down | up, if the body does not depend on the order; else `for (i = n; --i >= 0;)` is as it was written |
| a cursor per array, `base + i * size` | `a[i]`, `b[i]` |
| a comma in a condition | its own statement |

## Expressions

| Compiled | Written |
|---|---|
| `0 < x`, `LIMIT <= n` | `x > 0`, `n >= LIMIT` |
| `!(a < b)` | `a >= b`, **not for floats**: they differ for NaN |
| `(u32)(s - 4) < 2` | `s == STATE_LOOK \|\| s == STATE_TALK`; `c >= '0' && c <= '9'`. The cast's width is the type the test was made in: `(u8)` a `char`; on a wide value keep `(u16)c` in both tests |
| `(u32)v >> 31`, `(a == b) ? 1 : 0` | `v < 0`, `a == b`. A mask or count needs `!= 0`: only a value already 0 or 1 stands alone |
| `h = flags >> 1; h &= 1;` | `(flags & FLAG_KEY) != 0` |
| `m = 0xF000; m <<= 20;` | the whole literal |
| `x + x`, `i << 2` as a size | `2 * x`, `i * sizeof(T)`; if the unsigned product misses, name it in a signed local first |
| `x = x + y` | `x += y`; not `x = x * a + b` |
| `x - (float)n` with a `float` x | `x - n`; keep the cast in a comparison, where it warns the reader |
| `(s16)x` on a parameter, `(n << 16) >> 16` at a `return` | the parameter's or the result's own type: types.md, "Signatures" |
| `(n + 7) / 4` | the sum it was folded from, `(n + HEADER + 3) / 4`, each term named |
| `IsReady(x) != 0` in a condition | `IsReady(x)`; keep it where the 0/1 is stored |
| `(T*)p` where `p` is a `T*`, `(void)F()` | `p`, `F()` |
| a clamp, min, max, length, dot product or normalize written out | the helper. Two helpers that differ only in how they compile: try the plainer at every site of both |
| `__builtin_fabsf(x)`, `a <? b` | `fabsf(x)`, `Min(a, b)`, operands in the same order |

## Declarations

| Compiled | Written |
|---|---|
| scalars declared at the top, set 40 lines later | declared where first set. Arrays and structs stay: their order is the frame |
| `float one = 1.0f; .. z = one;` | `z = 1.0f;` |
| a local copy of a parameter, a global or one expression | the thing itself |
| one local reused for unrelated values | one each, named. Reuse can be original: keep it if separate ones change registers |
| a bare block that only scopes locals | no block, unless it frees a stack slot |
| an inner local hiding an outer one | another name |
| unused scalars, labels, defines, includes, empty `#if` | nothing. An unused *aggregate* may hold frame space: hard-cases.md |
| a struct that holds one static function | a `static inline` function |
| a helper that only forwards | its callee |

A constant local that must stay is named for its role (`minUpward`) beside its use.
