# 0230. Earn a new checkpoint after an edit

Provisional, chosen unattended.

[0159](0159-save-transfer.md) requires every state hash, ordered campaign event and the save record apart from identity and checksum to agree. Keep this contract and normal load checks intact. A new prop or value can change the first hash for an otherwise unchanged approach. Offer a separate, explicit [authoring command](../../authoring/reearn.py) for that investigation. Never substitute this comparison after a strict failure.

The caller supplies the trusted previous game through the CLI. On a private copy, require the original input history to earn the exact original bytes, then reopen the file in another native process at its own tick and hash. On a private copy of current source, earn a new save from zero. Require the exact canonical inputs, stage, clock and event in that file. Check every numbered hash against the trace of its own run and every campaign event against native output. Across runs require exact text for every old named value and every shared observation listed in the [manual](../../authoring/AGENT.md#re-earn-a-checkpoint-after-adding-scenery-or-values). Use SHA-256 for bulky columns and player controls. Keep the first whole-state disagreement separate from the first observation that blocks export.

On a pass, reopen the new game's own save in a separate process at the earned tick and hash. This step takes zero further inputs. A new output project can become visible only after rechecking the original save, controls, engines, projects, previous package and staged copy. The report omits control text and individual scalar readings. No command rewrites a save identity or designates a build using a path from the save.

The limits are progress format 1, 16 MiB, 36,000 ticks, four native runs with 300 seconds each, 4 MiB per trace row and 256 MiB per compressed comparison table. On POSIX a named pipe keeps full pose rows off disk and allows the progress writer to resolve the trace path. Other systems need temporary space for the raw traces too. Additional space is required for private project or build copies. Only observations after each completed tick are visible. A value discarded on a level cut or a change to an unobserved part of physics can escape this comparison.

## Evidence

Run `python3 -B -m unittest -v authoring.test_reearn authoring.test_upgrade`. The two-level fixture includes a carried value, held inputs and a later win. Refusals include a missing earlier event with equal state hashes, a missing target, a temporary score or old value change, removal of a value, a moved dynamic body, damaged evidence and a concurrent edit to the live save.

The Last Toll on Linux used previous package `c96b6c0faef4`, edited source inventory `3af12eb54d9d` and engine `e1b59fb9b94e`. The revised project rejected the old save on direct load. The strict comparison refused at picture zero. The new comparison found 156 old values and 13 new values. Rush and cut earned the same byte-identical save at 755. Ring earned another at 1,100. Across those two distinct approaches, all 289,692 old scalar readings matched. The new source save was also refused by the revised package, which had its own identity.

A separate continuation test resumed copies of the newly earned saves using the revised recordings. All 25,300 states including restart pictures matched the revised reference logs through the endings. The source and package inventories stayed unchanged.

A second run used clean [Silver builds](../../games/toll/README.md#silver) from the two published revisions and the [smaller launcher](0229-small-release.md). Package `308a11804ec7` supplied the original saves. Source `fa8724796af4` under engine `88abbaed33fc` earned both revised saves. The approach counts, 25,300 continuation states and final scores all matched the first experiment.

| Recording | Restart | Matched states | Final score |
| --- | ---: | ---: | ---: |
| Rush | 755 | 3,743 | 1 |
| Cut | 755 | 6,484 | 2 |
| Ring | 1,100 | 6,106 | 1 |
| Early | 755 | 3,776 | 1 |
| Late | 755 | 5,191 | 2 |

A separate Linux limit test re-earned picture 36,000 with 512 separated dynamic balls at rest under zero gravity. All 36,001 pictures passed in 88.19 seconds for the comparison and both restores. The two compressed tables totalled 1,589,329 bytes. Python peaked at 36,700 KiB and the largest child at 112,236 KiB. Moving bodies and rapidly changing fields can cost more.
