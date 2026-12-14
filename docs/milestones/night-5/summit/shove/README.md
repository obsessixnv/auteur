# A2 · Recovering from a push while walking

[Scene and controls](../../../../../scenes/body/summit/shove/) · [Recovery rule](../../../../../scenes/body/summit/shove/rules/recover.ts) · [Trial 2](attempt-2.txt) · [Single-push timings](phases.txt) · [A2 contract](../../../../decisions/0097-summit.md)

## Play

Use W/S or up/down for forward and reverse, A/D or left/right to turn,
and Shift to shorten the stride. The left stick steers and the west
button selects the shorter stride. The figures beside the lane are
metres. Player 1 controls the walk. A separate input stream applies
a load to the chest. The walking rule never reads that stream.

Run from the repository root with the CLI built. Choose one of the
three commands after setting `d`.

```sh
d=scenes/body/summit/shove
# Free walking
target/debug/eng play "$d/game.world" --rules "$d/rules"
# Manual walking with two timed pushes
target/debug/eng play "$d/game.world" --rules "$d/rules" --inputs "$d/push.log" --for 815
# Replay the full demonstration
target/debug/eng play "$d/game.world" --rules "$d/rules" --inputs "$d/play.log" --for 815
```

For [manual play](../../../../../scenes/body/summit/shove/push.log),
hold W as the walk starts. The pushes begin about 2.87 and 6.63 seconds
into the run. Release W around 10.6 seconds to leave time to stop.
The [input check](push.py) verifies that removing the walking commands
from the recording leaves exactly the same four stream 2 events.

[The recording](../../../../../scenes/body/summit/shove/play.log) holds
forward, applies +100 N at tick 172 and −100 N at tick 398, releases each
load after 15 ticks, then releases forward at tick 635. At tick 815 the
pelvis had travelled 3.371 m along +Z and the state hash was
`3ca1f0d8179e7d4b`. To vary the push, change the timestamps or signs
on stream 2. A quarter second at 60 Hz supplies 25 N·s.

## Why the walker steps out

The free [A1 walker](../../../../../scenes/body/helm/) retains all its
bodies, joints, limits, gains, gravity, contact mode and 48 substeps.
A smaller 19 cm forward step and 5.2 cm target lift leave more reach for
a sideways adjustment. On each tick the rule measures sideways error in
the centre of mass and adds 0.32 seconds of lateral velocity error.
The rule keeps a running average of velocity error, giving each new
sample 28% weight. A sudden change adds a further 0.45 seconds times
the difference between the current error and the previous average.
A large enough prediction changes the waist target and where the swinging
foot aims to land. Inward corrections have one quarter of the reach to
reduce shoe collisions. When the lateral motion slows down, the next few
footprints take up part of the sideways displacement. This lets the
walker return to the original line over several steps.

The shared footwork rule requests eleven motor goals per tick. The
neck retains its neutral target. The solver measures all twelve drives.
Three named values store the sideways shift in X and Z and the
running average of the velocity error.
There is no scheduled recovery action. Undo by loading the original A1
world and its rules.

## Could ordinary walking sway look like recovery?

[The check](check.py) runs each seed three times from the same world.
The loaded and unloaded walks have identical commands and must agree
on pelvis X up to the first push. The idle run receives neither walking
commands nor forces and must stay within 5 cm of its starting Z.

Seeds 64121 through 64140 vary the origin of the rig and floor, the
start and release of the command, keyboard versus stick input, the
timing of both strikes and which direction comes first. The first
strike begins at tick 168–235 and the opposite one follows 210–243
ticks later. The forward command continues for at least 215 ticks
after the second strike begins. No resets occur between pushes.

| Measure on each loaded walk | Required | Worst observed over 20 seeds |
| --- | --- | --- |
| Forward in the second before either push | ≥ 0.15 m | 0.27924 m |
| Peak signed lateral pelvis response versus unloaded within 45 ticks | ≥ 0.02 m | 0.07013 m |
| Forward motion from 15 to 180 ticks after either onset | ≥ 0.50 m | 0.78731 m |
| Changes of landing side in that interval | ≥ 1 | 3 |
| Lowest chest and smallest vertical component of chest up | > 1 m and > 0.80 | 1.20986 m and 0.95318 |
| Longest unsupported interval | ≤ 2 ticks | 0 ticks |
| Maximum separation of joint anchors | < 10 mm | 0.194 mm |
| Horizontal chest and pelvis drift in the final second | < 5 cm | 4.2481 cm |
| Peak horizontal speed during that second | < 0.15 m/s | 0.115254 m/s |

A landing requires 2.5 cm of measured sole clearance and 14 cm of
airborne forward travel. The stop check gives two seconds to settle
and requires support from both shoes throughout the following second.
The [probe](../../../../../crates/cli/examples/summit.rs) checks
edits, drive limits, finite states, floor contacts and joint judges.
An independent CLI process replays each loaded input log, reads both
bodies during the stop and compares a digest of every state hash,
including tick zero. All 20 digests agreed over 16,670 states.

To check how much of the second response might be left from the
first, subtract the unloaded pelvis X from the loaded pelvis X on
each tick. The largest absolute difference at the start of the
second push was 3.94 cm. Subtract the difference at onset before
measuring the signed peak over the next 45 ticks. Even with this
adjustment the smallest peak across all 40 pushes was 7.33 cm.

