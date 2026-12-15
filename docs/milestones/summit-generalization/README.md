# Summit on 80 fresh starts

**The frozen 158/161 controller improved 60 passes to 79 on a new set of recordings.** It recovered 19 inputs and lost no previous passes. The [full comparison](comparison.txt) lists all 20 cases that either controller failed. The unchanged grip test still fails on one recording.

| Family | Original | Candidate | Gained | Lost |
| --- | ---: | ---: | ---: | ---: |
| Interrupted run | 32/48 | 47/48 | 15 | 0 |
| Held turn | 13/16 | 16/16 | 3 | 0 |
| Analogue input | 15/16 | 16/16 | 1 | 0 |
| Total | 60/80 | 79/80 | 19 | 0 |

All four original falls recovered. Every candidate run passed balance, stopping and the separate movement checks. The remaining failure, **164294**, released forward at tick 194 and resumed at 264. A left stance starting at 236 slipped 67.216 mm against a 50 mm limit. The original controller slipped 75.073 mm and fell at 556. Recording 164313 only just passed at 49.766 mm.

The median worst stance dropped from 42.978 to 35.077 mm. Slip increased on 15 inputs, including seven turns and seven analogue runs. All 15 still passed. The largest increase was on 166306, from 39.402 to 47.109 mm. The [original](original.tsv) and [candidate](candidate.tsv) transcripts report every measurement, peak stance, judge verdict and digest. The observer agreed with the independent engine replay across 94,870 states, including tick zero for both arms.

**Recommendation.** Keep the controller as a promising experiment. It met the [predeclared improvement criterion](PROTOCOL.md) but missed the clean gate. The earlier three failures and the [longer standing drift](../summit-balance/README.md) remain. Future tuning requires a different blind sample.

## Scope of the test

The 80 input streams were frozen before either controller ran. None repeated any stream or interrupted press, release and resume sequence from the historical tests. A separate local audit of 19,785 retained logs from previous controller trials also found zero matches. The 48 pauses span 18 phases of the 19-tick step and gaps of 8 to 70 ticks. Ten turns went left and six right. Steering could start on the same tick as forward, as it did on 165303. Analogue magnitudes ranged from 281 to 746.

The improvement applies to these new level-ground controls. The original 161-start test included cases chosen for difficulty. Its pass rate and this sample's pass rate describe different input mixes. Neither measures game-wide reliability.

## How to reproduce

Use the repository root on Linux. The experiment was sealed at `00fa73fbebcbc0ec26b485f1dc6ee98cc542f608`. The [seal](seal.sha256) covers the test, exact streams, protocol, stock scene, candidate patch and imported grading code. It was recorded before running either arm, with SHA-256 `ab678f658eacc59dd6be34d37e85a8430229c3501e438b73da446ebd8a5708c0`. The test rechecks it before and after each arm. The [input list](inputs.tsv) includes every command separated by a vertical bar.

Use the same [build prerequisites](../../../BUILD.md) and GNU patch as the [balance experiment](../summit-balance/README.md). With release builds available, point `suite` at this directory and run the following from the repository root.

```sh
suite=docs/milestones/summit-generalization
out=$(mktemp -d)
python3 -B "$suite/fresh.py" original "$out"
python3 -B "$suite/fresh.py" candidate "$out"
python3 -B "$suite/fresh.py" compare "$out" > "$out/comparison.txt"
diff -u "$suite/comparison.txt" "$out/comparison.txt"
```

The two arm commands refuse to overwrite transcripts. The comparison checks every byte against the recorded transcripts, prints the paired counts and includes every case that either arm fails. A candidate gameplay miss returns 1. A protocol, transcript or engine error raises an exception. Compare the output too. The full tests use the stock observer and a separate CLI process on every trial. The terminal state hash and digest of all per-tick hashes must agree. Set `ENG`, `PROBE` and `ENG_TSC` to reuse an existing release engine, Summit observer and compiler. For a fresh build use the same commands as the balance experiment.

The reference run used Python 3.14.7 on Linux x86-64 and these local binaries, identified by SHA-256.

| Program | Digest |
| --- | --- |
| eng | `ea32baf92c577dcdca2d79a13f0527db5e5c1391492001efc1e6615d4e539223` |
| Summit observer | `a9acbcb3321500fb245e0531e9d9f62797ce87dd3cc70ba09a705410b20ddbd1` |
| TypeScript compiler | `4f2de678286401759b3fb4475bafe35b8f32b4b3a07d92642bbf37eadc9b34a4` |
