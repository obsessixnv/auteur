# 0316 · Wear the front of a stone tread

20 December 2026. A painted strip can make the centre of a staircase look
polished. A low camera also sees the silhouette of each step. A mason
can now use the same path to cut a shallow hollow into the stone.

## Decision

On a [flagstone course](../../authoring/architecture/README.md#lay-weathered-paving)
the optional `scour` is a maximum depth in metres. Work in the XY plane
of the course, before any assembly transforms. Use the strongest
[traffic strip](0263-paving.md) at a corner. Multiply its strength by a
smooth falloff starting at local −Y and ending at 62% of one row pitch
or 240 mm, whichever is closer. With several rows the leading edge is
the front of the whole course. Use one course per step.

Limit the input to 25 mm, 20% of the thickness and 8% of one pitch.
Leave at least 15% of the gap between the most recessed flat face and
the bed. Existing chips can run into that bed. Compress each flag
toward its flat underside. Apply the inverse transpose of that local
compression to the smooth normals. Estimate the gradient over a small
contact patch to limit sharp changes at the sides of narrow strips.
Flat faces use the new geometry directly.

This works for rectangular, [polygonal](0308-fitted-paving.md) and
split flags. It adds no vertices or random draws. Existing UVs, the
deck collider and blockout stay fixed. A strip between tessellation
points can be missed. The contact gap at the worn edge needs inspection,
especially with a deep recess or a large bevel.

## Checks

The [geometry tests](../../authoring/architecture/test_scour.py) compare
the exported surface with a level one, including an untouched back,
UVs, normals, closed splits, empty strips and the navigation manifest.
A sweep of 900 drawings, 10,048 parent flags and 1,624,584 triangles
found a rounding issue at the maximum input for a three-row course.
Compute the pitch before applying its fraction. The failing case is in
the suite. All 900 passed after the change.

On the sixteen approach treads of The Sable Orchard, requesting 7.8 mm
moved 4,330 exported vertices by up to 7.52 mm. The largest normal
change was 2.62 degrees. The same 98,272 triangles occupied eight
batches. The windfall pass resampled three starting leaf heights and
113 rows of flight data from the new surfaces.
