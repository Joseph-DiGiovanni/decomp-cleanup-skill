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
- Read related files together as one subject (the player, the enemies, the vehicles, the drawing code)
  in a second naming pass. Only then does it show that one idea has three names, or that one name
  covers two ideas.
- Rename whole words by script from one `OLD=NEW` list, over source, tables, docs and generated files at
  once. Rename by hand where the word is also used for something else (`arg`, `time`, `state`).
- Name what a thing *is for* where the code shows it (`landEffect`), not its mechanism (`effectGroup2`).
  Handlers and wrappers follow one scheme across the tree.
- Ids of level or asset data get enumerators named from what the code does with what they find. An id
  whose find nothing reads stays a number.

## 2. Readability per function

- Header comment: what the function does in program terms (what the user sees, what the data
  is), not how it compiles.
- Locals named for their role; one variable per meaning (an `x2` reused for unrelated values goes).
- Control flow as a person writes it (early returns, `switch`, `for` loops) wherever it matches.
- `goto`: sort each one. A single shared exit or cleanup label, a break out of nested loops, or
  a jump into a shared tail of several cases is idiomatic C and may stay. The rest are worth
  several structured variants each (an early return, a loop with `break`/`continue`, a small
  `static inline` helper for the shared tail, a flag); expect most of the non-idiomatic ones to
  resist, and report each with the variants tried and what moved.

## 3. Consolidation

- One name per value across the tree: recurring magic numbers (unit conversions, flag bits, type
  ids, event codes, hardware register addresses) move to shared headers, one enum or constant block
  per family.
- Duplicate local definitions of the same struct or constant block in several files collapse into
  one header.
- Constants that are equal only by chance stay apart. The test is whether changing one must change the
  other.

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

The compiler's static initializer written out by hand (a function that runs before `main` and fills
globals) becomes globals with constructors.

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
- One word read through many masks and bit numbers becomes named bit-fields, usually with the same
  code; a union over it goes at the same time.
- Retry what agents reported as "had to stay" with fresh agents and the project's search tools. A
  surprising fraction of it gives way, most of it once the cause is looked for first (`hard-cases.md`).

## 7. Constants and sizes

Magic numbers survive every earlier pass because each one looks harmless alone.

**In function bodies.** Name what the code shows the meaning of; leave plain arithmetic.

| Name it | Leave it |
|---|---|
| ids, kinds, states, modes, message and event numbers compared, switched on, stored or passed (one enum per family; extend an existing enum before adding a parallel one) | 0, 1, 2, -1; halving, doubling, rounding `(n + 3) & ~3`, `* 100` percent |
| hardware or coprocessor memory addresses and layout offsets the code writes repeatedly | byte masks `0xFF`, color channel math, the 4 of an xyzw loop |
| a tuning value used in several places | a tuning value used once (a speed, a range, a time) |
| buffer and packet sizes; `n * 12` allocating 12-byte records → `n * sizeof(T)` | argument counts that sit beside the list they count |
| float bit patterns written as hex (`{ 0x40C0000040800000 }`) → the floats (see below) | values whose meaning the code does not show: list them |

- **Float bit patterns.** A global initialized with hex because its type is an integer or opaque
  block: give the type (or a union inside it) a first member of the real shape, since aggregate
  initialization fills the first member: `union { struct { float low, high; } pair; u64 v; }` and
  `{ { { 4.0f, 6.0f } } }`. Every other use keeps reading `.v`.
- **Shared values found per file.** Two files each defining the same constant under different
  names (a sound level, a texel size, a default priority): one definition in the owner's header,
  each file's role name defined as it if the role name reads better at the use.
- **Decimal for counts and sizes, hex for masks, flags, addresses and register fields.**

**Array sizes of definitions with initializers.** `T table[16] = { ...16 elements... }` and
`char msg[24] = "20 bytes long......"` become `[]`. Rules learned the hard way:
- Only when the count equals the elements given, or (for a char array) the string's size or that
  size rounded up to the compiler's own alignment of char arrays (often a word or doubleword); a
  larger declared size holds real trailing zeros.
- Many padded-looking sizes are alignment the compiler adds anyway: the object after an 11-entry
  `u16` array starts at the next aligned address either way. When every such object in a file
  turns out to be aligned by the compiler, padding structs written around records to fake that
  gap (`struct Slot { Record rec; u8 reserved[4]; }`) go too.
