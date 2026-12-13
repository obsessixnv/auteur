# First Lift · an eleven-second scene

[Watch with sound](../films/first-lift.mp4) · [Timeline](../../../../scenes/body/post/intro.timeline)
· [Spoken lines in text](../../../../scenes/body/post/intro.strings) · [Author guide](../../../game-author.md#directing-a-scene-from-a-text-file)

[![The hiker raises a hand to the first gondola](wave.png)](../films/first-lift.mp4)

The first car is always empty. A worker crosses the platform, looks
up and waves towards it. Two bells answer the last question. The
questions and answers are subtitled. There is no recorded voice.
All motion of the worker comes from the game rule driving twelve
limited joints. The car is stationary. Three moving shots and two
fixed shots frame one continuous simulation.

## What counted

*Could the right words appear over an actor who never responds?*
The [physical test](../../../../crates/cli/tests/direction.rs) records
all 12 torques on each tick, forbids body edits and checks actual joint
errors, torso height, gaze, wrist and final pelvis position. It compares
the joints with the steering rig. Move the mark to either side, put the
target above or below the visor and vary when the gesture starts.

| Measurement on 20 different instructions | Required | Observed |
| --- | ---: | ---: |
| Worst distance from the mark from tick 330 through 660 | ≤25 cm | 6.69 cm |
| Lowest torso and minimum upright component | >1 m and >0.80 | 1.223 m and 0.9986 |
| Pitch in the requested direction and worst pitch error | >0.10 and <0.10 rad | 0.178 and 0.034 rad |
| Wrist lift relative to torso and worst return error | ≥35 cm and ≤10 cm | 118.2 cm and 0.7 cm |
| Highest fraction of motor limit | ≤1 | 0.9900 |
| Joint verdicts with a reading on every tick | 240 | 240 |

[20/20 passed](direction.txt). An independent [framing test](framing.py)
varied the time and position around the painted mark in twenty takes.
Every take kept the head and raised glove inside the frame and the
walking boots clear of the subtitle strip. The visor pointed at the
car within 0.03871 rad against 0.05 over 240 ticks per take. These are
projections and measured angles. I inspected the actual [pictures and
composition](look/report.md) too. Readability is best at 16:9. The
current font covers printable ASCII. Very large controls can leave no
free space for the subtitles.

The [first wave](wave-before.txt) reversed four times but crossed the
outer quarters only twice, short of four. It failed even though both
[continuous renders](original.txt), [film seeks](original-film.txt)
and [play seeks](original-window.txt) agreed. I retained both criteria
and [changed the shoulder phase and hand return](wave-change.txt).
[Calibration](motion-study.txt) included wider swings. Candidate 9
gave six crossings but pulled the gaze off target by 0.07087 rad.
Candidate 1 held gaze and both gesture checks. The final take covers
104.27 logical pixels, four full strokes and six crossings. All
[20 varied takes](framing.txt) held both tests.

## Can playback actually start in the middle?

Starting playback at an arbitrary tick replays all earlier input
silently. It reconstructs the solver and active actions, then samples
each cue at the requested tick. The motion of a running character and
a sound already in progress are both preserved. This costs linear time.
A two-minute cold seek still has two minutes of simulation to compute.

| Test | Output |
| --- | --- |
| [Parser, renderer, mixer and CLI](suite.txt) | 36 tests passed. 20 seeded timelines matched 2,098 evaluations. 20 runs kept 352 selected frames and the state hashes of the runs without presentation. |
| [Ordinary play regression](window-regression.txt) | All three play tests passed, including host and guest windows. |
| [Full captures](film.txt) | All 661 PNG pairs, both audio tracks, both MP4s and both sets of traces and hashes matched. RTX 3060, 1280 × 720, means 35.9 and 31.3 ms. Cold peaks 1,212 and 1,260 ms, rounded. |
| [Twenty fresh film processes](film-seeks.txt) | 253 pictures and corresponding PCM intervals matched exactly. Slowest prefix replay 891.298 ms. |
| [Twenty fresh play windows and one full run](play-seeks.txt) | 20/20 matched the same 253 trace rows. Every input recording replayed from zero without the timeline to the same physics hashes. Slowest prefix replay 857.683 ms. |
| [Guide example](guide.txt) | Refused absent and empty rules. All 181 rows at ticks 400 through 580 matched. |

Window tests used a local null audio device. I checked the actual
film mix independently, including alignment and content of all
528,800 stereo sample frames against the three original starts.
The WAV is exact. The MP4 uses lossy AAC. The caption and gesture are
visible together at tick 424. A seek from 540 starts on the second
bell and includes the tail of the first.

## Reproduce

Use the repository root, an unused output path under `target`, an
available window and graphics device, FFmpeg and the TypeScript compiler.
The [verification script](verify.py) opens 21 windows in succession.
Each short process has a 90-second deadline. Prefix replay timing comes
from inside the engine.

```sh
cargo build --locked -p cli --bin eng
cargo test --locked --workspace --lib -- timeline:: subtitle --nocapture
cargo test --locked -p cli --bin eng --test timeline --test direction --test play -- --nocapture
python3 -B docs/milestones/night-5/timeline/framing.py
python3 -B docs/milestones/night-5/timeline/verify.py target/first-lift
python3 -B scenes/body/post/framing.py target/first-lift/film-a/take.tsv
```

The example [build script](../../../../scenes/body/post/build.py) regenerated
all 28 outputs exactly from local code, including [two original sounds](../../../../scenes/body/post/music.py).
A scratch preview initially lacked its sibling audio. Loading the
complete scene fixed it. The [first test build](build-attempt.txt)
also used an integration-only Cargo environment variable in a unit
test. Its scratch directory is now relative to the crate manifest.

[0095](../../../decisions/0095-story-time.md) is provisional, chosen
unattended. Omit `--timeline` to use the original game view, controls
and rules. No new dependency or service call. No director action needed.

## After independent review

*Could the visor be pointed well to one side?* Yes. On all 20
[original marks](../round-1/gaze-before.txt), the vertical component
passed while the full angle failed. The worst miss was 0.461 rad.
Waiting for the next turn held [13/20](../round-1/gaze-turn.txt).
A [hip adjustment](../round-1/gaze-hips.txt) held 14/20 and risked
foot skid. I removed it and let the existing limited drives turn
toward the point during the footstep preview.

The [separate angle calculation](../round-1/gaze-after.txt) now
passes 20/20 with a worst error of 0.07054 rad across 2,820
readings. The [automated test](../round-1/direction.txt) checks
both angles on every trial. The largest pelvis error was 6.37 cm.
The First Lift film's 661 state hashes and camera and body traces
were unchanged. The [20 framing trials](../round-1/gaze-framing.txt)
still pass the tighter 0.05 rad limit for this shot.
