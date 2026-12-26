# Class lifetimes and compiler-written code (C++)

Hand-written lifetimes are the loudest sign of decompiled C++. Look for a family of four functions
(initialize, copy, destroy with a flag, assign) and do this **before** polishing the functions that call
them: most of what surrounds the calls goes with them.

## Decode the calls

```text
// decompiled                               // source
Value* F(Value* ret, args)                  Value F(args)
    Value r; Init(&r)                           Value r;
    switch (k)                                  switch (k)
      A: FA(&t); goto take                        A: r = FA(); break;
      B: FB(&t); goto take                        B: r = FB(); break;
    take: Assign(&r, &t); Destroy(&t)           return r;
    end:  Copy(ret, &r); Destroy(&r); return ret
```

| Calls | Source |
|---|---|
| `Init(&x)` | `T x;` at that point, in that block |
| `F(&tmp); Assign(&x, &tmp); Destroy(&tmp)` | `x = F();` on an existing `x` |
| `Init(&x)`, then the row above | `T x; x = F();` and not `T x = F();`: they differ |
| `F(&tmp); Destroy(&tmp)` | `F();` with the result unused |
| `Copy(ret, &a); return ret` | `return a;` |
| `Copy(&tmp, &g); F(&tmp)` | `F(g)`, a class with a copy constructor passed by value |
| clear memory, then `Init` on a pool entry | `new (&pool) T`, the clear inside a class `operator new` |
| a count-down loop of `Init` over N entries | a local or member array `T x[N];` (an *empty* loop: an empty constructor) |

- A shared cleanup label is a missing destructor until shown otherwise. With a real class, early
  `return`s match, because the compiler writes the cleanup at each exit.
- The four functions become the constructor, copy constructor, destructor and assignment operator. Map
  the compiler's mangled names to the original addresses where the project maps symbols.
- The destructor's hidden flag tells the shape: one value for an object or member, another for array
  elements, a bit for "also free the memory" (that guarded call is the compiler's own). Let it choose
  between deriving from the class and holding it as a member.
- `operator new` with the pool as argument avoids the null check placement new may add.
- **Convert all callers of a class in one change.** Once it has a constructor, every hand call left runs
  twice. Prove the recipe on a scratch copy, then list the calls per file and check the count.

## Other code the compiler wrote

| What the source shows | What was written |
|---|---|
| a function that runs before `main` and fills globals | globals with constructors or run-time initializers |
| `static T p; if (!guard) { clear(p); p.a = 1; p.b = 2; guard = 1; }` | `static T p = { 1, 2 };` where a member makes the initializer run at run time (a constructor, a copy of another global). All-plain constants are data, with no guard |
| a local cleared by a call, then given constants | a brace initializer, or a `Clear()` method called after the declarations; a clearing constructor is the third try |
| `((Fn)vt->fn[n])((T*)((char*)p + vt->delta[n]), ..)` | a virtual call; real virtual classes usually give the table and the call sequence. The table pointer may lie after the class's own fields, so a plain base comes first |
| a struct or union that packs unrelated locals (`FooFrame`, `m.reader`, `m.width`) | separate locals, declared in the same order |
| a runtime routine called by name (`__fixdfdi(x)`) | the cast or operator it implements |

Old g++ gives arrays and structs their place in the frame at their declaration, and scalars whose address is
taken a later one. When a constructor moves a declaration, move its neighbors too.
