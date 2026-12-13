# 0057. Predict contact when both halves of a joint fall

**provisional, chosen unattended**

A sweep at the end of the step can stop one part of a moving assembly
after the constraint solve. The next step then has to close a large gap.
In [three unassisted falls](../../crates/cli/tests/impact.rs) the worst
anchor separations were 12.33, 10.86 and 2.39 cm. The first two threw
the torso back up above five metres. That would make a get-up test
meaningless.

[Enable Avian's speculative contacts](../../crates/kernel/src/impact.rs)
on a pair of joined parts with assigned masses when **both** are moving
along gravity by at least five centimetres per tick. This lets the
constraint solver share the impulse. Ordinary swings can move one foot
that quickly. Predicting those contacts too changed the ten-metre walk.
Remove the component on slowing down. Even a zero margin still expands
a rotating collider's bounding box in Avian 0.8.

The same three passive impacts now give separations of 0.721, 0.111
and 0.701 mm. Rebuilding in flight from a snapshot gives identical
contacts and hashes. The standing trials, fast walk and eight trail
starts retain their earlier hashes. Side impacts and unjointed bodies
are outside this change.

Undo by removing `impact::predict` and its registration and restoring
the plain mass removal in `kernel/src/sim.rs`. Keep the impact test.
