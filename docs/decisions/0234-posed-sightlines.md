# 0234 · Trace the triangles of a moving garment

Provisional, chosen unattended on 18 December 2026.

A passing camera check should catch a cloak hiding an enemy's hands. Its collision body might be a centimetre across while its hem fills the screen. A rest-pose mesh or the boxes around the joints would falsely block a sightline through a moving gap.

## Selection

Use the [framing probe](0177-framing.md) with the normal body and mount selections. Each [deforming mesh](0232-deforming-mesh.md) counts as one part. Select it with the first ID on the binding line. Report this ID and that line as the obstruction. A target on any of the listed bodies excludes the entire drawing for that target alone. Other targets can still see the drawing. A separate mount can still obscure its parent. With no eligible parts the existing coverage check fails.

If an incomplete frame lacks even one pivot, drop the whole drawing as the renderer does. Keep the 15 rays, reach, near distance, subject margin, nearest intersection and stable ID tie-break. The probe tests the full triangle mesh from either side. Shader effects, backface culling, the fitted thirteen-body rig, primitive display shapes, particles, overlays and reduced meshes still need a film check.

## Cost

Share one immutable index across placements of the same mesh. First test bounds for the whole mesh. Build a tree in the bind pose on its first potential hit. In each node, store a box for the vertices to which each joint contributes any positive weight. Transform their bounds with the current joint poses and inverse binds. The enclosing box contains the weighted blends, with extra room for weight-sum and rounding error. Traverse it once for all rays, posing the candidate triangles as needed. A 64-entry cache reuses vertices within one traversal. A later shot never sees a cached pose. A tightly folded sheet can still require many exact tests.

## Tests

[The renderer tests](../../crates/render/src/framing/mesh/deform/tests.rs) compare 960 rays at 64 poses against all triangles. They also check a small gap, poses in a different order, a missing joint, the weight tolerance, re-seeking, ties and independent placements. The [authoring test](../../authoring/test_framing.py) lifts one pivot after the third picture. The obstruction report points to line five of the fixture. The second subject, itself a pivot, has no independent mesh to check.

Run [Tern](../../scenes/pennant/README.md) to compare the actual rule and its negative control. The Linux engine recorded 17,034 crossings on 21,615 rays over 1,441 poses. The centre cleared on 17 poses. The free corner never blocked itself. Without the drawing, all 21,615 rays were clear. Each probe matched the independent state hash at every tick.
