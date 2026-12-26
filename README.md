# Decomp Cleanup

An [Agent Skill](https://agentskills.io) that turns a **matching game decompilation** (C or C++ that rebuilds the original executable byte for byte) into code that reads like normal production source, while every function still matches.

```cpp
// before                                           // after
void func_00123456(u8* p, s32 a1) {                 void SetDoorOpen(Door* door, bool open) {
    f32 one = 1.0f;                                     door->speed = 1.0f;
    *(f32*)(p + 0x40) = one;                            if (open && door->state != DOOR_STATE_LOCKED) {
    if (a1 != 0) {                                          door->desc->playSound(door, SOUND_DOOR_OPEN);
        if (*(s32*)(p + 0x44) != 3) {                   }
            ((Fn)(*(void***)p)[17])(p, 0x2A);       }
        }
    }
}
```

It is a method, not a tool for one game, console or compiler. The notes on compiler behavior come from GCC 2.9x and are marked as such.

## Requirements

- A decompilation that already matches, in a git repository, and a build that checks it.
- An AI coding agent that supports skills and can run commands. Subagents help on large projects.
- Python 3.8 or later for the helper scripts. They have no dependencies.

## Install

Most agents read `~/.agents/skills/` (for all projects) and `.agents/skills/` (inside one project). Clone into either, in a folder named `decomp-cleanup`:

```bash
git clone https://github.com/Joseph-DiGiovanni/decomp-cleanup-skill ~/.agents/skills/decomp-cleanup
```

| Agent | What to do |
|---|---|
| [Codex](https://developers.openai.com/codex/skills), [Cursor](https://cursor.com/docs/context/skills), [Gemini CLI](https://geminicli.com/docs/cli/skills), [GitHub Copilot](https://docs.github.com/en/copilot/concepts/customizations/agent-skills), [OpenCode](https://opencode.ai/docs/skills/), [oh-my-pi](https://github.com/can1357/oh-my-pi) | Nothing more: they read `~/.agents/skills/` |
| [Claude Code](https://code.claude.com/docs/en/skills) | It reads `~/.claude/skills/` instead, so link the folder (below) |
| Others | See your agent's docs for its skills folder, and clone or link there |

For Claude Code on macOS, Linux or WSL:

```bash
mkdir -p ~/.claude/skills
ln -s ~/.agents/skills/decomp-cleanup ~/.claude/skills/decomp-cleanup
```

Or, with Node.js, let the cross-agent [`skills`](https://github.com/vercel-labs/skills) installer find your agents:

```bash
npx skills add Joseph-DiGiovanni/decomp-cleanup-skill -g
```

Start a new session after installing. To update, run `git pull` in the folder, or `npx skills update`.

## Usage

Ask in your own words, from the decompilation's repository:

> This still looks like a decompilation. Clean up `src/game/` so it reads like production code.

> Find the weakest files in this repo and rework them.

> Get rid of the gotos and constant locals in `camera.cpp`.

> Fold the European version's copies of these functions into the shared source.

> Review the comments and names against the code.

Say how far to go: one file, one kind of trace, or the whole tree. The agent measures what is there, works in steps that each keep the build matching, and reports what had to stay odd and why.

## What is inside

| File | Contents |
|---|---|
| `SKILL.md` | the rules, the basic move and the order of work |
| `references/lifetimes.md` | constructors, destructors and other code the compiler wrote |
| `references/types.md` | private views, `void*`, casts, signatures, declarations |
| `references/naming.md` | finding, proving and changing names; comments |
| `references/versions.md` | several versions of a game in one source |
| `references/constants.md` | magic numbers, array sizes, padding |
| `references/idioms.md` | compiled shapes and their written forms |
| `references/structure.md` | helpers, long functions, gotos, files, headers, a relinkable build |
| `references/hard-cases.md`, `references/compiler-lessons.md` | why a clean form misses, and what to try |
| `references/review-rounds.md` | cold readers, judges and skeptics |
| `references/orchestration.md`, `references/brief-template.md` | running many agents on one tree |
| `references/verification.md` | checks, bisecting, landing |

The agent loads a reference only when its step comes up. The scripts also work on their own; run them inside the decompilation's repository, with `--help` for details:

```bash
S=~/.agents/skills/decomp-cleanup/scripts
$S/artifact_scan.py --since v0.1 --samples 3 src include   # traces of decompilation, before and after
$S/artifact_scan.py --by-file 15 src                       # the files with the most of them
$S/repeated_blocks.py src                                  # passages written out more than once
$S/long_functions.py --min 150 src                         # the longest functions
$S/obj_compare.py build.before build                       # did any object change, and which functions?
$S/try_forms.py src/door.c forms.txt --compile './cc.sh {src} {obj}' --base build/door.o   # search rewrites
$S/stale_names.py v0.1 --source src include                # old names still used in comments and docs
$S/make_packages.py src                                    # split the work for several agents
```

## Limits

- It does not make functions match in the first place, and does not cover setting up a decompilation.
- `obj_compare.py` and `try_forms.py` read ELF objects only.
- `artifact_scan.py` counts by pattern: its numbers show where to look, not how good the code is.

## License

[MIT](LICENSE)
