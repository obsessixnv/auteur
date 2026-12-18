# 0237 · Build and inspect metric architectural detail

Provisional, chosen unattended on 18 December 2026.

The [architecture compiler](../../authoring/architecture/README.md) takes a seeded version-1 JSON drawing or equivalent Python dictionary. It emits ordinary local glTF, recipe, buffer and PNG files alongside a complete still world, an integration fragment and a machine-readable geometry report. The native renderer and simulation use their existing asset contracts. Both demonstration drawings are original work.

## Contract

* Assemblies place metric solids in right-handed local frames with Y up. Names select independent variation streams. Each assembly and material slot reserves a contiguous set of body IDs. Separate geometry by material and split batches at 20,000 triangles to preserve the authored bevels and narrow ribs through import. A box collider is opt-in. The fragment exposes only authored static bodies and lighting to the receiving game.
* Cut the wear into the silhouette where it matters at human scale. Fit wedge blocks around two circular centres at the spring of an arch. Use recessed beds in bonded masonry, true missing stones for broken profiles, raised relief, swept sections, turned flutes, folded leaves, linked catenaries and continuous surface transitions on fractured rock. Coarse and finished geometry share a drawing, cameras, lights and witness rays.
* Chart UVs in metres. Tapered bands develop as cone sectors by default. Leather and other continuous grain can request an integer number of turns. Bake one seamless height field per generated material. Its derivatives drive normals and cavity occlusion. Pack occlusion into finish red unless [depth](0172-relief.md) occupies it, in which case use a separate [occlusion image](0236-baked-occlusion.md). Local map sets can take the same slots. Keep generated assets outside the source tree.
* Reject collapsed faces, inconsistent normals, repeated directed edges, invalid UVs, budget overruns and identity collisions before publishing. Report the exact source item for triangle ranges. Test declared segments against the exported float32 triangles, with optional nearest-source and distance limits. Geometry sampling cannot certify swept motion or game collision.
* Pair native PBR pictures at identical eyes. The comparison checks the view, resolution, tick, sampling and model inventory against the exported meshes. Require positive model coverage, unchanged state across cameras for each build and actual visible change. The two builds can have different numbers of bodies. Their state hashes therefore need separate baselines. Judge artistry from the pictures.

## Evidence

Run from the repository root with a release `eng` supporting `survey`. `AUTEUR_ENGINE` may select a compatible build. The first command uses the CPU and actual native importer. The remaining checks need offscreen graphics. Output directories must be new.

```sh
python3 -B -m unittest -v authoring.test_architecture
python3 -B -m unittest -v authoring.architecture.picture_tests
python3 -B -m authoring.architecture compare scenes/architecture/gate.json target/gate-pair --views 1 2 3 6 --size 1920x1080 --jobs 3 --minimum 0.18
python3 -B -m authoring.architecture compare scenes/architecture/observatory.json target/observatory-pair --views 1 2 4 6 8 --size 1920x1080 --jobs 3 --minimum 0.18
```

Ten fast tests passed in 3.47 s on the development host. The opt-in negative picture controls passed in 4.31 s. The controls require failure for a camera looking away from the fixture and for a 100% sample-change demand that includes an unchanged sky. Tests also cover opposite directed edges across UV and material seams in exported solids, wrap continuity through six stations of a tapered handle, explicit source and distance failures, depth inversion, separate grayscale occlusion, invalid PNGs, a material swap with four identical native state rows and byte-identical single-worker and two-worker output.

The full runs used a GeForce RTX 3060, Vulkan and engine SHA-256 `ac038bd759d115dec0185f7a6b92a398eeb6286a7202c1e37c4f5b1d107af87b`. The [gatehouse](../../scenes/architecture/gate.json) took 67 seconds including both bakes and pictures. It passed 46 rays in each build and grew from 37,518 triangles in 47 batches to 477,412 in 85. The [observatory](../../scenes/architecture/observatory.json) took 65 seconds, passed 50 rays in each build and went from 54,232 triangles in 57 batches to 365,726 in 81. These durations measure offline production. They do not measure gameplay frame rate.

Each 1920 × 1080 pair sampled every third pixel on both axes at tick 0. Every view required at least 41,472 of 230,400 samples to change by eight encoded luma levels or more. Inspect each `blockout/view_ID/tick_000000.png` and `finished/view_ID/tick_000000.png` beside its raw survey. See `comparison.json` for exact hashes, camera settings and visibility counts.

| Drawing | View | Changed samples | Mean absolute luma change |
| --- | ---: | ---: | ---: |
| Gatehouse, approach | 1 | 138,017 | 19.27 |
| Gatehouse, lamp and jamb | 2 | 140,023 | 30.18 |
| Gatehouse, wings | 3 | 96,107 | 11.66 |
| Gatehouse, side of court | 6 | 157,061 | 19.61 |
| Observatory, armillary | 1 | 87,314 | 13.36 |
| Observatory, gears | 2 | 118,355 | 17.16 |
| Observatory, orbital cage | 4 | 127,614 | 21.59 |
| Observatory, bridge | 6 | 91,409 | 15.93 |
| Observatory, dial | 8 | 129,824 | 19.74 |

## Choices and limits

A single detailed gate left visible voids through the side arcades. Adding actual wings, piers and receding terraces gave the side assembly 9,578 nearest visible samples in the approach and 2,288 from the side. Flat dark cracks on otherwise perfect blocks failed close inspection. Chipping the arrises and filling selected joints with a recessed bed preserved the course rhythm at a distance. Using an independent random field for each texture would put wear and highlights in different places. The shared height field keeps them aligned.

For the second drawing, a different structure tests the same operations on articulated-looking static metalwork, steep terrain and curved guardrails. A slope cutoff per triangle left isolated white facets. Interpolating a shared elevation and slope field along each edge gives continuous snow boundaries. A matched render with only `world.reflections on` removed cleared dark speckling from the brass wheel on the tested renderer. The observatory omits that optional effect. The gate retains it on the wet court.

The blockout approximates gross masses and can omit intricate brackets, ironwork and cover. Both passes keep the light sources fixed. A positive image difference can come from changed shadows or weathering. Use the actual views and nearest-source measurements together. The fixtures are static studies. Their segments and optional box colliders make no promise of navigation outside the tested space.
