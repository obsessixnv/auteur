# 0204. Write common mesh layouts one vertex at a time

Provisional, chosen unattended.

The [texture upload measurements](0201-live-uploads.md) found two swaps where the window spent over 30 ms preparing assets after every needed texture was resident. Each of the five swaps also replaced 113–156 distinct rigid meshes. Bevy 0.20.1 fills its vertex buffer one attribute at a time. On the common textured surface, this traverses a large destination four times at a stride of 48 bytes.

## Ownership and ordering

The [window path](../../crates/render/src/assembly.rs) runs for PBR and Balanced. Keep the existing mesh creation, asset IDs, extraction order, local bounds, shader layouts and buffers. Reusing an already live handle from the previous chapter was rejected. In that experiment, ten of 42 native views differed by at least one pixel.

At the start of asset preparation, check for a rigid render-only mesh in the extraction. Accept an entire batch together only if there are prior general slabs for all its element classes and widths. The presence of these slabs also verifies platform support for packing those objects together. A cold layout, empty mesh, morph data, compressed UV range or unsupported allocator leaves the whole batch to Bevy.

Bevy still clears its displacement list and releases removed, replaced and re-extracted allocations. Keep the ID sets intact. Only the extracted vector moves temporarily, between systems within one render schedule. Put it back before mesh asset preparation. Use Bevy’s public allocator and preserve its metadata, vertex, index sequence, allocation settings, single growth transaction and upload order. Never keep a borrowed buffer, new owner, duplicate geometry or row cache between frames. The existing texture and worker limits are unchanged.

When the attribute widths are 12 and 12 bytes, or 12, 12, 8 and 16 bytes, use their actual stored order and write consecutive bytes from each source row. Validate all lengths before the first write. Unfamiliar and uneven attributes still go through Bevy’s general interleaver. Index bytes pass through unchanged. Bounds use Bevy’s metadata type and the ordinary unit UV ranges. The code relies on the allocation sequence and metadata conventions of the pinned version. Recheck both before updating Bevy.

## Replays and CPU checks

Run `cargo test --release --locked -p render --lib --test lighting --test additive --test render --test mount --test decals -- --test-threads 1 --include-ignored` with a native adapter. Run `cargo test --release --locked -p cli --bin eng -- --include-ignored` for the CLI.

The release control was `4863207` with 0201. The trial differed only in the window renderer. All 108 renderer units and 89 CLI tests passed. The release also passed 21 native cases covering lighting, additive paint, rendering, mounts and decals. The added tests cover empty and mismatched data, first use, morph and UV storage, extra attributes, signed zero, arbitrary float payloads and rows crossing 65,536 vertices. A separate application to `66cd4b0` also passed the 108 renderer units, 56 store units, 33 texture cases and all four mount cases including the native picture test.

Both release builds matched the reference state streams and events over 5,646 states. These cover the 450-tick crossroads recording and 1,080-tick movement recording in full36f, plus 975-tick arrival and 1,080-tick movement recordings in full25 and full29. The first low-priority full29 arrival control attempt stopped at tick 0 when the `vesper` watchdog reported 250.074 ms. Its repeat and the trial completed at the same 250 ms limit and CPU affinity. The failure predates any draw on the new path.

A separate attribute check exercised 6,168 layout and length combinations. All 2,048 compatible cases matched 9,474,048 reference bytes. All 4,120 unsupported cases declined before writing any byte.

A CPU placement probe replayed 42 camera poses in each of the three campaigns. Across the 15 district swaps, 2,039 newly assigned meshes carried 437,793,600 vertex bytes. The fast rows matched all 437,712,672 bytes of their reference output. The general writer handled 80,928 bytes of other layouts.

A second probe isolated changed model revisions, excluding interface and primitive geometry. It alternated the standard and trial writers 20 times per swap on one logical CPU. Each pair used the same mesh data and preallocated writable host buffers. Output had to match byte for byte before timing. The table sums the five district medians in each fixture. The trial took less time in all 300 pairs. These measurements exclude mesh construction, GPU staging and drawing.

| Campaign | Models | Vertex bytes | Standard | One pass | Reduction |
| --- | ---: | ---: | ---: | ---: | ---: |
| full25 | 641 | 135,751,584 | 60.91 ms | 27.27 ms | 55.2% |
| full29 | 669 | 141,790,320 | 54.25 ms | 30.55 ms | 43.7% |
| full36f | 684 | 160,165,008 | 69.65 ms | 35.47 ms | 49.1% |

## Direct host measurements in a window

A diagnostic build timed the allocator around Bevy's release, allocation and upload. The trial also included selection and restoration of the extracted meshes. Timers use the CPU wall clock. Concurrent asset work can overlap these spans. The larger asset span includes the allocator. Neither span measures device execution. Diagnostics ran separately from the pacing runs.

