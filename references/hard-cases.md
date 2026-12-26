# Hard cases: forms that miss

More rewrites of the odd line fail again. Find out *why* the plain form misses: the cause is usually elsewhere (a
helper nearby, a value's type, an alignment, the order of the arms, a loop's size).

## Method

1. **Score the old notes again.** Search them by readable *and* address name. "Impossible" is often out of date, and
   a proof holds only for the types it was made with: look for the *pair* of changes nobody tried.
2. **Read the difference before the next form.** Of the nearest miss, take the first differing instructions:

   | What differs | Next |
   |---|---|
   | two neighboring instructions swapped | the order in which the source computes the halves of that statement |
   | an extra extension, or a missing one | a type's width: types.md, "Signatures" |
   | registers only | who else holds a value: one variable or two, value or reference, result or out-parameter. Around a literal in a loop: the loop pass's dump first |
   | stack offsets only | not a failure but a *candidate*: "Combining candidates" below |
   | a test, constant or copy too many | the helper's shape, below |

3. **Name the pass and the reason** from the compiler's dumps in one sentence: "the constant is hoisted, because the loop is six
   instructions too small". Prove it with a probe you will never land: an empty `asm`, an extra call, unused scalar locals (they
   move register numbers and add no instruction).
4. **Ask what the author would have written** with that property: a small helper with an early return, a struct by value, a
   constructor, an initializer, a `switch`, another type or declaration order. Copy functions of the same shape that are plain
   *and* exact.
5. **Widen what may change:** a shared header, a helper three lines up, a neighbor that looks fine, if every user stays exact. A file with a
   private twin of a shared helper: give the *shared* one the twin's form.
6. **Search with a purpose:** `scripts/try_forms.py`, below. Random permuter hits are nearly always tricks.
7. **Spread the cause** over the whole tree, and retry what was given up for lack of it.
8. **Stop with a reason:** a proven one, or the nearest form, its distance and the number tried. A distance that stays the same over
   a dozen forms says that the cause is in what they share, not in what you are changing. Record it in the compiler notes, not the source.

If nothing plain exists, improve what surrounds the oddity: name the label, flatten the code around the `goto` (an arm that ends in
`return` needs no `else`), or put the odd thing in one small, well named helper.

## Combining candidates

Rewrites that miss alone can be exact together, and trying them one by one rejects them all. In large functions this is the normal
case: each helper shifts a count or a register number that some later pass sorts by.

0. Convert **all** copies of a repeated passage before judging its distance: a variable the copies share makes each partial step look bad.
1. Write the forms *you want* as named places with alternatives, one independent choice each: how the value is made, how it is read, its
   type, each arm, each helper. Include the present text.
2. Compile each alone. Drop those that change the code itself; keep the exact ones and those that move only registers or stack offsets.
3. Search the product (thousands of forms take minutes). The best distance per alternative shows which choice matters.
4. No exact member: add candidates of another kind (a named operand, a value passed by reference, a helper more or less), chosen by
   what the dump says is needed, not more spellings of the same ones.
5. Of the exact members take the one that reads best, not the first.

**Put the value's type into the product.** Where a library has two spellings of a value (a scalar and a one-member struct, a raw register type and
a vector class), needless copies and temporaries named `rel`, `moved`, `spun` with one operation each stand for the wrong one. With the
right one they fold back into one expression. Then write the whole file in that notation.

## From symptom to likely cause

