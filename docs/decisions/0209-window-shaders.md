# 0209. Prepare the opening scene's rigid meshes before play

Provisional, chosen unattended. Extends [0186](0186-additive-pipelines.md).

In [Shroudtide](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/shroudtide/BRIEF.md) the first target lock put four bone inlays on the screen. A release build stopped submitting new pictures for more than 100 ms. A private probe on Bevy 0.20.1 traced a shadow depth specialization at tick 77 and two more at 791. The latter were the camera prepass and opaque colour pass for a stride of 24 bytes, positions and normals. From the start of drawing to cleanup on the lock frame the probe observed 461.27 ms. The same segment with the change took 4.84 ms. The probe also writes diagnostic lines, so use the uninstrumented measurements below for pacing.

## Decision

[Collect](../../crates/render/src/play/warmup.rs) the opening camera's rigid opaque and additive StandardMaterial owners once, even those out of sight. Prepare the colour pass with the real mesh layout and camera key. For opaque surfaces include the camera depth pass when enabled, the material's forward or deferred method and the keys of shadow views already present. Respect shadowless owners. Deduplicate by pass, material key, mesh key and layout. Let Bevy own the pipeline IDs. No geometry is added and the normal entity queues remain in charge of drawing.

Wait until the second opening draw as before. Retry if a sample was unavailable or a view key changes. Keep the existing opening limit, input handoff and offscreen behaviour. Later levels, new light types and late asset uploads can still stall. An unused surface may now cost time at the title.

## Test

Run `cargo test --release --locked --workspace --lib -- play:: --include-ignored`. Cover hidden opaque, additive and blended owners, a shadowless mesh, a camera without a depth pass, deferred and forward materials and cleanup. The five play tests passed locally.

For the comparison, generate the game and use the Sever recording at [bdbac97](https://github.com/obsessixnv/auteur/tree/bdbac97/games/shroudtide). Change only the engine. Play through tick 1,260 at 1280 × 720 with the window on a private 120 Hz Gamescope display, sound off and `--pacing summary`. Compare all 1,261 states on each run against the same windowless recording. Reject a changed state. The goal on the tested machine is no new graphics pipeline through the first lock and a median worst play interval below 40 ms per mode.

Two instrumented runs finished the lock at the same pipeline count, 70. All three formerly late requests moved to the opening. The table gives medians of **three** ordinary release runs per cell on an RTX 3060 with Linux Vulkan. Order within each mode was original, revised, revised, original, then a separate revised and original pair. Every state matched on all twelve runs.

| Mode | Engine | Opening hold | Worst play interval | Skipped poses |
| --- | --- | ---: | ---: | ---: |
| PBR | Original | 2.538 s | 117.41 ms | 4 |
| PBR | Revised | 2.335 s | 28.37 ms | 0 |
| Balanced | Original | 2.452 s | 125.37 ms | 4 |
| Balanced | Revised | 2.440 s | 29.96 ms | 1 |

Driver cache and concurrent work matter. The first revised runs held the opening for **8.91 s in PBR and 14.10 s in Balanced**. One original PBR run stopped for 1.43 s at tick 77. The worst revised interval over all runs was 68.03 ms. In the last pair, the original stalled at 791 for 117.41 and 119.96 ms. The revised runs' longest intervals were 27.04 and 29.96 ms elsewhere. The median result clears this test. It gives no guarantee of a 16.67 ms frame or of a faster startup.
