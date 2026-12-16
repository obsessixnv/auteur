# 0168. Share masked emission images within each batch

Provisional, chosen unattended.

With `N.emission R G B mask`, the renderer multiplies the model's colour map by the red channel of its finish map. The strength belongs to the material. Distinct meshes can have the same masked image, even with different tint, strength, UV animation or roughness.

The [surface batch](../../crates/render/src/surfaces.rs) already shares uploaded sources by exact pixels, map role, dimensions and mip policy. Use the resulting colour and finish image IDs as a pair. The first use computes the original integer channel product and full mip chain. Every subsequent use in the same batch holds another reference to that image. Unmasked emission keeps using the original colour image. Entries expire at the end of the batch. The table retains no GPU handles across cuts, reloads or seeks.

Keying by model revision would miss different meshes using the same two maps. Keying by colour alone would apply the wrong mask when the finish changes. Using the upload IDs also avoids repeatedly comparing large source buffers.

## Checks

Run `cargo test --release --locked -p render --lib surfaces::`. The masked emitter test uses different revisions, tints, strengths and independently allocated pixels. It requires one shared image for the identical sources, fresh images for a one-channel change in either map or a change to the mip policy, exact arithmetic on the resulting pixels and a fresh upload in the next batch.

A release-mode CPU check exercised the six Vesper Keep districts in order. For each new or changed textured body or mount, the check called `Batch::spawn` once. It compared two runs, one flushing the new table before each spawn to reproduce the previous behaviour, the other keeping the table until the end of the batch. The comparison required identical dimensions, format, sampler, mip count and all image bytes, with at least 50% fewer masked images and at least 25% fewer prepared bytes in each batch.

| Entry | Masked images before | Shared | Image data before (MiB) | Shared (MiB) |
| --- | ---: | ---: | ---: | ---: |
| Road | 59 | 4 | 166.7 | 62.6 |
| Ward | 55 | 3 | 264.1 | 59.8 |
| Nave | 35 | 3 | 133.2 | 53.1 |
| Flood | 31 | 3 | 125.2 | 57.1 |
| Stair | 28 | 2 | 103.2 | 41.1 |
| Summit | 46 | 4 | 142.2 | 65.5 |

All 350 original images matched. The six batches contained 3,926 body or mount placements. Together they prepared 339.2 MiB of image data with sharing, down from 934.8 MiB. These totals count all base maps and mip levels across the batches. They measure cumulative data prepared for upload. Peak GPU residency depends on the lifetime of the drawing entities.
