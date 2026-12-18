# 0232 · Let the world pose a weighted mesh

Provisional, chosen unattended on 18 December 2026.

The diver needs a continuous mantle that folds as she moves. Other authors need tails, sleeves and equipment. With one rigid part per pivot, gaps open when the parts turn. The fitted standing rig deliberately enforces one anatomy, closed shells and joint spacing. Keep those guarantees for `.skin`. Add a separate drawing instruction.

## Binding

```text
10.deform ribbon.gltf 11
```

This [two-pivot example](../../scenes/pennant/ribbon.world) maps slot 0 to body 10 and slot 1 to body 11. The body before the dot always owns the mesh. The skeleton root can occupy any slot. Follow the glTF joint list in its exact order. Declare every body and its shape normally. A slot can track a rule-driven static pose or a dynamic body. The loader never infers a collider, mass, contact, constraint or controller from the drawing.

- Use 2–64 distinct existing bodies per mesh. Each body belongs to at most one skin or deforming mesh. No listed body can have a separate model, lamp, camera opacity or rigid surface settings. Put optional tint and roughness on the first body. Rigid mounts may follow the pivots.
- For each slot, multiply the body's recorded world transform by its inverse bind matrix. Apply the vertex weights to these transforms. The hierarchy is a property of the bind pose. It adds no parent transformation during play. The renderer uses the same operation on a seek, a cut and the first frame.
- Replace the drawings of the listed primitives together. If a partial frame lacks a pivot, discard the stale drawing and let the remaining primitives appear. Keep per-instance joint transforms separate and reuse geometry and material where possible. Bounds follow the pose.
- Index the binding, each member and all file inputs. Recheck changes against fixed fields, include the model and maps in the build and keep old skins subject to their own checks. A change to pixels alone can leave every simulation hash unchanged.

An embedded animation player would need a separate clock, pose ownership and restore policy. Rules already own the poses. Keep interpolation, wind, joint limits and any secondary motion in the author’s hands.

## Export contract

Use a local relative `.gltf` and sibling `.recipe` with the same stem. Supply provider, prompt and unsigned seed. Use `scale` from 0.01 to 100, default 1. `triangles` can lower the 20,000 ceiling. `parts` gives the exact connected component count, default 1. Coincident float32 positions connect parts, including seams. No longest-side fitting, simplification or LOD. The recipe is limited to 16 KiB, the JSON and each sibling PNG to 16 MiB. Use a single embedded base64 binary buffer with a matching byte count.

Use glTF 2.0, one scene, one skin, the joint nodes and one untransformed mesh node binding mesh 0 to skin 0. The scene roots are this mesh node and the explicit skeleton node. All joints must occur exactly once in the tree. Each node may carry a local translation. Keep every scaled local and accumulated component within ±100 m. Leave off rotations, scales, node matrices, animations, morphs, extensions and the standing rig's `auteurTint`.

Store one packed float32 `MAT4` per slot in `inverseBindMatrices`, no stride or view target. Start with column-major identity. The values in positions 12, 13 and 14 are the negatives of the accumulated bind translation in source units. The importer scales geometry and translations and compares the scaled offsets within four float32 epsilons times the larger of one and the magnitude of the expected component. All other entries must match exactly.

Supply one indexed triangle primitive. Use unsigned byte, short or int indices. Align vertex data to four bytes, leave normalization off and use only these attributes.

| Attribute | Type |
| --- | --- |
| POSITION | float32 VEC3 |
| NORMAL | float32 VEC3 |
| TEXCOORD_0 | float32 VEC2 |
| JOINTS_0 | uint16 VEC4 |
| WEIGHTS_0 | float32 VEC4 |

Each vertex needs finite weights between zero and one summing to one within 0.00001. Use valid palette indices even at zero weight. A joint can have one positive weight per vertex and must contribute somewhere. Tangent splits copy the original indices and weights. Different vertices at the same position can have their own influences.

Use the [three textured prop maps](../game-author.md#textured-props-and-fitted-boxes) in one opaque single-sided material. Open sheets are valid. Check both faces from the intended lens. Reference every material, accessor, buffer view, texture, sampler and image in the file. The same geometry, normal, UV, triangle and tangent checks apply as for textured props.

## Evidence

- [Importer cases](../../crates/store/src/model/gltf/deform/tests.rs) exercise every joint count, reversed ordering, erroneous inverse transforms, malformed resources, mirrored UVs, an open grid at budget and unused joints. [World cases](../../crates/store/tests/deform.rs) check round trips, shared geometry, conflicts, fixed poses and package inventory.
- [Pixel test](../../crates/render/tests/palette.rs) places a weighted strip at three poses. Judge, Balanced and PBR measured displacements of 9, 44 and 79 pixels on the development GPU.
- [Tern](../../scenes/pennant/README.md) compares 1,441 poses and states with and without the drawing. It also compares 721 complete PBR pictures and state hashes with a moved Linux build. The interactive time budget and visibility of the cloth in a real fight need separate tests.
