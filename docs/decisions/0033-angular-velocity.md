# 0033. Angular velocity in rules

**provisional, chosen unattended**

A rule can add to a body's angular velocity with `body.spin(x, y, z)`,
in radians per second about world axes. Spins add together as pushes
do. A stop zeros both velocities before either sum. Reject non-finite
values. Use the existing velocity edit so that contact, joint and sliding
judges see every tick of an active movement. Setting the rotation directly
would invalidate measurements during the solver's settling interval.

Undo by removing the spin binding and its command in `script`. The kernel
already supported angular velocity edits and needs no change.
