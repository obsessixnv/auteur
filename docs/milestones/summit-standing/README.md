# Summit contact and standing

**Keep the 158-controller experiment unchanged.** Using equal predicted support on both feet and a different pressure estimate reduced shoe travel on 11 of 12 new inputs, but increased body drift on 11 of 12. Neither variant recovered a failing input in this sample. Earlier controls showed that a change helping one stance can cost grip in another.

## Four misses on the reference controller

The [contact table](contacts.tsv) combines the three misses from the [161 starts](../summit-balance/README.md) with the single shared miss from [80 new starts](../summit-generalization/README.md). Each row splits the worst stance into the first three material displacements, the middle and the final three. Each full trace matches the archived digest and a separate CLI replay.

| Input | Stance | First / middle / last, mm | What to investigate |
| --- | --- | --- | --- |
| 164294 | Left 236–255 | 0.875 / 19.425 / 46.915 | Trailing foot starts moving horizontally before contact ends. Forward resumes at 264. |
| 72063 | Left 274–293 | 0.569 / 11.434 / 40.902 | Same outgoing stance one full cycle later. Forward resumes at 300. |
| 82038 | Right 290–309 | 46.041 / 25.648 / 8.576 | Leading foot still has considerable horizontal speed at touchdown. |
| Held 94630 | Right 254–271 | 9.718 / 20.959 / 21.671 | Slip accumulates under load and at departure on a held turn. The final release is at 355. |

For 82038, the full judge rejects an inverted shoe at 502. The earlier stance is a diagnostic on the prefix through 392. It already travels 80.265 mm. This does not change the recorded failure.

## Thirty seconds after settling

The [protocol](protocol.md) and [12 input streams](independent.txt) were frozen before controller experiments. Six interrupted starts, three held turns and three analogue inputs continue to 1,920 ticks after release. From release +120 onward we record the horizontal path of the lowest material point on each shoe, missing contacts and peak 3D displacement of chest or pelvis. The extra stationary test requires both contacts and at most 50 mm path per foot. The original Sprint, stop and motion checks remain in force.

| Check | [Reference](reference.tsv) | [Pressure variant](equal.tsv) |
| --- | ---: | ---: |
| Physical and control checks | 12/12 | 12/12 |
| Stationary grip | 12/12 | 12/12 |
| Median path of the more mobile shoe | 39.622 mm | 33.373 mm |
| Median peak body displacement | 4.942 mm | 5.623 mm |
| Worst peak body displacement | 11.965 mm | 18.875 mm |

Both variants produced the same scored running slip for each input. Neither lost a contact in the standing interval. All 55,582 states matched the independent replays. The [pressure variant](equal.patch) is the recorded control with load redistribution disabled by setting the fraction to zero. It blends in a vertical reaction and shifts each estimated pressure point toward the extrapolated centre of mass during sustained double support. This only changes estimates for motor targets. No body positions or velocities are set.

The [paired results](results.txt) describe the new inputs. They do not establish that the longer-standing problem is solved or justify replacing the earlier controller. The twelve inputs are now known and should be treated as regression tests.

## Reproduce

From the repository root, use the same release engine, Summit observer, TypeScript compiler and GNU patch as the [balance experiment](../summit-balance/README.md). Each arm runs in a temporary scene copy. Both the control streams and the resulting controller source must match the sealed hashes. The following commands compare the generated evidence with the archived tables.

```sh
suite=docs/milestones/summit-standing
out=$(mktemp -d)
python3 -B "$suite/contacts.py" > "$out/contacts.tsv"
diff -u "$suite/contacts.tsv" "$out/contacts.tsv"
for arm in reference equal
do
    python3 -B "$suite/compare.py" "$arm" > "$out/$arm.tsv"
    diff -u "$suite/$arm.tsv" "$out/$arm.tsv"
done
python3 -B "$suite/analysis.py" > "$out/results.txt"
diff -u "$suite/results.txt" "$out/results.txt"
```
