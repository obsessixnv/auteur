# Petal Press

Read the overlaps on the left poster. Click all four stamps on the right, from the back layer to the front. Each press adds ink to the middle sheet, moves the roller and leaves a colour in the strip underneath. A used stamp locks. Click the bottom bar to see a hint, advance after a match, retry a spoiled order or replay after an ending. Keys 1–4 and Enter mirror those controls. Finish three orders before spoiling two sheets.

## Reproduce

From `game/`, run these separately. Each starts `../server` with that log, initializes MCP, lists tools and reads status. Positive numbers are absolute film ticks, so the client steps to one tick before each and films one. A negative argument uses only step and status to reach that tick.

```sh
python3 -B ../check.py win.log 1 77 160 341 378 502 503 525
python3 -B ../check.py lose.log 1 77 160 197 341 378 502 503 525
```

Both pointer recordings finish on tick 502. The roller clears by 525.

| Log | Stamps per sheet | Result | Tick 525 hash |
| --- | --- | --- | --- |
| win.log | 1234, 3412, 4213 | won 3, matching posters, no spoils | 0584672179148544 |
| lose.log | 1234, 3421, 4312 | lost 1, two spoils on order 2 | f5fe7f1c22649582 |

Both cold sessions exited 0. I checked the opening, roller, wrong overlaps, fresh sheet and both result bars. A separate input test ignored a repeated stamp, won after one spoil and restarted with empty counters. Verification used MCP. I did not launch a desktop window.

## Obstacles

The first load rejected a small screw head at 0.0081 m. The guide could clarify that recipe scale multiplies the model dimensions. Using `scale 1` for vertices already in metres fixed it. Single-frame films exceeded the 40 ms budget during startup. A longer run with `python3 -B ../check.py win.log film120 -525` averaged 25.8 ms per frame over 120 frames.
