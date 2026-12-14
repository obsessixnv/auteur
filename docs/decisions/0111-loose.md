# 0111. Predict contact for fast, free bodies

**provisional, chosen unattended**

A rolling load reached the back room and the hinge stayed together.
Both checks missed a 25.2 mm overlap with a door only 50 mm thick.
[Three of twenty starts](../milestones/night-5/round-5/yard/overlap-before.txt)
failed a new 20 mm limit. Locking the door gave the same three
failures. In [one of them](../milestones/night-5/round-5/yard/rotating.txt)
the sphere travelled 45.6 mm from just beyond the 20 mm contact
search. The turn prediction from [0104](0104-turning.md) left it
unchanged.

Add `world.impacts loose` in the
[existing prediction module](../../crates/kernel/src/impact.rs). If a
body has no joint and its linear travel in the next tick reaches
Avian's contact tolerance, enable speculative contacts on that body.
Keep the existing fall protection for jointed bodies and the existing
release rule for descending bodies. Every joint endpoint counts,
including a leaf hinged to a fixed jamb. This applies to every load
meeting the test, in any direction.

A longer search costs work. Predicting a contact along the current
velocity can also be wrong for a near miss, a turn or a rapidly
accelerating body. Keep this policy opt-in. The [small independent
test](../../crates/store/tests/loose.rs) covers 20 incoming starts,
their outgoing controls, setting the policy during play and replay
from snapshot. The [full test](../milestones/night-5/round-5/yard/fittings.py)
adds the ramp, door, stairs, cargo and walking porters. The
[maximum overlap](../milestones/night-5/round-5/yard/fittings.txt)
with the hinged leaf fell to 4.17 mm. Keep the 20 mm test.

Undo by omitting `world.impacts loose` in the yard. The existing
`linear` and `rotating` settings retain their earlier behaviour.
