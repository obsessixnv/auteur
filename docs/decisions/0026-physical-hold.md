# 0026. A hold can drive a physical joint

**provisional, chosen unattended**

A director can add `30.drive 26` to a hold intent with ID 30. At load
`store::drive` builds one zero-length distance joint, ID 26, with both
approved bodies and anchors. It follows the existing joint solver and
snapshot path. Only the director's file retains the source text. Regular
holds remain measurement only. Plant and touch always measure. A drive
never reads a tolerance. The generated joint has its own joint judge
in addition to the contact and mesh judges on the real resulting pose.

The first standing run confirmed the concern in [0009](0009-judges-and-intents.md).
Joint and collision corrections left enough slip to fail the position
judge. `world.substeps` sets 1 to 48 physics substeps per fixed tick,
defaulting to the pinned solver's 6. The limit caps work at eight times
the default. Edits and snapshots retain it. 24 was enough here. The
60 Hz rule and input schedule, gravity, hinge stops and all tolerances
stayed the same. Increased solver cost applies only to scenes that opt in.

The figure has two flat-soled legs with hip hinges. Only the floor is
fixed. The handle can swivel about the palm. No part of the figure is
fixed to the floor or carried by a static handle. This demonstrates
passive balance and a constrained grip, with no active balance recovery.
The existing sliding judge bounds instantaneous speed. It still allows
small accumulated drift, which we also measure against 5 cm in 10 s.

Undo the drive by removing `30.drive` in the director's file. Remove
`world.substeps` to restore the previous solver cost. Both changes
preserve the same tests and tolerances and can make the figure fail.
