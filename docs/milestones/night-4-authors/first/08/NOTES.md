# Pipe Bloom

Guide water from the upper-left tank to the lower-right planter. A blue channel marks connected elbows and a moving bead marks the leak. The first rotation starts a 30-second flood clock. You can study the board before then.

Move the gold selection with the arrows or WASD. E or Space rotates clockwise and Q rotates counterclockwise. Clicking an elbow selects and turns it clockwise. Start a fresh session to replay.

## Reproduce

From this room, each command starts its own stdio MCP session. The helper launches `../server` with the named recording, initializes, calls the specified tools and closes stdin.

```sh
cd game
python3 -B ../preview.py win.log step 423 status
python3 -B ../preview.py lose.log step 1830 status
```

- Win occurs at tick 421. Eight turns connect ten blue elbows, the rose opens and the banner reads IN BLOOM! The flood gauge stops at 21%, scoring `outcome won 79`.
- Loss occurs at tick 1830. Two turns leave seven elbows wet. Water covers the bud at the red line and the banner reads FLOODED! The result is `outcome lost 0`.
- For pictures, use `step 420 film 1 status` with win.log or `step 1829 film 1 status` with lose.log. Film advances one tick. I also tested a pointer-only solution with 99% flooding.

## Rendering notes

The guide gives the label anchor but no precise text bounds. Test frames exposed a covered footer and a faint selection border. Moving the label forward and using a solid gold tile fixed both. One-frame films reported warmup overhead. The checked-in world is ready to run. The optional `garden.py` source regenerates it from this room.
