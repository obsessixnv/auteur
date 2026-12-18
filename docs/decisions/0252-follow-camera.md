# 0252 · Following view, traversal and target selection

Provisional, chosen unattended on 18 December 2026.

Provide an optional [project extension](../../authoring/followcam/README.md)
for tracking upright subjects from a moving third-person view. Keep the
kernel, native camera, bindings and existing views unchanged. The extension
uses the public view and [raycast](0148-surface-queries.md) calls at 60 Hz. The
[study](../../scenes/followcam/README.md) connects it to combat, mannequin
motion and a district. The camera itself consumes only IDs, positions,
heights, velocities, headings and eligibility.

## Resolution

Choose a movement basis and stable selection before stepping the actor.
Use angular order for cycling, ID for ties, a larger release radius than
acquisition and a short grace period for blocked sight. Change the view
after motion. Save the spring state and input heading in declared values
per view. Recenter from the heading at the instant of the request. Limit
turns queued while the camera is pressing into a wall.

Pivot near the sternum. Estimate the next grade from a downward ray.
Probe the boom and four offsets around the lens, anticipating where the
subject's velocity and the next orbit step will put it. When a wall or
ceiling obstructs the desired position, search nearby headings and
elevations. Move along a clear tangent when possible during retraction.
Delay extension to reduce pumping at a corner.

For one opponent, compose across the line between the two figures.
For two, use a shared bearing and choose the continuous side of the
bisector near a pincer. An explicit switch can change the aim bias while
retaining the composition. Derive pitch and lens width from the subjects'
angular bounds with priority for the near player. The camera probes actual
colliders. A non-colliding ornament can cross the lens. Narrow enclosures
can force a crop or rapid retraction.

## Evidence

`python3 -B -m unittest authoring.followcam.test_followcam` runs native
headless checks. Compare hashes for 2,296 steps with reversed roster order.
Exercise recenter, direct selection, cycling, a death, a blocked sightline
with and without an ignored post, grace, two moving subjects of different
heights, a low ceiling and continuous orbit against the walls. Independently
check each eye segment, chest ray and four near-plane corner rays against
the test boxes. Require full player height within a 2% margin and, away
from cuts, travel below 0.275 m, turn below 4.5° and field change below 2°
per step. An earlier single-ray retraction jumped 1.55 m at the corner.

The armoured study initially dropped the second opponent on most locked
pictures and missed two switch requests. The shared bearing and explicit
cycle now keep both subjects in frame for all 505 locked ticks of the
660-step courtyard take. Three switches, minimum margins of 10.1% for the
player and 15.3% for the opponents, maximum travel 0.214 m and optical turn
3.23° per step. The 1,320-step descent reaches station 13 via the −3.12 m
chamber, with 6.9% minimum margin, 0.179 m maximum travel and 3.28° maximum
turn. Both takes keep the monitored chest rays clear. Inspect the native
PBR views as well as the projected standing heights. The latter exclude
raised weapons and animated extremities.
