# 0285. Limit assembly rebuilds to the names they can use

Provisional, chosen unattended. Updates [0279](0279-architecture-cache.md).

Adding blue glass to the House of Wax rebuilt the entire castle. The
first version of the cache included the complete material and definition
tables in each assembly key. The intended edit was local to a few windows.
The earlier chambers alone took more than a minute to rebuild.

## What changes an assembly

Keep the original assembly, seed, drawing name, detail mode and resolution
in the key. Walk the source tree once, including group items and referenced
definitions. Follow a named `use` at most once per definition. Repeats have
the same input names at every station. The builder retains responsibility
for malformed items, cycles, detail levels and expansion limits.

The geometry operators select stock by a literal name. Keep matching strings
in keys and values, including the stock inherited by a group, mortar, rib and
coat materials, and both sides of a finish substitution. This can rebuild
an extra assembly when a part label happens to equal a material name. It
keeps a new operator with named materials out of the cache code. An operator
that generates stock names from other data would need to make those names
explicit before using this cache.

Retain declaration order of the selected stocks. Batch writers flush in
that order. A set of model names from the previous bake would miss the
original slot in a substitution and material names checked before a
detail-level filter. Keep using the normal external map checks, ID and
budget checks, and rebuild the meshes when a drawing includes probes or a route.
Those builds can still reuse the generated texture maps.
Generator source edits still replace the cache version.

## Evidence

Run `python3 -B -m unittest -v authoring.architecture.test_cache`.
After adding an unrelated material and definition to the fixture the test
forbids mesh compilation. A nested pier edit, bed, replacement stock or
material order edit may only invalidate assemblies that mention the changed
inputs. Compare every result with an independent bake. A missing stock
or recursive definition must still fail.

With a 3,705,683-triangle drawing of the two galleries and the mill, a
change in the roughness of lament glass ran the mesh builder on 8 of 206
assemblies. A clean build ran it on all 206. The complete file inventories
including content hashes agreed at 256 px and four workers. An unchanged
pass took 12.9 s and a second edit took 26.8 s on the local SSD. The first
unchanged pass under heavy capture I/O took 119.8 s. The optimization
avoids geometry work and still has to verify and write the files.
