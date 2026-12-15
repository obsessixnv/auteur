# When the runner skids

The frozen transfer controller passes all 161 historical starts under the original Summit Sprint checks. Keeping the same 50 mm per-stance limit across the entire episode cuts that to **94/161**. All 161 state digests agree with the archived run. This analysis uses only historical development starts. The 48 additional recordings played no part in development or selection.

## Where the slip occurs

Across 4,087 stances, 94 exceed 50 mm. The counts below are individual contacts, so one recording can contribute more than once. The middle phase contains every interval after the first three and before the last three. All distances use the original lowest-material-point judge in plant.stances.

| Period | Stances | Exceed 50 mm | Recordings affected |
| --- | ---: | ---: | ---: |
| Before the original interval | 966 | 0 | 0 |
| Overlap ticks 144 through 312 | 1,597 | 0 | 0 |
| Later, beginning before final release | 731 | 8 | 7 |
| After release, ending before the final tick | 471 | 66 | 59 |
| Continuing through the final tick | 322 | 20 | 20 |

The braking steps dominate. In 41 of the 66 cases the largest interval is among the last three. Those last three intervals contribute a median 35.8 mm. Peaks occur between 32 and 78 ticks after release. Boot motion at the peak is predominantly along the line between the feet. Its median absolute component is 15.4 mm along that line versus 2.2 mm across it.

The last contacts show a different pattern. In 18 of 20 cases both boots have ground contact at the start of the highest-slip interval. The median peak occurs 20 ticks after touchdown. The boot moves mostly across the line between the feet, a median 12.4 mm tangentially versus 7.1 mm along that line. After the scored rest begins at release +120, these same contacts add a median 2.4 mm and a maximum 3.035 mm. A quiet torso at the end can hide substantial prior slip.

On interruption 91797 the right boot contacts the board at 482. At 500 its partner joins it. From 501 to 506 the boot centre shifts approximately 78 mm left and 55 mm forward. The whole-body mass centre shifts about 10 mm. Instrumented motor targets show the pelvis at about −0.18 radians of yaw relative to its planned heading. At 502 the right target projects an additional 22 mm left and 18 mm forward. I checked the diagnostic campaign's chest, pelvis and boot coordinates against the uninstrumented observer at each tick for all six traced recordings.

## Interventions

The [base](base.tsv) is the same transfer controller. Each experimental patch applies separately. None changes inputs, posture checks, friction, contact detection, geometry, simulation timing or motor limits. They all adjust the requested ground target before solving the leg angles.

* [Yaw correction](yaw.patch) transforms each boot's offset about the measured midpoint by the inverse pelvis heading error as double support begins. Opposite offsets preserve the midpoint. The correction fades as the stance settles. [All 161 observations](yaw.tsv) retain the original pass. Terminal violations fall from 20 to seven. Whole-episode passes rise from 94 to 96. Interruptions 81230, 91795 and 94638 recover. Interruption 82031 loses its full pass. Its release at 177 allows double support before restart at 263, so the change affects the later landing at 405. Its full peak rises from 49.485 to 64.074 mm. Even the maximum scored stop speed can worsen on an individual run, with 94637 rising from 29.49 to 49.22 mm/s. [Paired counts and secondary effects](yaw-comparison.txt) preserve this tradeoff.
* [Velocity-limited correction](twist.patch) uses the same opposing offsets. It limits activation to measured relative boot motion in the direction of twist, allowing one tick of deceleration at one gravity and dividing two ticks of remaining relative displacement across both boots. This is a conservative feedback heuristic. One gravity is an assumed deceleration. The experiment does not measure friction. The [161-case replay](twist.tsv) keeps all original grip peaks identical and recovers one full episode, 81230, for 95/161 with no prior full passes lost. Worst slip improves on 15 runs and increases on one. Terminal misses fall from 20 to 17. Five recover and two new ones occur in interruptions 94635 and 94639, each with a pre-existing 50.827 mm failure on a different stance. The [secondary comparison](twist-comparison.txt) shows median 3D stop speed increasing from 32.60 to 33.82 mm/s.
* [Moving braking control](lateral.patch) retracts the outward request when the loaded foot is slipping outwards, using the current sole-centre speed and a braking distance at one gravity. It is rejected after a [24-case pilot](lateral.tsv). Original checks stayed 24/24 but full passes fell from five to three, with two gains and four losses. Interruption 72056 worsened from 47.139 to 107.434 mm. The [comparison](lateral-comparison.txt) covers just these 24 targeted development inputs.

Keep the frozen transfer controller for comparisons. Neither yaw experiment addresses the main source of failure. The highest-value next test is the timing of the final braking step. Measure when the incoming shoe actually accepts weight relative to the outgoing shoe beginning to travel. Test gradual unloading of the trailing leg using the observed transfer, with the original contact and travel judges unchanged.

## Reproduction

The [peak-motion data](peak-motion.tsv) use the observed boot centre at the highest material-slip interval of each failed base stance. Span and rotate are signed horizontal movement along and across the vector from the left boot to the right in millimetres. Yaw and rate are in milliradians and milliradians per second. The [instrumented targets](targets.tsv) show selected samples just before solving leg angles. The dx and dz columns are predicted offsets from the measured sole centre after transforming through the observed pelvis pose. The tx and tz columns are offsets before the pose transform. Distances are in metres, velocities in m/s, and roll, yaw and pitch are twice the corresponding quaternion vector components.

The complete [violation table](slips.tsv) lists each failing contact, endpoints, path components, highest interval and remaining travel after release +120. All times are physics ticks. The contact start and end are inclusive. The peak timestamp is the end of the highest interval. The [replay check](replay.tsv) independently compares terminal and whole-trace hashes for every changed full-suite verdict and selected witnesses. The native observer produced the complete 161-case tables. For the base and both yaw experiments the CLI reproduced 6,197 states per arm across ten inputs, including tick zero for each. The 82031 departure from the base trace first occurs at tick 255 with full yaw cancellation. Limited correction leaves the entire 82031 trace unchanged. I also rescored all 507 saved observer trials with the companion checker.

From the repository root, point ENG, PROBE and ENG_TSC at the executables listed in the [transfer report](../summit-transfer/README.md) for historical pilots and choose an absolute scratch TMPDIR. Set EVIDENCE to this folder's absolute path. Use the same commands for the yaw, twist and lateral variants. The optional --transfer argument accepts a different location for the companion experiment.

```bash
python3 -B "$EVIDENCE/check_landing.py" base --verify-only
python3 -B "$EVIDENCE/check_landing.py" base
python3 -B "$EVIDENCE/check_landing.py" yaw
python3 -B "$EVIDENCE/check_landing.py" twist
python3 -B "$EVIDENCE/check_landing.py" lateral
```

The check rebuilds the scene in temporary space from the original fixtures and archived patches. It verifies source hashes, input order, native trace digests and physical results. Full-run misses return one after the complete transcript matches. An exception indicates a mismatch or tooling error.
