# Sunfall

Fill a 19-cell stained-glass arch with five different panes in 12 moves. Select with 1–5, tap the arrows or WASD to slide, use Q or E to turn left or right, and press Space to fit. R also turns right. Each turn and each fit attempt costs one move. The square needs no turns. Z lifts the most recently fitted pane without refunding its cost. Enter restarts.

Gold outlines mark the preview. Red crosses mark cells outside the arch or over mounted glass. Fitting checks every cell before committing the pane. Green checks mark mounted panes. Score counts filled cells.

## Reproduce

Run these commands in the room. Each starts a cold `../server LOG` from `game/`, initializes MCP, requests tools and status, then steps to one tick before each listed frame and films one tick. It checks status again after 60 extra ticks and closes stdin.

```sh
python3 -B probe.py win.log 1 91 187 667 668
python3 -B probe.py lose.log 1 619 643 715 763 764
python3 -B probe.py check.log 841 889 1069 1249
```

- Tick 667 shows WON + ARCH LIT, all 19 cells covered and 2 moves left. MCP reports `won 19`, hash `19432d2ad337a848`, unchanged through tick 728.
- Tick 619 shows the violet pane colliding with the blue square and teal pane. Lifting and shifting the square costs a refit. The last turn exhausts the budget at tick 763. LOST + NO MOVES leaves 3 holes. MCP reports `lost 16`, hash `4ab645077dcf5d7e`, unchanged through tick 824.
- The additional check restarts after a loss, rejects an off-frame fit and plays a different solution. The first attempt omitted a turn on the amber pane and stopped at 15 cells. Reselecting, turning and fitting it wins at tick 1249 with 1 move left.

The two primary recordings passed on their first launches. All servers exited successfully. Single-frame films reported OVER BUDGET, consistent with the guide's warmup warning. No missing guide steps surfaced. I checked the keyboard map against the recordings, but the MCP replay does not test a physical keyboard.
