# The step and the ramp

Hold W, Up or push the left stick forward. Hold A or D, Left or Right, or
move the stick sideways while advancing to choose a line. Release forward
to stop. The hiker faces uphill. The sideways control moves the line of
footprints and the vertical stick axis requests a step at one walking
speed. A lateral command carries over to the opposite shoe. Reversing
or releasing forward cancels that carry. At half stick deflection the
sideways step reaches 75% of its full 2.9 cm. There is no reverse or
downhill gait in this course.

From the repository root, run the [ascent](../../../../../scenes/body/summit/ascent/).

```sh
p=scenes/body/summit/ascent
target/debug/eng play "$p/game.world" --rules "$p/rules"
printf 'judge 1044\nbody 12\nquit\n' | target/debug/eng live "$p/game.world" --rules "$p/rules" --inputs "$p/play.log"
```

The first footprint is committed at tick 38, and a new one every 48 ticks.
The hiker finishes the committed step and brings the other shoe alongside
on release. A tap requests one step. The [example input](../../../../../scenes/body/summit/ascent/play.log)
holds forward for 864 ticks and releases for the last three seconds.

## Physical course

Four static boxes support the unchanged helm walker. The first ends at
Z = 0.60 m. A square 30 cm riser leads onto the second. The third rises
15° over 1.62 m in plan, from Z = 1.59 m to Z = 3.21 m. The final level is
0.734078 m above the start. Only the two shoes may support the body.

The controller reads the real board corners. It divides the approach
into steps, leaving room for the heel at changes of surface. The next
support and the previous placements live in the world. The balance
calculation uses the measured centre of mass and the angular motion of
the pelvis. As on the earlier trail, two-link inverse kinematics and an
estimate of the ground reaction produce bounded joint goals.

During the tall step the hiker leans forward and rolls onto the rear toe.
The heel rises while the toe still supports the body. The leading knee
then bears the load while the rear shoe clears the face. The check compares
the lowest points of the soles at the last low contact and first high
contact. The shoe centres alone would understate the climb.

## Calibration and limits

In early partial runs the back knee locked, the shin hit the vertical face
or the front knee extended too abruptly and both shoes left the ground.
A separate pause just before the riser exposed a toe strike when the
shoes started alongside one another. Delaying forward travel of the
lifting shoe allowed it to clear the edge.

On an incline the soles can creep during a long pause. Early restarts
sometimes fell sideways. After a long stop the hiker now measures the
two soles, starts on the higher supporting shoe and eases lateral steering
back in over two strides. The main trial is one sustained ascent followed
by a stop on the level. It does not establish indefinite grip on a slope.

## Independent check

Build the [shared measuring tool](../../../../../crates/cli/examples/summit.rs)
alongside the engine and run [check.py](check.py).

```sh
cargo build --locked -p cli --example summit
python3 -B docs/milestones/night-5/summit/ascent/check.py
```

Seeds 68101–68120 vary body X by up to 20 cm, body Z by up to 2 cm,
the lane X by up to 20 cm, starting tick, release tick, lateral steering
and keyboard or stick input. The paired run keeps any sideways request
but removes forward. This additional check uses a 90-second limit per
batch of five pairs. It reads all ticks, checks the rig and board geometry,
requires the board sequence 1 → 2 → 3 → 4 for **each** shoe, at least
30 supported ticks per shoe on each board, at least 1 m of uphill
progress on the slope per shoe and no interval without support. After
two seconds of settling it requires another second with both shoes on
the upper level, horizontal hip and chest speed under 0.15 m/s and drift
under 5 cm. With no forward input the pelvis must remain within 5 cm of
its start. A sideways request must move it at least 20 cm the chosen way.

## Trial log

- [Full trial 1](trial-1.tsv) reached the top and stopped in 20/20.
  Only 68114 passed every check. The first target beyond a change of
  surface was 16 cm past the join. A heel could still touch the level
  just left. At tick 433 on 68101 the left shoe touched the ramp, then
  at tick 448 the heel touched the lower board. The order check failed
  in 19/20. A zero in a distance column means that neither shoe had a
  clean sequence from which to compute it.
- [Full trial 2](trial-2.tsv) moved the target to 20.9 cm beyond the
  ramp ends and shortened the final approach to the crest. In 68101
  lateral sway grew on the incline and the first fall reading arrived
  at tick 797. The other 19 stopped on top with a clean contact order
  but the shorter of the two measured distances on the slope was
  0.941–0.981 m. None passed the whole check.
- [Full trial 3](trial-3.tsv) kept the 20.9 cm clearance, came to
  15.1 cm before the foot of the ramp and used a nominal 14.5 cm uphill
  step. Dividing the remaining slope into nine intervals gave both shoes
  room for another placement. All 20 reached the top with the expected
  order, stopped, and met the movement and physics checks. All 20 paired
  controls stayed on the low board. The [combined check](../third-ascent.txt)
  on 64101–64120 then failed on 64116. The right shoe first reached the ramp at 386,
  slid back and touched the ledge again at 398. Reaching the finish
  still failed the contact order requirement.

For [full trial 4](trial-4.tsv) the first uphill target moved 22.6 cm past
the join. The target on the final level stayed at 20.9 cm. In short runs
through tick 525 on the 40 starts, with extra time for delayed starts,
both shoes touched boards 1, 2 and 3 in order. The smallest measured
rearward clearance while standing on the ramp was 12.29 mm. Another
22 partial runs started the body on the ledge, followed the slope to
the crest and stopped on top. The 20 sustained ascents and 20 controls
passed the independent check. The [combined check](../fourth-ascent.txt)
then measured direction and distance for brief steering requests. All
20 moved the right way, but 64104, 64105, 64110, 64114, 64119 and
64120 moved less than the required 3 cm. The fourth trial failed.

## Preparation for trial 5

The side input now requests a shift across two consecutive footsteps.
A half stick deflection gives three quarters of the available sideways
travel. A reversal takes effect at the next foot placement. The 40 short
runs through the ramp entry still made both shoes contact boards 1, 2
and 3 in order. The smallest measured heel clearance was 16.81 mm.

The [short steering runs](short-turn.tsv) used the same starts and
steering pulses as the [combined check](../courses.py) on 64101–64120.
Releasing forward at 268 instead of the usual release left the hiker
on the ledge. At tick 448 the pelvis had moved at least 4.83 cm in
the requested direction. The `dx_signed` column gives that displacement
along the requested axis. Peak horizontal hip or chest speed during the
last second was 0.0344 m/s. These are partial checks. The full fifth
trial is pending.

## Stopping partway up

A separate partial run found that stopping with just the first shoe
on the ramp could tip the hiker sideways. With both feet already on
the incline the pause was stable. The closing step over the join
compressed the rear shoe's travel into too little time. The hiker now
spends another 0.112 s swinging that shoe if asked to stop while
crossing onto the slope.

The [20 pause and restart samples](pauses.tsv) translate the entire
walker by `start_x` and `start_z` and the boards by `lane_x` in metres.
Hold forward and the indicated side from tick zero, release just
forward at `release`, and hold it again at `resume`. Every run ended
150 ticks after resuming. At least one shoe supported the body on
every tick. No other body part hit the ground.
In the last 60 ticks before resuming, the maximum horizontal chest
or hip speed was 0.0837 m/s. The largest hip drift was 2.92 cm.
These samples cover pauses of 180–219 ticks at the foot of the ramp.
