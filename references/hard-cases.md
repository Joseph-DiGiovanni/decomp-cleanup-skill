# Hard cases: forms that earlier passes gave up on

By the end, what is left was given up after many local rewrites of the odd line. More of the same
fails again. What works is finding out *why* the plain form misses, because the cause is usually
elsewhere.

## Method

1. **Read what was tried.** Collect the earlier reports and notes for the function, so nobody repeats
   their forms.
2. **Name the pass and the reason before trying anything.** Dump the compiler's passes for the present
   form and for the wanted one, find the first that differs, and write one sentence: "the constant is
   hoisted out of the inner loop, because that loop is six instructions too small".
3. **Ask what the author would have written.** The oddity is a trace of it: a small inline helper with
   an early return, a struct passed by value, a constructor, a struct that groups the locals, another
   kind of loop, another type for a field, parameter or return value, a declaration in another order.
   Look for functions of the same shape elsewhere in the tree that are plain *and* exact, and copy how
   they are written.
4. **Widen what may change.** The answer is often in a shared header, a helper used three lines up, or
   a neighbouring statement that looks fine. Allow such changes when every user stays exact and the new
   text is true and reads at least as well.
5. **Search with a purpose.** Combine independent choices in batches and search what the reason points
   to. A search result is a hint: rewrite it as plain code, and keep it only if it reads well.
6. **Propagate.** One cause found explains many sites. After the first wave, write the causes into the
   brief and send a second wave over the whole tree with them. It will solve things the first called
   impossible.
7. **Stop with a reason.** Either a proven one (pass and fact), or the nearest form, its distance and the
   number of forms tried. Record both where the project keeps its compiler notes.

If no plain form exists, improve what surrounds the oddity: a label that says where it goes, one line
on what the jump means in the game, or the odd thing moved into one small, well named helper so that
it stands in one place.

## From symptom to likely cause

| What the source shows | Look for |
|---|---|
| a constant, a stride or an address that matches only when held in a local; byte arithmetic where `&a[i]` is meant | the loop's instruction count against the hoisting limit. A helper used in the loop (or in the loop *inside* it) that makes too few or too many copies of its arguments moves the count across it |
| the plain form differs only in stack offsets of spilled values | a pass that sizes a hash table from the instruction count, so the order of the slots changed. Toggle neutral choices in *other* statements (a named argument, struct value or raw value) before giving up |
| a test noted "always true" or "never true" | a small helper with that test at its top, inlined where the caller already knows the answer |
| a first value of a local that nothing reads | an inline's own temporaries in the stack slot the local takes later. Delete the value and declare the local at its first real use. A dead *computation* is something else: it was really written |
| an unused struct local that sizes the frame | the same: an inline helper's frame. Try variants of the helpers the function calls |
| a small struct copied to a local just before each call | a class with its own copy constructor, passed by value: the caller makes the copy |
| a `const` record copied to a local once | that local's own initializer |
| the first store to a global written unaligned, later ones not | the global was declared before its type was complete |
| a run of stores or a loop over globals that nobody would write, before `main` | the compiler's static initializer: globals with constructors |
| a pointer to a field kept beside plain uses of the same object | a pointer to the object or array element instead |
| `const float&` that matches where a value does not | often real, when the original reads the value again after each store or call. If it only moves a literal past a null test, move the test to the caller |
| a value loaded again right after it was stored | a label stood there: the source really jumped |
| two equal arms, or an arm written twice | sometimes real. Two arms that met in the source show one shared statement ahead of them |
| masks and shifts on one word in many files | bit-fields |

## What a helper changes

Splitting a function is the most common wish and the most common miss. With an old compiler:

- **An inline's frame is one block.** Its locals cannot fill separate holes in the caller's frame, and
  nothing keeps its slot past the end of a block, an arm or an inlined body. The holes in the original's
  frame show which parts were blocks or helpers.
- **The address of a stack local** is written at each use inside an inlined body, where the original
  may keep it in a register. A part that takes `&local` several times then cannot be a helper.
- **A shared literal** (`0.0f`, `1.0f`) that the function keeps in a register is loaded again in the
  helper.
- **A true/false helper leaves its value behind** when the caller tests it after the paths meet,
  always so when the test inside compares floats.
- **A result is a second register** where the original has one variable throughout.

What tends to be exact:
- small helpers that do **one step** each, not half of the function;
- arguments passed **by value**, the way the project's other vector helpers do it;
- an **early return** for the guard, with the test at the helper's top;
- a helper that is given a variable's value and **returns the new one from two `return`s**
  (`next = StateAfterTime(time, later, now)`) for a repeated `if (...) next = ...;`;
- a **context struct with a constructor** that takes the object and reads its members inside, for five
  lines of filling before each search;
- the block a `goto` enters as a helper called at the label: the jump goes to one call;
- helpers **in pairs**: two can be inexact alone and exact together, so test the product of the
  choices.

## Gotos

Sort them first (`passes.md`, section 2). Structured forms that compile to the same jumps on old GCC:
- an inline helper's early `return`: out of any number of loops, ahead of a cleanup the caller does
  once;
- one condition for tests that share an arm, `if (!(a ? b || c : d)) { ... } else { shared }`;
- `break` in `do { ... } while (test)` inside its own guard, where a `for` left early is rearranged;
- `break` out of a `switch`, with the part to skip in or after `default:`; one `goto` after the
  `switch` for one in each case;
- an equal tail written twice, merged by the compiler, but only at the place of the **last** copy;
- a search that keeps its test in a flag, `found = a[i] == x;`, tested after the loop. The flag must be
  the tested value itself and not a constant stored on the way out.

Many exact forms without the `goto` read worse than it: a flag with a store that looks needless, a guard that
repeats the loop's test, a `switch` of one case around a whole body. Keep the `goto`, and name the
label for what happens there.
