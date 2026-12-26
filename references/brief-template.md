# Shared brief

One file per pass that every agent reads. Task texts then say only "Read <brief>. Your package: ...".

```markdown
# <Pass> (shared by every agent)

<Repository>: a matching decompilation of <program>, <language>, built with <compiler>, versions <list>.
Read <contributor/agent rules> first. Every function must still compile to the original's bytes in every version;
the order of definitions never changes.

Goal: <one paragraph in the user's words, with the user's example>.

For every function of your package:
1. <artifact family, with two or three examples before -> after>
2. ...
N. Comments say what the code does in program terms: nothing about the binary, the compiler, matching or
   attempts, and no invented purpose. EXCEPTIONS that stay as they are: <listed by name>.

Known causes from earlier rounds: <cause -> form that works>.

Verify: before the first edit compile each file you will touch, and a few other includers of each header, to a
baseline (<compile command>). After the edits compare with <obj_compare command> and run <per-function check> in every
version. Known non-exact functions: <list>.

Rules:
- Plain source only (<what is forbidden>). Names only from what the code and data show (<forbidden sources>).
- A new form must read better than the old. These come back from review: <reject list of review-rounds.md>.
- Search combinations (<try_forms command>), not one form after another. Stop when the best distance no longer falls and
  another kind of candidate does not move it.
- Every new comment is a whole sentence, true for every caller, and checked.
- <shared tree: the edit tool only; re-read before each edit; no scripts over source files; no git checkout, stash or
  restore; no full build; no commit> or <own clone: finish with the full check good, one commit, a clean tree, renames
  listed as OLD=NEW>.
- Scratch files only under <a prefix of your own>, deleted at the end.
- Never wait for something nobody owes you. Blocked: message the lead and go on with the rest.

Report briefly: what changed per file; what stayed odd, the variants tried and what each changed; findings in other
owners' files; changed signatures; check output.
```

- List exceptions by name. "Keep required comments" is read as "keep comments".
- For a category, give the name-it / leave-it table and the patterns that find it, or agents either rename plain arithmetic
  or stop at the first file.
- A later pass points to the earlier brief and adds only what is new. Review roles use the texts in review-rounds.md.
