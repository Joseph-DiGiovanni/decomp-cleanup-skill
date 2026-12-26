# Types, views, signatures and declarations

Types do more than any other step: a right type removes casts at every use, often supplies the name, and
makes "impossible" plain forms match.

## Merge private views

Matching leaves a private struct in each file for the few fields that file touches. Make their removal a
pass of its own; hundreds are normal.

```text
struct TargetView { u8 pad[0x50]; int root; };          (deleted)
int Filter(TargetView* c)          ->     int Filter(Body* c)
```

- List every struct, union and enum defined in a source file. Each is a known type under another name, or
  belongs in a header, or is truly private. Match by offsets, size, who fills it and who receives it.
- One record can have seven views, and one view can stand for several classes: when it walks several lists,
  give each loop its own class.
- **Two views that disagree are evidence.** Independent names for the same bytes show which is wrong (a
  "point" that is a velocity). Settle it from the code, and merge before auditing comments.
- If the shared type copies too many bytes, the real type is its **prefix**: a 12-byte head as a type of its
  own replaces a packed cast copy.
- Size a record by what the *callee* touches: its copy width, capacity and last write. A view that is too
  short is hidden by a fixed layout and corrupts memory in a free one.
- A record padded at its tail to fill the frame is usually a plain record plus another missing local.

## Type each field from all its users

Collect every store and read before deciding; a modern compiler's syntax tree gives them at scale.

| The stores show | Type |
|---|---|
| one class | that class |
| several with a common base | the base; for a parameter, the least derived type whose fields the body reads |
| a kind chosen by a tag or callback | a union with one named member per kind: a real type, keep it |
| 0 or 1 only | a flag, even if declared `void* active` |
| a pointer with a tag bit | an integer, documented |
| a generic container or callback context | `void*`, with a line naming the kinds |

- Start where untyped values enter: one `void**` out-parameter or `void*` getter keeps every field
  behind it untyped. Then delete the casts, the local function typedefs and the views.
- Stop when users split between types, or when typing adds more casts than it removes. Say which.
- A union with two names for the *same* meaning is scaffolding. Try the single type; an arm used only for a
  null test or a cast is a leftover.
- Bytes nobody touches become `reserved`. A field written and never read stays, and says so.
- Words read through masks and shifts become bit-fields, usually with the same code.
- Retyping exposes wrong names, and a specific name exposes wrong types: follow both ways.

## Compiled access → typed access

| Before | After |
|---|---|
| `*(T*)((u8*)p + 0x120)`, `Link(&list, 0x30)` | the field; `offsetof(T, member)` |
| `*(Block16*)&a->ramp = *(Block16*)g_ramp`, copies word by word | both typed: `a->ramp = g_ramp` |
| `*(int*)&f = 0`, `{ 0x40C0000040800000 }` | `f = 0.0f`, `{ 4.0f, 6.0f }` (little-endian; on big-endian the high half comes first) |
| `s32 node = (s32)&list` | a typed pointer |
| `(u32)p - (u32)q` | `p - q` where the code then divides by the element size, else a difference of byte pointers |
| `(u32)p < (u32)q` | `p < q` |
| a register's fields cut out by shifts and masks | bit-fields, in a union with the whole word |
| `obj->vtbl[31](obj, &msg)` | a named, typed method: `obj->desc->receive(obj, &msg)`, or a virtual call |
| a hand-expanded list walk | the walk's own helpers |
| `*&x = v` | `x = v`; if it moves, read the *next* global through its owning struct |
| a store through a packed view | a plain store: see "declared before its type is complete" in compiler-lessons.md |
| a function address written as a number | the function: same bytes, and it survives a relink |

Keep a comparator's `const void*` casts, and stores through one pointer-sized integer typedef where the
pointer type changes the code.

## Signatures

- **A method declares the whole parameter list of its slot** (its entry in the method table), also the arguments it ignores. A forwarder that
  "lacks" one lost it in decompilation, because the register passed through. Compare all
  implementations and all calls, retype the slot, and the casts at tables and calls go.
- **Narrowing in the body means a narrow type.** `(s16)x` or `(u8)c` on every use of an `int` parameter, or shift pairs at the returns
  (`(n << 16) >> 16` is `return n;`, `(n << 17) >> 16` is `return n * 2;` of an `s16` function), become the type itself. The definition
  compiles the same either way, so the **callers** decide: if they gain extensions, the parameter was wide after all.
- Where integers and floats use separate registers, only the call sites show the order of parameters. A long parameter list of a real call
  is a fact of the call: grouping it into a struct is for inlined helpers only.
- Inputs never written are `const`, along the whole chain.
- A call through a differing local prototype: include the real header and see what moves; else change the
  *definition* to the type all callers can live with and repair the one caller that changes; else make an
  intended reinterpretation explicit at the call.

## Declarations

- One declaration per symbol, in its owner's header. Generate prototypes and `extern`s from the definitions,
  attributes included, and check them in CI. In C++ a prototype that disagrees is another overload, and
  calls bind to it silently.
- If the real header changes the code, keep the few local declarations on one central list with the reason,
  so nobody retries them blindly.
- Each file has one section of includes, externs and prototypes at its top. Matching leaves them between functions;
  gather them and delete duplicates.
- A label inside an object is a field: `g_settings.mode`, not a global at `g_settings + 0x40`. A table symbol may be
  `&items[-k]`, from an index that starts at `k`. A zero global nobody reads, before an aligned object, may
  be padding: delete it and build.
