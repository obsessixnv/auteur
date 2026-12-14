# 0108. Keep the last seated instruction in the game

**provisional, chosen unattended**

A bounded clip has an end. The actor can still want to sit. Let
the author of [Signal](../../scenes/body/signal/rules/perform.ts)
remember that intent. Never make a glTF sample persist by default.
Other actions such as a wave should normally finish.

During the sit clip, check that both thighs touch the bench and
all eleven requested motor tracks are present. Save the command
components in millionths in declared world values. An integer
including zero survives a round trip through the world value type.
Leave the balance joint with its usual controller. Restore the saved
requests on later ticks. A later upper-body track takes precedence
on the joints it addresses. A new leg track replaces the whole
seated instruction. To rise, author a transition from the seated
goals. A sudden change back to the walking goals can launch the
actor off the seat.

No rule saves a transform. The solver still chooses the response
to gravity, contact, missing support and every torque limit. A new
world with these extra values has new hashes. Compare poses and
loads as well as replay hashes. The original film cut hid a fall in
[40 of 40 tests](../milestones/night-5/round-3/critique/unsupported.txt).

## Pass tests

- Rerun the same six controls on both sets of 20 starts. Keep
  the original glTF and the original tick of the final cue.
- Pass the critic's extra 180 ticks on all 40. Try 1,800 more
  ticks after the original clip as well. Check each contact each
  tick and four measured support loads in every rolling second.
- Change an endpoint and add a gesture in a separate set of
  20 directed performances. Check both the new goals and the
  effect on the simulated links.
- Check uninterrupted replay, seeking into the clip and seeking
  beyond the cut. Reject pose edits and changes to motor limits.

Undo by reverting the seated wrapper in Signal and removing
its declared values from the fixture builder and world. The
timeline and model loader are unchanged. No new dependency.


## Playing an existing standing gesture from the seat

In Signal, `wave` and `point` start with the hands hanging. Cutting to
that first key gives the body a shove from its own shoulders.
Reuse the excursion of the tracks around the remembered arm goals.
As the elbow flexes, rotate the shoulder a little in the other
direction. This is a rule for these two performances. A new clip
authored for the bench can still request absolute angles, including
zero. Compare [release and support](../milestones/night-5/round-4/critique/)
on all three tracks. At the fourth review four waves still unloaded
one boot briefly.

To undo this adjustment, forward the hinge sample directly in
`onBench`, as at `09c3192`. Leave the stored goals intact.

## Keep the boot loaded at the reversal

**provisional, chosen unattended**

A hand can follow the same clip while a fast forearm reversal lifts
the boot on that side. The [seated shoulder](../../scenes/body/signal/rules/perform.ts)
now eases the lift and counter-rotates with the bend and measured
relative angular speed of the elbow. Limit that speed signal to
12 rad/s either way. The clip, its duration, the underlying arm
masses and the torque limits stay fixed. Only the seated reuse of
the standing wave reads the new feedback. Standalone gestures and
the separately authored seated gesture keep their own track samples.

Run the [60 cases](../milestones/night-5/round-4/critique/standing.py)
and [compare each state](../milestones/night-5/merge/seated.py) to
the game, including a seek during each wave. Require positive impulses
for both thighs and both feet, plus all earlier posture, load, stroke
and limit checks. Undo by restoring the wave branch in `onBench` from
`f0471bc`. No dependency was added.

## Measure both hinges at a reversal

**provisional, chosen unattended**

The elbow slows while the shoulder is still rotating. Project
both hinge speeds onto the upper arm's local X axis and limit
each to ±12 rad/s. Let the shoulder follow through by 3.9 ms of
its own angular speed at full extension. Redistribute the lift
across the same three segments of the clip. This also shifts the
small nod that follows the arm. Keep the elbow stroke and hand
motion visible. This applies only to the standing wave used while
seated. It reads no bench dimensions or input seed.

The [extra 60 starts](../milestones/night-5/merge/second/corners.py)
include all four corners of the permitted height and depth ranges.
Check every impulse in addition to [one-second averages](../milestones/night-5/merge/second/pressure.py).
Restore the seated wave from `35df22a` to undo. No new dependency.
