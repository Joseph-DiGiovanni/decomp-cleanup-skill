---
name: decomp-cleanup
description: Turn a matching decompilation (source that rebuilds an original binary byte for byte) into code that reads like the original production source - readable names, real types, no constant-holding locals, no cast copies or byte offsets, no "as the original does" comments, real classes instead of hand-written constructor/destructor calls - while every function still matches. Covers the pass order, a metrics-first inventory, splitting the tree into agent packages, a shared brief, verification per function and by full build, and the failure modes of running many agents on one tree. Use when the user says a decomp "looks like a decompilation", asks to clean up, de-decompile, productionise, refactor or rename a matching decomp, or to remove redundant locals, casts or matching notes across a codebase.
---

# Decompilation cleanup

A matching decompilation is correct but reads as machine output: address names, `one`/`zero`
locals, `*(T*)&x` copies, `(u8*)p + 0x120`, comments about registers and what was tried,
`InitValue(&v) ... DestroyValue(&v)` by hand. The job is to make it read like the code a team
wrote, **without changing one byte of the build**. The build is the oracle; everything else is
taste.

## Ground rules

- **The full build is the only proof.** A per-function "exact" from an agent is a claim; the
  linked image's hash is the fact. Run it before every commit and expect it to catch things the
  per-function checks missed. It will.
- **Never change** definition order, struct sizes, field offsets, data bytes, section placement,
  or a file's compiler flags without evidence. A string literal in place of an extern moves
  read-only data; a retyped global can change its alignment; hand-paired data between versions can
  shift its neighbours.
- **Plain source only.** No inline assembly, register pins, `volatile`, barriers or dead code added
  to force a match, beyond what the project's own rules allow. Read the project's contributor and
  agent rules first, and keep every comment they require.
- **Names come only from what the code does**: callers, data, strings the program prints, public
  documentation. Never from leaked or licensed SDKs, prototypes, or another project's work.
- **No matching narration.** Comments say what the code does in program terms. Where an odd form
  must stay, it stays without an excuse comment (at most one neutral line of what it does).

## Workflow

1. **Inventory with numbers, not impressions.** Run `scripts/artifact_scan.sh PATHS` (adapt its
   patterns): narration comments, constant-holding locals, `(void)` casts, cast copies, byte-offset
   arithmetic, address names in code, offset-named fields, placeholder constants, hand-written
   lifetimes. Record the counts and re-run after each pass. The counts are heuristics (a comment
   citing the original as evidence for where a file starts is legitimate): read a sample of hits.
   The user's example is one instance of a pattern: find all of them.
2. **Pick the pass.** Do them in this order; each makes the next cheaper (details in
   `references/passes.md`):
   1. Naming (functions, globals, fields, constants) with evidence.
   2. Readability per function (control flow, local names, header comments).
   3. Consolidation across the tree (one name per value, shared headers for constants and enums).
   4. Production pass (redundant locals, casts, offsets, narration, dead stores).
   5. Structural (real classes: constructors, destructors, by-value returns, virtual classes).
   6. Leftovers (shared field types, parameter types, merged duplicate struct views, names of
      version-only data, the forms agents gave up on).
3. **Write one shared brief** (`references/brief-template.md`) and keep task texts short: "read the
   brief; your package is X". Rules, exceptions and the verification recipe go in the brief.
4. **Split into packages** with `scripts/make_packages.py`: about 1,500-3,000 lines each. Big files
   split by function range, with one "top owner" for the file's includes and declarations; small
   files are bin-packed. Include files no earlier pass covered: a file where your function detector
   finds nothing is often a data-only or C file that was silently skipped.
5. **Run waves** of 8-14 agents and keep the machine busy but not swamped (per-function compiles
   dominate). Agents never run the full build, never commit, never restore files. See
   `references/orchestration.md`.
6. **Read every report critically.** Send follow-ups for: "not tried"; "left because the header
   belongs to another agent" (route it to that owner, or do it once they finish); a new hack that
   reads worse than what it replaced; any regression blamed on someone else; claims that sound
   too good. Keep a `followups.md`.
7. **Verify as lead**: full build of every version, cross-version checks, the project's static
   checks and unit tests, a whitespace and duplicate-define scan of changed files, and a scan for
   stray files (`git status --short | grep '^??'`). Fix a one-line breakage yourself; send anything
   larger back.
8. **Commit** one logical change per commit, with a prose body listing what was verified and what
   each check printed. Stage selectively so other people's work stays out.

## What usually stays (and is fine)

Some forms are what the compiler needs, and no rewrite finds another: a local that must hold a
constant (name it for its role, `minScale`, never `one`), a copy never read that sizes the
stack frame, a `goto` to a shared tail, an unaligned packed view. Search hard first (hand variants,
statement order, scoping, the project's permuter or rewrite search), then keep the plainest exact
form without comment. `references/compiler-lessons.md` lists the levers that worked on an old GCC.

## Files

- `references/passes.md`: what each pass changes, with before/after patterns.
- `references/brief-template.md`: the shared brief agents read.
- `references/orchestration.md`: packages, waves, ownership, follow-ups, failure modes.
- `references/compiler-lessons.md`: matching levers and traps (old GCC, mostly general).
- `scripts/artifact_scan.sh`: counts the decompilation artefacts.
- `scripts/make_packages.py`: splits source files into balanced agent packages.
