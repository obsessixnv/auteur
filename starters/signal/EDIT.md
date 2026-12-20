# Make Firefly Junction alternate between stations

Give the switch operator a fresh turn on every trip. Keep the two-player controls, stopping distances and 60-point goal. Change the order from **Sun, Moon, Moon, Sun, Moon, Sun** to **Sun, Moon, Sun, Moon, Sun, Moon**.

## 1. Start on a copy

From an Auteur checkout with a working engine, choose two unused project names. If you already have the starter, use it in the second command.

```sh
./auteur new projects/firefly --template firefly-junction
./auteur experiment projects/firefly projects/alternate
cd projects/alternate
./game check --case light
```

The experiment saves the original as `base`. Expect a win at picture 3184 with 60 points.

## 2. Change one rule

Run `./game find stops` to locate the route and `./game dependencies const:stops` to see which rules and functions read it. Open `rules/main.ts` and change the route near the top. On this board −1 selects Sun on the left and 1 selects Moon on the right.

```diff
-const stops=[-1,1,1,-1,1,-1];
+const stops=[-1,1,-1,1,-1,1];
```

Keep the original input for the diagnosis. An old win should now fail.

```sh
./game compare base --case light
./game layout --case light --query keeper --start 937 --end 965 --baseline base
./game layout --case light --query keeper --start 937 --end 965
./game trace --case light --event input:1:right --limit 4 --values lights,choice,side
./game trace --case light --event sound:oops --body 10 --values lights,sun,moon,side,choice
```

Compare reports the first change at picture **938**, after the driver delivered light two. The scalar values still match. Read `first_presentation.layout` and confirm with both layout reports. The next instruction switches from **TAP D AGAIN FOR MOON** to **TAP A FOR SUN**. Tick 953 still presses right. The driver stops at X = 5.4 and taps Enter at tick 1498. Picture 1499 plays the rejection cue. The run loses with 20 points.

## 3. Repair the operator's recording

A batch gives the full impact before you change any recordings. Run `./game batch --baseline base --jobs 1`. Five cases fail. In `visitor` the first changed instruction is at 1167, and the first changed sound is at 2252.

Save the failing combination with `./game save alternating`. Open `takes/light.log`. Change both press and release for the last four turns. Leave every driver line and every tick in place. The branches have equal lengths.

| Press tick | Release tick | New press | New release |
| ---: | ---: | --- | --- |
| 953 | 959 | `953 1 +left` | `959 1 -left` |
| 1514 | 1520 | `1514 1 +right` | `1520 1 -right` |
| 2076 | 2082 | `2076 1 +left` | `2082 1 -left` |
| 2637 | 2643 | `2637 1 +right` | `2643 1 -right` |

```sh
./game check --case light
./game trace --case light --event value:lights --body 10 --values lights,sun,moon,side
./game compare base --case wrong
```

At picture **1499** the engine now stands at X = −5.4 and the sound is Sun. The six successful deliveries appear at pictures 377, 938, 1499, 2061, 2622 and 3184. The score is 60. The deliberately wrong route still loses with zero and has zero differing states. A passing test here means the expected loss was reproduced.

Use `check` after editing a recording. `compare` needs a case with the same input on both revisions.

## 4. Verify the whole game on a second copy

Four more recordings reach the third light. They need a matching switch change too. Return to the engine checkout. Start the script from the unchanged Firefly Junction game you generated in step 1.

```sh
cd ../..
python3 -B starters/signal/alternate.py projects/firefly projects/alternate-all
cd projects/alternate-all
./game batch --jobs 1
./game demo --case visitor
```

[The script](alternate.py) creates a new project with the revised route and five new recordings. It keeps all the old logs and flips only the relevant controls for the switch operator. The visitor's initial wrong turn and recovery both move to the opposite branch. This version is a scripted adaptation of the real keyboard recording. Check that the ten original expectations still pass.
