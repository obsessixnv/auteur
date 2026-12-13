# Three studies for the Alpine world

There were no director references in [docs/look](../../../look/look.md).
Each of these studies has its own brief from `e77dfba`, written before
any of the studies were rendered. The numbers below measure resemblance
to each separate brief. They say nothing about the director's preference.

| [First lift](../films/stylised.mp4) | [Last post at the tarn](../films/semi-realistic.mp4) | [First ascent](../films/realistic.mp4) |
| --- | --- | --- |
| [![Gondola above a turquoise valley](stylised/preview.png)](../films/stylised.mp4) | [![Alpine refuge across a jetty](semi-realistic/preview.png)](../films/semi-realistic.mp4) | [![A brass compass on a contour map](realistic/preview.png)](../films/realistic.mp4) |
| [Stylised brief](../../../../scenes/look/stylised/brief/look.md) · [Assessment](stylised/report.md) | [Semi-realistic brief](../../../../scenes/look/semi-realistic/brief/look.md) · [Assessment](semi-realistic/report.md) | [Realistic brief](../../../../scenes/look/realistic/brief/look.md) · [Assessment](realistic/report.md) |
| 69.34 measured · 8.5/10 agent | 79.80 measured · 7/10 agent | 88.01 measured · 8/10 agent |
| **74.04/100** | **76.86/100** | **85.61/100** |

The stills are original frames at tick 120. I reviewed the encoded
opening, midpoint, last and weakest frames. Each report includes my
reasons, the weakest frame and a table of every frame. The clock marks,
the brass needle and the individual firs are visible at 1280 × 720.
I find the gondola the most distinctive. It still needs secondary motion.
The compass has the best material separation. Its window light and
contact shadows are painted for that one arrangement.

## What the judge missed

*Could any detailed scene pass as realistic?* I tried all nine
combinations using the same measurements, without a written mark.
The [full output](matrix.txt) keeps the fingerprints.

| Film | Stylised brief | Semi-realistic brief | Realistic brief |
| --- | ---: | ---: | ---: |
| Gondola | 69.34 | 70.23 | 81.28 |
| Refuge | 64.45 | 79.80 | 87.74 |
| Compass | 53.61 | 78.36 | 88.01 |

All three score highest against the realistic bands. The gondola has
33.84% fine edges on the scoring grid. The poster brief asks for 2–9%.
The metric counts crisp firs and cable fittings just as readily as
scratches and fibres. It knows neither subject nor composition. I kept
the original bands and require an agent to inspect the film before the
combined mark is printed. The reports label the measured part separately.

Real pictures give the judge more information. In each of 20 seeded
cuts I took a random reference from each MP4 and shuffled the references.
Each cut contains 12 other frames at least 51 ticks from their respective
references, in random order. The closest picture was from the correct
film on **240/240** frames across **20/20** cuts. This is recognition
within three very different scenes. Generalisation to the director's
art remains untested.

## Reproduction

Build `eng` with `cargo build --locked -p cli --bin eng`. Run these
from the repository root with Python 3, FFmpeg and the TypeScript compiler.

```sh
cargo test --locked --workspace --lib look:: -- --nocapture
cargo test --locked -p cli --bin eng
bash docs/milestones/night-5/looks/rebuild.sh
bash docs/milestones/night-5/looks/verify.sh
```

[Regeneration](rebuild.txt) reproduced all 277 generated files from
the Python sources in empty directories, including 99 models with
zero-cost fixture recipes. The [scripts](../../../../scenes/look/)
use the standard library. No service jobs. See the [render and replay
script](verify.sh), [metric tests](metrics.txt) and [command tests](build.txt).

| Capture | PNGs identical | State hashes identical with no drawing | Cold mean ms per frame, runs A and B | Measured PNG / MP4 |
| --- | ---: | ---: | --- | --- |
| [Gondola](stylised/film.txt) | 241 | 241 | 42.1 / 41.3 | [70.10 / 69.34](stylised/source.txt) |
| [Refuge](semi-realistic/film.txt) | 241 | 241 | 44.4 / 50.5 | [79.95 / 79.80](semi-realistic/source.txt) |
| [Compass](realistic/film.txt) | 241 | 241 | 47.5 / 47.4 | [88.57 / 88.01](realistic/source.txt) |

All six film captures on the RTX 3060 missed the existing 40 ms
budget including startup. Both encoded files for each scene also
matched byte for byte. A different decoder can alter sampled colours.
Revisit the film before replacing a stale assessment.

*Could the command sample only the good frames or reuse an old mark?*
[check.py](check.py) inserted a single wrong frame among 12–24 pictures
and tested the sequence and its encoded MP4, with two reference pictures.
[20/20](proof.txt) found it in both. All 40 stale assessments were refused.
Across 20 other images each of 80 deliberate changes lowered the expected
component. [compare.py](compare.py) repeated the three final assessments
and compared both output files byte for byte before running the cuts.

[Decision 0094](../../../decisions/0094-reference-judge.md) is provisional,
chosen unattended. Omit `eng look` to return to the original film workflow.
No change to the simulation or to any director score.

## After independent review

The critic hid the default black video behind a second track.
It earned 97.61 for resemblance and a period as the written
review raised the combined result to 98.33. An image with invisible
RGB earned 100. In [twenty more films](../round-1/inverted.txt),
inverting one picture vertically left every measured row unchanged.

Run `python3 -B docs/milestones/night-5/round-1/visual.py` from
the repository root. This [reproduction](../round-1/visual.txt)
refused 20/20 alternate tracks, 40/40 transparent images and
20/20 punctuation reviews. The orientation warning located the
single flipped frame in 20/20 moving shots without marking any
of the 20 upright controls. This is a separate warning. There is
no claim to recognise an arbitrary bad composition.

Reusing a long film's directory for a shorter take used to leave
six extra pictures and stale audio. A fresh take now refuses
occupied output names. The previous pictures and sound survived
intact. [The regression tests](../round-1/visual-tests.txt) check
all five output types over twenty different tick numbers. The
[original comparisons](../round-1/matrix.txt) still match all
three published assessments and their measurement tables exactly.
