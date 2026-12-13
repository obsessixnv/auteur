# Night Post

Click the numbered bin or its button for the leftmost parcel. Bay is 1, Dune is 2 and Rose is 3. The keys 1/2/3 or A/S/D also work. Click Play Again or press Enter after a shift.

The first box waits for you. After each half-second delivery, the next parcel moves toward the red line. The belt speeds up each round. A wrong bin or a timeout lights one red lamp. Two errors end the shift. Clear all nine parcels with at most one error to win.

## Reproduce

From this room, each command below starts a fresh stdio MCP session through `../server` inside `game/`. The logs use only pointer presses and releases. Each final film call advances one more tick.

```sh
cd game
python3 -B ../check.py win.log step:960 film:1 status
python3 -B ../check.py lose.log step:250 status film:1
```

- Win showed `outcome won 9` at tick 960, SHIFT WON and 3/3 in all three bins.
- Loss showed `outcome lost 0` at tick 250, SHIFT LOST, BAD 2/2 and both lamps red.
- Additional replay checks confirmed that one mistake still allows a win with 8 and two unattended parcels cause a loss.

The first replay banner left two letters of the instruction visible. Widening it cleared them. The guide could mention that controls drawn on the reporting tick still appear in that frame. The replay button appears on the following tick. Single-frame film previews exceeded the timing budget during startup.
