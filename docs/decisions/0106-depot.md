# 0106. Issue a prop kit from a shared material atlas

**provisional, chosen unattended**

With the 3D service still unavailable, let an agent request a texture
atlas and make the 30 objects in code. The engine only opens local files.
Keep the provider's original returned image. Record the full prompt
and state explicitly when a service supplies no seed or cost. A
recipe can reuse these exact bytes without calling the service.
Use a sibling recipe for each model, with the local compiler as
provider. The brief is an agent proposal, with no director score.

Use standalone textured glTFs. Intersect the actual parts and split
the faces on the common line to weld them. Reject isolated parts.
This allows inset details and overlapping solid components. It does
not subtract the interior overlap to form a printable volume.
A body may use a fitted bounding box. Keep the long skis, handles and
other concavities visible during inspection.

Before judging require all 30 distinct models to pass the normal
asset gate including their textures. Check component intersections
on import to the local compiler. Rebuild identical bytes from source.
Give every item a close shot, with at least 20 seeded variations of
the camera placement. Score the pictures against the [shared brief](../../scenes/look/depot/brief/look.md)
using 0094. Require a measured film score of 70 or higher, a
measured mean of 60 or higher per item and a written assessment
covering every item. Require evidence that removing the object or
disturbing its surface causes a measurable change, since a handsome
empty counter could fool a palette measurement. Keep failures visible.

Undo by omitting the depot compiler and its generated kit. Existing
worlds and engine defaults are unchanged.

## Change the style of the full kit

**provisional, chosen unattended**

Select the exact line in one file. Match a single recorded job and
the style phrase in its actual prompt. Check the original image
digest, name, job and fields before compiling. Never authenticate
to the service. Refuse missing, truncated, ambiguous or unknown
selections. Write a new collection in a private directory beside
the destination and give it the requested name only after the
whole set succeeds. Keep the two archived atlas jobs immutable.
A different sentence needs another saved local source.

The first alternative applied cloth to a clock face and a cheese
wheel. Give the 15 [hard goods](../../scenes/look/depot/recipes/ware/finish.recipe)
their own procedurally generated colour, normal and finish maps.
Use the seed and six mean pigment colours. Keep the geometry and
the UVs fixed. This is a material rebuild for this collection.
The layout of the station and the rest of the repository stay
out of the recipe.

Keep the B4 appearance and visibility tests in both styles.
Rebuild at different worker counts and switch back. Require all
108 image bindings to reach changed maps. Check each prop and
each panel at 20 new camera positions. Without the shelf, require
at least 2% foreground and a mean absolute difference of at least
12 per colour channel on the common foreground. At least a quarter
of that area must differ by more than 12 per channel on average.
Reusing a finish or removing the displayed body must fail each
comparison. Require identical simulation hashes across the switch
and identical judge pictures between rebuilds of the same style.

Undo by selecting [Sonnenpass](../../scenes/look/depot/style.txt).
To remove the new compiler and hard goods as well, restore the depot
at `11f8401`. No new dependencies.

## Retest resting motion before merging

**provisional, chosen unattended**

Try to account for the contact patch resisting a long rocking motion.
A slow body balancing on one edge should still tip when the vertical
line through its centre of mass misses that edge. Keep the line of
support independent of which model is drawn. Reject a solver that
alters the original recorded chaos or depot traces, slows a body in
free flight, or just hides the velocity of an unstable sleeping body.
[Five experiments](../milestones/night-5/merge/first/README.md)
failed, including one that moved the last bad tick to 121. Discard
the experimental contact module to undo. No dependency or change to
the shipping solver in this round.

## Resist prolonged rocking on fixed support

**provisional, chosen unattended**

A lightly loaded prop can teeter on an edge for long enough to
sleep mid-fall. Check the actual impulse-bearing points and the
line of gravity. Postpone sleep while the centre of mass misses a
two-point edge. On a single corner, allow the prop to tip before
applying weak resistance. A widening patch can absorb more of the
remaining motion. Ignore rotation about the normal. Reject any
angular change that would add rotational energy.

Keep [this model](../../crates/kernel/src/rolling.rs) limited to
a single passive body on one level, stationary support. An
explicit mass, a load, a player drive, another dynamic body in
contact or a joint disqualifies it. These cases have their own
force and motion checks. The rates are calibrated multiples of
the natural rocking frequency. Both coefficients are fitted
parameters. We have no measurements for particular materials.

Keep elapsed support time in the simulation. Edits invalidate
the affected pair, a gravity or solver change clears the history
and a cold start begins empty. Replaying a snapshot reconstructs
the warm state. Compare the newly measured motion with archived
controls, including a free fall and a spinning ball. Preserve the
[failed trials and the measured changes](../milestones/night-5-report.md#second-correction-round--settling-on-an-edge-or-corner).
A pivot can move the resting pose even for a prop which used to pass.
There is no general deadline by which a body must go to sleep.

Undo by removing the rolling module, its registration and the
edit hook in `sim.rs`. Keep the landing tests. No new dependency.
