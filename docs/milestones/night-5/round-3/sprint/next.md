# Sprint, second attempt

The first controller came to rest too sharply. Both feet had landed
when the runner rocked back in [69412](../exam/v1/sprint-pad.txt)
and [68809](../exam/v1/held.txt). Measured peak speeds reached
0.29194 and 0.24992 m/s. The chest or pelvis moved as much as
128.21 and 72.36 mm during the full stop check.

## Let the hips follow the remaining motion

The [run rule](../../../../../scenes/body/summit/sprint/rules/run.ts)
uses the same final stance signal that blends the reference toward
the midpoint of the two shoes. As that signal rises, the hip target
follows the measured centre of mass more closely. The tracking
factor approaches 1. The [world](../../../../../scenes/body/summit/sprint/game.world)
sets the position gain to 0.4 and the velocity gain to 1.6 at rest,
compared with 0.868323 and 0.6415 while running. This lets the
runner slow down before pulling hard toward the middle of the stance.
The controller still changes only joint goals, its own memory and
the view. The scheduled steps, turn, braking delay and gait stay
the same.

**Why keep the original last step?** Allowing the swinging foot to
reach up to 60 mm farther reduced the drift on 69412 to 32 mm in a
short check. Peak speed still reached 0.212 m/s. With the new
balance response the runner can stay farther forward over the feet
for longer. In 69412 the centre of mass was 118 mm ahead of the
midpoint of the shoes 130 ticks after release and 105 mm ahead
at 170 ticks. The remaining movement was back toward the stance.

## Short checks

These readings cover ticks 120 through 170 after release. Each row
reports the larger value from the chest and pelvis in three dimensions.
The full exam continues another 20 ticks.

| Input | Peak speed (m/s) | Drift (mm) |
| --- | ---: | ---: |
| 69412 mapped stick | 0.04631 | 22.743 |
| 69412 straight | 0.05026 | 25.668 |
| 68809 steered | 0.03583 | 23.474 |
| 68809 straight | 0.02789 | 11.683 |
| 69417 mapped stick | 0.05685 | 14.802 |
| Shipped recording | 0.03615 | 11.060 |

All 99 prefixes kept both shoes down during the stop sample.
The highest speed came from 69417. The straight comparison for
69412 had the largest drift. The worst skid on the run was
46.727 mm in the straight comparison for 71909.

The sample includes the shipped recording and both steered and
straight logs for each of 49 starts. Use [the course builder](../../summit/courses.py)
with the original 64110, circular 68267 and 68280, and 68809,
68811, 68817, 68818 and 71901–71922 with circular input where
the seed leaves remainder 2 after division by 4. Use [the mapped
stick](../../summit/circle.py) on all of 69401–69420. These are
calibration runs, including rechecks of the earlier misses.

The installed controller also passed all 37 checks in
[the original calibration](prefixes.py). Compared with the
[first attempt](prefixes.txt), every reported figure before the
stop speed and drift fields stayed the same.

To undo this adjustment, restore the sprint world and run rule
together from the first attempt at `bf3def6`.
