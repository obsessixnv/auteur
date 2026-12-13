# Fanfare

Two seats share a side view. P1 holds **W** to launch and heat or **S** to vent. Release to level off. P2 holds **Up** to reel in or **Down** to lower the basket. Moving the winch can also start the parade. Release to lock the line.

Clear three increasingly tall rooftops and fly beneath two bridges. Each cleared obstacle earns 100 points. Lower the basket under each bridge to ring an optional 50-point bell. Reel it back in before climbing past the next roof.

## Replays

From this room, each command starts a fresh `../server` inside `game/`. Positive arguments are absolute ticks to film. A negative argument steps to the absolute tick without filming.

```sh
python3 -B replay.py win.log 1 232 450 1160 -1161
python3 -B replay.py lose.log 599 -600
```

| Recording | First result | Score | Hash | Visible ending |
| --- | --- | ---: | --- | --- |
| win.log | won at 1160 | 600 | 8dd67ae2d8078282 | Both intact beside the big top, five gates and two bells |
| lose.log | lost at 599 | 250 | 85f4b739f2cc61a2 | Sparks at the second roof and a basket snag message |

Both outcomes persisted on the next tick. Both sessions exited cleanly. The pilot alone snagged the first roof, the winch operator alone hit it with the balloon, and skipping the first descent hit the bridge. Keeping the basket high won with 500.

## Authoring notes

The first preview exposed a finish sign behind the balloon and a gap in the bridge collision test above the deck. Both were corrected before the replays above. A 96-frame film averaged 31 ms per frame including warmup. No guide omissions blocked the game. The MCP recordings exercise named actions only, so actual keyboard input and audio playback were untested.
