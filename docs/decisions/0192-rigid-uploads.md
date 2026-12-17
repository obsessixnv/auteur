# 0192. Move immutable rigid geometry to the renderer

Provisional, chosen unattended.

Each rigid model already has its original checked geometry in the loaded world. The [surface batch](../../crates/render/src/surfaces.rs) makes a Bevy mesh once for the instances in that batch. With the default mesh usage, extraction cloned all vertex and index arrays again and the main world kept a second copy. Bounds were also being calculated from positions at each placement.

For ordinary PBR and Balanced rendering, calculate local extents once from the accepted positions when building a rigid mesh. Supply those bounds to Bevy and use its render-world-only usage so extraction can move the arrays. The mesh handle and bounds remain available to each instance. Mesh allocation order, transforms, visibility rules, materials and input stay unchanged.

Keep CPU data for the ray scene, the Judge renderer and models with alternate detail. The [detail report](../../crates/render/src/detail.rs) counts indices from both handles. Skinned models still use the original constructor because binding can move their vertices. This change only applies to nonempty imported geometry that the rigid batch owns.

## Checks

Run `cargo test --release --locked -p render --lib -- --include-ignored`. Compare positions, normals, tangents, UVs and index bytes across extraction in both eligible modes. Check local bounds before and after the move. Keep the tests for skins, level selection and hardware ray queries.

A release CPU probe rebuilt each of six Vesper Keep districts independently. It checked the above data across 5,248 rigid placements and 1,313 distinct model revisions counted once per district. Each district ran three times per strategy on two logical CPUs. Summing the district medians for calculating bounds and extracting mesh data gave 127.5 ms with both operations unchanged, 71.3 ms moving the arrays alone, 84.5 ms precomputing the bounds alone and 25.7 ms combining them. This excludes the original construction of the mesh, driver work and drawing. Live transitions can retain some earlier placements.

## Window and picture checks

A release build passed 94 renderer unit tests and all six lighting and additive integration cases. Two Vesper Keep builds matched their 976 arrival and 1,081 movement hashes. A separate native PBR check used [the 0188 camera samples](0188-standby-mips.md). All 84 settled 1920 × 1080 PNGs matched the direct uploads byte for byte. All 82 first draws after the two opening holds matched their respective settled pictures.

The 1,080-tick movement fixture crossed six full29 chapters in a private headless compositor on Linux with Vulkan and an RTX 3060. Compare identical release sources with and without the rigid geometry change, retaining 0188 in both. The cap is the compositor refresh rate. Each row covers two warm runs in opposite orders. Opening, engine peak RSS and p95 are medians. Opening measures the renderer's hold after campaign load. RSS excludes the GPU and compositor. Both longest play intervals and skipped pose counts are shown. Every recorded input and every state matched.

| Cap | Path | Opening | Peak RSS | p95 interval | Longest play intervals | Skipped poses |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 120 Hz | 0188 | 2.31 s | 2,235 MiB | 11.44 ms | 216.4, 225.0 ms | 16, 20 |
| 120 Hz | 0192 | 2.30 s | 2,116 MiB | 11.45 ms | 200.3, 200.8 ms | 18, 15 |
| 60 Hz | 0188 | 2.39 s | 2,195 MiB | 19.67 ms | 221.7, 217.0 ms | 18, 17 |
| 60 Hz | 0192 | 2.31 s | 2,104 MiB | 18.53 ms | 200.1, 224.4 ms | 16, 16 |

Median engine peak RSS fell by about 119 MiB and 91 MiB at the two caps. The longest interval still occurred on entering the Summit. The memory reduction was more consistent than the effect on that interval. One additional 0192 trial received SIGTERM after all five exits and before the final report. Its log contains no engine error or watchdog message. The cause is unknown. The table includes a complete rerun with the original inputs.
