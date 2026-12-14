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
