# Can a skater pass as a runner?

A [fraudulent trace](../../round-2/legs.txt) has long strides,
alternating support and genuine gaps under both shoes. Even the
foot on the floor moves at running speed. That fooled the original
cadence test in 20/20 cases. A second attack made the torso move
up and down by more than five centimetres after coming to rest.

## Test the observer

The [recorder](../../../../../crates/cli/examples/summit.rs)
adds the two measured shoe rotations and the vertical velocity
of the chest to its detailed trace. The [contacts check](contacts.txt)
also reran all 20 forbidden edits, the floor splits and the cases
of a toe going backwards across a seam.

[Measure](../../summit/plant.py) the same material point at both
ends of each supported interval. The shoes are boxes. Use the point
on the bottom face that has the lowest mean height over those
two samples. A level edge uses its midpoint. Add the horizontal
distances over the whole stance, so sliding back to the start still
costs distance. The heel can rotate about a fixed toe without a
penalty. The estimate is for a level, static board. It samples
each tick, 60 times a second.

The original cadence test still runs on its own synthetic controls.
The [full test](../../summit/measure.py) requires that cadence plus
at least four changes of support with three consecutive intervals
per qualifying stance at or below 0.05 m/s. Any support overlapping
the speed test with more than 5 cm of accumulated skid fails the run.
For every stop, keep the old horizontal limits. Also require the
whole speed to stay below 0.15 m/s and the displacement from rest
below 5 cm, separately for chest and pelvis.

[Twenty variants per condition](attacks.txt) accepted 40 running
and 40 resting controls. They rejected 120 sliding runs and 160
false stops. Try [the attacks](../../summit/sliding.py) with one
foot moving, motion across or along the lane, a quick reversal that
ends at the start, and a shoe that turns without a planted toe.
The stop checks include diagonal movement where the horizontal
and vertical components both fit but their vector exceeds the limit.

## Can I reach the turn on a gamepad?

The [first diagonal requests](../relay/README.md#what-the-stick-commands-represent)
were named actions. Some need a stick outside a circle after allowing
for the two axis dead zones. Keep those inputs. The [additional
samples](../../summit/circle.tsv) give seed, raw X magnitude, signed
raw Y, mapped steering magnitude and mapped throttle. The [new
exam](../../summit/circle.py) uses the sign chosen by each course.

Both [platform decoders](../../../../../crates/cli/tests/support/helm_controls.rs)
reproduced [20 of 20 diagonals](stick.txt) in both directions on
each of three game key tables, followed by a release. This uses
synthetic device events, without a controller in anyone's hands.

```sh
cargo build --locked --workspace --bin eng --example summit
cargo test --locked --workspace --bin eng -- helm_controls:: --nocapture --include-ignored
d=docs/milestones/night-5/summit
python3 -B "$d/negative.py"
python3 -B "$d/sliding.py"
python3 -B "$d/edits.py"
python3 -B "$d/seams.py"
python3 -B "$d/check.py" sprint --pad
python3 -B "$d/check.py" ascent --pad
python3 -B "$d/traverse.py" --pad
```

[0097](../../../../decisions/0097-summit.md) is provisional, chosen
unattended. Use the earlier probe for historical comparisons. Keep
the new columns for judging current motion.
