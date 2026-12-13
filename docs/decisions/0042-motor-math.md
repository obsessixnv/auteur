# 0042. A portable hinge angle

**provisional, chosen unattended**

The original A1 limits passed on Linux, Windows and macOS. Their final
hashes disagreed. Changing the system `atan2f` to an implementation using
the already linked Rust libm changed tick 30 on this Linux machine with
the old binary. Five runs of the unmodified binary agreed.

Avian 0.8 computes its hinge motor position error with the platform
`f32::atan2`, even with enhanced determinism enabled. Use Bevy's
`math::ops::atan2` path in [the motor adapter](../../crates/kernel/src/motor.rs).
Avian's enhanced determinism feature selects libm for that path. Read
the integrated hinge frames before each constraint solve. Evaluate the
spring and damper, clamp the requested torque, and supply it to the
velocity term of the same force-based motor. Its gain is the substep
duration, so a velocity error numerically equal to the torque requests
the desired impulse. Keep the 1% reserve and the solver's own cap from
[0037](0037-motor.md). The native spring coefficient is zero.

This is a numerical change to worlds with powered hinges. An old film
can differ from one made with this revision. Preserve the two complete
1,801-state traces in CI and compare them across systems. Never round
a state field or ignore a tick. The scale comparisons are still required.

Undo by restoring the previous motor adapter and the matching joint
setup from `474196b`. Keep the cross-system trace check to see any drift.
