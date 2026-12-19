# 0272 · Cut and paint stained glass from one drawing

Provisional, chosen unattended on 19 December 2026.

The [architecture library](../../authoring/architecture/README.md#cut-stained-glass) can fit a window to a convex opening. A `Cartoon` is the full-size drawing used by a glazier. The [district example](../../scenes/architecture/glaze.py) gives the approach a twelve-point rose. Beyond it a boat, a bell and a returning bird share a line of waves under a crescent. Simpler amber diamonds mark the side buildings. All seven designs share one 2048 × 2048 atlas.

## What survives a change of window

* Paint a polygon or a stroke in drawing order. Raise a stroke to give the lead a low crown and two sloping wings. A straight score that reaches both edges of an existing piece splits it. This permits a short cut to meet an earlier long one. Close each piece at the back and around its edge, vary its front slightly and add a bead of solder at score intersections.
* Use the same coordinates for the mesh and the colour, normal and finish maps. A stretched atlas box originally gave the same pixel width to vertical and horizontal strokes. The test packs a square into 256 × 64 texels. A stroke one eighth of the drawing wide must cover 32 columns or eight rows. Measuring distance in the drawing fixes the width. Reject a box that receives no texels.
* Keep each assembly's original material slots when substituting local `finishes`. The two stained models replace the original glass at IDs 11944 and 14344. The chapel's three central mullions and twelve crossbars leave iron model 14296. All three models still fit in their respective batches. Other assemblies retain the original glass.
* The first full build failed the chapel sightline. The ray passed through the space formerly occupied by the centre mullion. Keep its eye, target and projected coordinates fixed and require the bell pane itself. The first hit moved 47.2 mm back, within the 40–55 mm recess check. From the gallery the rose moved 0.26 mm along the ray, within 10 mm. The [comparison](../../scenes/architecture/check_glazing.py) requires identical remaining navigation records and byte-identical movement rules.

The material is opaque. Emission suggests backlighting. There is no view through the glass or coloured transmission of a lamp. Fit a backing behind the joints. The raised lead faces the front. Rebuild any linked irradiance or camera clearance data after changing the models.

## Reproduce

Use fresh destinations from the repository root and a compatible [release engine](../../BUILD.md) selected by `AUTEUR_ENGINE`. Only the last command needs an offscreen graphics adapter. Omit `--pictures` and its path for a CPU comparison.

```sh
python3 -B -m unittest -q authoring.test_architecture authoring.architecture.test_navigation authoring.architecture.test_paving authoring.architecture.test_glazing
python3 -B scenes/architecture/pave.py scenes/architecture/district.json target/paved --jobs 3
python3 -B scenes/architecture/glaze.py scenes/architecture/district.json target/glazed --jobs 3
python3 -B scenes/architecture/check.py target/paved target/paved-walk
python3 -B scenes/architecture/check.py target/glazed target/glazed-walk
cmp target/paved-walk/states.log target/glazed-walk/states.log
python3 -B scenes/architecture/check_glazing.py target/paved target/glazed --pictures target/glazing-pairs
```

Open `target/glazing-pairs/index.html` to compare the original PBR pictures at 1280 × 720. Each build has its own verified 96-sample bounce field. The checked pairs share time, lens, state and a five-pixel sampling grid. Indirect light alone could change a wall with the window hidden. Require at least 16 samples where the intended window model is nearest in both pictures, with at least half changing by eight or more encoded luma levels. The last column gives the lower decile of colour texels per screen pixel on the visible new window model.

| View | Changed / shared glass samples | Changed / 36,864 scene samples | Texels per pixel |
| --- | ---: | ---: | ---: |
| Quay | 46 / 52 | 116 | 7.20 |
| Gallery | 97 / 105 | 150 | 4.27 |
| Gate rose | 3,160 / 3,343 | 3,307 | 0.83 |
| Chapel stair | 1,041 / 1,130 | 1,779 | 3.46 |
| Three lancets | 13,311 / 13,918 | 16,528 | 1.78 |
| Oblique | 11,993 / 12,511 | 15,567 | 1.13 |
| Bird | 12,553 / 12,893 | 15,396 | 0.75 |

From the quay the alternating red and blue lights separate the rose from the amber windows. At the stair the lamp washes over the lower half of the bell. The eye and head feathers remain distinct at about one metre, though the closest bird and wheel shots magnify the map. The pictures need a separate judgement on style.

## Measurements

On Linux with a GeForce RTX 3060 and driver 610.57.04, the engine SHA-256 was `fb1f43df6150e5c58503dedeb0c321a906e044a3590b4a300f66fdc14b7ce3be`. The 34 CPU tests and the separate `authoring.architecture.picture_tests` passed. The stock and [weathered](0263-paving.md) districts each reproduced all 1,248 files from the earlier controls. Two independent builds with seed 371061 and three and two texture workers respectively matched all 1,252 glazed files. The SHA-256 of `report.json` was `d7fe6c26919ac9b9016242bed5395a9387ee6e01b8b640f39eee78785b2eb433`.

The swap increased the triangle count from 1,026,262 to 1,042,401 under a 1,195,000 budget, keeping 387 batches. The asset folder grew from 109.41 to 129.55 MiB. The three runtime maps account for 17.06 MiB on disk, or 18.91 MiB with the editing height image.

Both districts passed 46 geometry probes, 4,149 visible support checks within 8.0 mm, ten native sights and the [one-minute walk](0247-district.md). All 3,601 state rows matched. That static hash excludes lens motion, so the walk also checks the camera positions and the native first hits. A second render reproduced all 14 PNGs and the comparison report byte for byte. Negative controls rejected a missing sight, a 1 mm target edit, a different first surface, a misplaced window, an invisible subject and identical pictures.

## In the crossing

The [courtyard builder](../../scenes/courtyard/make.py) takes the same output through `--district target/glazed`. A local comparison used `--draft --wardrobe --sway --bake` for both districts, keeping the full-size architectural maps. The 18 December input recording with SHA-256 `8fdbde3898661e75454a0d0f8b835c662a33df52bc7f407bd7765d89d457ccfb` reached the checkpoint at 247 and rang the bell for a win at 3,101. The two versions matched all 3,601 state rows, ending at `257ff99d01434ed3`. Six matched player pictures cover ticks 0, 1, 66, 3,010, 3,101 and 3,600. The character partly covers the central pane on the landing. Both versions also showed stretched clothing at tick 0 that cleared at tick 1.

Use the recording for the matching rules. An earlier input reached the chapel on the earlier rules and caught on a stair rail in both newer builds. At four late pictures the two newer builds showed no change in sampled luma because the camera missed the windows. The separate district comparison above is reproducible without either local recording.
