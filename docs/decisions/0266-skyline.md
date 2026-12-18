# 0266 · A horizon behind real buildings

Provisional, chosen unattended.

The street view in a rain study exposed only 666 of 36,864 survey cells to
open sky. After 66 ticks the count was 80. A new picture at infinity alone
left the nearest gables blank. The [offline tool](../../authoring/skyline/README.md)
therefore authors three distances together. A seamless panorama supplies
ambient colour and cloud light, nine meshes give the distant scene parallax,
and fitted trim can break the outlines of the actual neighbouring roofs.
No renderer, rule API or world format changes are needed.

## Drawing the distances

* A seeded Node volume integrates light through water density on an expanding
  grid. A second pass integrates the view along curved atmospheric layers.
  Close clouds have finer spacing. The key direction comes from `world.sun`.
  The moon or sun can be veiled. A warm break follows the principal bearing.
  A 3072 × 1280 opaque RGB8 image uses the existing
  [panorama projection](0151-panorama.md), 360° wide with the eye at .6.
  The upper hemisphere is complete and the cropped lower edge is dark.
  Draft uses 1536 × 640. Changing worker count leaves the sampling order
  within each ray fixed. Saved PNGs are the portable runtime assets.
* In the port, a chart lays out the banks, cut, crossings, cranes, spars,
  dwellings, drums and towers in nine 40° sectors. The opposite banks sit
  behind the brightest route marker. Upright workers' houses step down to
  the water and upper crossings rise over the cuts. Distant forms use
  `unlit` with baked directional colour and explicit atmospheric layers.
  Full-strength engine distance fog erased detail on the outer ridge.
  The first baked trial made the distant dwellings darker than the near
  roofs. Grading the layers and adding reflected city light gave median
  byte luma 36 nearby, 55 across the ravine, 71 on the ridge and 93 in the
  open sky in a west-facing 720p test.
* The nearer roof joins read their original assembly transforms and repeat
  stations. Their PBR sheet uses normal, metal and roughness channels with
  the red finish channel reserved for masked glazing. Dormers, chimney
  repairs, vanes, mullions, clock surrounds and spire ribs receive the
  host light. They add no lamps.
* In the alpine drawing, annular samples meet across all section boundaries.
  Assigning a separate square of rock to each triangle produced streaks at
  the rear rail. A continuous 4032 × 1024 atlas instead follows the terrain
  across every sector. It reserves 256 rows for the firs, crossing and
  relay tower. The rest interpolates the actual world grid, cuts smaller
  faults across the slopes and varies snow retention with elevation, slope
  and wind. Directional colour comes from broad and fine normals. The
  northern saddle leaves room for the instrument and its light.

The first sector is one stationary anchor with collision disabled. Other
surfaces are mounts. This changes the world state hash. Retain the host's
gameplay and inspect a new replay. The shells have simplified foundations,
backs and window interiors. They are intended for views near the centre.
The clouds and distant light are baked. Rebuild if the key moves. The
[irradiance fingerprint](0243-irradiance.md) includes the panorama even
when the new models fall outside the selected IDs. In the rain study the
old field failed the check. A new field covering 74,382 cells with 96
samples each passed and had zero clipped channels. Relocating the same
panorama without changing its bytes or projection preserved that result.

## Checks

Use the repository's Python and Node tools and a release engine with
`eng survey`. Choose empty destination names. The image checks use an
offscreen graphics adapter. They are separate from routine source tests.

```sh
python3 -B -m unittest authoring.skyline.test_skyline
python3 -B -m authoring.architecture build scenes/architecture/district.json target/district --jobs 3
python3 -B -m authoring.architecture build scenes/architecture/observatory.json target/observatory --jobs 3
python3 -B scenes/skyline/check.py target/district target/port-shots --jobs 3
python3 -B scenes/skyline/check.py target/observatory target/alpine-shots --jobs 3
python3 -B -m authoring.art_direction.pairs target/landscapes \
  --pair Port target/port-shots/before target/port-shots/after \
  --pair Heights target/alpine-shots/before target/alpine-shots/after
```

Seven source tests cover seams after rotation, worker independence, the
light projection, settings, merge collisions, output isolation, a roof join
and a generated mesh sector. The native check writes a static inspection
world in `stage/`, each PNG with its camera buffer in `before/` and `after/`,
the reusable fragment in `payload/` and measurements in `inspection.json`.
The generated six-camera script is only for inspection.

Require at most 60,000 added triangles, 24 batches and 16 MiB per example.
Each of the six matched PBR cameras must change at least 1% of its samples by
eight or more encoded luma values. Require at least one view with 500
landscape samples and one with 500 sky samples. At least 500 original
samples must belong to the focal assembly across the views and every one
must retain its original nearest surface. The checks measure coverage and
change. Inspect the pictures for composition, sun alignment and silhouette.

On the December 18 native run at 1280 × 720 with step 5, both fixtures
passed. Each frame had 36,864 samples.

| Host | Added triangles | Batches | Asset bytes | Smallest changed count | Retained focal samples |
| --- | ---: | ---: | ---: | ---: | ---: |
| District | 54,947 | 15 | 6,896,913 | 5,277 | 4,850 of 4,850 |
| Observatory | 47,788 | 9 | 12,853,880 | 11,102 | 8,996 of 8,996 |

A separate integrated rain replay used unchanged sun, fog, mist, weather
and exposure with a fresh diffuse field. The anchor was outside the selected
lighting IDs. The six gameplay cameras matched the original lens and timing.
The checkpoint still fired at tick 275. The street changed by 762 sampled
points at the eight-level threshold. The four combat pictures looking down
at the floor changed by 92–112 each. The 1% landscape threshold applies
only to the purpose-built inspection lenses.
