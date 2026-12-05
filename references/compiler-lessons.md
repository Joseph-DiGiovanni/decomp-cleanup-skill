# Matching levers and traps

Learned on an old GCC (2.9x era, C and C++); most carry over to other compilers of that age. Use
them when a clean form is one or two instructions off.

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

  Removing one shrinks the frame by an alignment unit. Keep the object and name it for what it
  holds.
- **Block scope.** For a second object to reuse the first one's stack slot, the first object needs
  its own `{ }` block.
- **Chained assignment.** `a = b = c = 0.0f;` is sometimes the only plain form of a run of stores.
- **Constant locals** (`float floor = 0.0f`) keep a value in a register across a branch or a call;
  writing the literal in place reloads it. When one must stay, name it for its role.
- **Dead stores** can be what keeps two copies apart during common-subexpression elimination. Leave
  one only with the project's explicit permission.

## Loop thresholds

Old GCC's loop optimiser hoists invariants only out of loops below an instruction-count threshold,
and some target options move that threshold. A real virtual call or a removed local can add one
instruction, so that an invariant stops being hoisted. In that case a per-file option may be the
honest fix, but only when all three of these hold:
- the threshold range was measured for every function in that file;
- the project already has a precedent for such a file-level option;
- the reason is documented.

The alternative is a constant local placed so the value stays out of the loop.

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

## Data traps

- Turning an `extern` string into a literal moves it into the read-only data of the file that uses
  it.
- Retyping a 4-float array as an aligned vector type is safe only at an address that is already
  aligned, in every version.
- Shrinking a symbol (16 to 12 bytes) can keep the image's bytes but change symbol sizes and the
  padding bookkeeping.
- Data hand-paired between versions must answer only for its own address.
