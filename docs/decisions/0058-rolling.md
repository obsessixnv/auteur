# 0058. Measure the travel of a rolling contact on the moving part

**provisional, chosen unattended**

The first [impact fix](0057-impact.md) kept the head and chest together.
When a forearm reached the ground a tick later the rule could still lose
a joint **before it had issued a single command**. Of 41 quarter-second
pulses, 13 exceeded the elbow limit and 17 exceeded the angle or anchor
limit. [Keep prediction on a descending part](../../crates/kernel/src/impact.rs)
until it either reverses or moves less than 5 mm per tick. The two
parts still need to descend together to start prediction.
[All 41 now pass](../../crates/cli/tests/impact.rs).

## Why position mattered

A 490 N blow let the figure get up near the centre of a flat board.
Starting 85 cm further along the same surface lost the recovery. Moving
the board with the character brought it back. The two tests used the
same motor commands until the transfer of weight to the feet.

In Avian 0.8 the narrow phase can reuse contacts from a previous step.
It compares the relative translation of the two centres in the first
collider's local frame. When a forearm is first, a change in its
orientation swings the remote centre of a static floor around it.
The further away that centre is, the more often the same rolling contact
gets replaced. Forcing a fresh calculation for all contacts lost the
recovery even at the centre of the board.

For a **capsule with an assigned mass on a static body**, use the old
contact anchors to express both displacements in today's frame. Add the
distance travelled by the centre and the chord travelled at the capsule's
sweep radius. At 1 cm, ask for a fresh manifold. Keep the true rotations
for updating penetration. This doesn't move any body, edit any contact
point or change the allowed joint error. The solver still calculates every
impulse. Other shapes retain their existing handling. This is specific
to the centred shapes and single collider per body supported here.

Undo by unregistering `impact::rolling` and restoring `impact::predict`
from `0a18c04`. Keep the late-contact and offset regressions.
