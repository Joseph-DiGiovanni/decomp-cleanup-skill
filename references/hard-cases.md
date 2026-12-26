# Hard cases: forms that earlier passes gave up on

More rewrites of the odd line fail again. Find out *why* the plain form misses: the cause is usually elsewhere (a
helper nearby, a by-value parameter, a declaration's order, a loop's size, a type).

## Method

1. **Score the old notes again.** Constants, prototypes and helpers have changed since; "impossible" is often out of
   date. Read what was tried, so nobody repeats it.
2. **Name the pass and the reason.** Dump the compiler's passes for the present and the wanted form, find the first that
   differs, and write one sentence: "the constant is hoisted, because the loop is six instructions too small".
3. **Prove it with a probe** you will never land (an empty `asm`, an extra call, an unused local). Where the pass is
   arithmetic, compute which values would work before trying forms.
4. **Ask what the author would have written** with that property: a small inline helper with an early return, a struct by
   value, a constructor, a brace initializer, another loop, another type or declaration order. Copy functions of the same shape
   that are plain *and* exact.
5. **Widen what may change:** a shared header, a helper three lines up, a neighbor that looks fine, if every user stays exact.
6. **Search with a purpose** (compiler-lessons.md, "Rewrite search"). A hit is a clue: rewrite it as plain code or drop
   it. Random permuter hits are nearly always tricks.
7. **Spread the cause.** Put it in the brief and send a second wave over the whole tree.
8. **Stop with a reason:** a proven one, or the nearest form, its distance and the number tried. Record it in the compiler
   notes, not the source.

If nothing plain exists, improve what surrounds the oddity: a label that says where it goes, or one small, well named
helper that holds it.

## From symptom to likely cause

| What the source shows | Look for |
|---|---|
| a constant, stride or address that must sit in a local; byte arithmetic for `&a[i]` | the loop's instruction count against the hoisting limit, changed by a helper that copies too many or too few arguments |
| only the stack offsets of spilled values differ, or two saved registers are swapped | a hash table sized by the instruction count, or ordered by symbol names. Read its size from the dump, compute which sizes give the order, then find that many instructions anywhere |
| the address of a local, computed again at each call | those calls sat in an inline helper or method. Held in one register: the local is the function's own |
| a test noted "always true" | a helper with that test at its top, inlined where the caller knows the answer |
| a first value nothing reads | an inline's temporaries in a slot the local takes later. A dead *computation* was really written |
| an unused aggregate that sizes the frame | an inline helper's frame, a list-walk frame, or a missing local. For 1-4 bytes: an empty object with a destructor |
| a small struct copied before each call | a class with a copy constructor, passed by value |
| a `const` record copied to a local once | that local's initializer |
| stores in two ordered groups | a brace initializer with a union member |
| a packed doubleword-and-word copy | assignment of a word-aligned struct of exactly that size |
| the file's first store to a global is unaligned, later ones not | the global was declared before its type was complete |
| a pointer to a field beside plain uses of the object | a pointer to the object or array element |
| a value loaded again right after its store | a label stood there: the source really jumped |
| two equal arms, or registers swapped near a shared tail | write the tail in every arm, or once after the join: repeated tails count until late passes merge them |
| one register carries several unrelated values | one C variable, reused |
| `const float&` that matches where a value does not | real if the original reads the value again after each store; else move the caller's test |
| several per-file oddities in loops, all of one kind | a compiler option for that file (compiler-lessons.md) |

## What a helper changes (old GCC)

- An inline's frame is one block, freed as a whole. Its locals cannot fill separate holes in the caller's frame.
- `&local` passed to an inline is written at each use inside, where a plain call keeps it in a register.
- A literal that the function keeps in a register is loaded again in the helper.
- A true/false helper leaves its constant and its test behind, for integers too.
- A result is a second register where the original has one variable throughout.
- A member read inside a helper is read once per call; the original may read it once before a loop.

What tends to be exact:
- helpers that do **one step**, with arguments **by value** and the guard as an early return;
- a helper given a variable's value that **returns the new one from two `return`s**:
  `next = StateAfterTime(time, later, next)` for a repeated `if (..) next = ..;`
- a context struct whose constructor takes the object and reads the members itself;
- the block a `goto` enters, as a helper called at the label;
- two helpers together that are each inexact alone: test the product of the choices.

## Structured forms that compile like a goto (old GCC)

- An inline helper's early `return`: out of any number of loops, ahead of a cleanup the caller does once.
- One condition for tests that share an arm: `if (!(a ? b || c : d)) { .. } else { shared }`.
- `break` in `do { .. } while (test)` inside its own guard, where a `for` left early is rearranged.
- `break` out of a `switch`, with the skipped part in or after `default:`; a fall-through; one `goto` after the
  `switch` for one in each case.
- An equal tail written twice, merged at the place of the **last** copy. A second cleanup is often *not* merged.
- A search with a flag that **is** the tested value, `found = a[i] == x;`, in a `do` loop, tested after it. Not a constant
  stored on the way out, not floats, not integer `>=` or `<=`.

Many exact forms read worse than the `goto`: a flag with a store that looks needless, a `switch` of one case around a whole
body, a guard that repeats the loop's test. Keep the `goto` and name its label.
