# Several versions of the game in one source

Most per-version copies of functions exist because a type or constant was still wrong when they were
written. **Before keeping a copy, compile the shared text for that version.** Often nothing else is needed.

Put each difference in the smallest unit that holds it, and go down only when the one above fails:

1. **A type's fields,** under the version macro in the type's own header. One body then builds each version's
   offsets. Never write a second struct with the other version's offsets.
2. **A constant** with one name, defined per version.
3. **A typedef** (8-bit or 16-bit text, a reader, a setup helper) used in slots, fields and parameters. One in
   a shared header merges dozens of whole-function copies.
4. **Whole statements** inside a body.
5. **A whole definition,** `#ifdef` / `#else`. "Differs throughout" is a first verdict; retry it later.
6. **Code only one version has,** where that version has it.
7. **A run of functions in another order,** written once per order: literals follow function order.

```text
#ifdef VERSION_B
    u16 text[N]; Lines lines;        typedef u16 TextChar;       #define RADIUS 69
#else
    char text[M];                    typedef char TextChar;      #define RADIUS 57
#endif
```

- Test only the bare macro, no `#elif` or compound tests, so that tools can compute each version's view.
- Name the real callee under the macro; do not alias it in the linker script, which hides mismatched types.
- Delete convenience unions once a field's type differs per version, so that wrong uses fail to compile.
- One statement that differs the same way at many sites may be a per-version macro. If it expands to an unbraced
  `if`, no `else` may follow.
- Do not invent a type or a global for the second version: use what its own code and data show.

**The second version is evidence.** One expression that folds to both versions' literals is very likely
the real formula (`ASPECT = WIDTH / HEIGHT`). Alignment that fits only one version means the type is wrong. A tie
that hides declaration order in one version may be decided in the other.

**Order of a large fold:** let the tools accept both forms; fold the shared types in one commit; make every
scattered declaration agree with its definition (test by compiling each unit with all new prototypes); convert files
in parallel; delete the old form and its tools. Replace a tool that silently repairs the source by a
check that fails, such as one for functions a version lacks but still defines.