- Keep the literal where a function counts the array (`sizeof`/`ARRAY_COUNT`) before its
  definition: the declaration is incomplete there and the count does not compile.
- A tool that drops sizes in bulk must be followed by a full compile: an old compiler can crash on
  an incomplete-array `extern` in some expression shapes. Restore those few by name.
- Generated prototype headers follow (`extern T table[];`), and any table that quotes source lines
  (markers, anchors) must be updated.

**Capacities of struct array fields.** `s32 ids[16]; Member* members[16];` share one named
capacity next to the struct, `#define SQUAD_MEMBER_CAPACITY 16`, and every loop, limit check,
clamp and local copy about those arrays uses it. Conventions: `<OWNER>_<THING>_CAPACITY` for
room for up to N, `_COUNT` for exactly N; reuse an existing count only when the meaning (not just
the value) is the same; where a `.cpp` file already has a private constant for the count, move it
to the header instead of adding a second name. Leave padding and reserved blocks, hardware and
file layouts, xyz/xyzw/rgba/matrix/pair dimensions, and sizes whose meaning the code does not show
(say why in the report; an array of 5 whose adder stops at 4 is evidence that one name would lie).

**Loop bounds: an enum count, not `ARRAY_COUNT`.** `sizeof` is unsigned, so `i < ARRAY_COUNT(a)`
with a signed `i` turns a signed compare into an unsigned one and changes the code. Use the named
count (an `int` constant) in compares; `ARRAY_COUNT` is fine as an argument or in a size.

**Padding fields.** Explicit `u8 pad[N]` members that only restate the compiler's own alignment
padding can go (the struct's size assertion proves it). Keep a base class's trailing padding if a
port's ABI may reuse tail padding of a base for derived members (Itanium C++ ABI does): the size
check fails on a modern compiler without it. Alignment the hardware needs belongs on the type
(`__attribute__((aligned(N)))`), not in pad members.

## 8. Types and signatures

- **Raw method-slot calls.** `obj->vtbl[31](obj, &msg)`, `methods[SLOT](o, ...)` and a
  hand-written C++ vtable call with its `this` delta become calls through named, typed method
  fields (`listener->desc->receiveMessage(listener, &msg)`) or a real virtual call. Work out the
  slot from the descriptor layout, then fix the types of the fields involved to the real object
  type the code shows (a "listener" struct that only exists to hold a vtable pointer goes). A real
  virtual call can move gcse's hash-table size and shift stack slots elsewhere in the function; a
  small companion change in the same body (a typed local back to a raw one, or the reverse) can
  bring it back.
- **Mistyped parameters.** A parameter declared `void* activator` or `u8* on` that the body only
  tests for zero and callers pass 0 or 1 is a flag: `int active`. Same register, same code. When a
  family of handlers shares a slot, retype the slot's function type to the real parameter list
  and every handler with it, and the local "hook" typedef and casts at the call disappear.
- **Pointers held as integers.** `s32 node = (s32)&list`, `*(s32*)&self->head`, `(u8*)p + 12`
  that is a field, `(u32)p - (u32)q`: type them. Hand-expanded list walks usually have a helper
  elsewhere in the tree (search before writing one). Out-parameters that store addresses into
  packets or tables get a named typedef for what they point at (`typedef void* PacketAddress;` and a
  `PacketAddress** out` parameter rather than `void***`). Fix-up helpers that move a pointer by an
  offset become templates on `T**`, so callers pass `&x->field` without casts. Keep comparators'
  `const void*` casts (standard C) and the few indexed reads whose plain index swaps an
  instruction's operands.
- **Constructor-zeroed structs.** A local struct cleared by a memset-style call in its constructor
  may need to keep that constructor: clearing it with the same call right after the declaration
  can change the frame layout.
- **Cast copies of two adjacent fields** (`*(u64*)&a.x = *(u64*)&b.x`) become a struct member of
  the pair type and a plain assignment, when both sides can carry it.
- **`*&x = v` stores.** First try a plain store; if the schedule moves, a reference local
  (`T& r = x; r = v;`) often keeps it and reads less oddly.
- **Declarations that disagree with their definitions** (a file declaring another file's function
  itself, with another return type, because the call compiles differently): try in order
  1. include the real header and see what moves;
  2. change the *definition* to the type every caller can live with (a 16-bit reader returning
     `int`, as its 8-bit sibling already does), then fix the one or two callers that change with a
     search of plain rewrites (a `const` local is a frequent winner);
  3. make an intended reinterpretation explicit with a union at the call (`union { u64 u; double
     d; } x; x.u = F(...); G(x.d);`), which often compiles the same as the lying declaration.
  When none matches, check the compiler for a structural reason (a function declared as returning
  a value always produces a call-with-result; see compiler-lessons) before giving up, and keep the
  local declaration with one line saying what it changes.

## 9. Declarations, headers and files

- **One declaration per symbol, in its owner's header.** Generate per-file prototype headers from
  the definitions (a tool that rewrites them and a check that they agree), and have every file
  include them instead of declaring other files' functions. Then delete prototypes a file repeats
  for its own functions; `noreturn`, `constructor` and similar attributes are the exception, since
  a declaration carrying the attribute changes code.
- **A header can change code by being included.** Adding a large header to a file can move a
  function (the compiler sizes some hash tables by declaration counts). Where including the real
  header changes the bytes, keep the few local prototypes and say nothing more.
- **Dead declarations** (an `extern void F(void*)` whose definition takes `T*` is another C++
  overload that nothing defines) go.
- **Include what each file uses**, not what reaches it transitively; drop includes nothing uses.
- **Files named by role.** Placeholder file names (`object_set.cpp`, `state2.cpp`) are renamed for
  what they hold, and a file that holds several roles is split along function boundaries the
  original's layout allows. The order and the alignment of the *data* decide where a cut is possible,
  in every version. Neighbours that hold halves of one subject are joined.
- **One header per type or subject,** named after the file that implements it. A header that holds every
  character, vehicle and machine of the game makes every file read all of them. Declarations only move.
- **Every header compiles when included alone,** in every version. Test it with a loop over the headers.
- **Declaration order can be real.** Old compilers lay zeroed globals out in the order of their first
  declaration, and treat a global declared ahead of its complete type differently
  (compiler-lessons.md). A generated prototype header must leave such globals to the header that
  declares them on purpose.

## 10. A relinkable build

If the project wants a plain build (a makefile that compiles the source and links it freely)
beside the matching one:
- Move the original's layout (addresses, link-order tables, section anchors, symbol aliases for
  matching) out of the source into the matching build's own directory; the source keeps only what
  a programmer would write.
