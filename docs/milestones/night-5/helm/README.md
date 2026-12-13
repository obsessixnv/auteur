# A1 · A player steers a free walker

[Film](../films/helm.mp4) · [Test contract](../../../decisions/0092-steering.md) · [Play controls](../../../../scenes/body/helm/play.keys) · [Scoring code](../../../../crates/cli/tests/support/helm_measure.rs)

Run from the root of Auteur. Use W/S to walk forward or back, A/D to
turn and Shift to shorten the stride. Arrows work too. On a controller,
use the left stick for speed and turn, and the west button for the
slower pace. The numbers on the rings are metres. This is a steering
course with no route, opponent or finish line.

```sh
cargo build --locked -p cli --bin eng --example steering
s=scenes/body/helm
target/debug/eng play "$s/game.world" --rules "$s/rules"
```

## Sceptic's objection

*The character could be standing still on a rail, sliding, following a
recording, ignoring half the stick or coasting after I let go.*

On every tick the [test](../../../../crates/cli/tests/helm.rs) checks
the engine's edit log and reads contacts and all twelve driven joints.
Thirteen dynamic parts match the existing 70 kg rig. The only other
body is a flat, fixed floor. The rule can write motor goals, its named
memory and the view. A direct position, velocity, force or joint
change fails. The inputs arrive one tick at a time. A step counts
only with at least 2.5 cm actual clearance and 14 cm signed airborne
travel along the measured heading. Each minute needs a pair of
alternating forward steps. The test measures stops from chest, hips
and both soles. Rests shorter than two seconds still matter for
balance but do not earn a completed stop.

## Current results after independent review

A one-tick change once turned 6.72 cm of forward travel into
22.65 cm. An almost centred throttle cut a turn from 130° to 89°.
A longer check caught [three missed stops](critic/before.txt).
The first attempted fix shortened the preview and moved the problem
to a different input phase. A faster 29-tick cadence and narrower
stance fell at tick 1280 of seed 60200. The current controller
keeps the original rig and cadence and measures how long the key
or stick is held. During calibration I corrected a measurement
that counted part of a new hold as the preceding rest.

- [20/20 five-minute and 20/20 directed runs](critic/judges.txt)
  passed. The [independent summary](critic/summary.txt) matches
  [random](critic/random.txt) and [directed](critic/directed.txt)
  traces for all 407,708 states. Minimum 287 alternating steps in
  five minutes. Maximum settled drift 4.335 cm. One sole accumulated
  5.714 m of small shifts over five minutes. [Source digests](critic/judges.sha).
- [Additional inputs](critic/check.txt) passed 402/402 stopped holds.
  Forty tap pairs differed by no more than 2.51 mm or 0.341°.
  Twenty small throttle changes kept 99.22–100.57% of the turn.
  On [twenty longer holds](critic/release.txt) the walker travelled
  35.70–38.24 cm at normal pace after release, or 15.51–17.05 cm
  when moving slowly. Releasing a turn took 21.63–22.19° to stop.
  This delay remains noticeable.
- [Inputs and framing](critic/inputs.txt) passed all 68 release
  probes and 20 each for cameras, reversals, mixed controls and
  half deflection. Half deflection yielded 49.14–56.13% travel
  and 49.69–50.59% turn. The fixed camera again matched all 1,801
  states. [The new window recording and films](critic/film.txt)
  also matched. Mean PNG times were 29.4 and 20.7 ms at 960×540.
  The two 30-second films are byte-identical.
- Reproduce the original checks below and add
  `python3 -B docs/milestones/night-5/helm/critic/check.py` and
  `python3 -B docs/milestones/night-5/helm/critic/release.py`.

## Original results at 3f0f77b

[Judge output](judges.txt) · [Sources](judges.sha) · [Replay comparison](summary.txt) · [Random traces](random.txt) · [Directed traces](directed.txt)

- 20/20 five-minute runs, with 3,676 control changes and 1,257
  combined holds. Lowest chest 1.2215 m, worst vertical component
  0.9972, no unsupported tick and maximum drive fraction 0.99.
  At least 282 alternating landings per run. Of 8,484 settled
  ticks, the peak speed was 0.11922 m/s and the largest drift
  was 4.918 cm. The 5 cm limit has only 0.82 mm of headroom.
  Worst accumulated sole movement during contact reached 6.407 m
  on one foot in five minutes. It measures the sum of small shifts
  in both directions. The largest per-foot mean was 0.482 mm per
  contact tick. The soles still creep.
- 20/20 separate directed runs. Normal travel in the first five
  seconds was 1.446–1.451 m including initial stance. Slow travel
  was 0.710–0.800 m. The smallest measured ratio was 1.81. The turns
  covered 83.46–103.84° left or right. Minimum forward and backward
  travel after the turn was 1.315 m and 1.206 m. All 100 releases
  passed with both feet down. This is a cautious walk.
