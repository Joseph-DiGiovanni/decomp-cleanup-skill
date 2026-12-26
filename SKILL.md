---
name: decomp-cleanup
description: Turn a matching game decompilation (source that rebuilds the original executable byte for byte) into code that reads like production source - readable names, real types and signatures, named constants, short functions with clear steps, shared helpers, true comments, no constant-holding locals, cast copies, byte offsets, needless gotos or "as the original does" notes - while every function still matches. Covers the pass order, a metrics-first inventory, review rounds (cold readers, judges, skeptics), agent packages, clones and merging, a shared brief, verification and landing, finding out why a clean form misses, and the failure modes of many agents on one tree. Use when the user says a decomp "looks like a decompilation", asks to clean up, de-decompile, productionise, review or refactor a matching decomp, to split long functions, remove gotos, magic numbers, redundant locals, casts, odd declarations or matching notes, to check its comments and names, or to retry forms that earlier passes gave up on.
---

# Decompilation cleanup

A matching decompilation is correct but reads as machine output: address names, `one`/`zero`
locals, `*(T*)&x` copies, `(u8*)p + 0x120`, `obj->vtbl[31](obj, &msg)`, `s32 node = (s32)&list`,
600-line functions, the same eight lines in twelve files, comments about registers and what was
tried. The job is to make it read like the code a game team wrote, **without changing one byte of
the build**. The build is the oracle; everything else is taste, and taste is checked by readers who
have not seen the work.

## Ground rules

- **The full build is the only proof.** A per-function or per-object "exact" from an agent is a
  claim; the linked image's hash is the fact. Run it before every commit and expect it to catch
  things the narrower checks missed. It will.
- **Every version counts.** Where the source builds several versions of the game, a form is exact
  only when it is exact in all of them.
- **Two oracles when the project has two builds.** Many projects keep the matching build (the
  original's layout, addresses, link order) apart from a plain, freely relinked build of the same
  source. Check both: the matching build's hash, and the relinked build's *loaded bytes*
  (`objcopy -O binary` of each output, compared), not the whole file: symbol sizes and debug
  data legitimately change when an array loses its padding. See `references/verification.md`.
- **A replacement must read better, not just differently.** Exact and different is no success. A
  `goto` traded for a flag dance, or a clear passage traded for a helper of eight parameters, is a
  loss; restore the old form.
- **Never change** definition order, struct sizes, field offsets, data bytes, section placement,
  or a file's compiler flags without evidence. A string literal in place of an extern moves
  read-only data; a retyped global can change its alignment; hand-paired data between versions can
  shift its neighbours.
- **Plain source only.** No inline assembly, register pins, `volatile`, barriers, unions, casts,
  references or dead code added to force a match, beyond what the project's own rules allow. Read
  the project's contributor and agent rules first, and keep every comment they require.
- **Names come only from what the code does**: callers, data, strings the program prints, public
  documentation. Never from leaked or licensed SDKs, prototypes, or another project's work.
- **No matching narration, and no invented purpose.** Comments say what the code does in the
  game's terms. Where an odd form must stay, state the plain fact in one neutral line ("Unused.",
  "The result is not used.", "Both branches are the same.") or nothing. Never give it a reason the
  code does not show.
- **The original's bugs stay.** Behavior never changes; a proven defect gets a `// Bug:` note
  (`references/review-rounds.md`).

## Workflow

1. **Inventory with numbers, not impressions.** Run `scripts/artifact_scan.sh PATHS` (adapt its
   patterns) and `scripts/long_functions.py PATHS`. Record the counts and re-run after each pass.
   The counts are heuristics: read a sample of hits. The user's example is one instance of a
   pattern: find all of them. A modern compiler's warnings are a second scanner
   (`-Wno-everything -Wunused-variable -Wunused-but-set-variable -Wself-assign`): unused locals are
   either frame-sizing leftovers or real debris.
2. **Pick the pass.** Do them roughly in this order; each makes the next cheaper (details in
   `references/passes.md`):
   1. Naming (functions, globals, fields, constants) with evidence.
   2. Readability per function (control flow, local names, header comments).
   3. Consolidation across the tree (one name per value, shared headers for constants and enums).
   4. Production pass (redundant locals, casts, offsets, narration, dead stores).
   5. Structural (real classes: constructors, destructors, by-value returns, virtual classes).
   6. Leftovers (shared field types, parameter types, merged duplicate struct views, names of
      version-only data, the forms agents gave up on).
   7. Constants and sizes (magic numbers in bodies, literal array sizes, capacities, padding).
   8. Types and signatures (method slots, pointers held as integers, mistyped parameters,
      declarations that disagree with their definitions).
   9. Declarations, headers and files (one declaration per symbol, include what you use,
      file names and splits by role).
   10. A relinkable build, if the project wants one (layout out of the source; alignment the
       original layout gave by accident made explicit).
   11. Shared helpers and long functions (one helper per repeated passage, functions split along
       their real steps).
   12. Truth audit (every comment, name and bug note checked against the code it speaks of).
