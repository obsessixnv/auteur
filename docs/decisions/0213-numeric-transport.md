# 0213. Keep named numbers and frequent script commands in binary

Provisional, chosen unattended.

A late Shroudtide checkpoint replays 20,124 ticks before play resumes.
On each tick the host formatted hundreds of named numbers as decimal
strings, then V8 parsed them. Returning poses paid a similar cost in
the other direction. Profiling showed this was on the actual restore
path, including visits without rendering.

## What crosses the boundary

Append current named numbers to the existing body buffer as doubles.
The host owns the column order and sends names when the sorted key
sequence changes, even for an equal-length replacement. The VM gets
one view for bodies and one for values. Send all numbers every tick.
The previous order is a transport hint. Forget it when the VM fails
so an interrupted update cannot misalign the next world. This keeps
negative zero, the smallest subnormal and every finite value readable
at script precision.

In the return direction, `place`, `turn` and `set` can write doubles into
a bounded buffer. Each still writes a line in the original sequence.
Decode a marker at that position, with the same last-write, sound, effect,
validation and transaction rules. IDs must be exactly representable.
Convert pose numbers from f64 to f32 once. Convert an exact negative
zero to positive zero on this return path, as JavaScript string formatting
did. A numeric field can also round down to a negative f32 zero.

At most 65,536 numerical fields travel this way. Fall back per command
to ordinary text when the next command would overflow. An observed
tick always uses text so the agent sees the full original commands and
rule boundaries. The host checks both the length and consumption of
the returned data. All processing remains subject to the existing
watchdog and scene validation.

## Compatibility and checks

The [prelude](../../crates/script/src/prelude.js) participates in the
game revision. A progress file from the earlier engine needs the
[save transfer](0159-save-transfer.md) even when the game sources are
unchanged. Keep the original executable with its data and the save.
Use `upgrade-save` to re-earn the checkpoint and export a separate copy
only on exact agreement.

Run `cargo test --release --locked -p script`. The [rules tests](../../crates/script/tests/rules.rs)
exercise alternating worlds, same-count renames, an interrupted tick,
mixed command paths, rounding, overflow, one-shot observations, sound
rejection and recovery. Handing off a save from the first Linux build
at ticks 1,539 and 20,124 reproduced 1,540 and 20,125 states respectively.
Each exported checkpoint reopened and the input files stayed unchanged.
The two endings and a recovery route in Harbour Watch agreed across all
56,168 states with the combined [transaction change](0212-reversible-edits.md).

On the development PC, six runs per variant in rotating order timed a
direct engine restore at tick 20,124, using separately earned saves for
the correct program revision. Median time to the resume announcement
was 74.2 seconds on the starting engine, 45.5 seconds with the first
transaction change and binary named values, then 40.9 seconds adding
packed return commands. A second series gave 49.8 and 42.8 seconds
before and after in-place staging. Loads on the machine differed
between series. These measurements include all earlier ticks and do
not estimate a camera frame, a new game's cost or the cost of migration.
