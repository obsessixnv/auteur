# Summit transfer and braking experiment

This is a scratch controller on the original Summit Sprint scene. All player inputs, drive response, desired path, joint limits, collision geometry, contact flags, test durations and grades stay in place. The only modified source after applying the archived balance candidate is the inverse-kinematics rule in [controller.patch](controller.patch).

## New 48-start holdout

**Keep the controller experimental.** It passes 161/161 historical starts, 79/80 archived starts and 46/48 new starts under the original checks. On the new recordings just 25/48 pass when every stance must stay within 50 mm. The controller adds passes on both measures but loses some stock passes. It misses both the clean gate and the preregistered criterion for improvement without regressions.

| Check on the same 48 new recordings | Stock passes | Transfer passes | Gained | Lost | Both failed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Grip in original window | 40 | 47 | 8 | 1 | 0 |
| Balance and stop | 46 | 47 | 2 | 1 | 0 |
| Original Sprint | 40 | 46 | 8 | 2 | 0 |
| Independent movement | 46 | 47 | 2 | 1 | 0 |
| All original checks | 40 | 46 | 8 | 2 | 0 |
| Grip on later contacts | 10 | 26 | 17 | 1 | 21 |
| All checks over the full episode | 10 | 25 | 16 | 1 | 22 |

**Three prior passes were lost across the two endpoints.** Each recording below warrants investigation on separate development inputs.

* Interruption 566820772 passes the stock Sprint test. The candidate improves scored grip from 42.531 to 35.007 mm but fails balance and upright torso. Minimum height reaches 0.928 m and lateral position finishes at −1.202 m. Its right stance from 525 through 629 travels 140.809 mm, the largest candidate path on this sample. Both arms fail the full test.
* Interruption 989427539 passes the stock Sprint test. The candidate's left stance at 311–329 travels 54.607 mm, compared with a 41.998 mm stock peak in the original window. The stock controller has a later 59.777 mm slide. Both arms fail the full test.
* Held turn 59103881 loses the stock full-episode pass. Both pass the original checks. The worst path rises from 44.615 to 52.613 mm, with the candidate’s right stance from 407 through 426 responsible for the loss.

**The later contacts account for most failures.** Of 46 original candidate passes, 21 have subsequent violations. The median full-episode peak fell from 81.866 to 45.169 mm. The stock run recorded 66 violations among 1,223 stances. The candidate recorded 32 among 1,221 stances, 31 of them starting after tick 312. Ten of the 22 recordings with a late candidate violation reach their worst late path on a contact still active at the last tick. The full check passes 16/30 interrupted runs, 2/9 held turns and 7/9 analogue starts. The sample is small, particularly for turning and analogue control.

The next development check should separate fast contact loading from slow movement during the final stand. Retain the old grade and report whole-course travel alongside it. Use different inputs for tuning and another unseen sample before reconsidering promotion.

I fixed the [sampling and scoring protocol](PROTOCOL.md), [manifest](inputs.tsv), controller and scorer [seal](seal.sha256) before either arm ran. The seal file has SHA-256 `c9780d22ab7fed38812e75ef6de1d991bce22be01769e9a16b971efd376e3316`. The draw from seed `0xC70A8B92` includes 30 interruptions spanning 17 release phases of the 19-tick stride, with gaps of 7 to 67 ticks, five left and four right held turns, and nine analogue starts with magnitudes 276 to 762. A separate [local log audit](freshness.txt) found no identical recording or interrupted press-release-resume prefix among 28,103 retained files, representing 190 unique streams. The script also excludes streams from the published historical, standing and 80-input tests. This holdout is spent. Any future tuning needs a new blind sample.

For each of the 96 runs, the original observer and the CLI agreed on the terminal hash and the digest over all states. A second observer execution for the whole-episode measurement matched both. The 48 recordings cover 28,646 states per arm including tick zero. See [stock](stock.tsv), [transfer](transfer.tsv) and the [paired comparison](holdout-results.txt). Use the per-case rows to distinguish grip, balance, travel and movement failures.

