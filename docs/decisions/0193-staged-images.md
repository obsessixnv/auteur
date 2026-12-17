# 0193. Transfer campaign textures in rows before a scene change

Provisional, chosen unattended.

[Refilling the lower levels](0188-standby-mips.md) lets a worker finish most of the filtering before a scene change. Transferring each full image to the GPU can still hold up the first view. Use some of the intervening draws to move that data. Keep [rigid geometry](0192-rigid-uploads.md) separate so the two costs can be measured independently.

## Scope and accounting

Only a window running PBR or Balanced with a campaign preparation worker can start [row transfers](../../crates/render/src/surfaces/prefilter/stream.rs). This excludes individual worlds, a single logical CPU, Judge, ray tracing and offscreen tools. Wait until the existing opening hold has ended. Follow the same order as the worker, with at most one partially written image. All writes happen during render extraction. The game still chooses the route, camera, inputs and timing.

Charge each speculative image before creating it. Count the full base and all lower levels at four bytes per texel, including levels held on the CPU as RGB. Keep the sum of those charges within 128 MiB. Both partial images and finished images that no chapter has claimed count. On a claim the texture joins the live scene's ordinary assets. Charge the next image only if there is room. Device replacement discards speculative handles. A failed prediction may tie up some of the allowance until the campaign ends. Driver alignment, transfer buffers, delayed resource retirement, scene assets and the other render targets are separate costs. This limit cannot guarantee that a given device will have enough free memory.

Transfer up to 512 KiB per extraction, using complete rows within each level. The largest accepted row is 16 KiB. Read the original RGBA base and unpacked lower levels directly. Reuse up to 512 KiB of CPU scratch for a masked colour or for expanding a packed lower level. Preserve the authored base alpha. Only the worker's existing lower-level buffers count against its 32 MiB limit. After the last row is queued, drop those buffers and return their capacity to the worker. Source pixels and a temporary masked map on the worker retain their existing lifetimes and limits.

## Visibility and fallback

A private handle has the same dimensions, format, level count, address mode and sampler as an ordinary [material image](../../crates/render/src/surfaces.rs). No material can reference the handle before the final row has been queued. Queue order keeps all writes ahead of the first draw that can sample the image. Live image reuse still takes precedence, including the pair of handles for masked emission.

Claim a finished transfer only on the ordinary request for a matching role, dimensions, complete pixel contents and optional mask, with mips enabled. A changed texture, a different route, an early cut or a missing GPU image leaves the ordinary CPU path available. An urgent request can consume the worker's result even during transfer. The next extraction then releases the partial image without publishing it. No game callback waits for a future image. A very short chapter or a full queue can leave most of the transfer cost at the cut.

## Checks

Run `cargo test --release --locked -p render --lib -- --include-ignored`. Compare each transmitted byte against the ordinary RGBA image at every level, including odd rectangular sizes, masked bases, varying base alpha and packed lower levels. Check the per-frame byte cap, the overall charge up to its last byte, a missing render resource, an early request, device replacement, a one-byte edit to either input, swapped dimensions, a base-only sampler and a different role.

Repeat the [six-chapter run](0174-prewarm.md) at 1920 × 1080 PBR under 120 Hz and 60 Hz headless compositor caps. Keep the 250 ms rule watchdog and compare every input and state. Report interval p95, longest play interval, skipped poses, opening and peak engine RSS. Separately compare the first and settled pictures with direct foreground uploads. Include repeated draws while later textures transfer to detect early publication or corruption of live materials.

## Results

The locked release passed 97 renderer unit tests, 20 lighting, additive, render and mount integration cases and 67 level and play tests. Two Vesper Keep builds matched every hash on the 976-state arrival and 1,081-state movement tapes. A separate CPU harness issued 412 material requests through ordinary, early and reordered visits. All 1,149,220,108 bytes submitted to a checking sink matched immediate images. The runs used 156 completed transfers, 121 worker results and 135 direct filters. Four requests interrupted an image already in progress.

The native PBR harness used the same views, transforms, values and captions as [0188](0188-standby-mips.md) in both campaigns. All 84 settled 1920 × 1080 PNGs matched direct foreground uploads byte for byte. All 82 first draws after the two opening holds matched their settled pictures. Every one of 1,650 additional draws that held a previous view while transferring later images stayed identical. On full29 this harness consumed 40 of 55 planned images, 336.35 MiB, and released a partial transfer. The earlier campaign consumed all 45 images, 283.77 MiB. Peak speculative payload was 124.67 and 126.08 MiB respectively. Submission cost on the CPU measured 0.690 and 0.606 ms at p95. This excludes GPU execution and is specific to these draws.

The [same release window comparison](0192-rigid-uploads.md) measured the additional effect of image transfers. The full29 runs use both compositor caps, the same six chapters and two warm repetitions per row. Every input and all 1,081 hashes matched. Opening, engine peak RSS and p95 are medians. Both longest play intervals and skipped pose counts are shown.

| Cap | Path | Opening | Peak RSS | p95 interval | Longest play intervals | Skipped poses |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 120 Hz | 0192 | 2.30 s | 2,116 MiB | 11.45 ms | 200.3, 200.8 ms | 18, 15 |
| 120 Hz | 0193 | 2.21 s | 2,112 MiB | 11.77 ms | 119.0, 117.2 ms | 13, 10 |
| 60 Hz | 0192 | 2.31 s | 2,104 MiB | 18.53 ms | 200.1, 224.4 ms | 16, 16 |
| 60 Hz | 0193 | 2.26 s | 2,078 MiB | 19.06 ms | 119.1, 116.1 ms | 13, 13 |

The Summit still produced the longest pause. The common frame interval carried a cost. Relative to 0192, p95 rose by about 0.32 ms at 120 Hz and 0.53 ms at 60 Hz. The 60 Hz distribution still exceeded the 16.67 ms target. These measurements do not establish smooth play on other displays or with higher geometry or texture costs.

A separate two-tick title check accepted the first control on tick one in all three builds. Initial process runs including private compositor launch, colder driver work, campaign loading and shutdown lasted 15.86 s at 0188, 15.60 s at 0192 and 14.27 s at 0193. Their opening holds were 7.77, 7.20 and 6.80 s. Single cold trials cannot establish a startup improvement.
