# 0302 · Reuse the painter after a geometry edit

20 December 2026. Affects the optional architecture build cache.

Editing a bevel operator used to invalidate even the unmodified 2K
material studies. Repainting one real slate took 99 seconds on this
workstation. A source change to the deposit painter could also force
a fresh inspection and export of every arch.

The [cache](../../authoring/architecture/cache.py) now distinguishes the
inputs to the two products. Generated tiles use the fully resolved
material and tile seed. Changes to geometric operators, navigation and
the project writer can reuse those maps. Assemblies can survive edits
to the mineral painter and the glass atlas. Both include shared code
such as space, material fields and paving, which implements both an
operator and a painter. Both include the runtime, platform and zlib.
New Python modules contribute to both keys by default. When adding an
import across these boundaries check the exclusions in the same patch.

[0279](0279-architecture-cache.md) still governs entry integrity,
atomic replacement and output independence. Supplied maps take the
regular validated path. A changed material in a drawing still goes
through [0285](0285-assembly-inputs.md). Old entries miss once on
adopting the new generator inputs.

## Checks

The [cache tests](../../authoring/architecture/test_cache.py) simulate
eight source edits. Check which of the two generators ran and compare
the complete report and inventory with the reference. Exercise the
uncached path, corruption, substitutions, ID reservations and budgets too.

For a timed check use the 6 × 4 drawing from the paving tests without
navigation. Set fracture to 0.5 and paint a 512² material with deposits.
On one run the cold build took 10.06 s. A simulated shape edit took
0.20 s with zero calls to the painter. The deposit edit took 6.71 s
with zero calls to the item builder. Both products rebuilt after a
shared code change. The warm read took 8 ms. All five runs returned
identical reports and all eleven files matched. Use the call counts
for regression checks as elapsed time varies with system load.
