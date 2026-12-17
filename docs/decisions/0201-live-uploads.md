# 0201. Send prepared texture rows on the first frame that needs them

Provisional, chosen unattended.

A [campaign worker](0188-standby-mips.md) can finish the lower levels of a texture before there is room to [transfer](0193-staged-images.md) the image. When the game entered the new chapter, the fallback copied the base, expanded and appended the lower levels, then copied those same bytes to the graphics queue. At the Summit in one Vesper Keep build this happened to eight maps totalling 77,245,028 bytes in a single frame, even after [reusing the luminous strokes](0194-additive-images.md).

## From request to draw

Keep the existing live image and finished transfer lookups first. Only the PBR and Balanced campaign windows with a transfer system can use [the new path](../../crates/render/src/surfaces/prefilter/stream.rs). The source must match exactly, the opening hold must have ended and the worker must have finished filtering. The request uses the current level's input pixels and reserves a fresh image in material order. Never give the material a partially filled speculative texture. The extraction step retires any abandoned transfer as before.

The request owns the immutable colour or data pixels, any mask and the worker's lower levels. Bevy creates a texture matching the ordinary format, dimensions, sampler and level count. In the render schedule, after GPU image preparation and before drawing, submit the entire requested image. A missing texture keeps the request queued. The unmasked base needs one write. Masked bases and packed levels reuse the same 512 KiB scratch space as speculative uploads. Each queue write copies its source before returning. Release the lower-level storage before returning its credit to the worker. Window shutdown also drops pending requests.

Keep the 32 MiB worker limit, 128 MiB speculative image limit, 256 job count and 512 KiB of speculative writes per extraction. A live upload replaces the same full upload on demand and is charged to the current scene. It can still take several milliseconds. The worker may have less room for a later job until the current upload finishes. A missed prediction, late worker or edit still has the ordinary CPU fallback. A film or one-world play session takes its original path.

## Checks

Run `cargo test --release --locked -p render --lib -- --include-ignored`. Compare each row with immediate filtering through a missing GPU image, an interrupted prediction and a cancelled request. An ownership check drops the world, worker, colour and mask before writing a 4,096 × 65 image. The three masked base writes cover 32, 32 and 1 rows. Both inputs must then expire. Check the original alpha at the base, every lower level, image descriptors and exact credit return.

A private CPU run took all six chapters in order, repeated them after 23 transfer opportunities per change and visited them out of order. Three Vesper Keep builds exercised 618 requests. The queues supplied 237 completed transfers and 173 live uploads. The CPU handled the remaining 208. Seven requests overtook partial transfers. All 1,529,498,292 bytes of live uploads matched immediate filtering. Peak observed worker and speculative payloads were 33,554,232 and 133,889,556 bytes. The largest speculative step wrote 524,288 bytes.

A separate run on four logical CPUs of a Ryzen 7 PRO 2700 copied the eight Summit maps to a checking buffer in 16 alternating pairs. Each path produced 1,235,920,448 identical bytes. Median assembly and copy time was 43.01 ms through the old fallback and 15.64 ms with live uploads. The number of writes rose from 89 to 119. This comparison excludes the graphics driver, GPU and presentation.

## Native checks

The release build passed 105 renderer unit tests, 89 CLI tests and 21 native cases covering lighting, additive paint, rendering, mounts and decals. Six CPU replays covering full25, full29 and full36f matched all 5,646 state hashes. The 450-tick crossroads recording and the 1,080-tick movement recording in full36f also matched all events and twelve offscreen 1920 × 1080 PBR pictures, including ticks 430 and 449.

A separate native PBR probe played back views, poses, values and captions from full25, full29 and full36f with campaign transfers active. The first two comparisons used the earlier renderer and its direct references. The full36f comparison used the renderer with point shadow support and included the campaign decals. All 126 settled PNGs matched direct foreground uploads byte for byte. All 123 first draws after the three opening holds matched their respective settled pictures. Each of the 2,475 extra draws held a previous view unchanged during transfers.

| Campaign | Staged hits | Staged payload | Live uploads | Live payload | Speculative peak |
| --- | ---: | ---: | ---: | ---: | ---: |
| full25 | 45 | 283.77 MiB | 0 | 0.00 MiB | 126.08 MiB |
| full29 | 40 | 336.35 MiB | 15 | 121.42 MiB | 124.67 MiB |
| full36f | 44 | 383.75 MiB | 7 | 47.75 MiB | 123.00 MiB |

