# 0295 · Read adjacent sets of campaign meshes together

20 December 2026. Extends the [bounded texture working set](0182-texture-working-set.md).

A large room can have enough meshes sharing one material to keep every import worker waiting for the same PNG. Opening independent meshes from every district at once would push hot maps out of the 64 MiB compressed-key budget. Keep the existing size bound and let two adjacent materials begin decoding together.

Count distinct pending model reads after deduplication. Keep the same worker limits below 512 reads. At 512 and above, allow up to twelve readers, bounded by available parallelism. Number hinted sets by first use. Alternate owners from two successive sets and drain the longer one before scheduling the next pair. Workers pop from the same queue, so one worker can advance while another finishes an earlier set. A job without a usable hint still occupies its own set.

No URI is opened by the hint reader. Each model still goes through the full importer. Preserve owner ordinals for diagnostics, including earlier owners that remain queued after another read fails. Keep the same decoded slots, eviction rules and validation.

## Checks

All 198 store tests passed with `cargo test --release --locked -p store`. The new 512-job test checks unequal groups, order within a pair, an unavailable document and an unpaired final set. The smaller queue test retains its original ordering.

In four pairs of local release imports, reverse order on alternate runs. Start a fresh process for every load of the same Castle Ilex campaign. Include material reads, mesh checks and tangent generation. Exclude presentation. Require identical ordered model IDs, filenames, revisions and position counts, and compare retained map bytes.

| Pair | Previous, seconds | Paired sets, seconds |
| --- | ---: | ---: |
| 1 | 13.957 | 11.819 |
| 2 | 17.241 | 13.588 |
| 3 | 18.394 | 15.558 |
| 4 | 14.230 | 13.562 |

The eight runs agreed on all 2,312 model records and retained 2,047 MiB across 349 pixel allocations. Average import time fell from 15.96 s to 13.63 s. The largest observed resident set rose by about 133 MiB. Other workloads were running, so repeat the paired measurements for a new machine. Pairing alone with eight readers had mixed results in an earlier run. Giving individual reads a fixed head start also proved sensitive to the size of the next set.
