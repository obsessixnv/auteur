# Spread test, first run: four unlike games on author API v1

**Kept as the record of the first run (8 counts). The games were since rewritten on API v2 and the result is in [spread-report.md](spread-report.md).** The films this file names were replaced by those of the second run.

Date: 2026-12-10. Item h of the director's list.

## What was built

Four games in `games/`, each a world file, rule files in TypeScript checked against `crates/script/api/engine.d.ts`, and input logs. No core crate was changed for them. `crates/cli/tests/spread.rs` plays each through `eng live` with recorded inputs, twice, and reads the result from where the bodies are. All four tests pass and both runs of each agree bit for bit.

| Game | Kind | How it is played | What the test checks |
|---|---|---|---|
| `chase` | real time, 3D | steer a ball round a wall to a goal plate while a second ball hunts it | with `win.log` the player rests on the plate and the chaser is more than 2 m away; with no input the chaser touches the player at the start point |
| `grid` | turn-based, 5 by 5 grid | one cell per turn; walls and the board edge refuse a move; a bead counts the turns | 12 turns reach the exit and the bead is 12 cells on; of 6 records with 4 bad ones, 2 are turns; turns 5 s apart still work |
| `topple` | physics | one shot at a tower of six boxes on a table | a strong shot leaves 4 boxes off the table, a weak one 0 and the tower as built |
| `menu` | mostly interface | a cursor moves between three rows and turns each row's switch on or off | after 10 records the cursor and the three knobs are where they should be, within 1 mm |

Films: `docs/milestones/spread-films/` (one frame of each in `sheet.png`).

## Result

**The games run, but the test fails on 8 counts.** Each of these is something a game needed that the author API or the core crates do not give. None was fixed; each was worked round inside the game, and the cost of that is given.

| # | What was needed | Where | What the game did instead |
|---|---|---|---|
| 1 | **A body that is pushed moves in that tick.** A body that has gone to sleep does not: after the push it reports the new velocity and the old position for one tick. Seen in `menu`: tick 45 push, tick 46 velocity `0 -3 0`, position unchanged. This is a fault in the kernel, not a missing feature. | kernel | `grid` and `menu` cannot use "the piece has left its cell" to know a move has begun. They start a piece at 3 m/s and land it at 1.5 m/s, and tell the two apart by speed. |
| 2 | **A way for a rule to say what happened**: won, lost, a score. A rule can only push bodies. | author API | `chase` holds both balls still once the game is over, so the end can be read from the world. In `topple` the score is counted by the test, not by the game. No game can end a run. |
| 3 | **State that is not a body.** A turn count, a setting, "the shot has been taken". | author API, world file | `grid` keeps the turn count as the position of a bead on a rail. `menu` keeps each setting as the position of a knob. `topple` knows the shot is taken because the ball is not on the tee. This follows invariant 2 to the letter, and it works, but a number costs a body, a rail and a controller. |
| 4 | **Commands other than `push`**: put a body at a place, add or remove a body, turn a body. | author API | A one-cell move is a 20-tick velocity controller (about 20 lines, written twice). `topple` has one ball and no second shot, and cannot set the tower up again. |
| 5 | **What a body is**: its shape, its size, whether it can move. `Body` has only ID, position, rotation and velocities. | author API | `grid` knows walls by an ID range (100 to 199). `chase` has the two radii and the size of the goal plate written again as constants in the rule, so those values are in two places, which is against invariant 1. |
| 6 | **Which bodies touch.** | author API | `chase` works out "caught" from the distance and the radii, and "on the floor" from the height. Both are wrong for any shape but a ball on a flat floor. |
| 7 | **Input with names and more than one source.** Input is three whole numbers per tick for the whole world. There is no pointer, no text, no second player, and a held key is one line per tick (`chase/win.log` is 170 lines for one run). | kernel, input log | `menu` uses x and y of the record as four keys. The games define what the numbers mean in comments. |
| 8 | **Drawing the author controls.** No text, so `menu` has no words on it and a switch does not say what it sets. Colours come from the body ID. The view is fixed in the world file and a rule cannot move it, so `chase` cannot follow the player. | render, world file, author API | `menu` is three unlabelled knobs. `chase` is seen from one high point. |

Two smaller things, not counted: rule files of different games cannot share code (the arrive function is in both `grid` and `menu`; decision 0007 rejected modules), and gravity is one value for the whole world, so `grid` and `menu` turn it off.

## What held up

- Rules that keep no state were enough for all four games, with the cost in count 3.
- Every run is the same twice, including the physics of the tower.
- The films and `eng live` needed nothing new: `eng film --rules` drew each game as it is.

## For the director

Counts 2, 3 and 4 are one design question: what a rule may ask for besides a push, and where values that are not bodies live in the world file. Count 1 is a fault and should be fixed whatever is decided. I have not changed any of it.
