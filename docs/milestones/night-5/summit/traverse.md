# Jump, land and climb in one world

[Watch the continuous take](../films/crest.mp4) · [Watch the isolated climb](../films/incline.mp4) · [Play the course](../../../../scenes/body/summit/traverse/) · [Fifth trial](traverse-r2.txt)

## Play

Press Space or the south gamepad button. Hold W, Up or push the
left stick forward to start climbing once both shoes are planted
and 162 ticks have elapsed since the jump request. Hold forward
through the handoff. A shorter tap can expire. On this landing there
is too little space for a second broad jump. The [takeoff check](../round-3/relay/README.md)
requires both shoes on bank one. The separate gap still supports
successive jumps. Forward may be held before jumping. A and D or sideways stick travel shift the line
of footsteps. Release forward to stop. The input file shows a turn
toward the hiker's left, away from the camera.

The jump and the climb share the 13 parts, the joints, the measured
momentum and the physics solver throughout. The [relay](../../../../scenes/body/summit/traverse/rules/relay.ts)
keeps the motor controllers' memories and clocks separate. The
approach is a standing broad jump. The climb uses a single speed
and faces up the hill. Once it starts, there is no return to jumping.
Running and recovering from a sideways push still have separate
practice courses.

## Reproduce

From the repository root, build and run the physical test. It checks
the committed world against [its builder](../../../../scenes/body/summit/traverse/build.py).
Keep the board test when reproducing the fifth trial on `d3cd5a9`.

```sh
cargo build --locked -p cli --bin eng --example summit
p=docs/milestones/night-5/summit
python3 -B "$p/seams.py"
python3 -B "$p/traverse.py" --jobs 7
python3 -B "$p/traverse.py" --pad --jobs 5
python3 -B "$p/traverse.py" --audit --jobs 6
```

For the pale and striped timber, create the recipes in `target` and
keep the rules from the original course. For the unpainted boards
open the original world instead.

```sh
s=scenes/body/summit/traverse
e=target/debug/eng
d=target/piste/traverse
python3 -B scenes/body/summit/piste.py traverse
"$e" play "$d/game.world" --rules "$s/rules"
"$e" run "$s/game.world" --rules "$s/rules" --inputs "$s/play.log" --ticks 1298 --hashes target/traverse.run
"$e" film "$d/game.world" --rules "$s/rules" --inputs "$s/play.log" --ticks 1298 --size 960x540 --render pbr --out target/traverse --hashes target/traverse.draw
cmp target/traverse.run target/traverse.draw
```

## Round 3, second trial

The revised gait [anticipates the ramp](../round-3/ascent/README.md)
and resists sideways velocity as the last foot comes down. The
[original 40 trials](../round-3/exam/v2/traverse.txt) and [20
controller trials](../round-3/exam/v2/traverse-pad.txt) held.
All 78,425 states repeated. [Another 40](../round-3/exam/v2/traverse-audit.txt)
held on unseen starts, with 52,219 states matching. [The take](../round-3/exam/v2/traverse-film.txt)
matched 1,299 states and averaged 47.5 ms per picture. [The
isolated climb](../round-3/exam/v2/ascent-film.txt) matched 1,045
and averaged 41.8 ms. Both recordings used the PBR mode at 960×540.
The budget is 40 ms per picture.

## Round 2 evidence

[Earlier continuous take](../films/traverse.mp4) · [Earlier isolated climb](../films/ascent.mp4)

The [40 calibration runs](traverse-prefix.txt) reached the slope.
The first 20 requested forward after landing. The other 20 held
forward from tick zero. Each started at a different point with a
different command stream. The distance between the jump and the
step varied by up to 52 mm. The joined controller allowed 38 mm
side steps to steer a line on landing.

*The hiker gets to the top in the film. Why fail it?* The movement
test originally saw at most one board under each shoe. On a slope
the shoe can touch two at once. The leading contact can then
disappear as the foot rocks back. The recorder now gives a bit
per board as well as the first contact. The [split floors](seams.txt)
produced both bits in 160/160 samples. Two asymmetric cases checked
the feet independently. Removing a bit at the wrong time, skipping
a surface and regaining a lost contact all left the old trace
unchanged. All 60 faults failed the new check. All 20 synthetic
controls held.

- [40 complete runs](traverse-r2.txt), 0/40 passed. All stayed
  upright and repeated 52,389 states exactly. The jump and the
  controls for walking alone and jumping alone held. In 30 runs
  the first fault reported by the scorer was at the foot of the
  ramp. In 10 it was at the crest. Each involved a shoe returning
  from two surfaces to just the earlier one. This finding alone
  does not measure a slip distance. Scoring stops at the failure,
  so it cannot certify the stop or the rest of the climb.
- [Joined film](traverse-film.txt), all 1,299 painted states
  identical to unpainted replay. Mean 30.3 ms. Slowest 1,428.5 ms.
- [Ascent film](hill-film.txt), all 1,045 states identical.
  Mean 29.2 ms. Slowest 1,230.4 ms. Both recordings are 960×540.

[0097](../../../decisions/0097-summit.md) is provisional, chosen
unattended. Use the original separate controllers or helm to undo.
No new dependency, service job or action waiting on the director.
