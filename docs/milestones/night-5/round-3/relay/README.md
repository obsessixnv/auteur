# A2 · A second Space press on the landing

Hold W, Up or the stick forward. Press Space or the south button to
jump. Once both shoes have landed, keep holding forward to step up.
The [joined course](../../../../../scenes/body/summit/traverse/) waits
at least 162 ticks (2.7 s) after the first press to begin the climb.
A brief forward tap released before then still expires. The
[separate gap](../../summit/gap.md) has room to practise repeated jumps.

## The fall

On `d3cd5a9`, hold W and tap Space twice at these ticks in the original
joined world.

```text
0 1 +forward
32 1 +jump
41 1 -jump
175 1 +jump
181 1 -jump
```

At [tick 175](sample.txt) both shoes were planted on the landing. The toes reached
Z = 0.956 m. Only 0.484 m of level deck remained before the 30 cm
riser at 1.440 m. With the same two presses in the separate gap,
the shoes landed at tick 246 spanning 1.454 to 1.745 m. On the joined
course they struck the raised board at tick 238. The torso tipped
past the fall threshold at tick 259. Chest height fell to 0.419 m at
tick 283. Joint separation peaked at 18.094 mm at tick 285.
The repaired input matched the single press through tick 339.

The [jump](../../../../../scenes/body/summit/gap/rules/bank.ts) can
start again after 130 ticks. The old relay still accepted that request
until walking began, even if the player waited to press forward.
The [relay](../../../../../scenes/body/summit/traverse/rules/relay.ts)
now allows takeoff only with both feet on the starting bank. Before
the first physics step there is [no contact history](../../../../../crates/script/api/engine.d.ts).
At tick zero the rule checks that the upright shoe boxes fit on the
flat starting box and meet its top within 0.001 mm. Later it reads
both actual contacts. The separate jump retains its recovery time.

## Reproduce the short checks

Use a checkout containing `d3cd5a9` and the built `summit` example.
Run from the root with the usual TypeScript packages installed.

```sh
p=docs/milestones/night-5/round-3/relay
nice -n 10 python3 -B "$p/check.py"
```

[The test](check.py) reads just the previous jump and relay rules
from git and holds the rest of the course fixed. Each batch gets
90 seconds, with two cases running at once. [The results](results.txt)
list the first different tick and first fall, with zero for none.
The comparison covers every printed motion column, contact mask and
motor count at each tick. The different button histories can change
state hashes.

- The 24 starts varied the landing length, body position, first
  press, hold time and forward command. Twelve used W and twelve
  used a named throttle input. Within each set six held forward
  from tick zero and six began 192–206 ticks after pressing jump.
  The second press followed the first by 130, 131, 143, 161, 162
  or 183 ticks.
- Before the change the second press altered 16 trajectories and
  15 fell. Afterward all 24 matched the single press exactly across
  7,571 ticks. The single presses also matched the original 7,571
  ticks. Each had one flight lasting at least five ticks.
- Eight additional presses on the wrong bank, above ground or with
  only one supported shoe matched idle for 12 ticks. Each position
  was tested at ticks zero and one.
- [Twenty separate double jumps](../../summit/repeat.py) retained
  both flights and matched all 8,066 ticks through 100 ticks after
  the second request. The movement checks retain chest height above
  1 m, upright projection above 0.8, motor limits and less than 10 mm
  of joint separation. These prefixes end before the full stop and
  course checks in [0097](../../../../decisions/0097-summit.md).

## What the stick commands represent

The [earlier course tests](../../summit/traverse.py) supply named
actions after input mapping. The [window adapter](../../../../../crates/cli/src/play/controller.rs)
removes a 7,849-unit dead zone on each axis, then scales the remaining
24,918 units to 1,000 with rounding. For example, raw stick values
`(19660, -26213)` fit within a circle of radius 32,767. They produce
`steer=474` and `throttle=-737`. The earlier pair `(600, -800)`
requires raw magnitudes of at least 22,788 and 27,771, a radius of
1.096 times 32,767. A device with a circular raw range cannot reach
that pair. The named inputs remain useful regression cases. No
hardware gamepad was measured here.
