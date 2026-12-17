# 0171. Check campaign meshes concurrently and reuse live material images

Provisional, chosen unattended.

[Campaign model sharing](0166-campaign-models.md) still checks hundreds of different meshes before play. [Masked emission sharing](0168-emissive-maps.md) initially rebuilt each chapter's material library. Keep the validation, fingerprints, mip filters and timing rules intact.

## Campaign reads

The [package reader](../../crates/store/src/package.rs) can check up to four independent new static meshes at once. Fewer than eight jobs, single-core machines or unavailable worker threads use the ordinary synchronous reader. Each worker uses the same importer and its own package path gate. It records every dependency. The world reader still consumes results by stable owner ID, rechecks paths, and reports the first error in that order. Unused speculative results are discarded. The campaign keeps only the models consumed by the ordinary parser. As in 0166, authors should finish writing a package before opening it.

Workers share the [exact PNG decode table](../../crates/store/src/model/surface.rs) for this import. Its 64 MiB source and 4,096 image limits still apply. The first normal use validates every pixel even after the same image has supplied a colour. Other uses of those identical pixels can share the validation. Each mesh still checks its sampler and hashes its original bytes. The workers join before world construction continues. No editor reload can reach the old table.

## Drawing

Each [stage](../../crates/render/src/surfaces.rs) can reuse an image while the original pixels and image handle have live owners. A shared allocation matches immediately. Independent allocations must agree byte for byte. Role, dimensions and mip policy still distinguish sources. Masked emission uses the resulting pair of image IDs. Only weak references cross the batch boundary, and the next placement prunes dead entries even for an empty scene. Handles never cross stages. Mesh and material parameters remain local to the ordinary drawing batch.

A batch reserves image IDs in spawn order and [filters](../../crates/render/src/surfaces/mipmap.rs) large new textures independently on up to four threads. Each image keeps its original scanline order. Images smaller than 16,384 texels take the inline path. Every image is installed before drawing. There is no background job competing with ordinary movement or simulation.

## Checks

Run the following release checks on the same machine before and after the change.

```sh
cargo test --locked --release -p store --test textures --test package
cargo test --locked --release -p cli --bin eng levels::manifest::tests
cargo test --locked --release -p render --lib surfaces::
cargo test --locked --release -p render --test lighting -- --test-threads 1
```

[Sixteen model references](../../crates/store/tests/textures.rs) must return the same complete worlds and inventories as a serial read. The check changes samplers, removes a dependency, and plants two faults. Each of four independent opens must name the same first failing owner as the serial reader. The [upload checks](../../crates/render/src/surfaces/mipmap/tests.rs) require every mip byte of nine independent images to match sequential filtering. The [surface checks](../../crates/render/src/surfaces.rs) cover live handle reuse, one-byte changes, sampler changes, separate stages and eviction after the last owner disappears.

The six-district Vesper Keep fixture used 496 distinct static mesh imports. Three alternating pairs of fresh processes on Linux used a warm filesystem, the release build and the command sequence in 0166. Require at least 30% lower median time to `ready 0`, less than 25% growth in median peak resident memory and identical hashes. The median fell from 7.913 s to 2.878 s. Peak memory rose from 446.8 MiB to 485.2 MiB. All 143 hashes matched in each pair.

A separate CPU probe compared 4,026 new or changed textured placements across the six chapters. It retained only the images owned by current paints. Every source and masked image had identical bytes, mip counts, extents, formats and samplers. Across three pairs on four logical CPUs, preparing the five chapter changes took a median 2,081 ms in independent sequential batches and 299 ms with live images and concurrent filtering. New uploads fell from 93 images totalling 276.6 MiB to 23 totalling 75.1 MiB. These timings exclude the driver, shader compilation, readback and presentation.

A diagnostic build measured each successful script interval using the existing deadline and the instant sampled by the watchdog's final check. The original 250 ms budget stayed in force. A complete recorded playthrough reached all six chapters, won after 59,820 ticks and matched all 59,821 recorded hashes. The median rule interval was 0.789 ms, p95 was 1.407 ms and the maximum was 12.060 ms. The first call at the summit, global tick 52,437 and local tick zero, took 1.810 ms. An earlier run had timed out at that same boundary. This replay could not reproduce that failure or establish its cause.

