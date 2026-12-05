# The passes

Each pass keeps every function matching. Do them in order: a later pass is cheap only once the
earlier one is done (you cannot retype a field nobody has named, or merge structs whose fields are
still `f2C`).

## 1. Naming

- Functions and globals usually keep their address symbol (`func_XXXXXXXX`, `D_XXXXXXXX`) for the
  linker; readable names sit on top, for example a generated header of
  `#define ReadableName func_XXXXXXXX` with one table row per name and its evidence. Fields,
  types, locals and parameters are renamed in place.
- Evidence per name: who calls it, what it writes, the strings it prints, the data it points to,
  the other versions' counterpart. Mark guesses as guesses.
- Keep a table of what has no name yet and why (`no reader`, `role not shown`, `value only`). A
  row there is honest; a made-up name is not. Re-check `role not shown` rows in later passes:
  many turn out to be labels inside an object that has a name (a global at `object + 0x40` is
  `g_settings.mode`), or tables whose only readers are in assembly.
- Placeholder names (`TYPE_UNNAMED_12`, `FLAG_BIT40`, `KIND_3`, `f1A4`, `word04`) are debt; list
  them and come back.

## 2. Readability per function

- Header comment: what the function does in program terms (what the user sees, what the data
  is), not how it compiles.
- Locals named for their role; one variable per meaning (an `x2` reused for unrelated values goes).
- Control flow as a person writes it (early returns, `switch`, `for` loops) wherever it matches.

## 3. Consolidation

- One name per value across the tree: recurring magic numbers (unit conversions, flag bits, type
  ids, event codes, hardware register addresses) move to shared headers, one enum or constant block
  per family.
- Duplicate local definitions of the same struct or constant block in several files collapse into
  one header.

## 4. Production pass

Before -> after, each kept only when the function stays exact:

| Artefact | Production form |
|---|---|
| `float one = 1.0f; ... self->zoom = one;` | `self->zoom = 1.0f;` |
| `float aspect = DEFAULT_ASPECT; ... self->aspect = aspect;` | `self->aspect = DEFAULT_ASPECT;` |
| `*(struct Block16*)&self->ramp = *(struct Block16*)g_defaultRamp;` | type both as `Ramp`; `self->ramp = g_defaultRamp;` |
| three row copies through casts | `self->rotation = g_identityMatrix;` |
| `(void)Fill(...)` | `Fill(...)` |
| `(u8*)self + 0x120`, `SetListLink(&list, 0x30)` | the field, or `offsetof(Type, member)` |
| `*(int*)&someFloat = 0` | `someFloat = 0.0f` |
| `x = x + 1`, sizes as `<< 2` | `++x`, `* sizeof(T)` |
| `int result = Test(); return result;` | `return Test();` |
| a declaration at the top, one use 40 lines later | declare at first use |
| `// read first, as the original loads it` | delete |
| `// tried X and Y: changes the code` | delete |
| `(Texture*)self->field1C4` | type and name the field: `Texture* texture` |

Notes:
- An old toolchain may have no `<stddef.h>`. Add `offsetof` to the common header under
  `#ifndef offsetof`, in the classic form `((uintptr)&((T*)0)->m)`; it folds to a constant.
- `*&self->x = v;` usually exists to keep a store ahead of the next load. Reading the next global
  through its owning struct (`g_clock.time` instead of an alias of the same address) often keeps
  the order with a plain store.
- A constant local that must stay gets a name for its role (`minUpward`, `maxBounce`, `reverse`),
  declared next to its one use.
- Two views of one object in a union (`yawCurve` and `Axis yaw`) are scaffolding: move every user
  to one view, then delete the other.

## 5. Structural: classes the compiler wrote

Hand-written lifetimes are the loudest decompilation tell:

```text
// decompiled                                     // production
Value* F(Value* ret, args...)                     Value F(args...)
    Value r; ValueInit(&r)                            Value r
    ...                                     ->        ...
    ValueCopy(ret, &r)                                return r
    ValueDestroy(&r, FLAG); return ret
```

- The four free functions become constructor, copy constructor, destructor and assignment
  operator. Map the compiler's mangled member symbols to the original addresses (wherever the
  project maps compiler-generated symbols).
- The destructor's in-charge flag tells you the shape. With old GCC, one value means a single object
  or member, another means an element of a local array destroyed in the compiler's reverse loop.
  A derived class cannot produce the single-object flag on array elements; a member can. Let that
  pick between `struct Node : Value` and `struct Node { Value value; ... }`.
- A count-down construction loop (`left = N-1; left != -1; left--`) is a local array: `Value pair[2];`.
- Pools: a class-specific `operator new(size_t, Pool*)` instead of placement new (placement new may
  add a null check the original lacks).
- A call through a table entry with a hand-adjusted `this`,
  `((Fn)vt->fn[n])((T*)((char*)p + vt->delta[n]), ...)`, is the compiler's own virtual call. A
  real polymorphic class usually reproduces both the vtable bytes and the call sequence. Some
  compilers place the vptr after the class's own fields, so a non-polymorphic base first puts it
  mid-object.
- **Cut over atomically.** Once the class has a constructor, every leftover hand call runs twice.
  Prove the recipe first in a scratch copy (header copies first on the include path), write it to
  a recipe file with per-file call counts, then convert every file in one coordinated change.

## 6. Leftovers

- Shared header fields typed `u8*`, `int[4]` or `void*` and cast at every use: give them the real
  type, then delete every cast (grep all users, in every version).
- Parameters typed `void*`, `u8*` or `int*` that callers cast: retype the definition. Inputs that
  are never written become `const`, which removes the casts on shared constants
  (`(Vector*)&kZeroVector`).
- Merge duplicate views of one record (several structs declared for the same record in different
  files): one struct, one name per field, a union only where two roles really share bytes.
- Data only one version has: a copy of a named global uses that name; data truly unique to that
  version gets the same naming scheme as version-only functions. Hand-pair data the tools cannot
  pair at its own address only; never let a pair anchor the data around it.
- Retry what agents reported as "had to stay" with fresh agents and the project's search tools. A
  surprising fraction of it gives way.