The late check uses only stances beginning after 312. The original scorer already counts all of any contact spanning that tick. Whole-episode grip includes every recorded stance on either shoe, including early movement, braking, late runs and the terminal stand. It uses the worst single stance, with the same 50 mm limit as the original test. This is a more demanding additional check. Long uninterrupted contacts have more time to accumulate path than short ones. An inverted shoe invalidates the run's grip measurement, so invalid results count as failures in both checks and are omitted from finite distance comparisons. A long path alone does not distinguish a sliding foot from small repeated motions over a long stand.

## Historical and archived results

The [unchanged historical test](historical.txt) passes **161/161**, with 100 interruptions, 25 held turns and 36 analogue starts. [Case pairs](pairs.tsv) and the [secondary measurements](history-summary.txt) compare all four controllers. The retained original scored 109, the previous balance experiment 158, and projected width 159. Every prior pass survived. The closest new margin is 0.511 mm on held turn 94630.

Compared with projected width, the new transfer and braking changes altered 55 of 161 state digests. All 159 common passes retain the same graded grip peak to the recorded 0.001 mm. Median 3D stop drift in that subset falls from 3.85 to 3.72 mm. Drift rises in 22 runs and falls in 31. The largest increase is 5.81 to 8.46 mm on 81237. The maximum drops from 85.63 to 62.82 mm/s for 3D stop speed. Peak speed still rises in 26 runs.

The [archived 80 regressions](regression-summary.txt) remain **79/80** for all three candidates after the retained original’s 60/80. I ran both the earlier [projected-width candidate](width.tsv) and the [new candidate](archived.tsv) against the original sealed inputs. Each new run paired the independent CLI with the native observer over 47,435 states including initial states. Every movement and balance check passed, but the grade process returned one on each arm for a genuine grip failure. In 164294 left-foot skid fell from 67.215656 to 57.777072 mm, still 7.777072 mm above the limit. The other 79 grip peaks match the width candidate to 0.000001 mm. The median for both is 34.819785 mm. Between these candidates 32 trace digests changed. Keep the controller experimental.

## How it works

The controller has three linked changes.

1. When a descending boot projects beyond its intended track by more than half the shoe width, request a modest inward adjustment. The prediction uses two ticks of current boot motion and the correction is capped at half the normal lateral offset. This is the previous 159-start candidate.
2. While braking on one shoe, the trailing leg can start moving forward before the other shoe bears weight. In the last closing swing, resist horizontal motion at the lower face centre when its forward speed exceeds 0.3 m/s. Ramp up to 0.4 m/s, oppose up to two ticks of travel and cap each component at 15 mm. The shoe is still free to move under the existing capped joint motors.
3. At speed, use the same lateral balance error already used for ankle pressure to shift the next foothold. Fade the correction in from half to full length of that leg’s previous step so the first short restart strides keep their footing.

Neither foot is locked. The solver gets no future inputs, case names, seed numbers, modified contact detector or time-specific conditions.

## Diagnostic controls

These were development trials. The 80 archived streams were kept out of tuning, but the earlier comparison is public, so treat rechecks as regressions.

