# 0195. Paint a moving mark on a visible surface

Provisional, chosen unattended.

The Votary on the Funeral Road showed the reach of a sweep with bright rigid arrows hovering above a curved stair. They cut into raised paving, crossed empty space and covered the combatants' boots. A [light projector](0181-projectors.md) could brighten the stone but could not give the mark a dark edge on a wet highlight. Use a colour decal with its own coverage.

## Authoring

```text
world.decals models/seals.png
5.body static
5.shape ball .01
5.collision off
5.position 0 -.02 0
5.decal 1.24 .62 .38 2.8 .92 0 0 512 256
5.fade warning
value.warning 1
```

The [reader](../../crates/store/src/lighting/projector.rs) takes the width and length along local +X and +Z in metres, then the full thickness along local Y, linear colour intensity and opacity. The optional final four integers select a rectangle from the PNG in pixels, measured from its top left. The top of the printed image points along local −Z. Rotate the body to face another wall or slope. The slab extends half its thickness on either side of the origin.

Use 0.01–128 m for each edge, 0.002–8 m for the thickness, 0–32 for intensity and 0–1 for opacity. A black region can darken bright paving. Clear pixels leave it unchanged. An optional `fade` binding scales opacity, including a dark stroke, from 0 to 1. If its body also emits light, the same binding scales that emission. Up to 160 bodies share one colour sheet per world. Higher body IDs draw on top. A world may have independent UI, window light and decal sheets. The editor tracks each dependency and includes it in standalone builds.

## Drawing

Reuse the [finite volume](../../crates/render/src/style/mist/projector.rs) and depth reconstruction from projectors. For each stamp, bound the eight corners in screen space, fetch the nearest opaque surface, transform its position into local coordinates and reject points outside the volume. [Shade](../../crates/render/src/style/mist/projector.wgsl) the central 69% of the thickness at full opacity and fade towards either end. Project only on surfaces facing local +Y. Use the geometric normal from neighbouring depth values so a vertical riser cannot pick up a horizontal design. Preserve the original depth and alpha. Window light, fog and transparent particles follow.

This is unlit colour on a receiver, with no simulation effect. It cannot change roughness, cast a shadow, wrap around a corner or tell a shoe from a tread at the same height. Keep the slab thin. Drawings in the balanced and PBR players share the same pass. Judge keeps the underlying geometry. Fading all marks retains the prepared sheet for a later strike. The fixed uniform has 160 entries of 80 bytes each plus 80 bytes of camera data. This fits the 16 KiB portable limit.

## Checks

Run `cargo test --locked --release -p store --test textures`, `cargo test --locked --release -p render --test decals --test projector -- --nocapture` and `python3 -B -m unittest authoring.test_project.Workflow.test_decal_dependencies`. The [store checks](../../crates/store/tests/textures/decals.rs) exercise invalid rectangles, locks, replacement in place and the maximum count. The [stair check](../../crates/render/tests/decals.rs) spans two treads with a red and blue slide. Rotate the owner, exchange the colours, halve the depth, superimpose a second colour and turn the sheet transparent. Require the exact base image again at zero opacity and after removing the marks. A skipped graphics check leaves that adapter untested.

Replay the same crossroads attack at 1600 × 900 in Vesper Keep. Compare both the dark and wet sides of the street with the input log held fixed. The attack boundary and beat should agree with the old pose, and the relief should disappear behind a boot. Check all six chapters, including light passing through the windows of the Reliquary.
