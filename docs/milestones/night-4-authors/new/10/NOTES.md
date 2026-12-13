# Last Chime

Match the left and right totals, then keep the beam level for 120 consecutive ticks. The first successful move starts a 20-second clock. The bell wins ties at the deadline.

Press **1–4** to select a weight by dot count, or **Space** to cycle. Tap **Left/Right** or **A/D** to slide one free socket. Hold to repeat. The weights skip occupied sockets and the axle. **R** resets or replays. The on-screen buttons also work.

Each weight contributes its dot count times its distance from the pivot. The mint panel shows that calculation. The beam rocks on a simulated torsion spring. Both equal totals and a nearly still, level beam are required for progress.

## Cold replays

From this room, each command below starts a fresh stdio MCP session through `../server` inside `game/`. The last two commands capture the first result frames. A film advances one tick here.

```sh
cd game
python3 -B ../check.py win.log step:326 status
python3 -B ../check.py lose.log step:1235 status
python3 -B ../check.py win.log step:325 film:1 status
python3 -B ../check.py lose.log step:1234 film:1 status
```

- **Win** — Tap Right three times with 4 selected. Select 3 and tap Right twice. At tick 326 the totals read 16 and 16, all twelve hold lamps light, the bell swings with sparks and the game reports `won 16`.
- **Loss** — Omit the final tap. At tick 1235 the clock empties with totals of 16 and 13, the bell swings and the game reports `lost 0`.

## Checks and obstacles

Verified the two outcomes on unchanged files. Moving after 54 steady ticks cleared the hold immediately. Replay and mouse controls worked. Fixed a duplicate decoration ID, a repeated settling sound and overlapping controls on the result tick. One-frame previews exceeded the 40 ms budget including startup. No renderer failures or clipped captions appeared.

The guide explains that controls persist through the reporting tick. A useful additional example would show how to read pointer clicks against the same bounds before drawing that tick's final button set.
