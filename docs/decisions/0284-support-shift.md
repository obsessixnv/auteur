# 0284. Carry both planted feet on a translating surface

Provisional, chosen unattended.

A pose can remember foot anchors in world space after the platform has
moved. Lower the actor root with the platform and the feet stay in midair.
On a diagonal descent the same anchor also slides across the deck.
Resetting the gait on every picture erases the timing of steps.

`HumanoidStyle.supportDelta` supplies the common translation in metres
since the last pose. Transport the persistent contact and horizontal
landing goal together before planning the step. The game places the root
and supplies velocity relative to the deck. A fresh actor already starts
at the correct height. Fixed floors keep their existing computation.

[Measure both soles relative to the moving body](../../authoring/combat/test_support.py)
over a diagonal descent, a restart in transit, a stop and the return.
The original solver exceeded the 10 μm limit on the first movement.
The change is limited to shared translation. It introduces no dependency
on a particular kind of transport or world.
