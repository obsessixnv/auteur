# 0054. Which way to turn through exactly 180 degrees

**provisional, chosen unattended**

A quaternion and its negative name the same rotation. The [ball
drive](../../crates/kernel/src/ball_motor.rs) normally picks the shorter
arc. When the scalar part is zero both directions take the same angle.
Choose the sign that makes the first nonzero world axis positive, in
X, Y, Z order. Ignore signed zero. This also covers a target received
after a restore.

[Compare both encodings](../../crates/cli/tests/ball_motor.rs) for each
axis and a diagonal over 41 steps. The first pair used to give opposite
angular velocities on the very first step.

Undo by reverting the tie break in `BallMotor::couple`. No world or
save format changes.
