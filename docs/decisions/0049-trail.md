# 0049. Five flags on a slope and a step

**provisional, chosen unattended**

A3 sets no speed or course length. The [route](../../scenes/body/trail.py)
uses five legs totalling 6.98 m in plan, turning through headings of
30°, 0°, −40°, 0° and 35° from positive Z. The second leg includes
1.16 m horizontally on a board pitched up 10°. The fourth crosses a
square 15 cm riser. No board moves. The numbered posts stand outside
the lane. The test measures the path from the generated geometry and
the simulation. The rule has no way to award itself a flag.

The same 70 kg, thirteen-part figure uses [0048](0048-ball-motors.md)
at the hips and ankles. Hip and ankle caps remain 140 N·m and 95 N·m.
The rest are the original hinges. Each hip can turn and spread the leg.
Each ankle can tilt and roll the shoe. The hips are 21.6 cm apart.

[The controller](../../scenes/body/trek/cross.ts) reads an alternating
list of footholds generated from the five legs. It estimates the centre
of mass and its velocity from all thirteen bodies. A linear inverted
pendulum gives a reference path through successive support points.
Two-link inverse kinematics converts the next foothold and the current
support foot into desired joint angles. Compensate for the moments of
gravity and the expected support reaction, then correct for measured
tilt, rate, position and velocity. On a step the lower knee must stay
bent until the other sole can accept the load. Only the joint drives
can move the body. The destination heights are known in advance.

## Full trial

Set these [checks](../../crates/cli/tests/trail.rs) before running the
five-flag trial. Include the two 1 mm floor shifts prompted by the
[round 2 critic](../milestones/night-4-flat-floors.md). Apply the same
parameters in every case.

- The pelvis must come within 22 cm of each target in order. At that
  instant the hips and torso must face the requested direction within
  11° and 12° respectively. Remain within 25 cm of the final flag
  through the last second. Finish within a minute.
- Keep the torso above 1 m relative to the terrain and its up component
  above 0.8. No support from markers or other body parts. Allow at most
  12 ticks without ground contact and two in succession.
- Each foot must spend over 30 ticks on each board. A supported foot
  needs both solver contact and the existing 1 cm touching limit. Require
  a lifted step from the third to fourth board by each leg.
- Count swings only with at least 2.5 cm clearance and 14 cm of travel.
  Require nine per foot, at least 16 alternations and 5.75 m carried in
  the air per foot. Limit accumulated slip to 1.50 m per foot, tracking
  the same material point at consecutive supported ticks, including
  turns. The ankle can roll without skating.
- Measure every joint with the existing judge on every tick. Check every
  motor limit against A2, verify every edit and refuse forced movement,
  initial motion or extra supports.

The [calibration tool](../../crates/cli/examples/trail.rs) stops before the
last leg. It runs short approaches through the same engine, without a
separate physics model. The [search](../../scenes/body/balance_fit.py)
can include several positions for the entry board. Rank each set of
gains by the mean and worst result together. The original flat course
has its own controller, test and timing requirement.

Undo by selecting `walk.world` with the `stride` rules. The trail has no
effect on other worlds.

After the first pass, added a closer approach check. Each destination
must also be approached within 10 cm with both torso and hips within
10° of the heading. Repeated the full trial with the starting body
displaced 1 mm to each side, in addition to the three ground variants.
The five cases are all required.
