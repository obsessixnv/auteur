# 0097. Measure the player on physical obstacles

**provisional, chosen unattended**

Keep the [free walker](0092-steering.md), all 13 body shapes and
masses, the 12 original torque limits, gravity, 48 substeps, fresh
contacts and joint tolerances. The input log may request a motion.
Only the world underfoot, the character's own time and body
measurements and held or pressed actions inform the controller.
A separate test load may act on the chest. Rules may set motor
goals, controller memory and a view. No rule may move a body, add
a constraint, apply a force or reset a joint. Check the actual edits
and all motor readings on each tick.

## Checks fixed before the first full trial

Use one controller per manoeuvre while calibrating. Keep the rig and
action names compatible. Use at least 20 held-out seeds per manoeuvre,
including start offsets and input variation. Check the final controls
as played and a counterfactual without the request. A demonstration
that moves without input cannot pass. Record the worst result and
any physical failure. Separate short motion calibration from a full
trial of these tests. A full failure stays visible.

- Run forward on flat ground for at least 4 m at 1.5 m/s or more.
  Require four distinct intervals of flight of two or more ticks,
  alternating landings with each foot advancing in the air, and a
  balanced stop. A fast shuffle will fail.
- Jump a real 0.30 m opening. The initial shoes fit on the near
  side. Require five consecutive ticks with neither shoe supported,
  both soles clear of the decks by 3 cm at the same time and the
  centre of mass moving upwards at takeoff. The body must cross the
  open gap in flight. Both feet must finish entirely on the far
  platform. A long step or a bridge under the feet fails.
- Step onto a single 0.30 m riser and climb a 15° slope. Verify
  the actual tops of the boards and contact of each foot at every
  level. Require a supported step and a stable finish on the top.
  Walking around or jumping over the obstacles cannot pass.
- Apply 100 N to the chest sideways for 15 ticks at 60 Hz while
  walking. Repeat in the other direction in the same run. Vary
  the strikes across the step. Compare the motion with no load.
  Require a measurable response, further walking and a balanced
  stop.
- Throughout, require finite states, intact joints, no ground
  contact by other parts, and an upright chest. Check for at least
  one second of double support at the stop with chest and hip speed
  below 0.15 m/s and drift below 5 cm after the settling period.
  Compare an independent replay and show the result on film.

A single route can hide an automatic stunt. Keep the ability to
trigger actions on demand. Report any limit on mixing or steering
them. Each short process gets 90 seconds to run. The controller and
tests need no new dependency. Undo by loading the original helm
world and controls. The measurements can still be used separately.

## Test the recorder before relying on its output

A review of the early motion probe found its edit collector was
disabled. Discard its edit claims. Turn collection on before the
first step and require positive motor evidence in measured runs.
The original helm and timeline tests already collect edits.
[Twenty seeded actions](../milestones/night-5/summit/edits.txt)
now show the tick where a direct placement, rotation, push, spin
or stop was rejected. Check
[the measured character](../milestones/night-5/summit/sensor.txt)
with `MEASURE=1 TRACE=1` for the extra columns, including both
ends of the rotated shoes and the number of motor requests so far.

Run `cargo build --locked -p cli --example summit`, then
`python3 -B docs/milestones/night-5/summit/edits.py` from the root.

## Test the combined result

The [independent run](../milestones/night-5/summit/check.py) reads
[contacts and speeds](../milestones/night-5/summit/measure.py) on
every tick. [The inputs](../milestones/night-5/summit/courses.py)
move the character and the lane separately, delay the start, vary
hold length and change either the turn or the load where applicable.
The first twenty trials of each action use the same seed numbers
64101–64120. Keep all of them after a failure. A full rung trial
includes all four actions, even when the four tests run concurrently.
Stop after five failed versions in a round. A short training prefix
cannot count as a pass.

Compare both the terminal hash and an independent digest of every
state. Check the number of motor requests and reject a maximum
joint separation of 1 cm or more. Check chest height above 1 m and
upward projection over 0.8. Both feet must visit each board in order.
A rebound of five ticks fails a jump. Detect a real shove by measuring
the signed difference from an unloaded walk with the same commands.
Only the test harness may issue the 100 N stream.

