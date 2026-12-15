# Summit · final support handoff

**Keep the transfer reference.** Preventing the feet from drawing together recovers one historical case and reduces the long right-foot path in 183001. It still misses the 50 mm limit, and 183003 passes by just 0.11 mm.

## What moved

The [measurements](diagnosis.tsv) use the existing contact observer on the [transfer and glide variants](../summit-glide/README.md). All twelve baseline traces matched earlier runs. The handoff starts when the second boot in the final stance first receives upward impulse. The table shows the first boot's position relative to the arriving one, then its horizontal material path over the next ten intervals. Positive separation means ahead. Distances are millimetres.

| Input | First boot | Glide separation | Transfer path | Glide path | Width correction |
|---|---|---:|---:|---:|---:|
| 183001 | Right | −87.44 | 12.85 | 25.78 | 13.31 |
| 94638 | Left | −116.46 | 12.77 | 57.98 | 33.43 |
| 183003 | Right | +15.18 | 3.82 | 5.92 | 6.93 |
| 183002 | Left | +43.02 | 12.74 | 11.30 | 9.74 |

In 183001 and 94638, the trailing boot briefly loses all upward impulse while the feet move inward. In 183003 the first boot is slightly ahead. Both boots carry comparable load over the next six ticks, 38.3 and 45.9 N·s. The corresponding split in 183001 is 17.0 and 59.2 N·s. A geometric estimate of how much pelvis yaw could narrow the span is 7.72 mm in 183001, 19.36 mm in 94638 and 1.92 mm in 183003. This estimate identifies a plausible contributor to the slip.

The later chest drift has a separate component. At peak drift in 183001, the feet's midpoint moves backward 11.81 mm from the start of scored rest on both variants. The centre of mass moves forward relative to that midpoint by 5.91 mm on transfer and 3.70 mm on glide. The chest's extra forward motion relative to the centre falls from 0.81 to 0.26 mm. Together these explain the change in backward chest travel from 5.10 to 7.86 mm. At the peak in 183003 the equivalent glide components are all backward, 8.25, 3.64 and 2.27 mm.

## Bounded intervention

The [protocol](protocol.md) fixed two independent overlays on glide, the [15 starts](matrix.txt) and the selection rule before testing. Both scale with fore-aft separation, preserve the requested midpoint and leave the vertical request and judges alone.

* [Undoing both components of yaw](unwind.patch) kept [15 original and 10 whole passes](unwind.tsv). The 94638 peak was 52.86 mm.
* [Restoring only lost width](width.patch) kept [15 original passes and raised whole from 10 to 11](width.tsv). The 94638 peak was 48.86 mm. Its short rest drift worsened from 7.09 to 8.92 mm. All eight changed traces matched [CLI replay](replayed.tsv).

Only the width correction reached the [three longer checks](extended.tsv). All original and 30-second stationary checks still pass. Whole stays at one of three. Peak 3D chest or pelvis drift improves against glide on all three, but remains above transfer.

| Input | Whole peak, glide → width | Drift, glide → width |
|---|---:|---:|
| 183001 | 62.03 → 51.38 | 7.92 → 6.53 |
| 183002 | 74.76 → 72.93 | 3.75 → 3.53 |
| 183003 | 49.75 → 49.89 | 14.21 → 13.90 |

The remaining 183001 loss matters. Its right path through the start of scored rest drops from 35.64 to 23.31 mm. The subsequent path increases from 26.39 to 28.07 mm. Investigate sustained two-foot drift separately. No additional tuning was performed on the extended controls.

## Reproduce

From the repository root with the [transfer tools](../summit-transfer/README.md) and sibling `summit-glide` folder, run the commands individually. Full suites return a failing status when a whole-episode miss reproduces.

```sh
D=docs/milestones/summit-width
python3 -B "$D/replay.py" verify
python3 -B "$D/replay.py" width pad-94638
python3 -B "$D/replay.py" unwind
python3 -B "$D/replay.py" width
python3 -B "$D/replay.py" extended
```
