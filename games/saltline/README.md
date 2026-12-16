# Saltline · The Causeway

[![Recovery 07 approaching the bend on a storm-lit, flooded causeway](../../docs/showcase/saltline.png)](../../docs/showcase/saltline.mp4)

[Watch a complete rescue](../../docs/showcase/saltline.mp4) · [Controls and driving tips](PLAY.md) · [Art and sound sources](ART.md)

An ambulance has slid down the slipway. Cross the broken road, stop above the water, hook the ambulance and pull it onto the flat. You have two minutes. The driver can work the winch alone, or a second person can control it on the same keyboard.

**Start with W.** Steer with A and D. Hold Space when the braking warning appears. Keep the brake down and hold E to attach and reel. When prompted, release Space and back up with S. Try Q to pay out if the tension rises. A second operator can use I and K. Press R to retry before filing the report with Enter.

## Play or edit

[Build Auteur](../../BUILD.md#quick-start) first. Run these commands at the checkout root with a fresh project name.

```sh
python3 -B games/saltline/make.py projects/causeway
./projects/causeway/game play --fresh
```

The builder starts from the empty template. You can edit the resulting `scene.world`, `rules/main.ts`, `play.keys`, models and takes directly. Changes to the generators in this directory apply to the **next** build. Use another project name to keep your edits.

## Drive from the cab

![Recovery 07 approaching the summit from the driver's seat](../../docs/showcase/saltline-cab.png)

Press **V** once you're moving. The left needle reads engine revs and the right one reads cable tension in kilonewtons. **C** switches to an exterior view. **H** hides the on-screen instruments. The dials in the cab keep working.

The [camera](interior.ts) follows the driver's position and velocity, including the motion of the body as it pitches. The [steering wheel, gauges and indicator lamps](cockpit.py) attach to the same chassis. To inspect the tension needle after the driver attaches, run

```sh
./auteur moment projects/causeway --case cab --at 1210 --query 34
```

## Follow the line

Try asking an agent to make the cable hang lower when you pay out. Watch what happens at the top of the ramp. The cable can clear both ends and still pass through the concrete in the middle.

```sh
./auteur studio projects/causeway causeway.html --case ease --at 1380 --radius 85
./auteur moment projects/causeway --case ease --at 1380 --query 25
./auteur moment projects/causeway --case rescue --at 1320 --query panel
```

Open `causeway.html` and scrub the recording. The first query examines one of the ten sections between the two tow points. The second shows the instruments the player saw during a pull. In [recovery.ts](recovery.ts), `drop` limits sag against the ramp, including the point where its slope changes. [The test](test_game.py) reconstructs the ends of the sections from their recorded poses, checks for gaps and measures clearance across 571 consecutive frames.

## Check a change

```sh
./auteur batch projects/causeway --jobs 3
python3 -B -m unittest -v games.saltline.test_game
```

The first command exercises your editable copy. The second rebuilds the project from this directory. Each case checks both vehicles every tick against 36 m/s linear speed and 10 rad/s angular speed limits.

| Recording | What to look for |
| --- | --- |
| `rescue` | One driver crosses the gap and secures the ambulance. |
| `cab` | The same drive switches cameras seven times. Neither vehicle should change its path. |
| `crew` | The second input stream operates the winch. |
| `ease` | The operator pays out slack and recovers the load. |
| `snap` | A hard reverse under load breaks the line. |
| `wash` | The truck leaves the road and enters the water. |
| `reset` | Retry after the crash and match the solo score. |
| `idle` | The opening shot leaves the mission timer untouched. |
| `timeout` | The clock runs out after 7,200 active ticks. |

### Test a driver's reaction time

The [four additional drives](drives/) came from a playtester agent that could read the controls and see the screen. It had no access to the code, recorded solutions or engine readings. The agent could pause between decisions. It finished all four drives, but twice the brake warning led to a stop short of the working range. Choosing the other camera also hid the ambulance behind the truck.

Run the timing experiment against an editable project with

```sh
python3 -B games/saltline/braking.py projects/causeway --jobs 3
```

The test replays each approach, finds the first brake warning and varies the delay before pressing Space. It holds the brake, attaches the winch and checks every visible section for a full second. The warning uses closing speed and tyre grip. A raised winch keeps the line clear of the ramp when the driver reacts immediately.

The original warning passed 9 of 21 stopping checks. The revision passed all 21 plus 22 trials on two more approaches. Across the 43 pulls the smallest gap between the cable and the road was 5.9 cm. The test requires more than 3 cm. It covers five paths and delays from zero to 600 ms. It cannot tell us how a person will steer under pressure.

To inspect one approach in the browser, use the engine's [reaction test](../../docs/decisions/0157-reaction-time.md). Panel 834 is the braking warning.

```sh
./auteur react projects/causeway 1:brake --case rescue --cue panel:834 --expect ready=1 \
  --duration 155 --end 90 --step 6 --jobs 3 --out brakes --preview
```

Open `brakes/index.html` and use the arrow keys. Each pair shows the result of braking and continuing on the previous controls at the same instant. Look at `ready` first. The win or loss also depends on what happens when the original driver takes over again. Drop `--preview` for a quicker test with no pictures.

### Record the rescue

To make the full 38.5-second film from the recorded controls, install FFmpeg and run

```sh
./auteur reel projects/causeway games/saltline/cab.json causeway-film --controls --size 1920x1080
```

The film folder includes the video, stereo mix and a frame-by-frame list of simulation hashes. Use [rescue.json](rescue.json) for the exterior drive. [The original film](../../docs/showcase/saltline.mp4) shows revision `3513639`, before the braking, camera and spray changes.

## Where the behaviour lives

- [Chassis](chassis.ts) casts four rays per vehicle to find the road. Springs, tyre forces, braking, drag and buoyancy act on rigid bodies. The wheels follow those contact measurements. Each vehicle has a box collider.
- [Recovery](recovery.ts) checks the approach and line of sight. Extension and relative speed set the pull on the tow points. The line can stall or fail. Its [visible sections](../../docs/decisions/0154-visual-spans.md) follow the two vehicles after physics. The cable has no independent mass or wrapping around obstacles.
- [Display](display.ts), [camera](camera.ts) and [sound](radio.ts) read the run as it unfolds. The distance warning changes with speed, the camera swings out at the slipway and the winch sound changes under load.

This is one short mission. The waves are a shared height field, the yard and islands are scenery, and the second operator shares the driver's view. The recordings exercise timing and physics. Difficulty and steering feel still need human playtesting.
