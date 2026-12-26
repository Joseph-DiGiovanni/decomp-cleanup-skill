# Review rounds

Once the artefact counts are low, the code can still read as decompiled: long functions, copied
passages, names and comments that are nearly right. Counting does not find that. Readers who have
never seen the project do.

## The round

| Step | Who | Output |
|---|---|---|
| 1. Cold review | fresh readers, a package each, read only | a verdict per file and concrete findings |
| 2. Shared helpers | a few fixers, one per theme | one helper per passage repeated across files |
| 3. Fixes per file | fixers, a package each | the findings applied, then their own reading for more |
| 4. Judges | fresh readers of the *diff* | what became worse or no better |
| 5. Skeptics | fresh readers | each new bug note confirmed, reworded or refuted |
| 6. Judge fixes | fixers | the lists applied, each item checked first |
| 7. Last cold verdict | fresh readers, no history | a verdict per file, a short list of sure corrections |
| 8. Last corrections | one or a few fixers | the corrections that hold |

- **Keep the roles apart.** Whoever wrote a change does not judge it, and a reader who has seen the
  earlier reports is no longer cold. Fixers' own verdicts run a grade too kind.
- **Shared helpers come before the per-file work,** and are merged first. Otherwise ten fixers each
  write their own version of the same helper.
- **Merge and check between steps,** so each step's readers see one consistent tree. Tag each state;
  the judges' diff is tag to tag.
- **Say which verdicts are stale.** Fixes made after the last cold verdict have not been judged.

## Verdicts

Use three grades and define them, or readers grade on mood:
- `production`: a professional would accept it as it is;
- `minor`: a few spots, each named;
- `not yet`: still reads as decompiled, with the one or two spots that decide it.

Tell readers the known limits, or they fill the report with them: the source must compile to fixed bytes
with an old compiler, so some gotos, repeated tests, unusual reuse of a local and macros in place of
functions are allowed when the comment is honest, and long functions in clear steps are fine.

Tally verdicts by hand or check the parser: a table row that spells a file without its extension is
easily dropped, and it may be the one `not yet`.

## What judges reject

Give this list to the fixers up front; it saves most of step 6.

**Helpers**
- more than about six parameters, or out-parameters that only pass the caller's locals around;
- used once and breaking up a passage that was clear, or wrapping a single call;
- a duplicate of one that exists (search first, in every header);
- two whose names differ by a letter or mean the same (`FreeSlot` beside `ReleaseSlot`);
- in a header where nobody would look, or in a header whose opening comment no longer covers it.

**Text**
- a comment that says more, or less, than the code does;
- a name that is true for one of two callers;
- parameters named with synonyms (`following` and `next`) that do not say which applies when;
- a local that now holds something its name does not say, to save another local.

**Forms**
- `const float&` or `const int&` parameters where a value is exact;
- an assignment inside a condition;
- a macro with nothing that says it is one, or that it evaluates an argument twice;
- twin blocks (left and right arm, read and write) that were written alike and no longer are;
- a reference, a cast or an order of statements that is there only to match and stands where a reader
  must stop and wonder.

A judge's proposal is not exact until compiled, and judges are wrong too. Fixers check every item
against the code, apply what is right in the judge's words or better ones, and give the reason for
what they skip.

## The truth audit

Comments written during decompilation are guesses that later work outdates. Audit them as a pass of
its own: follow every claim into the callees, callers and tables it names. The usual faults:
- half true: the other branch, the other caller or the failure case is missing;
- which side, which sign, which frame (local or world), which unit (frames, seconds, ticks);
- "returns whether it hit" where it returns whether the hit cost anything;
- an oddity given an invented purpose;
- a name taken from one use, for a thing used in several;
- text that was true before the last refactor.

Say what is not known ("nothing reads it", "its meaning is not known") rather than guess. Names that
say something false are renamed, with their evidence. A true but merely longer comment is no
improvement.

The evidence tables and the docs argue from the code as well, and need the same audit. Search all of
them for what each rename and refactor removed (`scripts/stale_names.py`).

## Bug notes

Cleanup finds real defects of the shipped game: lists filled without a capacity check, a missing test
for null, a time or a distance taken from the wrong place. They stay in the code, and a
`// Bug:` note keeps the next reader from "fixing" them by accident, or from taking them for a
decompilation error.

- **Prove it first.** Read the function, its callees and *all* its callers. Is the case reachable?
  Does something else bound the count? Could the real cause be the reconstruction (a buffer declared
  too short, a type too narrow, a cast in our own source)? Notes about writes past the end of an array
  have turned out to describe the source's own wrong type.
- **Then have someone else try to refute it.** Give the skeptic the notes, not the proofs. The answers
  are `CONFIRMED`, `WRONG` or `REWORD` with the exact text. Expect rewordings: too wide ("no silent
  sound starts" where only the repeating ones are held back), an incomplete list of cases, an effect
  that does not occur.
- **Word it in one or two sentences:** what is wrong and what follows in the game. Say so when it does no
  harm. Never "if a level ...": whether the game's data reaches the case belongs in the report.
- **One note per defect,** where it happens. A wrong note is worse than none.
- After a refactor, check that each note still stands beside its code and is still true: moving a
  local into a helper can make "keeps the value from last time" false in the source.

## Task texts

**Cold reader.** "You are a professional who has never seen the project and is told *this is
production code*. Read your files in full, with the headers and callees you need. Do not read reports,
briefs or history. Known limits, not findings: <list>. Report 1, corrections: only what is provably
wrong or plainly misleading: file:line, quote, proof in one sentence, the exact new text; few certain
items rather than many doubtful ones. Report 2: a verdict per file and the one or two spots that
decide it."

**Judge.** "Read the whole diff with the old text beside it. List every place that became WORSE or no
better for a reader who knows nothing of byte matching: <the reject list>. For each: file:line, quote,
what is wrong, the exact text you propose or *restore the old*; most serious first, at most 30."

**Skeptic.** "A wrong note is worse than none. Read function, callees and callers in full and try to
REFUTE each. For each: CONFIRMED, WRONG, or REWORD with the new text, and the proof with file:line. A
removed note: was it right to remove it?"

**Fixer.** "Judge the judge: check every item against the code before you apply it. Items that change
code: try the proposed form and one or two others; if none is exact, use the fallback or the old
text. Report skipped items with the reason."
