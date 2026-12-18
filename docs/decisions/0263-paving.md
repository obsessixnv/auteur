# 0263 · Give worked paving a worn tread and a rough, bedded edge

Provisional, chosen unattended on 18 December 2026.

The [architecture library](../../authoring/architecture/README.md#lay-weathered-paving) can dress `courses` with an opt-in `flagstone` finish. The [example](../../scenes/architecture/pave.py) takes the [district](../../scenes/architecture/district.json) as input and returns a separate drawing. Existing drawings keep their surfaces. A running world uses the usual static models, local PNG maps, box contacts and relief settings.

## Why the work covers geometry and finish

At a walking distance the straight bevels of wet stone caught the light as dotted white lines. The material repeated across unrelated joints. A close grazing view showed the same sharp reflection along the edges of several adjacent slabs. A darker bevel helped, but the exposed vertical face then produced a second, dark dotted line at the lip. Rolling the shoulder through the mortar removes that face from view in shallow joints. An isolated render of the channel traced another chain of bright spots to the bevels on the iron bars. Fourteen iron covers on each side now use flat crossbars, two longitudinal bearers, a diamond tie and hexagonal pins through each strap. The existing copper rails and ring stay in their original batch.

* **Cut.** Vary the width of each flag and the spacing and slope of successive joints. Neighbouring rows share the same sloping line. Stay inside the nominal outline. Trim corners, recede two intermediate points on each edge and vary the loss at the shoulder. A closed mesh uses 96 triangles. Normals turn gradually down the shoulder and use a separate return below it. The collision box stays flat.
* **Chart.** Use 16 independently seeded stones in one square atlas. Rows run from lightly used to polished. Columns retain increasing amounts of water. Estimate wear under each stone from the strongest author-specified traffic strip. Group damp regions at metre scales across neighbouring stones. Penalise repetition and turn the chosen chart in quarter turns. Keep the visible tread inside its chart with space for filtering. One cell spans about 0.89 m in the example, with 512 texels before the border. Slab dimensions stretch that nominal scale.
* **Finish.** Branch narrow fractures from a broken edge. Drag short groups of chisel marks across protected surfaces. Vary calcite deposits, pits and mineral grains at different scales. Foot traffic wears down the fine tooth and leaves more soil along the edges. At higher wetness, fill a fraction of the depressions to a local waterline. Those patches darken and smooth, while the sides stay rough. Derive the normal, cavity occlusion and inverse height for relief from this one wetted surface. No new shader path is needed.

The strips are a placement hint. They select one finish per stone. The atlas can repeat, especially on ordinary planar blocks that share the material. The baked water does not flow or react to rainfall at runtime. Very low texture resolutions are for geometry checks. Keep the finish at 2048 for close shots. Deep beds can still expose a side face. Inspect low, opposing views before adopting a different pitch or recess.

## Reproduce

From the repository root, use a fresh destination for each build. Set `AUTEUR_ENGINE` to a release binary and see [the build guide](../../BUILD.md) for the TypeScript compiler. The inspection with `--pictures` uses an offscreen PBR renderer. Omit that option to compare the exported geometry and asset inventory without a graphics adapter.

```sh
python3 -B -m unittest -q authoring.test_architecture authoring.architecture.test_navigation authoring.architecture.test_paving
python3 -B -m authoring.architecture build scenes/architecture/district.json target/district --jobs 3
python3 -B scenes/architecture/pave.py scenes/architecture/district.json target/paved --jobs 3
python3 -B scenes/architecture/check.py target/paved target/paved-walk
python3 -B scenes/architecture/check_paving.py target/district target/paved --pictures target/paving-pairs
```

Open `target/paving-pairs/index.html` to compare the same five views. [The check](../../scenes/architecture/check_paving.py) verifies the body rows, lamps, navigation adapter and all assets outside the paving, its mortar substrate and the iron grating. The [walk](0247-district.md) checks native supports and sightlines. Keep `gate/`, `gate.fragment` and `navigation.ts` from the same build when assembling a larger scene. Select `target/paved` as the district input and bake irradiance again after that substitution.

## Measurements

The 26 architecture tests passed on the development host. Both drawings passed 46 geometry probes. The decorated district passed 4,149 visible support checks at a maximum difference of 8.0 mm from the box surfaces, 10 native sights and two matching 3,601-state walks ending at `cae98aa55a970857`. The 126 supports, 79 obstacles, lights, material slots, copper mesh, route definitions and `navigation.ts` are unchanged. Only the worst measured visible support records differ in `navigation.json`.

| District | Control | Flagstone |
| --- | ---: | ---: |
| Triangles | 999,882 | 1,026,262 |
| Model batches | 387 | 387 |
| Five paving maps, including the editing height image | 6.60 MiB | 26.63 MiB |
| Asset folder | 89.07 MiB | 109.41 MiB |

The five district pairs shared their state and lenses at 1280 × 720. Of 36,864 native samples per image, between 4,391 and 15,835 changed by at least eight encoded luma levels. The development engine SHA-256 was `83868e46aaf14ea1e9fb391425603c02923a20f81092c3a923de93e3b962b240`.

A second comparison used the combined court at dusk with the same actors, lights, reflections, camera and input log. Rebuilding the 96-sample irradiance field counted 1,052,374 static triangles and 37 lamps, with no clipped channels. All 621 replay hashes matched the control. Six combat views and five fixed views matched by lens and state. The lowest camera was 0.395 m above the floor.

The following crop check tracks thin, cool highlights. On the final sRGB bytes, set `Y = 0.2126 R + 0.7152 G + 0.0722 B`. Count pixels where `Y ≥ 90`, `R − B < 22` and `Y` is at least 23 levels above the mean of pixels two rows above and below it. The rectangles use the top left origin and exclude the right and bottom limits. They were fixed on the original 1280 × 720 court capture before comparison.

| Tick | Rectangle [left, top, right, bottom] | Control | Flagstone |
| ---: | --- | ---: | ---: |
| 0 | [600, 417, 778, 484] | 129 | 17 |
| 66 | [28, 600, 464, 697] | 528 | 0 |
| 244 | [360, 219, 580, 260] | 120 | 4 |
| 244 | [356, 295, 426, 333] | 89 | 60 |

The count fell from 866 to 81. These windows also capture intended reflections on the copper, so inspect the actual pictures. Changed lens positions, lighting, input timing and output resolution require a fresh control. The separate district views above remain reproducible without the combined court.
