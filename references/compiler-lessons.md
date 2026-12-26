# Matching levers and traps

Learned on an old GCC (2.9x era, C and C++); most carry over to other compilers of that age. Use
them when a clean form is one or two instructions off. `hard-cases.md` has the method, and a table
from symptom to likely cause.

## What a clean rewrite most often changes

- **Load order.** Reading locals early fixes the order in which loads are emitted. When removing a
  "redundant" local breaks a match, the local was keeping a load ahead of a store or a call. Try
  declaring it nearer its use, or reading the global through its owning struct instead of an alias.
- **Signedness and width.** Each of these pairs compiles differently; try both forms:
  - unsigned vs signed operands;
  - `x != 0` vs a bool;
  - `~(unsigned)FLAG` vs `~FLAG`;
  - `(unsigned)(m - 1) < 2` vs `m == 1 || m == 2`.
- **The order of address arithmetic.** `&a[i]`, `i * size + (uintptr)a` and `(char*)a + i * size`
  add their operands in different orders. When only the integer sum matches, keep it, plainly.
- **Inline helpers** can add a saved register or a temporary. A macro or the open form may match
  where a helper does not, and the reverse.
- **Stack frame size.** These all size the frame:
  - an unused struct local;
  - a copy that is never read;
  - a large array the code reuses for other views.

  Removing one shrinks the frame by an alignment unit. First suspect an inline helper whose frame
  this is (`hard-cases.md`); if none is found, keep the object and name it for what it holds.
- **Block scope.** For a second object to reuse the first one's stack slot, the first object needs
  its own `{ }` block.
- **Chained assignment.** `a = b = c = 0.0f;` is sometimes the only plain form of a run of stores.
- **Constant locals** (`float floor = 0.0f`) keep a value in a register across a branch or a call;
  writing the literal in place reloads it. When one must stay, name it for its role.
- **Dead stores** can be what keeps two copies apart during common-subexpression elimination. Leave
  one only with the project's explicit permission.

## Types and declarations that change the code

- **`sizeof` is unsigned.** `i < ARRAY_COUNT(a)` with a signed `i` becomes an unsigned compare
  (a different instruction). Use a named integer count in compares.
- **Narrow return types.** A function returning a 16-bit type hands callers a value the compiler
  keeps in a narrow pseudo and copies or re-extends; returning `int` removes that copy and can
  move register allocation in a caller, and a `u16` local fed from an `int` return adds an
  extension. Change the definition to the type most callers want, then fix the odd caller with a
  search; a `const` local was the winning form once.
- **A declared return type decides the call's shape.** In old GCC, a call to a function declared
  as returning a value is emitted as a call-with-result even when the result is ignored; `(void)`
  at the call does not change that. The difference reaches register allocation and jump
  optimization after the call. If the original's call has no result, only a `void` declaration
  matches; no body rewrite will.
- **Implicit copies are not free calls.** A struct copy the compiler generates is inline moves when
  small or aligned, and otherwise a call to the C library copy that the compiler itself declares
  as returning a pointer (a call-with-result again). Result-less library calls come only from
  narrow paths (a large struct argument pushed on the stack, a target option that forces calls,
  non-constant sizes). Check those paths in the compiler before assuming the original copied a
  struct.
