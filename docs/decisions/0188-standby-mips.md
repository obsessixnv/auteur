# 0188. Refill prepared texture levels during campaign play

Provisional, chosen unattended.

[Opening preparation](0174-prewarm.md) could exhaust the entire 32 MiB allowance on the first two chapters. Vesper Keep's later visits then paid for filtering large maps at the cut. In one 1920 × 1080 PBR traversal the Nave, Flood and Summit changes spent 50, 107 and 310 ms in foreground texture filtering. The six checked worlds needed 74,388,072 bytes of new lower levels after the opening chapter. Each individual change fit in the original allowance. A later art pass raised that total to 120,001,016 bytes, including 36,197,252 in the Nave and 51,991,736 on the Summit alone.

## A bounded supply

The [planner](../../crates/render/src/surfaces/prefilter.rs) still starts at the active world and visits each remaining world once in declaration order. It schedules at most 256 jobs. A map that disappears and returns can need another upload, so each return uses a separate place in the plan. Within one world, skip repeated references to the same immutable allocation, role, dimensions and optional mask before comparing complete pixels. Independent allocations must still match in every byte.

Use RGBA when all of a chapter's predicted lower levels fit in the allowance. For an oversized batch, prepare the expensive sRGB and normal maps before finish maps. Keep only RGB for that batch. The [existing filter](../../crates/render/src/surfaces/mipmap.rs) defines every lower-level alpha as 255, including on masked material maps. Write the three output components directly into the worker buffer. At upload append the opaque fourth component straight into the final image. No full-size intermediate copy is needed to pack or expand a chain. Authored base pixels, including any alpha, and the final GPU representation are unchanged. Sprite textures never enter this planner.

One worker starts during opening. It may now continue after the opening hold. It filters in predicted order, sleeping when the next result would exceed 32 MiB of resident lower-level bytes including the in-progress result. Current and future jobs point into the campaign's already checked sources. An in-progress masked job can still need one full-sized temporary colour map, up to 16 MiB. Row scratch, job descriptors, thread and synchronization costs are additional. There is no speculative GPU upload.

After opening, an exact request can take one result. [Ordinary upload](../../crates/render/src/surfaces.rs) copies the levels into its image, drops the preparation buffer, then returns that capacity to the worker. A request that arrives too early can retire a pending job and use the direct filter immediately. The bounded return queue has one place per job plus a cancellation signal. Only the worker waits for space. Closing wakes and joins it. The game still chooses the route. An unused prediction can occupy space and reduce coverage of later changes. A different route, an edit, a busy slot, a missed prediction or a failed worker leaves the normal filter responsible for the image.

Image handles, sampling, draw order, input and simulation stay on their original paths. The original exclusions for standalone play, the Judge renderer, single-CPU systems and non-window tools still apply. The worker can compete with active play on a constrained system. No foreground speedup is guaranteed.

## Checks

Run `cargo test --release --locked -p render --lib -- --include-ignored` and `cargo test --release --locked -p render --test lighting -- --test-threads 1`. Unit tests cover capacity and job limits, a return after a gap, changed roles and dimensions on one allocation, edited masks, varied base alpha, exact RGB and RGBA copies, early requests, busy slots and cancellation while the worker waits. Compare all uploaded bytes and mip counts with direct filtering.

Use the six-chapter movement fixture from [0174](0174-prewarm.md) and the same release player, campaign files and controls on each side. Keep the 250 ms rule watchdog active. Check all 1,081 hashes, interval statistics, skipped presentations, opening and peak resident memory at 1920 × 1080 PBR in both 120 Hz and 60 Hz headless compositors. Use separate render markers to distinguish CPU filtering from upload, mesh construction and presentation costs.

A private CPU experiment allowed 1.5 s between requests and verified the 45 planned maps against direct filtering. All 74,388,072 lower-level bytes matched. The largest observed prepared batch was 33,051,524 bytes. The earlier plan prepared 19 maps. The measurements exclude image creation, GPU transfer and the display. These figures are for the earlier campaign. On the larger campaign, a separate CPU replay issued a complete stage's static uploads as one batch. It compared each new mip byte and count against the direct RGBA path after that batch. An authored-order RGBA queue left 206 and 299 ms of foreground filtering over the five changes. Prioritizing colour maps alone left 120 and 106 ms. Packing the oversized batches as well left under 0.1 ms in both trials. The worker could finish some jobs while the foreground copied the base textures. These figures exclude that copying and packing overhead, so they cannot predict visible transition times.

## Window and picture checks

Both Vesper Keep builds matched all 976 arrival hashes and all 1,081 movement hashes. A separate native PBR comparison used the recorded views, transforms, values and captions at local ticks 0, 1, 25, 26, 39, 129 and 179 of each chapter. All 84 settled 1920 × 1080 PNGs matched direct foreground filtering byte for byte. All 82 first draws after the two opening holds matched their respective settled pictures.

The larger campaign (full29) ran with warm caches in a private headless compositor on Linux, Vulkan and an RTX 3060. Each release process traversed six chapters in 1,080 ticks at 1920 × 1080 PBR. All input logs and hash sequences matched. Opening measures the renderer's hold after campaign load. RSS covers the engine child and excludes the compositor and GPU allocations.

| Cap | Preparation | Opening | Peak RSS | p95 interval | Longest play interval | Skipped poses |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 120 Hz | Opening only | 2.44 s | 2,254 MiB | 11.71 ms | 542.7 ms | 21 |
| 120 Hz | Refilled | 2.47 s | 2,227 MiB | 11.65 ms | 227.0 ms | 17 |
| 60 Hz | Opening only | 2.59 s | 2,183 MiB | 19.25 ms | 540.4 ms | 20 |
| 60 Hz | Refilled | 2.39 s | 2,190 MiB | 19.35 ms | 218.9 ms | 21 |

These are single pairs. The Summit change still caused a visible pause. Capped p95 still exceeded 16.67 ms. The first two-tick title checks accepted the input on tick one and took 14.44 and 15.02 s through shutdown, including process startup and colder driver work.

A separate instrumented pass consumed 45 of 45 planned maps on the earlier campaign and 51 of 55 on full29. Peak reservations were 33,554,240 and 33,510,598 bytes. The first four full29 cuts each spent under 0.05 ms filtering. Four Summit finish maps missed. That change spent 48.4 ms filtering, 65.2 ms placing bodies and materials, and 55.0 ms preparing render assets. The rule guard measured 1.71 ms p95 and 54.03 ms maximum. An earlier CPU-only trial on a busy machine hit the 250 ms watchdog at Road tick 437. That runner never starts this preparation worker. The cause of the timeout remains unconfirmed.
