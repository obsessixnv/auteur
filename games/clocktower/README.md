# Two Bells Home · Clocktower

Carry a station clock through the depot and onto the lift. The case is wider than in [Counterstep](../switchyard/README.md#counterstep). The clock swings on its own hinge. You can hear it move and see it pull against the handles. Try delivering it without hitting the post.

## Play

After the [local build](../../BUILD.md), run these commands from the repository root in order. Skip any step whose output already exists and is unchanged. Each generation step creates a separate project.

```sh
./auteur new projects/two-bells-home --template bells
python3 -B games/relay/make.py projects/two-bells-home projects/relay
python3 -B games/switchyard/make.py projects/relay projects/switchyard
python3 -B games/switchyard/counterstep.py projects/switchyard projects/counterstep
python3 -B games/clocktower/make.py projects/counterstep projects/clocktower
cd projects/clocktower
./game play --fresh
```

- Tap **Space** to skip the film. In the yard, choose **B** for solo and tap **Space** to walk to the lift automatically.
- Hold **E** to lift, then add **W**. Keep walking. Add **A** until the left counter reaches zero. After you clear the post, add **D** when prompted to return to the center. Stop at zero and release the grips. **R** retries the lift.
- In duo, Red holds **Enter** and mirrors Amber's directions with the arrow keys. If Amber slips, Red can tap **Down** to step back. Amber must grab again in time. Keep steering together. Some keyboards cannot register six keys together.
- At the tower, follow the prompts with **E**, **Enter** or both, even in solo.

## Rehearse a rescue

From the project directory, watch the late turn and take over from Red ten seconds into the lift. Hold Enter and Up, then tap Down during the warning. Keep holding Enter and Up through the recovery, add Left with Amber, then follow the return cue.

```sh
./game demo --case near-counter
./game takeover --case near-counter --player 2 --at 600 --record ../red.log
```

## Audit the replacement

Run `python3 -B games/clocktower/check.py projects/clocktower --jobs 3` from the repository root. It tests every route, the camera, physical retreat and contact, two attempts in a single recording and the position and cadence of the sounds. Investigate individual results from the generated project.

```sh
./game visits --case solo --stage freight --body 4 --contact 8181 --values dropped,bump
./game tool bypass.retry
./game tool bypass.arrival
./game sightline --case swerve --at 200 --radius 120 --body 8200
./game emitters --case swerve --body 8200 --sounds tick,tock --tolerance-mm 1
./game checkpoint base --case duo --at 1498
```

The last command deliberately reports incompatibility. An old Counterstep save cannot be loaded directly into Clocktower. The command separately tests reaching the lift again on the same recorded inputs, saving in the new revision and resuming. It leaves player saves alone.

## Record a two-minute performance

After creating Counterstep, use a new project for the longer recording. This take lets the opening finish. It changes the grip release on two additional attempts before using the existing recovery and duet.

```sh
python3 -B games/clocktower/make.py projects/counterstep projects/long-clock --performance
./auteur check projects/long-clock --case performance
./auteur film projects/long-clock ../clock-film --case performance --size 960x540
```

The check requires delivery at 6,423 and a win at 6,950. Picture zero through 7,199 inclusive give 120 seconds at 60 Hz. Keep about 4 GiB free for the PNG sequence, sound and optional FFmpeg movie at this size. The recording measures one scripted route through the campaign. It does not establish how long a new player will take.
