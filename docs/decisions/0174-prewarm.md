# 0174. Prepare later chapters' texture levels during window startup

Provisional, chosen unattended.

[Live images](0171-ready.md) avoid repeating work for a surface that stays in use between chapters. Entering a chapter with changing materials still costs several simulation ticks of CPU filtering. A campaign already owns all of its checked static models when the play window opens. Use that time to prepare some lower-resolution levels for future uploads.

## Lifetime and limits

[Campaign play](../../crates/cli/src/play/campaign.rs) gives the [window](../../crates/render/src/play.rs) a plan before handing it the game callback. Begin with the current chapter, then consider the other chapters in declaration order, wrapping once. This is a prediction only. The game still chooses the actual next chapter. Artist tools, offscreen captures, ordinary single-world play, the Judge renderer and machines reporting a single logical CPU do no speculative filtering.

The [planner](../../crates/render/src/surfaces/prefilter.rs) looks at static models and their decorative mounts. Skip small images, explicit base-level samplers, the initial uploads and sources also present in the previous chapter. A source from the first chapter that disappears and returns later can still qualify. Select at most 256 distinct jobs and at most 32 MiB of lower-level RGBA pixels. Each job refers to the game's checked source pixels. Masked emission can require a temporary full-resolution copy of one colour map, up to 16 MiB under the importer limit. Lookups, row scratch and thread overhead are additional.

One ordinary worker uses the same [scanline filter](../../crates/render/src/surfaces/mipmap.rs) as a direct upload. It cannot change a renderer, game, script or GPU resource. Stop taking new jobs when the ordinary opening hold ends, including when its frame count limit fires. The last job may finish after release. Closing the window requests cancellation and joins the worker.

Only after release may a batch take a prepared result. A hit requires the same map role, dimensions and every source byte. A masked map also requires the identical finish bytes. Consume the matching levels once. Reserve handles and install images in ordinary batch order. A busy table, failed thread creation, missing entry, changed source, alternate route or late worker can leave the ordinary synchronous filter with work. No transition waits for a job. No game state, input mapping, deadline, presentation order, filter arithmetic or file format changes.

## Checks

Run the following release checks on the host.

```sh
cargo test --release --locked -p render --lib
cargo test --release --locked -p render --test lighting -- --test-threads 1
cargo test --release --locked -p cli --bin eng levels::
cargo test --release --locked -p cli --bin eng play::
```

[Unit checks](../../crates/render/src/surfaces/prefilter.rs) exercise both limits, cancellation, a later return to an earlier chapter's material, an edited mask, a one-byte colour edit, exchanged dimensions and a changed sampler. Compare every uploaded byte and mip count against direct filtering. Preserve the existing strict lighting and replay checks.

For a gameplay comparison use the same release profile, renderer, assets and input on each side. Run the Vesper Keep six-chapter movement fixture from 0171 with an exit requested on local tick 179 and 1,080 simulation ticks in total. Record hashes for every tick and measure process peak resident memory, first accepted input, p95 frame interval, longest play interval and poses skipped by presentation. Use 1920 × 1080 PBR and a private 120 Hz compositor to expose margin against 16.67 ms. Repeat at 60 Hz to observe cadence under a cap. Measure opening separately with the unmodified rules and the same title input over two ticks. Keep the 250 ms rule watchdog active. Report the serial path and the 0171 path separately.

A release CPU probe used the 4,026 textured placements from 0171, verified all 119 images including masked maps against direct filtering and checked that a dropped stage left no valid reuse handles. With four logical CPUs the worker selected 23 maps and produced 19,682,188 bytes of lower levels. Across three pairs, the five later material batches took a median 326.0 ms with 0171 alone and 52.3 ms with completed results. The background work itself took 537.0 ms on one worker. This probe allowed the worker to finish before the first change. It excludes drawing, file reads and the GPU.

Two fresh process pairs per version ran on a warm Linux filesystem. The table shows medians. Time to the two-tick report includes private compositor startup and shutdown of the window. Peak RSS is the engine child's process high-water mark, excluding the compositor and GPU-resident memory.

| Path | Title through tick 2 | Title peak RSS | Movement peak RSS | p95 interval | Longest play interval | Skipped poses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Serial imports and uploads | 12.158 s | 912.5 MiB | 1,082.3 MiB | 13.19 ms | 660.8 ms | 21, 24 |
| 0171 before sky changes | 5.912 s | 965.8 MiB | 1,096.6 MiB | 12.83 ms | 170.3 ms | 18, 20 |
| 0171 plus sky and opening preparation | 5.731 s | 988.1 MiB | 1,084.3 MiB | 11.76 ms | 77.4 ms | 10, 11 |

All six title recordings used the first accept edge on tick one. Each movement recording matched all 1,081 expected hashes. A separate instrumented process consumed 23 of 23 prepared chains. Filtering at a change took at most 0.1 ms. The longest change still missed the 16.67 ms target. Its measured callback spent 13 ms on the game and 17 ms on stage construction. Another 64 ms elapsed between that callback and the next one, including rendering and presentation. These numbers include instrumentation overhead.

Cold or pressured starts vary more. The first serial opening took 26.4 s during high system I/O pressure. Two additional trials using the intermediate sky-only engine stopped at tick zero with a successful child exit code. Neither is counted as a valid two-tick run. The comparison above measures the joint change from the original 0171 baseline. It cannot separate the effects of sky preparation and texture preparation at the window.

A separate movement pass at a 60 Hz compositor cap measured 20.90 ms p95, 106.70 ms worst play interval and 45 skipped poses. It matched every state hash. Scheduled display intervals and movement submissions were still uneven on this system. The 120 Hz results establish headroom in the common case and leave a 60 Hz cadence problem open.
