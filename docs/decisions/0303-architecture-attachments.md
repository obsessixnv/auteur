# 0303 · Check attached ornament across rigid drawings

20 December 2026. A repeated bud on a pointed arch followed the correct
radius but turned the translation to the spring with each copy. Most of
the misplaced buds were hard to see from the ground. The mesh checks
accepted each closed solid. Checking rays from a few chosen cameras could
miss every gap.

An [attachment](../../authoring/architecture/attachments.py) joins the
named rigid assemblies in one drawing. Use the same positions, indices
and source ranges as the float32 meshes written to glTF. Include the
assembly origins. Join ranges of one source path across material splits
and batch limits. Repeats have separate paths. An operator producing
several solids, such as a whole masonry course, counts as one unit.
A check cannot find a gap inside that unit. Use separate source items
for the pieces being tested.

Sweep feature bounds on the longest axis. Start with pairs with broad
overlaps and skip paths already connected by other features. Split large
face sets spatially on demand. A triangle pair must meet the specified
projection tolerance on both face normals, edge cross products and
in-plane edge normals. The last set handles coplanar faces. A tolerance
applies along each tested axis. It does not measure a Euclidean distance
between solids. Nested surfaces that never meet can still be separate.

The check requires one connected group. Include a known support in the
selection. An entire connected cluster could still be suspended in air.
Only the authored pose is tested. A hinge still needs a sweep. A missing
assembly, an invalid tolerance, a disconnected result or an exhausted
budget fails the build. Include up to 16 checks, each with a tolerance
of 0–10 mm, at most 400,000 triangles and two million comparisons.
The cache can reuse generated tiles and other assemblies. Rebuild the
ones being checked so an earlier pass cannot stand in for inspection.

## Checks

The [tests](../../authoring/architecture/test_attachments.py) cover
different local origins and materials, an intervening peg, a floating
repeat, gaps either side of 0.15 mm, coplanar triangles with overlapping
bounds, intersections without coincident vertices, cold and cached
results, invalid inputs and the comparison budget.

On the two entrance assemblies of Castle Ilex the previous drawing
produced 27 groups across 1,289 sources. Keeping the repeat local to the
spring and adding a socket, ring and sleeve to the suspended pear left
one connected group of 1,292 sources. The check covered 158,219 triangles
and 1,317,654 comparisons with a tolerance of 0.15 mm. The first eastern
bay of the Crown Garden and both of its piers formed one group of 145
sources across 33,762 triangles.
