# 0194. Keep a live emission image when its source images expire

Provisional, chosen unattended.

At the Summit change in Vesper Keep, all 43 masked additive bodies needed new paint. Four existing images already held the right pixels. The [masked emission table](0168-emissive-maps.md) looked them up by two input image IDs. A glowing ribbon keeps only the combined image, so the colour and finish handles from the previous chapter had expired. The next batch got different input IDs. Seven 768 × 128 maps then needed foreground filtering even after every planned job was ready. Two [transfer](0193-staged-images.md) traces measured 14.76 and 17.25 ms in that step.

## Matching an image

Use the ordered pair of checked colour and finish inputs as the [mask key](../../crates/render/src/surfaces.rs). Compare both dimensions, both base-level policies and both complete RGBA buffers. A shared immutable allocation compares immediately. Distinct allocations require byte comparisons. A match shares only the image. Material factors, emission, fade controls and UV motion stay on their ordinary paths.

The [live table](0171-ready.md) holds weak references to both pixel buffers and the resulting image. Drop a record if any owner has gone. This can miss a reuse opportunity after a reload, but it lets old data expire. No search runs on an ordinary pose update. The renderer still discards dead references at the start of each batch.

On the first use of an additive material with emission and no relief, upload just its colour image or the masked product that it samples. A solid surface can request the original maps later. Keep skinned garment dyes outside this path. The [planner](../../crates/render/src/surfaces/prefilter.rs) uses the same rule for bodies and mounts so unused inputs cannot reserve worker or transfer capacity. The limits, filter, base alpha, sampling and fallback on a late request are unchanged.

## Checks

Run `cargo test --release --locked -p render --lib -- --include-ignored`. Check shared and independent inputs, edits in either buffer including alpha and unused channels, a change to either mip policy, swapped dimensions, expired sources and expired handles. Exercise a material moving between additive, masked additive, masked solid and solid emission. The planner should request one map for the additive material and only the missing maps when a solid needs the same surface.

A private CPU replay selected each chapter's masked additive bodies from full25 and full29. It retained the previous chapter's live paints through the change, replaced changed stable IDs and released unused paints. Each configuration traversed the six chapters five times on two logical CPUs in PBR and Balanced. Every sampled base and mip chain matched direct filtering, 205,129,760 bytes across the twenty traversals on each side.

The first 44 bodies created four images instead of twelve. The Summit change created zero instead of twelve. Across the four build and mode pairs, the median time to finish pending images was 20.86–22.59 ms on opening and 21.16–25.63 ms on the Summit before this change. It became 9.03–10.33 ms on opening and 0.003 ms on the Summit. These measurements cover the isolated batch's empty or occupied filter queue. They exclude placing bodies, GPU work and presentation.

## Native checks

The release build passed 102 renderer unit tests, 89 CLI tests and 21 native cases covering lighting, additive paint, rendering, mounts and decals. Six CPU replays covering full25, full29 and full36f matched all 5,646 state hashes. The 450-tick crossroads recording and the 1,080-tick movement recording in full36f also matched all events and twelve offscreen 1920 × 1080 PBR pictures, including ticks 430 and 449.

A separate native PBR probe played back views, poses, values and captions from full25, full29 and full36f with campaign transfers active. The first two comparisons used the earlier renderer and its direct references. The full36f comparison used the renderer with point shadow support and included the campaign decals. All 126 settled PNGs matched direct foreground uploads byte for byte. All 123 first draws after the three opening holds matched their respective settled pictures. Each of the 2,475 extra draws held a previous view unchanged during transfers.

The full25 and full29 CPU checks used the older renderer. A private replay of the additive batch in full36f repeated the six chapters five times each in PBR and Balanced on four logical CPUs. The two paths agreed on 102,564,880 bytes of image data. The Summit again needed zero new images instead of twelve. Its median filter time fell from 15.37 and 15.72 ms to 0.004 ms in both modes. These timings exclude the driver.

## Window measurements

The full36f movement recording ran for 1,080 ticks under a private headless compositor at 1920 × 1080 PBR on Linux, Vulkan and an RTX 3060. The baseline was fc1bd61. The window builds differed only by this renderer change. Both builds used the same six physical cores, the same 250 ms rule watchdog and no audio or controller. The game crossed all five chapter boundaries at the expected ticks. Every recorded input and every state matched.

The cap is the compositor refresh rate. Each row summarises two runs in opposite orders using the same shader cache. Opening is the renderer hold after loading. RSS covers the engine process. Opening, peak RSS, interval p95 and the proportion of play intervals over target are medians. The table shows each run’s longest play interval with the starting tick, and each count of skipped poses.

| Cap | Build | Opening | Peak RSS | Interval p95 | Longest in play, ms at tick | Over 16.67 ms | Skipped poses |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 120 Hz | Before | 2.37 s | 2,116 MiB | 14.59 ms | 85.5 at 900, 90.7 at 900 | 1.1% | 17, 13 |
| 120 Hz | 0194 | 2.79 s | 2,016 MiB | 14.46 ms | 75.5 at 900, 76.3 at 900 | 0.9% | 12, 14 |
| 60 Hz | Before | 2.30 s | 2,115 MiB | 18.41 ms | 82.5 at 900, 89.1 at 900 | 49.5% | 14, 17 |
| 60 Hz | 0194 | 2.34 s | 2,145 MiB | 18.36 ms | 73.2 at 900, 93.5 at 540 | 48.6% | 12, 17 |

Each engine process exited successfully after its last state. Gamescope reported the child’s shutdown and then exited on SIGSEGV. The same headless compositor did this with only a successful shell command at both caps. The separate native image tests ran without Gamescope.

At 120 Hz both longest intervals fell by about 10–14 ms, with the largest pause still at the Summit. The 60 Hz runs differed. The first improved, while the second recorded a 93.5 ms pause at the Flood. Opening and peak process memory also varied. The 60 Hz interval p95 remained above 16.67 ms.
