# 0293 · Count welded mesh components as triangles arrive

20 December 2026. Extends the mesh import checks.

A single detailed castle uses more than eleven million vertex records across its visible models and mounts. The component check used to allocate a list of outgoing edges at each point, then walk all those edges to find the connected pieces. It also looked up the same position again on every visit to a vertex.

For each source index, cache the first index at its exact position. Signed zeros weld. Count an index as used only when an authored corner references it. Join two edges per face in a disjoint set with rank and path compression. Each successful union removes one component, so the final count is the number of used positions minus the number of successful unions.

Use lookup tables for exact positions, normal support and directed edges. Index assignment and winding errors follow authored triangle order. When several normals lack support, explicitly select the smallest welded position index and normal-bit tuple, preserving the old diagnostic in any table order. Keep the validation before reduction and the separate checks after scaling, simplification and tangent splitting.

## Checks

Require equality with an independent transitive closure over every subset of nine faces in both orders. These 1,024 small graphs exercise disconnected islands, bridges through signed zeros, revisited positions and unused duplicates. Also check out-of-range indices and two unsupported normals in opposite face orders. All 197 store tests passed locally.

For a separate local timing study, build the same release importer twice, instrumenting the interval around each call to `validate_parts`. Load the same unaltered Crown Garden campaign in a fresh process for each sample. Require unchanged ordered lists of model ID, filename, revision and position count, and at least a 20% reduction in summed validation time on both paired passes.

| Sample | Before | With disjoint sets |
| --- | ---: | ---: |
| 2,386 validation calls, pass one | 11.578 s | 6.551 s |
| 2,386 validation calls, pass two | 10.772 s | 6.751 s |

These intervals overlap across eight workers. Total elapsed import in the same four passes remained between 13.15 and 13.41 seconds. All 2,312 model records agreed. The change saves work in validation. Loading images and preparing tangents still dominate the time to start play.
