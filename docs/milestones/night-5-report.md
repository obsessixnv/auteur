# Night 5

Goal: a first version of the engine that a director can start making a
real game on. The five missions build toward one ten-minute slice.

| Mission | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| A · A character the player steers | Passed | Not started | Not started | Not started | Not started |
| B · Real assets through the gate | Passed | Not started | Not started | Not started | Not started |
| C · Looks, judged against a reference | In progress | Not started | Not started | Not started | Not started |
| D · Story tools | Not started | Not started | Not started | Not started | Not started |
| E · The slice and what surrounds it | Not started | Not started | Not started | Not started | Not started |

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

Limit of 40 jobs across connected services. Used 0. Local code builds and their deterministic reruns appear separately.

| # | Rung | Provider | What | Recipe |
| --- | --- | --- | --- | --- |
| Local | B1 | `enamel` | Flask, 20 seeded probes and deterministic rebuild tests, zero cost | [Flask](../../scenes/enamel/flask.recipe) and [seeded recipes](../../crates/cli/tests/support/flask.rs) |

## Waiting for the director

Nothing yet.

## Provisional decisions, chosen unattended

| Decision | What | Undo |
| --- | --- | --- |
| [0092](../decisions/0092-steering.md) | Live walking and two paces | Select the original trail with `trek` rules. |
| [0093](../decisions/0093-textured-models.md) | Metre-sized textured imports and fitted boxes | Use the original untextured mesh with an explicit box. |
| [0094](../decisions/0094-reference-judge.md) | Per-frame visual comparison and written assessment | Keep the films and omit `eng look`. |

## Rounds

### Round 1

**A1 passed.** [Measurements, failures and reproduction](night-5/helm/README.md)
and [30-second window input on film](night-5/films/helm.mp4).
`AUTEUR_HELM_JOBS=8 cargo test --locked -p cli --test helm -- --nocapture --test-threads=1`
returned `random passed 20 of 20`, `directed passed 20 of 20` and
`2 passed; 0 failed; 0 ignored`. An independent CLI replay matched
the traces of 407,708 states including all 40 starts. Each random
run lasted five minutes. The closest stop drift was 4.918 cm against
5 cm. The soles still creep. Half stick produced 49.18–50.73% of
the measured full deflection distance in 20 paired cases.

*Could it coast, slide or just follow a route?* Score signed airborne
foot travel, actual displacement, both planted soles after release
and all 12 drive limits on every tick. A full-size tap failed on
seed 50103. Releasing before the decision now earns a smaller step.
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

**C1 in progress.** No director references were present in `docs/look`. Prepare three proposals and judge each against its own description.
