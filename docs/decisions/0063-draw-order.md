# 0063. Keep the opaque draw slots in a fixed order

**provisional, chosen unattended**

The first preview of the rooftop race in the second author trial
failed to produce two equal frames in 200 attempts. The original
463 bodies included a gold pole over a chimney. Both fronts were
at Z = −3.675 m. Neighbouring black and cream flag squares also
overlapped at Z = 0.565 m. A frame-by-frame read of the idle world
found nine pixels alternating between the two surfaces.

The order matters at equal depth. Bevy 0.20.1 uses a greater-or-equal
depth test. When `MULTI_DRAW_INDIRECT_COUNT` is enabled its
`build_indirect_params.wesl` reserves visible draw slots with
`atomicAdd`. Different GPU workgroups can claim those slots in
different orders. [One setting](../../crates/render/src/style.rs)
disables this optional compaction for both play and off-screen
rendering. Bevy still uses indirect drawing when available. It
keeps the assigned slots and sets the instance count on each.
Nothing changes in the world or in the 200-frame comparison.

[The test](../../crates/render/tests/render.rs) places two layers of
tiles across separate workgroups. Before the change this also ran
out of frames. Now two cold renderers and twelve further raw reads in
each agree. A closer tile still wins in both submission orders.
Ten cold starts of the original 463-body world returned the same PNG
after warmup on this machine.

This does not define a drawing priority for equal faces across
different devices. Authors who need a specific layer in front
should give it a distinct depth. A world with many hidden meshes
can spend more time on empty draws.

Undo by allowing `MULTI_DRAW_INDIRECT_COUNT` in
`style::device_settings`. Keep the comparison and regression tests.
