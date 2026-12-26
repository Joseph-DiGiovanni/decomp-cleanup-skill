# How old GCC turns source into code

Read from the source and dumps of GCC 2.9x, on one target; much carries over to compilers of that age, the numbers do
not. Check a claim on your compiler with a small test function before building on it.

## Levers in the source

- **Load order.** Declaring a local earlier or later, or reading a global through its struct instead of an alias, moves
  loads against stores and calls.
- **Signedness and width:** unsigned or signed operands, `x != 0` or a bool, `~(unsigned)F` or `~F`, a local's integer
  type.
- **Address arithmetic:** `&a[i]`, `i * size + (int)a` and a cursor add their operands in different orders.
- **Declaration order** sets the frame. A slot is reused only after its block, `if` arm, inlined body or statement ends.
  Free slots of aggregates merge and split; address-taken scalars come last.
- **Return types.** A call to a function that returns a value differs from one to a `void` function, even when the
  result is ignored; `(void)` changes nothing. A narrow return adds copies or extensions in some callers.
- **Struct copies** are inline moves when small or aligned, else a library call that returns a value.
- **Operand order:** `Min(a, b)` and `Min(b, a)` are different code. Not worth a second helper.
- **A chained `a = b = c = 0`** equals separate statements for integer constants, but forms a function's address once,
  and a chain of struct copies reloads the middle one.
- **Constants in locals.** One at function scope may be propagated back into every use, so naming it does not always keep it
  in a register. Declared in the loop body, or set in each arm, it can stay. Variables first set to literals also get a
  lower register priority.

## Declarations and data

- **A global declared before its type is complete** (`struct Menu; extern Menu g_menu; struct Menu {..};`) has byte
  alignment until the file first uses it, so the first `g_menu.f = v` is an unaligned store. Any earlier use, `&g_menu` or an
  inline function included, or a second declaration after the type, ends the effect. Packed-store macros stand in for it.
- **Zeroed globals** come after the initialized ones, in the order of their first declaration, `extern`s in headers
  included. One among initialized data needs `= {0}`.
- **Declaring a common symbol again** without its `aligned` attribute lowers the alignment.
- Aggregates may be over-aligned (8 bytes and more to 8, char arrays to a word), so `[]` and a rounded-up size place the next
  object alike, while two scalars and an array of two do not.
- **Literals** are written as each function is compiled: read-only data follows function order, an inline's come before its
  first caller's, and equal ones are shared per file. An `extern` string turned literal moves.
- An incomplete `extern T t[]` cannot be counted, and in some expressions crashes the compiler: keep those few sizes.
- Function-local statics carry a counter (`defaults.468`); a change of number is harmless.
- `#pragma interface` / `implementation` decide where inline members and vtables are written.

## Passes

- **CSE** follows a jump past a skipped block and forgets part of what its body stores. A store through a struct and one
  through a scalar pointer make it forget different things.
- **GCSE / PRE** has no alias analysis: any store or non-const call kills all memory expressions, but never frame
  addresses. A read into a wider type is another expression, which can keep two loads apart. Its hash table is sized by the
  **instruction count** and hashes symbol **names**; the order of its buckets decides spill slots and saved registers.
- **Aliasing** (without type-based rules): a scalar at a fixed address never overlaps a struct member read through a varying
  pointer. So `rec.f = v` and `*(T*)&rec.f = v` differ, before and in scheduling.
- **Loop motion** moves an invariant when `threshold * savings * lifetime >= instructions`. The threshold comes from the
  free registers, doubles without calls, drops with each move; the pass runs twice. The count is taken early:
  copies of struct values in inlines still count, scalar copies mostly do not, an argument read into a named local costs one.
  Two alike invariants, one hoisted and one not, cannot come from the loop's size.
  Lifetime counts from set to last use, so naming a value at the top of the body helps it out.
- **A loop whose exits all return, or that is entered in the middle or built from `goto`s,** is not optimized as a loop.
  Constants reloaded on each pass under an aligned loop head point there, or to a loop over the limit.
- **Loop shape:** a counter running N-1 to 0, set after the hoisted values, is a count-up `for`; a bound read again before
  each loop is `for (i = n; --i >= 0;)`; a pointer that starts after the hoisted constants is an index.
- **Jumps.** `if (c) x = k;` becomes a conditional move if the target has one, the body is a single set and the source cannot trap.
  Threading skips a second test of the same register; not for floats or another live variable. Equal tails merge
  after register allocation, so until then each copy counts.
- **First scheduler:** ready instructions go by priority, register weight, dependence on the last one, number of
  dependents, then source order, which therefore decides ties. A value set once and live at the block's end is raised.
- **Joined tests.** Compares of neighboring fields with constants become one masked compare of a wider word, if the struct's type is aligned
  for that load.
- **An argument already in its register** is not moved again, but that knowledge ends at every label.
- **Allocation and reload.** Reload picks registers round-robin: what was reloaded *before* decides the next one. Fix that
  cause, not the symptom.
- **Very long blocks** of plain stores and of helper calls place their constants differently, as a helper sets all its
  arguments first.

## Per-file options

The honest fix for a file whose plain loops all miss, when: the values that keep each function exact, measured one by one,
share a range across the whole file, in every version; the project has a precedent; and the evidence is written down. No
common range suggests two source files. Look for a helper's copies first.

## Reading the compiler for a reason

1. Narrow the difference to one pass with the dumps.
2. Read that pass in the source; write a minimal program that makes the same choice.
3. If unclear, add an environment-guarded `fprintf` to a copy built with **exactly** the installed binary's host flags
   (struct-layout flags matter). Afterwards rebuild without it and confirm that the binary is identical.

The result is a form to write, or a proof that none exists.

## Rewrite search

`scripts/try_forms.py` compiles every combination of the alternatives you write for each place, in all versions, and ranks them by
distance. Unlike random permutation, every candidate is code a person could have written. Compare each function with literals, addresses and
links masked, or one changed size makes all others look different. Hard-cases.md, "Combining candidates", has the method. Choices worth
including:
- a constant or repeated expression named by a local, or written in place; a `const` local; another integer width; the value's type;
- a one-expression helper opened, or the reverse; an argument by value or by reference; a result or an out-parameter;
- a callee's prototype between `void` and `int` where the result is unused;
- two locals merged, or one split where a new life starts; declarations in another order;
- a test or store written in each arm, or once after the join; `switch` or `if`, arms in another order;
- `for`/`while`/`do`, ternary or `if`, early return, index or cursor, commuted operands, parameter order with all callers.