- **Alignment the original's fixed layout gave by accident must become explicit.** A buffer a
  device writes by DMA that happened to sit on a 64-byte boundary in the original stops being
  aligned when linked freely, and the program fails only at run time. Run the relinked build (an
  emulator is enough) after layout changes, and put `aligned(N)` on the types that need it.
- **Self-checks.** A program that checksums its own code must have the checksums recomputed for the
  relinked image.
- **Compare loaded bytes, not files**, between the relinked build before and after a change.

## 11. Shared helpers and long functions

**Shared helpers.** The original's inline functions were expanded at every use, so the same few lines
stand in many files: play a sound at a place, hit the player, stop an animation, push an object back, turn
toward a point, normalize or measure a vector, clamp, blend two colors.
- Search for an existing helper first. Then add **one**, in the header where a reader would look, with a
  comment checked against the code.
- Use it wherever it is exact *and* reads better; leave the other copies as they are. A helper that is
  exact at fewer than two places is not made.
- A macro is the last resort, for passages where an inline function changes the code. Say that it is one
  and which arguments it evaluates more than once.
- Math helpers belong together (vectors, scalars, ranges, angles, colors). Two helpers that differ only in
  how they compile need a comment naming the one to use where either will do.
- Two loose fields that always travel together become a struct (a low and a high end, a stick's x, y and
  magnitude, a hit's object and point), and the helpers take the struct.

**Long functions.** Split along the function's own steps, not at a line count.
- Good seams: the body of one `case`; one event's handling; "choose the clip", "spawn the effects"; a
  guard with its block; twin blocks for left and right.
- Bad seams: anything that hands five of the caller's locals over and back.
- First flatten what stays: early returns, a flat `if / else if` chain, locals declared at their use.
- A long function in clear commented steps, a state machine or a table may stay. `hard-cases.md` says
  what makes a helper inexact.

## 12. Truth audit

Check every comment, name and bug note against the code it speaks of. `review-rounds.md` has the usual
faults, how bug notes are proven and worded, and who should check them.
