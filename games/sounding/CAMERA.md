# The lamp on the rampart

On the way to the sluice a lamp comes between the player and the diver.
At picture **19,776** of the `open` recording, the camera jumped 2.48 metres
and turned 45.67° in a single tick. On the same controls the new camera
travels 20 cm and turns 4.83°.

| Original | Revised |
| --- | --- |
| ![Original shot one tick after the lamp blocks the diver](base-lantern.jpg) | ![Updated shot from the same input at the same tick](proof-lantern.jpg) |

The [lens](src/game/rules/lens.ts) checks the path from the previous eye
before moving. If a corner is in the way it tries a short lift or a step
sideways, then checks the sightline to both fighters. Easing a change of
target takes account of the last shot, including its field of view.
The controller still steers the diver immediately. Eight lamp posts and a
winch now share their positions with the camera's collision test.

## Reading the numbers

The original [Undertow audit](UNDERTOW.md) counted 457 moves longer than
55 cm on each ending route. A sustained right-stick turn at the limit of
the recorded input moves the camera about 56 cm every tick on this boom.
Separating those turns from moments when the player left the camera alone
makes the problem much easier to see.

| Adjacent play ticks, original → revised | Open | Seal |
| --- | ---: | ---: |
| Steps longer than 55 cm, any input | 457 → 454 | 457 → 455 |
| Steps longer than 55 cm without a look or turn command | 9 → 0 | 1 → 0 |
| Turns over 9° without a look or turn command | 41 → 0 | 33 → 0 |
| Camera swept through a wall, 5 cm radius | 7 → 0 | 3 → 0 |
| Diver's harness moved over 40 px at 640 × 360 | 36 → 0 | 31 → 0 |

Counts exclude film and chain crossings. Lock presses remain in the
no-look group. Across the two endings and a lost fight followed by a
rematch, all 557 weapon contacts kept their tick, combatants, type and
world point. The camera contributes to the state hash, so hashes change
between revisions. The revised player matched source on 96,542 states
across the eight recordings with 32 checkpoint restarts.

**Still visible.** The diver's helmet can intersect the masonry on a roll
at `open` 19,783. The diver can also cover the Rain Cantor's wound at
13,621. On the rematch the harness still moves more than 40 px twice
immediately after the retry. These measurements cover selected recordings.
A human comfort test is still open.

Run `node tests/game/continuity.mjs project` from the generated game folder
for [the short moving-camera checks](tests/game/continuity.mjs). The
[game notes](src/game/README.md) include the complete recording audits and
standalone verification.