To reproduce, build the measuring tool and `eng`. From the root, run
`python3 -B docs/milestones/night-5/summit/check.py all --jobs 4`,
or use one of `sprint`, `gap`, `ascent`, `shove` in place of `all`.

## Respond to contact and brief controls

The optional `StepResponse` in
[footwork.ts](../../scenes/body/footwork.ts) can adjust the swinging
foot, the planned lane and the waist. It receives measured errors.
Neither the force input nor any future sample is an argument.
Without a response the traces for the earlier steering controls
[remain identical](../milestones/night-5/summit/regression.txt).
Remove the optional parameter from `follow` and `steer` to undo.

A forward-only run could ignore the turn while still meeting a speed
or height target. Starting with the fourth ascent trial, require
more than 3 cm of displacement in the requested direction after the
turn on the slope and during the run. Keep both keyboard and stick
cases and the separate long-turn tests.

## Test what the numbers mean

Run `python3 -B docs/milestones/night-5/summit/negative.py`.
The original [20 cases of each false movement](../milestones/night-5/summit/before.txt)
and [their new results](../milestones/night-5/summit/after.txt) are
tests of the scorer on synthetic data. They are separate from physical
trials. Count a running landing only when one shoe supports the body
on its own for at least two ticks. Require at least 4 m forward
progress as well as the speed and distance checks. Require level
ground. On the ascent check each sole rises 28 to 32 cm between
successive contacts across the riser with an intervening swing, and
at least 1 m of ramp progress between the first and last contacts on
the ramp. Check turns against a matching run with identical forward
input and no turn.

Repeat the command with `--fresh` after choosing the gains. The
additional sticks for the run and ascent stay inside a circle of
radius 1000 even while turning. The first runs, including simultaneous
full forward and sideways requests, stay in place as regression
tests. For the gap, also run
`python3 -B docs/milestones/night-5/summit/repeat.py`. The two
presses use the same body in a single run, with a second landing
on the far deck.

## Catch a landing and print the boards

The [jump](../../scenes/body/summit/gap/rules/bank.ts) starts from
a standing press. Plan the leg extension from the centre of mass,
velocity and expected flight height. Ease the reach back if the
shoes travel too far ahead. On a deep landing, allow more time to
rise, with a matching arm swing. These are bounded motor goals on
the standard joints. The controller remembers the approach and the
compression through contact. The jump and the uphill gait still have
separate play entries. No air steering. Undo by loading helm.

The optional [workshop](../../scenes/body/summit/piste.py) uses the
existing offline mesh and texture writers from the tarn scene. Print
a timber finish with direction arrows and a striped edge on the
existing boards. Generate a local recipe for each mesh with the seed,
prompt, zero cost and provider `fixture`. Use the original world to
undo. The [comparison](../milestones/night-5/summit/paint.py) checks
the actual output world before comparing all exposed states with and
without paint for twenty different starts per course.

## Keep the landing when the player starts walking

The [joined course](../../scenes/body/summit/traverse/) uses the
same standing jump, 13 physical bodies, 12 motors and uphill steps
in a single world. There is no snapshot or change of solver. A
held forward command is eligible 162 ticks after the jump request,
with both feet touching the landing. Keep separate memory for each
motion. After the landing, a longer sideways placement of 38 mm
helps clear the seam with both feet. Use the independent courses
to undo.

For the fifth version, add [40 continuous runs](../milestones/night-5/summit/traverse.py)
to the individual motion tests. Vary the length of the landing,
the starting point, the jump and turn. Start with forward held on
half of them. Compare with the jump alone, the walk alone and a
straight approach. Each interval must satisfy its own physical test.
Run the same final stop and replay checks. The first 511 ticks of
the climb served for calibration. Keep these starts and identify
the other tests that use fresh starts.

A single board number can hide two contacts on one shoe. With
`MASKS=1` the recorder reports every board under each foot, even
at a seam. Require both the leading and trailing contact to advance
in order. A heel may stay down while the toe crosses the seam.
Neither end may return to a board it already left behind. The
additional columns can be omitted from diagnostic runs.