**Trial count** — The first version failed the integrated shove
trial on two seeds. This correction is trial 2. On the independent
component test, both versions held the same 20 seeds. The table above
reports the corrected version. The [integrated movement
suite](../check.py) held as well. The [20 original cases](held.txt)
include both falls. The [20 further cases](fresh.txt) used fresh
seeds 68261–68280 after freezing the controller. These two groups
added 33,485 matching states, 80 impacts, at least 7.582 cm of
signed displacement, at least two subsequent changes of support
and no unsupported tick. The two first failures both recovered.

In [the film](../../films/balance.mp4) arrows show the interval of
each load. The [caption track](../../../../../scenes/body/summit/shove/loads.timeline)
acts only on the picture. The first arrow appears at picture 173,
after applying tick 172. [All 816 state hashes](film.txt) match
the uncaptioned run with no drawing. The mean was 25.8 ms per
picture at 960×540. The slowest picture took 1,663.9 ms.

```sh
d=scenes/body/summit/shove
e=target/debug/eng
p=docs/milestones/night-5/summit
python3 -B "$p/check.py" shove
python3 -B "$p/check.py" shove --fresh
"$e" run "$d/game.world" --rules "$d/rules" --inputs "$d/play.log" --ticks 815 --hashes target/shove.run
"$e" film "$d/game.world" --rules "$d/rules" --inputs "$d/play.log" --timeline "$d/loads.timeline" --ticks 815 --size 960x540 --out target/shove --hashes target/shove.draw
cmp target/shove.run target/shove.draw
```

## Why the first controller changed

The [initial component run](attempt-1.txt) held 20 of 20, and
[all 136 isolated pulses](phases-1.txt) held. A [fresh set of 20
walks](../first-push.txt) found two real falls.

- Seed 64106 took +100 N at tick 215 and −100 N at tick 458. The
  fall detector fired at tick 525 and one joint judge failed.
- Seed 64118 took +100 N at tick 185 and −100 N at tick 399.
  The fall detector fired at tick 455.

Both second strikes hit as the left shoe took weight and the torso
was travelling to that side. The shoe landed only about 8 cm from
the lane centre. By the time the opposite leg could take a full
step the torso had moved past the supporting sole.

A wider stance helped one case but left the other unstable. Adding
a prediction based on the change in sideways speed helped both.
Early versions still lost balance in timing sweeps, including at
tick 655 for pushes at 255 and 463, at 523 for pushes at 185 and 424,
at 560 for pushes at 251 and 459, and at 532 for pushes at 249 and
461. The final change also reduced how far the temporary path
follows the body, from 3.5% to 3% of the remaining sideways error
per tick at full response.

[Four difficult pairs](late.py) include the two reported failures.
Each pair runs as recorded and with either strike moved one tick
earlier or later. These prefixes end 211 ticks after the start of
the second strike, before the stop. The original controller held
[9 of 20](late-1.txt). The revision held [20 of 20](late-2.txt).
The column `outside_x_4` measures the shoe on the side of the second
push four ticks into that push, relative to the starting lane centre.
On the two reported cases, the left shoe now reached 10.55 and 15.07 cm
from centre, up from 8.18 and 7.76 cm. Four changes of landing side
followed each strike in those two walks. All 20 prefixes had at
least two changes after each strike.

[Another timing sweep](exposure.py) keeps 60 pairs with a late strike
near transfer of weight and 24 further pairs using the suite's regular
timing range. Two of these runs also appear among the four difficult
pairs. [All 84](exposure.txt) held through 211 ticks from the second
strike. The measurements exclude the final stop.
These calibration runs informed the revision, so the results measure
regression coverage on known cases.

Use [this patch](attempt-1.diff) with `patch -p0` in a separate copy
of the corrected source to restore the earlier controller. Verify
the [original digests](source-1.sha) before replaying the misses.

## Short calibrations

The unmodified walk fell on six of eight early single-push timing
probes. Reaching farther helped catch the initial push. A forced
return to the lane could overturn the body several steps later. The
temporary displacement reduced that rebound. One remaining miss on
the longer check began with a +100 N pulse at tick 133. The shoes
crowded one another and the chest fell at tick 376. Reducing the
inward reach fixed that case. These short probes did not test a
second strike or a stop.

[The phase sweep](phases.py) applies one push of either sign on
each possible tick of a 68-tick left/right stride and watches for
255 ticks from onset. Require the same upright and support limits,
intact joints and final pelvis X within 12 cm of the lane centre.
[All 136](phases.txt) held, with at most 5.287 cm of lateral error at
the end. Keep the 19 cm walk and [disable only the added recovery
response](control.txt) by zeroing its reach, waist and path gains.
Only 33 of the same 136 held. The other 103 tripped the probe's fall
detector through low chest height, excessive tilt or contact with the
floor by a body other than a shoe. This comparison checks the effect
of the new feedback separately from the shorter step.

The double-push trial covers straight walking on level ground. Stronger
blows, close succession, uneven ground and abrupt turns during a
push remain outside its evidence.

## Reproduce the measurements

Build the CLI and the `summit` example. Check the [source
digests](source.sha) and run the scripts from the root.
Each probe and replay process has a 90-second budget. The scripts
use at most three parallel cases. The full component check leaves
shifted worlds, logs and raw traces in
`target/night5-codex/summit/shove/trial`. The two shorter timing
checks use temporary directories and discard them on exit.

```sh
h=docs/milestones/night-5/summit/shove
sha256sum --check "$h/source.sha"
python3 -B "$h/push.py"
python3 -B "$h/late.py"
python3 -B "$h/exposure.py"
python3 -B "$h/check.py"
python3 -B "$h/phases.py"
python3 -B "$h/phases.py" --control
```
