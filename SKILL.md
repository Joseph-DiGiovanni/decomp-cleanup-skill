---
name: decomp-cleanup
description: Turn a matching game decompilation (source that rebuilds the original executable byte for byte) into code that reads like normal production source, while every function still matches. Use when the user says a decomp "looks like a decompilation" or like compiler golf, or asks to clean up, de-decompile, refactor, review or productionise matching source - restore classes, types and names, remove gotos, casts, magic numbers, constant-holding locals, view structs and matching notes, share helpers, split files and long functions, fold several game versions into one source, audit comments, or retry forms that never matched.
license: MIT
---

# Decompilation cleanup

A matching decompilation is correct but reads as machine output: address names, casts and byte offsets,
private "view" structs, `goto`s, locals called `one` and `zero`, 600-line functions, the same eight lines
in twelve files, comments about registers. Make it read like code a game team wrote **without changing a
byte of the build**. The build decides what is allowed; readers who have not seen the work decide
what is good.

## Rules

- **Only the full build is proof,** in every version of the game the source builds. An "exact" from one
  function, one object or an agent is a claim until the linked image matches.
- **A replacement must read better, not just differently.** A `goto` traded for a flag dance, or a clear
  passage for a helper with eight parameters, is a loss: restore the old form.
- **Plain source only.** No inline assembly, register pins, `volatile`, unions, casts or dead code added to
  force a match. Such a probe may prove a theory; it never lands.
- **Behavior stays, bugs included.** A proven defect of the original gets a `// Bug:` note.
- **Names come from what the program shows,** never from leaked or licensed material, pre-release builds
  or someone else's project. Read the contributor and agent rules first, and keep the comments they require.
- **No matching talk in the source.** Comments say what the code does in the game's terms. Where an odd
  form must stay: one neutral fact ("Unused.", "Both branches are the same.") or nothing. Never invent
  a purpose for it. What was tried goes in the report or the compiler notes.
- **New comments are where a cleanup does most harm.** Write whole sentences, true for every caller and case, and check each
  claim in the code it speaks of.
- **Do not move** definition order, struct layout, data or compiler flags without evidence.

## The basic move

Write the plain form, compile it for every version, compare the objects (`scripts/obj_compare.py`), and
keep it if they are the same and it reads better. For a whole class of forms: apply the rewrite
**everywhere at once**, compare all objects, and put back only the sites that changed. Most sites pass.
The few that do not are hard cases, with a cause worth finding once.

For one passage with several choices, do not try forms one after another. Write down the forms you want for each place and
compile **all combinations** with `scripts/try_forms.py`: hundreds take seconds, and forms that miss alone are often exact
together.

A form that fails today may pass after the next type, helper or declaration is fixed. Retry what was
given up after each such change, and treat "tried, does not match" notes as out of date.

## A few files, or a tree that is mostly clean

1. Choose: `scripts/artifact_scan.py --by-file 15`, `scripts/repeated_blocks.py`, then a cold reader for the shortlist
   (`references/review-rounds.md`). Counts miss names, shared locals and bad structure.
2. Read `references/idioms.md`, `references/hard-cases.md` and "Signatures" in `references/types.md`. Open the others only for what you
   meet: a compiler question, constants, helpers and long functions.
3. Do the small sure rewrites as one batch. Then take the worst passage: types and widths first, then helpers, then the odd lines that
   are left.
4. Have someone who did not write it judge the diff for what became worse, then finish as below.

## Order of work for a whole project

Each step makes the next cheaper. Naming and typing are one loop, run subject by subject.

| Step | Read |
|---|---|
| 1. Record a baseline from a fresh build. Count the traces: `scripts/artifact_scan.py`, `scripts/long_functions.py`. | `references/verification.md` |
| 2. C++: restore constructors, destructors and values returned from functions. They dissolve gotos, temporaries and casts that later steps would polish for nothing. | `references/lifetimes.md` |
| 3. Merge private views into the real types; type fields, parameters and method-table entries. | `references/types.md` |
| 4. Name things, with evidence; fix comments. | `references/naming.md` |
| 5. Fold other versions' copies into the shared source. | `references/versions.md` |
| 6. Give each shared constant and enum one owner; name numbers; size arrays. | `references/constants.md` |
| 7. Replace compiled shapes by written ones, in bulk. | `references/idioms.md` |
| 8. Share helpers, split long functions, sort gotos, cut files and headers by role; make the build relinkable. | `references/structure.md` |
| 9. Go back to what did not match, looking for causes. | `references/hard-cases.md`, `references/compiler-lessons.md` |
| 10. Review rounds with fresh readers; audit comments, names and bug notes. | `references/review-rounds.md` |

The user's example is one instance of a pattern: find all of them. Re-run the counts after each step
(`--since REV`) and read samples: they are hints, not a score.

## With several agents

Write one brief (`references/brief-template.md`) and keep task texts short. Early steps split by file
(`scripts/make_packages.py`), later ones by category, so that one agent sees every user of a pattern.
Give each shared header and constant one owner. Read `references/orchestration.md` before the first wave.
Agents compile and compare their own objects, and run the full check where each has a clone. The lead runs
the full builds after every merge, reads the reports critically and lands the work.

## Finishing

Run the lead's checklist in `references/verification.md` after the last edit. One logical change per
commit; the body says what was checked and what stayed odd, and is checked against its own diff.

Some forms stay: a constant local (named for its role), a `goto` to a shared exit or out of nested loops, a
macro where a function changes the code. Search for the cause first, then keep the plainest exact form.
A long function in clear steps is fine; so is a value whose meaning is said to be unknown.

Stop when fresh readers call no file unfinished, and each odd form left has a proven cause or a list of
what was tried. Tell the user what still reads poorly and why.

## Scripts

Run them in the project; `--help` has the options. Python 3 and git are all they need.

- `try_forms.py FILE FORMS --compile 'CMD {src} {obj}' --base OBJ [--diff OBJDUMP]`: compiles combinations of rewrites in every version and ranks
  them by distance.
- `obj_compare.py BASE NEW [--diff OBJDUMP]`: compares two objects or build folders by what the linker uses, and names the functions that
  changed.
- `artifact_scan.py [--since REV] [--samples N] [--by-file N] PATHS`: counts traces of decompilation.
- `repeated_blocks.py [--within] PATHS`: passages written out more than once.
- `long_functions.py [--since REV] PATHS`: functions over a length.
- `stale_names.py REV --source PATHS`: names the code lost that comments, docs and tables still use.
- `make_packages.py PATHS`: balanced file packages for agents.
