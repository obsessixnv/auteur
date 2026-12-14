# Night 5

Goal: a first version of the engine that a director can start making a
real game on. The five missions build toward one ten-minute slice.

| Mission | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| A · A character the player steers | Passed | Failed | Not started | Not started | Not started |
| B · Real assets through the gate | Passed | Waiting | Passed | Passed | Passed |
| C · Looks, judged against a reference | Passed | Passed | Passed | Passed | Passed |
| D · Story tools | Passed | Passed | Passed | Passed | Not started |
| E · The slice and what surrounds it | Passed | Passed | Passed | Failed | Not started |

Started on 13 December 2026 at 22:18 Europe/Prague on `night/5`, from
`main` at `1676d37`. Work stops at 10:00 on 14 December.

## How the night works

- Rounds. Each round takes the lowest unfinished rung of every mission,
  A to E. A fresh critic process then tests that round's changes.
- A pass that meets the words of a test but not its purpose is a fail.
  Each rung records the sceptic's objection and the answer.
- No single-case passes. A behaviour passes only if it holds across at
  least 20 varied starts or input sequences chosen by seed. Each rung
  reports how many held.
- A rung that fails five times in a round is recorded and left for the
  next round. A failing test stays failing and visible.
- Each rung's full record is a file in [night-5](night-5/). This page
  links to it and keeps the table.

## Generation jobs

Limit of 40 jobs across connected services. Used 2. Local code builds and their deterministic reruns appear separately.

