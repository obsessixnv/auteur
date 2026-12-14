# 0104. Anticipate rotating impacts when a character misses a seat

**provisional, chosen unattended**

A rigid body can turn far enough to hit the floor within one tick even
if its centre moves only a few centimetres. On [the first
test](../milestones/night-5/signal/first.txt) at `82eae5e`, seven of
the backward falls tore at the hips. In one, the pelvis went from
descending at about 2 m/s to rising at almost 7 m/s. One other start
tipped forwards on entry to the sit. These are separate problems.

[0057](0057-impact.md) protects two joined parts descending together
at 3 m/s or more. In the seven backward cases the pelvis started
22.5 to 36.1 mm above the floor on the last tick before impact.
The narrow phase checked 20 mm. Avian swept the rotating pelvis
later, after the solver had already joined it to the other parts.
It stopped about 5 mm above the floor, leaving a gap in the joint.
Recovering that gap prompted the jump upwards.

## An optional setting for the whole world

Set `world.impacts rotating` to [predict](../../crates/kernel/src/impact.rs)
the travel of the farthest point when two joined bodies with assigned
masses descend together. Keep the existing fast fall trigger. Also
check when both centres travel at least the narrow phase distance
along gravity per tick. Compare the predicted travel against the
same thickness fraction that can trigger the late sweep.
Protect an individual fast limb even if its partner is stationary.
In an additional group of 20, a glove reached a wall from 22.31 mm
away in one tick. The two-part descent condition alone missed that
horizontal movement, leaving a 5.22 mm gap at the elbow on tick 109
of the [blocked arm check](../milestones/night-5/signal/new-fourth.txt).

Include the turn and gravity when searching for potential contacts
against static surfaces on those parts. This does not change the
surface, separation, coefficient of friction, impulse calculation,
torque caps, substeps or a judge. The solver still applies the
contact load. A speculative contact flag alone cannot establish
support. See the [impulse test](../../crates/store/tests/rotating.rs).
The existing release rule lets an already protected part finish
falling after a mode edit.

We tried applying this to all worlds. [Two of 20 broad
jumps](../milestones/night-5/signal/global.txt) then ended in falls.
Keep `linear` as the default. Changing the mode is a physical change
and belongs in recorded scenes, edits and snapshots. Keep the mode
independent of `world.contacts`, which controls reuse of contact
points. Lock the two on the [platform](../../scenes/body/signal/game.director).

In the original forward stumble the right elbow opened under a
loaded palm. Anticipating a rotating pelvis does not fix a stumble
that starts with weight on the toes. Start the clip from the working
idle knee bend, limit the early forward shift and distribute the
final load to both boots. Retain the original case for diagnosis.
There is no general claim about arbitrary falls onto outstretched
arms or impacts between two moving objects.

Undo by omitting `world.impacts` and its fixed field in the new
world to restore the previous motion. Keep the counterexamples.
No new dependency.
