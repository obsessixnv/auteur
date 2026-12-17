# 0190. Cast shadows from selected local lights

Provisional, chosen unattended.

The pilgrim held a warm light in one hand. Its reflection lit the opposite side of the cloak and a nearby keeper even with a solid object in between. [Capsule shadows](0173-capsule-shadows.md) ground an actor's feet. They cannot represent a changing cast silhouette from a lamp.

## Authoring

```text
3.light 1 .68 .27 9200 7 shadow .12
```

Append `shadow` and the near distance in metres to a body or mount's light. A light inside a model can illuminate its own opaque housing. Start the map just outside the bulb. A larger distance can let light pass through nearby objects. A smaller one can hide the entire light inside its fitting. Use a distance of at least 0.01 m and below the light's range. The existing five numbers are unchanged. Omitting the suffix leaves an ordinary fill light. A director lock on the light also locks the shadow choice.

[The world reader](../../crates/store/src/lighting.rs) allows two shadowed point lights per world across bodies and mounts. The limit bounds shadow faces at twelve, with no ranking or switching as the camera moves. Each visible lamp creates six views in Bevy. The [renderer](../../crates/render/src/surfaces.rs) asks for 512 × 512 texels per face in PBR and 256 × 256 in balanced. Judge ignores point lights. Unlit and additive meshes keep their existing exclusion from shadow casting. These maps apply to direct light, without changing simulation, [scattering](0170-mist.md) or artistic glow.

## Checks

Run `cargo test --release --locked -p store shadow` and `cargo test --release --locked -p render --test lamps -- --nocapture`. Verify the [body and mount limit](../../crates/store/tests/textures.rs), invalid distances, locking and exact text round trips. The [lit post](../../crates/render/tests/lamps.rs) must dim the far receiver by at least 30 red code values, leave the near receiver within three and exchange sides when the lamp moves. Remove the caster and require at least 30 values of recovery. Repeat in forward and deferred rendering, in both shaded quality modes, and recover the original frame exactly after an edit. Judge must keep the original picture.

Compare the same recorded encounter with the same light output and geometry on each side. Check wrists, clothing, the paving under the lamp and the shadowed side of the opponent in motion. Include the cost of the new shadow views in the comparison.

The blue shrine on the Funeral Road exposed a frame-lifetime problem in Bevy 0.20.1. A bulb can also be a mesh visible to a second light. Its extracted point light can then outlast its cubemap caster lists. Removing only the six views did not work because light preparation recreated them. [Retire the pair](../../crates/render/src/style/order.rs) before light preparation, only on an authored lamp missing the lists. Bevy extracts a new cube when the lamp is visible again.

On the test adapter the post cut 60 red values from the far receiver. Reversing the lamp changed the opposite receiver by 182–183, with zero change on the near side and 60 recovered after removing the caster. Repeat the recorded crossroads walk with shadows on the shrine and lantern. Tick 303 must stay readable after passing the shrine. Two different capture schedules agreed byte for byte there and at tick 176. Compared with equal light output without occlusion, 6,447–8,179 pixels differed by more than five code values across six 1600 × 900 PBR frames through tick 1,000.
