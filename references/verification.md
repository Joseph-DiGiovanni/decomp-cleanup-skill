# Verification

## The oracles

| Check | What it proves | Notes |
|---|---|---|
| Matching build hash, every version | the image is the original's, byte for byte | the only proof for the matching build |
| Relinked build, loaded bytes | the plain build's code and data did not change | `objcopy -O binary OUT a.bin` before and after, `cmp`. The whole file differs legitimately (symbol sizes of arrays that lost their padding, debug data) |
| Per-object comparison | one file's change is code-neutral | sections and relocations, not the whole object (below) |
| Cross-version checks | no version got worse | count-based checks must not regress |
| Static checks and unit tests | headers agree with definitions, portability, names | regenerate generated files first |
| Running the relinked build | layout changes did not break the program | alignment the original layout gave by accident only fails at run time |

Record the baseline before the first edit (copy the outputs or their loaded bytes aside), from a
fresh build of the committed tree: the output directory may still hold a build of an abandoned
experiment, and a baseline taken from it reports every real change as "everything moved". When a
comparison fails wholesale, rebuild the baseline from HEAD before bisecting. After the change,
confirm the build actually ran: a failed build leaves the previous output in place, and comparing
it against the baseline passes. Look for the build's own success line.

A comparison tool must fail loudly when it cannot read its inputs (a cross tool not on `PATH`, an
unreadable object): one that treats a failed extraction as an empty section compares two empty
files and reports "same".

## Comparing objects

Two compiles of the same source can differ in bytes that do not matter: a temporary file path in
the debug section or the file symbol, function-local static name counters, and mangled names when a
signature changes. Compare what does matter:
- the code, data and read-only data sections, extracted with `objcopy -O binary -j SECTION`;
- the relocations as (offset, type) pairs, so a renamed symbol does not count but a moved or
  added reference does.

`scripts/obj_compare.sh BASE.o NEW.o` does this. When it reports a difference, disassemble both
with the address column and labels stripped and diff, to see which function moved; map an address
in a linked image back to a function through the link map.

## Two toolchains

When the original compiler runs slowly (under an emulator or a compatibility layer) and a native
build of the same compiler exists that produces the same objects, use the native one for every
quick check, bisect and search, and the original for the final pre-commit run. Build objects from
one toolchain must not be mixed into the final run: clean, then rebuild with the original.

## Bisecting a difference

- Which object: compile the changed files before and after, compare per object.
- Which change in a file: revert hunks one at a time, or substitute one call site at a time.
  When "any one site alone is fine but all of them are not", the cause is a count-dependent
  effect (hash-table sizes, register pressure), not a single site.
- Which pass: the compiler's dumps, earliest one that differs.

## Landing

1. Run the full checklist below in the integration clone, on a committed, clean tree.
2. When the work lands as several commits, check each intermediate state by itself in a clone of its own;
   generated status files must belong to that state.
3. Put the checked tree into the real repository. **Wait until that has finished.** Never start a check, a
   merge or a cleanup in the same step.
4. Compare tree hashes: `git rev-parse HEAD^{tree}` in both. Equal means that what landed is what was checked.
5. Repeat the main checks in the real repository: the hash of every version, clean builds, loaded bytes.
6. Check what was not to change: status clean, stashes and other branches as before, nothing pushed.
7. Check the commit text's claims against the two revisions (`scripts/long_functions.py --since REV`, a
   count of notes, a grep), not against the agents' reports.
8. Delete the clones, as a step of its own.

When a check fails after landing that passed before it, look at the order of your own steps first, then
compare the trees.

## The lead's checklist

1. Regenerate generated files (prototype headers, name headers).
2. Full matching build of every version: exact hash.
3. Relinked build of every version: loaded bytes identical to the baseline.
4. Cross-version check, static checks, unit tests, repository checks.
5. Tables that quote source lines (markers, anchors keyed on the text of a line) still find their
   lines; fix the rows whose quoted text changed. Docs, evidence tables and tools name nothing that
   is gone (`scripts/stale_names.py`), and the tools that read the source still run.
6. Whitespace scan of added lines (`git diff | grep -E '^\+.*[[:space:]]$'`; use POSIX classes,
   since some grep builds read `\t` inside brackets as a literal `t`), duplicate `#define`s compared
   against the previous revision, double blank lines left by deletions, `git status` for strays.
7. Re-run the artefact scan; report before and after counts.
8. Commit with a body listing each command and what it printed.
