# Summit sprint and standing balance

**Experiment only.** The original 161-start test still fails. The [candidate](controller.diff) changes just the Summit Sprint controller and its state variables. It keeps the original runner, inputs, motor limits, contacts, timestep and judges.

| Test | Original | Candidate |
| --- | ---: | ---: |
| [161 starts](../night-5/round-4/sprint/README.md) | 109 | 158 |
| 20 additional interruptions | 11 | 20 |
| 94633, worst scored stance | 50.452 mm | 25.934 mm |
| 94633, through tick 690 | Fell at 620 | Upright, 8.98 mm rest drift |

Compared with the `origin` rows in [measurements.tsv](../night-5/round-4/sprint/measurements.tsv), 49 starts recover and no previously passing input fails. The remaining misses are 82038, 72063 and the held turn 94630. The 20 additional inputs are disjoint from the 161. They were used for validation across multiple experiments. Fresh blind validation requires new recordings.

The patch builds on [sprint-3](../night-5/merge/first/sprint-3.diff). It eases ankle and knee compensation as a moving shoe unloads, brakes the body during the final transfer, then filters horizontal centre-of-mass velocity. A bounded integral of the residual velocity adjusts leg motor targets during double support. Starting a new step clears the correction. When forward input resumes, the controller scales recovery by how much the committed step has shortened. That restores grip on two brief interruptions, 81247 and 72068.

When the predicted sideways balance error exceeds half the nominal distance from the centreline to a shoe, the controller also shifts its estimate of contact pressure toward that side. The correction changes 19 of 161 state traces. It cuts slip on 82049 from 63.798 to 48.840 mm.

**Longer observation still matters.** The skid judge measures the lowest shoe material over each stance intersecting ticks 144 through 312, with a 50 mm limit. In 94633 the stance starting at 406 improves from 51.177 to 44.599 mm with the sideways correction. Over 30 seconds from the start of scored rest, horizontal body drift stays within 20.243 mm but the left shoe centre moves 92.41 mm, up from 73.84 mm without that correction. Resting posture and grip need separate checks.

## Reproduce

From the repository root on Linux with the [build prerequisites](../../../BUILD.md) and GNU patch, use the unmodified Sprint fixture introduced in `c7860a5`. The reference checkout was `dc8ac33`.

```sh
npm ci
cargo build --release --locked -p cli --bin eng --example summit
check=docs/milestones/summit-balance/check.py
python3 -B "$check" smoke
python3 -B "$check" rest
python3 -B "$check" heldout
python3 -B "$check" original
python3 -B "$check" starts
```

The [verifier](check.py) uses one worker and patches only a temporary scene copy. To reuse existing builds, set `ENG`, `PROBE` (the Summit observer) and optionally `ENG_TSC`. The smoke, rest and candidate held-out suites should pass. The original held-out suite and candidate starts suite must exit 1 for the known gameplay failures. A reproduction mismatch raises an error.

[replays.tsv](replays.tsv) gives the four forward-button ticks, duration, final hash, full trace digest and measurements for each extra replay. The verifier checks the observer against a separate CLI process, including tick zero. The 161-start run uses the [original observer test](../night-5/round-4/sprint/starts.py) and checks its entire [transcript](starts.txt). Use `all` for the candidate suites together, including continuation checks between recordings.
