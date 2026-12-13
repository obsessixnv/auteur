# Tide Tilt

Tilt with the arrows or WASD. Hold Space to level the deck and brake. R restarts, as does clicking the result banner. A gamepad uses the D-pad, south button and Start. Follow the moving chevron right through the orange buoys, up through the teal pair, then right into the brass cup. Each cleared pair turns green. All edges, including the two inside corners, are open.

## Reproduce

From `game/`, start each command separately, initialize MCP as in the guide, then call the indicated tools. Pass counts as `{"ticks": N}` and status as `{}`. Film advances one tick.

- `../server win.log` — `film 1`, `step 149`, `status`, `step 150`, `status`, `step 165`, `status`, `film 1`. Gate counts are 1 and 2 at ticks 150 and 300. The marble sinks with sparks at 7.6 seconds. The screen reads DOCKED! and MCP reports `outcome won 457`.
- `../server lose.log` — `step 100`, `status`, `film 1`. Left tilt carries the marble off the short end, with a burst over the water at tick 93. The screen reads SPLASH! and MCP reports `outcome lost 0`.

I also checked that skipping gate one, crossing gate two and reaching the cup leaves the game running with zero gates. Retrying after a fall allowed a win in the same process.

## Implementation notes

Static pieces have no inferred motion, so the rule integrates rolling acceleration, drag, buoy collisions and swept gate crossings in deck coordinates. At a fall it holds the tilt and applies gravity vertically. The cup accepts the marble only after both gates. The guide covered the required API. Single-frame films exceeded the 40 ms budget during warmup as described in the guide. Verification used recorded actions and rendered frames.
