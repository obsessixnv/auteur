# 0308 · Fit paving around irregular stones

20 December 2026. A cold courtyard can have chipped, cracked flags and
still show straight joints from wall to wall. Give the designer a choice
of paving pattern while retaining the traffic strips, tiled finish and
continuous gameplay floor.

## Decision

An optional boolean `irregular` on [flagstone courses](../../authoring/architecture/README.md#lay-weathered-paving)
selects a staggered set of centres in units of paving pitch. `variation`
controls the displacement of a centre. Clip each cell against nearby
Voronoi bisectors. Inset the cutting plane by half the requested joint
in metres on both sides. A long, narrow passage can therefore have the
same underlying gap in both directions. Chipping and trimming very short
edges can widen that gap.

Use the same [weather and wear](0263-paving.md) and orient one chart per
cell. Cut eligible cells at least 310 mm across in each dimension into
two convex pieces with a matching line of fracture. Keep their common
UV coordinates. Detail consumes its own random sequence per slab. The
next stone keeps its tone and elevation when a fracture changes. Pass
`omit` the row and position in the staggered arrangement. A missing stone
leaves the bed visible.

Row and column count, pitch, budget and material checks still apply.
The regular course remains the default. Neither pattern changes the
navigation surface. Irregular stones vary in triangle count. They can
cross a material batch boundary and change the number of bodies used
by the finished drawing.

## Evidence

The [geometry tests](../../authoring/architecture/test_fieldstone.py) check
the gap across several aspect ratios, closed edges in the exported mesh,
atlas containment, repeatability and an identical walking surface in
blockout and finished builds. A separate sweep of 250 small drawings
covered 2,419 stones and 322,080 triangles at varying pitches, depths,
wear, joint widths and recesses.

On the first walk in The Sable Orchard the detailed assembly went from
104,788 to 98,272 triangles across the same eight batches. The finished
generator matched all 24 mesh files of the selected trial. The native
approach matched all 180 sampled states through the first landing.
