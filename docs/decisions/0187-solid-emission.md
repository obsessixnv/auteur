# 0187. Dim an opaque emitter without changing the solid

Provisional, chosen unattended.

A light behind an enemy's mask should go dark when the character falls. Moving the mesh away would leave a hole in the mask. Lowering its opacity would expose the character underneath. Neither preserves the material in ambient light.

A body or rigid mount with `emission` may now bind `fade` to an existing world value. The renderer clamps that value to 0–1 for the picture. [Opaque materials](../../crates/render/src/surfaces.rs) keep their colour, finish, alpha mode, depth, normals and mask. Only their linear emission changes. Existing [additive surfaces](0175-additive.md) keep their current path. A separate point light keeps its own lumens. The judge view continues to show unlit geometry.

The binding names a value already present in the world. The material update introduces no clock, simulation event or save field. Vesper Keep supplies a short flicker followed by darkness from the actor's local pose time. Replaying a previous pose or entering a new life restores the appropriate intensity.

[Store checks](../../crates/store/tests/textures.rs) cover valid bodies and mounts, a missing source and a missing emission. [Native pictures](../../crates/render/tests/additive.rs) compare two independently bound instances, a non-emissive reference, a visible background and a return to the original state. Run both PBR paths and judge on a graphics adapter.
