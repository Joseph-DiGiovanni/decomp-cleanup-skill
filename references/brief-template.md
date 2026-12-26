# Shared brief template

Write this once per pass to a file every agent reads (for example `build/<pass>/brief.md`). Task
texts then say only "Read the brief. Package N: files or function ranges ...".

```markdown
# <Pass name> (shared by every agent of this pass)

Repository <path>: a matching decompilation of <program>, <language> built with <compiler>.
Read <contributor/agent rules file> first. Every function must still compile to the original's
bytes, and the order of function and data definitions never changes.

The goal: <one paragraph in the user's words, e.g. "the code must read like production code
written by a person, not like a decompilation">. For every function of your package (and the
other versions' own definitions of it, kept in step):

1. <artefact family 1, with the example the user gave and two or three more>
2. <artefact family 2> ...
N. Comments: remove every comment about the original binary, the compiler, matching, registers,
   stack frames, instruction order or what was tried. Comments say what the code does in
   program terms. Where an odd form has to stay, no excuse comment and no invented purpose: at most
   one neutral line that states the fact ("Unused.", "The result is not used.").
   EXCEPTIONS that stay exactly as they are: <every comment or construct the project rules
   require, listed by function name>.

Verification: record a baseline of your functions first (<per-function check command>, every
version). After each change, re-check every function the change can affect (grep the users of a
retyped field or parameter). Exact, or the same result as the baseline for the known non-exact
ones: <list>. For changes meant to leave the code unchanged (renames, retypes, named constants,
comments), compile each touched file to a baseline object before the first edit, with the fast
toolchain (<native compile command>), and after the edits compare code, data and relocations
(<obj_compare command>); a whole-object `cmp` is not enough where objects embed temporary paths.
Compile a few other includers of every header you change the same way.

Rules:
- Plain source only (<what is forbidden>). Names only from what the code does (<forbidden
  sources>). <naming conventions>.
- A new form must read better than the old one. These come back from review: <the reject list of
  review-rounds.md>.
- Other agents edit other parts of the same files at the same time: use only the edit tool,
  re-read the file right before every edit, change only your lines. NEVER rewrite a whole file,
  NEVER run sed or a script over a source file, NEVER git checkout/stash/restore. Never leave a
  copy of a source file under the source tree (tools that write variants put them under build/).
- Do NOT run the full build or the cross-version check; do NOT commit.
- At the end run: <generators and their checks, declaration checks, portability check, unit tests>
  (a transient failure from another agent's half-done edit: re-run before concluding).
- Report briefly: what changed per file, what had to stay odd (no excuses, just the list, the
  variants tried and what each changed), anything you found in other owners' files, signature
  changes (the lead regenerates prototypes), check outputs. Throwaway scripts and objects only
  under one prefix of your own (build/<yourname>/ or /tmp/<yourname>-*), deleted at the end.
- Questions that block you (moving a constant into another owner's header, whether a difference
  is acceptable): message the lead and keep working on the rest.
```

Tips:
- Name the user's motivating example explicitly; agents generalise from it.
- List exceptions by function, not by category. "Keep required comments" gets read as "keep
  comments".
- Say "try more than one clean form before keeping a local", or agents stop at the first mismatch.
- The template is for agents on one shared tree. With a clone per agent (orchestration.md), replace the
  edit-tool rules and "do NOT run the full build" by: work only in your clone; finish with the full
  check good, one commit and a clean tree; list every rename as `OLD=NEW` in one file.
- Give a budget: about 60 forms for what many readers will meet, 15 for a small thing, and stop when
  forms no longer get closer. Without one, an agent spends hours on a single line.
- Later briefs open with "what earlier rounds learned": the causes found, what judges sent back, and
  where the earlier reports are, so that no form is tried twice.
- For review roles (cold reader, judge, skeptic, fixer) use the texts in review-rounds.md.
- For later passes, point to the earlier brief ("its rules all apply") and add only the new
  workstream.
- For category workstreams, give a "name these / keep these" table (see passes.md, section 7) and
  the grep patterns that find the category; agents otherwise either over-name plain arithmetic or
  stop at the first file.
