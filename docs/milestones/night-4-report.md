# Night 4

| Mission | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| A · A character that moves like a body | Passed | Passed | Passed | Passed | Passed |
| B · Three playable game prototypes | Passed | Passed | Passed | Passed | Passed |
| C · Make it look like a game | Passed | Passed | Passed | Passed | Passed |
| D · From one sentence to a playable game | Passed | Passed | Passed | Passed | Passed |
| E · No red left | Passed | Passed | Passed | Passed | Passed |

**D5 has two readings.** The original [one-author trial](../decisions/0070-unseen.md) passed.
The extra [first two launches test](../decisions/0086-first-launches.md)
**failed**. Eight of ten new rooms showed both outcomes immediately.
A bridge shortcut and double-counted missed notes leave at most six
credible first attempts. See [the stricter count](night-4-authors/strict/README.md).

Started on 13 December 2026 on `night/4`, from `night/3` at `f06d633`.
The original cutoff of 09:00 Europe/Prague, 08:00 UTC, is a checkpoint after the director asked to keep going. Game traffic stays on this machine. Only the working branch goes to the existing Git remote.
Each round takes the lowest unfinished rung of A through E in that order.
A fresh critic then tests that round's changes. A pass requires evidence
and an answer to the sceptic's objection.

## Missions and rungs

### A. A character that moves like a body

Every motor has a force limit that a person of that size could produce. No rule sets a pose or moves a body part directly.

- **A1.** Stands for 30 seconds and recovers from a sideways push of 100 newtons for a quarter second.
- **A2.** Walks 10 metres on flat ground at 1 metre per second or faster and stops within half a metre of a target.
- **A3.** Turns and walks to five targets in a row, on a floor with a 10 degree slope and a 15 centimetre step.
- **A4.** Falls when hit hard, and gets back up unaided within 10 seconds, ten times out of ten.
- **A5.** Picks up a 5 kilogram box, carries it 10 metres and puts it on a table. Then two characters carry one 20 kilogram object 10 metres together.

### B. Three playable game prototypes for the director to choose from

Each is a co-op physics comedy game for two to four players, built only on the author API, and different in its main action from the other two and from every existing game in `games/`. Use Mission A's character in the prototypes as soon as rung A2 passes.

- **B1.** Each has one level, a win and a loss, and plays in a window with keyboard and controller.
- **B2.** Each plays with four players over local sockets on this machine, with all clients ending on the host's outcome.
- **B3.** Each has three levels of rising difficulty, sound, a menu, and a readable interface.
- **B4.** Each has a scripted player that can finish every level and one that fails, run 100 times, with the win rate reported.
- **B5.** Each has a 30 second highlight film cut by the engine, and a one-page pitch covering the idea in one sentence, why it is funny, and what it needs from the engine that is missing.

### C. Make it look like a game

The same world and inputs must still give identical pictures twice on this machine.

- **C1.** Shadows, and materials with colour and roughness set in the world file.
- **C2.** A sky, ambient light, and a stylised look defined in one place and applied to every world.
- **C3.** Skinned meshes, with a low-polygon humanoid made in code, bound to Mission A's character, with no gaps at the joints.
- **C4.** Particles and simple effects a rule can ask for, including dust on landing and sparks on impact.
- **C5.** 1920 by 1080 at 60 frames per second on this machine with 500 moving bodies and four characters, with the frame time reported.

### D. From one sentence to a playable game

Write ten one-sentence game briefs of different kinds. For each, start a fresh agent process that has only `docs/game-author.md` and the MCP server.

- **D1.** Three of ten produce a game that runs and can be won and lost.
- **D2.** Six of ten do.
- **D3.** Nine of ten do, and the median time from brief to first playable is reported.
- **D4.** Every place an agent stumbled is fixed in the guide or the API, and the ten are run again from scratch.
- **D5.** Ten new briefs, never seen before, reach nine of ten on the first run.

### E. No red left

- **E1.** Fix the failing three-client test at 100 milliseconds each way without loosening it.
- **E2.** Fix the two Windows process timeouts.
- **E3.** Every claim marked passed in the night 3 report is re-run by the critic. List any that do not reproduce.
- **E4.** Twenty more deliberate breaks across the whole engine. Every break is caught by a test by the end.
- **E5.** A one-hour soak with four clients, random inputs, joins and leaves, with no crash, no stuck session and memory use reported at the start and end.

## Round 1

### A1 · Passed on attempt 5

[30 s film](night-4-films/brace.mp4) · [world](../../scenes/body/brace.world) · [rule](../../scenes/body/balance/brace.ts) · [test](../../crates/cli/tests/brace.rs)

**Sceptic.** A bolted figure, a pose reset, an absent shove or a final
upright frame could all fake recovery. The test checks a free 70 kg
articulation under gravity. It allows only motor goals, checks all twelve
caps and all sixteen judge traces, and measures both signs of the load
from separate starts. Both soles must stay in contact for all 1,800 ticks.
Removing the motors makes it collapse. The push begins at 10 s.

```text
cargo test --locked --workspace --test motor --test m1 --no-fail-fast -- --nocapture
5 passed (M1), 3 passed (motor)
5, 25, 70 kg, 15 ticks at 100 N, momentum 24.99999, 25.00003, 25.00003 N s
equal and opposite, peak 5.9400/6 Nm, target 1.1 got 1.1002 rad

cargo test --locked --workspace --test brace -- --nocapture
signed load 1, 70 kg, 1800 ticks, lowest 1.2786 m up 0.99861, peak 0.02572 m at 618, residual 0.00580 speed 0.00751, sole drift 0.00710 m floor ticks [1800, 1800]
signed load -1, 70 kg, 1800 ticks, lowest 1.2786 m up 0.99859, peak 0.02278 m at 618, residual 0.00411 speed 0.00773, sole drift 0.00468 m floor ticks [1800, 1800]
pass foot_sliding 71: worst 0.0496 m/s at tick 622, tolerance 0.05 m/s, measured at 1799 of 1800 ticks
unpowered control, lowest chest 0.6952 by tick 43
test result: ok. 1 passed

eng film scenes/body/brace.world --rules scenes/body/balance --inputs scenes/body/push.log --ticks 1800 --out target/night4/brace-film --size 720x480
1801 pictures, mean 13.5 ms and worst 634.8 ms each
ok tick 1800 hash 427338661e3ee030
```

The force calibration initially gave 31.67 N·s on 5 kg. The first
tick now reads the calculated mass. Trial 1 fell before the push.
After contact relaxation and centring the ankle, trial 2 stayed up but
slid at 0.0702 m/s. A broader stance reduced that to 0.0563 in trial 3.
Trial 4 passed sliding but heavier shoes drifted 42 mm. Trial 5 used
the original 1.2 kg shoes, 38 cm stance and a softer, more damped waist.
The 0.0004 m/s sliding margin is small. This is a fixed standing stance.

[0037](../decisions/0037-motor.md) is provisional, chosen unattended.
Undo by using the earlier standing scene without the new mass, load or
motor fields. The torque caps are adult-scale design assumptions.

### B1 · Passed

[Controls and commands](../../fixtures/PARTY.md) · [Sundae Relay](night-4-films/b1-sundae.mp4) · [Piggy Airlines](night-4-films/b1-piggy.mp4) · [Tub Club](night-4-films/b1-tub.mp4)

**Sceptic.** A second player might be decorative. Remove one seat in turn
from every team of two, three and four. All 27 incomplete teams lost.
Reversing the controls also lost all three games. The [checks](../../crates/cli/tests/party.rs)
require actual pan and cup contacts with two different flight heights,
wing roll in both directions and stacked cargo contacts, or four bubbles
physically reaching the drain. The first scoop rolled into the next
obstacle. Syrup now damps its roll only while touching a pan.

```text
cargo test --locked --workspace --bin eng --test party --no-fail-fast -- --nocapture
test result: ok. 7 passed (includes the gamepad and keyboard traces)
sundae Team(4) won 458 after 474 ticks
piggy Team(4) won 100 after 752 ticks
tub Team(4) won 454 after 178 ticks
test result: ok. 3 passed (45 game runs, 12 wins and 33 losses)

python3 games/play_party.py
sundae shared outcome won 458   ok tick 520 hash 88bda17930c59dd9
sundae idle   outcome lost 0    ok tick 180 hash 09dbb6b921311cbd
piggy shared  outcome won 100   ok tick 780 hash 68c9c9e92ea22888
piggy idle    outcome lost 0    ok tick 200 hash c7c9f1cc1522b9da
tub shared    outcome won 454   ok tick 650 hash 3632273881c2c07d
tub idle      outcome lost 0    ok tick 650 hash d42fc7f5a343c2aa
replay matched (6/6)
```

All six real windows played recorded inputs. The [controller check](../../crates/cli/tests/support/party_controls.rs)
reconstructs every input frame with key names and synthetic joystick events
through the production decoder. A person holding a physical pad has yet to
test these. A2 is pending.

[0038](../decisions/0038-party.md) is provisional, chosen unattended.
Undo by removing the three games and their shared helper. Only test code
in the CLI references the prototypes.

### C1 · Passed

[Film](night-4-films/materials.mp4) · [world](../../scenes/materials.world) · [test](../../crates/render/tests/render.rs)

**Sceptic.** A painted dark patch could pass as a shadow. A field in a
file could have no effect. Move the ball and test two separate areas of
grey ground below it. Change only roughness, measure the specular
highlight, and restore the material. Require every pixel back. The
first reflectance setting washed out the pink and model tests and left
951 of 1,500 required red pixels. Reduced reflectance, kept the checks.
A film inspection also caught partially obscured numbers. The labels now
sit clear of the fronts of the plinths.

```text
cargo test --workspace --locked --test render --test film --test store --no-fail-fast -- --test-threads=1 --nocapture
red pixels 3583, changed 2091, green channel peak difference 128
ground pixels lightened 1398 darkened 1398
5 film, 9 render and 19 store tests passed

eng film scenes/materials.world --ticks 160 --out target/night4/mat-a --size 960x540 --hashes target/night4/mat-a.hashes
161 pictures, mean 19.6 ms and worst 669.0 ms each
ok tick 160 hash bd8699a94d2f5281
repeat in mat-b, cmp on the state traces and all PNG files
161 PNGs identical. SHA256 5a2b360c1d6c73fc401dcc907e2e1aeee1977fb80ed33fd03a0f9f3ef8589d33
```

[0039](../decisions/0039-lit-materials.md) is provisional, chosen
unattended. Undo by turning off shadow maps and returning matte materials
from the shared style module.

### D1 · Passed

[Ten games, controls, films, timing and transcripts](night-4-authors/first/README.md).
Ten fresh authors each received [one sentence](night-4-authors/first-briefs.txt),
the same guide, an empty game directory and the stdio MCP service.
Their working directories were separate. Instructions enforced the
boundary on a shared filesystem. No author received a template or feedback.
All ten games cleared the first threshold of three. Guide gaps remain
recorded with each game for D4.

**Sceptic.** Two replies could come from different versions, a hidden
control, a clock that always wins or a second player with nothing to do.
Reject edits and mismatched recordings. Rebuild the earliest pair from
the transcript and replay the final submissions too. Check the rules
against each brief, inspect the films, then remove each player's input in
turn. That eliminated every win. Run both outcomes through actual windows
using recorded controls and replay each capture independently. This tests
the play path. A person has yet to judge how the controls feel.

```text
cd docs/milestones/night-4-authors
python3 -B check_score.py
one outcome rejected
failed exits rejected
different versions rejected
swapped recording rejected
python3 -B score.py first
first 10/10 cold replay pairs
Median time to both outcomes 230.66 s
python3 -B bindings.py first
first 03 ahead+brake+port+starboard without each player in order lost,unfinished
python3 -B films.py first      (run by submission)
first 09 1142 frames, 1112 distinct, state matched at 1111
python3 -B windows.py first    (run by submission)
first 09 won 1111 12 5791cfdae5e3cae5 capture matched same as authored
first 09 lost 289 1 8a8ed4ea6cf319e4 capture matched same as authored
20/20 window captures matched the authored hash
```

[0040](../decisions/0040-author-trial.md) is provisional, chosen
unattended. Undo by removing the timing relay and launching MCP directly.

### E1 · Failed after five attempts

**Sceptic.** A repeat packet could look like another collision. Count
only contacts between moving bodies beginning in the host physics.
Kept the original test, peer motion, scene, clocks, loss, seeds, collision
finder and thresholds. Added independent tests for stretched taps during
jitter and lost taps during joining. The network still needs work.

[Output for all five attempts](night-4-join.txt). A four-sample startup
fixed a doubled tap but yielded three collisions. Sending on every frame
from launch lost coverage before the middle client left. A six-sample
backlog produced five events at 100 ms but missed the shove limit by
0.304 m. Retaining one held sample plus changes preserved taps and both
control runs. A four-sample backlog broke the 200 ms shove limit and
still missed the 100 ms contact minimum. Kept attempt four, with the
100 ms failure visible. No further attempt this round.

```text
cargo test --locked --workspace --test jitter --test m5 --test traffic --test link --no-fail-fast -- --nocapture
extra 3, used [7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18], tap lasted 1 tick(s)
lag 6, first press consumed at 10
100 ms: repeat identical, 900 hashes equal with hostile peer, 762 messages refused
the session should have collisions: [Event { tick: 1, body1: 20, body2: 21 }, Event { tick: 262, body1: 11, body2: 13 }, Event { tick: 718, body1: 11, body2: 12 }]
test result: FAILED. 6 passed; 1 failed
```

| Lag | Other m | Own m | Near m | Shoved m | Contacts |
| --- | ---: | ---: | ---: | ---: | ---: |
| 40 ms | 0.02516 | 0.00656 | 0.21808 | 0.32312 | 5 |
| 100 ms | 0.01832 | 0.04157 | 0.49549 | 0.58642 | 3 |
| 200 ms | 0.02104 | 0.03524 | 0.93759 | 0.76142 | 4 |

[0041](../decisions/0041-input-admission.md) is provisional, chosen
unattended. Undo by restoring the client, host and queue from `cbea235`.

### Round 1 replay follow-up

