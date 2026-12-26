# Verification

The **matching build** reproduces the original image at its addresses. The **plain build** links the same source freely
(structure.md, "A relinkable build"). Until the project has one, skip what names it.

| Check | Proves |
|---|---|
| the matching build's hash, every version | the image is the original's. The only proof of matching |
| the plain build's loaded bytes, before and after (`objcopy -O binary`, `cmp`) | nothing changed since the baseline. The whole file may differ (symbol sizes, debug data) |
| the plain build against the original, function by function, relocations aside | it is still the original's code. Size differences fail; exceptions come from a table with reasons |
| object comparison (`scripts/obj_compare.py`) | one change is neutral. Enough for comments, renames and idioms, with one full build per batch |
| cross-version checks | no version got worse |
| a syntax check with a modern compiler | portability; unused and mistyped things. Check the files only one version builds, too |
| **running** the plain build | layout: alignment and object boundaries fail only at run time |

- **Baseline** from a fresh build of the committed tree. If everything differs, rebuild the baseline before bisecting.
- A build that maps readable names back to addresses cannot see that a rename changed the code. Compare the build that uses the
  readable names.
- Two compiles may differ harmlessly in debug sections, temporary paths, counters of local statics and mangled names. Compare
  what the linker uses. A tool must fail when it cannot read its input: two empty files are "the same".
- A trial that did not change the text (a pattern that no longer matches) is an error, not a pass.
- A tool that compiles a *copy* of a file may take default flags, or another compiler, for a path it does not know. First check that the unchanged
  copy gives the project's object (`--base`).
- Read a check's whole summary. A `grep` for the good line hides the bad one.
- Do not mix objects of two toolchains in the final run.
- A "known" difference deserves a second look: it may be the checker's, or gone after a cleanup.

## Bisecting

- Which object: compare folders. Which change: put hunks or call sites back one at a time. If any one site is fine and all together
  are not, the cause is a count (table size, register pressure), not a site.
- Which pass: the earliest compiler dump that differs.

## The lead's checklist

1. Regenerate generated files.
2. Full matching build of every version from clean: exact hash.
3. Plain build of every version: loaded bytes, and the comparison with the original.
4. Cross-version, static and unit checks; tools that parse the source still run.
5. Tables that quote source lines still find them. `scripts/stale_names.py`: docs and comments name nothing that is gone.
6. Added lines: no trailing spaces, double blank lines or duplicate `#define`s. `git status`: no strays.
7. `scripts/artifact_scan.py --since`, `scripts/long_functions.py --since`: counts for the report.
8. Commit: one logical change (names, retypes and moves apart), a body with what each check printed and what stays odd. Check its
   claims against its diff, again after any history rewrite.

## Landing from another clone

Each a step of its own, finished before the next: full checklist on a committed, clean tree (each commit by itself if there are
several) → put it into the real repository → `git rev-parse HEAD^{tree}` equal in both → main checks again there → nothing else
changed (stashes, branches, nothing pushed) → delete the clones.
