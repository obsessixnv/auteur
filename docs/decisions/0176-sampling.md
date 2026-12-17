# 0176. Preserve texture detail on retreating surfaces

Provisional, chosen unattended.

Looking down the Funeral Road, the gaps between cobblestones vanished well before the shape of the street did. A mip level selected for the longer dimension of a pixel's footprint can blur detail across the shorter dimension. The [surface sampler](../../crates/render/src/surfaces.rs) requests up to two anisotropic samples in the PBR mode. Keep ordinary linear filtering in balanced and judge modes, and honour the explicit base-level glTF sampler. The mip pixels, shader, effect clocks, package fingerprint and world fields are unchanged. The setting is local to the renderer. It can be reversed by removing the clamp override.

### Checks and trade-offs

Check a fixed street view on the RTX 3060 in the Vulkan backend. One process per variant renders a 1280 × 720 picture with a camera at (0.22, −3.04, 164.6), looking at (0.15, −3.53, 158.7), with a 49 degree vertical field of view. Render tick 91, then 256 single-frame submissions with readback, discard the first 32 measurements and seek back to 91. Require identical first and last RGBA. Repeat in reverse order. No shader compilation, stage creation or file loading is timed. In the stone patch [445,725) by [535,635), measure mean absolute adjacent differences of encoded luma (0.2126 R + 0.7152 G + 0.0722 B) along rows and columns. Require at least 3% more detail along each axis and under 17 ms at the 95th percentile on this fixture. A sharper patch by itself cannot rule out shimmer in movement.

| Clamp | Horizontal difference | Vertical difference | 95th percentile, first pass | Return pass |
| --- | ---: | ---: | ---: | ---: |
| 1 | 4.469 | 6.366 | 15.56 ms | 16.36 ms |
| 2 | 4.787 | 6.668 | 16.50 ms | 15.95 ms |
| 4 | 4.953 | 6.748 | 12.57 ms | 16.45 ms |

Each setting repeated its own exact picture. The static timings overlap and give no reliable ranking. In a separate moving 120-frame approach the four-sample candidate took 14.51 ms at the 95th percentile and the preceding engine 10.75 ms. A later 975-tick road replay including the opening used 16.66 ms at the 95th percentile with two samples and 19.61 ms with four in the earlier engine. Opening preparation and other changes differ between these builds. These play runs compare the combined builds and cannot isolate a sampler cost. Keep four as an experiment.

Run `cargo test --locked --release -p render --lib` plus `--test lighting --test relief --test mist --test capsule_shadow --test additive`. Require no skipped graphics fixtures. To compare a moving view, use the same Vesper Keep `arrival` inputs with `--render pbr` and `--render balanced`. Compare all 976 state hashes against the ordinary replay.
