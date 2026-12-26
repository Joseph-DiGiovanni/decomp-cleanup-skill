# Names and comments

## Finding a name

- **Name what a thing is for, as the player or programmer sees it,** not its mechanism: `CameraZone`, not
  `OnOffObject`; `StartCameraShake`, not `RecordTimestamp`; `landEffect`, not `effectGroup2`.
- Start from facts the program proves (strings, limits, button codes, counts that agree with public
  documentation) and spread outward.
- Read the other side. A setter that stores a time is named by its *reader*; a stub or override by what callers do
  with the result; an unknown field by the loader, the property table, or another struct over the same bytes.
- **The game's own data is evidence.** Where code shows only behavior, write a strict reader for the shipped
  files (it must end exactly at each file's end) and list where each type is placed, how often, and under which
  label. Do this before a tree-wide rename: behavior alone gives confident wrong identities.
- **Check polarity, side, axis, unit and direction against the consumers.** A flag set when a "may" test
  *fails* is inverted. For each verb: raise or lower, enter or leave? Work math helpers through and
  name what they lack (unclamped, transposed).
- A meaningful name on a field no code reads came from outside or from a guess: find the evidence or drop it.
- "No reader" needs proof: a search by name misses access by offset, whole-record copies, tables,
  assembly and other versions.
- One idea, one name; one name, one idea. Read a whole subject (the player, the enemies, the drawing code) in one
  go to see where this fails.
- Do not keep placeholders (`TYPE_12`, `f1A4`, `KIND_3`) out of sight. Keep a table of what has no name and why
  (`no reader`, `role not shown`), and look again after each pass.

## Recording evidence

One row per name: the readers, writers, values and strings that show it. Cite names, not addresses, line
numbers or offsets, so rows survive. Guesses are marked in the table; the comment says "probably".

Early on, functions and globals may keep address symbols behind a generated `#define` header. Once there is
a plain build, make the readable names the real symbols and let the matching build map them back.

## Renaming safely

- Unique words: by script, whole words, from one `OLD=NEW` list, over source, docs, tables and generators at
  once. Prove it: apply the list to the old side, and the word diff must be empty.
- Common words (`flags`, `id`, `time`): let a compiler find the uses. Mark the member `[[deprecated]]`, or rename the
  declaration only, compile every unit of every version, and edit the reported lines. Where a derived field hid a
  base field, plant a conflicting member for a while, or old uses compile and read the base.
- Then follow the old name's **plain words** through comments, parameters, locals, messages, file names, include
  guards and constant prefixes. `scripts/stale_names.py` finds identifiers only.
- **A rename can change code.** Old GCC hashes symbol names, and ties follow. Compare the build that uses the
  readable spellings.
- Commit names apart from retypes, and file moves apart from both.

## Comments

- Function comments say what it does in program terms; field comments give the purpose in one line.
- Remove offsets (`// 0x34`, "the count at 0x34"), slot numbers ("slot 17" → "the update method"), addresses,
  "formerly X", and everything about the binary, compiler or attempts. Hardware addresses and file-format
  offsets stay.
- Settle this before the first pass, or each pass cleans up after the last.
