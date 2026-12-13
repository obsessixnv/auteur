# Whistle Bay

Steer the red bow with A/D or Left/Right (player 1). Player 2 holds Up for thrust, releases to coast, or holds Down to brake and then reverse. Both stations can share a keyboard. Press R or click RETRY to reset.

The first control starts a 30-second tide. Follow the chevrons around the lighthouse pier. Turn northeast to 045, then east to 090. Ease off near the last white arrow. Center the tug in green Dock 7, within 16 degrees of east and at or below 0.6 m/s for 36 ticks. The score is seconds remaining rounded up. Quays stop light taps and breach the hull above 1.2 m/s. Buoys mark the water and can be crossed.

## Cold MCP checks

Start each command from `game/` and complete the guide’s MCP initialization. Run the named tools in order, then close stdin. Each `film` tick advances play.

| Command | Tool calls | Visible result |
| --- | --- | --- |
| `../server win.log` | `step {"ticks":447}`, `status {}` | `won 23` and DOCK 7 SECURE! at rest in the green berth |
| `../server lose.log` | `step {"ticks":144}`, `status {}` | `lost 0` and HULL BREACHED! against the lighthouse pier |

For a picture of either ending replace the last step tick with `film {"ticks":1}`. A one-tick steering tap followed by idle also produced TIDE TURNED! at tick 1800. R reset the controls, and a shared-keyboard replay won again.

## Obstacles and guide

Static tug parts pass through static quays, so the rule checks the rotated hull against each pier before moving. A one-frame preview exceeded the film budget during renderer startup, as the guide anticipates. No missing API guidance came up. Verification used MCP recordings and 640 × 360 frames. Live keyboard and network sessions were outside the room test.
