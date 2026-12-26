# Orchestrating many agents on one tree

## Packages

- About 1,500-3,000 lines each. `scripts/make_packages.py` splits files over 1.4 x the target by function range (part 1 owns
  the file's top; tell the parts about each other) and packs small ones.
- Late passes go by category, one agent each: slot calls, pointers held as integers, `void*` fields of a header group, one
  kind of cast, gotos, magic numbers. One agent then sees every user.
- **One owner per shared constant, header and helper,** named in both task texts when two packages touch it. Settle shared
  enums before file-by-file work, or one value gets a name per file.
- Mechanical rewrites are a script and a compile-and-put-back loop, not agents. Agents are for judgment.
- About two agents per core; spawn as slots free up. A long silence is usually a slow check.

## One shared tree, or a clone each

**Shared tree** (when the full check is slow): the edit tool only, a re-read before every edit, never a whole-file write or a
script over a source file. One agent's rewrite can silently revert another's work, so diff shared files against both reports.

**A clone each** (when the full check takes a minute or two): each agent checks its own work completely and ends with the check
good, **one commit** and a clean tree.
- Give scripts, not instructions: make a clone with its toolchain links, run the full check, rename from a list.
- Merge in an integration clone, never in the user's repository; the clone with the widest reach first. Stop at each conflict and read
  both sides: two helpers for one job (keep one), code moved by one and edited by the other (take the move, redo the edit),
  generated files (regenerate).
- **Renames first.** Collect every `OLD=NEW`, settle chains and double names, apply the list to the integration tree and to each clone
  before merging it.
- **Exact in each clone is not exact together.** Full check after each merge; tag the state.

If the original compiler runs slowly and a native build of it gives the same objects, agents use that one, and the lead's final
check uses the original.

## Migrations

When old and new forms can coexist: make the tools accept both, change the shared types in one commit, make declarations agree,
convert files in parallel, delete the old form. When they cannot, as with constructors, one coordinated change.

## Talking to agents

- Answer questions promptly and precisely. When the method changes mid-run, send every agent the exact new command and
  whether to retake baselines.
- An agent silent far longer than its siblings may wait for something nobody owes it: read the end of its transcript.
- A job on one hard target gets a limit.

## Reading reports

Push back on:
- "not tried", "the comment says it does not match", or "nothing matched" without a list of variants;
- "left because the header belongs to someone else": route it to the owner, or do it next;
- a new form that reads worse; a field split into two views of the *same* meaning;
- "the regression is another agent's": verify, then send it to its owner;
- casts *changed* reported as casts removed; claims measured with a check that ignores sizes or relocations;
- a request to change flags or tools: decide on measured evidence, and document it.

Keep a list of deferred items and who can take each. Close them before reporting.

## Failure modes

| Failure | Caught by |
|---|---|
| an agent reports exact, the linked image differs | the full build |
| a search tool leaves a source copy in the tree and the build takes it | `git status --short` before building |
| candidates compiled in parallel through one temporary path | a unit each; score two known forms in parallel as a test |
| a failed build left the old output, or a failed late step a half-finished object | require the success line; delete outputs before the final run |
| objects not rebuilt after a change of toolchain, flags or tables | make them dependencies |
| a check that could not run counted as "no errors" | exit status and the check's own success line |
| a check lists differences and still passes, or skips those whose size changed | make any difference fail unless a table gives the reason |
| a check, merge or cleanup started in the same step as the landing; agents spawned in the same step as the clones and brief they need | one step at a time, each confirmed before the next |
| two builds at once in one clone | one user per clone; after an overlap, rebuild from clean |
| naming a value breaks a tool that parses the source | run those tools too |
| a renamed helper now shares a name with another file's symbol | cross-version and duplicate-name checks |
| reports, or a commit text after a fold, overstate the change | measure between the two revisions |
| a cleanup glob matches something precious | one unique prefix per run |
