# 0189. Let drops break the reflection on a wet surface

Provisional, chosen unattended.

On the Funeral Road, the camera saw rain in the air and water moving along the gutter. Every reflection in the shallow water still moved as one unbroken image. A bright circle over the final picture stays bright in shadow and can cover a boot. A mesh for every drop also needs exact clipping wherever two paving stones meet. Use the already visible material and depth for this effect.

## Authoring

```text
world.reflections on
world.ripples 1.2 .34
```

The first number controls the slope of a drop's wave from 0.001 to 2. The second is the upper perceptual roughness from 0.05 to 1. Omit the line to disable the effect. The [reader](../../crates/store/src/lighting.rs) requires the deferred path. The artist can separate falling [rain](0164-weather.md) from drops that fall off a roof. Judge keeps the original unlit view.

## Drawing

Project the [visible depth](../../crates/render/src/style/ripples.wgsl) into world XZ before lighting. The field repeats every 256 m and 128 seconds. Each half-metre square chooses its own phase, rate and successive impact centres from integer coordinates. The two wave fronts die out before the edge of their square. The temporal period is an integer number of drops in each square. Seeking or holding a pose needs only the camera and its local tick.

A discontinuity in depth, distance or a large pixel footprint suppresses small waves. So do near-vertical normals, unlit materials and high metal or roughness values. This approximation cannot tell whether there is a roof above a shiny floor. Check the threshold on the actual picture, including costume details. There is no rain collision, surface displacement or fluid simulation.

The [render pass](../../crates/render/src/style/ripples.rs) runs between the deferred prepass and main pass. It reads the packed octahedral normal, makes a local slope change and writes the new packed normal with its original flags into a temporary R32Uint image. A second full-screen triangle skips empty entries and writes only the alpha word of the original deferred buffer. This avoids reading an active attachment and keeps the original base colour, roughness, emission, material data and depth. The auxiliary image needs four bytes per pixel, about 7.9 MiB at 1920 × 1080. The pass releases that image on a dry cut and never samples a previous frame. Recheck the packing against Bevy's `deferred/types.wesl` and `deferred/functions.wesl` when upgrading the engine.

## Checks

Run `cargo test --release --locked -p store ripples` and `cargo test --release --locked -p render --test ripples -- --nocapture`. The [graphics check](../../crates/render/tests/ripples.rs) requires a visible reflection change on a glossy floor in balanced and PBR. Require 60 to 19,999 pixels to change by more than four code values at 512 × 288. Require exact recovery on a backward seek and one full repeat. Rough material, unlit material and judge must retain their dry images. An unavailable adapter leaves the visual check open.

Compare Vesper Keep's crossroads input with and without rain impacts over all 2,424 states. Require identical hashes. Inspect the same frames at street level in both runs and compare their cost on the same adapter.

On the validation machine the glossy floor changed at 447 pixels in balanced and 462 in PBR. Judge stayed identical. The full crossroads recording matched all 2,424 states. At 1600 × 900 the lighter setting changed 160–585 pixels by more than five code values across six street views. The heavier setting changed 3,586–13,313. With readback, 148 PBR frames took a mean 21.4 ms dry, 22.5 ms with the lighter treatment and 19.3 ms with the heavier one. Background load varied, so these runs cannot isolate the pass cost.
