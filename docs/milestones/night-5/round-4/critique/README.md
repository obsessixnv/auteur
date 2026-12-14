# What the fourth critic found

A fresh process reviewed `c7860a5..8bae425`. It reproduced the
[966 measurements](audit.txt) for A2. The better slide numbers still
come at the price of falls. None of the five changes is a pass.

## B4 · The weakest claim

The colour and detail [scores](audit.txt) stand at 83.77 from images
and 82.64 with the written review. An empty set beat eight individual
objects. All 600 pairs changed, at least 6.2396% each. The binoculars
and goggles still read rather alike. The cheese shows too much weave.

*Would the objects actually stay put?* The originals proved that each
model can be fitted and dropped. [Twenty fresh drops](drops.py) per
selected model expose three failures using exactly the original
limits. The script exits with an error. [Full results](drops.txt)
include every late tick.

| Check | Held | States matching a plain box |
| --- | ---: | ---: |
| One prop per scene, 4 models | 77/80 | 14,480/14,480 |
| Twenty spaced props per scene, 30 models | 591/600 | 5,430/5,430 |

Across 123,080 observations, 167 of 41,480 rest ticks missed.
[Position check](positions.txt) shows that the rope at seed 99929
moved another 3.84 mm after tick 120. It last exceeded a limit at
136. The snowshoe at 99916 last exceeded one at 121.

A different failure occurs at 99928. The snowshoe's pose and
hash stay fixed after tick 57. At [tick 600](snowshoe-observed.txt)
it still reports 0.0260 m/s and 0.1443 rad/s, above 0.01 and 0.05.
The gap and slide judges see positions. Both pass. This is consistent
with retained velocity while asleep, though this trace alone cannot
identify the cause. The independent measurement still fails. Keep
both issues open. The kit's appearance and collision dimensions
passed. Immediate rest after arbitrary drops did not.

## D3 · Reusing a standing gesture on a bench

[Watch seed 98450](../../films/wave-seated.mp4) · [Film check](film.txt)

*Can Mara use the same wave from the bench?* In the unmodified
game, the critic [lost contact](wave.txt) on 20/20 waves, by up to
34.17 mm for up to 19 ticks in a row. The thigh contacts stayed.
The [new regression](standing.py) requires all four positive support
impulses on every tick, the original speed and motor limits, loads in
every rolling second, at least two complete strokes high above the
shoulder or 30 ticks of sustained pointing. The 20 starts vary the
actor position, bench height and offset, and time to the next cue.
Each includes one quiet control and both gestures.

| Rule on those 68,844 states | All conditions held |
| --- | ---: |
| [Original](bench-old.txt) | 20/60 |
| [Start from the seated arm](wave1.diff) · [log](bench-1.txt) | 29/60 |
| [Counter the forearm](wave2.diff) · [log](bench-2.txt) | 39/60 |
| [Smooth the lift](wave3.diff) · [log](bench-3.txt) | 46/60 |
| [Shorten the shoulder arc](wave4.diff) · [log](bench-4.txt) | 56/60 |

The last version keeps both feet in contact on all 60. All 20 waves
have three full strokes. All 20 points and all 20 quiet controls
pass. Four waves remain **failed**. Foot 32 has zero load for 2, 1,
9 and 14 ticks respectively in seeds 98443, 98444, 98445 and 98450.
The maximum gap on the last one is only 0.2705 mm. There is no
visible warning in the film. The [observer](support.txt) catches it.
That was the fifth failing result including the original. The
[adjustment](adjusted.sha) applies only to these two named clips in
this game. A seated performance authored separately can use the full
range of its own keys. See [0108](../../../../decisions/0108-seated.md).
The [older tests](controls.txt) cover the standing wave, point,
sit, release, long hold, changed final keys and an authored seated gesture.

## C4 · New views of the same fleet

The critic reused the original geometry, then changed the camera
seed to 68559. All 600 frames changed while the states still matched.
The [new tour](course.txt) averaged 8.852 ms at 1920×1080 with a
9.625 ms 95th percentile, 13.391 ms worst and no late frames.
The [twenty cuts](cuts.txt) compared each crown with an empty sky
and a full detail control. All 3,120 crowns changed at least 80/81
pixels, with mean absolute channel error under 0.237 out of 255
against full detail over the frame. The warm figure measures the
judge renderer. It excludes launch and encoding time. The critic
verified the recorded timings and hashes of the other modes.

I repeated these views while the actor, watchdog and compiler shared
the machine. The [loaded run](loaded.txt) **failed** with a 20.326 ms
95th percentile and 49 late frames. Once those jobs finished,
[two](quiet-1.txt) [repeats](quiet-2.txt) took 7.476 and 7.447 ms on
average with no late frames. All 1,800 rechecked image digests, state
hashes and detail counts matched the critic. The [short captures](capture.txt)
also go over their separate 40 ms budget at startup. The steady 60 fps
claim applies to a dedicated run. Scheduling enough parallel work on
this machine can still break it.

## E3 · How far a receipt goes

A [separate replay](witness.txt) reproduced all 8,822 Linux states,
including the digest of the sequence. Both older Windows logs agree
on all 22 end states and outcomes. The reader refused both as
evidence of a file and state digest. See [the paired run](../portable/).

## Reproduce

Run from the root with a fresh directory under `target`. The two
regressions at the end intentionally return failure. Run them
individually. To reproduce an older rule use the listed diff against
`8bae425`, with zero lines of context. The workspace summary for
the start of the review is [here](../workspace.txt).

```sh
cargo build --locked --offline --release -p cli --bin eng --example regatta
cargo build --locked --offline -p cli --example gesture
export ENG="$PWD/target/release/eng" OBSERVER="$PWD/target/debug/examples/gesture"
export JOBS=6 PYTHONDONTWRITEBYTECODE=1
v=docs/milestones/night-5/round-4/critique
u=target/fourth-critic
mkdir "$u"
cp "$ENG" "$u/eng"
python3 "$v/witness.py" "$u"
python3 scenes/look/regatta/build.py --out "$u/regatta"
python3 "$v/course.py" "$u"
target/release/examples/regatta "$u/course" >"$u/course.txt"
"$ENG" run "$u/course/fleet.world" --ticks 600 --hashes "$u/fleet.hashes"
python3 "$v/audit.py" "$u"
python3 "$v/cuts.py" "$u"
python3 "$v/film.py" "$u/scene"
python3 "$v/drops.py" "$u/props"
python3 "$v/standing.py" "$u/bench"
```
