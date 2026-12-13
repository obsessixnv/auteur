# 0048. Turning under a single torque limit

**provisional, chosen unattended**

A one-axis hip cannot turn a leg or place a foot to the side. Give a
spherical joint a drive in [one module](../../crates/kernel/src/ball_motor.rs).
The existing hinge and passive spherical joints keep their behaviour.

```text
50.ball_motor 140 4400 23 0 0 0 1 0 0 0
```

The numbers are maximum torque in N·m, position gain, velocity gain,
desired relative quaternion in XYZW order and desired relative angular
velocity in radians per second. Both targets are in the first body's
local frame. A rule requests a new goal through
`w.ballMotor(50, quaternion, optionalRate)`. It cannot alter the gains,
set either pose or supply a torque outside the mechanical limit.

Before contact solving at each substep, compute the shortest rotation to
the target, multiply it and the relative speed error by the two gains
and cap the length of their sum. Apply equal and opposite angular
impulses through the two inverse inertia tensors. Use the same 1%
reserve as [0037](0037-motor.md). This is one limit shared across all
axes. The diagnostic reports the largest commanded magnitude over all
substeps. [Independent tests](../../crates/cli/tests/ball_motor.rs)
use angular momentum, including diagonals, sudden reversals and sleep.
They also check both signs of a quaternion and snapshot replay.

Undo by selecting the hinge rigs and removing the optional
`ball_motor` field, edit and substep system.