Three fresh 1920 × 1080 PBR process pairs used the same six chapters with weather and the overlapping panorama. A diagnostic copy of the rules requested each normal exit on local tick 59. Each 360-step run requested pictures at local ticks 1, 2, 57, 58, 59 and the next step. The five entry requests include GPU settling, readback and PNG output. Their median sum fell from 3.151 s to 0.755 s, with all 361 simulation hashes identical in every run.

The strict repeat check found a pre-existing variation at one output pixel. Two independent runs of the original engine differed by one red code at (512, 1000) in three Nave pictures. The first two changed runs each matched one complete original picture set byte for byte. The third showed the same single-pixel variation at different ticks. This remains a repeatability failure at the final render. No image comparison threshold was relaxed.

One additional diagnostic run using concurrent imports and live images with sequential mip filtering hit the watchdog at Road tick 14 during system I/O pressure. The guard measured 250.070 ms. Neither a script cost nor an external stall has been isolated as the cause. The timeout remains open.

## Preparing the sky

Provisional, chosen unattended.

A cold camera also samples its [backdrop](../../crates/render/src/style/sky.rs) and [lighting](../../crates/render/src/style/ibl.rs) on the CPU. Divide each cube into scanlines. The caller and up to three scoped workers each write disjoint rows. Each pixel still evaluates its directions in the original order, with the same linear conversion, integration weights, half-float encoding, face order and mip layout. A cube requiring fewer than 32,768 angular samples stays on the caller. A thread creation failure leaves the remaining rows for the caller. The largest lighting scratch array is 98,304 RGB triples of 32-bit floats, or 1.125 MiB. No worker survives a cube.

Run `cargo test --release --locked -p render --lib style::`. Check the row layout at side lengths 1, 63 and 101 with one and 512 samples per texel. Keep the existing independent lighting integral and energy tests. For a release comparison, run the two versions of the camera setup on the same loaded horizon and require the dimensions, formats, mip counts, data order, samplers and every byte in the skybox, diffuse map and eight specular levels to match. Target a 30% reduction in median elapsed time on four logical CPUs. Across five alternating Vesper pairs the median fell from 583.4 ms to 173.5 ms. On one logical CPU the median rose from 558.0 ms to 577.1 ms. All 8,137,224 bytes matched in every pair. A painted sky, a 1,024-pixel mirrored cube and a cropped odd-width strip also matched exactly on both configurations. These times exclude rendering and file reads.

## Decoding different materials concurrently

Provisional, chosen unattended.

Meshes near one another in owner order often use the same material. Early workers can spend most of an image decode waiting for the first worker. Interleave up to four contiguous blocks of owners. When a job fails, keep every earlier owner in the queue. The parser still reports the first error in stable owner order. Under the existing byte and image limits, reserve a slot for each exact PNG source. Release the table lock before decoding or waiting on that slot. Only successful decodes publish an image. Invalid files still follow the ordinary error path. Each reference keeps its sampler and still contributes all original bytes to its mesh's revision.

[Static mesh validation](../../crates/store/src/model.rs) checks the source, any rescaling and any reduction as before. [Tangent generation](../../crates/store/src/model/basis.rs) validates each new frame. It can only change an index when it appends a vertex for a seam. Check the topology again when that happens. When the geometry and indices stay unchanged, the preceding topology check is sufficient. The rig loader, simplifier and dynamic checks retain their original validation.

Run the store tests above plus `cargo test --release --locked -p store --lib`. Include a later missing recipe in a different worker's first block as well as an earlier invalid normal. Repeat the check against the serial reader. Require identical worlds, complete inventories and errors.

Five alternating pairs of fresh processes read Vesper Keep's six worlds with 538 distinct imported meshes. This was an optimized Linux CPU probe on four logical CPUs with a warm filesystem. It timed the package read through construction of the last world. Require at least 10% lower median time and under 10% growth in median peak RSS. The median fell from 2.682 s to 2.303 s. Peak RSS was 443.3 MiB and 438.9 MiB respectively. Aggregate time waiting on texture locks fell from 894 ms to 319 ms across those workers. Four meshes split along tangent seams and repeated their topology checks. Original-byte fingerprints and inventories matched on every read.

Three pairs on the earlier six worlds fell from 2.625 s to 2.244 s. Three pairs on a heavier single district with 391 distinct meshes fell from 2.550 s to 2.049 s. Complete worlds and file lists for all thirteen fixtures also matched direct independent loads. These are asset-read timings, excluding rule compilation, rendering and presentation.
