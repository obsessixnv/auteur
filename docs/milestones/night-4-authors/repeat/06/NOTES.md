# Moth 07

Press Enter to drop. Use A/D or the left/right arrows to tilt, Space, W or Up to burn, and R to reset. The lander drifts right. Leave it tilted left for the first burn and start to level it when the D cue appears. The tank holds 3.4 seconds of thrust.

Fit both skids on the mint deck with all three indicators green. Limits are 8° from vertical, 0.8 m/s sideways and 1.65 m/s down. Leaving the flight area also ends the attempt. A touchdown earns 100 plus the remaining fuel ticks.

## Cold MCP checks

Run each command from this room. The included Python client starts a fresh `../server LOG` in `game/`, initializes MCP and sends the step and status requests. An optional `film:1` advances one more tick for a 640 × 360 frame.

| Command | Observed result |
| --- | --- |
| `python3 -B replay.py win.log 240 status` | `won 230`, touchdown with dust, 0° bank and 1.20 m/s drop |
| `python3 -B replay.py lose.log 270 status` | `lost 0`, HARD LANDING with sparks, 2.01 m/s drop |
| `python3 -B replay.py miss.log 310 status` | `lost 0`, MISSED PAD even with three green indicators |

The hard landing uses the same burn shifted eight ticks earlier. A separate reset and fuel test showed TANK EMPTY and thrust stopped while the key stayed held.

The main challenge was detecting the lower skid as the lander rolls. The rule projects the corners and interpolates first contact. One-frame previews included renderer warmup and ran over budget as the guide describes. No missing API instructions affected this game.
