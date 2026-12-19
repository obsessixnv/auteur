# 0281. Sweep weapons and people against the same moving barrier

Provisional, chosen unattended.

A press has an arm that crosses both a corridor and a sword stroke.
Testing its pose only at the beginning or end of each tick lets a thin
blade pass between the two pictures. Two independently animated models
for contact and decoration can disagree about where the beam is.

The [motion extension](../../authoring/combat/motion.ts) now supports a
moving oriented box. Give its half extents, start pose, end pose and
optional pivot offset. Subtract the rotated offset from the centre at
both ends to find the pivot's path. Translate that pivot linearly. Rotate
through the shortest arc. Add the rotated offset at the sample time.
Evaluate the closest point and the support of the oriented box there.
Every corner is within the length of the componentwise sum of absolute
offset and half extents. That radius bounds angular speed and chord
error in the continuous contact search. The relative velocity at contact
includes the rotation of the touched surface.

Slide an upright capsule by the inward component of the surface's remaining
travel. Advance both bodies to the same contact time before finding the
next collision. For a large turn, update the response normal in intervals
of at most .065 radians. This subdivision affects sliding. Weapon tests
use the continuous paths. Actor spacing uses the final barrier poses.
A moving box has one owner in the [combat step](../../authoring/combat/README.md).
The first push per body and fighter per tick goes to an optional project
callback after the weapon exchange. It can apply measured damage, poise
loss, stamina expenditure and recoil. The project owns repeated-hit policy,
guard rules, cues and damage amounts. Existing scenes need no new values.

Limits include lateral contacts, four response passes per interval, the
shortest arc assumption and no pressure response while a fighter is frozen.
Check crushing geometry and movement across floor discontinuities in the
game. No rigid body motor, climb or lift behaviour is implied.

[Tests](../../authoring/combat/test_mechanism.py) compare an eccentric
swing with an analytical hit and a near miss, check the separating normal
after a fast push and construct 1,200 moving box crossings. The native
test strikes stationary steel with a translating beam, shoves two fighters,
then verifies their recoil and wound on the next tick. Both roster and
obstacle arrays are reversed on replay. The full histories agree.
