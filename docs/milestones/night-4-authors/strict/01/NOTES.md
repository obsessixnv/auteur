# Last Light

Use arrows or WASD to walk or push. Tap for one tile, hold to repeat. R restarts, as does clicking the stranded or ending banner. The first valid move starts a 45-second clock. Match the color and stripe count on each socket. Lenses lock on arrival. The keeper cannot pull, shove two lenses together, or cross open water and iron moorings.

## Reproduce

From this room, each command below starts a fresh stdio MCP service in `game/` with the same world and rules. The numbers are absolute ticks. The client steps to one tick before each target, films one tick and reads status.

```sh
cd game
python3 -B ../play.py win.log 1 130 501 897 898
python3 -B ../play.py lose.log 1 201 2800 2801
python3 -B ../play.py check.log 3 103 113 189
```

- **Won 3** at tick 897, hash `e5baa53197b2097a`. Eleven pushes seat all three lenses. Sparks fly, the lighthouse beams switch on and the display shows 32 seconds left.
- **Lost 2** at tick 2800, hash `f118f28b2afb5b7b`. A third push left strands lens III at tick 201. Two lenses still lock before the tide floods the lower pier. Each result held on the next tick.
- The extra run checked edge recoil, held inputs and both forms of restart. The clock and board reset at ticks 113 and 189.

## Authoring notes

The first pair of runs reached both endings. A fixed red segment stayed visible at zero, so I removed it, added the surge and replayed both routes. Single-frame films reported over budget with warmup. No sustained speed measurement or windowed keyboard test was made. The guide covered the required MCP exchange. A short example of buffering taps during grid movement would help.