## Test the moving sole and the full stop

**provisional, chosen unattended** in round 3

The critic made a skating motion that passed the cadence test
and a bouncing chest that passed the horizontal stop test. Keep
both tests. For final acceptance also use all three velocity and
position coordinates of both chest and pelvis throughout the rest.
Keep the 0.15 m/s and 5 cm limits. Reject each bad axis alone,
and combinations whose individual components fit the limits but
whose vector does not.

On level ground a raised heel can travel forward over a fixed toe.
Compare the same material point on the lower face in two consecutive
ticks of support. Choose the lowest point on the mean of the two
faces. If there is a tie use the middle of the edge or face.
Sum horizontal distances even if a skid reverses. For running,
require at least four changes of sole support during the existing
speed interval with three consecutive intervals per stance at
or below 0.05 m/s, the [brace](../../scenes/body/brace.director)
anchor tolerance. Reject a continuous contact sliding more than
5 cm, even if it includes one still moment. Check the original
cadence controls independently. Use 20 or more synthetic runs with
skating, pivots, one bad foot and deliberate reversals. Compare
against observed physical steps and both original and extra starts.
An observation is a sample at 60 Hz. It cannot rule out motion
inside a tick. The sprint test needs the level board and the standard
shoe dimensions. No claim about contact with arbitrary surfaces.

Undo by omitting the additional diagnostic columns and checks
when studying an old recording. Only recordings with all columns
qualify for a new result.

## Pressing jump twice and steering on a circular pad

The isolated gap has room for another broad jump after landing.
In the joined course that arc meets the riser on the way down.
Permit takeoff with both shoes on bank one. Use the actual starting
boxes on tick zero and contacts from then on. Keep the standing
jump available again on the flat practice course. Check at least
20 varied second presses through the transition, including the
boundary ticks. Compare motion against single presses and the old
rules. Undo by removing the optional permission in `springStride`
and its starting-bank check.

Keep the earlier named diagonal requests and add 20 raw circular
stick cases before the 7,849-unit dead zone on each axis. Check
both signs through Linux and Windows controller adapters, including
the release, using the exact key tables. Use the mapped action
values in the physical trial with a no-steering control. No gamepad
hardware is required. Undo by omitting the additional diagnostic
`--pad` dataset for historical comparisons. Keep the physical trials
for current results.

## Reduce sliding and clear the ends of the ramp

**provisional, chosen unattended**

A sprint release takes effect on the next footfall, at most
0.30 seconds later. Start the last part of the swing sooner and
increase the sideways response at the waist. Check both steering
and the distance the loaded sole slides. [Trade-offs and calibration](../milestones/night-5/round-3/sprint/README.md).

Leave more room for the toe, lower the intended hip height by up
to 4 cm during the change of pitch and lift the swinging shoe by
another 2.5 cm. Let the hiker put weight onto the foot above the
riser before moving sideways. A stop or reversal cancels the queued
side step. [Clearances and calibration](../milestones/night-5/round-3/ascent/README.md).

Undo by restoring the sprint and ascent worlds and rules from
`d3cd5a9` and running `python3 -B scenes/body/summit/traverse/build.py`.

## Foot clearance and stopping on a pair of feet

**provisional, chosen unattended**

Use the shoe's current angle, size and speed to estimate where the
toe will be in two ticks. While descending before a ramp, trim the
reach by up to 25 mm to leave a 20 mm projected margin. The
[short approaches](../milestones/night-5/round-3/ascent/projection.tsv)
measure clearance in the physical trial.

On level ground as the hiker puts the feet together, ask the motors
to resist motion more strongly and pull toward the planned line less
strongly. Fade both changes out during the next transfer. Similarly,
let the runner settle the hips around the actual centre of mass during
the last step. The extra values govern the requested angles only.
Undo either change by restoring the relevant world and rules from
`bf3def6` and rebuilding the joined course if the hiker changed.