- **Adding declarations or one instruction can move distant code.** Some passes size their hash
  tables from counts (old GCC's gcse), so including a big header, adding an inline helper or
  turning a hand-written call into a virtual call can change a function far from the edit. A
  compensating change in the same function may restore it; otherwise keep the local form.
- **Function-local static names** carry a declaration counter (`defaults.468`); an added
  declaration earlier in the file renames them in the symbol table only. Code and data are
  unchanged; accept it unless the project's tables name those symbols.
- **Incomplete array types.** A table declared `T t[];` in a header cannot be counted by code that
  precedes its definition, and an old compiler may crash compiling certain expressions over an
  incomplete `extern` array. Keep the size for those few.
- **An extern declared before its type is complete.** `struct Menu; extern Menu g_menu; struct Menu {
  ... };` leaves the variable with byte alignment until it is first expanded. The file's first
  `g_menu.field = v` is then an unaligned store, and every later one a normal one. Packed-struct store
  macros or pointer locals at such places are stand-ins for this order. A second declaration after the
  type ends the effect.
- **Zeroed globals are laid out in the order of their first declaration** in the file, `extern`
  included, not of their definitions (unless they are common symbols). Including a header that
  declares one of them can move it.
- **A class with its own copy constructor, passed by value,** goes by address: the caller builds a copy
  in its frame. `f(Color c)` called as `f(g_color)` has the code of a local copy and `f(&copy)`.
- **A constant record copied to a local** is that local's brace initializer, and a string or constant
  used once is a literal at its use, as long as the read-only data keeps its order. An inline
  function's literals come out ahead of its first caller's.
- **A member store and a store through a plain pointer differ** to the scheduler (the structure flag),
  even at the same address and width.
- **Char arrays are over-aligned.** Old GCC aligns char arrays (and objects after them) to a word or
  more, so a string's declared size rounded up to that alignment and the plain `[]` place the
  next object at the same address.

## Loop thresholds

Old GCC's loop optimiser hoists invariants only out of loops below an instruction-count threshold,
and some target options move that threshold. A real virtual call or a removed local can add one
instruction, so that an invariant stops being hoisted. In that case a per-file option may be the
honest fix, but only when all three of these hold:
- the threshold range was measured for every function in that file;
- the project already has a precedent for such a file-level option;
- the reason is documented.

Test every function of the file, in every version of the game, with the option; a file where one
function needs the other setting cannot take it.

Before either, count the loop's instructions in the dump of the loop pass, for the loops around it and
inside it too. The count is taken before most copies are removed, so an inline helper that copies its
vector arguments into named locals makes the loop longer without leaving an instruction. Fixing the
shared helper can remove constant locals, byte arithmetic and retyped copies in several files at once.

The last alternative is a constant local placed so the value stays out of the loop.

## Register allocation and reload

When only registers differ, read the compiler's dumps (register-allocation and reload dumps, or
the project's tools for them). Reload often picks registers round-robin, continuing after the
last one it used. Which value was reloaded *before* (a constant that was not hoisted, the scratch
of a block copy) therefore decides the register of the next reload. Fix that earlier cause, not
the symptom.

## C++ specifics (old g++)

- **Hidden return slot:** a function that returns a class with a constructor gets the result's
  address as a hidden first argument and returns it, so callers' tables call it as
  `(ret, args...)`. Write it in source as a return by value.
- **Destructor in-charge flag:** one value for a single object or a member, another for an array
  element destroyed in the compiler's loop.
- **Delete calls:** a call to the deallocator guarded by a flag bit is the compiler's own; write a
  plain destructor.
- **Virtual calls:** each vtable entry holds a `this` adjustment, an index and the function
  pointer. The vptr may follow the class's own fields, so a non-polymorphic base first puts it
  mid-object. Pure virtual slots point at the runtime's pure-virtual handler.
- **Pragmas:** `#pragma interface` and `#pragma implementation` decide where inline members and
  vtables are emitted.
- **Named return values** (`T f() return r { ... }`) are an old g++ extension; a modern port
  rewrites them.

## Mechanisms worth knowing (old GCC, read from its source)

These explain most "one instruction off" cases on GCC 2.95-era compilers; each was established
from the source and the compiler's dumps (`-dr`, `-dj`, `-dG`, `-dL`, `-dS`, `-dg`/`-dl`), not
guessed.

- **Aliasing without `-fstrict-aliasing`.** The compiler separates a load from a store only by a
  few rules; the decisive one: a scalar reference at a fixed address never overlaps a structure
  member reference through a varying pointer. So writing a store as a member access
  (`rec.field = v`) versus through a cast (`*(T*)((u8*)&rec + o) = v`) decides whether a later
  load is reloaded or kept, and whether the scheduler may move a load above the store. A global
  read as a struct member is not a scalar.
- **PRE in gcse is lazy code motion with no alias analysis.** Any non-const call or any store
  kills every memory expression. A field read into a wider type (`s64 x = p->f`) is a different
  expression from the same read into `int`, which is a way to keep two loads apart.
- **Loop-invariant motion has a size threshold.** An invariant moves out only when
  `threshold * savings * lifetime >= insns`, threshold derived from the number of allocatable
  registers (doubled for loops without calls), insns counted before combine and allocation. One
  extra insn (a real virtual call, a removed local) can cross it. `-dL` shows each decision.
- **`if (c) x = k;` becomes a conditional move** when the body is a single set of a register;
  any second set in the body keeps the branch.
- **Locals are stack temporaries.** A slot is reused only by a later object of the same machine
  mode with room enough; an inline function's whole frame is one block temporary of its saved
  size, so its unused locals still take bytes in every caller's frame.
- **The first scheduler decides registers.** Ready insns are ranked by priority, then register
  weight, then dependence class; an insn that births a pseudo set once and live at the block's end
  gets its priority raised. Statement order rarely survives as is; which value is set once does.
- **CSE follows a jump past a skipped block** and forgets only part of what the skipped body
  stores; a store through a struct versus a scalar changes what it forgets.
- **Hash tables sized from the instruction count.** The order in which gcse hoists expressions, and so
  the order of their spill slots, follows from the table's size. A form that differs only in stack
  offsets needs a few instructions more or fewer at that pass. Any neutral choice in the function can
  give them.
- **Jump threading** sends a jump past a second test of the same register, but not when a float is
  compared, nor when the register is a user variable used later. Hence true/false helpers that are
  free for integers and never for floats.
- **Cross-jumping** merges equal tails at the place of the last copy.
- **A constant passed to an inline that starts with a test** is loaded before the test. Where the
  original loads it at its use, the test stood in the caller.
- **An argument like `obj->parent` passed by value** to a constructor or helper is loaded before the
  first store in it; pass the object and read the member inside.
- **Commuted operands are different code:** `Min(a, b)` and `Min(b, a)`, or a blend with its terms
  swapped, can differ by one instruction. Not worth a second helper.
- **Very long straight-line blocks**: a run of plain statements and a run of inline-helper calls
  doing the same stores place their constants differently (a helper sets all its arguments first),
  which moves CSE's flushes; long table-filling functions match as plain statements.

## Reading the compiler's source for a reason

When a clean form is consistently off and the search finds nothing, find out why:
1. Narrow the difference to one pass with the dumps (which dump first shows it).
2. Read that pass in the compiler's source and write a minimal test program that shows the same
   choice.
3. If the path is unclear, instrument it: an environment-guarded `fprintf` in a copy of the
   compiler built from the same source. Rebuild with **exactly the host flags the installed binary
   was built with** (from its build log); struct-layout flags such as `-malign-double` or
   `-mms-bitfields` matter, and an object built without them makes the compiler crash.
4. Revert the instrumentation, rebuild, and confirm the binary is byte-identical to the installed
   one, so the toolchain under test is unchanged.
The outcome is either a source form to write, or a proof that no source form under the project's
rules can match (document it in the report and in the code's one-line comment).

## Rewrite search: the plain forms that tend to match

A search over meaning-preserving rewrites (each applied everywhere it fits, scored by compiling
and diffing) beats random permutation, because every candidate is code a person could have
written. Forms that produced exact matches, worth including in such a library:
- a constant named by a local (of the loop body or the function), and a named constant written
  as its literal;
- a local that only carries an expression removed, and a repeated expression named once;
- a `const` local; a local's integer type or width (with a cast back where narrowed);
- a single-expression helper written in place, and the reverse;
- a callee's prototype between `void` and `int` where the result is unused;
- two locals with disjoint lives merged, or one split where it starts a new life;
- a test both arms of an if/else set written in each arm; switch arms reordered; a variable set
  before a switch set in each arm;
- `a = v; b = v;` against `a = b = v;`;
- a vector stored through a scalar cast against through a structure type;
- loop forms (`for`/`while`/`do`), ternary against if/else, early return, commuted operands, zero
  tests, pointer local against reference, index walk against pointer walk, parameter order (every
  caller follows).

## Data traps

- Turning an `extern` string into a literal moves it into the read-only data of the file that uses
  it.
- Retyping a 4-float array as an aligned vector type is safe only at an address that is already
  aligned, in every version.
- Shrinking a symbol (16 to 12 bytes) can keep the image's bytes but change symbol sizes and the
  padding bookkeeping.
- Data hand-paired between versions must answer only for its own address.