3. **Once the mechanical passes are done, switch to review rounds**
   (`references/review-rounds.md`). Counts stop finding things; fresh readers do not. Cold review of
   every file, shared helpers first, then fixes per file, then judges who look only for what became
   *worse*, skeptics who try to refute each new bug note, and a last cold verdict.
4. **Write one shared brief** (`references/brief-template.md`) and keep task texts short: "read the
   brief; your package is X". Rules, exceptions and the verification recipe go in the brief.
5. **Split the work.** Early passes: file packages with `scripts/make_packages.py` (about
   1,500-3,000 lines each). Late passes: category workstreams ("every raw method-slot call",
   "every literal array size in these headers"), one agent per category, so one agent sees every
   user of a pattern. Give every shared constant or header one owner.
6. **Run waves** of agents and keep the machine busy but not swamped. Work in one clone per agent
   when the full check takes minutes, or on a shared tree with strict edit rules when it does not;
   `references/orchestration.md` has both, and how to merge clones. If the original compiler runs
   slowly (under an emulator or a compatibility layer) and a byte-identical native build of it
   exists, agents and bisects use the native one; the lead's final checks use the original.
7. **When a clean form misses, look for the cause before trying more forms**
   (`references/hard-cases.md`). The odd line is usually the trace of something else: a helper
   nearby, a by-value parameter, a declaration's order, a loop's size. Find the pass that departs in
   the compiler's dumps, name the reason in one sentence, then choose forms that address it. A
   structural reason no source form can match is also an answer.
8. **Read every report critically.** Send follow-ups for: "not tried"; "left because the header
   belongs to another agent" (route it to that owner, or do it once they finish); a new hack that
   reads worse than what it replaced; any regression blamed on someone else; claims that sound
   too good. Keep a `followups.md`.
9. **Verify as lead** (`references/verification.md`): regenerate generated files, full build of
   every version, relinked-build loaded bytes, cross-version checks, the project's static checks
   and unit tests, anchor tables that quote source lines, docs that name things now gone
   (`scripts/stale_names.py`), a whitespace and duplicate-define scan, and a scan for stray files.
   Fix a one-line breakage yourself; send anything larger back.
10. **Land, then verify again in the real repository, then clean up: three separate steps.** One
    logical change per commit, with a prose body listing what was verified and what each check
    printed. Stage selectively so other people's work stays out.

## What usually stays (and is fine)

Some forms are what the compiler needs, and no rewrite finds another: a local that must hold a
constant (name it for its role, `minScale`, never `one`), a `goto` to a shared tail or out of nested
loops, an unaligned packed view, a macro where a function changes the code, a per-file declaration
whose return type differs from the definition's because the call's shape depends on it. Search hard
first, then keep the plainest exact form, with at most one neutral comment saying what it does, and
list it in the report.

Distrust this list too. Constant-holding locals, byte arithmetic, unused locals and tests that are
"always true" were each given up as permanent, and many went away once their cause was found somewhere
else in the function.

A long function in clear, commented steps is fine. So is a value the code does not explain, said to be
unexplained.

## When to stop

Another round of the same kind pays less each time. Stop when the last cold verdict has no file a
reader calls unfinished and each odd form left has a proven reason or a list of what was tried. Tell
the user plainly what still reads poorly, why, and which verdicts are older than the last fixes.

## Files

- `references/passes.md`: what each pass changes, with before/after patterns.
- `references/review-rounds.md`: cold readers, fixers, judges, skeptics; what judges reject; how to
  write and prove bug notes; brief texts for each role.
- `references/hard-cases.md`: a method for forms that earlier passes gave up on, and a table from
  symptom to likely cause.
- `references/brief-template.md`: the shared brief agents read.
- `references/orchestration.md`: packages, workstreams, waves, clones and merging, ownership,
  follow-ups, failure modes.
- `references/verification.md`: the oracles, object comparison, landing, and the lead's checks.
- `references/compiler-lessons.md`: matching levers, compiler mechanisms (old GCC, mostly
  general), and how to read the compiler's source for a reason.
- `scripts/artifact_scan.sh`: counts the decompilation artefacts.
- `scripts/long_functions.py`: lists functions over a line count, and compares two revisions.
- `scripts/stale_names.py`: finds identifiers the docs and tables still use that the source lost.
- `scripts/make_packages.py`: splits source files into balanced agent packages.
- `scripts/obj_compare.sh`: compares two objects' code, data and relocations, ignoring what
  legitimately differs between compiles.