In the first 60 Hz pair all five district entries had the same counts, byte totals and texture work on the two builds. At 180, 720 and 900, the four, seven and eight needed texture uploads had finished earlier. Those entries still spent 28.59, 27.48 and 25.85 ms on meshes in the control. The trial took 15.27, 10.23 and 10.83 ms. The two remaining scenes still needed immediate uploads from prepared bytes. No entry fell back to assembling a large material image on the calling thread. All elapsed times below are milliseconds.

| 60 Hz | Meshes | Vertex bytes | Immediate uploads | CPU image fallbacks | Allocator control | Allocator 0204 | Assets control | Assets 0204 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 180 | 158 | 33,725,376 | 0 | 0 | 28.59 | 15.27 | 30.16 | 16.57 |
| 360 | 116 | 16,770,288 | 3 | 0 | 11.65 | 5.08 | 18.64 | 11.71 |
| 540 | 139 | 31,666,896 | 5 | 0 | 24.40 | 11.86 | 35.76 | 23.02 |
| 720 | 150 | 38,732,784 | 0 | 0 | 27.48 | 10.23 | 28.81 | 11.41 |
| 900 | 136 | 39,298,560 | 0 | 0 | 25.85 | 10.83 | 27.00 | 11.94 |
| Median | | | | | 25.85 | 10.83 | 28.81 | 11.94 |
| Total | | | | | 117.97 | 53.26 | 140.37 | 74.64 |

| 120 Hz | Meshes | Vertex bytes | Immediate uploads | CPU image fallbacks | Allocator control | Allocator 0204 | Assets control | Assets 0204 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 180 | 158 | 33,725,376 | 0 | 0 | 31.44 | 16.64 | 33.52 | 18.18 |
| 360 | 116 | 16,770,288 | 2 | 0 | 12.03 | 5.78 | 17.70 | 11.14 |
| 540 | 139 | 31,666,896 | 4 / 5 | 0 | 21.81 | 12.54 | 32.79 | 24.92 |
| 720 | 150 | 38,732,784 | 0 | 0 | 27.19 | 11.13 | 28.93 | 12.59 |
| 900 | 136 | 39,298,560 | 0 | 0 | 27.10 | 11.13 | 29.67 | 12.61 |
| Median | | | | | 27.10 | 11.13 | 29.67 | 12.61 |
| Total | | | | | 119.57 | 57.22 | 142.61 | 79.44 |

The first 60 Hz pair used six physical cores. The 120 Hz pair ran in reverse order on four physical cores. Repeating the 60 Hz comparison on those same four cores gave medians of 26.35 and 11.36 ms for meshes, and 29.94 and 12.93 ms for all assets. The two numbers in an upload or fallback column are the control and trial counts when they differed. Across all six diagnostics the campaign worker peaked at 33,548,768 bytes. Speculative payload reached 123 MiB and no extraction sent over 512 KiB.

All 15 matched allocator spans fell. Other work can still dominate a particular swap. In the 120 Hz trial, the simulation phase of tick 180 took 63.24 ms, even though its allocator span fell from 31.44 to 16.64 ms.

A live diagnostic also hashed the extracted IDs, sizes and allocation ranges in extraction order. All six openings agreed. Those hashes differed at all five entries between the two 60 Hz controls, and between the two 60 Hz trials. The windows had different counts of repeated and skipped poses. The live timings therefore cannot establish slot identity. The separate native checks below held the poses and draw counts fixed and compared their full slot records.

## Resident buffers and pictures

A separate native probe replayed the same 42 recorded camera poses per pair with campaign transfers active at 1920 × 1080. The PBR references came from direct foreground uploads. The Balanced reference came from the control. Each pair held the view between recorded poses to keep the number of draws identical.

All 168 settled PNGs matched byte for byte. All 164 first draws after the four opening holds matched the corresponding settled images. The first draw during each opening had unsettled pixels on both builds. All 3,300 additional trial draws stayed identical to their preceding settled views. The transfer peak stayed below 128 MiB with at most 512 KiB submitted per extraction.

At each view, a snapshot of every resident mesh recorded its asset ID and generation, element class, slab and range. All 122,556 rows matched. At each district entry the probe copied the newly assigned regions back from the device after the first draw. All 661,627,136 bytes across 8,154 regions matched the control, excluding only copy alignment padding. The trial path ran at all 20 entries.

