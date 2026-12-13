# 0056. Clear the vertical face with the trailing shoe

**provisional, chosen unattended**

The [controller](../../scenes/body/trek/cross.ts) treated both feet the
same on a step. The second toe starts close to the vertical board.
A first revision of the climb kept the torso up, but the left shoe
touched the riser on the way up at tick 1709. The original contact
test caught that on the half-millimetre case.

Begin transferring weight to the high foot earlier and spread that
transfer across 0.93 of a stride. Lift the trailing foot to the upper
surface height by 38% of its swing, and start its forward motion 8%
into the swing. Follow 65% of the measured error under a loaded foot.
Aim for 22.2 cm between shoe centres while keeping the same 21.6 cm
hip spacing. No change to masses, motor strengths, destinations,
shoe geometry or ground. The walking rule commands only the motors
and the view. [Keep both starts](../../crates/cli/tests/trail.rs)
in the full trial, plus the 0.2 mm case from calibration.

On 64 independent evenly spaced shifts the wider placement improved
the number that got through the first four legs from 54 to 57.
[The remaining seven cases](../milestones/night-4-riser.md) are open.

Undo by restoring the trajectory calculation and gains in
`scenes/body/{trek/cross.ts,trail.py,trail.world}` from `6aeb34d`.
The new regressions should expose the falls again.
