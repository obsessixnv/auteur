# 0044. Players operate the games through the figure

**provisional, chosen unattended**

Give each player a free-standing, 13-part operator in their colour.
Use the figure generator, dimensions, masses, limits and drives from
[the walking trial](0043-gait.md), with the wider stance from A1. At a station the
player has to reach or lean. The leg drives balance at neutral. Each
game reads the actual bodies before releasing a scoop, trimming the
wing or powering a jet. Removing drive torque must defeat a winning
recording. Reuse the same figures at every team size. Unoccupied
stations show a resting operator.

The pool is a front view of floating bubbles. Apply buoyancy only to
the bubbles, so the operators stand under normal gravity.

Undo by restoring the three sets and rules from `8082222` and removing
[the crew helper](../../fixtures/shared/crew.ts).

## Round 2 critic correction

The short matches hid drift at 24 substeps. A one-minute menu wait
dropped three Tub operators off their stands in the complete scene.
Use 36 substeps for all three games. In the pinned Avian 0.8 solver,
`RevoluteJoint::compute_angular_motor_lagrange` ignores an angular
correction no larger than `f32::EPSILON`. For the 2.3 kg wing (inertia
about 25.8 kg m²), at 36 substeps that is about 14.3 N·m per drive
command. The old spring could leave a tilt of 0.13 rad even with all
pilots leaning correctly. Increase the wing's restoring stiffness and
damping to 220 and 110 while keeping its cap at 75 N·m, all pilot
limits, wind and loss thresholds unchanged. The effect of dropping
one player remains a required loss.

Holding the bubbles up with a full tick of buoyancy at the beginning
of the menu tick made them drift up by 1.32 mm per tick. While waiting,
cancel their vertical velocity and give them just enough lift to cancel
the mean downward displacement in the next 36 substeps. Full jets
and buoyancy resume at the start of play. A [regression test](../../crates/cli/tests/lobby.rs)
checks the wait, a win after the wait and both patterns of rapid reversals.

Undo by restoring the generated sets, `games/party.py` and Tub's
buoyancy rule from `82514b4`. Keep the long-wait and reversal checks.
