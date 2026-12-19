# 0275 · Choose the free and locked camera pitch independently

Provisional, chosen unattended on 19 December 2026.

The [following camera](0252-follow-camera.md) favours the ground near a
walker and climbs above close opponents. Both choices can hide useful
information. A distant landmark can fall above the opening frame, and the
ground can fill the image during a duel.

Add separate optional `initialPitch` and `lockPitch` fields to
[`FollowOptions`](../../authoring/followcam/README.md). Leave both automatic
by default. Use the same neutral angle in the opening view, free orbit,
reset and recenter. Validate finite radians in the existing boom range
of −0.31 to 1.046. Keep the starting eye at least one tenth of the standing
height above the root before collision tests are available. Keep the
existing state, movement basis and target selection.

Simply lowering the arm can put one figure behind the other. When a lock
angle is requested, prefer a side view and penalise losing the requested
elevation to extend the boom. Reserve lateral clearance for the corners
of the near plane at the widest expected field of view. A moving player
acquiring a single target gets one extra five-ray test along the approaching
arm. Allow up to 0.15 m of eased retraction per tick during that transition.
Solid geometry can still force a shorter arm immediately.

Use the [three upper-body probes](0267-clearance.md) for both
physical and supplied decorative cover with a specified lock angle. Keep
the existing bounds of 19 candidate views and 16 steps along a blocked
boom. The player has priority when the frame cannot contain both subjects.
Free steering uses the visible heading, so changing a lens can change the
path of existing input after a lock releases.

## Checks

The [regression](../../authoring/followcam/test_pitch.py) projects a high
landmark, checks the opening eye, then runs the same 320 ticks with a solid
screen and with its collision disabled and [coverage baked](../../authoring/clearance/README.md).
Exercise mouse tilt, recenter, a reset and moving acquisition. Independently
check the two chest rays under lock, the four near-plane corners and travel
between camera positions against the box. Both runs held the target for
228 ticks, with horizontal chest separation above 8.2% of screen width.
A request of 0.14 radians gave 7.72° to 11.32° down, rounded outwards.
Excluding the reset, per-tick travel stayed below 0.154 m, turn below
3.31° and field change below 1.12°. This checks a single obstruction.
Projected centres alone cannot guarantee visible limbs or equipment.
