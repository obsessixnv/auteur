# 0299 · Keep chipped stone dense along the break

20 December 2026. Affects finished architectural panels, blocks, courses,
wedges and other shapes that use the eroded prism.

A long fracture needs many cuts along its exposed edge. Carrying each cut
through the rear bevel and rear cap used eight triangles per sample, even
though the back of the stone was flat. Keep the original sampling order,
random stream, front cap and chipped bevel. On the flat back keep a single
segment per original edge.

Each straight side has a horizontal base and a jagged upper edge. Fan from
a lower corner while each triangle retains at least a quarter of its local
vertical strip area. Before an overhanging notch would fold the fan, restart
it directly under the notch and share that vertex with the rear bevel. Use
the same positions for both neighbours. This keeps closed solids with no
T-junctions and preserves the metric texture frame of each plane.

The drawing budget, import limits and geometry validation stay in place.
Smaller meshes may need fewer material batches, so an old recording can
contain different static body IDs. Rebuild the drawing and compare gameplay
events and watched values before taking a fresh set of state hashes. The
architecture cache already includes generator source in its version.

## Evidence

Run `python3 -B -m unittest authoring.test_architecture`. A 4 m square sill
with four untrimmed corners used to exceed the test's 260-triangle budget.
It now retains 56 front samples, a four-corner rear contour and a partner
for every directed edge. A pair of deliberately deep notches exercises
restarts on a single side and checks the signed areas and exact perimeter.

For Castle Ilex an independent in-memory comparison of the two generators
replayed the same random state for each of the 15,654 eroded solids. Across
both versions the 942,867 front and fracture triangles matched point for
point. Every edge pair closed. The largest absolute differences before
float32 export were below 3.2 × 10⁻¹² m² in area and 1.2 × 10⁻¹² m³ in
volume. Including unaffected assemblies the outer drawing went from
4,699,137 to 3,946,389 triangles. These counts exclude the separate
cloister, attached organic meshes and moving characters.