- The [controller tests](controller.txt) cover all 65,536 axis values
  and replay synthetic Linux and Windows button and stick changes.
  The first coverage check found a random stream without a neutral
  sample in the middle. It now forces a release and restores the
  previous combination as well as checking the final release.
  No physical gamepad or Windows machine was used in this run.
- [Named inputs](pad.txt) reproduce the same movement with keys and a
  fully deflected stick. All 20 sign changes and all 20 mixed sequences
  agreed over 3,220 and 6,852 states. Across 20 more paired trials
  half deflection produced 49.18–50.73% of travel and 49.82–50.63%
  of rotation at full deflection.
- [Camera](view.txt) stayed within its limits over 20 additional
  steering inputs and the demo. Minimum vertical margin at 640×360
  was 32.61 pixels. The projection samples body centres, helmet and
  shoe corners. They cannot establish visibility through scenery.
- The [window](window.txt), both [film runs](film.txt), direct play
  without graphics, the recording and a fixed camera gave the same
  1,801 state hashes. The 960×540 PNG pairs and the two MP4s matched
  byte for byte. The mean film times were 47.0 and 42.0 ms on the
  RTX 3060 with other tests running. Both missed the existing 40 ms
  budget. The film is encoded at 60 fps. That is not a measurement
  of sustained display speed.

The [previous walking and carrying tests](legacy.txt) passed all
six cases, including fractional offsets of the box and floor.

## Failures kept for inspection

[Attempt one](attempt-1.txt) passed 19/20 random and 20/20 directed
cases. Seed 50103 reversed for only 22 ticks. Releasing before a
step decision still booked the entire 23 cm reversal. At tick 7670
the chest was moving at 0.15075 m/s against the 0.15 m/s cap.
[Recover the earlier code](attempt-1.diff) in a separate directory
with [first.py](first.py). The [replay](first.txt) checks the [original files](attempt-1.sha)
and the old state trace before measuring the speed.

The new controller uses 30% of a step for a released tap.
The worst speed after settling on that seed fell to 0.11101 m/s.
The separate [release probes](stops.txt) cover all 34 phases in
both directions with different durations and origins. Full-size
taps held 65/68 in calibration. The final controller held 68/68.
The latest reading at or above 0.15 m/s was at 118 ticks. The
settling allowance remains 120 ticks.

A second fault affected quick sign changes. All 20 stick traces
disagreed with the equivalent key trace at the reversal. The
controller now remembers the sign it last saw even when a stick
changes direction between polls. There are no mismatches in the
new traces.

## Reproduce

Run the scripts from the checkout. The commands below put fresh logs
in `target`. The two independent input generators use the same seeds.
The CLI reads a new world and text log on each run. Its digest covers
the little-endian state hash of every tick, including the initial
state. The Rust judge supplies controls directly.

```sh
h=docs/milestones/night-5/helm
d=target/helm-check
mkdir -p "$d"
AUTEUR_HELM_JOBS=8 cargo test --locked -p cli --test helm -- --nocapture --test-threads=1 > "$d/judges.txt" 2>&1
HELM_RUN="$d/route" python3 -B "$h/streams.py" --directed --jobs 4 > "$d/directed.txt"
HELM_RUN="$d/random" python3 -B "$h/streams.py" --jobs 7 > "$d/random.txt"
python3 -B "$h/summary.py" "$d"
python3 -B "$h/first.py"
python3 -B "$h/stops.py"
python3 -B "$h/view.py"
python3 -B "$h/pad.py"
cargo test --locked -p cli --bin eng -- --nocapture
AUTEUR_RACK_JOBS=6 cargo test --locked -p cli --test trail --test haul -- --nocapture --test-threads=1

s=scenes/body/helm
e=target/debug/eng
"$e" play "$s/game.world" --rules "$s/rules" --inputs "$s/walk.log" --pad off --size 960x540 --for 1800 --record "$d/window.log"
"$e" run "$s/game.world" --rules "$s/rules" --inputs "$d/window.log" --ticks 1800 --hashes "$d/replay.hashes"
for v in a b
do
  "$e" film "$s/game.world" --rules "$s/rules" --inputs "$s/walk.log" --out "$d/$v" --size 960x540 --ticks 1800 --hashes "$d/$v.hashes"
  cmp "$d/$v.hashes" "$d/replay.hashes"
done
diff -qr "$d/a" "$d/b"
```

Decision [0092](../../../decisions/0092-steering.md) is provisional,
chosen unattended. Undo live steering by loading the authored trail
instead and keeping its `trek` rules. No new dependency or generator job.
No director action needed for the steering tests.