* In 72063, the last three measured intervals before release contributed 40.902 mm of the original 52.905. The braking adjustment begins on picture 292. The active stance remains 274–293, with the same 0.569 mm during the first three intervals and 35.050 mm on departure. The new total is 47.053 mm.
* [Native velocity traces](velocity.tsv) recorded before the change show 0.380 m/s forward shear at the sole centre on 72063 while the other foot has yet to land. In 81241 it reaches 0.264 m/s and in 82046 it reaches 0.230 m/s. In 82049 and 72056 it is still negative. A one-tick correction starting at 0.15 m/s only reduced 72063 to 50.539 mm. A stronger early response fixed that stance but recovered 81241 inconsistently. Slower departures now receive no correction.
* In 82038, the projected width correction alone reduced right landing slip at 291, but the character still fell. At 370 the mass centre was already 129 mm right of centre while the right shoe was only 103 mm out. Redirecting the requested foothold places the shoe at 172 mm with the mass centre at 84 mm. By 430 the mass centre returns to 22 mm left of track, with an upright score of 0.994. The projected-width controller alone had reached 816 mm off track by then. Extending only the outward leg still fell. Applying the correction at all stride lengths pushed 82049 to 50.014 mm.
* All seven targeted, unchanged historical cases were checked once through the native observer and again through the engine CLI. Final hashes and whole-state trace digests matched in each pair. The separate historical suite grades the native observer only.

## Scope of the grade

The grip judge scores every uninterrupted contact that overlaps ticks 144 through 312, including the whole contact if it continues beyond tick 312. It also checks for inversion throughout the run. A pass cannot establish low slip on later landings.

The [extra measurements](tails.txt) preserve those limitations. In 72063 a later right stance at 329–350 reaches 60.190 mm, up from a maximum of 40.530 mm after the window. In 82038 the restored balance includes a 107.037 mm right-foot skid during 366–385, with 83.876 mm during its first three intervals alone. Held turn 94630 still has 82.839 mm of travel at 406–426. None of those measurements was used to alter the grade. A full-course audit should retain the original score and report these separate failures before any promotion.

## Reproduction

Use the repository root with this folder in `docs/milestones/summit-transfer`. Set `EVIDENCE` to that directory’s absolute path. Run [repeat.py](repeat.py) from a source root with the archived docs and scenes. Point ENG at the native engine, PROBE at the Summit observer and ENG_TSC at the native TypeScript compiler. Use an absolute scratch TMPDIR. No build is required. The script applies both patches to a temporary copy. It verifies hashes on the old and new rules, the existing seal on the inputs and judges, and the original geometry.

```bash
python3 -B "$EVIDENCE/repeat.py" verify
python3 -B "$EVIDENCE/repeat.py" historical > "$TMPDIR/transfer-starts.txt"
python3 -B "$EVIDENCE/repeat.py" archived > "$TMPDIR/transfer-regression.tsv"
```

[Holdout replay](holdout.py) requires a new output directory. Set ENG to the archived 80 binary listed below. Run both arms even if one exits one. [Comparison](compare.py) checks a rerun byte for byte against both stored transcripts.

```bash
OUT=$(mktemp -d)
python3 -B "$EVIDENCE/holdout.py" verify
python3 -B "$EVIDENCE/holdout.py" stock "$OUT"
python3 -B "$EVIDENCE/holdout.py" transfer "$OUT"
python3 -B "$EVIDENCE/compare.py" "$OUT"
```

A grade failure returns status one after the complete transcript. An exception or an incomplete transcript indicates a tooling error. To inspect the stored data without rerunning physics, run `python3 -B "$EVIDENCE/compare.py"`. It also exits one if the candidate misses any full-episode checks. No checkout files change.

### Local binaries

The checks ran under Python 3.14 on Linux. All hashes below use SHA-256.

| Input | SHA-256 |
| --- | --- |
| Summit observer | `a9acbcb3321500fb245e0531e9d9f62797ce87dd3cc70ba09a705410b20ddbd1` |
| Historical pilot CLI | `c698ad42d635baa4e54ed3a7954e5ee78b6430761e84e6fab55186ce3362722a` |
| Archived 80 and new 48 CLI | `ea32baf92c577dcdca2d79a13f0527db5e5c1391492001efc1e6615d4e539223` |
| TypeScript compiler | `4f2de678286401759b3fb4475bafe35b8f32b4b3a07d92642bbf37eadc9b34a4` |
| Candidate run.ts | `f4f5a495484ca0c91d6c7df0fb3b28379b2fd29a3aba0355085a96f257eca6fb` |
