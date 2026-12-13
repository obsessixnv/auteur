# 0092. Live steering through the walking rig

**provisional, chosen unattended**

Keep the [trail rig](../../scenes/body/trail.py) and the [twelve drive
limits](0037-motor.md). Use one flat, static floor and fresh contact
geometry. No moving platform, hidden wheel, fixed link, input force,
pose reset or velocity command. The only rule outputs permitted on
the trial are motor goals, footstep memory stored as named values
and a camera. Store all pending steps inside the world so the
controller can start from replay. Leave the old walking routes
available.

Use forward and reverse to set travel, left and right to turn in
place or while moving and a slow key for a second speed. Map the
same controls to the stick and a pad button. This allows backing up
to a load while facing a partner. Finish a committed swing before
stopping. Keep both feet planted once stopped. The controller does
not get to see future inputs.

## Tests set before the first full run

Use 20 independent streams derived from seed 50101. Check five
minutes of changing input per stream at 60 ticks per second. Vary
durations independently of footfall time. Include quick changes,
combinations, both turn directions, forward, reverse, both speeds
and rest. Vary the starting point and the floor centre. Count
every stream, including the first to fail. Log all failed full
trials. Use separate short runs to calibrate a step and the
transition between steps.

- On every tick keep the chest higher than 1 m and its up vector
  within the original walking threshold (vertical component above
  0.80). Only shoes may touch the ground. Require all 12 drive
  readings inside the original limits and a passing joint verdict
  with a reading on every tick. Reject an unsupported flight of
  more than two consecutive ticks.
- An idle puppet could stay upright. In addition to random steering,
  use each seed for a sequence with forward and slower walking,
  a turn, a second heading, reverse and release. Measure displacements
  and heading on the actual pelvis. Require at least 1 m forward in
  five seconds of normal walking, at least 0.35 m at low speed,
  with the fast distance at least 1.35 times the slow one. Require
  at least 45 degrees of turn in the requested direction and at least
  0.65 m of forward and backward travel along the new heading.
- For each release allow two seconds to settle. Check the following
  second for both feet continuously down, chest and pelvis under
  0.15 m/s horizontally and less than 5 cm drift. Count actual
  swings on each side with at least 2.5 cm clearance and 14 cm
  of forward travel. Reject a walk without alternating footfalls.
  Count how far the soles slide during contact.
- Check keyboard and controller mapping, exact input replay and
  show the walk and the stop on film.

Undo by selecting the existing authored trail and its `trek` rules.
The additional step planner is an author module. No dependency or
generator job is needed.

## Input boundary

Use `pad_axis_x` and `pad_axis_y` as optional bindings of the
existing left stick. Each axis is independent. A signed 16-bit
input within 7,849 units of the centre counts as rest. Map the
remaining deflection linearly into signed thousandths so logs
and network input keep their existing integer format. A negative
binding flips the axis. Physical right and down give positive
values by default. Check all 65,536 positions plus twenty
five-minute combinations of buttons, D-pad, keys and stick
changes through both platform decoders and input replay.

Undo by removing the two `pad_axis_*` entries from
[play.keys](../../scenes/body/helm/play.keys). Existing games
keep their original digital thresholds.

## What a short change of mind does

A turn or a step commits every 34 ticks. Give the controller 14 ticks
of advance notice about its own next footprint. A request released
before that decision moves 30% of one step. The first longer step
missed the original stop-speed cap on a brief reversal. Keep the
latest sign of a stick on each axis in the world. Crossing centre
between polls must replace a pending tap even when the value never
read zero. Opposing keys cancel and a steady hold earns no extra
step on release. This is separate from the final move of the rear
shoe to close the stance.

The camera follows the measured hip position horizontally. The
facing rate blends the current and next turn. Keep a fixed height
so each lifted foot does not bob the picture. Undo by loading the
same field with a fixed view and omitting the camera code after
`steer`. Set `value.tap` to 1 to restore the full-size tap.

## Integrate the live stick throughout a step

The first tap policy above let a one-tick timing change triple
the movement. Keep its 30% minimum on the first input tick.
Count additional ticks only after the amount held earns more than
that minimum. Blend the turn limit by stride demand and refine
the forecast until the shoe starts its swing. Change only the
future landing, using the existing 34-tick steps and force limits.
A direction change can cancel an unspent minimum tap. Scripted
direction still specifies goals once per step.

Keep the two-second settling window and the 5 cm drift cap. Also
check the displacement from release itself. Over the next three
seconds the walker may travel no further than a second's nominal
walk at the selected pace, or turn more than a second's normal
turn. Require the previous movement to show at least half a
second's progress. Compare each pair of taps one tick apart
within 1 cm or one degree. Tiny throttle changes during a turn
must preserve its angle to within 5%.

This is provisional, chosen unattended. To undo, omit the fourth
argument to `steer` in the helm rule and fixed-camera probe.
