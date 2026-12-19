---
name: decomp-cleanup
description: Turn a matching decompilation (source that rebuilds an original binary byte for byte) into code that reads like production source - readable names, real types and signatures, named constants and sizes, no constant-holding locals, cast copies, byte offsets, pointers held as integers or raw method-slot calls, no "as the original does" comments, real classes instead of hand-written lifetimes - while every function still matches. Covers the pass order, a metrics-first inventory, agent packages and category workstreams, a shared brief, verification per object, by full build and by a relinked build, rewrite search and reading the compiler's source when a clean form misses, and the failure modes of many agents on one tree. Use when the user says a decomp "looks like a decompilation", asks to clean up, de-decompile, productionise or refactor a matching decomp, or to remove magic numbers, redundant locals, casts, odd declarations or matching notes.
---

# Decompilation cleanup

A matching decompilation is correct but reads as machine output: address names, `one`/`zero`
locals, `*(T*)&x` copies, `(u8*)p + 0x120`, `obj->vtbl[31](obj, &msg)`, `s32 node = (s32)&list`,
`buf[24]` holding a 20-byte string, comments about registers and what was tried,
`InitValue(&v) ... DestroyValue(&v)` by hand. The job is to make it read like the code a team
wrote, **without changing one byte of the build**. The build is the oracle; everything else is
taste.

## Ground rules

- **The full build is the only proof.** A per-function or per-object "exact" from an agent is a
  claim; the linked image's hash is the fact. Run it before every commit and expect it to catch
  things the narrower checks missed. It will.
- **Two oracles when the project has two builds.** Many projects keep the matching build (the
  original's layout, addresses, link order) apart from a plain, freely relinked build of the same
  source. Check both: the matching build's hash, and the relinked build's *loaded bytes*
  (`objcopy -O binary` of each output, compared), not the whole file: symbol sizes and debug
  data legitimately change when an array loses its padding. See `references/verification.md`.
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
   patterns). Record the counts and re-run after each pass. The counts are heuristics: read a
   sample of hits. The user's example is one instance of a pattern: find all of them. A modern
   compiler's warnings are a second scanner (`-Wno-everything -Wunused-variable
   -Wunused-but-set-variable -Wself-assign`): unused locals are either frame-sizing leftovers or
   real debris.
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
3. **Write one shared brief** (`references/brief-template.md`) and keep task texts short: "read the
   brief; your package is X". Rules, exceptions and the verification recipe go in the brief.
4. **Split the work.** Early passes: file packages with `scripts/make_packages.py` (about
   1,500-3,000 lines each). Late passes: category workstreams ("every raw method-slot call",
   "every literal array size in these headers"), one agent per category, so one agent sees every
   user of a pattern. Give every shared constant or header one owner.
5. **Run waves** of agents and keep the machine busy but not swamped. Agents never run the full
   build, never commit, never restore files. If the original compiler runs slowly (under an
   emulator or a compatibility layer) and a byte-identical native build of it exists, agents and
   bisects use the native one; the lead's final checks use the original. See
   `references/orchestration.md`.
6. **When a clean form misses**, do not settle for the first failure: try a handful of plain
   variants, then the project's rewrite search or permuter, then read the compiler's source for
   the mechanism (`references/compiler-lessons.md`). A search that finds an exact plain form in a
   few dozen compiles is common; a structural reason no source form can match is also an answer.
7. **Read every report critically.** Send follow-ups for: "not tried"; "left because the header
   belongs to another agent" (route it to that owner, or do it once they finish); a new hack that
   reads worse than what it replaced; any regression blamed on someone else; claims that sound
   too good. Keep a `followups.md`.
8. **Verify as lead** (`references/verification.md`): regenerate generated files, full build of
   every version, relinked-build loaded bytes, cross-version checks, the project's static checks
   and unit tests, anchor tables that quote source lines, a whitespace and duplicate-define scan of
   changed files, and a scan for stray files. Fix a one-line breakage yourself; send anything
   larger back.
9. **Commit** one logical change per commit, with a prose body listing what was verified and what
   each check printed. Stage selectively so other people's work stays out.

## What usually stays (and is fine)

Some forms are what the compiler needs, and no rewrite finds another: a local that must hold a
constant (name it for its role, `minScale`, never `one`), an unused local or a copy never read
that sizes the stack frame, a `goto` to a shared tail or out of nested loops, an unaligned packed
view, a per-file declaration whose return type differs from the definition's because the call's
shape depends on it. Search hard first, then keep the plainest exact form, with at most one
neutral comment saying what it does, and list it in the report.

## Files

- `references/passes.md`: what each pass changes, with before/after patterns.
- `references/brief-template.md`: the shared brief agents read.
- `references/orchestration.md`: packages, workstreams, waves, ownership, follow-ups, failure modes.
- `references/verification.md`: the oracles, object comparison, and the lead's checks.
- `references/compiler-lessons.md`: matching levers, compiler mechanisms (old GCC, mostly
  general), and how to read the compiler's source for a reason.
- `scripts/artifact_scan.sh`: counts the decompilation artefacts.
- `scripts/make_packages.py`: splits source files into balanced agent packages.
- `scripts/obj_compare.sh`: compares two objects' code, data and relocations, ignoring what
  legitimately differs between compiles.
