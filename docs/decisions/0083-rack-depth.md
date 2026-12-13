# 0083. Reach for a load farther along the rack

**provisional, chosen unattended**

The [round 6 review](../milestones/night-4-load-offset.md) moved the
freestanding box towards the far edge. The carriers lifted it, but it
sat too far along their arms. The first 20 mm example left a 39 mm
forward offset at the start of the walk. The pair lost balance.

During pickup each carrier now measures its end of the load relative
to the rack. For the part past the centre, allow 1 mm for settling
and bound the correction by the spare rack depth. The [arm rule](../../scenes/body/haul/carry.ts)
rotates the upper arm to reach through that extra distance. Add a
quarter to compensate for the hips receding as the load moves
forward. Lower the hips by the resulting rise in the elbow to keep
clear of the crate until pickup. Let the extension fall away during
the lift. No feedback from the rack during delivery or retreat.

The first version without the crouch lost the box at the far edge.
The crouch alone still left one loss at +19 mm on a 7.44 m approach
and 1.55 m of skid on another. Measured shorter lanes with the same
two loads. Increasing how closely a planted foot follows its actual
position helped with slip. Too much of it caused sideways drift.
The [loaded gait](../../scenes/body/carry.py) uses a 20 cm track,
a 79 mm swing, 760 mm leg height, 0.78 stance tracking and transfers
weight over 12.6% of a step on each side of a landing. Identical
settings for both loads. The unloaded trail is unchanged.

## Before the full retest

The [test](../../crates/cli/tests/haul.rs) checks the original file
including its exact box and support positions, then changes only the
box Z in a copy before creating the kernel. Convert the millimetres
to metres in one rounding as a world reader would. No pose edits.
Retain every [0076](0076-carry.md) check, including the original six
runs and disabling each carrier's arms. Require both loads at +11,
+20, −20 and +22 mm. The last puts the far edge flush with the posts.
An extended run adds every other integer millimetre from −22 to +22.
Log all failed starts and fail if any attempt fails. No tolerance
changes. These are depth trials with the box horizontal on the posts.

```sh
AUTEUR_SWEEP_RACK=1 cargo test --workspace --locked --test haul -- --test-threads=1 --nocapture
```

Undo by restoring the loaded gait settings and the nominal reach in
the pickup rule. Keep the offset tests to expose any regression.

## Revision after the first sweep

The first long attempt tipped the solo box when started at −22 mm.
Reducing stance tracking alone corrected that example, but still let
the solo carrier fall sideways on other starts. At the original 12.6%
transfer the two carriers lost balance from −6, +6 and +17 mm on
the 7.68 m lane. Keep these three positions and −22 mm in the
default regression in addition to the four initial shifts.

Shorten the transfer on each side of a landing to 11.2% of a step,
giving the swing leg longer to get into position. Increase the roll
correction at the loaded hip to 0.30. The solo walker uses 0.70
stance tracking, the pair 0.78. That leaves more correction towards
the intended footprint under the lighter load. Using 0.70 for both
still lost the heavier box. Require all the original checks again.
These adjustments affect only the generated loaded worlds. No change
to strength, table or rack geometry, walking distance, rules of the
judges or budgets. Undo by restoring the loaded settings above.
