# Numbers, sizes and data

Magic numbers survive every pass because each looks harmless alone.

| Name it | Leave it |
|---|---|
| ids, kinds, states, modes, events that are compared, switched on, stored or passed | 0, 1, 2, halving, rounding, percent |
| "none" values: `-1` as `OBJECT_ID_NONE`, one per kind of id | `-1` that is no id: a step, a sign, an error |
| flags in tables (`3` → `REQUIRED \| CHILD`), `case 5:` beside named cases | byte masks, color math, the 4 of xyzw |
| sizes: `n * 12` → `n * sizeof(T)`, clears by `sizeof` the object | argument counts beside their list |
| a tuning value used in several places | one used once |
| hardware addresses and layout offsets | values whose meaning is not shown: list them |

- One enum per family, beside the field it describes. An enum private to one file, for a field in a shared
  header, means other files pass bare numbers: move it, then search for them.
- One value under several names in several files gets one name and one owner. Constants equal only by
  chance stay apart: would changing one have to change the other?
- Counts and sizes in decimal; masks, flags, addresses and register fields in hex.
- Angles as angles: `DEGREES(10)`, `PI / 8`. Floats as the shortest decimal with the same bits. Check the bits:
  some originals sit one step off the obvious formula.
- Members in order of value, unless the order says something (flags, then their combinations).
- One initializer repeated with a value or two changed, or one table copied into several functions: a macro with labeled rows, documented
  once, those values as its parameters.
- Tables read as tables: a registration macro or a row of named fields, not assignments by offset; `offsetof` for
  fields, `ARRAY_COUNT` for their counts.

## Array sizes

- `T t[16] = { ..16 entries.. }` and `char s[24] = "20 bytes.."` become `[]` when the size is the element count, or
  the string's size rounded up to the compiler's alignment. A larger size holds real zeros. Keep the size where
  code before the definition counts the array. Compile everything after a bulk change.
- Struct arrays: one named capacity beside the struct, used by all parallel arrays, loops, checks and local copies.
  `_CAPACITY` for room for N, `_COUNT` for exactly N. An array of 5 whose adder stops at 4 is not named by
  guess.
- Arrays with one slot per enum value take the enum's `_COUNT`.
- `sizeof` is unsigned, so `i < ARRAY_COUNT(a)` turns a signed compare unsigned. Compare with the named count.

## Padding

- Members and globals that only repeat alignment go: fields before an aligned member or at the end of an aligned
  struct, wrappers around records, filler words in tables. A modern compiler's record layout finds them.
- Keep a base class's tail padding if a port matters: modern ABIs reuse it for derived members.
- Alignment that hardware needs goes on the **type**, not in pad members.
- Before dropping a filler word, check that it does not end the file's section or hold up a neighbor.
