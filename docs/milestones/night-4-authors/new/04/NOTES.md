# Luna Duo

Make three catches before the second fall. P1 taps Space when **LET GO!** appears. P2 holds Left or Right to put the bar under the gold chevron, then stops when it turns turquoise. The lit rail changes sides after a catch and the swing speeds up. An off-rail landing always misses. P1 presses Enter after either ending to replay. The same keys work on one keyboard or in separate player windows.

## Cold replays

From `game/`, start each command separately, initialize MCP as in section 4 of the guide, and send the indicated tools in order. Close stdin between runs.

| Command | MCP calls | Result |
| --- | --- | --- |
| `../server win.log` | `step {"ticks":515}`, `status {}` | `won 3`, three catches, zero falls. The flyer stands on the bar with sparks and **WIN! ENTER**. |
| `../server lose.log` | `step {"ticks":287}`, `status {}` | `lost 0`, two falls. An early release and a late interception leave the flyer on the floor with **LOST! ENTER**. |

For a picture of the first ending frame use 514 or 286 steps, then `film {"ticks":1}`. Both outcomes persisted through another step. A separate input check verified the shared-keyboard actions and replay.

## Authoring notes

The rule animates static pieces and tests the instant the boots cross the bar, interpolating the catcher's motion. A backward release could leave the frame, so the curtains now bounce it inward. Single-frame warmup exceeded the budget. With `win.log`, 39 steps then 120 film ticks averaged 22.8 ms per picture. No guide gaps blocked the game. The room-specific `../server [log]` command came from the brief.
