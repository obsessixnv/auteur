# 0180. Resolve many body edits in one transaction

Provisional, chosen unattended.

A pose-heavy rule can move hundreds of bodies in a tick. Each patch previously scanned both the ordered scene and the live world for its ID. On a stage with 1,282 bodies that can mean hundreds of thousands of comparisons in one transaction.

After the usual validation, a transaction with at least 64 body patches visits the rigid bodies once and sorts temporary handles by stable ID. A binary search in the scene locates the body and its matching slot. Check the ID at that slot before using the handle. An added body, added or replaced joint, or removal anywhere in the transaction keeps the direct world lookup for the whole transaction. Replacing an object under the same ID can change its handle immediately. The list is local to one call and never enters a snapshot, state hash or ordering decision.

Process every edit in the original order, including repeated IDs. Keep the second application to the intermediate scene, wakeups and solver schedule unchanged. This costs a temporary pair per rigid body for a large batch. In a sweep from 1 to 1,024 patches on the 1,282-body stage, indexing small batches was sometimes slower. The cutoff of 64 keeps those calls on the direct path.

## Checks

`cargo test --release --locked -p kernel --test edit --test moving_set` covers rejected transactions, sparse 64-bit IDs, reversed and repeated patches, shape changes, removal and recreation, snapshots and continuation. A 96-body transaction must give exactly the bodies and hashes obtained by applying the same edits individually. Invalid final edits must leave the entire snapshot and live poses intact.

For a release comparison against c6f47e6, replay Vesper Keep's six districts with 180 ticks each, moving, evading and attacking before each forced transition. The diagnostic drives the normal `eng player --render state` command with player one's recorded input and an idle second seat. Measure after ready. Compare every hash, the sampled state table and the resulting input log byte for byte.

All seven 1,080-tick pairs matched, including all 1,081 hashes per run. In four simultaneous pairs on separate two-core sets, swapping sets each trial, median main-thread CPU time went from 3,427 to 2,962 ms. Median elapsed time went from 3,493 to 3,024 ms. Three sequential pairs on four cores gave CPU medians of 3,114 and 2,923 ms, with one much slower indexed run. Short stages varied. On the lighter summit the simultaneous median CPU time rose from 265 to 295 ms. These measurements cover the state player on one host. They do not measure display latency or guarantee faster frames in each district.