Use a separate drawing of the part of the track the camera can see
during a timed run. Put the paint on the original level of the pad.
Its 96 m sheet has to fit entirely on the 320 m ground. Preserve the
measurement marks and compare every hash, including tick zero. The
decorated set ends outside the course. Use the original world for
unlimited turns. Omit the [track builder](../../scenes/body/summit/sprint/track.py)
to undo.

Repeat the existing trials unchanged and reserve more starts for
inspection after choosing the gains. The additional `--audit` sets
use 85781–85800 for individual skills and 61761–61780 and 85761–85780
on the joined course. Keep every failure visible if the same seeds
are used for later revisions.

## Keep the request through the weight transfer

**provisional, chosen unattended**

A fresh [pause test](../milestones/night-5/round-3/critique/stride/README.md)
caught falls even on the straight run and ascent. During a stop on the
slope, keep the trailing foot's landing and queue a new request.
Retain the lead leg and plan from the midpoint of the two measured
soles. Limit the correction back toward the planned lane to 2 cm on
each axis. This held 75/75 systematic interruptions and 40/40
random ones.

The flat track uses three stride bands with capped acceleration.
Queue an early request through the transfer. Resume near mid-swing
while braking. Once drive has fallen to zero, allow the next step
to start earlier. This fixed the first two falls but still missed
fresh stops and the extra slip checks. Keep the negative examples.

Undo by restoring the ascent and sprint rules and sprint world
from `8a0533e`. No new dependencies.

## Braking while the support changes

**provisional, chosen unattended**

Try completing the horizontal stroke earlier, especially as strides
contract, and preserve the gain transition through a restart. The
first 26 mm of one 141 mm skid came on touchdown and most of the
rest came after the full load arrived. Changing when the pad accepts
a new command cannot prevent those first losses. Keep the original
contact surfaces and the existing 50 mm limit. Undo the experiment
by restoring the sprint rule and sprint world from `c7860a5`.

The [five trials](../milestones/night-5/round-4/sprint/README.md)
also tested damping, vertical clearance, spreading the load transfer
and levelling the descending foot. None protected the previous
balance results. The rule and world remain at their earlier versions.

## Contact in the moving hip frame

**provisional, chosen unattended**

A foot can slide even while the target in its lane is stationary.
The real hip has its own velocity and rotation. Predict its short
movement over the part of a tick when the motor responds. Map the
measured footprint back into the planner's frame as the lowest
corner approaches the floor. Bound the new request. Keep the swing
height, support timing and the original human limits.

Grade against the 161 challenging starts from round four. Preserve
the full 276-input survey, the independent sprint exam and their
original limits. A fall or a skid over 50 mm is a
failure even if the other number improves. Check an untouched set
of seeds before accepting a controller.

Undo by restoring the sprint rule and world at `c82e5c2`. No
dependencies or asset changes.

The [fifth round](../milestones/night-5/round-5/sprint/) also
tried a smooth support offset and early horizontal arrival.
The final two experiments used a one-tick prediction of the
capture point around each planned support. The last kept part
of the braking correction through touchdown. It improved the
loaded sole counts and introduced new falls. Retain the old rule.

## Keep the boot clear while changing speed

**provisional, chosen unattended**

While braking or accelerating again, adjust the free shoe's arc and
retain part of the predicted support correction until it carries
weight. Try changing where in the stride a new request can take
effect. Use the measured rate of turning to level a boot on descent.
Tune with short, separate probes, then rerun the entire 161-start
test to expose changes in standing, turning and partial stick motion.
Keep the original height, distance, speed, flight, rest and planted
shoe requirements and require independent replay before acceptance.
[First retest](../milestones/night-5/merge/first/README.md). Discard
the local copies of the sprint rule and its gain values to undo.

## Score the rest of the run too

Provisional. Preserve the Sprint judge and its thresholds. A [candidate controller](../milestones/summit-transfer/README.md) recovered all historical starts, but the original grading window can end before a restarted character takes the next poor step. Report grip over the whole episode separately, preserving each stance that crosses the old boundary exactly once. Keep losses on previously passing inputs visible. Freeze inputs before measuring them and report every result, including regressions. Keep the candidate in the experiment until the late slides and new losses are resolved.
