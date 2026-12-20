# 0244. Bake PBR materials at a declared physical scale

Provisional, chosen unattended.

A map that looks like a rubbed handle at 16 cm can read as fractured
rock on a wall. Make physical tile width and height range explicit
author inputs. Keep the existing import and renderer contracts. The
[offline swatch baker](../../crates/store/src/swatch/mod.rs) accepts
one local JSON recipe and writes a new directory of ordinary PNGs.
[Recipes and bindings](../../authoring/swatch/README.md) include stone,
two treatments of bronze, leather, cloth and a scan.

## Surface signal

The generated layers address a periodic lattice from texel centres.
Integral cell counts allow the warped position to cross a tile boundary.
Bed spacing, hammer spacing, hide grain and the number of threads over
the full width have minimum sampling densities. Smaller noise layers
fade away as they approach a single texel. At each woven crossing
integrate four samples of two arching yarns, using either plain or twill
order. A contact mask or a band across one UV axis limits the effect
of repeated handling. The material itself determines which high spots
smooth, lose oxide or develop fuzz. A wet coating changes colour,
roughness and slope. This is a fixed authored appearance.

Use finite differences of the 16-bit field in physical units. Wrap all
neighbours. In tangent space the slope terms are left minus right and
bottom minus top, scaled by the depth range divided by twice the texel
pitch. Green points towards the top of the PNG. For diffuse visibility
sample eight horizon directions at 1, 3, 7 and 15 texels. This local
estimate cannot see occluders beyond the tile neighbourhood. Keep
occlusion separate from colour and from [relief](0172-relief.md).
Only the colour PNG has an sRGB tag. The red byte in the runtime finish
is 255 minus the most significant height byte. Green and blue retain
their ordinary glTF roles. A fourth, independent
[occlusion map](0236-baked-occlusion.md) preserves the height channel.

Avoid a specular pinprick where an abrupt change of slope is too fine
to resolve. Estimate curvature from the difference of the two one-sided
slopes on each axis. Add one sixteenth of their combined local variance
to squared GGX alpha, capping variance at one, then recover perceptual
roughness by taking the fourth root. This is a conservative authoring
approximation. The renderer still filters the resulting normal and finish
maps independently. The manifest reports aligned square footprints over
the actual quantised source. It averages unit tangent vectors and
normalises their mean. It also reports root-mean-square roughness in
each footprint. The measurements precede mip quantisation, trilinear
blending and [anisotropic sampling](0176-sampling.md).

## Measured inputs and limits

