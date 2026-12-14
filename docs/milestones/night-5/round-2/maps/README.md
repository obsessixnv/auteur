# Painted detail during camera movement

[The first full run](nudge.txt) passed 24/24 camera shifts. The
single-level control reproduced all 49 of the critic's original PNGs,
including tick zero. Each upper board spanned 77–275 pixels.

| On the two large boards | Explicit LINEAR | PBR default |
| --- | ---: | ---: |
| Pairs with 16 or more swings of at least 40 levels | 21/24 | 0/24 |
| Pixels changing by at least 40 levels (319,402 tested) | 1,186 | 0 |
| Pixels changing by at least 24 | 7,207 | 61 |
| Largest luma change | 114 | 34 |
| Largest mean change in one row | 40.31 | 9.27 |

In seed 86423, compare the lines on the left of the sun and the 07.
The tiny year under the mountain remains hard to read. Filtering softens
the fine strokes, especially at the smallest sizes.

| Tick | Explicit LINEAR | PBR default |
| --- | --- | --- |
| 45 | [![Control at 45](before-45.png)](before-45.png) | [![Filtered at 45](after-45.png)](after-45.png) |
| 46 | [![Control at 46](before-46.png)](before-46.png) | [![Filtered at 46](after-46.png)](after-46.png) |

*Would a blurred or blank surface also pass?* All 144 sign samples
in the repaired run passed both the contrast and the artwork checks.
The weakest title range was 86 and the lowest title correlation 0.9046.
All 48 blurred title controls failed the
same contrast check.

The repeated PBR frames matched 49/49. The judge frames matched
49/49 with and without explicit LINEAR. All five takes matched all
49 state rows of the plain replay. Including startup and PNG output,
the 512 × 288 PBR means of 76.1 ms for the control and 49.8 and 56.6 ms
for the repaired renderer **exceeded the 40 ms film budget**. Judge
means were 29.7 and 28.8 ms. These short runs include cold starts
during other builds. They do not measure warm rendering throughput.

## Limits set before the repair

Reproduce the critic's 24 seeds (86401–86424), both pictures at
512 × 288 and the same vertical translation of one eighth of a pixel.
Use the Cima Alta boards and their unmodified original maps. The camera
distance, subpixel origin and projected width vary with the seed.
Allow 180 seconds per film. A missing picture or empty mask fails.

- Keep the critic's mask inside the upper two boards and use the same
  integer luma, (R + 2G + B) divided by four and rounded down. Fewer
  than 16 pixels may swing by at least 40 levels per pair. Require all
  24 pairs to pass. Also report the count at 24 levels, the peak and
  the highest mean absolute change on any masked scanline.
- A blank board would give zero change. On each picture separately
  require a 95th to 5th percentile luma range of at least 75 on
  CIMA ALTA and 28 on the emblem and the smaller 07 board. Correlate
  the projected source artwork with the picture in each interior.
  Require a Pearson coefficient of at least 0.70 for CIMA ALTA and
  0.45 on each other board. A second PBR take must repeat every PNG
  and state row. Keep the existing coloured flask controls in both modes.
- Test the actual bytes handed to the renderer against independent
  direct integration in double precision for 24 or more seeded textures
  of each kind. Include odd rectangles, single rows, single columns,
  powers of two and mixed aspect ratios. Allow one byte level per
  channel after encoding and rounding. Require byte-exact originals,
  the full chain to 1 × 1, unchanged judge uploads and repeat addressing.
  Allow 60 seconds for the CPU tests after compilation.

## Reproduction

Use a fresh output directory and the local FFmpeg installation.
Run these commands from the repository root. The camera test needs a
graphics adapter. It uses Python's standard library and runs five short
silent films and one replay without rendering.

```sh
cargo test --locked -p store --test textures -- --nocapture --test-threads=1
cargo test --locked -p render --lib surfaces:: -- --nocapture --test-threads=1
cargo build --locked --workspace --bin eng
python3 -B docs/milestones/night-5/round-2/maps/nudge.py target/paint-test
```

[The test](nudge.py) copies the original models into two directories.
The control specifies glTF `minFilter` 9729 (LINEAR) on all maps.
The second directory uses the original files verbatim. It checks every
state row against the plain replay. The judge path should give identical
PNGs in both cases. The physical path should change on every frame and
repeat all frames in a new process. Add `--critic <original-pbr-dir>`
to check the original local inputs and control pictures byte for byte.
Use `--measure <png-dir>` alone to print observations on an existing take.

For the comparison with the source, read the face positions and UVs from
the mesh, then integrate the original painted luma under each screen
pixel. Compare this with the observed luma inside the face. The metric
measures preservation of artwork and does not establish that a viewer
can read every letter. A negative control averages each title sample over
a 9 × 9 neighbourhood before measuring contrast again. Require the same
75-level limit to reject every blurred title.

## How the filter works

The [filter](../../../../../crates/render/src/surfaces/mipmap.rs)
integrates every destination texel over the original footprint,
including fractional edges. Only one floating-point row per level and
one row of source sums are retained. The renderer gives Bevy the original
texels first, then progressively smaller levels through 1 × 1. Its linear
sampler interpolates within and between levels and keeps repeat wrapping.

Colour is decoded to linear light before integration and re-encoded as
sRGB. Tangent normals are averaged as unit vectors and normalised again.
Green stores the square root of the mean squared perceptual roughness.
This averages the GGX parameter before Bevy's minimum roughness clamp.
Metalness in blue stays linear. Averaging the maps separately approximates
a mixed surface. It cannot represent several distinct reflection lobes in
a single sample.

[The CPU checks](cpu.txt) passed 10/10 importer tests and 28/28 surface
tests. Across 24 texture sizes per map the [independent integral](../../../../../crates/render/src/surfaces/mipmap/tests.rs)
checked 351,885 mip texels with a maximum per-channel error of one byte
level. All 64 combinations of absent, wrapping-only, magnification-only
and explicit linear minification samplers kept distinct asset revisions
and the same simulation hash.

[0098](../../../../decisions/0098-light.md) remains provisional,
chosen unattended. Omit `--render pbr` to select the original mode.
To keep PBR with the former minification on a particular texture,
set its sampler's `minFilter` to 9729. Omitting `minFilter` lets PBR
select the mip chain. The [importer](../../../../../crates/store/src/model/surface.rs)
still accepts the same sampler subset. Only the new `base_level_only`
flag needs to cross from import to upload.
