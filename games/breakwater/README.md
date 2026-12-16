# Breakwater

A short precision demolition game. Clear the upper floors of a damaged tower without knocking out power to the quay.

[![The hoist bends against the tower as the upper rows come down](../../docs/showcase/breakwater.jpg)](../../docs/showcase/breakwater.mp4)

[Watch both views and a failed approach](../../docs/showcase/breakwater.mp4) · [Controls](PLAY.md) · [Failure analysis](../../docs/decisions/0141-breakwater.md)

## Play

After the [quick start](../../BUILD.md#quick-start), run from the repository root with a fresh project name.

```sh
python3 -B games/breakwater/make.py projects/breakwater
./auteur play projects/breakwater --fresh
```

Press Enter and drive right with D. Brake with Space before the ball reaches the tower. Switch cameras with C to see where the ball sits relative to the wall. W and S move the bridge in depth. Press R to retry before filing the report.

## What moves

The yard has 116 bodies, including 62 dynamic bodies. A powered carriage supports three jointed steel sections and a 3,600 kg ball. The cable can snag an edge. Each 330 kg module can slide, spin and hit the relay. The rules count modules only after their centres drop below the clearance line. The load, blocks and relay move entirely through gravity, joints and collisions. The cable uses three rigid sections and the tower is dry stacked. The test leaves flexible wire, bonded concrete fracture and structural engineering accuracy outside its scope.

The motor estimates how high the ball could rise by converting its current speed into height, using `height + speed² / (2 × gravity)`. After the load first exceeds 7.8 m/s, the drive brakes whenever the estimate exceeds 7.5 m. Resetting the shift clears the speed history. The earlier speed and height cutoffs still apply. The cable can keep moving after the carriage stops. This is a gameplay assist and leaves the ball under the solver's control.

The yard, fixtures, hoist and instruments are generated meshes. The deck supports the blocks. The other 53 static bodies use [collision off](../../docs/decisions/0145-scenery-collision.md), including the decorative lights, rails and instruments. A generated still supplies the distant fjord. Local synthesis supplies machinery, weather and impact sounds. The builder reuses the repository's metal surfaces, water maps, lettering helpers and audio primitives. Only a lettering change requires regenerating `screens.png` with `python3 games/breakwater/panel.py`, librsvg and Liberation fonts.

## Reproduce the checks

```sh
python3 -B games/breakwater/test_game.py
python3 -B games/breakwater/stress.py projects/breakwater
python3 -B games/breakwater/measure.py projects/breakwater 1280x720 1920x1080 2560x1440
./auteur release projects/breakwater dist/yard-build --size 1920x1080 --guide games/breakwater/PLAY.md --jobs 3
./auteur reel projects/breakwater games/breakwater/film.json dist/yard-film --size 1280x720 --controls
```

The packaged Linux build matched 6,357 states in seven recordings, including each initial state. The same drive scored 4,246 from both cameras and after a held restart. A second approach scored 4,033. The remaining cases cover idle, a relay trip and running out of time.

The separate sweep ran 30 input sequences of 1,080 ticks each. Nine brake timings paired with three depth inputs give 27 trials. Three more alternate direction every 80, 100 or 135 ticks. At the 18-second cutoff, twelve had cleared the yard, nine had tripped the relay and nine were still active. The sweep checks motion in all three situations.

| Measurement | Largest observation | Test limit |
| --- | ---: | ---: |
| Ball speed | 9.99 m/s | 18 m/s |
| Ball centre above deck | 8.16 m | 10.4 m |
| Excess distance from carriage to ball centre | 30.01 mm | 120 mm |
| Carriage height error | 2.90 mm | 20 mm |
| Largest individual joint error | 25.27 mm | 120 mm |
| Fastest spin of any dynamic body | 40.85 rad/s | 90 rad/s |

The [axial solver](../../docs/decisions/0142-axial-links.md) keeps the 18-substep setting. Before the brake and scenery changes, two of the 37 recordings with standard inertia exceeded the new spin budget. The first cable link reached 124.67 rad/s during the relay loss. The [motion limits](../../docs/decisions/0143-motion-limits.md) check individual joints even when the cable is folded. The ball speed limit applies only to the load. A loose module can fall off the quay and continue accelerating.

## Replay an irregular drive

An irregular drive combines short taps, sustained diagonals, changes of direction and braking. The generator uses a local seed. Its input log drives the normal 60 Hz simulation. A batch covers up to 64 consecutive seeds and each take lasts 1,080 ticks. The program returns a nonzero status and prints the exact inputs for any failures. Use a fresh output directory to keep the tested takes and an editable baseline.

```sh
python3 -B games/breakwater/stress.py projects/breakwater --rough 13 --count 1 --out projects/rough-yard
./auteur trace projects/rough-yard --case rough13 --event physics:anchor_error --radius 2 --limit 1
./auteur demo projects/rough-yard --case rough13 --render balanced
```

With the original axial controller at `9f79c3b`, seed 13 first exceeded 120 mm at picture 575. The trace identifies joint 53, bodies 42 and 3, their source lines, poses and contacts. Check the report for the maximum across the whole run even if a newer controller has no crossing. The stress script checks ball speed, height, total stretch and carriage drift in addition to the project's joint and spin checks. These takes never file the end report. The game records a clearance or relay loss in `end` while the case outcome stays `unfinished`.

We adjusted the brake using seeds 0–191, then froze the controller and ran seeds 192–255 for the first time. All six motion checks passed on all 256 drives. You can repeat the four batches with the following command.

```sh
for first in 0 64 128 192; do
    python3 -B games/breakwater/stress.py projects/breakwater --rough "$first" || exit 1
done
```

| Seeds | Cleared / tripped / active | Speed | Height | Stretch | Carriage drift | Joint error | Spin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0–191 | 139 / 28 / 25 | 11.21 m/s | 9.63 m | 68.88 mm | 5.31 mm | 71.61 mm | 51.80 rad/s |
| 192–255 | 48 / 10 / 6 | 13.30 m/s | 10.04 m | 31.35 mm | 4.18 mm | 40.46 mm | 43.61 rad/s |

Each measurement is the largest observed in the batch. The last batch came within 36 cm of the height limit. These runs cover 18 seconds each. Longer swings and different starting layouts could still exceed the limits.

### Carry a drive through the deadline

```sh
python3 -B games/breakwater/stress.py projects/breakwater --rough 256 --full-shift
```

With `--full-shift`, each take lasts 1,920 ticks. The first second precedes the shift, the next 30 seconds cover the entire shift and the last second checks residual motion. A missing end state fails the test. The first 64 extended drives (seeds 256–319) produced 52 clearances, seven relay trips and five timeouts. All passed the six motion checks. Maximum stretch reached 89.16 mm, with a worst individual joint error of 55.76 mm. The controller stops accepting movement after the first result. Early wins therefore spend less time under active operator control.

## Timing

Run the same take in each view. The window reports its update intervals when it closes. The separate profiler measures offscreen drawing with readback.

```sh
./auteur demo projects/breakwater --case clean --size 1920x1080 --render balanced --audio off --pacing
python3 -B games/breakwater/measure.py projects/breakwater 1920x1080 --render balanced
```

Before the scenery edit, the clean recording with axial links produced single-level hash `32f146d07b162602` in all three profiles. Each sampled 240 frames at 1920 × 1080 on an RTX 3060 using Vulkan. Median simulation throughput ranged from 148 to 151 ticks/s. All times below are milliseconds.

| Profile in run order | Mean draw | 95th percentile |
| --- | ---: | ---: |
| Balanced | 13.79 | 16.27 |
| Full PBR | 15.03 | 16.79 |
| Balanced | 14.55 | 16.49 |

The [balanced preset](../../docs/decisions/0144-window-pacing.md) reduced the shadow resolution and sample counts. Across four matched frames at ticks 30, 125, 225 and 370 the largest mean absolute pixel difference was 0.28% of the channel range. A still cannot show shimmer during motion.

A separate run in headless Gamescope at 120 Hz with audio off measured window update intervals of 14.94 ms at the 95th percentile for balanced and 14.80 ms for full PBR. During startup the worst intervals were 638 and 606 ms respectively, both at tick zero. Both windows won at tick 741 and ended with campaign hash `1c3bbdebdf4e7ead`. The two profiles do not establish a sustained frame rate on a player’s display.

After the scenery and brake edits, the packaged balanced build repeated all 751 recorded states under the same window test. The 95th percentile was 14.49 ms. Sixteen of 1,397 intervals exceeded 16.67 ms, with a 640 ms startup interval and 20 skipped poses across the run.

The [opening and particle update](../../docs/decisions/0147-opening.md#release-comparison) reduced skipped poses from 146 to zero over eight matched window replays. Every run reproduced all 751 states. The 60 Hz trials still exceeded 16.67 ms at the 95th percentile. Use the second pacing line to distinguish the opening wait from the slowest stretch of play.

### Original release

The film and the table below are from the original yard with standard joint inertia. Newly generated projects replay a different trajectory.

| RTX 3060, Vulkan | Mean draw | 95th percentile |
| --- | ---: | ---: |
| 1280 × 720 | 12.61 ms | 16.87 ms |
| 1920 × 1080 | 14.66 ms | 18.56 ms |
| 2560 × 1440 | 17.14 ms | 20.61 ms |

The profiler sampled 240 offscreen PBR draws during the 750-tick clean recording. All three profiles reproduced state hash `7ab217396bd511dc`. Median simulation throughput measured separately ranged from 150 to 154 ticks/s. The renderer exceeded the 16.67 ms target at the 95th percentile even at 720p. Screen presentation, audio and the combined live frame rate need separate measurement. The clip plays at the simulation rate.
