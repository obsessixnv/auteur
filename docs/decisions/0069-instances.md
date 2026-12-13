# 0069. Keep a fixed order for copies of a mesh

**provisional, chosen unattended**

[Batch](../../crates/render/src/surfaces.rs) shares an immutable mesh
between newly created primitives of the same dimensions, and a material
between surfaces of the same colour and roughness. Keys use the exact
float bits. Each body keeps its own entity, transform and collider.
Imported models keep their own geometry. Drop the map after each call
so removed entities cannot leave handles in a permanent cache.

A first version did this with the existing indirect draws. It passed
600 frame comparisons in Jubilee but failed the two-layer tile test
at `static tiles have changed`. [0063](0063-draw-order.md) fixed the
order of the draws. Sharing geometry introduces multiple instances
inside a single draw. Bevy 0.20.1's `mesh_preprocess.wesl` assigns
their order using a second atomic increment. The first thread reaching
it wins the tie.

Set `NoIndirectDrawing` when creating the [camera](../../crates/render/src/lib.rs),
in both windows and films. This retains preprocessing on capable GPUs
but assigns the output slot in advance. It gives up indirect GPU culling
on this view. The performance figure is for the named scene on this
machine. Scenes with many objects out of shot may have different costs.

Undo by creating separate mesh and material handles in `Stage::place`
and removing `NoIndirectDrawing` together. Keep the 0063 setting and
both regressions.
