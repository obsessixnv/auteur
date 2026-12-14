# Keeping the heel and toe clear of a change in pitch

[Round 2](../../summit/ascent/README.md) got to the top but gave back
a contact on every recorded climb. A single board number hid the fault.
These are short calibration runs for [decision 0097](../../../../decisions/0097-summit.md).
The full trial checks the stop, controls, motor limits and exact replay
separately.

## Approach

The same [planner](../../../../../scenes/body/summit/ascent/rules/climb.ts)
works after a broad jump and from a standing start. The length of the
landing can leave just under 31.5 cm to the last foothold before the
riser. Rounding to the nearest 21 cm step then asks one leg to cover
the whole distance. Round the number up on that approach. When the
rear shoe is about to roll onto its toe, give the hiker a step to shift
weight before moving the line of footprints sideways. Reversing the
turn or releasing forward cancels the carry.

Moving the last target on the ledge back to 17.5 cm from the ramp
and the last uphill target to 16 cm below the crest keeps the shoe
clear of the join. The corresponding landing targets are 23.1 cm
and 21.4 cm beyond it. The nominal uphill pace of 13.6 cm shares
the remaining distance between nine steps.

*Would the wider span make the supporting leg lock?* With the previous
ascent rules a reach of 19.2 cm plus 22.6 cm at the entry and
18.2 cm plus 20.9 cm at the crest cleared the toe on the example
approach. By tick 931 the pelvis was more than 22 cm off line with
no turn requested. The [balance rule](../../../../../scenes/body/summit/ascent/rules/balance.ts)
now lowers the intended pelvis height by up to 4 cm during the
transfer and gives the swinging foot another 2.5 cm of lift. The
joints, motor limits and all four supporting boxes are unchanged.

## Measure both ends

Use the [summit probe](../../../../../crates/cli/examples/summit.rs)
with `MEASURE=1 TRACE=1 MASKS=1 JOBS=2`. Each run started from the
authored world with the offsets and commands of its seed. A positive
toe distance means the shoe's forward extent stayed short of the
join while supported by the earlier board. A positive heel distance
means the rear extent cleared the join on the next board. Each entry
is the smaller clearance of the two shoes. The contact check reads
every bit in each shoe's board mask on every tick. `air` counts ticks
without either shoe down during the climb. `dual_boards` counts ticks
per shoe touching two boards at once.

- [Jump and approach](landing.tsv) uses [the joined course](../../summit/traverse.py)
  with 69111–69150 and twenty extra starts, 69100–69109 and
  69160–69169. Stop observing 538 ticks after walking starts.
  All 60 climbed the riser and stepped onto the ramp in order.
  At walking tick 511 the smallest signed movement in the requested
  direction was 3.975 cm. Both shoes stayed clear of the seam. The
  smaller toe clearance was at least 16.28 mm and the smaller heel
  clearance at least 24.85 mm.
- [Pause and restart](pause.tsv) repeats the [twenty previous commands](../../summit/ascent/pauses.tsv).
  Compare the 61 samples immediately before resuming forward. Follow
  each restart for another 150 ticks. All 20 maintained support and
  the correct contact order, with up to 34.91 mm of drift in the
  last second of the pause. The earlier probe measures vertical speed
  at the pelvis. For these short runs the chest's vertical component
  uses the change in height over one tick. The full trial reads the
  actual velocity of both segments.
- [Through the crest](ascent.tsv) follows the example input (row 0)
  and 40 training cases. Use [the single-course generator](../../summit/courses.py)
  for 71100–71109 and the same generator with circular input for
  72260–72269. Use [the longer commands](../../summit/ascent/check.py)
  for 72100–72119. Observe 953 ticks, adding 48 ticks per missed
  placement before forward starts. [The continuous version](joined.tsv)
  follows 69100–69109 and 69160–69169 for 953 ticks after walking starts.
  All 61 climbed onto the top in order. Across the two courses the
  smaller sole rise was at least 29.49 cm and the shorter distance
  on the ramp at least 1.039 m.
- [Stopping on top](stop.tsv) starts the walker on the ledge. Generate
  72120–72139 with the long commands and 72270–72279 with circular
  input. Shift every starting body by 30 cm up and 98.4 cm forward,
  leaving all four boards in place. Release forward and end the run
  192 ticks earlier than on the full course. From 120 ticks after
  release to the end of the run, all 30 held the stop with at most
  45.87 mm of movement. The peak estimate was 0.1172 m/s, using the
  same chest height difference as in the pauses.
- [Extra stick positions](pad.tsv) use the joined course and the
  [measured axis mapping](../../summit/circle.py) through walking tick
  522. **19/20 held the contact order.** On 69411 the left shoe
  reached Z = 2.461291 m at tick 565, 6.71 mm before the ramp at
  Z = 2.468 m. At ticks 566–567 its mask was 24 (boards 3 and 4).
  At tick 568 it was 8 (only board 3). The table reports the local
  climb board numbers after subtracting the first bank. All 20
  responded to the stick. The smallest signed shift was 3.061 cm.

An early calibration mistakenly used the example input for pause 0.
The row here uses the actual pause at tick 327 and restart at tick
507. Three other pauses exposed heels slipping back onto the lower
board after the restart. On 69147 the hiker also swayed against the
requested turn at walking tick 511. Allowing a landing correction
of 15 mm back toward the ledge left 2.07 cm of signed movement.
Allowing 5 mm left 2.88 cm. Keeping the uphill reach as the shoe
descends gave 6.90 cm. The rule only limits this correction while
the shoe swings from level ground onto an incline.

## Limits and undo

A pause of several seconds can still leave the shoes lower on the
incline. These samples cover the logged holds and releases. There
is no downhill gait. To undo, restore the previous ascent world
and its two rules, then regenerate the joined course with
`python3 -B scenes/body/summit/traverse/build.py`. The independent
helm course is unchanged.
