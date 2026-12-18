# 0221. Prepare one revision per profile and keep neighbouring meshes together

A rendered [profile](0025-profiling.md) could import the same world six
times. Each throughput run, the system timers and the picture pass opened
the project again, and the renderer loaded art separately. Apart from the
cost, an edit during a long profile could give each run a different input.

## Decision

Read the world, rules and controls once. Start every run with a fresh
kernel, input cursor and script instance. Give the renderer the original
world and the current simulation state. Compare final hashes after each
pass, and emit the cues once. Report import, renderer creation and warmup
separately. Keep the existing timing intervals, including synchronous
picture readback. The legacy `.scene` path still has no sound table.

A normal local world can also use the [mesh readers](0219-large-imports.md).
Workers use the local path checks for an editor read. A campaign gives each
worker a private package inventory. Single-world inventory collection stays
on the calling thread. Commit results in authored order, including errors.
A failed thread launch still falls back to the serial reader for any missing
result. All sharing ends with the import.

Keep the four-reader interleave for ordinary rooms. For 128 or more new
meshes, take the next neighbouring reference from a single queue, still with
up to eight workers. Adjacent owners often share material maps. Interleaving
eight widely separated regions could evict a map from the [64 MiB
table](0182-texture-working-set.md) before the next use. The table, importer
budgets and validation rules are unchanged.

## Measurements

These are local measurements on Linux with eight logical CPUs available
to each process, a warm filesystem cache and a GeForce RTX 3060. Compare
against `5a9bc3e` with the same project in each pair. The games are
development snapshots of The Last Sounding, so measurements from a fresh
checkout will vary. Numbers below are medians of three trials per version
with alternating first runner.

| Task | Earlier seconds | New seconds | Earlier peak MiB | New peak MiB |
| --- | ---: | ---: | ---: | ---: |
| 240 ticks with rules and inputs, headless profile | 39.308 | 4.354 | 604 | 759 |
| Static castle, 240 ticks, 60 PBR samples at 1280 × 720 | 22.990 | 4.510 | 1,220 | 1,402 |
| Load the larger campaign at tick zero | 3.261 | 3.189 | 933 | 736 |
| Load the earlier campaign at tick zero | 2.519 | 2.318 | 504 | 448 |

Standalone profiles trade some peak memory for shorter waits. In a separate
experiment on the larger world, interleaving eight groups made 121 PNG
decodes for 85 sources. Processing neighbouring owners made 85 and reduced
median peak memory from 915 to 700 MiB. The comparison used eight workers
in both cases. The timings above measure the entire command, including setup.
They give no estimate of frame rate during play.

## Checks

```sh
cargo test --release --locked -p store -- --include-ignored
cargo test --release --locked -p cli --test profile --test levels --test level_build
```

The profile with inputs reached `34142e35bc1b9664` at tick 240 with matching
cues. The static scene reached `9a48ab81b4c87c4a`. One full campaign pair
through the open ending matched all 30,825 state hashes and every byte of
the 48 kHz stereo soundtrack. A separate rendered replay matched the
RGBA pixels in 64 full-size PBR frames at 1280 × 720, including the duel
and ending. The last state was `4339026e3f472171`.
That replay took 56.08 and 56.22 seconds. The saving comes from preparing
a profile, with little change in the cost of a long single replay.