## Window measurements

The full36f movement recording ran for 1,080 ticks under a private headless compositor at 1920 × 1080 PBR on Linux, Vulkan and an RTX 3060. The baseline was fc1bd61 with 0194. The window builds differed only by this renderer change. Both builds used the same six physical cores, the same 250 ms rule watchdog and no audio or controller. The game crossed all five chapter boundaries at the expected ticks. Every recorded input and every state matched.

The cap is the compositor refresh rate. Each row summarises two runs in opposite orders using the same shader cache. Opening is the renderer hold after loading. RSS covers the engine process. Opening, peak RSS, interval p95 and the proportion of play intervals over target are medians. The table shows each run’s longest play interval with the starting tick, and each count of skipped poses.

| Cap | Build | Opening | Peak RSS | Interval p95 | Longest in play, ms at tick | Over 16.67 ms | Skipped poses |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 120 Hz | 0194 | 2.79 s | 2,016 MiB | 14.46 ms | 75.5 at 900, 76.3 at 900 | 0.9% | 12, 14 |
| 120 Hz | 0194 and 0201 | 4.79 s | 2,151 MiB | 14.39 ms | 85.6 at 360, 74.0 at 900 | 0.9% | 12, 12 |
| 60 Hz | 0194 | 2.34 s | 2,145 MiB | 18.36 ms | 73.2 at 900, 93.5 at 540 | 48.6% | 12, 17 |
| 60 Hz | 0194 and 0201 | 2.43 s | 2,116 MiB | 18.20 ms | 70.8 at 900, 75.4 at 900 | 49.3% | 12, 14 |

The heavier full29 Summit can leave more filtered images waiting. One additional run per build and cap used that campaign. The order reversed at 60 Hz.

| Cap | Build | Opening | Peak RSS | Interval p95 | Longest in play, ms at tick | Over 16.67 ms | Skipped poses |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 120 Hz | 0194 | 2.58 s | 1,964 MiB | 12.49 ms | 134.9 at 900 | 0.7% | 14 |
| 120 Hz | 0194 and 0201 | 2.55 s | 2,113 MiB | 12.34 ms | 104.6 at 900 | 0.7% | 12 |
| 60 Hz | 0194 | 2.33 s | 1,948 MiB | 18.88 ms | 121.2 at 900 | 48.1% | 13 |
| 60 Hz | 0194 and 0201 | 2.60 s | 2,085 MiB | 18.50 ms | 104.9 at 900 | 50.0% | 12 |

Each engine process exited successfully after its last state. Gamescope reported the child’s shutdown and then exited on SIGSEGV. The same headless compositor did this with only a successful shell command at both caps. The separate native image tests ran without Gamescope.

The heavier Summit paused for 30.3 ms less at 120 Hz and 16.3 ms less at 60 Hz. Its two runs still reached about 105 ms. The full36f comparison was mixed. The longest 120 Hz pause moved to tick 360 in one trial and stayed at the Summit in the other. The 60 Hz interval p95 still exceeded 16.67 ms.

One 120 Hz opening lasted 7.06 s, compared with 2.53 s on its repeat. Main thread samples during those holds showed about 6.69 and 2.41 s of CPU time and 106 and zero major faults. Live requests begin only after the hold. In full29, peak engine RSS rose by 149 and 137 MiB. The first district already showed a difference of about 107 and 160 MiB in median resident memory before the first transfer into a live scene. The full36f peak moved in opposite directions at the two caps. These samples do not isolate the cause.

## Where the remaining pauses occur

In two additional full36f runs with stage logging, the 120 Hz window claimed 40 staged images and 11 live uploads totalling 79,626,088 live bytes. The 60 Hz window claimed 27 staged images and 24 live uploads totalling 207,137,132 live bytes. All 51 jobs served the game in each run. Both released a partial transfer. The worker stayed below 32 MiB, the speculative payload reached at most 123 MiB and a speculative extraction sent at most 512 KiB.

These traces ran with other work on the host. Their timing does not enter the release table. At 60 Hz, preparing render assets at the five cuts took 31–63 ms of host time, including up to 29 ms submitting live texture data. Even the two cuts with no live upload spent 31–35 ms preparing assets. The game also replaced 113–156 distinct rigid meshes per cut. Freeing the game from one set of image copies still leaves work in both mesh placement and render preparation.
