# 0228. Camera coverage on a rigid body or mount

Provisional, chosen unattended.

A pillar between a following camera and its subject can force the camera into the character. A rule can now open the view by changing one world value. The pillar keeps its pose, collider, shadow and light. The rule chooses which object to reveal through and when to restore it. Every camera reads the same value.

Use `20.opacity screen` with `value.screen 1`. The [reader](../../crates/store/src/format.rs) checks one existing value name on an opaque body or rigid mount. Additive effects and every body of a skin are ineligible. A panel keeps its existing opacity control. The binding is presentation data. Its source value still participates in simulation hashes and replay.

## Drawing

PBR, balanced and rays round the clamped value to the nearest sixteenth, with ties upward. The [camera mask](../../crates/render/src/surfaces/opacity.rs) keeps that many of each 4×4 block of pixels before filtering. The same ordered pattern controls colour, normal, deferred and camera depth writes. Overlapping owners share the pattern. With two half-covered layers, half the samples still see through both. The fixed judge renderer draws the original solid.

Bevy 0.20.1 already supplies this discard in its visibility range shaders. Set one of 17 fixed ranges per instance. The first margin centres the requested step at the origin and spans distances far beyond the scene. The range table retains each distinct entry for the app's lifetime. Computing new margins from each passing camera would grow that table. A value change preserves the mesh, material, texture handles and entity. Alpha blending would depend on draw order and lose opaque depth. Alpha to coverage falls back to a binary mask on this single-sample camera.

The warmup includes dithered camera pipelines and keeps the ordinary light pipelines. A custom camera without ambient occlusion must release the depth pass added by screen reflections when it returns to forward shading. Leaving that depth-only pass behind filled the holes.

## Limits

Sun and point shadows and secondary diffuse rays still see a lit solid. Existing capsule shadows, projected light and decals stay active. [Fade](0187-solid-emission.md) still controls emission and decal strength. A mount's `show` switch still hides its mesh and light. Screen reflections, ambient occlusion, mist, bloom and other effects can change pixels around the revealed geometry. The pattern can remain visible at partial coverage. Use zero for a clear view. A concealed mesh still costs draw work.

[Framing](0177-framing.md) skips rigid models at zero coverage and conservatively counts partial ones. Primitive shapes remain outside that probe. Physical ray tests and contacts still see the collider.

[GPU checks](../../crates/render/tests/opacity.rs) sample 3,840 interior pixels at full, half and zero coverage. They also check a shared paint, a nearer rail, both shadow types, a mounted lamp, reflection cuts and restoration. The [decal check](../../crates/render/tests/decals.rs) follows the mark through a hidden obstruction.

## Test one column in a row of three

Run [Meridian Hall](../../scenes/meridian/README.md) with a release engine.
The rule opens the view onto a blue armillary sphere in 16 steps, holds
the view, then restores the column. The two outer columns share the
same mesh and material. Both stay unchanged. From the repository root
with a new output directory, run

```sh
python3 -B scenes/meridian/check.py target/release/eng target/meridian
```

On an RTX 3060, PBR at 960 × 540 showed 0, 569 and 1,023 blue pixels
in a 32 × 32 central patch at full, half and zero coverage. The mark
is a colour measurement after filtering. All 61 frames matched the
relocated native player byte for byte. The centre ray stayed blocked
on the 44 pictures with any coverage and cleared on the other 17.
Films on other graphics adapters can differ.

The 60 warm PBR draws in the integrated run averaged 6.11 ms with a
6.81 ms 95th percentile. All four short films exceeded 40 ms per picture
when startup and capture were included. The first PBR film averaged
136.6 ms and its worst picture took 6.83 seconds. Neither measurement
is a frame rate for a person playing a whole level.
