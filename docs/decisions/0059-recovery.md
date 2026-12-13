# 0059. Recover from a forward knockdown on the original standing rig

**provisional, chosen unattended**

A hard hit here is one 15-tick horizontal force at chest height in the
+Z direction. The ten initial tests vary both onset and magnitude.
430–610 N for a quarter second gives 107.5–152.5 N s. The clock
starts with the first force sample. A hit from behind puts the
character face down. Other directions, rough ground, carrying loads
and a second blow during a recovery remain outside this result.

Use the same unconstrained body, masses, contact shapes, joint limits
and motor limits as [the standing test](0037-motor.md). The ground
is the only fixed body. The [rule](../../scenes/body/recover/rise.ts)
has no input or force lookup. Chest contact starts a 1.2 s pause.
Seven sets of smooth motor goals then fold the arms, press from the
ground, draw the knees forward and transfer weight onto the feet.
Ankle feedback uses measured centre of mass and velocity relative to a
trajectory over the shoes. As the legs extend, oppose residual sway. Gravity and the capped motors determine the
actual motion. The rule resets its trigger on standing. It cannot reset
the character.

## How to check it

Regenerate with `python3 -B scenes/body/rise.py`.
[The tests](../../crates/cli/tests/rise.rs) check the same joints
and body definitions as A1. The chest has to reach the floor and
stay low. Both feet must support the body again, with head, torso and
pelvis high, trunk upright and chest speed under 0.16 m/s. Keep those
conditions through the last two seconds. A late bounce, a separation
of 1 cm at a joint, or loss of all floor contacts during the press
fails the run. There is also a control without the rule and a second
series on a longer floor without any resets. The latter still fails on
the sixth blow in round 4. See the [failure record](../milestones/night-4-recovery.txt)
and the [round 5 repair](0065-press.md).

The [calibration tool](../../crates/cli/examples/rise.rs) measures
short movements using the same solver. Each input line gives ticks
after impact, newtons and optional values. For example, from the root

```sh
cargo build --workspace --locked --example rise
echo '440 490 z=0.85 turn=0.05' | TRACE=10 target/debug/examples/rise
echo '440 490' | FOLLOW=1 TRACE=10 target/debug/examples/rise
cargo test --locked --workspace --test impact --test rise -- --nocapture
```

The samples guide calibration only. They end before the deadline and
do not certify a recovery. The full tests use fresh rule contexts
and check motion independently of the calibration score.

Undo by omitting `--rules scenes/body/recover` from the knockdown.
The same input and unchanged neutral servos leave the character down.

## Where recovery is still unreliable

These short calibrations stop **440 ticks after the blow**. They never
count toward the ten full trials. A short run is marked bad if the
chest is below 1.22 m at the end, pelvic pitch is over 0.25 radians
in magnitude, a foot is out of contact at the end, a joint exceeds
0.01 radians or all contacts lose support by over 1 cm after settling.
They do not require two seconds of sustained standing. The episode
test in the repository does.

Each row below describes a Cartesian product. The hit starts at tick
90 and lasts for 15 ticks. All unspecified offsets and turns are zero.
Distance is in metres and the turn about the vertical in radians.

| Pulses in N | Starting Z | Initial yaw | Floor length | Short runs clear |
| --- | --- | --- | --- | --- |
| Every integer from 420 to 620 | 0 | 0 | 14 | 201 / 201 |
| 490, 520 | 0, .85, 1.9, 3, 4.7 | 0, .002, .006, .015, .025, .05, .1, −.03 | 14 | 80 / 80 |
| 580, 535, 610 | .8, 1.6, 2.4, 3.2, 4, 4.7 | −.15, −.075, 0, .03, .05, .08, .105, .15, .18, .2 | 14 | 176 / 180 |
| 450, 520, 610, 470, 540, 560, 505 | 2.5, 4.2, 6.1, 7.8, 9.3 | 0, .05, .1, .15, .2, .26, −.1, −.2 | 34 | 274 / 280 |

**Open in round 4.** The following ten cases all ended back on the ground.
Round 5 added full trials of all ten. They now pass. [Two different
misses](0065-press.md) remain in the new survey.
The 610 N hit at Z 4.7 and yaw 0.2 also had a 0.02051 rad
limit violation on elbow 64. Run from the repository root.

```sh
cargo build --workspace --locked --example rise
WORKERS=4 target/debug/examples/rise <<'EOF'
440 580 z=3.2 turn=0.15
440 610 z=1.6 turn=0.2
440 610 z=4 turn=0.105
440 610 z=4.7 turn=0.2
440 450 z=9.3 turn=-0.2 runway=34
440 610 z=2.5 turn=0.2 runway=34
440 610 z=6.1 turn=0.2 runway=34
440 610 z=7.8 turn=0.26 runway=34
440 610 z=9.3 turn=0.1 runway=34
440 610 z=9.3 turn=0.26 runway=34
EOF
```
