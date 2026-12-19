# 0279. Reuse unchanged architecture during iteration

Provisional, chosen unattended.

Reviewing a single lamp in a large stone passage involved rebuilding
all the glTF meshes and repainting every material. A whole-drawing cache
would still miss when the lamp moves. Keep an optional local entry per
assembly and another per generated surface. Leave the default path
independent.

## Invalidation and storage

The [builder](../../authoring/architecture/project.py) keys an assembly
on its source, drawing name, seed, definitions, material table, detail
mode and resolution. A source order change may invalidate it, since
stock order can change the order of emitted records. This conservative
choice avoids maintaining an incomplete transitive list of dependencies
for nested groups and substitutions. Supplied maps go through the local
path and PNG checks every time. Generated surfaces include their extra
height map. The environment and [generator sources](../../authoring/architecture/cache.py)
also contribute to the key.

A local entry holds a length table, output data and a checksum bound to
its key. File names come from numeric mesh IDs or validated channel names.
A missing or damaged file rebuilds normally. Writers replace a complete
entry on the same filesystem. Outputs own independent bytes. A checksum
detects damage. Keep the cache in trusted scratch space and leave it out
of published builds. It has no eviction service. Users can delete the
folder between builds.

The drawing still reserves each ID, including cached IDs, and counts all
items and triangles against its current budgets. Probes and navigation
require vertices, so in these drawings only the generated surfaces are
reused. The publication check still requires a fresh destination.

## Evidence

Run `python3 -B -m unittest -v authoring.architecture.test_cache`.
Require equal reports and file inventories across independent, cold and
warm builds. Refuse an overlapping view ID and a triangle budget one below
the cold total. Check one edited assembly, a swapped finish, a changed
definition, a changed resolution, a failing probe, a missing external
map and damaged entries.

On the first Castle Ilex drawing with 3,143 expanded items, 130 batches,
801,275 triangles and a 512-pixel cap, the architecture step measured
34.9 s cold and 0.3 s warm with six workers on one local workstation.
The complete scene build, including the sky and trees, took 40.7 s and
5.8 s. The two output trees matched byte for byte. Timings are local
observations. The regression gate is identical output with no geometry
or paint calls on an eligible warm build.