Keep the [original CC0 cobblestones](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/vesper/ART.md#street-surface)
at 1024 × 1024. The dry conversion preserves every colour and ARM sample,
the 16-bit elevation and the measured OpenGL directions with their
declared X/Y scale. It reproduces both earlier normalisation and depth
packing pixel for pixel. Applying contact and water to a scan uses its
own elevation and occlusion. There is no procedural sharpening or
resampling step. The source's mean normal has a persistent tilt. Keep
it visible in the report.

Reject unknown recipe fields, bad ranges, unresolved pitches, unreliable
or inverted scan normals, mixed dimensions, animated PNGs and paths
escaping the specified source directory. Use at most 32 KiB of recipe,
16 MiB per input PNG and 2048² texels per tile. The most expensive case
holds a full tile in memory for wrapped derivatives. The authoring
directory includes separate height, roughness and metallic sources.
Ship only the four runtime images referenced by the glTF. A bake
refuses an occupied destination and writes its manifest last. An
interrupted write can leave a partial directory. Discard that output
and bake again in a new location.

## Reproduction

Run from the root with a native player, the pinned TypeScript compiler
and a graphics adapter.

```sh
cargo test --release --locked -p store --lib swatch::
cargo build --release --locked -p store --example swatch
bin="${CARGO_TARGET_DIR:-target}/release"
out=$(mktemp -d)
python3 -B authoring/swatch/check.py "$bin/examples/swatch" "$bin/eng" "$out/check" --profile
```

All six recipes use a 1024² grid. The five synthetic controls use the
same recipes, geometry and grid with the fine treatment reduced to zero.
Require all 33 recorded states to match each control and each raw
stream to match its picture run. There is one extra dry scan with
independent reference images. The test records the following evidence.

- Render native PBR at 960 × 540 and measure the central 384 × 240
  patch. Detail is the mean absolute difference of horizontally and
  vertically adjacent encoded luma, weighted 54/256 red, 183/256 green
  and 19/256 blue. Require more than 35% additional close detail and
  10% oblique detail against controls. Require more than two levels
  at close, oblique and intermediate distances.
- At picture 1 place both tile boundaries through the centre. Require
  the ratio of boundary to ordinary adjacent differences between 0.25
  and 1.6 for generated tiles and below 2 for the measured scan.
  Independently test continuity in both axes at 127 exact edge points
  within 0.001 per channel.
- Use the actual camera traces to reproject 5,760 points through the
  flat receiver into the next picture. The mean absolute luma residual
  must stay under 16, 7, 3.5, 3.5 and 2 at pictures 7, 14, 21, 27 and
  31 respectively. The early oblique views move highlights and include
  relief parallax. This residual includes both contributions. On the
  last half-pixel translation, also require a two-way bilinear residual
  below 2 on average and 8 at the 99th percentile over the central patch.
- Require generated tangent XY RMS in 0.05–0.4 at source resolution and
  under 0.04 over 64 × 64 footprints. Require mean perceptual roughness
  to move by less than 0.04. A perfectly flat normal would pass only the
  distance criterion.
- Budget 20 seconds per offline bake on the development machine. With
  `--profile`, time 128 draws at 1280 × 720, with a 16.67 ms p95 budget
  and import and warmup reported separately. Missing native evidence is
  a failure.

## Measurements on the RTX 3060

The development Vulkan run used the native player with occlusion from
[0236](0236-baked-occlusion.md). Each pair lists complete treatment
then coarse control. A single value is for the full treatment. The
last column is draw plus readback over the 128-frame path.

| Surface | Close | Oblique | Seam ratio | Pan p99 | Bake s | All PNGs MiB | P95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stone | 5.92 / 0.92 | 6.77 / 2.11 | 1.05 | 4.53 | 2.85 | 7.41 | 6.26 / 6.00 |
| Oxidised bronze | 4.90 / 1.86 | 8.25 / 5.15 | 1.00 | 5.99 | 2.53 | 7.83 | 5.31 / 4.58 |
| Polished bronze | 3.37 / 1.86 | 5.50 / 4.34 | 0.87 | 4.93 | 2.31 | 6.00 | 4.75 / 4.57 |
| Leather | 5.50 / 0.88 | 13.62 / 3.13 | 0.99 | 3.06 | 2.07 | 7.78 | 4.67 / 4.43 |
| Cloth | 4.03 / 0.12 | 5.52 / 0.24 | 1.18 | 1.74 | 1.96 | 7.41 | 4.60 / 4.44 |
| CC0 scan | 5.95 | 8.46 | 1.69 | 5.45 | 0.97 | 7.35 | 4.85 |

All eleven runs passed. Each of the 77 PNGs repeated byte for byte
in a separate bake. The largest mean residual across all materials
and controls at each motion sample was 12.12, 4.23, 1.90, 2.58 and
1.53 luma levels. The limited set of samples cannot exclude shimmer
on other camera moves or with a different scale or lighting setup.
A sharp image alone cannot establish artistic quality.

| Surface | Normal XY RMS, 1 texel | Normal XY RMS, 64² | Mean roughness, 1 texel | Mean roughness, 64² |
| --- | ---: | ---: | ---: | ---: |
| Stone | 0.2230 | 0.0128 | 0.5986 | 0.5995 |
| Oxidised bronze | 0.0999 | 0.0063 | 0.5344 | 0.5472 |
| Polished bronze | 0.0660 | 0.0049 | 0.3862 | 0.3929 |
| Leather | 0.2719 | 0.0078 | 0.5843 | 0.5891 |
| Cloth | 0.3195 | 0.0063 | 0.7778 | 0.7784 |
| CC0 scan | 0.3659 | 0.2539 | 0.6740 | 0.6774 |

## Mapped object

The [optional example](../../authoring/swatch/fragment.py) takes the
drive, foundation and dais from the
[observatory](../../scenes/architecture/observatory.json). It assigns
stone, oxidised and polished bronze and leather. Both variants use the
same geometry, raking light and 241-picture camera approach. At macro
range the varying radius of a lathed handle exposed UV jumps between
rings. Wrap the handle twice around every station using `turns=2` and
match its 48 sides to the adjoining fitting. A constant number of turns
trades some stretch on the wider ends for continuous grain. Disable
screen-space reflections in both variants. An independent comparison
with only `world.reflections` changed showed dark speckles on a gear
in this lighting setup.

```sh
python3 -B authoring/swatch/fragment.py "$out/check" "$out/full"
python3 -B authoring/swatch/fragment.py "$out/check" "$out/coarse" --coarse
for mode in full coarse
do
  d="$out/$mode"
  "$bin/eng" run "$d/scene.world" --levels "$d/game.levels" --rules "$d/rules" \
      --ticks 241 --hashes "$d/hashes" --trace "$d/trace" --pictures 1,61,121,181,241 \
      --out "$d/shots" --size 1280x720 --render pbr
  "$bin/eng" profile "$d/scene.world" --rules "$d/rules" --ticks 241 --frames 241 \
      --size 1280x720 --render pbr
done
cmp "$out/full/hashes" "$out/coarse/hashes"
cmp "$out/full/trace" "$out/coarse/trace"
```

All 242 states and trace records matched across 17 meshes with 58,576
triangles. With a 16.67 ms p95 budget, full and coarse measured 6.04 and
5.87 ms respectively. Import took 485 and 367 ms. First-picture warmup
took 1060 and 976 ms. One run per variant cannot isolate a speed penalty.
On picture 181, the handle rectangle starting at (365, 333) and spanning
520 × 141 pixels had adjacent differences of 6.76 versus 1.88. Its
mean luma moved from 54.95 to 56.00. On picture 61 the stone strip
at (248, 91) spanning 380 × 82 measured 6.66 versus 1.43. These are
observations of the mapped object. The panel test above owns the
repeatable thresholds.

A small swatch visibly repeats when mapped many times over an uninterrupted
wall. Keep prominent bands on appropriately charted parts. For a larger
area, author its full physical extent and check that the intended feature
sizes remain resolved. To undo, restore the previous image references,
UV mapping and relief setting. No world format, save or rendering change
is required.
