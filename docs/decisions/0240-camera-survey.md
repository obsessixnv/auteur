# 0240 · Identify surfaces at the player's camera

Provisional, chosen unattended on 18 December 2026.

A path to an asset tells us how large its texture is. The [posed sightline](0234-posed-sightlines.md) tells us which triangle the centre ray hits. Both miss a common problem. A sleeve can take up a quarter of the picture while its UV chart uses a tiny sliver of the source map. An image classifier can also mistake a sleeve for its reflection.

## Native survey

```sh
eng survey scene.world --levels game.levels --rules rules --inputs takes/smoke.log \
  --pictures 0,48 --size 1280x720 --step 3 --subjects 100:119,200/103 --out survey
```

Name up to 32 subjects with inclusive stable ID intervals, at most 256 intervals in all. A slash separates subjects. The example puts 103 in both groups. The output folder must be new. It receives a complete `states.log` through the last requested tick and one binary map per selected picture. Add `--render pbr`, `balanced`, `judge` or `rays` for the native PNG and matching RGBA bytes at each sample. The default `geometry` uses physical geometry without opening a graphics adapter. Supply a single world and optional `--view` instead of a level list to isolate a shot.

An independent CPU raster samples the visible opaque surface and records a second mask of **all** subjects covering the ray before the nearest one wins. We can distinguish an occluded subject from one outside the camera and name the blocker. Clip against the near plane, cull back faces, use the actual primitive meshes, projected detail threshold, mount and span transforms, fitted skin and weighted pose, and the camera opacity pattern. Compare depth along the view axis. The lower stable ID wins an exact tie. Interpolate UV over depth and inverse depth and differentiate their quotient per picture pixel. The sampling stride controls cost without changing the UV unit.

No extra render pass or colour ID replaces the player's shaders. Shared edges and equal-depth surfaces can differ from GPU rasterisation. This is base geometry before parallax, refraction, motion effects, particles, additive light, text and overlays. Those effects appear in the sampled final colour. Tiny objects can fall between samples. Record a closer view or a denser grid before concluding that they disappeared. Source texture dimensions measure capacity. They do not measure sharpness, filtering, origin or artistic quality.

## Evidence and bounds

`AUTVIS01` is a little-endian interchange between the native writer and the project reader. The header records the dimensions, grid, counts, colour flag, global and local tick, hash, camera ID, lens, level and profile. Subject intervals follow in input order. Each surface carries a stable ID, asset revision, triangle count, subject bits, opacity steps, detail flag, four pairs of texture dimensions, type and asset path. Each 32-byte sample contains a one-based owner slot (zero for background), projected mask, view depth, two UV gradients and final RGBA bytes. Strings have a 32-bit byte length and UTF-8 data. Zero colour bytes on a geometry run convey no colour information.

One through six increasing pictures, tick 0 through 216,000, odd stride 1 through 15. Limit a view to 8,192 per side, 8,388,608 delivery pixels, 524,288 grid samples, 12 million submitted triangles and 120 million triangle rectangle sample visits. Over-budget measurements return an error. A GPU object-ID buffer was also considered. It would miss the hidden subject and depend on GPU availability for every authoring check.

On the RTX 3060 the drawn ribbon and the sample grid agreed within two pixels at three positions along its length, in two poses and three render profiles. Tests cover a near-plane crossing, perspective and delivery resolution, masks, reduced detail, mounts, pivots, bounds and a native replay. Keeper retained all 18,621 states. Its 1280 × 720 PBR pictures at 906, 4,278, 16,274, 16,628 and 18,620 matched the pre-survey control byte for byte.
