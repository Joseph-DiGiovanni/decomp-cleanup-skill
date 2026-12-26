# Helpers, long functions, gotos, files, builds

## Shared helpers

The original's inline functions were expanded at every use, so the same few lines stand in many files: play a
sound at a place, turn toward a point, clamp, normalize.

- `scripts/repeated_blocks.py` lists passages written out more than once, `--within` one file or across the tree. Search by hand for one-line
  formulas (a distance from a plane) that a helper you have just made would name.
- Search for an existing helper first. Then add **one**, in the header where a reader would look, with a comment
  checked against the code. Use it wherever it is exact *and* reads better. Exact at fewer than two places:
  leave it out.
- Matching leaves many near-identical variants, one per site. Order them from plain to odd, try each at **every**
  site, keep the first exact one, delete those without callers. Repeat later: sites become convertible. Often
  the variant is the full helper with a test the caller's arguments fold away, or the *shared* helper has its
  statements in the wrong order.
- Values that travel together become a struct (a range's low and high, a stick's x and y), and inlined helpers take the struct.
- A helper that only passes the caller's locals back out, or needs a long comment for its parameters, is not worth it. Keep the lines.
- One macro or loop written per type (`swap(TYPE)`) is a template.
- A macro is the last resort. Its comment says that it is one and what it evaluates twice.

## Long functions

Split along the function's own steps, not at a line count.
- Good seams: the body of one `case`; one event's handling; "choose the clip", "spawn the effects"; a guard with its
  block; twin blocks for left and right.
- Bad seams: anything that hands five of the caller's locals over and back.
- First flatten what stays: early returns, flat `else if` chains, locals at their use.
- A long state machine, table or sequence in clear, commented steps may stay. So may a function whose phases share running counts: a
  comment per phase.

What makes a helper inexact, and the structured forms that compile like a `goto`: hard-cases.md.

## Gotos

In C++, a shared cleanup label is first a missing destructor (lifetimes.md). Otherwise a single shared exit, a
break out of nested loops, or a jump into a tail shared by several cases may stay, with a label that says what
happens there. Try several structured forms for the rest, and report what moved.

## Files

- A file holds one subject and is named for it. Do a rough split early if agents need ownership; do the final one
  after subjects are named, or it is done twice. Check file names after each naming wave.
- **Data limits where a cut is possible.** Proofs of a boundary (GNU-style toolchains): a static initializer ends its
  file; padding one file would not have; compiler vtables after a file's other read-only data; an unnamed literal
  read by two functions puts both in one file (unless the linker merges equal literals). Otherwise data gives a *range*: cut by role inside it.
- A cut also fails if what remains starts misaligned; two cuts may have to land together.
- Record ranges and proofs outside the source. A file's head comment says what the file is for.

## Headers

- One header per type or subject, named after the file that implements it. No header that holds every class of the
  game. Each compiles when included alone, in every version.
- Include what a file uses. After a split each part has the whole list: replace a header by its own includes
  (shows if its declarations are used), then remove it (shows if something arrives through it), and confirm with the
  original compiler, since an include can change code.

## A relinkable build

A plain build, linked freely, beside the matching one. It proves that the source is a program, not a
description of an image.

- Addresses, link-order tables, symbol aliases and anchors (rows that tie a place in a source file to something the
  matching build inserts there) move out of the source into the matching build's own folder. Find an anchor's place by the
  text of its line *and* the next: counts of braces break with every cleanup.
- **A fixed layout hides wrong object boundaries.** Look for globals sized "up to the next label", code that reaches the
  next label through the previous one, and aliases into the middle of objects. Define one object, with a union
  where systems take turns using the memory.
- **Accidental alignment becomes explicit** where a device needs it. Test by disturbing the layout: add an over-aligned
  object early, relink, check every aligned symbol. Do not copy alignment the hardware does not need.
- **Hunt addresses stored as numbers** (`artifact_scan.py --code-range`).
- Recompute what depends on the image, such as code checksums. Watch where the linker puts small common symbols
  against the stack and heap.
- Compare it with the *original* function by function, relocations aside, and **run it**: bytes do not show a lost alignment.
