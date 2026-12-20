# 0294 · Reuse exact sRGB rounding while filtering textures

20 December 2026. Extends the CPU filter used for material uploads.

A large level may prepare hundreds of colour maps before the first frame. The scanline filter already reads the original texels once and sums them in linear space. Converting every colour channel back to an sRGB byte called the inverse transfer function at every output sample.

Divide the unit interval into 8,192 equal bins. Their endpoints are exactly representable. Store the rounded byte at each endpoint using the pinned Bevy transfer function. The curve increases monotonically. If the two endpoints agree, every linear value between them rounds to that byte. Otherwise run the original conversion at the actual sample. The table occupies 8,193 bytes once per process. Interpolation between rounded bytes would lose boundaries.

When a destination column covers an integer number of source texels, use the fixed stride to index the existing scanline integral. Fractional horizontal edges and vertical carry keep the same area accounting. Keep all accumulation, normalization and channel rounding unchanged for normals and finish maps.

## Checks

Run `cargo test --release --locked -p render --lib surfaces::`. The table check compares 65,537 evenly spaced floats and both immediate neighbours, plus 17 floats around every mathematical half-byte boundary. The 55 material tests include an independent area integrator, staged uploads and the sequential and parallel paths.

A separate local release harness compiled the old and new filter together. It compared all mip bytes for deterministic random inputs, both three- and four-channel outputs and all three map kinds. Sizes covered every width 1–48 by every height 1–31, plus 2,048², 2,048×1,581, 2,000×1,100, 1,024×512, 512×1,024, 257×1,024, 1,023², 1×1,024 and 2,048×1. The nine larger cases ran twice with the order reversed. No bytes differed. Summing only time spent in the filter for those larger cases gave 8.44 s before and 4.37 s after. This measurement excludes loading, driver work and window startup.
