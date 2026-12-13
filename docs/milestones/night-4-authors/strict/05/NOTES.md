# Galewatch

Keep Cove, Reef and Spit lit for six nights. Each needs 3 power per night. Gold marks tonight’s wind per mill. Power includes stored charge. A red strip and dark houses preview a shortage. Start with 6 coins and earn 2 after each successful night.

Click the buttons or use A/S/D to add a mill for 3 coins on Cove/Reef/Spit respectively. Z/X/C add a battery cell for 2 coins in the same order. Each island can have three mills and one cell. A cell starts empty and automatically saves up to 3 surplus power. U refunds all purchases since dawn. H cycles tips. Space commits the night. R restarts after either ending.

## Cold MCP replays

From `game/`, initialize each process separately, send `notifications/initialized`, call `step` with the tick count below and check `status`. Close stdin to exit.

| Command | Ticks | Outcome | Hash |
| --- | ---: | --- | --- |
| `../server win.log` | 473 | won 18 | `812f5e856f74ab34` |
| `../server lose.log` | 390 | lost 14 | `40ef4571d8b078c5` |

The win banks three units at Cove before the calm and adds a third mill at Spit for night six. The loss builds Cove’s second mill one night too late. Its blades stop on night five, one saved unit leaves a two-unit deficit, and the panel reads DARK -2.

I checked the opening, purchases, both first result frames and the following frames. A separate input test covered refunds, limits, tips, restart and a pointer-only win. Both replays matched direct cold steps and exited cleanly.

The guide’s caption widths worked. It did not mention that adjacent buttons blend together, so I added a two-pixel gap. Single-frame films reported over budget with startup included. The room allowed MCP only, so I tested mapped actions without opening a keyboard window.
