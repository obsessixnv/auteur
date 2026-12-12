# 0028. Moving-body scale fixture

**provisional, chosen unattended**

Generate deterministic pairs of spheres or boxes in zero gravity. All
pairs converge, make contact and continue travelling upward. One in four
pairs is round. Three bodies can also receive player inputs for the
network measurement. In the scale test they get the same empty input as
every other body. This measures a spread-out contact load. A dense pile
is a different workload.

`cargo test --workspace --locked --test scale -- --nocapture` generates
all three sizes under `target/scale`. Two independent kernels must agree
at tick 0 and after each of 600 ticks. Every body must change position
each tick, stay finite and meet its partner. A first drift speed of
0.12 m/s let slow pairs sleep. The shared speed of 0.30 m/s keeps every
body above Avian's default 0.15 m/s sleep threshold without switching
sleeping off.

Measure as in [0025](0025-profiling.md). A size holds 60 ticks per second
if the slowest of the three 600-tick throughput runs averages at least
60. Report synchronous frame time separately. These are averages over
ten seconds of simulated time, with no bound on a single late frame.

CI uploads only the traces from the test matrix for this comparison.
The matching GitHub artifact download action supplies them to the
Python standard-library comparator, which requires all three systems
and exact tick numbers, byte layout and hashes. A missing file fails
the comparison. The check runs even if an unrelated test fails.

Undo by detaching the scale test and matrix steps. The fixture lives
in `scenes/scale.rs` and changes no engine settings for other worlds.
