# 0312 · Transfer a mark to fixed equipment

20 December 2026. A rigid blade often has a tiny invisible body as its
pivot. A cloth rig may cover the pivot. In a row of three copies of
one sword, a direct contact left a mark on the rigid body at centre
but missed both mounted copies, with and without a covering rig.

## Decision

Let the parent select one [fixed attachment](../../authoring/impact/README.md#stains-on-fixed-equipment)
with `PARENT.stains mount PART`. Continue to address the physical parent
in `w.stain`. This keeps the same event, owner lifetime and replay
protocol. Choosing the nearest of several mounts could transfer a
mark from a blade to its sheath. Explicit selection also bounds the
search for a parent with many accessories.

Require a direct child with a fixed offset, a lit opaque finish and
at most 65,536 triangles. Reject driven transforms, spans, show and
opacity controls, unlit, additive and emission-masked surfaces.
The parent's coverage and opacity may hide the pivot. A changed
target or offset is a visual edit. The field supports a director lock.

Translate the contact into model space for the [local query](0249-receiver-local-stains.md).
Clip in parent metres. Instances can share the spatial index. Include
the offset when deciding whether to reuse the finished patch.
Keep the usual 90 mm radius, 4,096 candidates, 160 clipped faces
and 262,144 active rigid triangles. Airborne drops keep their existing
receivers. A sliding or deforming attachment would need its pose at
contact and a different anchoring scheme.

A [weighted root](0264-deforming-stains.md) covers every contributing
joint. A fixed route on a child takes priority for that child's
contacts. Keep the child in the palette. The generated table also
lists such joints under `mounted`, so the combat helper returns to
its rigid path before projecting onto fabric. Rebuild the table after
routing changes. Existing tables without overrides keep their spelling.

## Evidence

Run the store tests for `textures` and `stain_bindings`, the store
example test for `stain_bindings`, the render library tests and the
native `bound_stains` and `impacts` tests. The CLI `impacts` tests cover
history, replay, join, filtering and launch limits.

A test plate crosses two triangles and clips at its edge. Compare its
vertices against the same translation baked into the model, then
turn the parent, edit the offset and switch the selected sibling.
The native test moves a plate on the second joint of a marked ribbon.
The first mixed test produced no mark. Cloth had taken priority.
After separating the receivers, the spot travelled 165.71 pixels in
PBR and 165.72 in Balanced against 165.71 expected. Both checks use
a three-pixel tolerance, over 100 changed pixels and a reduction to
less than a quarter of that area in reduced mode.

In the 640 × 360 sword study the two newly selected blades changed
2,380 and 3,105 pixels above ten levels at tick 16. The centre copy
matched the previous frame at the same tick. The full, reduced and
off takes matched all 17 state hashes. A first draw at 16 matched the
last frame of a cut through 1, 3, 7 and 16.
