# 0325 · Carry a chip around the edge of a dressed stone

20 December 2026

## Why

The camera can look along a wall, down on its coping or back at its
return. A chip cut into only the front face disappears at the far
edge. A scattered piece of rubble can conceal that edge in one view
and appear to float in another. Close masonry needs a single solid
whose top still agrees with the height used for ledges and set dressing.

## Construction

`ashlar` starts with the same centred, axis-aligned extents as `block`.
Keep the centre station and a narrow interval at each end of an axis.
The two faces meeting at an edge share those stations. All three faces
at a corner refer to one vertex. Jitter remains smaller than one third
of the shorter adjacent spacing.

Intersect rays from the centre with twelve sloping edge cuts and eight
corner cuts. Vary their setbacks with the local seed. A shallow pick
mark can take the surface back a little farther, leaving a flat bearing
in the centre. Every point retreats on its own ray by a positive scale
no larger than one. The order of those rays on a triangle is unchanged,
so it continues to face away from the centre. The shared points close
the solid including across a large loss at a corner.

Keep metric texture coordinates on the original six faces. On a
deep bevel this can stretch the grain. Use a smaller bevel for thin
slabs. Smooth adjacent triangle normals within 40 degrees and keep
sharper changes distinct. Use the existing surface and wash pipeline
for the finish. The complete triangle stream, texture coordinates,
normals and number of connected parts go through the ordinary mesh
inspection and native import checks.

The blockout uses twelve triangles with the same bounds. The artwork
does not create collision. Use an existing explicit support or route
to carry a player. Keep `block` and `courses` for repeated distant work.

## Bounds and checks

Use a minimum span of 18 mm and a bevel from 1 mm to 22 percent of the
shortest span. Keep pitch between 15 mm and one metre. For a side of
length L and bevel b there are 2 + 2 ceil((L/2 − b) / pitch) intervals.
Refuse more than 32 on any side, including in blockout. This bounds a
single finished stone at 12,288 triangles. Wear ranges from zero to one.

The tests weld exact exported positions, check that each edge has
exactly one reverse, verify outward winding and find the six original
bearings. They include thin and nearly cubic stones, fine and coarse
pitches, invalid recipes, changed seeds and repeated builds. A separate
160-seed sweep covered 159,264 triangles through the float32 writer.
The castle trial loaded the decorated parapet at game scale and ran
the entire approach at 1920 × 1080.