| What the source shows | Look for |
|---|---|
| a masked compare of a wide word over several fields, `(*(u64*)s & MASK) == 1` | `s->a == 1 && s->b == 0`: the compiler joins the tests if the *type* is aligned for the wide load. Give it that alignment |
| a call through a cast that drops its argument | the argument was passed. The move is left out while the register still holds the parameter, so no label lies between the function's entry and the call: reorder the arms (a `switch`) |
| `if (k != A) { if (k == B) .. } else ..` | a `switch`; try the cases in both orders |
| a dead store to an aggregate, beside a local with the same value | the aggregate *is* that local, reused later: read it and drop the other |
| a constant, stride or address that must sit in a local; byte arithmetic for `&a[i]` | the loop's instruction count against the hoisting limit, changed by a helper that copies too many or too few arguments |
| only spilled values' stack offsets differ, or two saved registers are swapped | a hash table sized by the instruction count, or ordered by symbol names. Read its size from the dump, compute which sizes give the order |
| the address of a local, computed again at each call | those calls sat in an inline helper. Held in one register: the function's own local |
| `&Fill(x, &frame)->row`, a helper returning its argument to be chained | an address taken early: name it before the statement, in one helper that builds the whole thing |
| a flat array holding unlike things | the same bytes in another shape: `[2][2]`, or a struct. Separate locals are rounded up one by one |
| a test noted "always true" | a helper with that test at its top, inlined where the caller knows the answer |
| a first value nothing reads | an inline's temporaries in a slot the local takes later. A dead *computation* was really written |
| an unused aggregate that sizes the frame | an inline helper's frame, a list-walk frame, or a missing local. For 1-4 bytes: an empty object with a destructor |
| a small struct copied before each call | a class with a copy constructor, passed by value |
| a `const` record copied to a local once | that local's initializer |
| stores in two ordered groups | a brace initializer with a union member |
| a packed doubleword-and-word copy | assignment of a word-aligned struct of exactly that size |
| the file's first store to a global is unaligned, later ones not | the global was declared before its type was complete |
| a pointer to a field beside plain uses of the object | a pointer to the object or array element |
| a value loaded again right after its store | a label stood there: the source really jumped; or a reference (below) |
| two equal arms, or registers swapped near a shared tail | write the tail in every arm, or once after the join |
| a copy kept beside a value that then changes, and read once much later | the same expression written again there: delete the copy, `total = keep` is `total -= w` |
| one register carries several unrelated values | one C variable, reused. Try to part each life by itself, not all or none |
| several oddities in one file's loops, all of one kind | a compiler option for that file (compiler-lessons.md) |

## What a helper changes (old GCC)

- An inline's frame is one block, freed as a whole. Its locals cannot fill separate holes in the caller's frame.
- `&local` passed to an inline is written at each use inside, where a plain call keeps it in a register.
- A literal that the function keeps in a register is loaded again in the helper.
- A true/false helper leaves its constant and its test behind, for integers too.
- A result is a second register where the original has one variable. `p = Read(s, n)` also gives `p` a new identity, and so another stack
  slot; `p = Alloc(n); Read(s, n, p);` leaves it alone. If a value-returning helper misses by a register, hand it the variable's address.
- A guarded macro made a function computes its arguments *before* the guard: do the arithmetic inside, `SwapRuns(a, bEnd, n)`.

**By value or by reference?** Look at how often the original reads the variable. Once: by value. Again after each store or call (common for a
variable whose address the function takes): `const T&`, or `T*&` for a cursor, whose advance stays with the caller. A reader stops at such a
parameter: it is worth it for a passage of several lines used in several places, not to wrap two plain lines. A local that a helper reads by
reference in a *loop* moves to memory: there it costs more than it saves.

What tends to be exact:
- helpers that do **one step**, with the guard as an early return;
- in a function whose loops share a counter, a helper for the loop's *body*, never for the loop;
- a list search that returns the *node*, leaving its loop by `break` to one `return n;`, where the original tests again after the loop. Where it
  jumps past that test, no helper matches: `goto` or a flag;
- a helper given a variable's value that **returns the new one from two `return`s**:
  `next = StateAfterTime(time, later, next)` for a repeated `if (..) next = ..;`
- a context struct whose constructor takes the object and reads the members itself;
- the block a `goto` enters, as a helper called at the label.

## Structured forms that compile like a goto (old GCC)

- An inline helper's early `return`: out of any number of loops, ahead of a cleanup the caller does once.
- One condition for tests that share an arm: `if (!(a ? b || c : d)) { .. } else { shared }`.
- `break` in `do { .. } while (test)` inside its own guard, where a `for` left early is rearranged.
- `break` out of a `switch`, with the skipped part in or after `default:`; a fall-through; one `goto` after the
  `switch` for one in each case.
- An equal tail written twice, merged at the place of the **last** copy. A second cleanup call is often *not* merged.
- A search with a flag that **is** the tested value, `found = a[i] == x;`, in a `do` loop, tested after it. Not a constant
  stored on the way out, not floats, not integer `>=` or `<=`.

Many exact forms read worse than the `goto`: a flag with a store that looks needless, a `switch` of one case around a whole
body, a loop twice as long. Keep the `goto`, name its label, and put the label at the outer level of its loop or function, not inside a nested
`if`. A label that stands *before* its jumps has no form with copied tails.
