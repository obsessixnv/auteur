# 0238 · Use the posed weapon for contact

Provisional, chosen unattended on 18 December 2026.

The [action programme](../action-engine.md) needs a reusable way to tell
an attack, a near miss, a guard and a wound apart in motion. Choose three
[project-local API 2 extensions](../../authoring/combat/README.md).
They use fixed ticks, ordinary body pivots and world values. Keep all move
lists, equipment, player controls, opponent choices and camera work in
the author's project. No kernel changes or new dependencies are needed.

## Resolution

Read the previous committed state of the complete roster. Plan movement
in stable actor order. Apply acceleration, braking, limited turning, committed
travel and inertial reaction separately. Sweep the roots against selected
fixed colliders and share spacing corrections by mass. Sample poses after
the movement constraints. Test the paths from the last recorded picture to
those exact poses. Publish the response in the same tick.

A move names its working edges in local metres. Both the edge and its
target can move. A line between two tip samples can shorten a half-turn
through its centre. Instead, interpolate the pivot linearly and its rotation
by the [canonical shortest arc](0054-half-turn.md). Bound relative travel
by linear speed plus angular speed times radius. Reject clear intervals
using that bound and a separating plane. For endpoints following an arc,
the chord error over an interval of length h is bounded by the maximum
second derivative times h² / 8. Bisect remaining intervals in time order.
The surface tolerance is 0.1 mm. A pair can start in penetration.

Sort the results by contact time, defence priority and stable IDs. Allow
simultaneous trades within 0.0001 of a tick. Record one accepted contact per
swing and target in the world. The attacker's cost, the defender's actual
losses, the hold and the body response are independent. Distinguish available
energy from the impulse selected by the author. A material response can use
the contact without inspecting the rules or inferring the weapon from the
camera.

An independently usable humanoid controller stores ground supports and
replant targets in world values. It pivots about heel or toe and steers a
swing less as the foot descends. It limits pelvic height by ankle reach,
solves each two-bone chain, then fits the two palms to a shared grip.
Shoulders travel slightly around the chest on a crossing cut. Interrupted
motion blends from the last committed transforms. A damped angular response
uses the lever arm from the impact point to the waist.

## Checks and observations

Run the [extension tests](../../authoring/combat/README.md#boundaries-and-checks)
and [native study](../../scenes/combat/README.md#reproduce). Use a release
engine and fresh outputs.

- Exercise 1,200 independent segment-distance comparisons and 1,800 forced
  crossings of moving, rotating capsules. Require all forced hits and no
  late contacts. Analytic cases include a 240 m/s relative crossing, a
  half-turn, a 2 mm wall, a grazing touch and misses of 0.2 mm and 20 mm.
- Run 21 exchanges of 32 ticks each in both roster orders. Compare all
  state hashes. The cases include a first-active evade and a late evade,
  stamina, chip-free guard, break, physical interception, trades, interruption,
  buffer and recovery. Vary reach, damage and timing through a move record
  alone. The short version misses by 20 mm.
- Run 14 native traces of 202 ticks each, including the sprint restart,
  turn, slope and two-handed chop at heights 1.57, 1.84 and 2.15 m. Allow
  less than 1 mm of planted drift per picture, 3 mm combined per trace,
  0.2 mm of sole error and 0.1 mm of grip error. The restart accumulated
  1.66 mm with a worst step of 0.757 mm.
- In the combined PBR study the six contacts occurred at pictures 96,
  180, 294, 405, 507 and 553. Measure the weapon again from the native pose
  trace. The largest surface error was 0.0655 mm against a 0.2 mm budget.
  Worst grip error was 0.0002 mm. The fastest tip travelled 35.61 m/s
  against a 40 m/s limit. The largest sampled turn was 39.9° against 43°.
  Check the 16 by 9 projection at every picture. The smallest boot or
  blade-tip margin was 2.99% against a 2.5% minimum.
- All 621 states matched the film and a relocated native package. Compare
  the recorded values and sound events as well. The checkpoint on the parry
  reproduced 441 suffix states and their event trace, including the cue on
  the checkpoint picture itself. Two input branches matched through picture 67 and changed on
  picture 68. Five contacts with the added barrier caused zero damage.
- In one release profile of the combined scene on a Ryzen 7 PRO 2700, 620
  headless ticks ran at a median 1,516 ticks/s. The rule system used
  583 microseconds per tick in that run. Use the full programme's separate
  on-screen measurements for frame pacing.

## Limits and reversal

A fixed target contact may occur before the end pose that the renderer
draws. Use the contact's point and fraction. Local shapes approximate
cloth and plate. Movement assumes a walkable surface and sensible clear
starts. Test a new suit at its own reach, turn rate, stairs and camera
distance. Dense crowds and moving platforms need further trials. The
kinematic pivots do not apply forces to dynamic scenery. The
[motor clip path](0103-clips.md) remains available for physical joint
requests.

The first version steered a foot all the way to touchdown, producing
a 23 cm correction on a sudden stop. Limiting that final steering brought
the same step below 2 cm. A short evasion also drove a non-attacking blade
tip above 76 m/s. A closer guard and transitions that retain root movement
removed that spike. The initial fixed camera clipped a lifted sword and the
fallen sword. The example now widens through the lift and lowers as the
second body settles. These technical checks leave the quality of the art,
timing, sound and feel to the director.

To remove the feature, omit the extensions, their declarations and the
fixture. Existing projects keep their own copies.
