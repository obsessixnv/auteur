# 0301 · Bring out fine detail in a moving shot

20 December 2026. Optional finish for a tone-mapped view. The default
keeps the existing image. The setting is one reversible lighting edit.

```text
world.clarity .35 .2
```

The first number brings out fine luminance changes such as an engraved
line or a rough surface seen at a shallow angle. The second applies a
soft contrast curve with fixed endpoints. Both range from 0 to 1. The
[architecture builder](../../authoring/architecture/README.md) accepts
the same two numbers in the `clarity` array under `lights`.

The [display shader](../../crates/render/src/style/lens/filter.wgsl)
first resolves edge coverage when enabled. It reuses the four nearest
samples and reads four diagonals at a wider radius for detail. Strong
edges suppress the correction. Limit the change before the curve, then
bound one gain across all three channels. A separate colour scale per
channel would give metal edges a coloured fringe. The small uniform is
per view, so alternating shots and changing the filter never sample a
previous picture. With both controls off the original result passes
through. The setting can also run with edge smoothing and bloom off.

Evaluate this with a pan at the intended resolution. Detail can amplify
shimmer from undersampled surfaces. Adjust the material and its mipmaps
first. Keep the [camera grade](0231-camera-grade.md) for exposure or
saturation transitions. Judge views and views without tone mapping skip
clarity. Captions are drawn afterwards.

## Checks

* Parse, serialize, fix and diff the controls as a single property.
  Reject duplicate lines, invalid counts, non-finite and out-of-range
  values. Changing the setting leaves the simulation scene equal.
* The [engraving test](../../crates/render/tests/clarity.rs) renders at
  513 × 289. Sum adjacent channel steps across the ornament and require
  over 10% more detail, distinct contrast and combined settings, an
  unchanged caption band and exact repeat pictures after other settings.
  Here the sum went from 564 to 1,050 in PBR, Balanced and PBR with both
  smoothing and bloom disabled. The other two modes matched the baseline.
* The gate exercise rendered six views along a 735-state route at
  1920 × 1080. The near slabs, ironwork and hero are useful places to
  look for lost detail in the shadows. An earlier shader experiment
  exceeded the 250 ms rule limit on tick zero during concurrent work.
  Its unchanged rerun and film matched all 735 original states. That
  isolated timeout remains a reason to repeat runs under load.