| Campaign | Mode | Resident slot rows | New regions read | Vertex bytes | Index bytes | Bounds bytes | New bytes total |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| full36f | PBR | 30,975 | 2,082 | 160,193,904 | 17,066,940 | 43,776 | 177,304,620 |
| full29 | PBR | 30,597 | 2,037 | 141,819,216 | 15,535,716 | 42,816 | 157,397,748 |
| full25 | PBR | 30,009 | 1,953 | 135,780,480 | 13,798,644 | 41,024 | 149,620,148 |
| full36f | Balanced | 30,975 | 2,082 | 160,193,904 | 17,066,940 | 43,776 | 177,304,620 |

## Window pacing

The full36f movement recording ran for 1,080 ticks in each release comparison with audio and controller off. The machine used Linux, Vulkan and an RTX 3060. The game used 1920 × 1080 PBR under headless Gamescope. The refresh rates belong to the compositor. Each pair reversed order on its repeat, sharing one shader cache and the same six physical cores. Another CPU job briefly ran on logical core 7 during the first 60 Hz control at 11:50:55 UTC.

Opening measures the renderer hold after loading. RSS covers the engine process. The interval p95 includes the opening. The table gives both longest play intervals in milliseconds with their starting ticks, and both counts of skipped poses. The other figures are medians. The fraction over 16.67 ms counts play alone.

| Display | Build | Opening | Peak RSS | p95 interval | Longest play intervals | Over 16.67 ms | Skipped poses |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 120 Hz | Control | 2.55 s | 2,140 MiB | 15.09 ms | 115.7 at 360, 81.4 at 900 | 1.4% | 26, 13 |
| 120 Hz | 0204 | 5.07 s | 2,018 MiB | 14.53 ms | 123.1 at 360, 61.0 at 900 | 1.2% | 11, 7 |
| 60 Hz | Control | 2.75 s | 2,090 MiB | 18.49 ms | 81.9 at 900, 72.7 at 900 | 49.1% | 24, 14 |
| 60 Hz | 0204 | 2.50 s | 1,972 MiB | 18.59 ms | 71.9 at 540, 59.5 at 540 | 49.5% | 18, 10 |

Each release pair skipped fewer poses on the trial and three of the four longest intervals fell. The first 120 Hz pair went the other way at tick 360, from 115.7 to 123.1 ms. The 60 Hz interval p95 remained above 16.67 ms, with about half of all play intervals above target on each build. This is a reduction in mesh preparation work. District changes can still interrupt play.

The first 120 Hz trial held its opening for 7.60 seconds. Its repeat held for 2.54 seconds. Main thread samples during those holds showed about 7.18 and 2.44 seconds of CPU time and 102 and zero major faults. The diagnostic renderer used the standard allocator at opening and first selected the trial path at tick 180. These samples do not isolate the cause of the extra time at opening.

Two additional full36f pairs ran in Balanced at 120 Hz on four physical cores. The second pair reversed the order.

| Display | Build | Opening | Peak RSS | p95 interval | Longest play intervals | Over 16.67 ms | Skipped poses |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 120 Hz | Control | 2.73 s | 2,113 MiB | 15.92 ms | 93.8 at 180, 76.6 at 900 | 8.1% | 38, 11 |
| 120 Hz | 0204 | 2.81 s | 1,966 MiB | 18.25 ms | 72.7 at 900, 59.6 at 900 | 9.8% | 56, 7 |

One full29 pair ran in PBR at 60 Hz on four logical cores, with the trial first.

| Display | Build | Opening | Peak RSS | p95 interval | Longest play intervals | Over 16.67 ms | Skipped poses |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 60 Hz | Control | 2.69 s | 2,067 MiB | 19.86 ms | 94.1 at 900 | 49.4% | 17 |
| 60 Hz | 0204 | 3.42 s | 1,927 MiB | 20.19 ms | 88.7 at 900 | 50.5% | 22 |

The full29 Summit interval fell from 94.1 to 88.7 ms, while skipped poses rose from 17 to 22. In Balanced the longest interval fell both times. The interval p95 rose in both pairs, from 18.93 to 21.74 ms and 12.91 to 14.76 ms. The two trials skipped 56 and seven poses compared with 38 and eleven in their respective controls. These small samples support the narrower claim that the change reduces CPU work when replacing rigid meshes. They cannot establish smoother pacing under every cap or CPU load.

All 22 engine processes exited successfully. Their 1,018 input records and 22,522 states matched the references. They included one 450-tick crossroads run on each build and 20 movement runs, including six with diagnostics. Each movement recording crossed all five district boundaries at ticks 180, 360, 540, 720 and 900.

Gamescope exited on SIGSEGV after each engine process succeeded. An earlier headless compositor control running only a successful shell command did the same at both caps. The native image and buffer comparisons ran without Gamescope. An earlier launch stopped in the compositor before the engine started because its socket path was too long. A shorter private runtime path allowed the runs to proceed.