| # | Rung | Provider | What | Recipe |
| --- | --- | --- | --- | --- |
| 1 | B4 | `image_gen` | Six material samples on one atlas. Service seed and price unavailable. | [Source request](../../scenes/look/depot/sources/01.recipe) |
| 2 | B5 | `image_gen` | Second atlas for Moonline. Service seed and price unavailable. | [Source request](../../scenes/look/depot/sources/02.recipe) |
| Local | B5 | `enamelware` | Six finishes for the 15 hard goods, built from the chosen pigments, zero cost | [Recipe](../../scenes/look/depot/recipes/ware/finish.recipe) |
| Local | B1 | `enamel` | Flask, 20 seeded probes and deterministic rebuild tests, zero cost | [Flask](../../scenes/enamel/flask.recipe) and [seeded recipes](../../crates/cli/tests/support/flask.rs) |
| Local | C1 | `fixture` | 99 meshes with 61 generated maps, zero cost | [Three Alpine scenes](../../scenes/look/) |
| Local | E4 | `fixture` and Python | Five postal designs and their maps, zero cost | [Source](../../scenes/last-post/art/express.py) |
| Local | D4 | `fixture` and Python | Switchback, 15 meshes, five colour maps and five PCM cues, zero cost | [Source](../../scenes/story/switchback/build.py) |
| Local | D1 | `fixture` and Python | Nine prop meshes and two sounds for First Lift, zero cost | [Models](../../scenes/body/post/models/) and [music](../../scenes/body/post/music.py) |
| Local | E1 | `fixture` and Python | 24 bell tower meshes, nine maps and twelve recordings, zero cost | [Sonnenpass](../../scenes/echo/README.md#local-recipes) |
| Local | A2 | `fixture` and Python | Eleven timber decks and 33 texture maps, zero cost | [Board recipes](../../scenes/body/summit/piste.py) |
| Local | C2 | `fixture` and Python | Cima Alta, 130 meshes and 51 maps for 17 surfaces, zero cost | [Workshop](../../scenes/look/crossing/README.md#make-the-assets) |
| Local | D2 | `fixture` and Python | One wheel, three maps, four sounds and 20 lettering tests, zero cost | [Cheese recipe](../../scenes/look/crossing/dispatch/props/emmental.recipe), [stage](../../scenes/look/crossing/dispatch/stage.py) and [paint](night-5/dialogue/signs.py) |
| Local | C5 | Python, Node and existing assets | Three versions of the same freight yard, zero cost | [Builder](../../scenes/look/yard/build.py) and [paint](../../scenes/look/yard/deck.mjs) |

## Waiting for the director

No required director action in round 1. Reference images remain optional.
B2 is waiting for the director: no generator connected.

## Provisional decisions, chosen unattended

| Decision | What | Undo |
| --- | --- | --- |
| [0092](../decisions/0092-steering.md) | Live walking and two paces | Select the original trail with `trek` rules. |
| [0093](../decisions/0093-textured-models.md) | Metre-sized textured imports and fitted boxes | Use the original untextured mesh with an explicit box. |
| [0094](../decisions/0094-reference-judge.md) | Per-frame visual comparison and written assessment | Keep the films and omit `eng look`. |
| [0095](../decisions/0095-story-time.md) | Timed direction by replay | Omit `--timeline` and use the game's view and input. |
| [0096](../decisions/0096-shared-audio.md) | Mix stereo and world sounds per window | Restore clip playback and remove the mixer, new rule requests and local stream. |
| [0097](../decisions/0097-summit.md) | Measure the walker on physical obstacles | Use helm without the extra manoeuvres. |
| [0098](../decisions/0098-light.md) | Physical lighting for films, play and review | Omit `--render pbr`. |
| [0099](../decisions/0099-dialogue.md) | Let a player answer with a click or keys | Omit `--dialogue` and `--strings`. |
| [0100](../decisions/0100-play-notes.md) | Capture a director note in local play | Remove the editor, two read commands and page section. Replay edits individually. |

## Rounds

### Round 1

The first measurements below are from `3f0f77b`. See the
[review and updated results](#round-1-review) for the current behaviour.

**A1 passed.** [Measurements, failures and reproduction](night-5/helm/README.md)
and [30-second window input on film](night-5/films/helm.mp4).
`AUTEUR_HELM_JOBS=8 cargo test --locked -p cli --test helm -- --nocapture --test-threads=1`
returned `random passed 20 of 20`, `directed passed 20 of 20` and
`2 passed; 0 failed; 0 ignored`. An independent CLI replay matched
the traces of 407,708 states including all 40 starts. Each random
run lasted five minutes. The largest random stop drift was 4.918 cm against
5 cm. The soles still creep. Half stick produced 49.18–50.73% of
the measured full deflection distance in 20 paired cases.

*Could it coast, slide or just follow a route?* Score signed airborne
foot travel, actual displacement, both planted soles after release
and all 12 drive limits on every tick. A full-size tap failed on
seed 50103. The first correction shortened a released tap.
A separate reversal test improved from 0/20 to 20/20 by remembering
stick direction. The window, recording, both films and the direct
run matched on all 1,801 states. Both films missed the 40 ms frame
budget while tests ran. The controller checks used simulated devices.
[0092](../decisions/0092-steering.md) can be undone by selecting
`trail.world` with `trek` rules. No director action needed.

**B1 passed.** [Tests and recipes](night-5/gate/README.md) ·
[Film](night-5/films/enamel.mp4). `eng rebuild scenes/enamel/flask.recipe`
reported `simplified 3456 to 1800 triangles, bounds 0.108 0.32 0.108 m`.
The [83-test run](night-5/gate/suite.txt) included
`fitted 20 of 20, failed seeds []`. The [GPU comparison](night-5/gate/gpu.txt)
returned `accepted 20 of 20, failed seeds []`. A separate reconstruction
check passed all 20. Both films and the unrendered run matched, including
511 identical PNG pairs at 1280×720. The [author guide](../game-author.md#textured-props-and-fitted-boxes)
gives the recipe and import limits.

*Could the engine discard detail, ignore maps or fake the fit?* Compare
the source surface at every original texture coordinate, flatten each
map in isolation and drop the fitted body beside an equivalent simulation
using a plain box. The maximum volume error was 0.928%. All 3,620 states
matched. A box can still contact a hand early near a curved edge.
[0093](../decisions/0093-textured-models.md) is provisional, chosen
unattended. Use an explicit box and untextured mesh to undo. Direct
edges to already locked `png 0.18.1` (MIT OR Apache-2.0) and
`bevy_mikktspace 1.0.0` (Zlib AND (MIT OR Apache-2.0)) support
windowless image checks and tangent generation. No director action needed.

**C1 passed.** With [no director references](../look/look.md), I compared
three studies with their own written briefs. The [films and assessments](night-5/looks/README.md)
score the [gondola](night-5/films/stylised.mp4) 74.04, [refuge](night-5/films/semi-realistic.mp4)
76.86 and [compass](night-5/films/realistic.mp4) 85.61 out of 100.
Each brief was fixed before rendering. All 723 PNG pairs and windowless
state hashes matched. Six cold means at 720p were 41.3–50.5 ms,
all over the 40 ms frame budget. No director scores changed.

*Can a busy scene get a high realism mark regardless of its subject?*
Yes. The [nine comparisons](night-5/looks/matrix.txt) put all three
highest against the realistic numeric bands. The gondola has crisp
edges on each fir. A measurement alone leaves the report in draft.
`python3 -B docs/milestones/night-5/looks/compare.py` with pictures
gave `all cuts matched in 20 of 20 sequences, 240 of 240 frames`.
[20/20 wrong-frame probes](night-5/looks/proof.txt) found every flash
in both PNG and MP4, 40 stale reviews failed and [80/80 alterations](night-5/looks/metrics.txt)
lowered the intended component. [0094](../decisions/0094-reference-judge.md)
is provisional, chosen unattended. Omit `eng look` to undo. Use the
director's references once supplied. No director action needed to proceed.

**D1 passed.** [First Lift with sound](night-5/films/first-lift.mp4)
· [Timeline, tests and limits](night-5/timeline/README.md).
`cargo test --locked -p cli --test direction -- --nocapture` returned
`held 20 of 20, failed seeds []`. The [film](night-5/timeline/film-seeks.txt)
and [window](night-5/timeline/play-seeks.txt) tests each returned
`20 of 20, 253 frames` on seeks. Both 661-picture films were identical,
including the sound. Cold means 35.9 and 31.3 ms at 720p. Every
window recording replayed to matching physics from tick zero. The
window used a null audio device. I checked the film mix separately
against all 528,800 original stereo sample frames.

*Did the actor really respond?* The pelvis stopped within 6.69 cm.
The first wave [failed at two crossings](night-5/timeline/wave-before.txt).
I changed the shoulder movement and the return. The second version
passed both gesture tests and kept gaze within 0.05 rad in
[20 further takes](night-5/timeline/framing.txt). Seeking replays
the prefix. The slowest measured prefix was 891.298 ms.
[0095](../decisions/0095-story-time.md) is provisional, chosen
unattended. Omit `--timeline` to undo. No director action needed.

**E1 passed.** [Sonnenpass with sound](night-5/films/sonnenpass.mp4)
· [Controls, commands and recordings](night-5/sound/README.md).
`speakers.py seeds` returned `20 pairs held, devices 40`.
`speakers.py four` returned `20 sessions held, seats 4 devices 80`.
All 120 independent output checks held. The weakest side ratio
was 5.193 and the weakest near to far ratio was 2.699. Twenty
additional duet takes hit all 700 player cues.

*Matching hashes can hide a silent guest.* The first captures
showed gaps, then twelve lost ticks. Separating local input
exchange from drawing and feeding each device directly fixed
both. [The actual quartet](night-5/sound/concert.txt) ended
on `52a57d6ec6d26930` at all seats. Every one of the 576,800
stereo film frames matched an independent mix. The lowest device
correlation was 0.998785. These are isolated ALSA recordings.
I did not test physical speakers. Playback reserves about 133 ms
for jitter. 720p averaged 43.8 ms, over the 40 ms budget.
[0096](../decisions/0096-shared-audio.md) is provisional, chosen
unattended. Restore clip playback and remove the new cue and
stream paths to undo. No director action needed.

### Round 1 review

A fresh critic worked against `3f0f77b`. Two independent checks
investigated the walking inputs and asset files. The first workspace
run overlapped a rebuild. A separate [repeat after the repairs](night-5/round-1/workspace.txt)
reported `330 passed 0 failed 0 ignored`, including the long trials.
The original suite missed the following problems. D1 was the critic's weakest result.

| Rung | Sceptic's objection | What now holds | Provisional change and undo |
| --- | --- | --- | --- |
| A1 | A tap one tick later can travel three times as far. Three extra holds broke the existing 5 cm drift cap. | [All 40 original trials and 402 additional stops](night-5/helm/README.md) passed after measuring how long input lasted. 40/40 tap pairs and 20/20 small throttle changes held. [Fresh film](night-5/films/helm.mp4) means 29.4 and 20.7 ms. The walker still travels up to 38.24 cm after release. | [0092](../decisions/0092-steering.md) · Omit the manual flag in the helm rule. |
| B1 | Reverse the surface. The label is visible through a hollow flask. | [20/20 bad patches refused](night-5/round-1/winding.txt), 301/301 existing models loaded unchanged, 20/20 GPU comparisons held. [Pictures and property checks](night-5/gate/README.md#after-independent-review). | [0093](../decisions/0093-textured-models.md) · Remove the winding and supported field checks. |
| C1 | A black film earned 98.33 with a hidden other track and a period for a review. Flips were invisible to the four features. | [20/20 alternate tracks, 40/40 transparent images and 20/20 false reviews refused](night-5/round-1/visual.txt). All 20 inverted frames flagged, no false warnings on upright controls. The original marks stayed fixed. Retakes cannot inherit stale sound or frames. | [0094](../decisions/0094-reference-judge.md) · Revert the input checks and orientation warning. MP4 inspection uses FFprobe from the existing FFmpeg installation, GPL-3.0-or-later here. |
| D1 | How can it look through a point if it faces sideways? | [Original 0/20, corrected 20/20](night-5/timeline/README.md#after-independent-review) with both pitch and actual sightline. Peak error 0.07054 rad. The 661-picture take remains valid. | [0095](../decisions/0095-story-time.md) · Remove the stationary pivot during gaze. |
| E1 | An extra strike escaped detection. Agent previews lost all sound. | [120/120 device outputs still pass and 40/40 corruptions fail](night-5/round-1/archive.txt). [20/20 live and 20/20 MCP](night-5/round-1/live.txt), with 275,200 exact stereo sample frames on each interface. | [0096](../decisions/0096-shared-audio.md) · Move the shared mixer back to the CLI. |

All five changes are provisional, chosen unattended. No generation
jobs. The windows used isolated device outputs. A physical gamepad,
real speakers and the actual responsiveness on the director's desk
remain untested.

### Round 2

**A2, opening trials.** [Tests and limits](../decisions/0097-summit.md)
were set before attempting the complete obstacle trials. The four
movements use the same free character.

*One successful take could hide a fall on the next press.* In the
[first gap test](night-5/summit/first-gap.txt), 18/20 held. Seed
64112 bounced for five ticks. Joint separation reached 12.168 mm
on 64115 against a 10 mm limit. Both crossed the opening. The
[first paired pushes](night-5/summit/first-push.txt) held 18/20.
Starts 64106 and 64118 fell at ticks 525 and 455. The second
strike arrived close to left-foot touchdown in both.

The climb scored 1/20, then 0/20, then 20/20 in development.
Its [third trial on fresh inputs](night-5/summit/third-ascent.txt)
held 19/20. On 64116 a heel touched the lower board again.
Pausing at the seam also exposed a fall on resuming. Matching
all 22,353 replay states did not prevent that contact regression.
The ascent keeps its original order, distance and speed checks.
[0097](../decisions/0097-summit.md) is provisional, chosen
unattended. Use the original helm course to undo. No director
action needed.

**A2, fourth version.** The longer ascent inputs held 20/20.
The [new turn check](night-5/summit/fourth-ascent.txt)
kept 14/20. Six short turns moved in the expected direction by
only 1.43–2.99 cm. A short hold could affect only one shoe.
The [eight regression tests](night-5/summit/regression.txt)
on the shared footwork passed, including all 40 earlier steering
trials with unchanged traces over 407,708 states.

**A2, review of the scorer.** The second landing controller held
[20/20 jumps](night-5/summit/second-gap.txt), but a new
[two-jump check](night-5/summit/second-pair.txt) held 18/20.
Start 65415 fell on the first landing. On 65401 a third flight
appeared after the second jump. Both remain in the test.

An independent reader found that a pair of feet landing on the
same tick could earn a change of support. The scorer also accepted
sideways running as forward running and sliding over a step.
All [60 bad examples passed](night-5/summit/before.txt).
The [repaired test](night-5/summit/after.txt) rejected 60/60
and still accepted 20/20 control traces.

**A2, moving push.** [The revised walk](night-5/summit/shove/README.md)
held 60/60 starts, with 120 sideways impulses and all 50,155 replay
states matching. [The film](night-5/films/balance.mp4) shows the
15-tick pushes. *Would the short stride alone explain recovery?*
Without the correction, 103 of 136 single pushes caused a fall.
With it, 136/136 held. The walker measures the change in sideways
speed and alters its next step. These results cover level ground
and straight travel. [0097](../decisions/0097-summit.md) remains
provisional, chosen unattended. Use helm without the extra balance
response to undo. No director action needed.

**A2, landing.** [The revised jump](night-5/summit/gap.md)
held 41/41 single jumps and 20/20 double jumps. The ankles and
knees absorb a low landing after the controller measures the
approach. *Does the character really cross the opening in the air?*
Both feet lost contact for 26 ticks in each single jump. The
centre of mass crossed from one bank to the other under measured
gravity of −9.81 m/s². [Film](night-5/films/jump.mp4) at 720p,
37.5 ms mean. The optional decks left all 28,685 states unchanged
over 40 runs. [0097](../decisions/0097-summit.md) is provisional,
chosen unattended. Use helm and omit the painted boards to undo.
No director action needed.

**A2 failed on the fifth version.** Leaving it for round 3.
[The continuous film](night-5/films/traverse.mp4) follows the same
body across the opening, up the ledge and over the crest.
The [ascent](night-5/films/ascent.mp4) and the
[run](night-5/films/sprint.mp4) use the same rig. The run matched
all [531 states](night-5/summit/run-film.txt), but the 41.2 ms
mean exceeded the 40 ms film budget.

| Test at the fifth version | Held | Evidence |
| --- | --- | --- |
| [Run](night-5/summit/sprint/README.md) | 55/60 | [19/20](night-5/summit/run-r2.txt), [18/20 circular sticks](night-5/summit/run-extra-r2.txt), [18/20 independent](night-5/summit/sprint/held-out.txt). All 32,503 states repeated. |
| [Climb](night-5/summit/ascent/README.md) | 0/60 | [20 original](night-5/summit/ascent-r2.txt) and [20 fresh](night-5/summit/ascent-extra-r2.txt) exposed lost contacts. All 44,350 states repeated. [The other 20](night-5/summit/ascent/trial-5.tsv) passed the earlier test and failed the new contact test. |
| [Jump into the climb](night-5/summit/traverse.md) | 0/40 | All [52,389 states](night-5/summit/traverse-r2.txt) repeated. Every run stayed upright. One shoe lost its leading contact at a seam. |

*The film looks steady. Can it still fail on a player's release
or a sloping join?* Yes. Runner 64110 fell at tick 369, 28 ticks
after release. Two stick trials settled too slowly. Two independent
runs fell, including the straight comparison on 68818. On the climb
a toe reached the next surface and lost it while the shoe still
touched the first. Recording both boards [caught all 60 hidden
faults](night-5/summit/seams.txt) while accepting 20 valid sequences.
The trouble spots to examine next round are the shortening of the
last running steps and how far the soles sit from the ends of the
ramp. Leave the failed runs and every threshold intact.

[0097](../decisions/0097-summit.md) remains provisional, chosen
unattended. Use helm without the extra manoeuvres to undo. No new
dependency or decision needed from the director.

**B2 open.** waiting for the director: no generator connected

At 01:26 Prague time, the connected tool inventory had 121 entries.
Filtering names and descriptions for 3D, model generation, mesh,
glTF, Tripo, Meshy, Blender and Higgsfield returned `[]`.
The image tool search returned `["image_gen__imagegen"]`.

*Could a generated picture or a local mesh demonstrate this?*
Neither supplies an external 3D asset to inspect at the gate.
No 3D jobs, paid calls, assets, trials or film. The director can
connect a provider when ready. No new decision. Continue with C2.

**C2 passed.** [Watch Cima Alta](night-5/films/cima-alta.mp4) and
[compare the earlier light](night-5/films/cima-alta-judge.mp4).
[Tests, pictures, commands and costs](night-5/light/README.md).
Both 1080p films reproduced 361/361 pictures, encoded bytes and
state rows. All 23 camera paths held. The earlier palette matched
the brief better. With my written comparison included, the new
take scored 76.54 against 72.02. These are film scores.

*Could a single filter fake every effect?* We removed each effect
alone, testing where its contribution should appear. All six held
20/20 after [the first edge test](night-5/light/fringe.txt) found
bright fringes on 18 views. The final pass now mixes edge coverage
in display space. [120/120](night-5/light/integrals.txt) independent
sky samples and [20/20](night-5/light/maps.txt) texture comparisons
held. The CLI, agent interfaces and review agreed on [20/20 moving
scenes](night-5/light/views.txt). [20/20 local games](night-5/light/windows.txt)
agreed across both render modes. Removing either driver prevented
all 40 wins.

```text
render 120 frames mean 10.633 p95 11.967 ms 1920x1080 NVIDIA GeForce RTX 3060 (Vulkan, 610.57.04)
profile replays agree at tick 360
361 pictures, mean 100.6 ms and worst 1497.6 ms each, budget 40 ms: OVER BUDGET
ok tick 360 hash a781e8063d6f3aa8
```

All four proof films exceeded the 40 ms budget. The warmed draw
time excludes proving stability and saving frames. [0098](../decisions/0098-light.md)
is provisional, chosen unattended. Omit `--render pbr` to undo.
No new dependency, generator jobs or director action.

**D2 passed.** Play [Last train to the pasture](../../scenes/look/crossing/dispatch/README.md)
or watch [English](night-5/films/pasture.mp4) and [Czech](night-5/films/pasture-cs.mp4)
side by side. [Tests, pictures, commands and costs](night-5/dialogue/README.md).

*Does choosing a line do anything beyond changing words?* The
answer sets a route before the rule runs. The rack tips towards
the chosen side or goes up the mountain. [20/20 catches each
way, 20/20 lift rides and 20/20 falls](night-5/dialogue/trials.tsv)
held over 30 routes. A catch had to last 15 consecutive ticks.
All 18 links were taken at least four times. Removing or reversing
steering turned a catch into a miss on every paired control.

[20/20 process trials](night-5/dialogue/tests.txt) matched 836
independently computed value hashes, 24/24 restores preserved
held actions and [20/20 graphics probes](night-5/dialogue/panels.txt)
found the translated speaker, question, answers and accent marks.
An initial faint accent failed the six-pixel check. Increasing
its weight kept the same threshold. [20/20 simple windows](night-5/dialogue/windows.txt)
and [20/20 station games](night-5/dialogue/rides.txt) reproduced
the input and state rows on replay.

```text
20 games 14570 replay rows, 6240 window rows reproduced.
ok tick 960 hash b22e8a5b7e7b7c59
same soundtrack
631 different panels and 330 identical frames elsewhere
```

[Both original films](night-5/dialogue/film.txt) exceeded 40 ms
per proof picture. The train and cart are staged. The cheese rolls
with a sphere collider. Only a subset of accented Latin letters
is supported. No live human input was measured. [0099](../decisions/0099-dialogue.md)
is provisional, chosen unattended. Omit `--dialogue` and `--strings`
to undo. No new dependency, service job or director action.

**E2 passed.** Press F8 in local play, type, then press Enter.
[Watch the rehearsal](night-5/films/director-note.mp4) or
[inspect the trials](night-5/notes/README.md).

*How do I know this is the picture I meant, and that my typing
didn't change the game?* Each window paused during translated
dialogue and again after a camera cut. Compare the PNG bytes
against separate films, the recorded inputs and hashes against
uninterrupted runs, then restore in separate processes. Read back
the exact words and pictures in MCP and the review pages. The
agent and page have no command to write a note.

```text
20 games 492 replay rows, 467 window rows, 153 restored rows, 40 distinct pictures, 20 cancellations
32/32 ordered editor sequences, held input and release
24 moving sets matched individual edits at 1464 ticks. All 48 malformed replays refused.
22 runs, 154/154 hashes, resume seconds min/median/max 0.5147 0.5901 0.6665
```

[The first 20 windows](night-5/notes/first.txt) had median
save times of 1,999 ms then 40 ms. The [train](night-5/notes/train.txt)
took 19.902 seconds to restore. [Ordered groups of pose edits](night-5/notes/kernel.txt)
brought that down to 0.345 seconds for the identical file.
[Repeat after the change](night-5/notes/final.txt) includes
the page script with a simulated browser. These are rehearsals
using window events and scripted typing. No human or browser
layout trial yet. [0100](../decisions/0100-play-notes.md) is
provisional, chosen unattended. Undo by removing the editor,
two note commands and page section, and restoring one edit at
a time. No new dependency, service job or director action.

### Round 2 review

A fresh critic examined `e64a911..2c81272`. Two independent readers
challenged the picture and the story in games. The main critic
ranked D2 weakest among the claimed passes. C2, D2 and E2 are open
again until the repairs below have been tried. A2 remains failed.
The first full workspace run ended with signal 143 after steering
seed 50110. No failing test had been reported. This run is incomplete.

| Rung | Sceptic's objection | Reproduction before repairs |
| --- | --- | --- |
| A2 | A supported shoe could slide through the entire run. The stopping limit ignored vertical motion. | [20 false runs and 20 false stops](night-5/round-2/legs.txt) from synthetic data. File both for the next round under the five-attempt limit. |
| C2 | Camera movement can make a painted sign flicker. Edge changes can get worse. | A one-eighth pixel nudge changed at least 16 sign pixels by 40 luma levels in 21/24 views. Of 1,475 strong edge pixels changed on seed 71501, local energy dropped on 1,434, rose on 32 and stayed level on 9. |
| D2 | A player could click an invisible choice. | A wall just beyond the near plane hid 20/20 panels in both modes. The second answer at tick 38 still set route 2. Text also [broke up far from the origin](night-5/round-2/distance.txt). |
| D2 | Following the cart instructions immediately loses the game. | [Both routes failed](night-5/round-2/early.txt) on the answer tick and 20 ticks earlier. Both passed one tick later. |
| E2 | The editor can disappear but still save. A damaged note can block other games. | [Invisible editing](night-5/round-2/hidden.txt) in both modes. [20 single-byte changes](night-5/round-2/other.txt) blocked a different game. |
| D2 and E2 | Review cannot reproduce a rule reading the current conversation. | A rule reading `dialogue_node` worked in play and failed before notes could be shown in review. |
| E2 | A script can pass with the wrong zoom in a real browser. | [9 of 40 missed 2×](night-5/round-2/zoom-before.txt) due to scrollbar width. [All 40 layouts](night-5/round-2/zoom-after.txt) held after reserving the space. The isolated browser loaded local files and no profile from a user. |

### Round 2 repairs

**C2 passed on repeat.** *A stationary picture can hide lettering
that flickers in motion. Could an empty sign pass?* On 24 camera
shifts, the default filtered maps took the count of pixels swinging
40 luma levels from 1,186 to 0 across 319,402 samples. [All 144
signs](night-5/round-2/maps/README.md) retained contrast and resembled
the source artwork. All 48 blurred controls failed. [All six
lighting checks](night-5/round-2/materials.txt) held 20/20 again.

[Updated carriage film](night-5/films/cima-alta.mp4) · [Paired frames,
costs and comparison](night-5/light/README.md). My score against
the written proposal went from 76.54 to 76.46. No director score
changed. The second judge take stopped at picture 287 with signal
143. Its replacement matched all 361 frames and the original movie.
Both physical takes also matched each other. [All four full
captures](night-5/round-2/crossing.txt) exceeded 40 ms per picture
under shared load. [Draw and readback](night-5/round-2/profile.txt)
overlapped compilation.

```text
render 120 frames mean 15.160 p95 17.035 ms 1920x1080 NVIDIA GeForce RTX 3060 (Vulkan, 610.57.04)
profile replays agree at tick 360
look 7454df5f42bb92ac frames 361 references 1 measured 74.94 worst frame 158 score 71.30
```

[0098](../decisions/0098-light.md), provisional, chosen unattended.
Set glTF minFilter to 9729 for the old sampling or omit
`--render pbr` to return to judge lighting.

**D2 passed on repeat.** *Can I see the choice, follow the directions
and get the same game the agent saw?* The [separate interface
camera](night-5/round-2/overlay.md) kept the question and both hit
rows intact over all 66 views in each light. [The two translations](night-5/round-2/panels.txt)
held on 20/20 scenes. [Cart inputs](night-5/round-2/steering.txt)
matched 240/240 expected results on both routes, including letting
go and trying again. [All 80 endings](night-5/round-2/routes.txt)
held. The [English](night-5/films/pasture.mp4) and [Czech](night-5/films/pasture-cs.mp4)
films now tell both porters when to release and steer.
[Both takes](night-5/round-2/takes.txt) matched all 1,922 pictures,
the stereo tracks, hashes, traces and encoded movies.

```text
20 of 20 held. 265 state rows.
631 different panels and 330 identical frames elsewhere
dispatch 961/961 matching PNGs 0f5391b6e754f04bc15fa4c94fcde634960b568de7658bc86e48025a3441ba8e
cs 961/961 matching PNGs a690e1e2f0ea7ee0acb055675f8571c466f8ae1de94173c250d545b713f6919c
```

*Could an invalid answer change the eventual verdict?* With
[the same graph in live, MCP and review](night-5/round-2/agent-dialogue/README.md),
20 games matched 242 states and 242 comparison pairs per interface.
All 160 failed commands restored the previous state. A further
attack exposed 40/40 early verdicts after a fork at tick zero
even with identical snapshot bytes. Preserve the last disturbance
in memory alongside the replay. On repeat, all 40 refused the
early verdict and measured tick 31. [Five command tests passed](night-5/round-2/commands.txt).
The extra copy grows with replay history. Agent comparisons still
use the first view. Use film for timeline direction.

[0099](../decisions/0099-dialogue.md), provisional, chosen unattended.
Remove the optional conversation, restore the original prompts and
world-space interface, and replace local checkpoints with snapshots
to undo.

**E2 passed on repeat.** *Can a wall, corrupt observation or narrow
browser stop me reviewing a note?* [All 132 pauses](night-5/round-2/overlay.md)
showed the edit. The [20 damaged manifests](night-5/round-2/notes/isolation.txt)
still failed with the correct note ID. Other games stayed readable.
[Twenty more real windows](night-5/round-2/joint.txt) ran a rule
reading the dialogue cursor. Both comparison films matched the
first note's state and picture at its tick. [The isolated local
browser](night-5/round-2/browser.txt) loaded, enlarged and checked
both pictures across all 40 layouts.

```text
20 games 492 replay rows, 467 window rows, 153 restored rows, 40 distinct pictures, 20 cancellations
20 pages, 40 layouts, 80 notes. No decisions.
68 different pictures at tick 100, clean frame matches the film
```

[Updated typing film](night-5/films/director-note.mp4) · [Commands
and limitations](night-5/notes/README.md). Scripted rehearsals only.
[0100](../decisions/0100-play-notes.md), provisional, chosen unattended.
Undo by removing the optional editor, world hint, read commands
and page section. The layout test uses the machine's existing
Chrome and bubblewrap with a disposable profile and no network.
No new dependencies, generation jobs or director action in these
repairs. The [full workspace repeat](night-5/round-2/workspace.txt)
finished in 23m19s, including 6m57s of waiting and compilation.

```text
cargo test --workspace --locked --no-fail-fast -- --include-ignored --nocapture
382 passed 0 failed 0 ignored
```

### Round 3

**A2, before the next full trial.** *A fast shuffle with skates
could pass. So could someone bobbing vertically after stopping.*
Keep the original cadence and horizontal motion tests. [Measure
the same patch of sole](night-5/round-3/movement/README.md)
twice during contact. Check all three dimensions throughout rest.

```text
20 controls accepted, 60 rejected, 0 false passes
20/20 per condition, 40 good runs and 40 quiet rests accepted, 120 false runs and 160 false stops refused
20 round stick positions, both turns on each of three courses, Linux and Windows
```

*What if I hit Space twice while waiting for the character to step?*
[15 falls in 24 starts](night-5/round-3/relay/README.md). With
a takeoff check on the joined course, all 24 second presses left
the single-jump trajectory intact across 7,571 ticks. The separate
gap still allows repeat jumps. Twenty double-jump prefixes kept
both flights across 8,066 ticks. [0097](../decisions/0097-summit.md)
remains provisional, chosen unattended. Remove the takeoff check
to undo. No physical gamepad or director action. These partial
trajectories cannot earn the rung.

**A2, first trial in this round.** *Are the jumps and walking
recoveries still quiet if the vertical motion counts?* Across
[20 original](night-5/round-3/exam/v1/gap.txt) and [21 extra
starts](night-5/round-3/exam/v1/gap-fresh.txt), every jump held.
The highest speed in the stop test was 0.14890 m/s with a limit of
0.15. [Twenty pairs](night-5/round-3/exam/v1/twice.txt) held on the
same body. The second unsupported crossing covered 39.2–44.9 cm.

```text
gap held 20 of 20 misses [] states in matching traces 6332
gap held 21 of 21 misses [] states in matching traces 6548
20 of 20 misses []
```

[Twenty](night-5/round-3/exam/v1/shove.txt) plus [twenty more](night-5/round-3/exam/v1/shove-fresh.txt)
walkers recovered after two pushes in opposite directions.
[Twenty independent live replays](night-5/round-3/exam/v1/impulse.txt)
also held, checking 16,670 states. Chest and pelvis stayed within
0.11570 m/s and 4.25 cm at rest in those live trials.

```text
shove held 20 of 20 misses [] states in matching traces 16675
shove held 20 of 20 misses [] states in matching traces 16810
20/20 loaded, clean and idle comparisons with independent replay
```

[Jump](night-5/films/jump.mp4) and [recovery](night-5/films/balance.mp4)
are the previous films. The added measurements do not affect movement.
[0097](../decisions/0097-summit.md), provisional, chosen unattended.
Load helm to undo. No director action. Running and climbing are
still under test.

**A2, trial 1 failed.** *Are you only showing the best stretches of
movement?* The [short running trials](night-5/round-3/sprint/README.md)
and [climbing trials](night-5/round-3/ascent/README.md) helped choose
the movements. The full tests include settling, the controls and a
separate replay. Five of 220 missed.

- Running held on [20/20](night-5/round-3/exam/v1/sprint.txt) and
  [20/20 more](night-5/round-3/exam/v1/sprint-fresh.txt). The
  [pad](night-5/round-3/exam/v1/sprint-pad.txt) and [separate
  starts](night-5/round-3/exam/v1/held.txt) each missed one stop.
- Climbing held on [19/20](night-5/round-3/exam/v1/ascent.txt),
  [20/20 more](night-5/round-3/exam/v1/ascent-fresh.txt), [20/20
  pad inputs](night-5/round-3/exam/v1/ascent-pad.txt) and [20/20
  long inputs](night-5/round-3/exam/v1/climb.txt).
- Jump into climb held on [39/40](night-5/round-3/exam/v1/traverse.txt)
  and [19/20 pad inputs](night-5/round-3/exam/v1/traverse-pad.txt).
  A shoe touched both boards and then only the earlier one.
  Staying upright does not excuse a lost contact.

```text
69412 FAIL stop speed 0.29194 drift 0.12821
68809 FAIL stop speed 0.24992 drift 0.07236
64117 FAIL stop speed 0.15065 drift 0.05521
69142 FAIL stop speed 0.15437 drift 0.02991
69411 FAIL left boards [3] after 3..4 at 568.0
```

[0097](../decisions/0097-summit.md), provisional, chosen unattended.
Restore the round 2 worlds and rules to undo. No director action.

**A2, trial 2 on the hill.** *Did training on those three failures
just move the problem to different starts?* The [toe projection](night-5/round-3/ascent/README.md)
uses the shoe angle, size and speed. On level ground, the hiker
resists velocity more as the feet come together. On 64117, speed at
rest fell to 0.10403 m/s and drift to 41 mm. On 69142 they fell to
0.12017 m/s and 37.88 mm. On 69411 the toe cleared the ramp.

| Run | Existing cases | Further starts |
| --- | --- | --- |
| Climb | [20](night-5/round-3/exam/v2/ascent.txt) + [20 circular](night-5/round-3/exam/v2/ascent-fresh.txt) + [20 pad](night-5/round-3/exam/v2/ascent-pad.txt) + [20 long](night-5/round-3/exam/v2/climb.txt) held | [20/20](night-5/round-3/exam/v2/ascent-audit.txt) |
| Jump and climb in one world | [40](night-5/round-3/exam/v2/traverse.txt) + [20 pad](night-5/round-3/exam/v2/traverse-pad.txt) held | [40/40](night-5/round-3/exam/v2/traverse-audit.txt) |
| Jump alone and walking with pushes | Movement unchanged from trial 1 | [20/20 jumps](night-5/round-3/exam/v2/gap-audit.txt) and [20/20 walks](night-5/round-3/exam/v2/shove-audit.txt) |

```text
python3 -B docs/milestones/night-5/summit/traverse.py --audit --jobs 6
traverse 40 of 40 misses [] states in matching traces 52219
python3 -B docs/milestones/night-5/summit/check.py ascent --audit --jobs 5
ascent held 20 of 20 misses [] states in matching traces 22109
```

All 100 joined courses repeated 130,644 states. [Pressing jump again](night-5/round-3/exam/v2/relay.txt)
gave the same movement in 24/24 handoffs. [Continuous film](night-5/films/crest.mp4)
and [standalone climb](night-5/films/incline.mp4) match all 2,344
states across both recordings. [47.5 ms](night-5/round-3/exam/v2/traverse-film.txt)
and [41.8 ms](night-5/round-3/exam/v2/ascent-film.txt) exceeded the
40 ms capture budget. [0097](../decisions/0097-summit.md),
provisional, chosen unattended. Restore the ascent from `bf3def6`
and regenerate the joined course to undo. No director action.

**A2 passed on trial 2 for the tested movements.** *Is this really
running, and can it stop after a turn?* The [runner](night-5/films/track.mp4)
covered at least 4.324 m forward at 1.549–1.560 m/s, with six to
nine airborne intervals and eight changes of planted support.
It is a jog. The longest skid was 49.71 mm against a 50 mm limit.
After braking the fastest motion in the rest check was 0.07828 m/s
and the largest drift was 45.2 mm. All 54,099 states repeated.

```text
sprint held 20 of 20 misses [] states in matching traces 10811
sprint held 20 of 20 misses [] states in matching traces 10839
sprint held 20 of 20 misses [] states in matching traces 10879
sprint held 20 of 20 misses [] states in matching traces 10717
Passed 20 of 20, misses [] matching states 10853
```

[Original](night-5/round-3/exam/v2/sprint.txt) · [Circular inputs](night-5/round-3/exam/v2/sprint-fresh.txt)
· [Raw pad inputs](night-5/round-3/exam/v2/sprint-pad.txt)
· [Further starts](night-5/round-3/exam/v2/sprint-audit.txt)
· [Independent group](night-5/round-3/exam/v2/held.txt).

[Reproduction commands and scope](night-5/round-3/exam/README.md).
The same free rig held 100/100 runs, 100/100 climbs, 100/100 joined
courses, 61/61 single jumps, 20/20 double jumps and 80/80 walks
with paired pushes. Only the jump and climb are linked in play.
Other skills still use separate courses. There is no general
transition between gaits or downhill controller.

The [first paint repeat](night-5/round-3/exam/v2/paint-interrupted.txt)
ended with signal 143 after the climbs. The [complete repeat](night-5/round-3/exam/v2/paint.txt)
matched 39,496 states on 60/60 courses. The [track capture](night-5/round-3/exam/v2/sprint-film.txt)
matched all 531 states and averaged 66.4 ms per picture, over budget.
[0097](../decisions/0097-summit.md), provisional, chosen unattended.
Restore the running controller and world from `bf3def6` and omit
the paint to undo. No new dependency, service job or director action.

**B3, first tests set.** [0101](../decisions/0101-porter.md),
provisional, chosen unattended. *Would the body still be the same
size if the artist lengthened a leg?* Measure the resolved colliders
and anchors before stepping. Keep the tests for the existing free
body. Make a separate comparison between drawing and replay.
No generator job. The B2 wait for a connected 3D service remains.

**B3 passed.** [Watch Mara wave at First Lift](night-5/films/mara.mp4).
[Run the checks or steer her](night-5/porter/README.md).
*Would this be the same old body wearing a more detailed coat?*
The model sets the 13 solid shapes, centres and 12 pairs of anchors
in [her file](../../scenes/body/porter/game.world). Shorten the
thigh while lengthening the shin and the knee moves, both colliders
resize and the sole stays put. All 20 independent sets of knee
and elbow changes and all 20 sizes and placements held. Maximum
error in [the independent measurements](night-5/porter/lengths.tsv)
was 0.5122 µm. Other proportions need movement testing of their own.

```text
cargo test --locked -p store --tests        74 passed 0 failed 0 ignored
cargo test --locked -p render --lib        57 passed 0 failed 0 ignored
motion.py   sprint 20 runs 10879 matching states with and without the measured rig
            traverse 20 runs 26036 matching states with and without the measured rig
judge       661/661 pairs of byte-identical PNGs
            identical encoded MP4, including audio
```

[Import and lock checks](night-5/porter/store.txt),
[80 motor poses](night-5/porter/drawing.txt),
[two equal runs of the motion checks](night-5/porter/motion.txt),
[film](night-5/porter/film.txt) and [repeat](night-5/porter/repeat.txt).
A second instruction inside a velocity or joint line could override
a fitted value. Repaired and refused 60/60 variants. A scratch rebuild
first omitted the recipe. With it present the glTF and all three maps
[matched byte for byte](night-5/porter/rebuild.txt).
PBR capture at 1280 × 720 took 50.3 ms per frame, over the 40 ms
budget. Judge capture at 960 × 540 took 27.9 and 27.6 ms.
[0101](../decisions/0101-porter.md), provisional, chosen unattended.
To undo, restore explicit sizes and anchors, the hiker spelling and
the garment draw path from `522f81e`. No new dependencies, jobs or
director action. The 3D service remains unavailable for B2.

**C3 testing.** *Could this be a colour filter on a raster image?*
[0102](../decisions/0102-rays.md), provisional, chosen unattended.
Place the source of the reflected colour entirely outside the view.
Check 20 starts with a near receiver and a distant control.
`vulkaninfo` reports `rayQuery = true`. The offline probe for
`bevy/bevy_solari` returned `no matching package named bevy_solari`.
Try the experimental ray-query API inside the pinned Bevy renderer.

**C3 reflected light.** Bevy reported `EXPERIMENTAL_RAY_QUERY true`
on this RTX 3060. The hidden floor and a second blocker above it
passed the fixed controls. All 20 PBR pictures were independent of
the hidden pigment. All 20 ray cases gained red or blue in all 640
sampled pixels as appropriate, with zero change across every far
control. An awning ten metres above the source reduced both returns
in all 20 views. `cargo test --locked -p render --lib` gave 63 passed,
0 failed, 0 ignored. Check the moving camera and real window before
closing. [0102](../decisions/0102-rays.md) remains provisional,
chosen unattended. Remove the rays option to undo.

**C3 passed for one diffuse bounce.** [The Ten-Ten in PBR](night-5/films/ten-ten-pbr.mp4)
and [with rays](night-5/films/ten-ten-rays.mp4).
[Compare side by side](night-5/rays/README.md).
*Does it work with a moving camera and with the director taking notes?*
All four takes shared all 481 hashes and trace rows with the game
without drawing. Each pair reproduced every PNG and its MP4.
All 20 seeded pauses in a muted play window saved the corresponding
ray-lit frame exactly. All 20 differed from the PBR picture.
The earlier moving-skin comparison also matched on 447/447 states.

```text
gallery.py     20/20 sampled starts changed at least 9216 of 921600 pixels by >=4 levels
rehearsal.py   20/20 ray-lit notes match the film and differ from PBR, listed in live
               481 identical window and replay rows, poses and cameras match the film
eng profile    120 frames, mean ms and p95 ms, 1280 × 720, RTX 3060
               PBR 13.011 / 26.811    rays 17.940 / 36.031
reverse order  PBR 12.793 / 16.483    rays 16.935 / 30.728
```

[Film capture](night-5/rays/gallery.txt) took 65.4–65.5 ms in PBR
and 72.8–74.3 ms with rays, all over 40 ms. Compared with the scene
brief the [PBR match](night-5/rays/pbr/report.md) scored 78.45/100
and [rays](night-5/rays/rays/report.md) 76.64/100. The desk and
clock gain warmer shadows and lose detail in the shade. These are
my assessments. The experiment uses Bevy's experimental ray queries,
a four metre indirect range and material averages. No sharp traced
reflections. [0102](../decisions/0102-rays.md), provisional, chosen
unattended. Remove the rays option and module to undo. No new
dependencies, jobs or director action.

**D3 testing.** *Is this really a physical character, or a mesh
following keyframes straight through an obstacle?* Require the real
hand to fall short with the requests unchanged. Check contact with
the bench and the loss of that support if the bench disappears.
[0103](../decisions/0103-clips.md), provisional, chosen unattended.
Omit the clip cues and restore the plain porter to undo.

**D3 first attempt.** 12/20 held in [the first check](night-5/signal/first.txt).
The 20 starts had six cases each, 62,091 states in all. Seven
removed benches left the pelvis moving just over 2 m/s when a
collision sweep stopped it after the joint solve. One other start
tipped forward in the transition into the clip. Largest separation
41.89 mm against the 5 mm limit. One fall threw the body back into
the air. Keep the missing-seat cases, including all their joint checks.
The [import tests](night-5/signal/import.txt) and
[cue tests](night-5/signal/track.txt) passed. There was no new
dependency or remote generation.

**D3 passed on the fifth version for the authored performances.**
[Signal at the platform](night-5/films/signal.mp4) ·
[Tests, commands and misses](night-5/signal/README.md).

- Attempts two and three each held 19/20. A boot that looked
  planted carried zero, then 6.37 N. Require over 10 N per boot
  and positive contact impulse on every tick for a full second.
  Attempt four held the original 20. An additional 20 exposed
  a 5.22 mm opening at a blocked elbow. The hip angle had also
  changed at the last key. Both tests stand.
- In the fifth, [20/20 original](night-5/signal/final.txt) and
  [20/20 additional](night-5/signal/additional.txt) held over
  124,680 states in 240 worlds. Every actor made three full
  strokes, pointed for 69–98 ticks and sank at least 29.65 cm
  with both thighs and both boots loaded. All 32,010 performance
  hashes and 17,488 after seeking matched the observer.
  Worst anchor separation 0.4691 mm. Worst excess at a joint
  0.001464 rad against 0.01. No new or stronger motor.
- *Could a rule be putting the hand there?* Changing only the
  shoulder keys lowered the glove by at least 32 cm. Putting a wall
  in the way shortened the reach by 8.6–20.5 cm under identical
  arm requests. Removing the support made all 40 actors fall.
  Removing the cues removed all three actions.
- Predicting the turn of a falling joint globally broke two broad
  jumps. Opt in on the platform. All 120 earlier course records
  reproduced. In a separate replay of the [old missed seats](night-5/signal/archived.txt),
  the premature forwards stumble on seed 53775 still opens the
  elbow by 27.3 mm. The new clip starts from the actual idle bend.
  It avoids that fall. There is no general fix for a loaded palm.
- [756 pictures](night-5/signal/film.txt) matched all headless
  hashes, 76.2 ms per captured picture during parallel tests,
  over 40 ms. The point uses a mitten, and the arms look stiff
  at rest. [0103](../decisions/0103-clips.md) and
  [0104](../decisions/0104-turning.md), provisional, chosen
  unattended. Omit the clip cues and restore the plain porter
  for 0103. Omit `world.impacts` and its fixed field for 0104.
  No new dependency, service job or director action.

**E3 testing.** *Will the game still run from another folder without
the checkout, the compiler or the source rules?* Compare both native
games against complete source traces and start the real Linux window.
[0105](../decisions/0105-build.md), provisional, chosen unattended.
Omit the game builder and standalone startup to undo.

**E3, first platform check.** *A launch from the checkout can quietly
use the author's compiler or assets.* No search path, an empty working
directory and a new location for the game. [Results and film](night-5/portable/README.md).
`eng build` on Linux delivered 22/22 Topple replays including 12
wins and 10 losses. All 8,822 states matched. The 12 games and eight
other worlds matched 14,597/14,597 states. The packaged Signal film
matched all 756 PNGs, all trace rows and the entire MP4. 20/20 data
changes, six other launches and 11 bad builds were refused. No
dependency or service job.

The [Windows test build](https://github.com/obsessixnv/auteur/actions/runs/49208509557/job/151382454081)
failed with `error[E0433]: cannot find unix in os` in the link fixture.
Use the Windows file and directory functions there. Preserve the full
test on both platforms. Local rerun `5 passed, 0 failed` including
20 seeded relocations. Windows execution and a real two-folder run
still required. [0105](../decisions/0105-build.md), provisional, chosen
unattended. Omit the builder, embedded startup and CI check to undo.

**E3, real windows.** *Will the packaged art, music, animation and
choices still work?* [60/60 Linux launches](night-5/portable/windows-linux.txt)
across three games. 20 different Dispatch plays, 20 distinct starts
in Signal and 20 in First Lift. All 9,111 window states matched source
replays. The 40 sounding windows sent audio to the local file device.
The 20 silent ones sent none. [Linux CI](night-5/portable/ci-linux.txt)
reported the same outcomes and final hashes in all 22 Topple runs.
No new decision or director action.

### Round 3 review

A new critic tested `d3cd5a9..c55b3cb`. [Objections and reproductions](night-5/round-3/critique/README.md).
The [workspace suite](night-5/round-3/workspace.txt) reported
`432 passed 0 failed 0 ignored` before these extra challenges. A
normal test pass missed real failures.

- **D3 reopened.** Weakest result. [Watch the two seconds after the
  cut](night-5/films/missed-cut.mp4). All 20 actors sprang up and fell
  just after the sit cue. With the extra three seconds, 0/40 stayed
  seated, though 39,210 states and 24,688 after seeking still matched.
  [The new test](night-5/round-3/critique/after.py) is red. Version
  five failed. Leave the repair to the next D turn. [0103](../decisions/0103-clips.md)
  still applies. No change of cue length or tolerance.
- **A2 reopened.** *What happens if I lift the stick and push again?*
  [73/80 held](night-5/round-3/critique/pauses-before.txt).
  Four misses uphill and three at a run, including one standstill
  with 65 mm drift. Recheck all original controls as well as the new
  streams. [0097](../decisions/0097-summit.md) still applies.
- **B3 repaired.** [The glove](night-5/round-3/critique/tear.png)
  stretched toward the shoe without a single change of simulation
  state. Reject disconnected skin influences on the welded mesh.
  [20/20 original edits](night-5/round-3/critique/gloves-after.txt)
  and [40/40 additional ones](night-5/round-3/critique/skin.txt)
  refused. 96 store tests passed. [0101](../decisions/0101-porter.md),
  provisional, chosen unattended. Omit the connected region check to undo.
- **C3 held for the lighting effect.** The 20 window times are from
  one sequence. The independent light transport tests still stand.
  The critic preferred the shadow detail of ordinary PBR. Keep both
  choices under [0102](../decisions/0102-rays.md).
- **E3 repaired in part.** *Will the builder accept an engine missing
  its executable section?* It accepted [20 damaged copies](night-5/round-3/critique/cuts-before.txt).
  [All 20 now fail](night-5/round-3/critique/short.txt), along with
  [80 ELF and PE mutations](night-5/round-3/critique/segments.txt).
  The earlier test of the embedded code excluded partial games in
  20,497 truncations. Only [640 yielded explicit errors](night-5/round-3/critique/torn.txt).
  Using both CI programs, [20/20 pairs](night-5/round-3/critique/pairs.txt)
  matched the expected native programs and shared identical data
  and rule bytes. Windows execution remains to be confirmed.
  [0105](../decisions/0105-build.md), provisional, chosen unattended.
  Restore the previous runner reader to undo the check.

No new dependency, service use or director action during this review.

**A2, versions three through five.** *Can I change my mind while
stopping?* [Commands, controls, skids and film](night-5/round-3/critique/stride/README.md).
The third and fourth versions held 16/20 then 19/20 of the critic's
sprint restarts. On the hill they held 73/75 then 75/75 in the
systematic test. Waiting for the trailing shoe and restarting from
the measured stance recovered 40/40 seeded climbs too.

Version five ran all 100 earlier sprint trials and 60/60 critic
inputs but only 59/60 further inputs. [Watch 94633](night-5/films/stumble.mp4)
fall. A separate set of 276 observations held 273 stops, with 44
skids above 5 cm in the same interval used for continuous running
and a further inverted shoe. [Input and measurements](night-5/round-3/critique/stride/extra.tsv).
The new checks remain red. This is the fifth version this round.
Leave A2 for the next round. [0097](../decisions/0097-summit.md),
provisional, chosen unattended. Restore the rules and sprint world
from `8a0533e` to undo. No dependency, service job or director action.

**Other CI failures.** A [macOS run](https://github.com/obsessixnv/auteur/actions/runs/49199233707)
interrupted `walk` at input 851 of 50111. [A later run](https://github.com/obsessixnv/auteur/actions/runs/49203593958)
passed. A [Linux runner](https://github.com/obsessixnv/auteur/actions/runs/49209606609/job/151385964355)
later reported `rule "a" exceeded its 250 ms budget` and the same for
`bells` while checking error handling. Both passed in the full local
suite. The cause of the timing differences is unresolved. Keep
the budget and every case.

## Round 4

### A2 · Interrupting a run

**Still failed at the start of this round.** The third critic's
[inputs](night-5/round-3/critique/stride/extra.tsv) catch a clear
[fall](night-5/films/stumble.mp4) and skids. A sceptic would ask
if a more convenient restart tick would hide a bad plant. In 16
of the skidding pauses the runner already exceeded 5 cm before
the controller accepted the new request. Keep the floor, boot
geometry and torque limits unchanged. Check every loaded stance
against the existing limit, including those on the original
276 inputs. [Decision 0097](../decisions/0097-summit.md) records
the experiment. Undo by restoring the sprint rule and its world
from `c7860a5`.

**Climb regression.** All seven original groups still match. The
[comparison](night-5/round-4/sprint/climbs.txt) found 180/180
identical outcome rows and 219,261/219,261 states, including 100
runs that began at the gap. This protects the earlier results
through the uphill restart fix. No new claim on the flat run yet.

**Failed after five changes.** `python3 -B docs/milestones/night-5/round-4/sprint/starts.py --jobs 10`
reported `balance and stop misses 5 slides or inverted 30 both checks held 129 of 161`
on the fifth change. The retained version had four balance or stop misses.
[Results and the five changes](night-5/round-4/sprint/README.md)
show why we kept it. Levelling the foot made 94633 stop but left
five different falls. A landing that looks flatter still loses load
when the leg rebounds. Keep this failure for the next round. No new
dependencies or director action.

### B4 · Lost property

**Passed.** Built 30 separate objects for one mountain station from a
[shared brief](../../scenes/look/depot/brief/look.md). The first
generation job is for surface colour. The engine uses the saved
image locally. [0106](../decisions/0106-depot.md) is provisional,
chosen unattended. Omit the depot and its models to undo.

[Film](night-5/films/depot.mp4) · [Measurements and written assessment](night-5/depot/README.md)
· [Ready-to-use kit](../../scenes/look/depot/README.md).
`bash docs/milestones/night-5/depot/verify.sh target/repeat-counter`
reported `30/30 held, 5430 matching states, 1830 supported ticks`.
All 30 distinct shapes and six surfaces rebuilt identically from
local recipes. Both 600-frame comparison films reproduced byte for
byte. The 30-second catalogue matched all 1,800 headless states
and averaged 31.6 ms per captured picture after including a slow
6.36 s first frame. Measured 83.77, combined 82.64 out of 100
against the agent proposal.

*Could the background earn that score alone?* The empty set
scored 83.93 against 84.45 with the objects in 600 additional
pictures. Require a visible difference for each item in 20 seeded
views. All 600 held, minimum 6.2396% of pixels, including shadows.
Inspect the false lens highlights and the fabric weave on the cheese.
No director approval implied. One job of 40, no new dependency.
B2 still awaits a connected 3D service.

### C4 · The regatta

Starting a 1080p camera tour with a fleet of detailed balloons.
A sceptical director could hide a million faces behind a wall,
count geometry the engine never drew or stop the timer at GPU
submission. [0107](../decisions/0107-detail.md) sets the view,
quality and timing checks ahead of the run. Provisional, chosen
unattended. Omit the `lod` entry in a recipe to undo.

**C4 passed.** [Watch the regatta](night-5/films/regatta.mp4) ·
[Measurements and reproduction](night-5/regatta/README.md) ·
[Command output](night-5/regatta/controls.txt).

```text
regatta course
600 frames 1920x1080 133.813 fps, mean 7.473 p50 7.454 p95 7.910 p99 8.231 max 9.334 ms, 0 over 1/60 s
156 moving, 600 views, 600 images, 1289232 to 1417680 selected triangles, 12 bodies switched
20/20 views   3120/3120 crowns   minimum 77/81   worst channel 0.22989 at tick 375
```

Even the least detailed selection exceeds a million triangles before
rasterization, excluding the village, water and peaks. Three 600-frame
runs apiece in judge and PBR on the RTX 3060. Zero late frames.
Slowest 9.884 and 15.701 ms respectively. The full-detail control
also passed. Six runs and the control matched their independent
films on 4,200/4,200 timed states and pictures. 601/601 repeated
judge PNGs identical. Separate capture averaged 29.3–29.5 ms in judge
and 35.4 ms in PBR. At the [worst view](night-5/regatta/judge.png)
the distant braid sparkles at either detail. [PBR](night-5/regatta/lit.png)
softens the stitching but mutes the peaks. The offscreen control
failed as intended. 101 store and 64 render tests passed. No new
dependency or generation job. No decision waiting.

### D3 · Stay seated after the cue

*The film cuts before the fall.* The [critic's check](night-5/round-3/critique/after.py)
caught all 40 actors losing their seats. Require another 180 ticks
of measured support after the same clip stops. Keep every earlier
test, including the missing bench.

**D3 repaired.** [The original cue past the cut](night-5/films/stay.mp4) ·
[A second gesture](night-5/films/second-point.mp4) · [Results and commands](night-5/round-4/seat/README.md).

```text
40 of 40 remained seated for 180 extra ticks, 39210 states and 24688 states from seek matched
40 late seeks, 31940 matching states
40 of 40 held on 1800 extra ticks, 104010 states, 72040 rolling seconds
20 of 20 remained seated through the second point
```

The game remembers authored motor goals when the thighs have support.
The same 40 starts kept both boots and both thighs loaded throughout
30 more seconds. The 240 previous controls matched all 124,680
physical observations. The new declared values changed state hashes.
Replays of the new worlds matched, including after the clip.
An independent agent changed the last nod and overlaid another
point. All 20 seated performances followed the changed sample,
raised a hand and returned to their saved goals. Both films
matched headless runs on 656 and 933 states. The mittens stay out
in front after the signal. Rising requires another authored motion.
[0108](../decisions/0108-seated.md) is provisional, chosen unattended.
Undo by removing the wrapper and its 24 world values. No engine
change, new dependency or director decision.

### E3 · Native Windows result

**Passed.** *A second folder can look right and still fail to
start.* The relocated program ran the same two known sessions
and 20 seeded sessions in an empty directory on both platforms,
with no compiler search path. [Jobs, outputs and the one-command build](night-5/round-4/portable/README.md).

```text
linux verified 22 runs, 12 wins, 10 losses, 8822 matching states
windows verified 22 runs, 12 wins, 10 losses, 8822 matching states
```

All 22 outcomes and final hashes agreed across hosts. Windows
repeated the result after the link test fix. The 20 two-folder
builds already checked the complete native prefixes and identical
appended game and data bytes. The [film](night-5/films/signal.mp4)
and real windows were on Linux. Windows was headless. Both operating
systems still need their platform libraries. No human test implied.

An extra audit now records hashes of every installed file and of
all state sequences. The local Linux check matched. The first
Windows logs predate these digests. Cross-host file comparison will
follow on the first revision that prints them. [0105](../decisions/0105-build.md),
provisional, chosen unattended. Remove the receipt and paired
comparison to undo the extra audit. No dependency, service job
or director action.

### Round 4 review

**A2 still failed.** A fresh critic checked `c7860a5..8bae425`.
It [recomputed](night-5/round-4/critique/audit.txt) all 966 results.
[442 workspace tests](night-5/round-4/workspace.txt) passed locally
with none ignored, including earlier regressions. Extra stress tests
below run separately.

**CI deadline.** [macOS](https://github.com/obsessixnv/auteur/actions/runs/49218769101/job/151415269798)
[stopped](night-5/round-4/critique/mac.txt) at the sixteenth of
20 direction trials on `greet`. *Is a rule running too long or is
its worker being delayed?* The old error cannot separate them.
The [watchdog](../decisions/0109-alarms.md) now reports the guarded
interval and first expiry check. It leaves an earlier alarm alone.
The same limits of 250 ms and 2 s are in force. Provisional, chosen
unattended. Restore the earlier notification logic to undo.
No new dependency.

`cargo test --locked --offline -p script -- --include-ignored --nocapture`
[43 passed](night-5/round-4/critique/watchdog.txt), 20/20 seeded
hangs interrupted by name, 40/40 clean neighbours. A genuine load
loop hit 2,000.069 ms and recovered. [27/27 serial rules](night-5/round-4/critique/serial.txt)
and [20/20 local direction trials](night-5/round-4/critique/direction.txt)
passed. A long host stall can still fail a cue.

**B4 is the critic's weakest claim.** [The extended check](night-5/round-4/critique/)
confirmed the appearance measurements and every fitted box hash.
*What about a harder landing?* `drops.py` failed. 77/80 single
and 591/600 grouped landings held the original rest limits. A rope
really moved. One snowshoe reported motion for at least eight seconds
with a constant pose and hash. Both failures are filed with the red
test. The kit's appearance and fit stand. The goggles and binoculars
need more distinct shapes. The cheese looks woven.

**C4 on a busy machine.** *Are those just the best camera angles?*
The [new route](night-5/round-4/critique/course.txt) changed all
600 pictures and passed at 112.971 fps. Every one of 3,120 crown
checks passed. I got 49 late frames and a failed p95 while running
other tests concurrently, then zero late in 1,200 frames after
they finished. All 1,800 image and state digests matched. Short
captures including startup exceeded 40 ms per picture.

**D3.** *Can I reuse the standing wave on the seat?* [Watch the
worst remaining case](night-5/films/wave-seated.mp4), 432/432 states
matched. [Five results](night-5/round-4/critique/README.md)
including the original were 20, 29, 39, 46, 56 of 60. All 20 seated
points and quiet controls now hold. Neither boot breaks contact on
any wave, but 4/20 still unload foot 32. The extra test stays
failed. The [original performances](night-5/round-4/critique/controls.txt),
40 long holds and 20 separately authored seated gestures all passed
again. [0108](../decisions/0108-seated.md), provisional, chosen
unattended. Undo by restoring the direct hinge sample in Signal.
No new dependency, generator job or director action.

**E3.** The critic [replayed](night-5/round-4/critique/witness.txt)
all 8,822 Linux states and rejected both older Windows logs as
proof of their file contents. The Linux runner for `8bae425` passed
22/22. Windows is still building the matching receipt.

## Round 5

### A2 · Brake, then change direction or start again

**Failed after five changes.** `python3 -B docs/milestones/night-5/round-4/sprint/starts.py --jobs 10`
defines the 161 difficult starts. [Diagnostic runs](night-5/round-5/sprint/)
held 116, 115, 110, 130 and 132, against 109 at entry.
*Would taking the best keep me upright?* It prevented the
[filmed fall](night-5/films/stumble.mp4) but lost balance in five
other cases. All 13 original restarts exactly three steps after
braking exceeded the slide limit. Levelling the foot and smoothing
the forecast helped. At release, a lightly loaded sole can still be
dragged while its partner arrives. The earlier rule remains in use.
[0097](../decisions/0097-summit.md), provisional, chosen unattended.
Omit the experimental patches to undo. No dependency, service job
or director action.

### B5 · One style line

**Passed for the complete B4 kit.** [Watch Moonline](night-5/films/moonline.mp4)
· [Rebuilds, controls and written review](night-5/round-5/moonline/).
One additional service job, 2/40 total. Reproduction starts at
the archived images. The provider did not return seeds or prices.
The engine contacts no generator. An unrecognised sentence fails
until an agent supplies a matching source.

*Did the shelf change while the objects stayed the same?*
`rebuild.sh` restored the original bytes. `sequence.py` held
20/20 separate collections, with 720 matching buffer pairs and
120/120 changed maps. `studio.sh` and `difference.mjs` removed the
shelf and compared each of 36 pieces from 20 angles. All 720 passed,
with at least 99.73% of the common foreground changed. 720 reused
and 720 empty comparisons failed. All 720 repeated PNGs agreed,
1,800/1,800 counter states matched and 480/480 malformed selections
were refused.

The first version gave the clock a knitted face. I added separate
locally generated finishes for 15 hard goods. A first rebuild missed
one normal map. All 108 bindings now reach changed maps. The final
film scored 82.42 measured, 82.00 with my assessment against my
own proposal. The coffee still looks blue. No new dependency or
director decision. [0106](../decisions/0106-depot.md), provisional,
chosen unattended. Choose `style.txt` again to undo the style change.

### E3 follow-up · Both native receipts arrived

**Passed.** The critic wanted proof that the two folders from one
command contained the same games that ran in CI. I took both checked
engine archives from `8bae425` and ran [the comparison](night-5/round-4/portable/README.md).
[All six files](night-5/round-4/portable/both.txt) matched their native
digests. The same 22 outcomes and 8,822 states matched on
[Windows](night-5/round-4/portable/windows.txt) and
[Linux](night-5/round-4/portable/linux.txt). This covers the actual
headless executables. Windowed play on Windows still needs a witness.
No change to the design or the previous films.

### C5 · Four workers in one freight yard

**Passed for the visual comparison.** [The same yard](night-5/round-5/yard/README.md)
has four physical characters, stairs, a ramp, a hinged door and 20
loose objects. At 1280 × 720, the [timer](night-5/round-5/yard/timing/summary.md)
counts rules, physics, drawing, readback and checks. Film capture
adds the cost of writing the pictures. The films include tick zero.

| Film | Mean ms | p95 ms | Capture ms | Measured /100 | My read /10 | Combined /100 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Stylised](night-5/films/yard-stylised.mp4) | 13.142 | 19.190 | 39.1 | 70.48 | 8.0 | 73.33 |
| [Semi-realistic](night-5/films/yard-semi-realistic.mp4) | 13.443 | 20.228 | 52.1 | 70.26 | 7.5 | 71.68 |
| [Realistic](night-5/films/yard-realistic.mp4) | 11.655 | 12.731 | 39.6 | 81.92 | 4.7 | 71.45 |

*Could the actors be invisible or all following one input?*
[20/20 four-player runs](night-5/round-5/yard/cast.txt) held.
Stopping one player left the other three measurements unchanged
in all 60 comparisons. Each jacket changed at least 929 pixels
at [20 starts per look and render mode](night-5/round-5/yard/starts.txt).
Restoring the dye restored every byte. All 72,120 states matched
the independent replays. The [first stylised deck](night-5/round-5/yard/before.txt)
scored 62.79. Grouping the boards raised it to 70.48 with the
same measurement bands. The realistic study still looks like
painted miniatures. No director pictures were present.

*The stairs and door could be scenery.* The first door jammed at
37°. A slimmer leaf opened but [three rolling loads](night-5/round-5/yard/overlap-before.txt)
still entered it by over 20 mm. Predicting contact on free bodies
cut the maximum to 4.17 mm. [All 20](night-5/round-5/yard/fittings.txt)
traversed the doorway. Locking it blocked all 20. The other loads
used all four steps and the ramp, and all 400 cargo placements landed.
The four workers walked the flat deck only. A5's ten-minute
random test is still outstanding.

No new dependency, paid job or required director action.
[0110](../decisions/0110-yard.md) and [0111](../decisions/0111-loose.md)
are provisional, chosen unattended. Select a different world to undo
the yard. Omit `world.impacts loose` to restore the earlier contacts.

### D4 · Recover a delivery in progress

**Passed.** [Switchback](../../scenes/story/switchback/README.md)
connects three courses. [Film](night-5/films/switchback.mp4) ·
[Commands and evidence](night-5/round-5/levels/README.md).
The native Linux build, the PBR film and headless source all gave
the same 1,800 trace rows. The [capture](night-5/round-5/levels/film.txt)
averaged 26.2 ms with a 1,027.7 ms worst picture at 1280 × 720.

*You could put the ball at a marker, set the score and lose the
momentum.* [20 routes](night-5/round-5/levels/restart.txt) quit
after six different events each. All 120 restarts held, including
a moving stamp. All 20 missed jumps lost and left an earlier
checkpoint intact. All 20 retries won. The comparisons covered
57,424 rows. [20 cold windows](night-5/round-5/levels/windows.txt)
matched all 910 resumed rows and re-recorded all 16,722 states.
[690 pictures and 552,000 stereo frames](night-5/round-5/levels/pictures.txt)
matched exactly. [Twenty-four forks](night-5/round-5/levels/forks.txt)
tested dialogue, shared worlds, rewards and rejected ambiguous exits.

[All 200 bad attempts](night-5/round-5/levels/tamper.txt) failed,
including a correct replay one tick short of a checkpoint with the
checksum repaired. [61 CLI tests and 20 package seeds](night-5/round-5/levels/tests.txt)
passed. Older runners accepted a folder they could not start.
A [second compatibility check](night-5/round-5/levels/old-after.txt)
now refuses both old runners for level games. Saves replay from
the beginning and cost more to open as a run gets longer.

[0112](../decisions/0112-levels.md) is provisional, chosen unattended.
Omit `--levels` and `--progress` to return to individual worlds.
No new dependency, service job or required director action.

### E4 · Last Post, before the opening sequence

**Failed.** [The first 52 seconds of gameplay](night-5/films/last-post.mp4)
show a solo walk, a two-person delivery and a bell tower duet.
[Commands, tests and five attempts](night-5/round-5/post/README.md).
The [film](night-5/round-5/post/film.txt) reaches the rack at 838,
the next level at 2384 and a win at 2911. PBR capture at 960 × 540
averaged 23.1 ms, worst 3,586.5 ms. D5 has yet to supply the opening.
The scene change at the rack restarts both characters on marks.

*An automatic lift might work with one player absent. A score could
hide a skid.* [20/20 solo walks](night-5/round-5/post/walk.txt)
reached the lift. The 40 controls did not. [20 paired runs](night-5/round-5/post/routes.txt)
won. The initial [force check](night-5/round-5/post/trial-1.txt)
matched 33,060 visible states. Both people supported the free 20 kg
parcel for over 4.75 m. All 20 loads also touched an upper arm, and
nine runs slid over 50 mm in a single plant. [Trial five](night-5/round-5/post/trial-5.txt)
cleared the upper arms 20/20, but all 20 exceeded the slide limit.
Worst 118.66 mm. Left the red checks and the least slippery version
for next round. No human or physical pad has tested this.

[0113](../decisions/0113-two-players.md) and
[0114](../decisions/0114-freight.md) are provisional, chosen unattended.
Use a two-column key table to undo split controls. Select another
level list to omit the freight sequence. No new dependency, service
job or required director action.

### Round 5 review and pre-merge checks

The [local workspace run](night-5/round-5/workspace.txt) before the
repairs passed 481 tests with none ignored. The [hosted run](https://github.com/obsessixnv/auteur/actions/runs/49233907721)
failed on Windows and Linux. The first independent review stopped
early. A fresh reviewer checked the fixes and found another way to
overwrite progress. These checks do not change the mission scores.

**D4.** *Can a rule lose, report `playing` and stamp a later save?*
The [same 20 inputs](night-5/round-5/critique/terminal.py)
[overwrote all 20 checkpoints](night-5/round-5/critique/terminal-before.txt).
In the level runner the first win or loss now fixes both result and
score. [All 20 retries](night-5/round-5/critique/terminal-after.txt)
preserved the original bytes, reopened at tick 1 and earned the stamp
on a fresh attempt. Single worlds still support a replay button.
`python3 -B docs/milestones/night-5/round-5/critique/terminal.py target/terminal`
uses a fresh folder. The original Switchback and branching checks
again matched 57,424 rows, 120 restarts and 24 forks. All 200
damaged or forged records were refused.

**Paths.** The [Windows test](night-5/round-5/critique/windows-before.txt)
lost a trailing directory component while constructing the argument.
Retain the literal text and assert that it reaches the parser.
[20/20 world and manifest cases](night-5/round-5/critique/literal.txt)
were refused locally. The fresh reviewer found that `--progress save/.`
could replace an existing `save`. Refuse directory syntax before
extracting the name. The [save test](../../crates/cli/src/levels/save/tests.rs)
refused 20/20 on new and existing paths. `cargo test --locked -p cli --bin eng`
passed 67 tests locally. [0112](../decisions/0112-levels.md) remains
provisional, chosen unattended. Restore the earlier terminal and
progress path checks in the levels module to undo. No new dependency.

**Linux.** The rule `deliver` hit its 250 ms budget at 250.102 ms in
the first parcel case. The exact cause is unknown. The four tests in
`cargo test --locked -p cli --test haul` passed locally in 260.45 s.
The budget, test and rule are unchanged.

## Merge checks after the night

### D3 · Reusing a standing wave on the bench

**Original cases repaired.** *Does the glove still make three strokes if the right boot
has to carry weight through every reversal?* The original rule kept
contact in all 60 cases but continuous load in only 56. Three attempts to change the shoulder or
elbow angle alone kept 49, 53 and 52. Easing the rise and responding
to actual elbow speed held [60/60](night-5/merge/seated.txt).
Every one of 20 waves completed three raised strokes. The seated
points and quiet controls each held 20/20.

[Watch the weakest wave](night-5/films/wave-supported.mp4) ·
[Film measurements](night-5/merge/wave-film.txt) ·
[Release replays](night-5/merge/seated-replays.txt) ·
[Other controls](night-5/merge/seated-controls.txt)

Boot 32 at tick 962 of seed 98450 had only 0.00311 N·s of impulse.
This is a narrow margin. Its lowest one-second mean was 28.28 N
against the 10 N floor. All 20,004 rolling seconds held. The film
reproduced 432 states. The earlier 240 controls matched 124,680
recorded states. All 40 longer holds and 20 revised takes held.

From the root with a release `eng` and the debug `gesture` example
built, use a fresh output directory.

```sh
export ENG="$PWD/target/release/eng"
python3 -B docs/milestones/night-5/round-4/critique/standing.py target/waves
# 60 of 60 passed, 68844 states
python3 -B docs/milestones/night-5/merge/seated.py target/waves
# 60 replays, 68844 exact states, 5600 more after seeking into the wave
```

[0108](../decisions/0108-seated.md) is provisional, chosen unattended.
Restore the seated wave in `onBench` from `f0471bc` to undo. No new
dependency, generation job or director action.

### First correction round · Three checks still red

**A2, B4 stress test and E4.** [Measurements, objections and
commands](night-5/merge/first/README.md). Each reached five failed
corrections. Keep the failed versions out of the running game. The
fastest way to reduce skids still lost balance on the final release.
At best, 149/161 sprint cases held. The original drops missed 167
ticks on 12 of 680 landings. Reducing this to two ticks on one
clock still fails. On the fifth carry attempt 4/4 diagnostic pairs
held the load on their forearms, but one boot moved 85 mm on a
single plant and one delivery ended a tick early.

[0097](../decisions/0097-summit.md), [0106](../decisions/0106-depot.md)
and [0114](../decisions/0114-freight.md) are provisional, chosen
unattended. Discard the sprint, rolling resistance or freight
experiment respectively to undo. No change to those production
modules in this round. No new dependency or asset job.

### Independent check of the first corrections

**D3 reopened.** *Would the same hand motion still leave both boots
loaded on a low bench?* The critic repeated the original 60 cases
and the entire release comparison byte for byte. Of 20 new benches
from the same ranges, [4/20 held before](night-5/merge/first/waves-before.txt)
and [17/20 held after](night-5/merge/low-bench-before.txt). Boot 32
had five zero impulses across seeds 99098, 101867 and 101942.
All three unloaded at stroke offset 117 while the contact flag and
one-second loads still passed. All 24,292 states and 5,600 after
seeking agreed. The check caught a wrong hash at tick 1027.

`python3 -B docs/milestones/night-5/merge/low_bench.py target/waves-low`
adds those 20 waves. The [review](night-5/merge/first/README.md)
also distinguishes a missing measurement for an inverted boot from
an ordinary skid and adds reproducible depot trace checks. The
critic ranked D3 the weakest accepted result and E4 the weakest
failed experiment. None of the 19 diagnostic carries kept every
plant below 50 mm. The three new cases stay open under
[0108](../decisions/0108-seated.md).

### Second correction round · Settling on an edge or corner

**B4 extra drops passed.** *Did a body fall asleep with a false
zero, or did the solver change the rest of the game?* An angled
snowshoe could sleep on a loaded edge with its centre of mass off
that edge. It stopped moving while still reporting 0.144 rad/s.
The fix delays sleep there and resists prolonged rocking on a
stationary floor. It leaves unsupported flight alone. Four
[regression tests](../../crates/kernel/tests/landings.rs) check
speed, spin, separation, actual movement and a replay from tick
83. [All four failed before](night-5/merge/second/rust-before.txt).
A fifth test checks that editing or replacing either body cannot
carry a previous contact into the next landing.

| Solver | Seeds 99911–99930 | Seeds 238001–238020 |
| --- | ---: | ---: |
| [Before](night-5/merge/second/landing-before.txt) | 668/680 | 676/680 |
| [Wider patch only](night-5/merge/second/rolling-1.diff) | 680/680 | 678/680 |
| [Also resist a prolonged pivot](night-5/merge/second/rolling-2.diff) | 680/680 | 678/680 |
| [Stronger pivot resistance](night-5/merge/second/landings.txt) | 680/680 | 680/680 |

The [two rejected versions](night-5/merge/second/settling.txt)
missed 41 then 6 rest ticks on the second set. In the release run,
0 of 82,960 rest observations missed. Worst gap 0.2954 mm or less,
speed 0.00177 m/s or less and spin 0.01194 rad/s or less. This is
a real physics change. Of 1,360 additional landings,
[88 ended differently](night-5/merge/second/impact.txt), 21 of them
more than 1 cm away. The snowshoe changed most at 53.25 mm. All
initial and tick 15 states agreed. The 30 original depot traces
and M1 agreed on all 6,031 states. [Ten control scenes](night-5/merge/second/motion.txt)
preserved another 1,810 hashes, including spin, a rolling ball,
loads, joints and a stack.

```sh
cargo test --locked --offline -p kernel -- --include-ignored --nocapture
# 34 passed, 0 failed, 0 ignored
cargo test --locked --offline -p cli --test m1 -- --include-ignored --nocapture
# 5 passed, 0 failed, 0 ignored
cargo build --locked --offline --release -p cli --bin eng
export ENG="$PWD/target/release/eng"
"$ENG" bench scenes/m1_chaos.scene --ticks 6000
# 6000 ticks in 1.679 s = 3573 ticks per second
python3 -B docs/milestones/night-5/merge/second/landings.py target/landings
# original exit 0 additional exit 0
python3 -B docs/milestones/night-5/merge/first/originals.py
# Depot matched 30 original traces, 5430 states, 6031 including M1
python3 -B docs/milestones/night-5/merge/second/motion.py
# 1810 unchanged control hashes, plus 60 passive boxes for comparison
```

[Kernel output](night-5/merge/second/kernel.txt) ·
[M1 output](night-5/merge/second/chaos.txt) ·
[0106](../decisions/0106-depot.md), provisional, chosen unattended.
To undo, remove the rolling module and its two calls from the
simulation. No new dependency, asset job or director action.

### Second correction round · Wave on the lowest bench

**D3 passed on the first full correction.** *A boot might just skim
the ground at the reversal. Could the test pass because the hand
barely moved?* Track four separate impulses at every seated tick
and the actual wrist path. The earlier rule measured only the elbow
slowing. The [new shoulder target](../../scenes/body/signal/rules/perform.ts)
also uses the upper arm's angular velocity relative to the chest.
All 140 waves completed three strokes. The test requires at least
two. Each of the 20 points held for 80 ticks. All 20 quiet controls
passed. The clips, motor caps, rig, timing and contact tests are
unchanged.

| Inputs | Held | States | Lowest impulse in N·s |
| --- | ---: | ---: | ---: |
| [Original holds, waves and points](night-5/merge/second/wave-support.txt) | 60/60 | 68,844 | 0.16918 |
| [Critic's low benches](night-5/merge/second/wave-low0.txt) | 20/20 | 24,292 | 0.09988 |
| [Next low benches](night-5/merge/second/wave-low1.txt) | 20/20 | 24,629 | 0.12115 |
| [Third group](night-5/merge/second/wave-low2.txt) | 20/20 | 23,998 | 0.08533 |
| [Corners and near-boundary starts](night-5/merge/second/wave-edges.txt) | 60/60 | 73,005 | 0.09463 |

[All 40 original wave minima improved](night-5/merge/second/wave-before-after.txt).
The three previous failures at +117 now measured 0.12458, 0.14844
and 0.19957 N·s. The smallest remaining impulse was on boot 32 at
tick 982 on seed 107018, four ticks after the clip ended. This
clears the positive impulse test but falls short of a separate
0.1 N·s target considered during calibration. Across
[68,248 rolling seconds](night-5/merge/second/wave-pressure.txt)
the smallest average boot load was 22.56 N against the 10 N floor.

The release game matched all 214,768 observer states plus 39,200
after seeking. [Original replay counts](night-5/merge/second/wave-seek.txt).
The [unchanged states and goals](night-5/merge/second/wave-same.txt)
include every hold and point and all wave prefixes. Eighteen
short calibration starts are outside the five groups.

```sh
cargo build --offline --locked --release -p cli --bin eng
cargo build --offline --locked -p cli --example gesture
export ENG="$PWD/target/release/eng" JOBS=3
v=docs/milestones/night-5
m="$v/merge"
out=target/wave-check
python3 -B "$v/round-4/critique/standing.py" "$out/base"
python3 -B "$m/seated.py" "$out/base"
for i in 0 1 2; do
    python3 -B "$m/low_bench.py" "$out/low$i" --group "$i"
done
python3 -B "$m/second/corners.py" "$out/extra"
python3 -B "$m/second/pressure.py" "$out"/{base,low0,low1,low2,extra}
# 180 performances, 214768 states, 68248 complete one-second windows
python3 -B "$v/round-4/critique/film.py" "$out/film"
# 432 states reproduced
```

[Watch the wave on seed 98450](night-5/films/wave-balanced.mp4).
The first [capture under load](night-5/merge/second/wave-capture.txt)
averaged 60.1 ms per picture. **Over budget** at 1280 × 720.
Keep the separate 40 ms limit. [0108](../decisions/0108-seated.md),
provisional, chosen unattended. Restore the seated wave in
`onBench` from `35df22a` to undo. No new dependencies, generation
jobs or director action.

**D3 recheck.** *Did the new motion still work over the original
long holds, and could this machine record it within budget?*
[Regression output](night-5/merge/second/wave-regressions.txt).
All 124,680 earlier observations reproduced. 40/40 held for
1,800 extra ticks, and all 20 retakes stayed on the seat through
a second cue. Running the same film command without the concurrent
training and replay jobs [took 24.6 ms per picture](night-5/merge/second/wave-quiet.txt)
on average, below 40 ms. The slowest picture took 1,103.7 ms.
Both recordings have the same 432 states. The budget is for the mean.
Neither measurement establishes smooth live playback during a build.

### Second correction round · Passing the parcel

[Watch the updated delivery](night-5/films/last-post-supported.mp4)
· [Play Last Post](../../scenes/last-post/README.md)
· [Original result](night-5/round-5/post/README.md)

**The carry passed. E4 is still incomplete.** The opening from D5
is missing. This is a scripted pair in one window on a straight lane.
No human has played it. This result covers neither a solo finish
nor the ten-minute slice.

*Could the pair win by sliding, pinning the parcel against an upper
arm or changing the transfer time?* The independent observer measures
support, the specific parts bearing the weight and the travel of each
planted sole. The first two corrections still failed the stricter checks.

| Isolated attempt | Support | Forearms only | Plant | Worst slide |
| --- | ---: | ---: | ---: | ---: |
| [1](night-5/merge/second/freight-1.diff) · [rows](night-5/merge/second/freight-1.tsv) | 20/20 | 13/20 | 17/20 | 53.68 mm |
| [2](night-5/merge/second/freight-2.diff) · [rows](night-5/merge/second/freight-2.tsv) | 20/20 | 18/20 | 20/20 | 45.15 mm |
| [3](night-5/merge/second/freight-3.diff) · [rows](night-5/merge/second/freight-3.tsv) | 20/20 | 20/20 | 20/20 | 45.15 mm |

[Trial output](night-5/merge/second/freight-trials.txt).
The patches use zero lines of context against `fa57b2f`.
On the second attempt the stand already held the case when an
[upper arm brushed it](night-5/merge/second/freight-elbows.txt).
The third eased the elbows back as the stand took the weight.
The integrated rule also reads both signs of a knee quaternion.
The [archived inputs](night-5/merge/second/freight-replay-old.txt)
gave the same 45 fields on all 20 rows as trial 3.

**In the game**, [20/20 pairs](night-5/merge/second/freight-game.txt)
reached both exits, won with 160 points and saved the win. The engine
recorded 62,620 states. The stricter yard check already in the game
delayed arrival on recordings 00, 01 and 02 by 54, 20 and 28 ticks.
The same input files on the game clock still reached the tower on the
original ticks. This accounts for 102 fewer states at the rack.
The observer [matched all 32,958 visible freight states](night-5/merge/second/freight-replay.txt).
[All 20 pairs](night-5/merge/second/freight-game.tsv) used only their
forearms to support the 20 kg load in flight. They carried it at
least 4.7779 m. The largest planted slide was 45.15 mm against
50 mm allowed. The largest unexplained impulse was 0.0000749 N·s.

The [approach](night-5/merge/second/freight-gate.txt) admitted 20/20
walkers and kept out 20 idle and 20 off-course players. The
[framing check](night-5/merge/second/freight-view.txt) covered 16,488
approach states. [All 40 drops](night-5/merge/second/freight-props.txt)
settled, 40 misses lost and all 7,240 states matched without models.
[The film](night-5/merge/second/freight-film.txt) averaged 22.1 ms
per frame with a 3,674.8 ms worst frame. All 3,130 hashes matched
the windowless run. The video and stereo sound decoded without error.

```sh
export ENG="$PWD/target/release/eng"
d=docs/milestones/night-5/round-5/post
p=scenes/last-post
r=target/last-post-check
python3 -B "$p/dispatch.py" --out "$r/yard"
python3 -B "$d/approach.py" "$r/yard/post.levels" "$r/approach" --jobs 2
OUT="$r" python3 -B "$d/projection.py" approach
python3 -B "$d/routes.py" "$r/yard" "$r/routes" --jobs 2
# full routes 20 / 20 including 62620 states
python3 -B "$d/load.py" "$r/yard/freight.world" "$r/routes" --jobs 3 --tag connected
# matched 32958
# support, forearms only, plant 20 20 20
python3 -B "$d/props_check.py" --yard "$r/yard" --out "$r/drops" --jobs 2
"$ENG" film "$r/yard/yard.world" --levels "$r/yard/post.levels" \
  --rules "$p/rules" --inputs "$r/routes/00/pair.log" --ticks 3129 \
  --hashes "$r/film.hash" --render pbr --size 960x540 --out "$r/film"
```

Use the release engine and `porter_load` example from the
[original instructions](night-5/round-5/post/README.md#reproduce).
[0114](../decisions/0114-freight.md) is provisional, chosen unattended.
Restore `scenes/last-post/rules/freight.ts` from `fa57b2f` to undo.
No new dependency, generation job or director action.

### Merge handover · 14 December 2026

> **Integration update.** [Decision 0115](../decisions/0115-corner-resistance.md) resolves the replay failure below. The earlier handover records the state of night/5. Sprint and restart stability remain open.

**Blocked. Keep `main` at `1676d37`.** The director asked to finish
running checks, commit completed work and stop. No fresh experiments,
test retries or full suite were started after that instruction. The
last complete local workspace run preceded the rolling change. Its
482 passes cannot clear the current branch.

**Replay regression.** *The depot trials and the original chaos run
passed, so did we preserve all prior replays?* No. Adding the M3 wind
rules to the same scene exposes a changed contact. CI and the
[local reproduction](night-5/merge/second/m3-red.txt) first disagree
with the recorded hashes at tick 320. The expected hash is
`1301e2627f2a6b09`. The branch gives `552130146cbf6574`.

```sh
cargo test --offline --locked -p cli --test m3 \
  m3_runs_with_rules_repeat_and_match_the_recorded_hashes -- --nocapture
# test result: FAILED. 0 passed; 1 failed
```

[Corner resistance](../../crates/kernel/src/rolling.rs), added by
`58b5fdc`, first acts on box 144 as its load moves between contact
points half a metre apart. Box 126 is also affected later. The
independent diagnostic recovered 601/601 reference hashes with
resistance disabled. That diagnostic is not the committed solver.
The proposed energy check remains untested and was left out.
Keep both the original [M3 reference](../../scenes/m3_hashes.txt)
and the [new landing checks](../../crates/kernel/tests/landings.rs).
The 1,360 passing drops still leave the replay failure open.

**A2 still fails.** On the last full 161-start check the retained
controller passed 109. The best
[first-round experiment](night-5/merge/first/README.md) passed 149.
The second round explored [braking](night-5/merge/second/sprint-braking.txt),
[restarting](night-5/merge/second/sprint-return.txt) and
[sole velocity at contact](night-5/merge/second/sprint-contact.txt).
Those are calibration runs on separate inputs, with distances in
millimetres. The last batch completed 21 settings on 13 motions.
The best combined score still included a 75.815 mm stance and
65.383 mm during the change of pace. The limit is 50 mm.
Two earlier probes under load hit the 250 ms rule guard at
250.149 and 250.076 ms. The guard stayed unchanged. No revised
sprint controller entered qualification or was committed this round.

**Other limits.** B2 is waiting for the director: no generator
connected. Two of 40 generation jobs were used. A3–A5, D5 and E5
have not started. The corrected two-player carry in `4b7d984`
clears its physical checks, but E4 still lacks its opening scene
and a verified solo route. There was no final round critic after
the stop request. All test limits and reference files remain intact.

**Checks already running at the stop request**

| Revision | Linux, macOS and Windows tests | Linux and Windows packages | Scale hashes |
| --- | --- | --- | --- |
| [`35df22a`](https://github.com/obsessixnv/auteur/actions/runs/49278874724) | All passed | Both passed | Matched |
| [`fa57b2f`](https://github.com/obsessixnv/auteur/actions/runs/49285443321) | All failed at the same M3 tick | Both passed | Matched |

The [Linux](https://github.com/obsessixnv/auteur/actions/runs/49285443321/job/151638772472),
[macOS](https://github.com/obsessixnv/auteur/actions/runs/49285443321/job/151638772837)
and [Windows](https://github.com/obsessixnv/auteur/actions/runs/49285443321/job/151638772865)
jobs all printed the same expected and actual hashes. The later
commits preserve the seated-wave evidence, correct Last Post and
record this handover. They leave the failing solver unchanged.
There was no merge.