**Sceptic.** Passing the standing checks on all three systems hid two
different final states. In [the first hosted run](https://github.com/obsessixnv/auteur/actions/runs/49044730448)
macOS differed for the rightward push and Windows for the leftward push.
Five cold Linux runs agreed. Changing only the angle library diverged at
tick 30. Moved the servo spring calculation to Bevy's portable angle path,
kept the same torque and judge limits, and refreshed the [film](night-4-films/brace.mp4).
The earlier numerical results above describe the original trial.

```text
cargo test --workspace --locked --test brace --test motor --test party --no-fail-fast -- --nocapture
7 passed
right 1800 22a4d20da334f4d5, left 1800 848717009ad179cf
pass foot_sliding 71: worst 0.0479 m/s at tick 623, tolerance 0.05 m/s, measured at 1799 of 1800 ticks
eng film, same A1 command, 1801 pictures, mean 15.8 ms
ok tick 1800 hash 22a4d20da334f4d5
```

All 1,801 tick hashes for each direction now match locally under the
system, widened and libm angle routines. The CI comparison detected a
deliberate edit to tick 50 in a disposable copy. [The hosted check](https://github.com/obsessixnv/auteur/actions/runs/49049116560)
now agrees on Linux, macOS and Windows after the critic's fixes below.
`python3 -B scenes/compare_scale.py --brace target/night4/ci/49049116560`
reported all 1,801 hashes matching on both pushes. Both traces also
matched the local run byte for byte. [0042](../decisions/0042-motor-math.md) is provisional, chosen
unattended. Undo by restoring the motor adapter and joint setup from
`474196b` and keeping the cross-system check.

### Round 1 independent review

A fresh critic examined only `174b98f..474196b` and tested the round's
binary on disposable worlds. It ranked A1 the weakest claimed pass and
confirmed the failure in E1's logs. Four findings, all addressed before
starting round 2.

1. A free 22 kg body loaded at tick 600 got 23.33384 N·s. The first
   tick after sleep had no effect. Wake the island before the solve.
   The same probe now gives 24.99997 N·s at both tick 0 and tick 600.
2. The first two impulses of a nominal 6 N·m hinge gave 5.93997 and
   6.03897 N·m at one substep. Keep the motor out of the uncapped warm
   start. [Momentum checks](../../crates/cli/tests/motor.rs) now cover
   every resolution, reversals, sleeping bodies and resolution changes.
3. **The neutral servos also stand.** The active waist adjustment changes
   the peak by less than 0.2 mm. The motors and stance do most of the
   work. Added this comparison alongside the unpowered fall. Refreshed
   [the standing film](night-4-films/brace.mp4) and [the powered wing](night-4-films/b1-piggy.mp4).
4. The window verifier could accept a replay of a different window
   state. It now also requires the recorded MCP hash. Added a negative
   control with a fabricated matching pair.

```text
cargo test --workspace --locked --test motor --test brace -- --nocapture --test-threads=1
before: 1 substeps tick 1 body 1 torque 6.038971
before: 5 kg, 1 substeps after 1 ticks of the delayed load gave 0 N s
after: peak 5.94081/6 Nm measured from momentum at 1..48 substeps, both signs
22 kg, 48 substeps, after 600 idle ticks 24.99997 N s
peak right/left, neutral 0.02566/0.02319 m, with feedback 0.02559/0.02301 m
right 1800 e0a063cf658ffa1a, left 1800 46f76fab2b3931b1
2 standing and 6 motor tests passed
eng play games/piggy/game.world --rules games/piggy/rules --inputs games/piggy/shared.log --for 780
outcome won 100
ok tick 780 hash 4f566da2858b1c54 (also in the capture replay and the film)
python3 -B docs/milestones/night-4-authors/check_score.py
window and replay agreeing on the wrong hash rejected
```

[0042](../decisions/0042-motor-math.md) and [0040](../decisions/0040-author-trial.md)
record the corrections. Undoing the early wake, motor warm-start guard
or window hash comparison reproduces the respective regression.

```text
python3 -B docs/milestones/night-4-authors/windows.py first
20/20 window outcomes reproduced with the stricter test
first 10 lost 150 0 6c7f2fe432011975 capture matched same as authored
```

## Round 2

### A2 · Passed on the fifth full walk

[Watch the walk and stop](night-4-films/walk.mp4) or compare
[the first fall](night-4-films/a2-stumble.mp4). The fall and the
original PNG check below used the C1 view at `8082222`. The linked
successful walk was filmed again with the C2 sky at `82514b4`.
From rest, including
the preparatory crouch, the pelvis covered ten metres in 8.73 s. Over
the last two seconds neither the chest nor the pelvis strayed more than
27 cm from the destination.

**Sceptic's objection.** A torso might reach the mark on skates, fly
past it or fall over. The [test](../../crates/cli/tests/stride.rs) counts
alternating landings, tracks the same material point on each supported
sole, checks that the feet carry the distance in the air, and requires
two seconds of quiet double support. There was always a foot down. The
figure still skids a cumulative 64 and 68 cm including take-off and
heel strikes. The standing judge and the earlier rig are unchanged.
All 12 joints were measured for 780 ticks. Only motor and view commands
were allowed.

[All five trials](night-4-walk.txt) include gains and output. The first
three crossed at ticks 527, 520 and 520 but fell sideways. Starting
lateral balance earlier kept the fourth upright, with too much rocking
at the finish (0.360 m/s). Opposing the residual centre-of-mass velocity
at the ankles fixed that. Calibration used approaches and shorter courses
of up to 8 m. The controller is sensitive to stride changes. A different
short-course length rounded by a few micrometres produced a fall, so this
result only establishes the specified flat course.
[The critic's equivalent floors](night-4-flat-floors.md) reproduce
the instability without changing a single control parameter.

```text
cargo test --workspace --locked --test stride -- --nocapture
10 m at tick 524, low 1.198, up 0.933, path +/-0.048, end 0.2676 m speed 0.0877 m/s, airborne 0 longest 0, other contacts []
foot 0: 12 strides, airborne travel 10.624 m, contact skid 0.637 m, supported 554 ticks, terminal stance 235 ticks
foot 1: 11 strides, airborne travel 10.412 m, contact skid 0.677 m, supported 537 ticks, terminal stance 213 ticks
mean to target 1.145 m/s, 12 joints measured at every tick, hash cef9e44865c5ccda
test result: ok. 1 passed; 0 failed
eng film scenes/body/walk.world --rules scenes/body/stride --out target/night4/walk2 --size 960x540 --ticks 780 --hashes target/night4/walk2.hashes
ok tick 780 hash cef9e44865c5ccda
781 PNGs identical. SHA256 ab3e6d56de11a17551f818eaad723176b716dfe83ded47a1d1a8c1ebd79fdaa2
```

[0043](../decisions/0043-gait.md) is provisional, chosen unattended.
Undo by selecting the standing scene and rules.

### B2 · Passed

[Four-window instructions](../../fixtures/PARTY.md#four-linked-windows) ·
[combined inputs, process IDs and output](night-4-lobby.txt).
The host runs the game and three guests receive the world over
127.0.0.1. Each guest gets its own controller number and its own copy
of the keys. Each client reports a hash computed from the actual
displayed bodies, velocities, values, controls and outcome. The host
sends the final tick, waits for all three hashes and checks them.

| Host recording rendered by the engine | Win across four windows | Loss across four windows | Input changes checked |
| --- | --- | --- | ---: |
| [Sundae Relay](night-4-films/b2-sundae.mp4) | 453 at tick 520 | 1 at tick 520 | 13 + 13 |
| [Piggy Airlines](night-4-films/b2-piggy.mp4) | 87 at tick 780 | 0 at tick 200 | 37 + 9 |
| [Tub Club](night-4-films/b2-tub.mp4) | 452 at tick 650 | 1 at tick 650 | 21 + 21 |

**Sceptic's objection.** Three spectators might echo the host's score
while one keyboard does everything. Give each guest only one local
recording, compare the host's captured edits against all four originals
and replay the capture cold. Then supply the host with every player's
keyboard shortcuts while all three guests do nothing. All games lose.
The first six sessions checked 114 input changes. The test also waits for
a delayed fourth seat and checks a first-tick tap without a display.

Each player operates the real 70 kg figure from A, standing at a
station. Sundae reads an arm reaching, Piggy reads the torso leaning,
and Tub reads a reach for each jet. Early prototypes with 12 and 18
substeps tipped off their stands. The wider standing stance and 24
substeps kept all four upright. A winning input stream loses in each
game if the operators' arms and waist cannot respond. The Tub film
revealed two badges covering hands. Moved them clear and reran both
outcomes. The three films use the linked recordings under each game.
The table, films and output above and below are the original B2
measurements at `ce7bd2b`, before the C2 sky and the critic's longer
wait. See the [round 2 corrections](#round-2-independent-review).

```text
cargo test --workspace --locked --test operators --test party -- --nocapture
cargo test --workspace --locked --test play -- --nocapture --test-threads=1
cargo test --workspace --locked --test local --test jitter -- --nocapture
cargo test --workspace --locked --bin eng -- --nocapture
operators 3 passed, party 3 passed (45 runs), play 3 passed, local 1 passed, jitter 2 passed, eng 8 passed
3 loopback guests, 7 ticks, identical 4b06017a0ba06de6
python3 -Bu games/local_party.py
sundae won 453 tick 520 hash 57c2894feff809de 4/4 agree 13 input changes matched, cold replay matched 21.7s
piggy won 87 tick 780 hash 1cbfd567bb739a88 4/4 agree 37 input changes matched, cold replay matched 30.8s
tub won 452 tick 650 hash e1ebd448f0262325 4/4 agree 21 input changes matched, cold replay matched 26.2s
sundae lost 1 tick 520 hash 00553de3585fea6f 4/4 agree 13 input changes matched, cold replay matched 22.7s
piggy lost 0 tick 200 hash 1bda9ae86b6ae149 4/4 agree 9 input changes matched, cold replay matched 10.4s
tub lost 1 tick 650 hash 6a8c2fb30b8cdb25 4/4 agree 21 input changes matched, cold replay matched 25.3s
```

The elapsed times include opening four real windows, the match and
replay. They exceed the simulated duration. Inputs were scripted.
Four humans and physical controllers have yet to try these games.

Provisional, chosen unattended. Undo [0044](../decisions/0044-operators.md)
by restoring the sets and rules from `8082222`. Undo
[0045](../decisions/0045-loopback.md) by restoring the two-window adapter
and guest admission from `8053156` and removing the linked menu branch.

### C2 · Passed

[Orbit the standing figure, look up at the sun and see the push](night-4-films/sky.mp4).
The same [style](../../crates/render/src/style.rs) now sets a warm key,
cool ambient light and the direction of the painted sun for every stage.
The cloud bank, haze and distant ridges are generated locally.
Opaque sets can hide the sky.

**Sceptic's objection.** A flat background attached to the screen could
pass a repeatability check. Translate the view, rotate it, look up, then
turn back. The first and last views and the translated view must match
exactly. Compare the cream clouds and azure sky in pixels, check that a
turn changes the picture and look at the unlit face of a grey box to
measure the ambient contribution. Added four fixed samples per sky
texel after seeing jagged cloud edges. The old hand gap still measures
56 rows before the fix and zero after. All 721 hashes matched the
original A1 trace without the camera rule.

```text
cargo test --workspace --locked --no-fail-fast --test render --test sky --test film -- --nocapture --test-threads=1
film 5 passed, render 9 passed, sky 1 passed
sky cream 5678, blue 136916, changed 44919, sun 3016
shadow side 105 110 115
eng film scenes/body/brace.world --rules scenes/body/survey --inputs scenes/body/push.log --out target/night4/sun-arm --size 960x540 --ticks 720 --hashes target/night4/sun-arm.hashes
721 pictures, mean 17.0 ms and worst 644.2 ms each, budget 40 ms: within budget
ok tick 720 hash 423f9fcfb8a143a7
721 PNGs identical. SHA256 ebd8c1e8a0d935e5814dacb9a8b43d21c942be211268cfa01c749b3066219115
```

[0046](../decisions/0046-sky.md) is provisional, chosen unattended.
Undo by removing the skybox from the shared stage and restoring the
neutral key and ambient colours.

### D2 · Passed

The [original ten](night-4-authors/first/README.md) meet the threshold
of six. The same submissions were replayed on the current build, with
no extra authors or edited games. [Full output](night-4-authors/first/d2.txt).

**Sceptic's objection.** One precisely timed input file might be the only
way to win. Recheck both outcomes and remove each participant in turn.
Then delay the middle press and the rest of that player's controls
without delaying the other player. All ten retained a win after one or
three extra ticks. At six ticks (100 ms) the lunar lander reported
`HARD HIT`. The timing probe uses recordings and says little about
whether a new human player could learn the game.

```text
cd docs/milestones/night-4-authors
python3 -B score.py first
first 10/10 cold replay pairs
python3 -B bindings.py first
first 03 ahead+brake+port+starboard without each player in order lost,unfinished
python3 -B hesitate.py first
extra wait 1 ticks, wins 10/10
extra wait 3 ticks, wins 10/10
extra wait 6 ticks, wins 9/10
```

[0040](../decisions/0040-author-trial.md) still governs the score.
Omit the independent timing probe to undo the additional measurement.

### E1 · Passed on the third change to admission in round 2

A press of one through five ticks during a join always lasted one tick.
The [new tests](../../crates/net/tests/jitter.rs) caught this before
changing the [client](../../crates/net/src/client.rs). Keeping part of
the round trip as input still missed a contact at 100 ms and missed
two limits at 200 ms. Starting a continuous hold on the first usable
world fixed 100 ms but left 200 ms at three events. Keeping both sides
of a change of direction without replaying a truncated hold fixed all
three delays. The seed, simulation, limits and host event code stayed
fixed. [Command output](night-4-join-r2.txt) starts with the jitter
test alone on the old build, then runs the full command below.

**Sceptic's objection.** Four reported events could include duplicates
or a near miss. [The test](../../crates/net/tests/m5.rs) now independently
collects the start of every new dynamic contact from the solver on all
900 ticks. Exact equality with the log is required. At 100 ms the four
distinct pairs were 20/21, 11/13, 12/20 and 11/20 at ticks 1, 262,
643 and 854. Their largest end-of-tick separation was 2.17 mm.

```text
cargo test --locked --workspace --test jitter --test m5 --test traffic --test link --no-fail-fast --test local -- --nocapture
join hold lengths [1, 2, 3, 4, 5]
40 ms: repeat identical, 900 hashes equal with hostile peer, 762 messages refused
100 ms: repeat identical, 900 hashes equal with hostile peer, 762 messages refused
200 ms: repeat identical, 900 hashes equal with hostile peer, 732 messages refused
15 passed, 0 failed
```

| Each way | Others, m | Own alone, m | Own near, m | Shoved, m | Events |
| --- | ---: | ---: | ---: | ---: | ---: |
| 40 ms | 0.0430 | 0.0175 | 0.3674 | 0.5605 | 4 |
| 100 ms | 0.0391 | 0.0422 | 0.4509 | 0.3449 | 4 |
| 200 ms | 0.0319 | 0.0359 | 0.9526 | 0.7651 | 4 |

The extra night 3 goal of 0.25 m near another moving body at 40 ms
remains unmet. Limiting the remaining visual correction to 0.05 m
instead of 0.25 m left 0.3674 m unchanged. Reverted that experiment
and ran the tests again with the contact check.

[0047](../decisions/0047-join-history.md) is provisional, chosen
unattended. Undo by restoring the client's first-packet logic from
`6bcde8f`.

### Round 2 independent review

A fresh critic read only `8ee116d..82514b4`, tested the binary from
the end of the round and ranked B2 weakest, then A2. The full workspace
on that commit passed 200 tests locally with no skips, including ignored
tests. The critic's variants exposed gaps in the coverage.

1. **B2, fixed.** All twelve operators left their platforms in the critic's
   isolated idle tests. On the full Tub set three fell during a one-minute
   wait. Reversing P4 every 44 ticks alone also dropped the chest to
   −67.69 m by tick 630. At 36 and 48 substeps the operators stayed up
   but the original Piggy wing missed its landing and the Tub bubbles
   drifted during a long wait. More wing damping alone still lost at
   seven degrees. At 36 substeps, a stiffer wing with the original torque
   cap and a correction to pre-game buoyancy let all three original input
   logs win immediately and after a minute. Kept all loss thresholds and
   the original tests. Added [four tests](../../crates/cli/tests/lobby.rs).
   [0044](../decisions/0044-operators.md) remains provisional, chosen
   unattended. Undo by restoring the sets, generator and buoyancy rule
   from `82514b4`.
2. **A2, filed.** The same control sequence falls after moving the centre
   of a level floor by 1 mm. Reproduced on the original binary. The
   [four counterexamples and closure check](night-4-flat-floors.md) stay
   open. The measured walk uses the exact course specified above.
3. **C2, fixed.** The film linked under A2 had been captured before the
   sky was added. Labelled the historical evidence and regenerated the
   successful walk twice with the C2 sky. The state hashes still agree.

```text
cargo test --workspace --locked --no-fail-fast -- --include-ignored --nocapture
200 passed 0 failed 0 ignored
eng film scenes/body/walk.world --rules scenes/body/stride --out target/night4/r2-clear --size 960x540 --ticks 780 --hashes target/night4/r2-clear.hashes
ok tick 780 hash cef9e44865c5ccda
781 PNGs identical. SHA256 4ab9004d7ddf797fb83fa499ef8fec1bddef0b93159d42cf620876a36ddbc582
cargo test --workspace --locked --test lobby --test party --test operators --no-fail-fast -- --nocapture
reversals-4 menu drift 0.0000 m, peak drop 0.0102 m, excursion 0.1942 m, lost 0
reversals-1 menu drift 0.0000 m, peak drop 0.0102 m, excursion 0.1157 m, won 453
piggy menu drift 0.0094 m, peak drop 0.0157 m, excursion 0.1135 m, won 75
tub menu drift 0.0128 m, peak drop 0.0137 m, excursion 0.0764 m, won 453
sundae menu drift 0.0148 m, peak drop 0.0021 m, excursion 0.0227 m, won 454
lobby 4 passed, operators 3 passed, party 3 passed
```

The same four local streams replayed on the revised games at `04dfb09`.

```text
python3 -Bu games/local_party.py
sundae won 454 tick 520 hash ea0645f0a4b95f90 4/4 agree 13 input changes matched, cold replay matched 23.0s
piggy won 72 tick 780 hash 28020213035f7936 4/4 agree 37 input changes matched, cold replay matched 32.3s
tub won 453 tick 650 hash 07236089bde35102 4/4 agree 21 input changes matched, cold replay matched 27.1s
sundae lost 1 tick 520 hash 8a5ca275d86513f3 4/4 agree 13 input changes matched, cold replay matched 22.8s
piggy lost 0 tick 200 hash 79d33c80f1bfe4ad 4/4 agree 9 input changes matched, cold replay matched 11.4s
tub lost 1 tick 650 hash fe92002b7d707169 4/4 agree 21 input changes matched, cold replay matched 27.5s
```

## Round 3

### A3 · Passed

[Watch all five flags](night-4-films/trail.mp4) · [Measurements and hashes](night-4-trail.txt).
From rest, turn to 30°, 0°, −40°, 0° and 35° along a 6.98 m route.
The orange board rises 10°. The step up to the green landing at
28 seconds is 15 cm high. The walk is slow. The final target is first
reached at 36.88 seconds. Footholds and heights are known in advance.

**Sceptic's objection.** A character could slide past five marks on one
carefully chosen floor. The [test](../../crates/cli/tests/trail.rs)
independently measures the geometry, body headings, displacement during
contact and in the air, and the change of support at the step. The first
full trial passed on all three entry floors. I then added two more starts
and required a close approach facing each mark. The worst closest approach
over all 25 visits was 3.96 cm. No airborne ticks or ground contacts by
other body parts. All twelve joints were judged every tick. Each leg
made 16 lifted swings on each course. Residual slip was 0.64–0.81 m
per foot over the complete route.

| Change to the starting world | Nearest approach at the worst flag | Farthest from finish in last second | Final hash |
| --- | ---: | ---: | --- |
| None | 3.04 cm | 0.9 cm | `fa43eee140262003` |
| Floor Z +1 mm | 3.82 cm | 1.1 cm | `23c8fb2a0b936057` |
| Floor Z −1 mm | 3.28 cm | 0.6 cm | `fb88bc606ef13f57` |
| Body X +1 mm | 2.58 cm | 1.0 cm | `bb7690f675cef0e0` |
| Body X −1 mm | 3.96 cm | 1.0 cm | `8451afb4a56ec2ae` |

The [approach search](../../scenes/body/balance_fit.py) stopped at or
before the fourth destination. Early controllers fell during the first
turn, drifted off the ramp or straightened the lower knee before the
leading foot had a purchase on the step. Delaying the lift helped the
upper foot take the load. A longer calibration process exited with
status 143. Resumed in a shorter batch and checked the same gains on
seven approaches before the full trial. The A2 flat-floor finding
remains open on its separate fast, hinge-only controller.

```text
cargo test --locked --workspace --test ball_motor --test motor --test brace --test stride --no-fail-fast -- --nocapture
peak resultant from angular momentum 5.94005/6 Nm at 1..48 substeps
12 passed, 0 failed
cargo test --locked --workspace --test trail -- --nocapture
low 1.092 m, up 0.994, changes 30, airborne 0 longest 0, other contacts None, last 0.009 m
16 swings, lifted 7.131 m, skid 0.676 m, board ticks [511, 125, 650, 556], stepped true
16 swings, lifted 7.057 m, skid 0.692 m, board ticks [528, 122, 585, 595], stepped true
test result: ok. 1 passed; 0 failed
eng film scenes/body/trail.world --rules scenes/body/trek --out target/night4/a3-trail --size 960x540 --ticks 2418 --hashes target/night4/a3-trail.hashes
2419 pictures, mean 21.0 ms and worst 1276.3 ms each
ok tick 2418 hash fa43eee140262003
2419 PNGs identical. SHA256 c01b9f07a68e7b882364f868141ca420c8894946069a7592252f968464e2004c
```

[0048](../decisions/0048-ball-motors.md) is provisional, chosen
unattended. Undo by removing the optional ball motor module and its
field and command. [0049](../decisions/0049-trail.md) is also provisional,
chosen unattended. Undo by selecting the separate flat course and
`stride` rules.

### B3 · Passed

[Courses, controls and play commands](../../fixtures/PARTY.md) ·
[Sundae Relay](night-4-films/b3-sundae.mp4) ·
[Piggy Airlines](night-4-films/b3-piggy.mp4) ·
[Tub Club](night-4-films/b3-tub.mp4) ·
[Command output](night-4-courses.txt).

**Sceptic's objection.** Three labels could hide one level. A string of
sound names might produce no sound, and a menu might cut off half the
instructions. Changed only the course selection in each easier winning
recording. All six lost on the next course. Tested pointer clicks,
including wrapping around the ends of the list. Checked every caption
for unsupported letters, clipping and overlap with other controls on
all fifteen plays. Inspected both menu and play pictures for each game.
The Linux test listened to both selection notes from Bevy through a
private ALSA output. These are scripted tests. A person still has to
judge readability and difficulty in play. The preview films are silent.

| Game | What gets harder | Scores at levels 1, 2 and 3 | Easier recording on 2 and 3 |
| --- | --- | --- | --- |
| Sundae Relay | 4, 8 and 16 throws. Pass it back, then rotate cooks. Less time before melting. | 454, 714, 1062 | Lost after 4 and 4 throws |
| Piggy Airlines | 4, 8 and 16 gusts. Vary their duration, then sometimes hit twice from one direction. | 72, 40, 19 | Lost in the first gust both times |
| Tub Club | 1, 3 and 8 baths. Swap the hoses together, then give players different connections. | 453, 449, 187 | Lost with 0 and 8 bubbles drained |

A loader check first caught mixed-case names in Tub Club. Renamed both
settings with lower-case letters and underscores. Rebuilding the three
worlds, the generated sounds and the recordings left no differences.

```text
cargo test --locked --workspace --test levels -- --nocapture
test three_courses_per_game ... ok
cargo test --locked --workspace --test lobby --test party --test operators --no-fail-fast -- --nocapture
10 passed, 0 failed
python3 -B games/check_crews.py
12/12 higher courses won by crews of two and three
python3 -B games/check_party_sound.py
sundae left 564 Hz right 815 Hz
piggy left 300 Hz right 462 Hz
tub left 562 Hz right 862 Hz
python3 -B games/play_party.py target/debug/eng --levels
12 windows, 9 wins, 3 losses, 12 cold replays matched
eng film on level 3 in each game twice, 1295 identical PNGs
```

[0050](../decisions/0050-courses.md) is provisional, chosen unattended.
Undo by restoring the party games from `da2c3d7` and removing the
additional courses and generators.

### C3 · Passed

[The skinned walk](night-4-films/hiker.mp4) · [The same walk with collision shapes](night-4-films/trail.mp4).
The [suit](../../crates/render/src/skin/suit.rs) consists of 1,224
triangles with a coloured jacket, reflective bands, visor, gloves and
boots. The same skin now fits the standing figure, both walks and the
operators in all three games. Change the chest colour to distinguish
players. This is one generated suit for the measured rig. General
skinned model import is outside this check.

**Sceptic's objection.** Separate pieces could look joined at one angle
or follow a baked walk. The test reads the final vertex buffers. Every
edge has its reverse, all triangles connect, every corner shared between
faces has bit-identical joint indices and weights, and all twelve joints
have blended vertices. This preserves seams under movement. It does
not guarantee that fabric never folds into itself. A separate test
moves all 52 transforms in a four-player drawing, checks their mapping
and verifies removal of the old suit after a change. The full A3
simulation matched the original on every tick.

```text
cargo test --locked --workspace --test skins --test store --test models --no-fail-fast -- --nocapture
23 passed, 0 failed
cargo test --locked --workspace --lib skin:: -- --nocapture
brace 614 corners, 1224 triangles, 1836 edges, 12 blended joints, 0.1503 m³
walk 614 corners, 1224 triangles, 1836 edges, 12 blended joints, 0.1473 m³
trail 614 corners, 1224 triangles, 1836 edges, 12 blended joints, 0.1480 m³
2 passed, 0 failed
eng play games/sundae/game.world --rules games/sundae/rules --pad off --inputs games/sundae/team4.log --for 520 --size 960x540 --record target/night4/crew-skin.log
outcome won 454
ok tick 520 hash 8c6242cf563e856f
eng film scenes/body/trail.world --rules scenes/body/trek --out target/night4/c3-trail --size 960x540 --ticks 2418 --hashes target/night4/c3-trail.hashes
2419 pictures, mean 21.8 ms and worst 1814.3 ms each
ok tick 2418 hash fa43eee140262003
cmp target/night4/a3-trail.hashes target/night4/c3-trail.hashes
exit 0
2419 PNGs identical. SHA256 33231ba677fbc27e2242dac1b720351a8edc212bc59e888f9383acd6fbb17895
```

[0051](../decisions/0051-hiker.md) is provisional, chosen unattended.
Undo by removing the optional `.skin` line from the generator and
regenerating the figure worlds.

### D3 · Passed

The [same first ten briefs](night-4-authors/first/README.md) cleared
nine of ten. **10/10** produced a win and a loss. Median time from
dispatch to a verified playable pair was **230.66 seconds** (3 min 51 s).
The range was 179.29 to 314.01 seconds. This is the time to confirm
both outcomes. A build may have been playable earlier. No changes were
made to the games or guide. [Transcripts and timing checks](night-4-authors/first/d3.txt).

**Sceptic's objection.** Timing one revision and testing the final one
could reward a game without controls. Seven authors changed their files
after the timed pair. Reconstructed each earliest revision from the raw
launch snapshots, checked its controls, silenced every participant in
turn and played both recordings through actual windows. The twenty
captures matched the original MCP answers and independent replays.
A second calculation from the raw timestamps reproduced the median.
The guide matched its launch commit and every archived transcript
matched its original. The shared machine is still a trust boundary.
These times have no independent timestamp authority.

```text
cd docs/milestones/night-4-authors
python3 -B score.py first
first 10/10 cold replay pairs
Median time to both outcomes 230.66 s
python3 -B timing.py first --originals
All 10 original room manifests, guide copies and transcripts matched
Median of 10 first playable pairs 230.659712447 s
python3 -B check_score.py
backdated reply rejected
repeated launch rejected
response after exit rejected
missing play keys rejected
python3 -B bindings.py first --earliest
first-earliest 03 ahead+brake+port+starboard without each player in order lost,unfinished
python3 -B windows.py first --earliest
20/20 captures matched
```

[0040](../decisions/0040-author-trial.md) remains provisional, chosen
unattended. Use the plain server without the recorder to undo it.

### E2 · Passed the two Windows shutdown cases

[Shutdown check](../../crates/cli/tests/shutdown.py) ·
[CI run for `5b51135`](https://github.com/obsessixnv/auteur/actions/runs/49058030999) ·
[Recorded exits](night-4-exits.txt).

**Sceptic's objection.** Having the right game score says nothing
about whether the program ended. In the [original Windows job](https://github.com/obsessixnv/auteur/actions/runs/48967345607/job/150610040878)
Grid printed the expected body and tick 400. Menu printed the unfocused
name and tick 102. Both then hit the 120 second limit. The earlier fix
stopped the watchdog. A new test showed that the native V8 isolate
outlived the final context. V8 still calls into its worker platform on
disposal. The last rules now release the context, join the watchdog
and dispose the isolate while still inside the caller. This is a tested
lifetime fault. The original jobs have no shutdown stack trace to
establish the exact blocking call.

Keep the existing timeouts, require a successful exit in the spread
test, then run six waves of Grid, Menu, CLI sound and MCP sound.
The [new test](../../crates/script/src/budget.rs) uses a native handle to
observe disposal and restart independently of the watchdog's lifetime.

```text
cargo test --locked --workspace --lib budget:: -- --nocapture
before   native V8 isolate survived the final context
after    2 passed, 0 failed
cargo test --workspace --locked --lib --test m4 --test m3 --test spread --test rules --test math --no-fail-fast -- --nocapture
67 passed, 0 failed
rule "endless" exceeded its 250 ms budget
python3 -B crates/cli/tests/shutdown.py
Grid, pointer menu, sound run and sound MCP. All 24 final responses and exits verified.
python3 -B crates/cli/tests/shutdown.py target/release/eng
Grid, pointer menu, sound run and sound MCP. All 24 final responses and exits verified.
ENG=target/release/eng python3 -B games/spread2.py
4 games, 17 scenarios, 34 processes. All outcomes and replays agree.
```

[0052](../decisions/0052-isolate.md) is provisional, chosen unattended.
Undo by restoring the strong thread-local isolate and matching watchdog
lookup from `a6b6256`. The lifetime regression would fail again.

The [Windows debug runner](https://github.com/obsessixnv/auteur/actions/runs/49058030999/job/150902740366)
passed all 24 final responses and clean exits at 02:58:14 UTC, including
six runs of each original timeout. The wider job and native release
checks were still in progress at the end of the round.

The full workspace on `5b51135` passed all 214 local tests with
`--include-ignored`. All 19 release-mode M4 and spread tests also
passed. Six linked matches in actual windows, including three attempted
wins by a host with idle guests, matched all four hashes and a cold
replay each time. Hosted Linux and macOS passed both the new shutdown
check and the original tests. Hosted Linux lacked a graphics adapter.
Its rendering checks ran on the local NVIDIA card instead.

A separate [older Windows run](https://github.com/obsessixnv/auteur/actions/runs/49053410563/job/150887555152)
on `82514b4` finished all original process tests and rendering, then
reached the 60 minute job limit while rebuilding release dependencies.
That also shows why one successful process run alone would be weak
evidence. [0053](../decisions/0053-windows-measurements.md) is provisional,
chosen unattended. [Reuse the native build](https://github.com/obsessixnv/auteur/actions/runs/49058740379)
for all four Windows measurement and upload steps. The commands and
limits are preserved. Undo by restoring their job assignment from
`5b51135`.

### Round 3 independent review

The fresh critic ranked A3 weakest. Matching both 1 mm displacements
missed a fall at −10 micrometres. A second fall required shifting the
decimal positions before parsing. I repeated both from cold, with the
same hashes and chest positions as the critic.

```text
eng live <shifted.world> --rules scenes/body/trek
step 1850 / body 10 / step 568 / body 12
−10 µm after load   chest Y 0.50494105   tick 2418 hash ac8613175215a747
−0.5 mm in text     chest Y 0.54930925   tick 2418 hash 1911ce0a1b676b6d
top of landing 0.35453930 m
```

**Physics and skinning.** A half turn around X encoded with opposite
quaternion signs gave opposite angular velocities at tick one.
Collapsed hips could pass the spacing check. Added both failures as
tests first. The drive now uses a fixed direction at a tie. The loader
requires each hip to be on the correct side, 8 to 20 cm from the
centre. [0054](../decisions/0054-half-turn.md) is provisional, chosen
unattended. Undo by removing the tie break in `BallMotor::couple`.

```text
cargo test --workspace --locked --test skins --test ball_motor --no-fail-fast -- --nocapture
before   opposite_encodings_of_a_half_turn_choose_the_same_direction FAILED
         bad_bindings_fail_when_read FAILED
after    ball_motor 4 passed, skins 2 passed
peak resultant from angular momentum 5.94005/6 Nm at 1..48 substeps
```

**Game cues.** The critic lost at wave nine by holding the indicated
side until the cue changed. Delaying only the recorded releases one
tick lost at wave fourteen. Tested a leading cue with the same peak
and total wind load. A 23-tick lead still lost with 15 ticks of
reaction time. A 26-tick lead worked. Two gusts from the same direction
no longer require a release. The last scoop on a return trip now
calls out home instead of the cup. Checked every airborne frame after
the last throw. The B3 preview, scores and logs above show the
earlier build. [0055](../decisions/0055-cues.md) is provisional,
chosen unattended. Undo by restoring the 42-tick wind ramps in `fly.ts`.

```text
cargo test --workspace --locked --test levels --no-fail-fast -- --nocapture
storm reaction 1 (0 is delayed release), won 100 at 2041
storm reaction 15 (0 is delayed release), won 40 at 2041
storm reaction 0 (0 is delayed release), won 100 at 2041
Piggy scores 100, 100, 100. All six lower-level recordings still lost.
2 passed, 0 failed
cargo test --workspace --locked --test lobby --test party --test operators --no-fail-fast -- --nocapture
4 passed, 3 passed, 3 passed. Every missing seat still lost.
python3 -B games/check_crews.py
12/12 harder courses won with crews of two and three
python3 -B games/play_party.py target/debug/eng --levels
12 windows, 12 cold replays matched, 9 wins, 3 losses
piggy level3 outcome won 100
ok tick 2110 hash 4c2fdf62745e118e
replay matched, 19 audio cues
```

**CI follow-up.** The [Windows release check](https://github.com/obsessixnv/auteur/actions/runs/49058030999/job/150902740370)
passed the program and exit tests. The critic also got all 24 clean
exits locally. The wider Windows debug job on `5b51135` passed the
shutdown cases and the dedicated brace run, then failed on the
repeat of `brace` in the workspace at 03:01:26 UTC. The message was
`rule "brace" exceeded its 250 ms budget`. That is a separate open
failure. The deadline and all tests remain in force.

I downloaded the three sets of raw traces from
[the shutdown build](https://github.com/obsessixnv/auteur/actions/runs/49058030999)
into the repository and compared them directly. The Linux, Windows and
macOS builds agreed after the rendering and isolate changes.

```text
python3 -B scenes/compare_scale.py target/night4/ci/49058030999
500 bodies, all 601 hashes match across 3 traces
2000 bodies, all 601 hashes match across 3 traces
5000 bodies, all 601 hashes match across 3 traces
python3 -B scenes/compare_scale.py --brace target/night4/ci/49058030999
brace-left, all 1801 hashes match across 3 traces
brace-right, all 1801 hashes match across 3 traces
```

**Retesting the step.** The first correction stayed upright but clipped
the riser at tick 1709. The original footfall requirement rejected it.
Delayed the forward swing of the rear foot and lifted it sooner. All
eight starts passed. Widening the placement target by 3 mm per side
then reduced early stops in a separate sweep from 10 to 7 of 64.
All eight full trials passed again with that change. Verified the same
eight hashes with one test thread. Retained every previous check, limit and load.
[The seven remaining failures and the reproduction](night-4-riser.md)
are filed separately. This is a known-course controller.

```text
cargo test --workspace --locked --test trail --no-fail-fast -- --nocapture
first correction   16 swings, lifted 7.044 m, skid 0.653 m, board ticks [512, 122, 648, 554], stepped false
final              2 tests passed, eight starts, 2418 ticks each
−10 µm             4d07a35fab519708
−0.5 mm decimal    414376fe7c405104
+0.2 mm            008a7af2dde45fd5
original           6b83f039f1f1c78b
floor ±1 mm        477c9aee5cd69407   7e16cf8f3762092c
body ±1 mm         ec7ec66abfe1edad   9f550863a7911f76
worst nearest pass 0.0318 m, max skid 0.780 m, zero airborne ticks
```

[0056](../decisions/0056-riser.md) is provisional, chosen unattended.
Undo by restoring the step trajectory and gains from `6aeb34d`.
The original A3 and C3 films above use the earlier controller.

[Film of the repaired −0.5 mm case](night-4-films/retested-step.mp4) ·
[full trial output](night-4-riser.txt).
Both fresh renders reached `414376fe7c405104`. All 2,419 PNGs
matched byte for byte. SHA-256 of the concatenated pictures was
`ec271be594c17a5d9357f71d3275d0b023e559217c1f1e6e8e56a25a4cae41d7`.

The [rearranged Windows build](https://github.com/obsessixnv/auteur/actions/runs/49058740379/job/150905039050)
passed the packaged exit checks, saved the executable, ran T4, T5
and the script tests, and uploaded the hashes at 03:15:33 UTC.

## Round 4

### A4 · Failed on the continuous run

[Watch a 520 N fall and recovery](night-4-films/recover.mp4) ·
[Full measurements including failures](night-4-recovery.txt) ·
[Controller](../../scenes/body/recover/rise.ts) ·
[Tests](../../crates/cli/tests/rise.rs).

The 70 kg figure from A1, with the same 12 torque limits and no support
except the ground, took ten distinct forward blows from 430 to 610 N.
In independent worlds all ten were back on both feet in 364–373 ticks
(6.07–6.22 s) from the start of the blow. Eight extra cases passed.
Without the rule the torso stayed on the ground. The rule responds
to chest contact and issues only motor goals and a trigger value.
The engine measured the joints throughout each fall, press and return
to standing.

**Sceptic's objection.** Ten resets could hide accumulated changes
in balance. A rebound could do the lifting or a remembered contact
could count when the foot was already in the air. Checked the anchors
on every step, verified geometric distance as well as contacts, and
added a series of the same ten blows to **one** character, extending
only the runway. Keep the final two seconds upright at low speed.
The continuous test still fails. On the sixth blow, 610 N at tick
4151, the torso went down, one joint separated by 19.886 mm and
the character stayed down. The angular limits alone all passed.

Before recovery, passive impacts had thrown the chest as high as
6.1129 m. The [landing tests](../../crates/cli/tests/impact.rs) caught
three bad impacts and then 17 of 41 cases with a late arm impact.
The initial sweep fixture mistakenly loaded the standing director
with 16 checks. The knockdown fixture has 12 joint checks. Both sets
now pass for their respective tasks. Predicting every contact broke
the fast walk. Requiring rapid descent of both ends of a joint and
following each part to rest restored its hash. The two A1 pushes
and all eight A3 starts kept theirs too.

| Failed full attempt | Finding and response |
| --- | --- |
| 1 | The first ten fresh starts passed. The added continuous series failed on blow two. Fixed the effect of distance to the board centre on rolling contact reuse. |
| 2 | Both sets of ten passed, but extending the checks to 475 N found 0.2964 m/s in the last second. Added ankle damping. |
| 3 | The speed dropped to 0.0275 m/s. Independent contact distance still found two airborne ticks on the long floor. Slowed leg extension. |
| 4 | 108 ticks to extend cleared the hop but the third hit in sequence ended prone. Checked the same impact after two earlier falls and adjusted the extension to 86 ticks. |
| 5 | The first five hits passed. The sixth failed as above. Left the test red for the next round. |

```text
cargo test --workspace --locked --test rise --test impact --no-fail-fast -- --test-threads=1 --nocapture
0 failures in 41 unassisted impacts
test result: ok. 2 passed; 0 failed
10/10 recoveries
lost balance on blow 6
test result: FAILED. 3 passed; 1 failed
eng film scenes/body/rise.world --rules scenes/body/recover --inputs scenes/body/hit.log --ticks 810 --size 960x540 --out target/night4/a4-both --hashes target/night4/a4-both.hashes
ok tick 810 hash 2f53501c6fec427c
811 PNGs identical. SHA256 d8aabbe8478cb48e9f5dc20cd5f764500380f451ec8b9ba0ff788677585c9748
```

The second render used a fresh process and output directory. In
short calibration the straight and slightly turned sets cleared
281/281. Wider starts cleared 450/460. [All ten misses](../decisions/0059-recovery.md#where-recovery-is-still-unreliable)
are open. The film shows one independent success.

All three choices are provisional, chosen unattended.

- [0057](../decisions/0057-impact.md) protects fast falls. Undo by removing prediction and its registration.
- [0058](../decisions/0058-rolling.md) covers delayed contacts and capsule travel. Undo by restoring the impact module and schedule from `0a18c04`.
- [0059](../decisions/0059-recovery.md) specifies the forward hit and motor response. Undo by omitting the recovery rules.

The earlier Windows change has now cleared all six jobs on both
[`3f52f19`](https://github.com/obsessixnv/auteur/actions/runs/49058740379)
and [`6aeb34d`](https://github.com/obsessixnv/auteur/actions/runs/49060379320).
These runs predate A4.

### B4 · Passed

[Side-by-side film](night-4-films/choices.mp4) · [all 1,800 results and inputs](night-4-players.csv) · [scripted teams](../../fixtures/party_players.rs) · [replay check](../../fixtures/party_replay.py)

**Sceptic's objection.** One winning log, one idle team and 100 replays
would prove very little about playing the games. The teams see only
captions from the previous tick. Both use the same menu, seats and
reaction schedule. The first two calls cover all 100 combinations of
two delays, each with a ten-tick range. The rest vary with the trial.
Each group has 34 two-seat, 33 three-seat and 33 four-seat sessions.
Every group has 100 distinct plays with the menu removed and 100
distinct final hashes.

All nine levels gave **100/100 wins** to the team following the cues
and **0/100** to the team making a consistent mistake. The bad cooks
hit the candy on throw two. The pilots leaning against the arrow
crashed before the second gust. The team pumping only across the tub
kept going until the bell. It sometimes cleared two bubbles. It never
finished a bath. Winning progress, sound tick, outcome and the next
frame's score had to agree. The experiment covered 1,413,061 ticks,
including the menu and scoreboards. These rates say how the scripts
played. Human play is still unmeasured.

```text
cargo test --workspace --locked --test players -- --nocapture
test result: ok. 3 passed; 0 failed
cargo build --locked --workspace --bin eng --example party_trials
target/debug/examples/party_trials 100 14 target/night4/b4-all piggy
target/debug/examples/party_trials 100 14 target/night4/b4-all tub
target/debug/examples/party_trials 100 12 target/night4/b4-all tub 3
target/debug/examples/party_trials 100 12 target/night4/b4-all sundae
# After combining the six complete groups for each game
python3 -B games/party_replay.py --collect target/night4/b4-all --workers 10
piggy 1 follow 100/100 won, 100 plays, median 12.02 s
piggy 1 mistake 0/100 won, 100 plays, median 1.43 s
piggy 2 follow 100/100 won, 100 plays, median 19.33 s
piggy 2 mistake 0/100 won, 100 plays, median 1.43 s
piggy 3 follow 100/100 won, 100 plays, median 33.50 s
piggy 3 mistake 0/100 won, 100 plays, median 1.43 s
sundae 1 follow 100/100 won, 100 plays, median 6.65 s
sundae 1 mistake 0/100 won, 100 plays, median 2.02 s
sundae 2 follow 100/100 won, 100 plays, median 13.30 s
sundae 2 mistake 0/100 won, 100 plays, median 2.02 s
sundae 3 follow 100/100 won, 100 plays, median 26.60 s
sundae 3 mistake 0/100 won, 100 plays, median 2.02 s
tub 1 follow 100/100 won, 100 plays, median 2.42 s
tub 1 mistake 0/100 won, 100 plays, median 10.02 s
tub 2 follow 100/100 won, 100 plays, median 9.87 s
tub 2 mistake 0/100 won, 100 plays, median 18.35 s
tub 3 follow 100/100 won, 100 plays, median 28.52 s
tub 3 mistake 0/100 won, 100 plays, median 35.02 s
54 complete replays matched the outcome tick, cue, score, progress, on-screen tally and hash.
```

Use the [single-command trial run](../../fixtures/PARTY.md#measuring-the-controls)
to regenerate all groups together. On this host two long runs
received SIGTERM, first after 1,000 completed trials and
again after 500 complete Tub Club trials. The source of the signal is unknown.
The recorded groups came from separate runs with 12 or 14 workers.
Replayed all of Sundae and Piggy, then ran the full last Tub level in
its own process. All 1,000 earlier results and 1,098 earlier input
streams matched. The repeated group of 100 Tub wins matched too.
No partial group counts. An early pump test assumed the second bath
had the first bath's delays. It now checks every tick of both seat
schedules, including the staggered second reaction and a pair of
repeating delays.

The [independent check](../../fixtures/party_replay.py) opens a fresh
`eng live` for trials 97, 98 and 99 of every group. It looks on both
sides of the recorded terminal tick. It separately rejected changed
inputs, outcome, score, finish time and a false hash. The film pairs
the six runs of trial 98 on level one. Each column holds the last
frame when its team finishes. All 2,288 original PNGs matched a
second render byte for byte. FFmpeg decoded 2,007 frames of the
comparison in 33.45 s of film. Concurrent renders averaged 29.6–62.2
ms per picture. Eleven of twelve exceeded the 40 ms film budget
under the 14-worker load.

[0060](../decisions/0060-scripted-teams.md) is provisional, chosen
unattended. Undo by replacing the players in `games/party_players.rs`.
No game, engine, dependency, timeout or tolerance changed.

**Separate CI findings.** [The Ubuntu lobby run](https://github.com/obsessixnv/auteur/actions/runs/49062605825/job/150917493924)
stopped both Sundae and Piggy rules at 250 ms on `0a18c04`.
Both passed in the [next Ubuntu job](https://github.com/obsessixnv/auteur/actions/runs/49064884187/job/150924745164).
The intermittent rule deadline failure stays open. That next job and
[macOS](https://github.com/obsessixnv/auteur/actions/runs/49064884187/job/150924745419)
both reproduced the outstanding A4 failure on blow six.

### C4 · Passed

[Drop film](night-4-films/bursts.mp4) · [rule](../../scenes/effects/rules/drop.ts) · [contact and replay tests](../../crates/cli/tests/effects.rs) · [pixel test](../../scenes/effects/check.py)

**Sceptic's objection.** A scheduled decal could appear even when
nothing lands. First leave the supports in place. Zero launches.
Release them with A and D. The first solver contacts with each
platform trigger one burst each, even though both bodies remain on
the platforms. Replaying only the other edits gave identical body
motion, contacts and wake history at every tick. Removing the two
effect calls changed moving groups of pixels only at the relevant
station. An early film showed part of each caption inside its
platform. Moving the lettering clear of both faces fixed it.

```text
cargo test --workspace --locked --test effects -- --nocapture
release false epoch 0 launches [] active [0, 0]
release true epoch 0 launches [(67, Dust), (141, Sparks)] active [42, 27]
release true epoch 75 launches [(67, Dust), (141, Sparks)] active [42, 27]
test result: ok. 3 passed; 0 failed
python3 -B scenes/effects/check.py
81 3775 changed pixels on the left
87 3635 changed pixels on the left
151 510 changed pixels on the right
154 317 changed pixels on the right
206 pictures identical, two mid-burst starts matched, no debris outside either lifetime.
eng film scenes/effects/drop.world --rules scenes/effects/rules --inputs scenes/effects/both.log --ticks 205 --out target/night4/c4-drops --size 1280x720 --hashes target/night4/c4-drops.hashes
206 pictures, mean 32.0 ms and worst 710.9 ms each, budget 40 ms: within budget
ok tick 205 hash a5c80f6d083f18b1
206 PNGs identical. SHA256 172b381b1a4eeabb48a0d6de6a3d310b227c85c6f3f3c5a3c267e11b350e2f38
eng play scenes/effects/drop.world --inputs scenes/effects/both.log --rules scenes/effects/rules --pad off --for 205 --record target/night4/c4-window.log
ok tick 205 hash a5c80f6d083f18b1
cargo test --workspace --locked --lib --test effects --test rules --test m5 --test render --test sky --test film --no-fail-fast -- --nocapture
67 passed 0 failed 0 ignored
```

All window input replay hashes matched the film. Two guests saw the
bursts on their displayed ticks, including one who joined mid-burst.
Invalid calls rolled back the tick. Both styles also passed a
sideways emission and backwards seek check. The two independent
1280 × 720 renders averaged 32.0 and 31.4 ms including PNG output.

[0061](../decisions/0061-effects.md) is provisional, chosen unattended.
Omit `w.effect` calls to undo the presentation change. Burst data
affects the frame hash while present and never participates in physics.

### D4 · Passed

[Original problems and fixes](night-4-authors/repairs.md) · [new games and films](night-4-authors/repeat/README.md) · [commands and scores](night-4-authors/repeat/d4.txt)

All ten original briefs went to new authors in empty rooms with the
same revised guide and server at `08fd8a9`. **10/10** could be won
and lost. The median for a first verified pair was **222.33 s**,
against 230.66 s originally. The games differed enough that this
comparison alone cannot tell us whether the changes saved time.

**Sceptic's objection.** Ten passes could conceal the same bad
authoring experience. The original guide did not explain clipping
limits. The loaded body count survived removals. The new status
command follows runtime additions and removals and gives the actual
renderer limit when a caption clips. Before the fix a two-body
world that lost a body still said `bodies 2 joints 0 intents 0`.
After it both protocols reported 2, 1, 3. The original game with
208 bodies now reports 178 after the third pickup, with unchanged
hash `c35fae7f4c5618fa`. A scan reproduced 79 clipped frames on
the original early marble game. Every tick of the second batch
was clear of that warning. The post office still has a parcel
briefly crossing the instruction. A length check cannot see that.

Eight authors revised their work after the timed pair. Played both
versions through windows and checked every capture against its own
MCP answer. Removing each player ruled out a win. Both harbour games
also reproduced both outcomes with independent players over loopback.
Delaying one control by up to six ticks left 28/30 wins. Two late
burns crashed the lander. Recordings exercised the controls. No
human or physical controller was present.

Two of the 87 launches hit a film error in the rooftop game.
Two pairs of faces shared the same depth.
In a still frame nine pixels alternated colours. Restored both
failed MCP sessions from their launch files and replayed every
request after fixing draw order. Both now render and the entire
391-frame game film matches twice. A third launch failed TypeScript
on a read-only vector and the author corrected it. Added examples
for this, projection, shadows, last-frame controls and recorded clicks
after the ten authors finished. The original tapes are intact.

```text
python3 -B docs/milestones/night-4-authors/score.py repeat
repeat 10/10 cold replay pairs
Median time to both outcomes 222.33 s
python3 -B docs/milestones/night-4-authors/timing.py repeat --originals
All 10 original room manifests, guide copies and transcripts matched
Median of 10 first playable pairs 222.333786699 s
python3 -B docs/milestones/night-4-authors/captions.py repeat --earliest
repeat earliest 20 runs matched, 10711 ticks, 17788 control appearances, 0 clip warnings
python3 -B docs/milestones/night-4-authors/captions.py repeat
repeat submitted 20 runs matched, 10642 ticks, 17186 control appearances, 0 clip warnings
python3 -B docs/milestones/night-4-authors/previews.py
Recovered eff21301f9e6 tick 1 9f0f40a17214b0dd
Recovered 51b4d5397707 tick 361 aef91df99ebb009f
391 PNGs identical. SHA256 a3ef520cdf97d081ec9e03b038eaddeca120d523bb34c92ea657f93bfa5a087c
cargo test --workspace --locked --test render -- the_same_world_gives_the_same_pictures_twice --nocapture
before: the renderer did not settle on one picture in 200 frames
after: 1 passed 0 failed
cargo test --workspace --locked --test render --test sky --test film --test effects --test m4 --test rules --test play --test levels --lib --no-fail-fast -- --nocapture
78 passed 0 failed 0 ignored 0 skipped
```

[0040](../decisions/0040-author-trial.md), [0062](../decisions/0062-live-captions.md)
and [0063](../decisions/0063-draw-order.md) are provisional, chosen
unattended. Undo the recorder by running MCP directly. Drop the
caption warning by removing the status call. Restore compacted GPU
draws by removing the feature exclusion in `style::device_settings`.

### E3 · Passed the independent rerun

**Sceptic's objection.** Testing today's games could hide an old failure.
A committed MP4 can be replayed without running the engine. A correct
answer on stdout can also come from a process that hangs on shutdown.

I asked a fresh critic to work in separate archives at the revisions
behind each Night 3 result, including the ones before fixes. The
[twenty-item record](night-4-rerun/critic.md),
[commands](night-4-rerun/commands.md) and
[timings](night-4-rerun/timings.md) show which claims reproduced.
The critic regenerated the films, replayed Skywire's 32 MCP sessions,
checked actual windows and verified native job evidence. The original
report is unchanged.
The Skywire replay exercises the archived messages. It cannot recreate
the author's private working process. Controller evidence comes from
recorded or generated events. Nobody tried a physical controller in this run.

**Discrepancies and controls**

* Item 4 failed once at `bdc63a1`. Player two stayed at x = 2.
  All 13 tests passed on a repeat. The original 180-tick input file
  was overwritten by later tests, so its specific hash cannot be
  checked. The preserved 120 and 121-tick logs replayed exactly.
  I then [held back the first game
  response](night-4-rerun/arrival.txt) for 4.5 seconds on loopback.
  Both early and final Night 3 builds lost every guest action, matching
  the failed hash `7081aaea3e09cc7d`. Both won without the pause.
  Night 4 recorded both players on ticks 0 and 32 either way. Both
  windows and a cold replay won 2, hash `47f530fa2b699855`.
* Items 6, 7 and 12 varied under load. Skywire's last three film
  requests took 53.0, 65.7 and 46.1 ms against 40. They took 28.0,
  32.8 and 26.2 ms on repeat. All 224 replies and four images matched
  after allowing for paths and timings. Two single-frame previews
  already exceeded budget on Night 3 and still do. The model film
  fell from 41.2 to 33.3 ms. At 5,000 bodies the minimum was 51.5 ticks/s with
  competing builds and 103.3 on a quiet machine. The quiet median
  was 103.5. Adding mean readback to a median tick cost 23.433 ms.
* Item 15 overstated the output count. [Two fresh builds of each
  generator](night-4-rerun/generated.txt) gave 16 files, all exact.
  The other five were three rules, Echo's world and its demo script.
  Item 19's 186 links were accurate before three links entered its
  report. The committed item had 189.
* Item 20's [two Linux SHA-256 values](night-4-rerun/build.md)
  differed in a fresh directory. Restoring the original script crate's
  build path reproduced the executable exactly. The timestamp from
  the build log reproduced the archive too. The binaries
  passed the same 601 states and Topple with either set of metadata.
* The known 100 ms contact miss recurred in Night 3. The critic
  recovered all 64 published measurement lines, including the failed
  intermediate 30 Hz trial. The current [E1 fix](../decisions/0047-join-history.md)
  keeps the original four-contact requirement.

**What changed on this branch.** The new live body counts broke the
original Sift script. I kept every assertion, showed both loaded and
current populations when they differ and required exact counts on
both samples. The original and extended tests gave identical output.
I serialised tests in the hosted test jobs and
stopped an unrelated package index blocking the Linux build. The
[Windows](https://github.com/obsessixnv/auteur/actions/runs/49070337527/job/150942188037)
and [Linux](https://github.com/obsessixnv/auteur/actions/runs/49070337527/job/150942187896)
packages both passed and [exited in every case](night-4-rerun/jobs.txt).
All [three hosted test jobs](night-4-rerun/ci.txt) stopped at the
same A4 failure at tick 4,151. The CI runners had no displays. Linux
also lacked a graphics adapter. All 185 tests on the original target
list ran locally with no skips.

```text
$ cargo test --locked --workspace --no-fail-fast -- --include-ignored --nocapture
f06d633 workspace results (174, 1, 0) skips 0
test three_clients_at_100_ms_each_way ... FAILED

$ python3 -B games/spread2.py
4 games, 17 scenarios, 34 processes. All outcomes and replays agree.
$ python3 -B docs/milestones/night-4-rerun/states.py "$NIGHT3_ENG" "$NIGHT4_ENG"
24 cases 13744 pairs of states 0 disagreements
$ python3 -B docs/milestones/night-4-rerun/artifacts.py
24 cases 13744 pairs of states 0 disagreements
$ python3 -B docs/milestones/night-4-rerun/attacks.py
13 independent faults caught by the original named tests
```

The critic verified six faults that originally survived 115 tests and
were caught after the regressions landed. For the current ports of
the thirteen original attacks, I adapted two edits to the new return
type and appearance key. I excluded a compile error from the count. The
first comparison also exposed additional detectors. All 27 named
failures are now required. Both clean controls passed 87 of 87.

[185 passes across 36 targets](night-4-rerun/suites.txt) ·
[old faults on the new engine](night-4-rerun/attacks.txt) ·
[all eight scale traces](night-4-rerun/scale.txt) ·
[reproduction guide](night-4-rerun/README.md)

[Topple, Night 3 left and Night 4 right](night-4-films/topple-rerun.mp4).
The critic regenerated ten old movies and fourteen stills byte for byte.
Both engines chose ticks 337–636. Their 300 hashes agree through the fall.

**Provisional decisions.** [0062](../decisions/0062-live-captions.md)
can be undone by removing the conditional loaded counts. For
[0064](../decisions/0064-hosted-tests.md), remove the CI test thread
setting or restore the original two package commands independently.

### Independent review of round 4

A fresh critic examined only the changes from `c58372c` to `fa11f4c`.
**B4 was the weakest pass.** The 900 pairs really matched but the
checker accepted 873 incorrect pairings made by rotating trial numbers
among teams of the same size. Checking every replay in isolation
would still miss the swap. Now the [checker](../../fixtures/party_replay.py)
checks actual presses against both the other team and the delay grid.
Changing the trial numbers on both sides also fails. The hundred
plays measure timing over a fixed course. In extra courses the same
players had to change their first move and still win. The [tests](../../crates/cli/tests/players.rs)
rotate the pan owners, reverse the wind and swap the hoses.

**C4.** A standalone scene could put 500 future bursts in the first
hash and in a cold fork. Reject future and expired launches on load,
match edit ticks, and use the visible set for the displayed hash.
The [two-window check](../../scenes/effects/linked.py) ended on the
last visible and first absent frames for both effects.

**D4.** The critic calculated that a tug might dock with a corner
outside. I ran the actual submitted rule with the extra turn. It won
with 0.2927 m protruding at 15.4 degrees. The [repair and reproduction](night-4-authors/docking.py)
use a temporary copy to preserve the blind submission. Projecting
the hull onto both axes rejects that route. Original wins and losses
are unchanged. The blind score measures first playability. The
submitted version still contains this bug.

**A4.** In 201 passive falls the critic measured a worst anchor gap
of 1.154 mm at 616 N. The repeated active fall is still open. The
critic reported no further issue with E3.

```text
python3 -B games/test_party_replay.py
Ran 3 tests, OK
python3 -B games/party_replay.py --workers 6
900 matched pairs across 9 complete 10 by 10 reaction grids.
54 complete replays matched the outcome tick, cue, score, progress, on-screen tally and hash.
cargo test --locked --workspace --test players -- --nocapture
sundae first buttons [-1, 0] to [0, -1], both won
piggy first buttons [-1, -1] to [1, 1], both won
tub first buttons [-1, -1] to [1, 1], both won
test result: ok. 4 passed
eng run future.scene --ticks 5 --hashes retry.hashes
eng: line 2: effect launch is in the future
cargo test --workspace --locked --test effects --test local --test m5 --no-fail-fast -- --nocapture
13 passed, 0 failed
python3 -B scenes/effects/linked.py
tick 109 host, guest and cold run de9f9ab1bab4afe0
tick 110 host, guest and cold run bafa2f820aa0240f
tick 168 host, guest and cold run bb25afd8bd74f249
tick 169 host, guest and cold run f3c5adf590cf29f8
python3 -B docs/milestones/night-4-authors/docking.py
tick 447, metres beyond the dock ('outcome won 23', 36, 0.29270210681996844) -> ('playing', 0, 0.29270210681996844) then tide lost
```

[0060](../decisions/0060-scripted-teams.md) and
[0061](../decisions/0061-effects.md) have the checks and reversal
instructions. There is no change to the author submissions.

## Round 5

### A4 · Passed on both the independent and continuous series

[![Sixth fall and recovery](night-4-films/sixth.png)](night-4-films/ten.mp4)

[All ten blows without a reset](night-4-films/ten.mp4) ·
[Tests](../../crates/cli/tests/rise.rs) ·
[Measurements and earlier failures](night-4-recovery.txt) ·
[Camera and recording](../../scenes/body/ten.py).

**Sceptic's objection.** Avoiding one bad landing by changing the
timing could just transfer the failure to another position. Starting
over between blows could hide it. I kept the original tests, added
the ten failed calibration positions from round 4 and the new one
from the first repair, and checked a further 200 starts separately.
A replay with a moving camera must agree with the test at each
episode and with the run without the camera at every tick.

The sixth impact itself held together. The character rose onto its
toes and went over again. The gap appeared on that second landing.
Straightening both elbows late in the press and bringing the arms
under the torso sooner moved the weight back over the shoes. On the
first change both sets of ten passed, but two of the 741 short runs
still ended prone. The second change kept the press within the same
elbow range and cleared all 741. Neither change touched the solver,
body shapes, masses, torque limits, measurements or tolerances.

| Series | Actual recoveries | From first tick of force to steady standing | Worst separation |
| --- | --- | --- | --- |
| Ten fresh starts | 10/10 | 6.30–6.45 s | 0.908 mm |
| One uninterrupted world | 10/10 | 6.02–6.47 s | 0.614 mm |
| All full trials with the rule, including the 19 extra starts | 39/39 | 5.98–6.92 s | 1.160 mm |

All 12 joint judges measured every tick. The continuous film starts
from rest. The sixth hit starts at 69.18 s. The character was steady
again 361 ticks later, with a worst joint separation of 0.299 mm.
Without the controller the body stayed down.

```text
cargo test --workspace --locked --test rise --test impact --no-fail-fast -- --test-threads=1 --nocapture
0 failures in 41 unassisted impacts
test result: ok. 2 passed
10/10 recoveries
10/10 recoveries in one world, 8154 ticks, hash cd32e1c338f7dd9b
test result: ok. 5 passed
WORKERS=10 python3 -B scenes/body/recovery_survey.py
straight 201/201
small turns 80/80
wider turns 180/180
long floor 280/280
extra starts 198/200
python3 -B scenes/body/ten.py
python3 -B scenes/body/ten.py --check target/night4/logs/a4-r5-serial --film target/night4/r5-series.hashes \
  --repeat target/night4/r5-series-again.hashes \
  --pictures target/night4/r5-series target/night4/r5-series-again
8155 film hashes match the camera-free run and all 10 test episodes.
8155 film hashes match the camera-free run and all 10 test episodes.
8155 PNGs identical. SHA256 1efdeaea338fc3cec6329c931654ec86647c20f229640adb32cf31e291684920
```

The terminal ended both first render processes early. I preserved the
files, restarted both from tick zero and compared the two complete
runs. The earlier attempts also matched for all 7,906 and 6,797
available frames. The
verification also rejected four separate changes to the evidence,
covering force, end tick, omitted episode and substituted hash.

**Still open.** Two of the 200 new short trials ended on the floor
after oblique hits of 591 and 604 N. Both runs of the survey reproduced
these two and all 939 other results. The short check 440 ticks after
the blow does not certify a ten-second recovery. [0065](../decisions/0065-press.md)
has both inputs. It is provisional, chosen unattended. Undo by
restoring the two phase targets from `cd3ac77` and running
`python3 -B scenes/body/rise.py`.

### B5 · Passed

| One-page pitch | 30 seconds with sound | Source ticks | First result | Chimes |
| --- | --- | --- | --- | --- |
| [Sundae Relay](../../fixtures/sundae/PITCH.md) | [Return to the first pan](night-4-films/sundae.mp4) | 211–2010 | won 1062 at 1850 | 15 |
| [Piggy Airlines](../../fixtures/piggy/PITCH.md) | [Watch the yellow pilot](night-4-films/piggy.mp4) | 361–2160 | lost 15 at 2021 | 14 |
| [Tub Club](../../fixtures/tub/PITCH.md) | [Eight baths](night-4-films/tub.mp4) | 206–2005 | won 187 at 1945 | 36 |

**Sceptic's objection.** A montage of isolated moves or a padded
recording could run for 30 seconds and hide whether the players had
anything to do with the result. Motion alone can cut the punchline
short. [Record](../../fixtures/record_finals.py) each third course in
four local processes with separate scripted inputs, verify the host
log against every player's changes, and require the first result and
at least another second of recorded frames. In Piggy, reversing only
the last lean of seat 4 turns the filmed loss into a perfect landing.
Nobody played by hand.

[Full commands and measurements](night-4-finals.txt) ·
[Independent checks](../../fixtures/check_finals.py) ·
[How to play](../../fixtures/PARTY.md).

```text
python3 -B games/record_finals.py
sundae won 1062 tick 2010 hash 71dc57cedf859141 39 changes, four windows and replay agree
piggy lost 15 tick 2160 hash 96c5a93bb9f7825d 135 changes, four windows and replay agree
tub won 187 tick 2100 hash 4d28e91bc12dc6ae 135 changes, four windows and replay agree
cargo test --locked --workspace --bin eng --test film --test spread --no-fail-fast -- --nocapture
25 passed, 0 failed
highlight ticks 337 to 636 inclusive, 300 frames, view 50
eng highlight games/piggy/game.world --rules games/piggy/rules --inputs games/piggy/final.log \
  --seconds 30 --include result --size 960x540 --out target/piggy-cut --hashes target/piggy.hashes
highlight ticks 361 to 2160 inclusive, 1800 frames, view 90
145 new contacts, fastest body mean 2.224 m/s, peak 17.810 m/s
result lost 15 at tick 2021
python3 -B games/check_finals.py --read target/party-highlights
piggy changing only P4's last lean restores won 100
```

All 5,400 PNGs and three MP4s matched between two independent
renders. The state hashes matched the corresponding interval in
each full run. Each film had 1,800 distinct pictures and exactly
30 seconds of video and stereo sound. Every WAV sample matched a
separate mix of the source chimes. After AAC decoding the lowest
correlation for a closing chord was 0.999975. A zero duration, a
1,799-tick source for 30 seconds, a missing result and a cut too short
to include the score all failed. The five-second Topple result held.

[0066](../decisions/0066-finales.md) is provisional, chosen unattended.
Omit both switches for the previous five-second selection and call
`Film::video()` without a track for silent exports.

### C5 · Passed

[Jubilee at 1920 × 1080](night-4-films/jubilee.mp4) · [all nine runs, frame times and reproduction](night-4-frames/README.md)

**Sceptic.** Five hundred sleeping bodies behind the camera, four
statues and a timer ending at GPU submission would be cheap. A fast
path could even show the previous tick. Count all 500 separately
from 52 character parts and seven static pieces. Run the four seats,
the rule and all 36 physics substeps. Require motion, projection and
a visible pixel on every object at every tick. Read all 8,294,400
bytes after GPU completion. Compare the timed states and pictures
to a cold film. Compare each character to its empty background.

```text
cargo test --locked --workspace --lib --test render --test sky --test film --test effects --no-fail-fast -- --nocapture
40 passed, 0 failed
cargo build --locked --release --workspace --example jubilee --bin eng
target/release/examples/jubilee
500 moving every tick, minimum 5.783 mm, dimmest peak channel 132, 75 pairs, 4 upright hikers, 8 hands reached above chest
600 frames 6.490 s 92.454 fps, mean 10.816 p50 11.440 p95 12.845 p99 13.871 max 17.136 ms, 1 over 16.667 ms
600 frames 6.335 s 94.718 fps, mean 10.558 p50 10.007 p95 12.686 p99 13.668 max 17.019 ms, 1 over 16.667 ms
600 frames 6.258 s 95.875 fps, mean 10.430 p50 9.582 p95 12.635 p99 13.076 max 24.648 ms, 2 over 16.667 ms
python3 -B scenes/body/jubilee_check.py target/release target/night4/logs/c5-timing7.txt target/night4/c5-final target/night4/c5-second
601 identical PNGs, SHA256 497a9d449c0e3b018abc70dbe0f343fefc17253b870bd8df48d5968b1499f28c
all 600 timed states and RGBA frames match the independent film
minimum changed samples vs empty panels out of 540 per seat [255, 246, 240, 246]
ten-tick intervals with visible motion out of 60 per seat [60, 59, 58, 57]
```

The mean and p95 stayed below 1/60 s. Four of 1,800 frames went over.
Three were the last frame including the final verifier join. The
other was a simulation spike at tick 535. This is GPU-completed
offscreen throughput on the local RTX 3060. It excludes setup and
file encoding. The two full exports separately averaged 30.7 and 31.3 ms.
The two-picture blank reference alone cost 175.0 ms per picture
including startup, over the film budget of 40 ms.

The first version with shared meshes missed p95 at 16.698 ms and
failed the static tile test. The regression reproduced in isolation.
Fixed instance order restored identical draws, including all 391
pictures of the old Chimney Dash film. A later silhouette check found
147 distinct samples of 540 on the orange player at tick 196. It
requires more than 150 per figure every frame. Changed only the four
[panel colours](night-4-frames/panels.png), then repeated all three
measurements and both films. All nine runs had the same state hashes,
ending at `a68601e7757675a1`.

Provisional, chosen unattended. Remove the [0067](../decisions/0067-jubilee.md)
workload to undo the benchmark. Allocate new buffers on each read to
undo [0068](../decisions/0068-readback.md). Restore separate primitive
assets and indirect drawing together to undo
[0069](../decisions/0069-instances.md).

### D5 · Passed in one fresh author session per brief

[Ten games, controls and films](night-4-authors/new/README.md) ·
[full command output](night-4-authors/new/d5.txt) ·
[protocol](night-4-authors/README.md#ten-unseen-briefs)

The sceptic would ask whether an author saw the other games or a failed
first attempt was silently replaced. I committed the ten new briefs at
`a9bbf94` before inviting the first author. Each fresh process got one
sentence, a separate empty directory, the same guide and a local stdio
MCP server. As in D1 the processes share a machine and follow isolation
instructions. There is no filesystem sandbox between them. The original
rooms, guide copies and all ten transcripts agreed with the archive.
There were no replacement authors, restarts of the trial or hints.

```text
python3 -B docs/milestones/night-4-authors/timing.py new --originals
All 10 original room manifests, guide copies and transcripts matched
Median of 10 first playable pairs 289.348963395 s
python3 -B docs/milestones/night-4-authors/score.py new
new 10/10 cold replay pairs
python3 -B docs/milestones/night-4-authors/starts.py new
First two named launches proved the pair for 4/10 games
First launch per proof filename proved the pair for 5/10 games
python3 -B docs/milestones/night-4-authors/captions.py new --earliest
new earliest 20 runs matched, 12452 ticks, 20169 control appearances, 0 clip warnings
python3 -B docs/milestones/night-4-authors/captions.py new
new submitted 20 runs matched, 11915 ticks, 19527 control appearances, 0 clip warnings
```

All ten authors edited their own game after its first playable version.
All 40 window recordings matched their cold proofs across the two
versions. Silencing any required player denied victory. The two
multiplayer games also passed both outcomes in separate host and guest
windows. These used recorded input. No human played or rated the games.

The stricter count misses nine. The first version counted the first
use of each proof filename. The round critic found that this omitted
Reedlight’s four-tick `check.log` at line 44 of [its tape](night-4-authors/new/09/wire.jsonl).
Counting every named launch in order gives four pairs, rooms 02, 05,
07 and 08. Neither rate describes human play.

With a one, three or six tick hesitation in the middle of the winning
input, 9, 9 and 7 games still won before the measured deadline.
[Keeping the controls unchanged for another 660 ticks](night-4-authors/after_wait.py)
resolved all three late ascents in Pearl Run. Luna Duo still needed
a catch, and Reedlight still needed a photo of the goldfinch.

I checked [each mechanic](night-4-authors/challenge.py) independently.
For example, the last 120 poses in Last Chime showed equal opposing
moments and at most 0.003799 radians of tilt. Moving a weight after
119 steady ticks reset the hold. Two different sealed bids in Hedge
Bets gave 25 identical pictures before reveal and different owners
after it. The operator and recordings can read the hidden bids.

The old menu reproduced a verifier error on Enter and Backspace.
The evaluator now checks those two commands separately from text,
rejects 14 malformed packets and reconstructs physical key combinations.
I verified the earlier controls again and [updated the guide](../game-author.md)
after the trial. The submitted games stayed unchanged.

Provisional, chosen unattended. To undo [0070](../decisions/0070-unseen.md),
run the [0040](../decisions/0040-author-trial.md) protocol without the
extra launch and mechanic checks.

### E4 · Passed

The sceptic would ask whether a broken build or an unrelated timeout
could count as a catch. [All 20 edits](night-4-breaks/README.md)
compiled. Each was applied alone in a disposable archive, restored
byte for byte and checked against Git. They span all eight crates.
The first pass exposed eight misses. I added seven tests and strengthened
the existing review check. The two sets of production files are
identical. Before repeating the batch I committed [the expected failing
test names](night-4-breaks/expected.txt) at `337545b`.

```text
python3 -B docs/milestones/night-4-breaks/breaks.py b01d547
before exit 0 passed 111 failed 0
after exit 0 passed 111 failed 0
Detected 12 of 20 missed [2, 4, 5, 6, 7, 8, 9, 11]
python3 -B docs/milestones/night-4-breaks/breaks.py 4d07ca9
before exit 0 passed 118 failed 0
after exit 0 passed 118 failed 0
Detected 20 of 20 missed []
python3 -B docs/milestones/night-4-breaks/compare.py
original 111 green before and after, 12/20 detected, missed [2, 4, 5, 6, 7, 8, 9, 11]
regression 118 green before and after, 20/20 detected, missed []
All 23 expected failures reproduced, including all 15 from the original suite
```

All [44 test logs](night-4-breaks/README.md#reproduce) are saved.
A miss is a surviving edit in the targeted suites. The new checks
cover previous input on a snapshot boundary, an early failure lost
behind a good final reading, a gap in plant observations, normal
directions, joint depth, mutable declarations, Unicode Backspace
and all 18 worst ticks in a queue. In the [altered queue](night-4-breaks/regression/11.txt)
a count of 270 replaced the actual worst tick 523. The
[verifier test](night-4-breaks/test_compare.py) rejected six changes to
the saved output, including an unrelated panic and an omitted renderer.

**Windows follow-up.** The [8e5fee8 job](https://github.com/obsessixnv/auteur/actions/runs/49076107980/job/150960406894)
passed the main suite but reached 60 minutes during the repeat rendering
step. The [next commit](https://github.com/obsessixnv/auteur/actions/runs/49076523580)
passed all six jobs. I downloaded and verified both executables and
the scale and brace traces. All 601 hashes at each of three scales and
1,801 on each push agreed on all three platforms. The separate
[bc0a100 job](https://github.com/obsessixnv/auteur/actions/runs/49077463818/job/150964651996)
also hit the 60-minute limit. Its last visible step was the scale run
and the job log returned HTTP 404. The cause remains open. Moved the
second Windows rendering invocation into the parallel build job.
The identical command on this machine passed 5 film, 9 rendering
and 1 sky test on Vulkan. The main Windows suite retains all its tests.

Provisional, chosen unattended. To undo [0071](../decisions/0071-windows-rendering.md)
put the repeat back after the main Windows test step. To undo
[0072](../decisions/0072-breaks.md) run the listed replacements and
test commands individually. No test or tolerance needs to change.

**Whole workspace after round 5.** The [full local transcript](night-4-breaks/workspace.txt)
includes the opt-in tests and all 60 Cargo test summaries at
`2c609fa`. The renderer used the RTX 3060 via Vulkan. Messages such
as `FAIL contact_distance` come from intentionally broken scenes in
the judge tests. No Cargo test failed, skipped a renderer or was
filtered out.

```text
cargo test --workspace --locked --no-fail-fast -- --include-ignored --nocapture
exit 0, real 5m11.284s, 248 passed, 0 failed, 0 ignored
```

### Independent review of round 5

The fresh critic used only the changes from `cd3ac77` to `2c609fa`
and a copy of that round's executable. They ranked **D5 weakest**.
All ten single author sessions succeeded, but the stricter initial
launch count was overstated. The critic confirmed 1,800 video frames
and 30 seconds of audio and video in each of the three B5 exports.

1. **D5.** [The corrected diagnostic](night-4-authors/new/d5.txt)
   uses chronological launches. The early preview in room 09 makes
   this 4/10. The count by eventual proof filename remains 5/10.
   Replayed all five unfinished delay cases from matching hashes.
   After another 660 ticks without new input only the three Pearl
   Run cases had won. The other two games still needed player action.
2. **B5.** The critic rendered 1,800 pictures from a recording with
   1,799 ticks and made a result linger past a 291-tick recording.
   Both extensions now fail before rendering. An early restart, a
   different result or a changed score during the 60 ticks also
   fails. Reusing the directory for silence retires the previous
   highlight's audio. [The replay](night-4-highlights.py) exercised
   both failures and a valid cut. [Full output](night-4-recut.txt)
   includes two new renders of every game. All three MP4s, WAVs and
   descriptions matched their B5 files byte for byte. All 5,400 PNG
   pairs matched within the new build. Compared with the build before
   C5, 12 Piggy pictures changed by one channel level at one to three
   pixels each. The two other games had no changes.
3. **C5.** An opaque white panel covering the movers passed the old
   brightness check. The new [negative control](../../scenes/body/jubilee_cover.py)
   fails on the first frame. Three [fresh timing runs](night-4-frames/README.md)
   include the additional 300,000 comparisons each. All 600 states
   and RGBA frames per run matched the independent film. Each final
   frame including the verifier join exceeded 16.667 ms. The two-frame
   reference used to check the four figures averaged 166.5 ms at startup.
4. **E4.** A missing-file panic in the correct test could stand in for
   the queue failure. The [verifier](night-4-breaks/compare.py) now
   checks the diagnostic within each panic including both lists of
   18 numbers. The [substitution test](night-4-breaks/test_compare.py)
   rejects the critic's example. These are consistency checks on local
   evidence. The deliberate edits remain reproducible independently.

```text
cargo test --workspace --locked --no-fail-fast --bin eng --test film -- --nocapture
15 passed in eng, 7 passed in film
python3 -B docs/milestones/night-4-highlights.py
eng: --ticks 1800 exceeds the recorded duration of 1799 ticks
eng: --ticks 351 exceeds the recorded duration of 291 ticks
eng: --include result needs the same result and score for a full second after the outcome
351 ticks including 60 after win accepted, 960044 audio bytes
silent replacement in same folder, 60 pictures in MP4, no audio stream or WAV
python3 -B scenes/body/jubilee_cover.py
rejected opaque panel, body 10000 hidden at tick 1 (87,614), foreground [211, 202, 202, 255], without movers [211, 202, 202, 255]
target/release/examples/jubilee
300000 centres compared to the same stage without movers, minimum channel gain 92
91.988 fps, mean 10.871 ms, p95 12.770 ms
96.236 fps, mean 10.391 ms, p95 12.818 ms
92.284 fps, mean 10.836 ms, p95 12.752 ms
python3 -B docs/milestones/night-4-breaks/compare.py
Panic diagnostics matched for all 38 original and repeated failures
```

Provisional, chosen unattended. To undo [0073](../decisions/0073-highlight-boundary.md),
restore the old duration, outcome and audio handling. To undo
[0074](../decisions/0074-moving-centres.md), remove the empty-stage
comparison from the benchmark. Keep the regressions.

## 09:00 Prague checkpoint

At the original cutoff, 23 of 25 rungs had passed. A5 and E5 remained.
The [working branch](https://github.com/obsessixnv/auteur/commits/night/4)
had reached `eadf6f8`. The round 5 critic ranked D5 weakest. Its ten
sessions each produced both outcomes. Four of the ten did so in their
first two launches with named inputs.

The suite already running at the cutoff finished at 09:03 Prague.
The four additional tests include the critic's replay attacks.

```text
cargo test --workspace --locked --no-fail-fast -- --include-ignored --nocapture
252 passed 0 failed 0 ignored
real 4m46.090s
```

No skipped graphics cases were reported.

## Round 6

### A5 · Passed

[5 kg pickup and delivery](night-4-films/parcel.mp4) · [20 kg in tandem](night-4-films/tandem.mp4) · [measurements and commands](night-4-carry.txt) · [independent test](../../crates/cli/tests/haul.rs)

One unconnected box starts on a pair of 1.075 m end supports. The
carriers squat to get their forearms under it, straighten, walk, lower
it onto the work surface, withdraw their arms and step back. The two
carriers walk side by side under one long box. There are no grips,
fixed hands, forces on the box or position edits. The pickup is from a
rack. This says nothing about lifting from the floor or gripping with
fingers.

| Authored start | 5 kg | 20 kg |
| --- | ---: | ---: |
| Lift before walking | 11.03 cm | 10.95 cm |
| Box travel while carried | 10.5469 m | 10.5211 m |
| Mean arm support per person | 49.05 N | 97.77 N and 98.45 N |
| Lowest support in any half second per person | 43.37 N | 66.71 N and 69.91 N |
| Speed at first table contact | 0.1670 m/s | 0.1827 m/s |
| Minimum gap from people in the last second | 23.96 cm | 20.84 cm |

**Sceptic.** A second walker could be along for the ride. A contact
flag cannot tell how much weight it bears. Measured normal and friction
impulses on each carrier, including the elbows. Checked the resulting
change of box momentum on all 2,041 transit ticks per trial. Across
six runs the largest error was 0.000115 N·s. Neutralising either
person's arms prevented a level lift clear of both end supports.
The load rested without human contact for the final second. The camera
shows the clearance and fixed metre marks.

Early short approaches exposed a sideways fall at 6.36 m and a brush
against a 40 cm tabletop. Adjusted foot clearance, knee bend, velocity
feedback and foot placement. The 32 cm work surface gives the arms
clearance and the load less landing room. All 15 short approaches
then completed. The [checks](../decisions/0076-carry.md) were fixed
before the first 10 m run. It passed, as did both ±1 mm floor changes
and the repeat with camera and marks. All six final hashes matched
the preceding runs. All carriers made 44 alternations with zero ticks
airborne. The worst foot accumulated 1.432 m of skid against a limit
of 1.50 m. The walk is slow and still has visible slip.

The two cold films per task matched in all 2,911 state hashes,
2,911 PNGs and the encoded MP4. The first tandem repeat received
SIGTERM. Its replacement rewrote all 2,911 frames before comparison.

The meter also exposed a gravity increment left over after sleep.
The independent drop test first counted gravity during sleep when no
solver ran. A separate sleep test now checks the actual frozen state,
then the first loaded tick on waking. The corrected solver passed
both tests. The eight hill walks kept their previous hashes.

```text
cargo test --workspace --locked --test contact_meter --test trail --test motor --test brace -- --nocapture
24 drops, slide and rest, epoch boundaries included, largest momentum residual 0.0000417 N s
12 passed 0 failed
cargo test --workspace --locked --test haul -- --nocapture
carrier 0 arms neutral, best level lift clear of both supports 0.0000 m
carrier 100 arms neutral, best level lift clear of both supports 0.0000 m
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 33.07s
parcel  tick 2910 hash 04f0af10214dd9dc
tandem  tick 2910 hash 064dd41fdb31c25f
```

[0075](../decisions/0075-contact-impulse.md) and
[0076](../decisions/0076-carry.md) are provisional, chosen unattended.
Undo the former by removing the meter and the independent sleep
cleanup. Undo the latter by selecting the unloaded trail and removing
the two delivery fixtures and arm controller.

**CI follow-up.** The [first run after 0071](https://github.com/obsessixnv/auteur/actions/runs/49081982125)
passed all six jobs. Verified all five artifact digests locally.
Across Linux, Windows and macOS all 601 hashes at each of 500, 2,000
and 5,000 bodies matched, as did both 1,801-hash push traces. This
was commit `2baeaea`, before the loaded walk.

**Replay correction before E5.** The workspace run at `f65ec57` found
eight failures, six in the CLI and two in the rule suite. The sleep
change affected older bodies too. M1 diverged at tick 277, M3 at
272, three M2 checks at 300 and Topple won with
4 points instead of 3. The script parity test also failed at tick 277
and the 600-tick rule trace changed from `fa3d04896c43f397` to
`66a27df69f9082ad`. All three CI platforms and both packaged
programs [showed the same M1 difference](https://github.com/obsessixnv/auteur/actions/runs/49086392684).
Kept every trace, test and tolerance. Restricted the correction to
bodies with explicit mass or load, including an edit at wake. A body
using density alone keeps the old sleep behaviour. Measured free fall
by taking the floor away.

```text
cargo test --locked -p kernel --test contact_meter -- --nocapture
3 passed, four free-fall changes of −0.1635000 m/s
cargo test --locked -p cli --test m1 --test m2 --test m3 --test spread --test haul -- --nocapture
22 passed 0 failed
cmp scenes/m1_hashes_a.txt target/night4/logs/wake-m1
exit 0, 601 lines
```

[0079](../decisions/0079-wake-replays.md) is provisional, chosen
unattended. Undo by clearing all inactive increments and dropping the
transition hook. That would invalidate older recordings.

**After the fix.** Built and unpacked the Linux release program at
`85ec6be`. Repeated the comparison with the saved trace, then the
strong shot and the shutdown checks on the unpacked program.
The [hosted traces](https://github.com/obsessixnv/auteur/actions/runs/49088589195)
matched on all three systems at 500, 2,000 and 5,000 bodies for all
601 ticks. Both standing push traces matched for all 1,801 ticks.
Checked the three downloaded archive digests before comparison.

```text
cargo build --jobs 2 --locked --release -p cli --bin eng
cmp scenes/m1_hashes_a.txt target/night4/wake-release/m1-release.txt
exit 0, 601 lines
outcome won 3
ok tick 400 hash 108ea1b9793880f0
python3 -B crates/cli/tests/shutdown.py target/night4/wake-release/eng
Grid, pointer menu, sound run and sound MCP. All 24 final responses and exits verified.
target/night4/wake-release/eng bench scenes/m1_chaos.scene --ticks 6000
6000 ticks in 1.172 s = 5121 ticks per second
```

**E5 recording in progress.** The original timed build and the build
after [0079](../decisions/0079-wake-replays.md) give different yard
hashes at minute one. Started a full new hour with `85ec6be` at
08:43 UTC. The [first three handovers](night-4-films/handover.mp4)
show players 3, 4 and 5 leaving for 73, 103 and 108 ticks. Player 4's
transport closed without a leave message. The other three guests
continued to send inputs during every absence.

This is a replay from a separate kernel using the same inputs.
The [frame map](night-4-soak/frames.txt) lists the original ticks and
hashes. Only the drawing omits the roof. The replays with and without
the optional snapshot agreed on [all 61 checkpoints](night-4-soak/reference.txt)
and the full digest. The live log matched through minute 11. The
short run or a film alone cannot pass E5.

```text
target/debug/examples/soak --reference target/night4/turnover/first.snap
no network, reference guest_inputs=845711 digest=38203e52e97e055b
cargo run --locked -p cli --example handover -- target/night4/turnover/first.snap target/night4/logs/soak-hour2 target/night4/turnover/take4
live checkpoint 120 f5c935e19cb07054
live checkpoint 3720 760a4740e1243b32
1080 pictures, mean 33.1 ms and worst 1131.5 ms each
1080 pairs of PNGs identical 24090212963d4798aef7e438eb7cf97b4c6d9b341c5e14100ffbb431007ac0a2
MP4 43031106662f65b16588f3cbd62c68a4ca9930b85e288123b6e5afc69466f679
```

[0080](../decisions/0080-turnover-evidence.md) is provisional, chosen
unattended. Undo by removing the optional snapshot, cutaway and offline
checker. One comparison shell received SIGTERM after encoding. Repeated
the run and compared all three directories with `diff -qr`. All files
matched. The separate workspace rerun also received SIGTERM after 139
passes. Started it again from the beginning.

**Complete workspace rerun.** The [first run](night-4-soak/before/workspace.txt)
ended with 251 passed and eight failed. In the [corrected run](night-4-soak/workspace.txt)
every one of those tests passed with its original expectations. The
additional test checks free fall after waking. Both logs replace the
absolute checkout path with `<checkout>` and strip trailing whitespace.

```text
cargo test --workspace --locked --no-fail-fast -- --include-ignored --nocapture
real 5m59.564s
260 passed 0 failed 0 ignored 0 filtered out
```

**CI program check.** Verified SHA-256 for all five artifacts from
[run 49088589195](https://github.com/obsessixnv/auteur/actions/runs/49088589195).
The Windows archive contained one x86-64 PE executable. Its trace and
game checks ran on Windows. The Linux archive preserved the executable
bit. Ran the downloaded Linux program here and compared each full
trace against both local A5 film runs. All 5,822 states matched.
[Digests and command output](night-4-carry-release.txt) identify the
exact programs tested. The Linux package also matched the M1 trace,
Topple and all 24 shutdown cases.

### E5 · Passed

[Raw hour](night-4-soak/hour.txt) · [Results and reproduction](night-4-soak/README.md)
· [Three handovers on film](night-4-films/handover.mp4)

The same host ran for one real hour over TCP on 127.0.0.1. Four guest
processes each drove a separate ball. Player 2 stayed connected. Each
other seat changed hands 60 times. Seeded random stick inputs changed
every 12 ticks. A fresh sequence number on every sample exposed stale
holds. The host received the exact expected control set on each tick.
All four guests were present for 91.53% of measured ticks, with three
active for the rest. No crash, session restart or stuck client.
The longest gap between steps was 81.422 ms against a two-second limit.

**Sceptic.** A fast simulation, idle sockets or reconnects that silently
lose input could all look healthy in a final screenshot. Required a full
3,600 seconds, progress of the actual guest views, fresh processes,
motion and new contacts every minute, agreement on departure and a
cold replay. Verified every checkpoint and the digest of every state
against a separate simulation. The [negative tests](night-4-soak/test_check.py)
reject abbreviated time, an earlier build's complete hour, a relabelled
smoke run, missing acknowledgements and two records changed to agree
on a false hash. This is a windowless network test. The play lobby
still has its original four-person limit.

| Resident memory | Start | End |
| --- | ---: | ---: |
| Host | 34.81 MiB | 405.43 MiB |
| Guest that stayed connected | 34.95 MiB | 33.58 MiB |
| Host and all four guests | 173.04 MiB | 548.19 MiB |
| Separate kernel with no networking | 34.96 MiB | 395.28 MiB |

**Memory grew.** Both hosts of the simulation retain exact replay from
tick zero. The separate kernel reproduced 360.32 MiB of growth without
networking. The live host grew 370.62 MiB. The total counts shared
pages in each process. Sampled before the extra copy for restoration.
There was no memory ceiling in the mission.

```text
cargo test --locked -p net --test rejoin -- --nocapture
two TCP seats, three occupants of seat 3, 8 exact inputs and replay, 608dd4739e1fce25
target/night4/soak2/soak --hour
measured seconds=3600.002192 ticks=216000 all_four=197711 guest_inputs=845711 leave=90 cut=90 returns=180 max_gap_ms=81.422 start_KiB=177196 end_KiB=561348 peak_sample_KiB=561348
HOUR PASS digest=38203e52e97e055b replay from tick 0 through 216120 hash=823d47c4fb00be6b
python3 -B docs/milestones/night-4-soak/check.py
61 checkpoints and all-state digest 38203e52e97e055b match the reference, 1940 contacts, final hash 823d47c4fb00be6b
python3 -B docs/milestones/night-4-soak/test_check.py
Ran 6 tests in 0.184s
OK
```

[0077](../decisions/0077-vacant-seats.md), [0078](../decisions/0078-soak.md)
and [0080](../decisions/0080-turnover-evidence.md) are provisional,
chosen unattended. Undo 0077 by using the fixed lobby and removing the
optional local seat module. Undo 0078 by removing the soak example
and wire driver. Undo 0080 by removing the offline verifier, reference
snapshot option and cutaway film example.

### Independent review of round 6

The fresh critic inspected `eadf6f8..a350b2c`. Both authored deliveries
reached the reported hashes. Three film digests, the workspace totals
and all 61 network checkpoints reproduced. All six jobs at
[85ec6be](https://github.com/obsessixnv/auteur/actions/runs/49088589195)
passed, including the second Windows rendering run.

**Weakest result, A5.** Moving the floor leaves the initial grip
unchanged. The critic moved the 20 kg box forward 11 mm and both
carriers fell. I reproduced a drop at 20 mm. Filed the [positions,
commands and acceptance checks](night-4-load-offset.md). The original
tests still pass. The off-centre pickup is open and takes priority
in round 7.

**E5 evidence fixed.** A jump of 3,603 views during 3,600 ticks, a
contact count of 99,999,999,999 and nearly ten billion metres of travel
all passed the old offline checker. Reproduced each substitution.
Require the exact view count for each connection and reconstruct
motion and contacts in an independent process. All 305 distances and
61 counts matched the unedited hour. The checker now refuses even
a single extra view, 0.1 m or one extra contact.

**E5 transport.** The critic killed a guest in the short run and the
test reported a disconnect. A process crash still fails the timed
test. The separate [read interruption test](night-4-soak/README.md#losing-a-process-in-the-middle-of-input-collection)
now proves an opt-in host can continue with three guests and accept
a replacement. The departing process exits with status 86 after
sending game packets but before its receipt. Repeated 12 times
with the same final state. A late read on the old connection
cannot release the new one. The window lobby remains fixed.

```text
target/debug/examples/soak --activity
sha256sum (independent activity and recorded activity)
bc2168786da084f8abab522f1c5c1ddb3af88aa67962f676bc72aaf7fa371cda
python3 -B docs/milestones/night-4-soak/test_check.py -v
Ran 8 tests in 0.214s
OK
cargo test --locked -p net --lib --test rejoin -- --nocapture
12 passed and 2 passed, 0 failed, 0 ignored
P4 exited 86 before receipt, P2/3/5 continued, P4 [7,8,0,0,-6,-7,-8], all four and replay d14bc86d2d878a41
cargo test --workspace --locked --test local --test jitter --test m5 -- --nocapture
13 passed, 0 failed, 0 ignored
target/debug/examples/soak --smoke
SMOKE PASS digest=26bd32947af01bdf replay from tick 0 through 7320 hash=e0bc59828e948234
```

[0081](../decisions/0081-motion-replay.md) and
[0082](../decisions/0082-interrupted-input.md) are provisional, chosen
unattended. Undo 0081 by removing the activity mode and supplemental
comparisons. Undo 0082 by giving connection-loss handling back to the
socket owner. The original hour and all failure records are retained.

## Round 7

All 25 original tests had passed on the stated fixtures. The round 6
critic ranked A5 weakest. This round challenges the actual pickup with
one rule for both loads. The [original failure](night-4-load-offset.md)
keeps the original world and moves only the box. One millimetre of
difference between two starts changed a delivery to a fall.

**Sceptic.** Centred props and floor shifts leave the relative grip
unchanged. A pair could pass a memorised route and fail to transport
the same loose object when placed at a different depth. Keep every
original test and run each millimetre that leaves the full depth on
the posts. Require pickup, force from both people for every half
second, full distance, set down and separation with the same limits.

**First extended run failed.** [Output through interruption](night-4-rack/first.txt).
The original six deliveries passed. The pair reached the table
from both +11 and +20 mm. The solo 5 kg box tipped from −22 mm at
tick 1492. After 36 completed deliveries, one failed case and one
unfinished case, the shell received SIGTERM. This run cannot qualify.
The −22 mm start now runs in the default suite for both loads.

```text
AUTEUR_SWEEP_RACK=1 cargo test --workspace --locked --test haul -- --test-threads=1 --nocapture
tandem, 20 kg, box shift +11 mm
tick 2910 hash bd7e2d681c1d97b6
tandem, 20 kg, box shift +20 mm
tick 2910 hash ee4ef34af51d4bcb
parcel, 5 kg, box shift -22 mm
crate tipped at tick 1492
exit 143
```

[0083](../decisions/0083-rack-depth.md) is provisional, chosen
unattended. Undo by restoring the nominal reach and old loaded gait.
Keep testing the displaced box. [Compare the first 15 seconds](night-4-films/rack-comparison.mp4)
of the old and adjusted pickup at +20 mm, or watch the
[entire two-person delivery](night-4-films/rack-forward.mp4).

**CI follow-up on E5.** The new partial-packet test initially assumed
a nonblocking accept was ready as soon as the guest connected.
[macOS](https://github.com/obsessixnv/auteur/actions/runs/49095564068/job/151021663878)
returned `None` on the first attempt. Test the empty listener and
wait for a pending connection. Setup now comes out of the same
two-second packet budget. All cut points, malformed inputs and EOF
checks remain. No production transport changed.

```text
crates/net/src/local.rs:231:56
called Option::unwrap() on a None value
test result: FAILED. 11 passed; 1 failed
cargo test --locked -p net --lib --test rejoin -- --nocapture
12 passed and 2 passed, 0 failed, 0 ignored
100 packet tests with 1000 independent connections passed
```

**macOS verified.** [The next hosted job](https://github.com/obsessixnv/auteur/actions/runs/49097177896/job/151026762674)
passed both packet and process tests. Its four final states and replay
also agreed on `d14bc86d2d878a41`.

### A5 · Passed the extended pickup test on the second attempt

[Watch both loads](night-4-films/rack-pair.mp4) · [Measurements and reproduction](night-4-rack/README.md)
· [All judge readings](night-4-rack/trial.txt) · [96 fresh processes](night-4-rack/replay.txt)

Shorter walks exposed sideways falls from −6, +6 and +17 mm for the
pair. The solo walker could lose its balance with a shorter reach
even after fixing −22 mm. Added all four starts to the standard
regression. Both versions spend less time changing feet and correct
roll at the hips. The lighter load leaves more freedom to recover
the intended footprint. Kept strength, rack, table, leg geometry,
route and every judge limit unchanged.

**Sceptic.** The Rust test moves the load before creating the world.
An author actually writes a decimal position. Verified the full
sequence by writing 96 separate worlds and using the CLI for every
one. Both paths start at the same position, have the same digest
over all ticks and end on the same hash. The default tests retain
the original six deliveries and add 16 displaced starts. The larger
run covers both loads at all 45 whole millimetres, plus the original
six. There are 94 distinct starts. Both centred cases run twice.

| Worst case | 5 kg | 20 kg |
| --- | ---: | ---: |
| Shortest carry | 10.5232 m | 10.5057 m |
| Lowest support per person over 30 ticks | 45.48 N | 63.43 N |
| Most support slip per foot | 1.030 m | 1.199 m |
| Fastest table contact | 0.1806 m/s | 0.1993 m/s |
| Smallest final separation from a carrier | 224.6 mm | 199.2 mm |

All 96 deliveries passed. Every carrier made 44 alternations with
zero airborne ticks. In the film the light box starts centred and
the heavier one 20 mm forward. Both come to rest level near the
front of their tables. In the heavier example the centre is 52.81 mm
inside the front edge. The nearest corner overhangs by 80.97 mm.
The boxes remain unsupported by people during the final second.
The [earlier comparison](night-4-films/rack-comparison.mp4) shows
the first adjustment before the change of foot timing.

```text
AUTEUR_SWEEP_RACK=1 cargo test --workspace --locked --test haul -- --test-threads=1 --nocapture
carrier 0 arms neutral, best level lift clear of both supports 0.0000 m
carrier 100 arms neutral, best level lift clear of both supports 0.0000 m
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 549.18s
python3 -B scenes/body/rack.py target/night4/logs/haul-r7-full2 --jobs 8
96 text worlds, 279456 states including tick zero, all trace digests matched.
python3 -B docs/milestones/night-4-rack/test_replay.py -v
Ran 2 tests in 28.485s
OK
```

All 2,911 state hashes matched the CLI in each of two renders of
each of three starts. All corresponding PNGs and MP4s matched.
The [digests](night-4-rack/films.txt) cover the panel sources, the
centred tandem and the 48.516667 s side-by-side film. Eight altered
records failed the replay checks, including exchanging the +20 mm
trace for the +11 mm trace and keeping a true final hash with a false
history. An earlier short calibration also lost its shell to SIGTERM
after 61 of 94 cases. Used complete reruns for both masses.

[0083](../decisions/0083-rack-depth.md) and [0084](../decisions/0084-rack-replay.md)
are provisional, chosen unattended. Undo 0083 by restoring the prior
pickup rule and loaded gait settings. Undo 0084 by removing the
optional file replay and digest. Keep testing every displacement.

### Independent review of round 7

The critic checked `9a4831d..d160205` and ranked A5 weakest. Four
controls reproduced the published traces. Two new starts fell. A
−6.5 mm offset sits between two passing positions. The second case
combined a −22 mm box shift and −1 mm floor shift, which each work
alone. Both pairs lifted the box but lost it around six metres into
the route. I reproduced both final hashes. Filed the [commands,
measurements and new acceptance checks](night-4-rack-review.md).
Corrected the heading that overstated the scope of the 96 runs.

```text
half  tick 1406 box [0.020467542, 1.1860782, 6.204878]
ok tick 2910 hash 9ddd26a8e11c9c6f
both  tick 1406 box [0.080256306, 1.1846977, 6.211817]
ok tick 2910 hash 1109e2a67fdcbabd
```

**Evidence fix.** The critic removed 960 lines of measurements and
the replay still accepted the motion record. I also reproduced the
gap with invented force, distance, slip and timing values. The
[checker](../../scenes/body/rack.py) now verifies the complete judge
output separately from the trajectory. The exact 960-line deletion
and 14 other alterations fail. Both the unmodified Cargo log and
the filed record pass. See [0084](../decisions/0084-rack-replay.md).
Undo the supplemental check with the optional file comparison.

```text
python3 -B docs/milestones/night-4-rack/test_replay.py -v
Ran 2 tests in 22.163s
OK
```

**Workspace after round 7** (private audio sink, before the next gait changes).

```text
cargo test --workspace --locked --no-fail-fast -- --include-ignored --nocapture
263 passed 0 failed 0 ignored
real 8m46.883s
```

## Round 8

### A5 · Loaded feet on a flat floor

**Sceptic.** Why should a change in contact geometry cure the two
drops instead of replacing them with failures one position away?
Can a box be delivered while the carrier walks through the floor?

The [review](night-4-rack-review.md) identified two falls at tick
1406. Before either fall the right carrier hit one shoe against
the other. Before those hits the planted shoe sank into the floor.
An outward swing still lost a box in short testing. On the same
twenty approaches, refreshing contact geometry took the number
of lost loads from three to zero and the deepest penetration from
52.33 to 4.37 mm. The controller, fixtures and motor limits stayed
the same. [Measurements and interpretation](night-4-contacts/README.md).

[0085](../decisions/0085-contact-refresh.md) is **provisional, chosen unattended**.
Undo by restoring the default contact mode in the two delivery worlds
and removing the new fixed field from their director files. Keep
the counterexamples and their physical checks. Other worlds retain
the old mode. Check editing, snapshots, exact continuation and
refusal to change or delete a locked mode.

```text
cargo test --locked -p store --test store -- --nocapture
20 passed; 0 failed; 0 ignored
cargo test --workspace --locked --test m4 -- --nocapture
14 passed; 0 failed; 0 ignored
SHOES=1 WORKERS=9 target/debug/examples/haul <directory> < approaches.txt
old cached 40 lines identical
new fresh 40 lines identical
AUTEUR_RACK_JOBS=10 AUTEUR_SWEEP_RACK=1 cargo test --workspace --locked --test haul -- --test-threads=1 --nocapture
test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 651.69s
536 trials, 536 reached 2910
python3 -B docs/milestones/night-4-contacts/test_grid.py -v
Ran 2 tests in 74.635s
OK
```

The [first full run](night-4-contacts/trial.txt) completed all
536 deliveries. Both controls with one carrier's arms disabled gave
0.0000 m of level lift clear of the rack. The two previous failures
advanced 10.5228 m and 10.5409 m. The [observed ranges](night-4-contacts/summary.txt)
include 534 distinct trajectories. The largest penetration over all
1,608 foot histories was 4.621 mm, the largest measured impulse
between shoes was zero and the largest accumulated slip per foot
was 1.111 m. Both carriers supplied at least 68.71 N in every half
second of the heavy carry, above the 58.86 N limit.

The previous series still uses its original inputs from local commit
`d160205`. One process was interrupted after 89 CLI replays. The
repeat from zero matched every earlier line including those 89.

```text
python3 -B docs/milestones/night-4-rack/test_replay.py -v
Ran 2 tests in 28.117s
OK
python3 -B scenes/body/rack.py docs/milestones/night-4-rack/trial.txt --jobs 4
96 text worlds, 279456 states including tick zero, all trace digests matched.
diff -u docs/milestones/night-4-rack/replay.txt target/night4/r8/old-replay.txt
(no differences)
```

### A5 · Passed the expanded delivery and replay checks

[Watch the 30-second comparison](night-4-films/contacts.mp4) ·
[Recorded cases and close-ups](night-4-contacts/README.md#what-the-camera-shows) ·
[Hashes](night-4-contacts/replay.txt)

**Sceptic.** The in-memory changes could produce different physics
from decimal files. A pair of endpoints could agree despite a fall
in between. Recreate each start as text with the original director
settings. Require the exact final state and a digest over the 2,911
state hashes. An interrupted command left 298 results. Run the entire
comparison again in six groups. Recompute the digest from the saved
trace in every case and compare the earlier rows directly.

```text
python3 -B scenes/body/rack.py --grid docs/milestones/night-4-contacts/trial.txt --jobs 10
interrupted after 298 records, exit 143
rack.read_trials, rack.replay, rack.stage, rack.digest in groups of at most 90
298 previously completed cases repeated byte for byte
536 text worlds, 1560296 states including tick zero, all trace digests matched.
python3 -B docs/milestones/night-4-contacts/observe.py --film
half-old   2911 matched, 42.974 mm below floor at 1309, drop at 1406
half-fresh 2911 matched,  3.999 mm below floor at 628, no drop
both-old   2911 matched, 47.352 mm below floor at 1310, drop at 1406
both-fresh 2911 matched,  4.032 mm below floor at 1904, no drop
python3 -B docs/milestones/night-4-contacts/comparison.py
1 1600,900,60/1,30.000000,1800 b534c6559cbbd6e5c1549beea45b9d969eb9c4f16ccf350431f4c38238f92a91
2 1600,900,60/1,30.000000,1800 b534c6559cbbd6e5c1549beea45b9d969eb9c4f16ccf350431f4c38238f92a91
Both complete cuts match.
```

An early encode stopped during MP4 assembly. The four complete
source films then matched across all 11,644 picture pairs in fresh
processes. The [live observer](night-4-contacts/observe.py) takes
all eight corners of each rotated shoe. Full-tick traces also match
the Linux binary built by [CI on 5288329](https://github.com/obsessixnv/auteur/actions/runs/49101981546).
That comparison includes the two old falls, two corrections and both
centred deliveries. The [contact mode](../decisions/0085-contact-refresh.md)
and its rollback above remain the only change to how the task runs.
The test covers a grid of starts on a level surface. It leaves slip
and overhang visible. No claim is made for every continuous position.

### Independent review of round 8

A new critic read the changes from `a3fb32f` to `8bbb9bc`. It
checked 536 filed pairs and 534 unique trajectories, re-ran both
original falls and corrected starts and confirmed the deepest corner
at 4.621 mm on shoe 132 at tick 584. It also replayed the parcel
with the most slide. All three of its extra off-grid starts delivered.
The comparison film matched its checksum. This was a spot check
of motion. The critic did not repeat all 536 runs or measure forces
independently.

**Could conflicting settings change a replay?** Yes. The director
world reader refused two settings, but the raw scene reader accepted
the last one. Adding `contacts cached` to a saved fresh base changed
the first hash on restore at tick 46. The [parser](../../crates/kernel/src/scene.rs)
now rejects the second declaration, including an identical repeat.
It keeps [legitimate edits](../../crates/kernel/tests/contact_mode.rs)
in their original order. Both single-mode traces still match the
critic's originals.

**Was the snapshot test actually moving?** The body already rested by
tick 38. Keep the existing check at 90 and [add both directions](../../crates/store/tests/store.rs)
of a live change at tick 9. Save at 11. Compare every tick up to 101
to the uninterrupted run and require the motion to differ from the
unedited control.

```text
cargo test --workspace --locked --test contact_mode -- --nocapture
before   1 passed, 1 failed
after    2 passed, 0 failed
eng run double.scene --ticks 5
eng: line 2: contacts given twice
eng resume dup.snap --ticks 90
eng: line 3: contacts given twice
single cached     46 b8a26e7ae0387c07
single fresh      46 f0809ecc96510397
cargo test --workspace --locked --test contact_mode --test store -- --nocapture
2 passed, 0 failed
Cached reproduced 90 ticks, 28 distinct states
Fresh reproduced 90 ticks, 28 distinct states
21 passed, 0 failed
```

This enforces the existing [single setting](../decisions/0085-contact-refresh.md)
and changes no solver parameters. The rollback for the contact
experiment is still to use the default and remove its two director locks.

**Can the next test give a failed delivery a pass?** The critic
made this happen by leaving out the summary and starting another
four-test suite. A digest with 17 digits also passed. A real Ubuntu
log exposed the opposite error. The last result of the film suite
arrived after Cargo printed the delivery executable's name. The
[checker](night-4-contacts/hosted.py) now bounds the section at the
next executable and requires its own test count, all named cases,
completion lines, one full summary, no failure or skip markers and
two complete lines per hash pair. The same requirements apply to
the older three-test log.

```text
python3 -B docs/milestones/night-4-contacts/test_hosted.py 7 151031973777.txt
before   ValueError: moving the result to the next suite was accepted
after    21 altered logs rejected, three copies of the same OS rejected
python3 -B docs/milestones/night-4-contacts/test_hosted.py 8 151041971026.txt
after    21 altered logs rejected, three copies of the same OS rejected
hosted.py 7   Ubuntu 22 matched, Microsoft Windows 22 matched, macOS 22 matched
hosted.check 8   Ubuntu 28 matched, macOS 28 matched
```

[Full checks](night-4-contacts/systems.txt). These test the contents
of supplied logs. A copied file cannot establish who produced it.

**Final retest.** The first full run had 266 passing tests but three
documentation builds could no longer locate dependent crates (E0463)
after another build had updated the kernel. Repeat the complete
workspace with the new parser and active-contact tests and keep other
compiles away from this run. All seven documentation targets passed.
The single-command replay also finished. Its world files, director
files and complete per-tick hashes matched all the earlier groups.

```text
cargo test --workspace --locked --no-fail-fast -- --include-ignored --nocapture
269 passed 0 failed 0 ignored
28 logged final hashes and motion digests matched
python3 -B scenes/body/rack.py --grid docs/milestones/night-4-contacts/trial.txt --jobs 8
536 text worlds, 1560296 states including tick zero, all trace digests matched.
1608 previous world, director and trace files matched byte for byte
8m59.547s
python3 -B docs/milestones/night-4-contacts/hosted.py 8 151041971026.txt 151041971070.txt 151041970799.txt
Source 528832908b8c70c4b3e68fe163ae55682da54ebf
SHA-256 of sorted final hashes and motion digests f446535637eced3206340fcf90f6d0b303cd4f3ee54746f35c0cd47a9523f21a
Ubuntu 151041971026 28 matched
Microsoft Windows 151041971070 28 matched
macOS 151041970799 28 matched
```

[Both packaged programs](night-4-contacts/systems.txt) at `5288329`
also passed archive and executable format checks. CI exercised the
Windows package. Locally the Linux release reproduced all 601 M1
hashes, Topple's win, 24 clean exits and the six full trajectories.

## Round 9

### D5 · Count every launch

A critic of round 5 ranked the sentence trial weakest. An author
can show a win and a loss in a single session after making several
revisions. Can a new author do it on their first two launches,
including every preview and failed startup? In the [earlier group](night-4-authors/new/README.md)
eight opened a process without a recording before their proof runs.
One had no world file and another repeated `50.body`. The updated
[guide](../game-author.md#first-playable-version) puts route planning,
valid files and a first picture inside a full playthrough first.

[0086](../decisions/0086-first-launches.md) fixes the new test before
dispatch. Use [ten more briefs](night-4-authors/strict-briefs.txt)
and the same invitation. Keep the 9/10 threshold, the session result
and the earlier games. Undo by selecting the previous guide and
[0070](../decisions/0070-unseen.md) for future trials.

**Can a test launch disappear?** The earlier relay began recording
after argument validation. Add an [invocation record](night-4-authors/studio.py)
before file and argument checks. [Challenge the order](night-4-authors/test_openings.py)
with an earlier unnamed preview, a different recording, a repeated
one and an attempt with no engine child at all. The first client
fixture failed to initialise MCP. Added the handshake and exercised
three real failed starts followed by a working win and loss.
Only positions 4 and 5 in that series are proofs.

```text
python3 -B docs/milestones/night-4-authors/openings.py first
first two starts proved both endings for 0/10 games
python3 -B docs/milestones/night-4-authors/openings.py repeat
first two starts proved both endings for 1/10 games
python3 -B docs/milestones/night-4-authors/openings.py new
first two starts proved both endings for 0/10 games
python3 -B docs/milestones/night-4-authors/test_openings.py -v
test_real_launcher_records_startup_errors ... ok
test_require_the_first_two ... ok
Ran 2 tests in 3.039s
OK
```

The old counts are lower bounds on the number of launcher entries.
The old archives have no record of an error before reaching the relay.

**Can a valid value look like a server error?** The frozen scorer
rejected Vesper Glass after `eng live` had returned a win twice.
Its search for the substring `error ` had matched a value printed
as `value outer_error -2.958…`. The [actual protocol](../../crates/mcp/src/lib.rs)
ends a failed command with an error line. [The replay check](night-4-authors/score.py)
now recognises that line and also requires **two** full, matching
result and status pairs at the requested tick. Keep every author
entry and the original starting files. No changes to the rules,
engine, guide, invitation, launch count or timed replies. The
observatory's original startup failure still counts against D5.

```text
python3 -B docs/milestones/night-4-authors/score.py strict 2
original replay check   strict 0/1 cold replay pairs
corrected              02   295.07s  won  575 a20062dcd068291b  lost 1530 2be6c6011a1586cc
python3 -B docs/milestones/night-4-authors/check_score.py
outer_error and a caption with error in it accepted as data
13 invalid live responses rejected in addition to the 9 previous checks
python3 -B docs/milestones/night-4-authors/score.py first
first 10/10 cold replay pairs, median 230.66 s
python3 -B docs/milestones/night-4-authors/score.py repeat
repeat 10/10 cold replay pairs, median 222.33 s
python3 -B docs/milestones/night-4-authors/score.py new
new 10/10 cold replay pairs, median 289.35 s
```

### Round 9 · Ten fresh authors

These are the initial results before the [round 9 review](#independent-review-of-round-9).
The review found an additional delivery edit and a second early gameplay failure.

**D5, stricter follow-up. Failed.** All ten invitations used the same
engine, guide and commit. Each author was alone with a different
[unseen sentence](night-4-authors/strict-briefs.txt), the guide and MCP.
No coaching, replacement author or second invitation. The
[launch counter](night-4-authors/openings.py) counted the two startup
errors. Room 02 reused body 210. In 03 the screw model's scale was below
the allowed minimum. Each author fixed their own game during the session.

A sceptic could point out that a win and a loss can both be true even if
the player can cheat. In [Fanfare](night-4-authors/strict/04/NOTES.md)
an extra recording passed the parade through both bridges on the first
revision. The author independently repaired it. The same inputs now
stop at the first one. [Compare the two frames](night-4-authors/strict/04/truss.png).
This already limits the credible first-launch count to seven.

```text
python3 -B docs/milestones/night-4-authors/openings.py strict
strict first two starts proved both endings for 8/10 games
exit 1
python3 -B docs/milestones/night-4-authors/timing.py strict --originals
All 10 original room manifests, guide copies and transcripts matched
Median of 10 first playable pairs 302.236358192 s
frozen score.py from 3e2824b, strict
strict 7/10 cold replay pairs
exit 1
python3 -B docs/milestones/night-4-authors/score.py strict
09 failed 09 final files unproven
10 failed 10 final files unproven
strict 8/10 cold replay pairs
exit 1
python3 -B docs/milestones/night-4-authors/delivery.py --collect
09 won 2 441 6619cac180f27133 independent MCP + live. Author channel 1974284 added ['test.log']
09 lost 0 531 50b279fabad10af2 independent MCP + live. Author channel 1974960 added []
10 won 3 349 17dc7ee14a509de9 independent MCP + live. Author channel 1977754 added ['replay_check.log']
10 lost 2 1135 e853f579bb860d44 independent MCP + live. Author channel 1978066 added []
Both final tapes remain uncertified. All four submitted outcomes independently replayed.
```

Rooms 09 and 10 both had clean first pairs. Both authors wrote an
additional test log before reading their later winning status. Their
delivery tapes therefore failed the unchanged-files test. The separate
inspection checked the claimed results against the submitted files and
did not change the score. [0086](../decisions/0086-first-launches.md)
keeps the two measurements separate. Undo by leaving out the additional
inspection. [0087](../decisions/0087-review-sound.md) adds the sounds
the games requested to the review films. Undo by running `films.py strict`
alone. Sample films include [Clockwork Quartet](night-4-authors/strict/06/win.mp4)
and [Soup Stop](night-4-authors/strict/08/win.mp4).

### D5 · Challenge each mechanic and the review films

[Play all ten games](night-4-authors/strict/README.md) ·
[Read the objections](night-4-authors/strict/challenges.md) ·
[Check the commands, failures and hashes](night-4-authors/strict/d5.txt)

**Could the two recordings be the only working paths?** Run a separate
[probe for each game](night-4-authors/mechanics.py) on both the first
proven build and the submitted files. The bridge counterexample keeps
this check red. In the submitted games, backing away left the lens
where it was, 119 consecutive ticks of focus lost, and reversing the
same stamps spoiled a sheet. The island budget balanced over six
nights. Holding a chord lost. All 19 puzzle cells had a distinct piece
covering them. A short chop failed. Both cooks had to act. Reading
the actual lamps narrowed the vault from 1,296 combinations to a
single answer before the winning guess. The pinball hit all three
bells, two after a flipper stroke. Removing either stroke blocked
the win.

The first pinball probe assumed that a flipper always hits a falling
ball. The left flipper actually caught a ball rising at 2.43 m/s
after a passive bounce. Check relative approach, contact distance
and gain in speed. At a drain the ball leaves the view immediately.
Check the last visible state under gravity against the drain line
and the three physical ball indicators. An extra
[timing sweep](night-4-authors/bell_timing.py) found 44 wins with the
same two strokes at 169 pairs of offsets. One extra tick delayed a
win. Three and six ticks lost a ball. Only the right stroke required
one of four offsets in the sweep.

```text
python3 -B docs/milestones/night-4-authors/mechanics.py
20 revisions checked, 1 failed [(4, 'first', ['The bridge let the line through on the detour.'])]
exit 1
python3 -B docs/milestones/night-4-authors/captions.py strict --earliest
strict earliest 20 runs matched, 18297 ticks, 26144 control appearances, 0 clip warnings
python3 -B docs/milestones/night-4-authors/captions.py strict
strict submitted 20 runs matched, 18330 ticks, 26169 control appearances, 0 clip warnings
python3 -B docs/milestones/night-4-authors/duo.py --strict 4 8
04 won 1160 8dd67ae2d8078282 both windows, every held action and replay match
04 lost 599 85f4b739f2cc61a2 both windows, every held action and replay match
08 won 1091 e021e2f0c97435e5 both windows, every held action and replay match
08 lost 1800 faaf1364295f575b both windows, every held action and replay match
python3 -B docs/milestones/night-4-authors/bell_timing.py
Wins by tick 1009 44 / 169
Winning right offsets [-3, -2, 0, 1]
Winning left offsets [-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6]
python3 -B docs/milestones/night-4-authors/check_guide.py
Guide example accepted 10 deliveries and rejected 6 incomplete or duplicate examples
02 ValueError: 210.body on lines 497 and 509 | eng: game.world: line 509: `210.body` is given twice
03 eng: game.world: line 134: 44.model models/disc18.gltf: model scale 0.0081 outside bounds 0.01..100 m for longest side
03 scratch copy, changed only disc18.recipe to scale 1. ok tick 0 hash 9c3b4b5396621ecf
```

All forty scripted window runs reached their recorded states. Two
separate cold renders of every game and route matched on all 36,667
frames including tick zero. The [nine soundtracks](../decisions/0087-review-sound.md)
combine 223 actual cues with unchanged video. Galewatch requested
silence. Scripted inputs and an isolated sound device leave human
play and speakers untested. The linked output notes interrupted
capture jobs and the completed rechecks.

The [revised guide](../game-author.md) shows how to check for repeated
IDs, use the right scale, draw a changing letter history, keep buttons
distinct and avoid writing a new test recording during a proof. Two
authors reported confusing scale. The smallest dimension of a model
can be tiny. The longest side must still reach a centimetre after all
scale factors. Running those examples against the original failures
changed no author evidence. Undo by restoring the guide from
`3e2824b`. Neither the game engine nor the director's scores changed.

### Independent review of round 9

A fresh critic read only `3e4acbb..44830e3`. They ranked **Fanfare's
cooperation** weakest. [Review output and replays](night-4-authors/strict/review.txt)
cover the following findings. The [archive](night-4-authors/strict/README.md)
keeps the original submissions.

**One player can leave. Failed.** Keep the pilot's original inputs.
Hold haul from tick 61 to 82. Player two finishes before the first
obstacle and the team still wins. The extra tick between a loss and a
win gives just enough clearance. The critic's second route hauls
from 61 to 79 and 915 to 934. It never lowers the basket. Both
bells still ring and the state hash at the finish is identical to
the intended winning route. This is a counterexample to inferring
the quality of play from an ending hash. The [mechanic tests](night-4-authors/mechanics.py)
now fail on both balloon revisions. The same objection to Soup Stop
failed. Let either cook stop after the first recipe and the other
one cannot finish a second order.

**Can two late taps spend four mistakes?** Yes in the first
Clockwork Quartet. Move the first drum and wood notes to 203 and
239, eleven ticks late, and release at 208 and 244. The first
build loses with four misses. The submission wins with 30 hits and
two misses. This reduces the first two launches that survived
the objections from seven to **six**. The raw launch count is still
eight. The 9/10 target remains failed.

```text
python3 -B docs/milestones/night-4-authors/mechanics.py
P2 hauls once for 20 ticks then leaves. lost 400 e6137bcc47db2832
P2 hauls once for 21 ticks then leaves. won 500 67e1ea92231c3472
Two hauls, no lowering. won 600 8dd67ae2d8078282 same state as the recorded win True
Two notes each 11 ticks late. Misses [2, 4] ending lost 0 48d0797e7b98298b
Two notes each 11 ticks late. Misses [1, 2] ending won 30 7e319707ed57bd37
20 revisions checked, 3 failed
exit 1
```

**Can a transcript keep credit after most replies disappear?**
The previous scorer accepted room 01's first winning channel with
every reply but number 15 removed. It also accepted a one-tick
request in place of a 395-tick step. [0088](../decisions/0088-complete-evidence.md)
checks the full message exchange and cumulative tick through exit.
A separate cold process matched the hashes at 509 tool observations.
The two roles share a channel when the earliest build was also
submitted. Undo the new scoring method for comparisons by reading
the original output at `44830e3`.

**Which status and which exit?** The gallery used the first
terminal status. I had described that as the last. For example,
Vault 9 won at tick 441 but kept running through tick 510. Both
hashes and the intermediate one now have independent MCP and live
replays. Room 01 added an extra log after reporting its loss but
before the process exited. Its delivery now joins 09 and 10 as
rejected. All six routes still matched at each of their fourteen
terminal statuses when inspected separately. **Seven** author
delivery tapes pass. This is independent of which games worked
at first launch.

The same new check found an already documented late render error
in Chimney Dash in the earlier repeat group. Preserve the
[old reference](night-4-authors/repeat/07/score-before-review.json)
and select the later clean proof in the same original tape. The
first pair, game, recording, tick, score and state agree. The new
final proof time is 280.79 seconds. No author was recalled. All
three earlier batches still have ten clean pairs.

**Could another game's pictures pass the soundtrack check?**
The critic spliced Last Light pictures into a Bell Tower film
with genuine cues. The old check accepted it. [0087](../decisions/0087-review-sound.md)
now compares the entire video stream against an independent render
before and after mixing, including the silent branch. Reproduced
all 7,668 frames in the ten review clips and matched the opening,
middle and ending samples to their sheets. Both wrong-game tests
now reject the substitutions. Undo by using the silent output from
`films.py` and omitting the review copy.

```text
test_exchange.py before   Ran 2 tests, FAILED (failures=8)
test_exchange.py after    Ran 4 tests, OK
test_openings.py          Ran 2 tests, OK
score.py strict           strict 7/10 cold replay pairs, exit 1
delivery.py               Three deliveries remain uncertified. All six submitted routes matched through the last status.
endpoints.py              38 distinct channels. 509 observations including repeated roles {'status': 187, 'film': 184, 'step': 138}
test_review_audio.py      Ran 3 tests in 25.355s, OK
review_audio.py --verify  10 380 frames unchanged, 7 cues, correlations 0.999960 0.999983 569feb7a2266adbd8665aa054c707dbe35d6d3a28e1935f8124223e3e09b9976
```

## Round 10

### D5 · Can the second player leave as soon as the game starts?

The round 9 critic ranked cooperation in Fanfare weakest. Preserve
the [submitted game](night-4-authors/strict/04/NOTES.md) and its
score. The new [test and choice](../decisions/0089-fanfare.md)
apply only to a separate playable edition. The director can undo
this by using the archived game directly.

**The basket has to move throughout the flight.** [The builder](night-4-fanfare/build.py)
lowers both bells by 34 cm, makes ringing them part of the objective
and moves the controls down to leave the clappers visible. It reads
the original game, checks its revision and the two recording digests
and makes a separate copy under `target`. The two players' overlapping
inputs exposed a mistake in the first test driver. Pair each press
with the release from the same seat. Keep the two original input
recordings byte for byte.

```text
python3 -B docs/milestones/night-4-fanfare/geometry.py
Line length ceilings at roofs (m) [1.965, 1.795, 1.695]
Line length floors at bells (m) [2.105, 2.105]
Smallest separation (m) 0.14
Basket hit 200 at tick 434 overlap 0.03329 m. Line 2.44 m.
Basket hit 210 at tick 831 overlap 0.04552 m. Line 2.44 m.
1160 poses. Minimum clearance per obstacle (m) [0.535, 0.56, 0.365, 0.29, 0.265]
python3 -B docs/milestones/night-4-fanfare/offsets.py
Successful timing variants 25 / 25. Removing one action cost the game 10 / 10.
At tick 333, 25 distinct states. Heights [0.6114, 0.9942, 1.3749, 1.7494, 2.1065] m, line lengths [1.646, 1.862, 2.078, 2.294, 2.44] m.
Original short won 500 5 0 0 67e1ea92231c3472
Original two won 600 5 2 0 8dd67ae2d8078282
```

Even a pilot at the height limit cannot get over the first roof
with the line long enough to reach either bell. Each of the next
two roofs needs an even shorter line. There is no timer checking
whether someone pressed a key. Each bell disappears on the first
actual overlap with the basket.

### D5 · The separate two-bell course passed

**Sceptic.** A sequence that only works on the exact recording or
hides the basket behind the controls teaches little about cooperation.
All 25 combinations of early and late inputs won. The first launch
hint covered 3.4 pixels of the basket. Moving the hint down gave it 12.6 pixels of
clearance. The clapper clears the controls by 3.029 pixels. The first
film runner also failed to import its window helper. Giving the seat
and timing tests distinct module names fixed the collision.

[Play Bell Run](night-4-fanfare/README.md) · [Win](night-4-fanfare/win.mp4) · [Late winch](night-4-fanfare/lose.mp4) · [Early departure](night-4-fanfare/short.mp4) · [All measurements](night-4-fanfare/checks.txt)

```text
python3 -B docs/milestones/night-4-fanfare/seats.py
win won 1160 178024f373837ccc both windows, every held action and replay match
lose lost 599 05f0c619876fb536 both windows, every held action and replay match
short lost 464 fbbe7ede932b695d both windows, every held action and replay match
python3 -B docs/milestones/night-4-fanfare/movies.py --write
win 1221 states and pictures matched, PNG digest 132bf6599955913a5cce04106c91ce090895cb9db4c324fdf4f8453fdb0cbcf2
lose 660 states and pictures matched, PNG digest 4e2719f00de47d08bf6ee21a1ce2447f71291ceb0b4a320d1c87bf1f8eb1542b
short 525 states and pictures matched, PNG digest cf19f644a4f1a7e02ab00ab6a891c58230569b24070d7fa566b8faaa53bfb82e
```

All six sound cues matched the recorded game. The lowest correlation
after encoding was 0.999995. Both local windows used scripted inputs.
A person with a physical controller has yet to play it. The
[author guide](../game-author.md#first-playable-version) now tests
what happens after one player leaves. The original D5 shortcut and
the stricter first-launch result stay failed. Use the submitted
course directly to undo [0089](../decisions/0089-fanfare.md).

### Round 10 critique · Independent decisions and visible contact failed

A fresh critic tried to break `015b865..f602495`. The weakest claim
is cooperation. The pilot can call one rhythm for both seats. Even a
delay of 50 ticks gives full points. The second player must be there
but can just copy the pilot. With vent held from 319 to 367 a separate
problem appears. A visible cap goes inside the basket for 19 ticks.
The game calls a miss and asks for more line when there is none left.
One extra tick of vent wins. Filed both with a [reproducer](night-4-fanfare/review.py).
The reviewer verified the film hashes and filmed the miss. A further
cold run here reproduced the three MP4s and contact sheet byte for byte.

```text
python3 -B docs/milestones/night-4-fanfare/review.py
copy 0 won 600 5 2 0 178024f373837ccc
copy 30 won 600 5 2 0 178024f373837ccc
copy 50 won 600 5 2 0 178024f373837ccc
both -12 won 600 5 2 0 178024f373837ccc
both 0 won 600 5 2 0 178024f373837ccc
both 12 won 600 5 2 0 178024f373837ccc
vent 368 won 600 5 2 0 178024f373837ccc
vent 367 at 462 lost 100 6a40d23e21fcc211, line 2.44 m
cap overlap ticks 438 to 456, maximum 0.07300 m, bell gap 0.00300 m
```

**Windows paths, fixed locally.** Using native path separators changed
the submission digest from `72ab8688` to `3e9ebf1b` and prevented the
game builder from finding its rule. Preserve the archive convention
of forward slashes, including on Windows. The first path test used
unsortable mock files. Its replacement tried to read every room from
04 until each checkout enumerated its own files. All 40 original
revision digests now match with both path conventions. CI will run the
same [test](night-4-fanfare/test_build.py) including three real game
processes. Undo via [0089](../decisions/0089-fanfare.md#review).

```text
python3 -B docs/milestones/night-4-fanfare/test_build.py -v
test_local_endings (__main__.Course.test_local_endings) ... ok
test_windows_checkout (__main__.Course.test_windows_checkout) ... ok

----------------------------------------------------------------------
Ran 2 tests in 3.928s

OK
win won 600 1160 178024f373837ccc
lose lost 250 599 05f0c619876fb536
short lost 100 464 fbbe7ede932b695d
```

## Round 11

### D5 · Can the pilot and winch operator win by copying each other?

The round 10 critic ranked the shared rhythm weakest and found a
visible hit going uncounted. [Decision 0090](../decisions/0090-duet.md)
sets the tests in advance. Keep both earlier versions and try a
separate course. Omit the new module to undo it. No change to a
recorded author score.

**The basket has to rise while the pilot stays low.** The first cut
put the high bell inside the burner's outline. A smaller blue bell
now fits between the burner and the raised basket. The 650-point route
touches it at tick 982 instead of 986. At this height the [bridge
calculation](night-4-fanfare/duet/proof.py) also excludes short
repeated taps on copied controls. The low and high ring can only
happen with the balloon under the bridge, even after shifting either
stream 50 ticks. The controller never compares input histories.

```text
python3 -B docs/milestones/night-4-fanfare/duet/proof.py
Bridge [31.000, 40.600] m, including both shifts and history [31.366, 40.144] m.
Height band 0.06000 m. |v| <= 0.0329565 m/tick.
Line length must go from >= 2.0290 to <= 1.7290 m.
Required haul >= 0.30000 m. Copied controls at most 0.22850 m. Margin 0.07150 m.
python3 -B docs/milestones/night-4-fanfare/duet/controls.py
category total won lost
win 1 1 0
lose 1 0 1
copy 101 0 101
old-copy 3 0 3
old-both 3 0 3
omit 10 0 10
start 20 20 0
duration 20 20 0
independent 25 25 0
graze 4 3 1
shortcut 7 0 7
late 1 0 1
unexpected 0 []
```

The [196 runs](night-4-fanfare/duet/controls.py) cover both old
copied rhythms, the new pilot copied up to 50 ticks in either
direction and a late winch. They include the original visible miss
at ticks 319–367. It now rings. Vent until 365 and the pilot has
to descend farther.

### D5 · The separate three-bell course passed its controls and contact tests

[Play Duet](night-4-fanfare/duet/README.md) · [Win](night-4-fanfare/duet/win.mp4) · [Copied input](night-4-fanfare/duet/copy.mp4) · [Cap contact](night-4-fanfare/duet/cap.mp4) · [Miss](night-4-fanfare/duet/miss.mp4) · [All measurements](night-4-fanfare/duet/checks.txt)

**Sceptic.** The inputs may differ by accident, or only the middle
of a bell might count. The bound covers repeated taps with one fixed
delay in either direction up to 50 ticks. The [input checks](night-4-fanfare/duet/controls.py)
also try a different rhythm. Only the cap touches the basket at tick
438. Keep the struck bell visible until the next picture. Moving one
part into reach at a time in fifteen [temporary worlds](night-4-fanfare/duet/parts.py)
confirmed every piece can ring alone. Each earned 50 points exactly
once. The [author guide](../game-author.md#first-playable-version)
now includes a copied-input test.

```text
d=docs/milestones/night-4-fanfare/duet
python3 -B "$d"/measure.py
Winning contacts [(434, 2.44, [200]), (899, 2.44, [210]), (982, 1.6119999999999992, [220])]
1360 ticks. Minimum obstacle gaps (m) [0.535, 0.56, 0.365, 0.06, 0.265]
cap contacts [(438, {201: 0.024908217974924457})]
miss contacts []
miss 463 LOST! P1 VENT MORE TO REACH THE LOW BELL
short contacts []
short 465 LOST! LOWER THE BASKET TO RING THE BELL
copy contacts []
copy 1013 LOST! P2 REEL UP FOR THE HIGH BELL
python3 -B "$d"/parts.py
All 15 parts rang alone in separate test worlds.
python3 -B "$d"/show.py windows
win won 1360 942af62e9854c10e both windows, every held action and replay match
lose lost 599 ef35f6223bed60de both windows, every held action and replay match
copy lost 1013 d21630de3c4cf965 both windows, every held action and replay match
cap won 1360 2ca377a6c266b4ce both windows, every held action and replay match
miss lost 463 2a0719a559ae2bb8 both windows, every held action and replay match
short lost 465 25440f67a8b940de both windows, every held action and replay match
```

All six films matched through every tick and picture in two cold
captures, 5,626 pairs. The 15 sound cues matched after encoding,
lowest correlation 0.999687. On the earlier two-bell course the
route, geometry, offset, seat and movie checks gave byte-identical
output. Its [new archive and playback check](https://github.com/obsessixnv/auteur/actions/runs/49112465762)
passed on Windows, Linux and macOS.

The bounds concern copied directions under a constant delay. These
are scripted trials. They do not measure human play or establish
that one person could never play both seats. The original D5 rates
and the failed first-launch objections are unchanged. Undo via
[0090](../decisions/0090-duet.md) by playing the two-bell course.

### Round 11 critique · Identical press times can still win

The critic checked `6bcd8bd..680a4eb`. The bound on a fixed
shift of both press and release still holds. A broader claim that
the players cannot share a rhythm fails. I reproduced both of the
critic's input logs byte for byte and [published the constructions](night-4-fanfare/duet/rhythm.py).
The matched controls use exactly the same taps but release together.
The difference in time held accounts for the entire net haul.

```text
python3 -B docs/milestones/night-4-fanfare/duet/rhythm.py
22 pairs. Release 0 ticks later. Net haul 0.000 m. lost 400 4327e06b8e3c48f1
22 pairs. Release 1 ticks later. Net haul 0.792 m. won 650 c79f94e38bf876fe
4 pairs. Release 0 ticks later. Net haul 0.000 m. lost 400 2aa88187d5b8b4bb
4 pairs. Release 6 ticks later. Net haul 0.864 m. won 650 3d4edec642a9f416
```

All six films also matched the committed bytes on another pair
of cold runs. The guide example accepted all ten submissions and
rejected all six malformed worlds. The two real launch errors still
reproduced. The six first-launch and exchange regression tests
passed. No change to the author counts.

**More ways to share a rhythm.** A five-move winch sequence at 90%
of the pilot's duration wins 650. Removing the time compression
loses 400. A single different release also wins. Holding vent while
pressing heat cancels the pilot's command for 143 ticks. Both cases
replayed with the critic's exact command streams. They remain
outside the fixed-shift result.

**Loss advice corrected.** The previous rule blamed the winch
whenever the line had any travel left. Check the actual top of
the bell against the lowest available altitude and the longest
available line. If the team has already reached its limits, advise
an earlier approach. The new [picture pairs](night-4-fanfare/duet/advice.png)
show the previous message on the left. Each frame matched twice.
The [new tests](night-4-fanfare/duet/hints.py) failed before the
correction. The original 196 results, pose checks and fifteen
isolated contacts still match exactly. Undo by restoring the
messages and miss rule at `680a4eb` as recorded in [0090](../decisions/0090-duet.md).

```text
python3 -B docs/milestones/night-4-fanfare/duet/rhythm.py
same speed lost 400 6dae2aa577ca5c0d
90% duration won 650 40972cfc359979c5
same releases lost 400 6dae2aa577ca5c0d
one early release won 650 942af62e9854c10e
python3 -B docs/milestones/night-4-fanfare/duet/hints.py
short 463 lost 100 1b71040bc0d0c34e LOST! P1 VENT MORE TO REACH THE LOW BELL
full 463 lost 100 e8713a9afb928922 LOST! P1 VENT MORE TO REACH THE LOW BELL
vent+2 1360 won 650 9f58e8a72aaf7b7e WON!  FIVE GATES AND THREE BELLS
both-at-stop 463 lost 100 1a3c106080c7522f LOST! VENT AND LOWER EARLIER FOR THE BELL
lower-earlier 1360 won 650 06079472bf083fbb WON!  FIVE GATES AND THREE BELLS
high-late 1012 lost 400 752a2ce5c703315d LOST! P2 REEL UP EARLIER FOR THE HIGH BELL
high-earlier 1360 won 650 40972cfc359979c5 WON!  FIVE GATES AND THREE BELLS
```

**Independent timing errors, open.** The critic ranked the timing
claim weakest. The first 25 checks shifted each seat as a whole,
and 20 other checks moved one hold at a time. A late launch combined
with an early descent or climb loses. I confirmed each loss in
`eng live`. [The additional recording](night-4-fanfare/duet/spaced.log)
keeps the same hold durations. Lower six ticks later both times
and heat twelve ticks later for the last roof. The failure cases
then win. Leave the first recording and all its checks intact.
[The new test](night-4-fanfare/duet/jitter.py) tries every sign
combination on ten holds, each early or late by 12 ticks, including
launch. A loss makes that test fail. The two recordings have
independent results. Undo by using just the original as in
[0090](../decisions/0090-duet.md).

```text
Each row shows the other early holds, tick, results just before and at that tick, then the state at tick 1372.
original (2, 3) 308 playing lost 55e930a16294a5ab lost 0 fa4079d4e47ae781
original (6, 7) 706 playing lost 0cc74e560ae54974 lost 250 3a85eccc4018d705
original (9,) 1096 playing lost b63e78f97caebfc0 lost 450 385778671799d996
spaced (2, 3) 308 playing playing f2968dfd9373c940 won 650 979f018bc63e4aec
spaced (6, 7) 706 playing playing a588ebbf756abf18 won 650 979f018bc63e4aec
spaced (9,) 1096 playing playing 588c649a2bd29b59 won 650 979f018bc63e4aec
```

All six two-process games, held controls, soundtracks, films,
contact sheet and frame checks matched again after the hint fix.
The [hash notes](night-4-fanfare/README.md#counterexamples-and-reproduction)
now explain that the active spark effect changes the state. The
tick itself is reported separately.

**Timing results.** [The first recording](night-4-fanfare/duet/original.txt)
failed. All three groups of misses occur in the engine, matching
the critic's model. [The second recording](night-4-fanfare/duet/spaced.txt)
passed every combination. Each case started a new engine. The
first attempt on the earlier recording exited with signal 15 after
259 rows. I repeated the entire run. Both recordings still produce
`942af62e9854c10e` with the original start times, before introducing
the independent errors.

```text
python3 -B docs/milestones/night-4-fanfare/duet/jitter.py original --workers 6
original 1024 runs 656 wins 368 losses
lost 0 hit 2 count 128
lost 250 hit 2 count 96
lost 450 hit 1 count 144
won 650 hit 0 count 656
exit 1
python3 -B docs/milestones/night-4-fanfare/duet/jitter.py spaced --workers 4
spaced 1024 runs 1024 wins 0 losses
won 650 hit 0 count 1024
exit 0
```

The test moves ten holds, keeping their durations. Its cases are
the extremes of the grid. It makes no claim about every intermediate
time or every combination of early and late releases. The original
failing check stays executable. Use the original recording alone
to undo the alternative.

## Round 12

### A2 · Why does moving a flat floor by a millimetre topple the walker?

The round 2 critic ranked A2 next after the lobby falls that were
fixed that round. The [four flat-floor failures](night-4-flat-floors.md)
still have no remedy. [Decision 0091](../decisions/0091-flat-balance.md)
keeps the original runner and full test alongside the new cases.
Undo by using the original flat walk. Do not select different gains
for different floors.

**Contact refresh alone does not work.** On only the first 420
ticks with the old controller, reusing contact geometry loses
three of five starts by the seventh second. Recomputing it every
tick also loses the original. These are [short runs](night-4-balance/approach.py).
None tests a full ten metres and a stop.

```text
python3 -B docs/milestones/night-4-balance/approach.py
contact case pelvis_heights_each_second x420 y420 z420 hash420
cached normal 0.936 0.954 0.945 0.917 0.947 0.953 0.941 -0.0020 0.9407 7.8812 d0b18dfb9fc4952d
cached centre 0.936 0.953 0.944 0.829 0.350 0.530 0.479 -1.4621 0.4786 3.8841 25b443e51704b01f
cached depth 0.936 0.953 0.946 0.920 0.956 0.960 0.862 0.3099 0.8616 7.4950 888e6de910b92944
cached left 0.936 0.953 0.944 0.931 0.541 0.467 0.508 1.6005 0.5081 5.3514 f769ae1a87a0fe2f
cached right 0.936 0.952 0.946 0.922 0.932 0.941 0.203 1.2913 0.2029 6.7014 8ad62d029afb766f
fresh normal 0.936 0.953 0.948 0.921 0.881 0.357 0.115 -1.5627 0.1150 4.5631 f6adcfb33f81c834
fresh centre 0.936 0.953 0.947 0.914 0.947 0.964 0.798 0.1436 0.7981 7.2436 ac02ce38124e0d19
fresh depth 0.936 0.952 0.948 0.923 0.691 0.529 0.277 -1.4201 0.2774 5.0679 d0ab0a0d1f954c2d
fresh left 0.936 0.953 0.949 0.903 0.946 0.968 0.187 1.5063 0.1868 7.5154 d1ff00ca52fdcc79
fresh right 0.936 0.953 0.949 0.924 0.888 0.518 0.515 -1.5716 0.5155 5.0623 f27f8e3b26e421d2
```

The calibration probe now reads the height of the lowest corner
directly from both shoe rotations. In the failed centre shift, the
pelvis had already rolled nearly 0.1 radians by tick 192. Two feet
can be in contact and the torso can still be falling. Moving the
old lateral correction earlier alone gave no stable setting across
three short approaches at 25, 27 or 28 steps. Check balance and
forward progress together.

**Can the walker coast past a short stop check?** The
[test](../../crates/cli/tests/stride.rs) judges the same 780 ticks,
then keeps observing the next 600. Every drive must have a reading
at each tick, including the stop. On the old unmodified course
the highest speed after tick 780 was 0.01634 m/s. The original
crossing and tick 780 hash are unchanged. A second process reading
the original text agreed over all 1,381 states. A corner of one shoe
went 12.665 mm below the plane even on this successful walk.

```text
cargo test --locked -p cli --test stride -- --nocapture
mean to target 1.145 m/s, 12 joints measured at every tick, hash cef9e44865c5ccda
arrived 524 low 1.1984 up 0.9329 lane 0.04821 end 0.26758 speed 0.08768 flight 0 longest 0 changes 22 steps 12 11 carried 10.62394 10.41184 skid 0.63709 0.67744 down 554 537 planted 235 213 sink 0.012665 bump 0.0000000 hash780 cef9e44865c5ccda hold_sink 0.012665 hold_error 0.25650 hold_speed 0.01634 hash1380 baf39d9c89835a03 trace 4059f7d9f0b4cec6
test result: ok. 1 passed; 0 failed; 0 ignored
target/debug/eng run scenes/body/walk.world --ticks 1380 --rules scenes/body/stride --hashes target/night4/balance/walk.txt
1381 780 cef9e44865c5ccda 1380 baf39d9c89835a03 0x4059f7d9f0b4cec6
```

[0091](../decisions/0091-flat-balance.md) fixes the extended
challenge in advance at 578 starts, including the critic's five.
The calibration probe now reports peak speed during a short stop,
first crossing, time on both feet and lane error. Only courses up
to 8 m get to the stop in calibration.
