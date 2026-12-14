# Sprint calibration, round 3

The [runner](../../../../../scenes/body/summit/sprint/rules/run.ts)
still commits one footprint every 19 ticks. A full release now lets
the loaded leg finish its step. Braking starts at the next commitment,
a delay of 0 to 18 ticks (0 to 0.30 s). The runner can still steer or
respond to fresh forward input on every tick. If the player releases
and resumes inside one step, that step may keep its original length.

At full effort the step centres are 0.48974 m apart. The maximum turn
per step falls from 0.085 to 0.052 radians. Between 66% and 84% of the
swing the foot starts covering the last part of the distance a little
earlier, by up to 4% of the remaining reach. The sideways waist
response rises from 0.099871 to 0.55. The [world](../../../../../scenes/body/summit/sprint/game.world)
keeps the original rig, torque caps, contacts, gravity and controls.
The rule changes joint goals, controller memory and the view.
To undo, restore the sprint world and run rule together from round 2.

## Where the old controller failed

In [64110](../../summit/run-r2.txt) the runner was already leaning
backwards before releasing forward. The pelvic pitch measurement
reached -0.265 at tick 309. In [68817 and the straight comparison
for 68818](../../summit/sprint/held-out.txt) the centre of mass
kept moving past the shoes. The old runs fell at 483 and 482.
[Two stick cases](../../summit/run-extra-r2.txt) exceeded the quiet
speed limit. Reducing the lift at the last handoff made the fall rate
worse on difficult inputs.

**Would a stronger waist response fix sliding by itself?** A gain
of 0.9 got the previous straight run through the turn interval but
left its peak stop speed at 0.171 m/s. A gain of 0.6 with a yaw rate
gain of 0.014 also reduced sliding on some turns. Its peak stop
speed reached 0.236 m/s on 68817 and 0.211 m/s on the mapped stick
in 69418. Keep the original yaw rate gain and the smaller waist
response.

## Short calibration results

All 24 steered prefixes reached at least 4.328 m forward at 1.551 m/s
or faster with seven to nine flights. All 37 prefixes, including the
13 straight comparisons, had eight changes of planted support. The
worst skid was 45.59 mm in 71904. The largest drift was 11.794 mm in
69418. The shipped recording had the fastest motion during the rest
sample at 0.07203 m/s.

## What the prefixes measure

The [37 calibration traces](prefixes.txt) end 170 ticks after release,
20 ticks short of the exam. They cover the running interval and
51 samples of the final stop from release plus 120. The combined
examination still has to verify a full second of double support,
the rest of the trajectory, matched controls and a second replay.

The first five rows revisit the earlier failures. Training starts
71901–71913 use [the course builder](../../summit/courses.py) and
a circular stick on seeds equal to 2 modulo 4. Straight comparisons
retain the forward input. The recording uses the shipped play log.
The six starts beginning with 694 each include a [mapped stick
sample](../../summit/circle.tsv) and a straight comparison.

Each moving run needs four changes of support with three quiet
intervals in a row at or below 0.05 m/s. Every stance overlapping
ticks 144–312 counts toward the [5 cm skid limit](../../summit/plant.py).
For the rest sample both feet must stay down, speed below 0.15 m/s
and displacement below 5 cm in all three dimensions, measured on the
pelvis and chest separately.

Run the [calibration](prefixes.py) from the repository root with the
current Summit probe. Each batch uses two simulation threads and has a
90 second process budget.

```sh
python3 -B docs/milestones/night-5/round-3/sprint/prefixes.py
```
