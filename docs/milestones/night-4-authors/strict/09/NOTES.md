# Vault 9

Type four letters from A through F. Repeats are allowed. Left erases one letter and Enter tests a full guess. The eight keys on screen also accept clicks. Green counts letters in the right spot. Gold counts remaining matches in other spots, using each copy once. After a result, press R or click the result to try another vault.

## Reproduce

From `game/`, start each command separately. Use the guide's MCP handshake, request `tools/list` and `status`, then make the indicated tool calls with tick counts. Close stdin after the last status. Both final runs began at hash `664a76a19d5db58e` and exited 0.

| Command | MCP calls | Result |
| --- | --- | --- |
| `../server win.log` | `film 1`, `step 439`, `film 1`, `status` | Tick 441, `won 2`, hash `6619cac180f27133`. The door opens onto six gold bars. |
| `../server lose.log` | `film 1`, `step 529`, `film 1`, `status` | Tick 531, `lost 0`, hash `50b279fabad10af2`. A red plate reveals the code over the closed dial. |

The winning guesses ABCD, DEFA, CCBA and BCAA narrow 1,296 combinations to 132, 10, 2 and 1. BACA opens the door. The losing route still has two candidates after five tries and chooses BACF. Changing only that last F to A gave `won 1` on turn six. A win scores one plus unused tries.

## Checks and obstacles

Verified incomplete input, erasure, repeated letters, pointer entry and starting new vaults after both outcomes. The first pictures exposed a long hint and dark numbers. Shorter text and brighter enamel fixed both. One-frame films exceeded budget during warmup. An 80-frame film averaged 32.8 ms.

The guide explains numeric label substitution but gives no direct way to display a changing letter history. Movable strokes draw each letter. MCP exercised the mapped actions. Physical key delivery and speaker output were outside this room's MCP checks.
