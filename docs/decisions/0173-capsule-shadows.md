# 0173. Contact shadows on moving bodies

Provisional, chosen unattended.

Feet looked detached from stone on the unlit side of a street. A directional shadow can fall several metres behind a runner. Small details can drop out of the ambient occlusion pass. Give the author a way to represent the volume that blocks ambient light where the actor is close to another surface.

```text
42.capsule_shadow .081 .91 0 -.017 .014 0 -.042 -.157
```

The first two values are radius in metres (0.005 through 8) and peak opacity (0.01 through 1). The next six give the segment endpoints in the body's local frame, each component in the range −100 through 100 metres. Coincident endpoints specify a sphere. Use one field per body. A foot can have a short segment inside its sole. The body orientation and position move both endpoints. The part needs no collider and the field changes no collision shape. Mounts cannot carry this field.

In PBR and balanced with occlusion enabled, the [depth pass](../../crates/render/src/style/mist.wgsl) projects a conservative rectangle for each capsule before drawing [mist](0170-mist.md) and lamp volumes. Opaque depth reconstructs the receiving surface and its local normal. The nearest point on the axis estimates the covered solid angle. The shadow fades to zero by four radii from that axis. Back-facing surfaces, sky and degenerate normals receive nothing. This approximation darkens direct and indirect light together. It can miss thin edges at discontinuities in the depth buffer. Transparent surfaces receive no shadow.

The cost is bounded to 64 segments per view. Rank by camera distance to the bounding sphere of the axis divided by radius, breaking ties by body ID. Fade from 88 to 142 radii. Composite in body ID order for a fixed pose. A scene with too many large nearby segments can show a change as the set turns over. Use the field sparingly. Removing it restores the prior rendering path when no other atmosphere fields are present.

[Store checks](../../crates/store/src/lighting.rs) cover canonical text, changes, protection, ranges and unchanged physical state. A [native camera test](../../crates/render/tests/capsule_shadow.rs) moves, rotates and lifts a caster. It checks localized contact with fog off, both quality settings, exact return to an earlier pose and the unmodified judge and occlusion-disabled pictures.
