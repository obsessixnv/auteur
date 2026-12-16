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

The yard, fixtures, hoist and instruments are generated meshes. A generated still supplies the distant fjord. Local synthesis supplies machinery, weather and impact sounds. The builder reuses the repository's metal surfaces, water maps, lettering helpers and audio primitives. Only a lettering change requires regenerating `screens.png` with `python3 games/breakwater/panel.py`, librsvg and Liberation fonts.

## Reproduce the checks

```sh
python3 -B games/breakwater/test_game.py
python3 -B games/breakwater/stress.py projects/breakwater
python3 -B games/breakwater/measure.py projects/breakwater 1280x720 1920x1080 2560x1440
./auteur release projects/breakwater dist/yard-build --size 1920x1080 --guide games/breakwater/PLAY.md --jobs 3
./auteur reel projects/breakwater games/breakwater/film.json dist/yard-film --size 1280x720 --controls
```

The packaged Linux build matched 6,357 states in seven recordings, including each initial state. The same drive scored 4,246 from both cameras and after a held restart. A second approach scored 4,033. The remaining cases cover idle, a relay trip and running out of time.

The separate sweep ran 30 input sequences of 1,080 ticks each. Nine brake timings paired with three depth inputs give 27 trials. Three more alternate direction every 80, 100 or 135 ticks. At the 18-second cutoff, eleven had cleared the yard, ten had tripped the relay and nine were still active. The sweep checks motion in all three situations.

| Measurement | Largest observation | Test limit |
| --- | ---: | ---: |
| Ball speed | 11.63 m/s | 18 m/s |
| Ball centre above deck | 8.85 m | 10.4 m |
| Excess distance from carriage to ball centre | 30.01 mm | 120 mm |
| Carriage height error | 3.79 mm | 20 mm |
| Largest individual joint error | 38.04 mm | 120 mm |
| Fastest spin of any dynamic body | 37.05 rad/s | 90 rad/s |

The [axial solver](../../docs/decisions/0142-axial-links.md) keeps the 18-substep setting. With the previous solver, two of the 37 recordings exceeded the new spin budget. The first cable link reached 124.67 rad/s during the relay loss. The [motion limits](../../docs/decisions/0143-motion-limits.md) check individual joints even when the cable is folded. The ball speed limit applies only to the load. A loose module can fall off the quay and continue accelerating.

## Timing

The film and timing table below are from the original yard with standard joint inertia. Newly generated projects use axial links and replay a different trajectory.

| RTX 3060, Vulkan | Mean draw | 95th percentile |
| --- | ---: | ---: |
| 1280 × 720 | 12.61 ms | 16.87 ms |
| 1920 × 1080 | 14.66 ms | 18.56 ms |
| 2560 × 1440 | 17.14 ms | 20.61 ms |

The profiler sampled 240 offscreen PBR draws during the 750-tick clean recording. All three profiles reproduced state hash `7ab217396bd511dc`. Median simulation throughput measured separately ranged from 150 to 154 ticks/s. The renderer exceeded the 16.67 ms target at the 95th percentile even at 720p. Screen presentation, audio and the combined live frame rate need separate measurement. The clip plays at the simulation rate.
