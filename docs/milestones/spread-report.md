# Spread test: four unlike games on author API v2

Date: 2026-12-11. Item 2 of the director's second list. The first run (API v1, 8 counts) is in [spread-report-v1.md](spread-report-v1.md).

## Result

**The spread test passes with 0 counts.** The four games were rewritten on author API v2 (decision 0012) and named inputs (decision 0013). No core crate holds anything of any game: the only game words in `crates/` are in the test that plays them.

| | |
| --- | --- |
| Test | `crates/cli/tests/spread.rs`: 5 tests, all pass; every game is played twice and both runs agree bit for bit |
| Whole workspace | 101 tests pass, 0 fail, 3 ignored (the two speed measurements and one experiment, as before) |
| M1 hashes | unchanged: `t4_cross_machine` compares the recorded hashes of M1 and passes |
| Films | `docs/milestones/spread-films/` (one frame of each in `sheet.png`) |

## The four games

| Game | Kind | How it is played | What the game reports | What the test checks |
| --- | --- | --- | --- | --- |
| `chase` | real time, 3D | steer a ball round a wall to a goal plate while a second ball hunts it; the view follows the player | `won` with the tick when the player touches the plate; `lost` when the chaser touches the player | `won 153` with `win.log`, no outcome at tick 150, `lost 124` with no input; a finished game holds both balls within 1 cm for 100 ticks |
| `grid` | turn-based, 5 by 5 board | one cell per press; a wall or the edge refuses a move | `won` with the number of turns | 12 turns reach the exit (`won 12`); of 6 presses with 3 bad ones, 3 are turns; turns 5 s apart still work |
| `topple` | physics | two shots at a tower of six boxes; each shot is a new ball | `won` or `lost` with the boxes off the table, 300 ticks after the last shot | strong shots: `won 3` and 3 boxes lower than the table's top; weak shots: `lost 0` and the tower as built; a third press adds no ball |
| `menu` | mostly interface | a cursor on three rows; `on` and `off` set the row's switch; `ok` closes | `done` with the number of switches on | `done 1`; the values `sound 0`, `music 0`, `hints 1`, `row 0`; cursor and knobs within 1 mm of where the values put them; a press after `ok` changes nothing |

## The eight counts of the first run

| # | What was missing | What a game does now | Gone from the games |
| --- | --- | --- | --- |
| 1 | A sleeping body that is pushed did not move in that tick | Fixed in the kernel (item 1; test `a_sleeping_body_that_is_pushed_moves_in_that_tick`). `grid`'s `slow.log` places a token that has slept for 5 s | the warning in the guide that a pushed body may not move |
| 2 | No way to say what happened | `world.report("won", score)`; `step` and `status` print it | reading the end of a game from where bodies rest; the score counted by the test |
| 3 | No state that is not a body | `value.turns 0` in the world file, `world.value` and `world.set` | **the bead** and its rail in `grid`; **the knobs as state** in `menu` (they now only show the values); "the ball is not on the tee" in `topple` |
| 4 | Only `push` | `place`, `turn`, `stop`, `world.add`, `world.remove` | the 20-tick velocity controller for one move (written twice); the single ball of `topple` |
| 5 | A rule could not read what a body is | `body.shape`, `body.moves` | **walls known by the ID range 100 to 199** in `grid`; the radii and plate size written again in `chase` |
| 6 | A rule could not learn what touches | `body.touching`, `world.touching(a, b)` | "caught" worked out from distance and radii, "on the floor" from height |
| 7 | Input was three numbers per tick for the whole world | named actions per player, held until let go | x and y used as four keys in `menu`; `chase/win.log` was 170 lines and is 8 |
| 8 | No text, no colours, a fixed view | labels that show values, `N.colour`, `view.look` | the unlabelled knobs; the single high view of `chase` |

The two smaller things: rule files can share code (`games/shared/boxes.ts` is used by `grid` and `topple` through a reference line), and gravity is still one value for the whole world (`grid` and `menu` turn it off; nothing needed more).

## No constant is in two places

Checked by reading every rule file, and held by the test `the_games_use_the_api_and_not_workarounds`:

- Every size a rule uses is read from `body.shape`: the cell a token stands on (`over`, `topOf` in `shared/boxes.ts`), the top of the table and of the tee, the ends of a rail.
- Numbers that are not sizes and belong to the game's design are values of the world file: `cell`, `shots`, `ball`, `goal`, `settle`.
- The constants left in rule files are stable IDs (which body is the player) and numbers of the rule itself (steering gain, drag, jump speed). None of them is also in a world file.

## What it cost

| Game | Rule lines, v1 | Rule lines, v2 | Bodies only there to hold state, v1 | v2 |
| --- | --- | --- | --- | --- |
| `chase` | 54 | 59 (with the rule that moves the view, which v1 could not have) | 0 | 0 |
| `grid` | 67 | 33, and 17 shared with `topple` | the bead and its rail | 0 |
| `topple` | 18 | 43 (two shots, the score and the end of the game, none of which v1 had) | 0 | 0 |
| `menu` | 62 | 49 | the three knobs held the settings | 0 (the knobs show values) |

## What an author should know (all of it is in `docs/game-author.md`)

- What a rule sets is there in the next tick, not in the same one. `grid` counts a turn with `world.value("turns") + 1` and reports that number, not the value read back.
- `touching` is what the physics found one tick before.
- A finished game is not frozen by the engine. `chase` stops both balls every tick after the outcome; the player still settles 3 mm on the plate's edge.
- A label behind a body is hidden by it.

## Found on the way

A position edit made before the first tick of a world, or at the first tick after an epoch, fork or restore, was lost (decision 0012, "Found while building"). `menu` would have shown it: its knobs are placed at tick 0. Fixed in the kernel, with a test.
