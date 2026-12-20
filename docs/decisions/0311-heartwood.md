# 0311 · Follow the grain around knots in weathered wood

20 December 2026. A close view of the doors of Castle Ilex showed
straight, almost featureless strips of dark wood. More contrast on
those lines leaves every board with the same grain direction, even
at the branches.

## Decision

Add an optional [heartwood surface](../../authoring/architecture/README.md#choose-a-surface).
A seeded field of tilted branch sockets bends annual rings around
each knot. Accumulate the displacement where sockets overlap and
use the nearest socket for the split rim. Visit the periodic copies
at the edges of the tile. The same cut drives pigment, height and
finish. Rain darkens patches of grain and lowers their roughness.
The existing `timber` recipe keeps its original output.

Only heartwood uses the branch and fibre code in `heartwood.py`.
Include that module's digest in the cache key for this surface.
Editing the painter leaves unrelated materials and geometry warm.
Keep shared modules in both keys unless their dependencies are known.

## Evidence

Compare the same cut with wear at zero and at 0.935. Check for lighter
fibres, recessed splits, dielectric finish and greater variation across
the grain than along it. Move overlapping knots across the wrap and
compare every affected sample. Check cache invalidation independently.

At 1.55 metres a 1024-pixel tile preserved the knots and broken fibres
in the native approach and low views. Doubling the resolution took
about four times as long to paint and made little difference in these
views. Resolution remains an author choice.
