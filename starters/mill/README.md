# Firefly Junction · Willow Mill

A two-seat night shift downstream from the rail junction. Line up the firefly on the waterwheel with three lanterns before dawn. This experiment builds a standalone level. It shares the toy workshop and bell sounds in [signal](../signal). See [the controls](PLAY.md).

From the repository root, choose a new project folder.

~~~sh
./auteur new projects/willow-mill --template willow-mill
./auteur play projects/willow-mill
./auteur demo projects/willow-mill --case recover
./auteur batch projects/willow-mill --jobs 1
python3 -B starters/mill/test_game.py
~~~

## How the catch works

The generator starts with the public empty template. In the generated project, body 12 carries the entire wheel and firefly mesh. Revolute joint 13 drives that body relative to a fixed support, with a torque limit of 36 N·m. The axle can turn 2.05 radians each way. A water pulse lasts half a second after the last held sample. The unpowered wheel coasts under a small drag. Holding Enter closes both sluices and drives toward zero speed. The animated water illustrates this motor input.

The turquoise bracket follows the next angle in the `windows` array. During steady travel a brake badge inside the rim predicts the stopping angle if Enter is pressed on the next input. It becomes a mint check within the target, allowing a small margin. The forecast accounts for one more step of travel and integrates the viscous brake with a torque cap at high speeds. If you change the mass, collision box, travel limits or motor parameters, update the estimates in `millStop`. The timing and position estimates drive the instructions and badge only. The rule reads the measured rotation and angular speed of the wheel every tick. With the brake engaged, the firefly must stay within 0.245 rad of the target at an absolute speed of at most 0.065 rad/s for 22 consecutive samples. The moving spark shows that hold. Every completed transfer lights a lamp and earns ten points. A miss can be recovered until dawn.

## Replays to inspect

| Case | What it checks |
| --- | --- |
| light | Three catches using short inputs and coasting |
| late, recover | Miss the final bracket, then compare waiting for dawn with reversing |
| slip, short | One extra tick on the brake completes the first catch |
| pilot, keeper | The wheel can turn without a brake. Neither role earns points alone |
| reset | A fresh run after a wrong first pulse |

~~~sh
./auteur trace projects/willow-mill --case light --event value:lights --body 12 --values gap,speed,lock,brake --radius 22
./auteur layout projects/willow-mill --case light --at 121
~~~

The trace reports each rule sample on the picture after the input. The test recomputes the angle from the previous picture's wheel quaternion at each of the 66 qualifying samples. For all three brakes it compares the requested marker position with the actual settled angle. It also checks button overlap, clipping, coverage of the rotor center and stray contacts.

When tuning the hinge, adjust the axle parameters at the top of [make.py](make.py) and regenerate. These set both the physical box and the prediction inputs. In a hand-edited project, changing the motor alone will invalidate the estimate. Rerun the three stopping checks after any change.

The lantern mounts and radial guide are handbuilt for the three angles and this bracket width. Update the geometry along with the rule when moving a target or changing its tolerance. The game has no dependency on generated art services or a running model.

## Ride the train to the mill

[Lantern Line](LINE.md) joins both games and gives each a local retry. The six fireflies on the train are worth 60 points. Only the score crosses from the train to the mill. Inspect the two visits to see what the wheel carries through a restart.

```sh
./auteur new projects/lantern-line --template lantern-line
cd projects/lantern-line
./game demo --case win90
./game visits --case reset --stage mill --values rail_score,lights,dawn
./game takeover --case win90 --at 3304 --player all --record ../wheel.log
```

## Brake with a synthetic wrist lift

In Lantern Line, replace player 2’s Enter key for the mill chapter. The train and player 1’s A/D turns still use the recorded keys. This offline example generates two simulated joint positions at 30 Hz. Lifting the wrist above the shoulder presses the brake. Lowering it releases the brake.

From the repository root, use the Lantern Line project above and fresh output names.

~~~sh
python3 -B starters/mill/gesture.py projects/lift.json --variant late
./auteur calibrate projects/lantern-line projects/lift.json --case win90 --at 3304 --for 565
./auteur gestures projects/lantern-line projects/lift.json --case win90 --player 2 --at 3304 --for 565 --out projects/lift-review
python3 -B starters/mill/gesture_check.py
~~~

Open `projects/lift-review/index.html` and step through the presses. The test compares three performances with the original replay. `steady` matches every input. `late` shifts the first lift by one video frame and still wins. In `report.json`, expect `seat.changed_ticks` of 4 and `seat.first_changed_picture` of 3391. With `dropout`, low wrist confidence ends the first hold early. Calibration flags a timeout at clip tick 114. Both commands exit 1 and the replay inspector shows the unfinished route.

## One tick on the brake

Start in a new Willow Mill project. Borrow the beginning of the keeper’s winning brake press from `light`. The pilot keeps following `late`. Run each export once into a fresh folder.

~~~sh
./game splice --case late --other light --player 2 --start 474 --end 484 --out ../eleven
cd ../eleven
./game splice --case late --other light --player 2 --start 474 --end 485 --out ../both
cd ../both
./game review-takes splice-474-484-2 splice-474-485-2 ../review --at 534 --radius 96 --size 960x540
~~~

Open `../review/index.html#tick=486`. Only input 485 differs. The short tap lasts 11 ticks on the left and 12 on the right. After the longer tap the wheel coasts for 54 ticks. Both keepers press Enter again at 540. At picture 550 the left firefly is 0.252 radians off target, beyond the allowed 0.245. The right is 0.225 radians off and starts a 22-picture hold. At 571 the last lantern rings on the right, winning 30 points. The left reaches dawn with 20. Both alternates retain the test that expects a loss in `late`, so the win is a test failure.

### Find the shortest successful tap

From the original project, test all 60 lengths of the winning brake press in two batches. Keep the start fixed. Each trial ends the borrowed hold and resumes the original inputs at that point.

~~~sh
./game sweep 2:grab --case late --start 474 --duration 1 --through-duration 32 --history lights --goal won --jobs 4 --out ../short
./game sweep 2:grab --case late --start 474 --duration 33 --through-duration 60 --history lights --goal won --jobs 4 --out ../long
./game import-trial ../short ../rescue --case rescue --at 474 --duration 12
~~~

Open `../short/index.html` or `../long/index.html` to see which taps worked. Select a bar to see when the lanterns lit. Lengths 12–60 win. With 23–43 ticks, the first catch starts but breaks before completion. At 44 the first catch completes at picture 518. The imported `rescue` case expects a win. The original `late` still expects a loss.
