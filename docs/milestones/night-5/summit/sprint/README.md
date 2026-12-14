# Sprint

[Watch the new run](../../films/track.mp4) · [Round 3 braking](../../round-3/sprint/next.md)

Hold **W** or **Up** to run, steer with **A** and **D** or the arrow keys, and release forward to stop. On a pad, push the stick forward and lean it left or right. Bring it back to centre to brake. In the forward sector, the outer 20% of stick travel requests a full run. Inside that band the requested speed eases with the stick.

From the repository root, play the scene with the engine binary.

```sh
d=scenes/body/summit/sprint
target/debug/eng play "$d/game.world" --rules "$d/rules" --keys "$d/play.keys"
```

[The recording](../../../../../scenes/body/summit/sprint/play.log) holds forward from tick 0, adds a left turn at 170, releases the turn at 225 and releases forward at 340. Add `--inputs "$d/play.log" --for 530` to watch it. One tick is 1/60 s. Distance labels mark the original straight line at metre intervals.

## How it runs

[The rule](../../../../../scenes/body/summit/sprint/rules/run.ts) reads the player each tick. It commits one new step centre and heading per step, keeps eight past centres and forecasts the next seven. A constant-height inverted pendulum gives a horizontal centre-of-mass reference and velocity. Actual mass-weighted positions, velocity, trunk attitude and contact on each sole feed the next joint requests.

Each step takes 19 ticks, with 0.48974 m between successive step centres at full speed. On a full release the runner finishes the loaded step. Braking starts at the next footfall, at most 18 ticks later. The supporting knee extends, then both knees bend near the handoff so the trailing shoe lifts before the other lands. A yaw error can bring the trailing toe directly behind the planted heel. The hip opens early when that happens. During braking the steps shorten, the controller returns to walking support and the final balance target moves toward the midpoint of the two measured shoes.

The scene retains Helm’s 70 kg, 13 free bodies, 12 joints, limits, motor caps, gravity and 48 physics substeps. The rule sends angle targets to those motors. The ground is the only fixed body. The metre signs have no collision shapes.

## Evidence

Run the common [exam](../check.py) with the compiled Summit probe available.

```sh
python3 docs/milestones/night-5/summit/check.py sprint
python3 docs/milestones/night-5/summit/check.py sprint --fresh
```

The standard set varies the start time, turn, release and translated positions over 20 distinct inputs. The fresh set also varies the components of a circular stick within its radius. Each active run is paired with idle and straight input from the same world. The [measurements](../measure.py) use actual positions and contacts. They count unsupported intervals with both soles above the floor, single-shoe landings, forward distance, speed and the response to steering. The last check requires both feet down and limits the drift and speed of both pelvis and chest after braking.

To add the painted track, run the following commands. The camera covers a section of the training ground. Its painted surface ends after 48 m in each direction. Keep the unpainted world for longer runs.

```sh
python3 -B scenes/body/summit/sprint/track.py
d=scenes/body/summit/sprint
target/debug/eng play target/piste/sprint/game.world --rules "$d/rules" --keys "$d/play.keys" --render pbr
python3 -B docs/milestones/night-5/summit/check.py sprint --pad
python3 -B docs/milestones/night-5/summit/check.py sprint --audit
```

## Round 2 frozen version and limits

The following results cover the older 0.501 m stride at `d3cd5a9`.

The [independent check](held_out.py) exercises seeds 68801 through 68820. Ten use the keyboard, five use separate axis requests and five use a round stick. It checks all three trajectories for each seed and compares the active trajectory with a second engine replay. The [transcript](held-out.txt) records both the terminal and whole-trace hashes. Run it from the root with `python3 docs/milestones/night-5/summit/sprint/held_out.py` after building the CLI and its Summit example.

**The single independent examination passed 18 of 20 cases.** All 10,853 replay states matched. In case 68817 the steered runner fell at tick 483 after releasing forward at tick 343. In case 68818 the steered runner stayed up and the straight control fell at tick 482 after release at tick 354. Both failures came during the stop. This version remains frozen with those failures.

Across the 18 passing cases, forward travel between ticks 144 and 312 was 4.390–4.464 m. Average speed ranged from 1.584 to 1.599 m/s. Each case had eight changes of support and five to eight airborne intervals lasting at least two ticks. The peak horizontal chest or pelvis speed in the rest check was 0.073 m/s. Maximum drift was 16.4 mm.

Earlier work used separate hold-only and short-release calibrations. In the first gaits the shoes dragged through double support. Later, the trailing toe could catch the planted heel on a turn, and the runner could fall forward if a braking step landed too early. These were observed failures.

The late hold-only checks ran to tick 375. All 40 active and 40 straight runs stayed on their feet, although one active run dipped below the upright threshold. Of the 40 shorter release cases, one active run and two straight controls fell. Both straight failures shared an initial position and a release tick. Other experimental controllers fell after more than 400 ticks of continuous input. The sprint exam covers a 4 m interval and a stop. It does not establish reliable indefinite running, every stick position or every timing of a release.
