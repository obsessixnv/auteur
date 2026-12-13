# Ridge Line

The trains share a single bridge. **A** chooses direct or ridge for red. **D** selects the blue or red platform for the next arrival. **Space** starts, pauses or resumes. The three buttons also accept clicks. Gold blades show the selected tracks. Each train commits when its centre reaches the switch. Start a fresh session to retry.

For a win, choose ridge and blue, then start. Once blue clears D, switch D back to red while red is crossing the bridge. Pause to make the change if needed. Starting on the default tracks causes a collision.

## Cold replays

Run from this room. Each command launches a new `../server RECORDING` in `game/`, initializes MCP, calls `step` for the stated tick count, reads `status`, then calls `film` for one extra tick.

```sh
python3 -B replay.py win.log 700 status film:1
python3 -B replay.py lose.log 300 status film:1
```

- Tick 700 gave `won 2` and hash `c71ee9e3aee53fd0`. Both trains stood at matching platforms under a 2/2 tally.
- Tick 300 gave `lost 0` and hash `f9f7874cb16a26a4`. The two cabs met at the merge and the display read COLLISION AT THE BRIDGE.

Extra tests covered pointer controls, switching while paused, a wrong platform and a rear-end collision at blue.

## Authoring notes

The first preview clipped the bottoms of labels. Raising the text above its panel fixed the clipping. The guide could mention that facing the camera can put part of a label below a horizontal surface. It could also confirm that `place` and `turn` work on static bodies. Ridge Line uses both with a rectangle overlap test for train collisions. Single-frame films reported warmup above the 40 ms budget. No interactive frame rate was measured.
