# 0091. Repeat the flat walk on equivalent floors

**provisional, chosen unattended**

A 1 mm change to the centre of a level floor can [drop the
walker](../milestones/night-4-flat-floors.md) before the fourth
metre. That limits the [original ten-metre result](0043-gait.md)
to its exact starting conditions. Keep the 70 kg, thirteen-part
hinge rig, starting stance, dimensions, gains and torque limits of
all 12 motors. The ground stays a box under gravity with 48 solver
substeps. Keep the original course, replay and checks. No change
to the kernel, numeric precision or contact tolerances.

## Tests set before a new full trial

- Check the original, the 16.01 m floor, the shift of the floor
  centre by +1 mm along Z and both 1 mm lateral displacements
  of all 13 moving bodies. Shift the text in decimal before the
  engine reads it, as in the review. Use one controller with one
  set of values for every run. Do not select gains by looking
  at the floor, the starting offsets or the case name.
- Require the entire [A2 test](../../crates/cli/tests/stride.rs)
  on every case. The test starts at rest, measures through tick 780,
  requires ten metres by tick 600 and two seconds with both feet
  down, at most 50 cm off target and under 0.15 m/s. Keep every
  torque, joint, path, support, stride and skid limit. Inspect the
  edits in every tick. Only joint goals and camera edits may occur.
- **Sceptic.** Five lucky starts are still possible. Check starts
  between the sampled offsets, more floor centre locations, the
  lowest point on the sole and an extra ten seconds after stopping.
  Report misses separately. Keep the original five as a group
  and record all full attempts, up to five in this round.
- Repeat the results independently from text and show a critic's
  fallen start alongside a new walk. Check the pictures twice.

## Approach

Compare the existing [fresh contact mode](0085-contact-refresh.md)
and the default on short approaches. Keep the original gait
available. If the contact mode alone is insufficient, use the
same short-course calibration limits as in [0043](0043-gait.md).
Measure progress and the stop on courses up to 8 m. Reserve a
complete 10 m run for the tests. Keep all changes to movement
inside the flat-course example and its author rules.

Undo by running the original `walk.world` with `scenes/body/stride`.
Preserve the counterexamples and their tests.

## Additional starts, fixed before trying a new ten-metre walk

Use the cross product of 17 lateral starts, 17 floor centre shifts
and two lengths, in all 578 combinations. Each offset runs from
−1 to +1 mm at 0.125 mm intervals. Use lengths of 16 m and 16.01 m.
The original five are part of this set. Always run those five and a
sample of fractional and combined cases in the integration test.
Run the complete grid separately and compare a second process per
world with the hashes from the integration test. Include tick zero.

Check at tick 780 before extending the stop. On each of the next
600 ticks keep both feet on the floor, chest upright, speed under
0.15 m/s and both chest and pelvis within 50 cm of the mark. Charge
continued slip to the same 1.50 m limit per foot. Keep metering all
12 torques, edits and joint limits. Measure the greatest depression
of a sole below ground separately from the contact and stride checks.
The original passing walk reaches 12.665 mm. Try to reduce it.
