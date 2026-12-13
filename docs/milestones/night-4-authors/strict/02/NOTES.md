# Vesper Glass

Space or the bottom button opens the dome and retries a finished game. The comet takes 24 seconds to cross the sky. Tap or hold **Q/E** for the outer gear, **A/D** for the middle and **Z/C** for the inner, or click and hold the matching keycaps. Left keys turn counterclockwise, right keys clockwise. Each notch turns 10 degrees. Center all three needles in green to put each diamond inside the gold beam. Lit centers and the filling meter show the current exposure. A slip resets it. The score is the longest uninterrupted lock in ticks.

## Reproduction

From `game/`, launch each command separately. Use the guide's MCP handshake, `tools/list` and `status`, then `tools/call` with the following tick counts. Read `status` after the final film and step. Close stdin to exit. Both processes exited 0.

| Command | MCP calls | Visible result |
| --- | --- | --- |
| `../server win.log` | `film 1`, `step 454`, `film 120`, `step 1` | E at input tick 529 keeps the outer gem lit. Full meter, WON, `won 120` at 575 and 576, hash `a20062dcd068291b`. |
| `../server lose.log` | `step 559`, `film 1`, `step 969`, `film 1`, `step 1` | The outer gem slips at 560. E comes late. At 1530 the comet sets, LOST shows 1.73 s. `lost 104` persists at 1531, hash `2be6c6011a1586cc`. |

A separate ordinary input replay checked pointer retry, pointer steering, D and Z. The room allows MCP only, so I verified recorded actions and key mappings without opening a play window.

## Obstacles

The first load rejected duplicate decoration ID 210. I separated the ranges. The guide could clarify that recipe scale multiplies the mesh coordinates. Using physical dimensions as the scale enlarged the rings beyond the dial. I changed the scale to 1 for meshes already in metres. I also moved the sunset beam completely off screen. Single-frame films included warmup and ran over budget. The final 120-frame exposure averaged 23.1 ms per frame.
