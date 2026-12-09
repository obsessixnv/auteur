# 0004: Text format for world files

Status: **open, the director decides.** Option A is implemented as a provisional default so that M2 could be built and measured while the director was away. Date: 2026-12-09.

## What the format must do

- A change to one value is a change to one line, so `git diff` shows only that value (the M2 pass test).
- An agent can find and change a value with plain text tools (`grep`, `sed`), with no parser.
- Writing is canonical: the same world always gives the same text, so files never change by accident.
- Floats keep their bits: the text is the shortest decimal that reads back to the same `f32`.

## Options

### A. One value per line, `owner.field value` (implemented)

```
world.gravity 0 -9.81 0

104.body dynamic
104.shape box 1 0.5 1
104.position -4.84 2.25 -0.12
104.rotation 0 0.25708055 0 0.96638995
```

- Good: every line stands alone. A diff line names the thing, the field and the value, with no context lines needed. `grep '^104\.'` gives one thing, `grep '\.shape '` gives one field of everything. A line of the file, a line of `eng diff` and a transaction are the same idea.
- Good: no dependency. The reader is about 100 lines and hands each thing to the kernel's own scene reader, so there is one set of rules for values.
- Bad: our own format, so no editor support and no existing tools. The ID is repeated on every line. Nested data (M3 intents, lists) needs a convention such as `104.hands.left.target`.

### B. One thing per block, indented fields

```
body 104
  kind dynamic
  shape box 1 0.5 1
  position -4.84 2.25 -0.12
```

- Good: reads more like a document; less repetition.
- Bad: a diff line (`-  shape box 1 0.5 1`) does not say which thing it belongs to unless the diff shows context. Indentation carries meaning, which agents get wrong more often than flat lines.

### C. TOML

```toml
[body.104]
kind = "dynamic"
shape = { box = [1, 0.5, 1] }
position = [-4.84, 2.25, -0.12]
```

- Good: a known format with editor support and tools.
- Bad: needs the `toml` crate, which is not in section 3 of AGENTS.md. One value per line holds only if we forbid inline tables. TOML writers do not promise shortest round-trip floats or a canonical layout, so we would write our own writer anyway. Diff lines again need context to name the thing.

### D. JSON or RON

- Bad: needs `serde_json` or `ron` (not in section 3). Braces and commas make diffs touch neighbouring lines. Not friendly to line tools.

### E. Keep the M1 scene format (one thing per line)

```
body 104 dynamic box 1 0.5 1 at -4.84 2.25 -0.12 rot 0 0.25708055 0 0.96638995
```

- Good: already exists.
- Bad: a one-value change rewrites a line of up to 20 numbers. `git diff` shows the whole line, so the pass test holds only for `eng diff`, not for the file.

## Recommendation

A. It is the only option where the file diff, the engine's diff and the transaction are all the same single line, and it adds no dependency.

## What changing the choice costs

Only `crates/store/src/format.rs` knows the format (about 170 lines: `parse`, `to_text`, and the list of lines that `eng diff` compares). The kernel, the edits, the snapshot and the tests of behaviour do not depend on it. The M2 tests quote lines of the file as text and would need their strings changed.

## Left as it is until the choice is made

- The M1 scene format is still there: `scenes/m1_chaos.scene` is in it, and a snapshot stores its scene and its edits in it. `eng` reads a file as a world file if its name ends in `.world`. Once the format is chosen, the M1 scene should be converted (`eng convert`) and the snapshot should use the chosen format, so the repository has one format. That was not done now because it would have to be done again if the choice is not A.
