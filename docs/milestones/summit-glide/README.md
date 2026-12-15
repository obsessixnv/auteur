# Summit · slower departures on short strides

**Keep the [transfer reference](../summit-transfer/README.md).** The [13-line candidate](glide.patch) improves short-stride braking but loses one previously clean extended stop. It runs only in a private Sprint fixture.

## Why this helped

A [private measurement](observe.patch) found zero upward impulse on the trailing foot during 40 of 41 [braking peaks](slips.tsv) in the final three contact intervals. The new target opposes up to two ticks of horizontal sole motion, capped at 45 mm. It scales that correction with the stride deficit four steps earlier and fades it out as the shoe lifts. Only the horizontal request to the existing joint solver changes.

All 14 excessive analogue braking stances kept the same start and end ticks. Their [median measured path](lift.tsv) dropped from 70.17 to 37.38 mm. Median peak horizontal speed of the lowest corner over the final three samples fell from 1.62 to 0.83 m/s. All 14 slowed. [CLI verification](replay.tsv) independently matched the final and whole-trace hashes for all 36 changed historical recordings.

## Results

The original grip grade checks every complete stance intersecting ticks 144–312. Whole adds every remaining stance through the last tick, with the same 50 mm limit per stance. Both require the original balance and stop checks. Both regression sets also require the original movement check. The patch was frozen before those checks.

| Set | Original, before → after | Whole, before → after |
|---|---:|---:|
| [Historical](history.tsv), 161 | 161 → 161 | 94 → 107 |
| [Regression](holdout.tsv), 48 | 46 → 46 | 25 → 27 |
| [Archive](archived.tsv), 80 | 79 → 79 | 55 → 58 |

The three sets lost no previous full pass. Analogue starts account for all gains. All 125 historical interruptions and held turns retain their trace hashes. Archived interruption 164307 changes trace but keeps its 36.76 mm peak. See the [archived](base-archived.tsv) and [regression](../summit-transfer/transfer.tsv) references.

**Remaining failures.** On pad 94638 the braking stance improves from 52.51 to 25.52 mm, but the left terminal stance worsens from 32.94 to 72.99 mm. This leaves 54 whole failures in the historical set. The earlier balance miss on 566820772 and original grip misses on 989427539 and 164294 remain. [Earlier pilots](pilots.tsv) also lost original passes on 82031, 82046 or 82049. None of those variants is included here.

## Longer stops expose a regression

[Three extended pad inputs](glide-rest.tsv) and [their paired reference](transfer-rest.tsv) keep 30 seconds of rest from release +120. All six runs pass the original physical and stationary checks with both feet continuously present during rest. The stricter full-stance grade stays at **one of three**, with a different winner.

| Input | Worst path in mm, before → after | Whole |
|---|---:|---|
| 183001 | 49.98 → 62.03 | Lost |
| 183002 | 74.44 → 74.76 | Failed both |
| 183003 | 64.25 → 49.75 | Gained |

In 183001 the right boot stays down from tick 406 through 2268. Its path before the stationary window rises from 23.02 to 35.64 mm, while the subsequent 30-second path falls slightly from 26.96 to 26.39 mm. Peak torso or pelvis drift increases on all three cases. Investigate the handoff onto the final supporting foot next.

## Reproduce

From the repository root, use the [transfer setup](../summit-transfer/README.md) for `ENG`, `PROBE` and `ENG_TSC`. Both scripts stage temporary copies. Each command returns failure for any whole-episode miss, including a reproduced one. The two-case example should show two original passes and one whole pass.

```sh
D=docs/milestones/summit-glide
python3 -B "$D/reproduce.py" verify
python3 -B "$D/reproduce.py" history pad-94629 pad-94638
python3 -B "$D/reproduce.py" history
python3 -B "$D/reproduce.py" holdout
python3 -B "$D/reproduce.py" archived
python3 -B "$D/standing.py" transfer
python3 -B "$D/standing.py" glide
```
