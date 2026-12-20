# 0300 · Keep a stain continuous across carved stone

20 December 2026. Affects the visible patches left by a drop. The
simulation still records the same launch.

A drop landing on a broad face beside a chipped edge could lose half of
its footprint. The spatial index encountered enough tiny bevel faces to
use every polygon before reaching the broad face across the groove.
In six views of a large tiled floor, 77 of 572 projected marks would have
touched more than 32 faces. The mesh still had spare vertices.

[Clip on the receiver](../../crates/render/src/effects/impact/deposits.rs)
as before. Keep the struck face first. Accept the first 32 clipped polygons
without scoring anything. If another arrives, rank candidates by projected
area in brush coordinates, giving more weight to the centre line where the
brush is thick. Replace a lower score only on a strict improvement.
Examine at most 256 clipped polygons per ballistic footprint or drip.
The result stays within 32 polygons. Direct contact smears retain their own
160-face traversal. The shared mesh cap stays at 98,304 vertices.

This remains a projection onto a single receiving body. A gap at a seam
between separate models can still be visible. Sharing material alone
cannot establish that two pieces of geometry touch.

## Checks

The [narrow inlay test](../../crates/render/src/effects/impact/tests.rs)
projects across twelve tiles with thin lips. Before selection, projected
coverage was 44.97%. Require at least 82%, no overlap beyond 0.001%,
and exactly 32 output polygons on that fixture. Exercise both impact and
bound stain render tests on a GPU.

The two full-resolution passes through the Crown Garden matched all
13,568 game states and event rows through tick 13,567. Tick 11,242
was pixel identical. At 12,854 inspect the near edge of the outer ring
where a long streak crosses a broken bevel. The selection fills previously
missing pieces. Brush shape, drying time and contact placement are separate
controls.
