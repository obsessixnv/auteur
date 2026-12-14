# Two Bells Home · Switchyard

Guide a 20 kg parcel past a striped post on the freight platform. The parcel rests on the crew's arms. It can spin, knock them over, scrape the post and still land, or pass cleanly. The campaign keeps the opening, approach and final duet.

## Play

After the [local build](../../BUILD.md), create the stages below in fresh directories. Reuse an existing Two Bells Home or [Relay](../relay/README.md) by skipping the corresponding lines.

```sh
./auteur new projects/two-bells-home --template bells
python3 -B games/relay/make.py projects/two-bells-home projects/relay
python3 -B games/switchyard/make.py projects/relay projects/switchyard
python3 -B games/switchyard/check.py projects/switchyard --jobs 3
cd projects/switchyard
./game play --fresh
```

1. Tap Space to skip the film. Tap it in the yard for a guided walk. B switches between one and two players before the lift.
2. Hold E and Enter to lift. Keep both held. Walk forward with W and Up. Add A and Left together for five steps. The counter shows how many are left.
3. Keep walking as the parcel passes the post. Add D and Right when prompted to return to the center. Stop at zero forward steps, then release the grips. R retries. Solo uses E and WASD.
4. If a partner slips, tap F as Amber or Right Shift as Red while the other player grabs again. Both players letting go ends the carry. The closing duet uses both grip keys even in solo.

A shared keyboard needs to register six keys together. If some actions fail to register, try solo or use a second player's gamepad for steering and grip. Relay's brace uses the keyboard.

## Inspect the detour

```sh
./game demo --case swerve
./game tool bypass.clear
./game trace --case straight --event contact:4:8181 --limit 1
./game review-takes straight swerve ../yard-film --at 940 --radius 240
./game studio ../yard-replay.html --case swerve --at 910 --radius 110
```

The two recordings differ before the film starts. Compare the input logs to find the start of steering. The replay viewer shows sampled transforms and collision geometry. Use the film for the lit scene and skinned characters.

The extension books a lateral target every stride when both players agree. The controller drives the boots and the solver moves the parcel. The check counts contact samples, travel and support. These are separate from foot sliding, human timing and comfort. The obstacle and route hints are specific to this experiment.
