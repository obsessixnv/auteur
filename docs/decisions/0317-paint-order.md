# 0317 · Keep a tool change out of a material bake

20 December 2026. Re-exporting the new [camera survey](0315-survey-views.md)
from the architecture package invalidated the castle's geometry and
all of its generated material tiles. The assembly took 9 minutes 10
seconds on a shared workstation. The last large tile on each drawing
also spent most of its time alone on one worker.

## Decision

Keep the package's export list outside both cache signatures. The file
only exposes names. If it gains code that produces mesh or paint bytes,
include that code in the appropriate signature. The new
[tread shaping](0316-stone-treads.md) code belongs to geometry alone.
The shared paving module still affects both geometry and paint. New
modules default to both signatures.

With more than one painter, submit missing maps in descending order of
the actual output resolution, starting with flagstone at a tie. Preserve
the original order among remaining ties. Collect results in the serial
order, so the first reported error is independent of which worker
finishes first. Publish cache entries only after the workers succeed.
The one-worker path is unchanged.

## Checks

The [cache tests](../../authoring/architecture/test_cache.py) compare
the ordered queue with a serial run, a two-process build and a warm
cache hit. They also check which inputs rebuild a surface or a mesh
under simulated source edits. Existing entries have to warm once when
the signature changes.

A separate cold test on ten materials from 64 to 512 pixels alternated
the two schedules in opposite orders on four workers. The original
queue took 6.63 and 6.26 seconds. The revised queue took 5.44 and 5.83
seconds. All four reports and file inventories matched. These are local
measurements on a shared machine. They do not predict the duration of a
whole game build.
