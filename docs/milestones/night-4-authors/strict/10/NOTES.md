# Bell Tower

Press **Space** to launch each ball. **A/D** or the arrow keys operate the left and right flippers. Strike near the base to shoot up the same side, or near the tip to cross the table. Three distinct lit bells win. Lit bells carry over until the third drain. **Enter** resets after either ending. The launch and replay captions also accept clicks.

From this room, each command starts a fresh `../server` inside `game/`. The numbers are absolute ticks. The helper initializes MCP, lists tools, checks status, steps to one tick before each stop, then films one frame and checks status again.

```sh
python3 -B check.py win.log 1 124 256 349 350
python3 -B check.py lose.log 1 395 715 1135 1136
```

- **Won 3** at tick 349, hash `17dc7ee14a509de9`. The launch hits the high bell. The right and left strokes ring the other two. Three green rings, three lamps and the winning caption appear.
- **Lost 2** at tick 1135, hash `e853f579bb860d44`. Missed returns drain balls at ticks 395, 715 and 1135. Two lamps stay lit and the last silver ball disappears.

Both servers exited cleanly. Another run checked pointer launch, Enter reset, a no-flipper loss and pointer reset. The original end caption hid the last hit, so I moved it lower and rechecked both routes. One-frame films exceeded the 40 ms budget, which the guide warns can include warmup. The guide covered the required API. MCP verified actions and sound requests only. Live keyboard mapping and audio playback were outside this test.
