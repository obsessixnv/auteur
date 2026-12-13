# Soup Stop

Serve all three customers in 30 seconds. On the left, hold **A** for tomato, **S** for leek or **D** for onion until all three lights glow (48 ticks). Tap **Space** to send. On the right, tap **J** for Sunset, **K** for Garden or **L** for Blush when the leading tray's center enters the mint strip. This gives the cook 81 ticks to catch it. Either ingredient can go in first. Allow 18 ticks for the toss. **Enter** restarts after either result. Both cooks can also share one keyboard.

## Cold MCP runs

Run these commands from this room. Each starts a separate `../server <name>.log` in `game/`, initializes MCP, lists tools, checks status and advances to absolute ticks. An `f` prefix films the final tick of a step. Each process exits 0 after stdin closes.

```sh
python3 -B check.py win f1 f161 f358 f488 f1091 status f1092
python3 -B check.py lose f936 f1598 f1638 f1800 status f1801
```

- **Won 3** at tick 1091, hash `e021e2f0c97435e5`. Six catches, three steaming pots, three gold checks and 12 seconds left.
- **Lost 2** at tick 1800, hash `faaf1364295f575b`. A leek goes to Blush, the replacement falls off the belt and Garden's customer leaves. The red waste light flashes twice. Both endings held on the next tick.
- `python3 -B extra.py` removes each role in turn (both lost 0 at 1800), then tests shared keys, a restart at 1100 and a different order (won 3 again at 1947).

## Checks and obstacles

Fixed a duplicate tile ID in the generator before launch. The first pictures showed a dark catch zone and an end banner that partly covered the counter. Brightened the belt and gave the result the whole conveyor row. Single-frame films exceeded the warmup budget. `python3 -B check.py win 320 m90` averaged 23.4 ms per picture. The guide covered the required API. MCP accepts named actions directly, so physical key handling and audible playback remain untested.
