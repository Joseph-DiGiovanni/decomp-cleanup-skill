# Review rounds

When the counts are low the code can still read as decompiled: long functions, copied passages, names and comments that
are nearly right. Readers who have never seen the project find that; counting does not.

**Choosing where to start in a tree that is mostly clean:** shortlist with `artifact_scan.py --by-file 15`, `repeated_blocks.py` and
`long_functions.py`, then give a cold reader about five files each and rework what they call `not yet`. Counts alone pick files with odd
but honest numbers.

| Step | Who | Output |
|---|---|---|
| 1. Cold review | fresh readers, a package each, read only | a verdict per file, concrete findings |
| 2. Shared helpers | a few fixers, one per theme; merged first | one helper per passage repeated across files |
| 3. Fixes per file | fixers, a package each | the findings, then their own reading for more |
| 4. Judges | fresh readers of the *diff* | what became worse or no better |
| 5. Skeptics | fresh readers | each new bug note confirmed, reworded or refuted |
| 6. Judge fixes | fixers | the lists, each item checked first |
| 7. Last verdict | fresh readers, no history | a verdict per file, a short list of sure corrections |

- Whoever wrote a change does not judge it. Fixers grade themselves too kindly.
- Merge and check between steps, and tag each state; the judges' diff is tag to tag.
- Fixes made after the last verdict have not been judged: say so.
- Verdicts: `production` (a professional would accept it), `minor` (a few named spots), `not yet` (still reads as
  decompiled, with the spots that decide it). Check that the tally counts every file.

## What judges reject

Give this list to fixers up front.

**Helpers:** more than about six parameters, or out-parameters that only pass the caller's locals; used once and
breaking up a clear passage; a duplicate of one that exists; two whose names differ by a letter; in a header where nobody
would look.

**Text** (most of what comes back, and nearly all of it from *new* comments): a fragment that does not say what it speaks of; a capacity
described as a limit that nothing checks; a comment that says more, or less, than the code does; a name true for one of two callers; parameters named by
synonyms; a local that holds something its name does not say.

**Forms:** `const float&` or `T*&` where a value is exact; a register packed or a value converted in two notations side by side; an integer
compared with a float without its cast; an assignment inside a condition; a macro that does not say it is one; twin
blocks no longer written alike; a cast, reference or statement order there only to match, where a reader must stop and
wonder.

## The truth audit

Comments written during decompilation are guesses that later work outdates. Follow every claim into the callees, callers and
tables it names; expect hundreds of corrections in a large tree. The usual faults:
- half true: the other branch, caller or failure case is missing;
- which side, sign, frame, unit (frames, seconds, ticks) or starting event;
- "returns whether it hit" where it returns whether the hit cost anything;
- an oddity given an invented purpose;
- "never read", "never called" shown only by a search for the name;
- true before the last refactor.

Say what is not known rather than guess. Merge types before the audit, or it checks text about to change. Evidence tables
and docs need it too (`scripts/stale_names.py`).

## Bug notes

Cleanup finds real defects of the shipped game: lists filled without a capacity check, a missing null test, a value from
the wrong place. A `// Bug:` note keeps the next reader from "fixing" one or taking it for a decompilation error.

- **Prove it:** read the function, its callees and *all* callers. Is the case reachable? Does something else bound it? Is the
  cause the reconstruction itself? A note that rests on a missing argument, a cast, a narrow type or a dead store is an artifact until a
  plain form has been searched for.
- **Have someone else try to refute it,** given the note and not the proof.
- One or two sentences: what is wrong and what follows in the game. Whether shipped data reaches it belongs in the report. One
  note per defect, where it happens. A wrong note is worse than none.
- After a refactor, check that the note still stands beside its code and is still true.

## Task texts

**Cold reader.** "You are a professional told *this is production code*. Read your files in full, with the headers and
callees you need; no reports, briefs or history. Known limits, not findings: the source must compile to fixed bytes, so some
gotos, repeated tests and macros stay, and long functions in clear steps are fine. Report 1, corrections: only what is provably
wrong or misleading: file:line, quote, proof in one sentence, the new text; few and certain. Report 2: a verdict per file and
the one or two spots that decide it."

**Judge.** "Read the whole diff beside the old text. List every place that became WORSE or no better for a reader who knows
nothing of byte matching: <the reject list>. For each: file:line, quote, what is wrong, the text you propose or *restore the
old*; most serious first, at most 30."

**Skeptic.** "Read function, callees and callers in full and try to REFUTE each note. For each: CONFIRMED, WRONG, or REWORD
with the new text, and the proof with file:line."

**Fixer.** "Check every item against the code before you apply it: judges are wrong too, and their forms are not exact until
compiled. Try the proposed form and one or two others; if none is exact, keep the old text. Report skipped items with the
reason."
