# Support during the final braking step

Keep the frozen transfer controller. Neither experiment here improves the historical full-episode result. Both expose a difference between the engine reporting contact, a shoe reaching the board and the body receiving a vertical impulse. A controller needs to distinguish those events before trying to hold back one leg.

This is a development diagnosis on the 161 historical recordings. None of the 48 new inputs or archived 80 streams was used. The existing controls, timing, contacts, motor limits, scene and scoring rules remain fixed.

## Measurements

The native Summit observer reports a foot contact when the kernel lists the foot-board pair from the previous physics step and their surface distance is at most 10 mm. See [the observer](../../../crates/cli/examples/summit.rs), [the threshold](../../../crates/judges/src/lib.rs) and [Kernel::touching](../../../crates/kernel/src/sim.rs). The exact height of the boot's lowest corner, including rotation, is available separately. A contact flag alone cannot tell the controller that this boot is carrying the runner's weight.

The [load table](loads.tsv) covers all 471 stances starting on or after final release and ending before the final tick. The original controller passes all 161 historical Sprint checks and 94 when grip is extended to every stance. Its braking contacts account for 66 of 94 excessive paths. In 41, the highest-slip interval is one of the last three. In this subset the median last-three path is 36.4 mm and the outgoing boot's lowest corner is already 7.9 mm above the board at the end of the contact.

* The incoming foot already had a contact flag at the peak in 33 of the 41. Its lowest corner had actually reached the board by that tick in 25.
* In just nine cases the incoming boot had reached the board and slowed its descent. For this descriptive count, the first observed frame with sole height at or below zero and downward speed no greater than 0.15 m/s marks that transition. The measure uses centre displacement between adjacent frames and has no effect on a score or motor request.
* In interruption 81241 both flags are set at 254. The corners are still 2.94 and 2.36 mm above the board. The body's change in vertical velocity matches free fall to the displayed precision.

Estimated total upward impulse, normalized by one tick of body weight, is `1 + 60 × (vy[t] − vy[t−1]) / 9.81`. The observer obtains the centre velocity from all 70 kg of simulated body segments. This estimate covers the entire body. It cannot identify either foot's individual reaction. The [summary](diagnosis.txt) groups cases by verdict and timing of peak motion. In the table, heights are in mm and vertical speeds are in m/s. The four samples are the peak interval's endpoint, the two pictures before the end and the end itself. Contact, ground crossing, slow descent and liftoff times are measured relative to contact end, searching from end minus five to end plus ten. An offset of eleven means no matching event.

[Interval accounting](components.txt) retains every original interval and all 50 mm violations. The 66 failed braking stances total 4,420.6 mm of material travel. For 45.4% of that path the lowest corner was on or below the plane at both sample times. For 28.0% the sign changed and for 26.6% the corner was above the plane at both samples. Two endpoints cannot resolve individual physics substeps.

The final three intervals of each failed braking contact contribute 2,235.2 mm, just over half of that total. **For 29 of the 41 [departure peaks](peaks.tsv), the boot was above the board at both ends of the interval. The remaining 12 crossed the plane.** On 15, the measured impulse over the whole body was below 1% of body weight over a tick. The equivalent counts at 0.1%, 5% and 10% are 15, 16 and 16. The threshold sweep only describes the observations. It never removes contacts or changes pass counts.

The likely timing problem is starting horizontal draw while the foot is just clearing the ground and the other leg has yet to finish accepting load. Once that landing impulse is observed the worst interval can already have passed. A second issue remains while the shoe is still physically on the floor, especially if a stance has already used up much of its path at touchdown or in midstance.

## Controller experiments

Each patch is applied independently to the transfer controller. Both use the lower face centre's horizontal velocity along the line between the feet. The adjustment opposes inward motion at the start of the final braking swing. It changes only the horizontal boot target passed to the existing joint solver. No pose is set directly.

1. [Descent-based delay](span.patch) uses the approaching boot's downward speed divided by gravity as a delay estimate, capped at two ticks, while both flags are set. In the [24 targeted runs](span.tsv) it reduced cases with moving braking slips from 16 to 14. It also lost three original passes on the next start, 81241, 82046 and 82049. Original passes dropped from 24 to 21, full-episode passes from five to two, and total slipping stances rose from 33 to 37. The [paired results](span-report.txt) retain the losses. This pilot was rejected.
2. [Impulse-based damping](impulse.patch) responds to a positive change in vertical momentum during the transfer. Demand scales with the upward acceleration, saturating at one gravity. It counters up to two ticks of inward sole motion, capped at 45 mm. The [complete trial](impulse.tsv) loses original passes on 82046 and 82049, leaving 159/161. Whole passes fall from 94 to 92. [Three gains and five losses](impulse-report.txt) include a new late peak of 90.364 mm on 82032, up from 36.654. The intervention changes every state digest. Total slipping stances rise from 94 to 107, with nine new recordings failing on a terminal contact and one recovery. Reject this change too.

## Timing and independent replay

The [independent CLI](replay.tsv) matched all 41 selected observer runs, covering 24,971 states with tick zero. This includes every changed original or full verdict and five controls. All 185 saved experimental observations also reproduced the original and extended scores under the companion checker. The [first divergence](onset.tsv) matches the first change in the observer fields after excluding the batch slot ID. Its flags column shows the observer's two contact flags, first left then right. Heights are millimetres. Reaction is the normalized net impulse over the preceding tick.

In 82046 and 82049 the impulse experiment first diverges at 256. The left contact has already ended at tick 255 with 42.455 and 31.141 mm logged, respectively. Neither path changes. The next restart's right foot instead reaches 51.830 and 56.943 mm at 291–312. This explains how a seemingly local fix can harm a later restart. In 72063 the first changed state is 295, after the departing left stance ended at 293. The raw rule contact check still allows the change even though the observer's additional gap test excludes the left boot at 294, with its lowest corner 14.565 mm above the board.

A useful next experiment would forecast touchdown from each lower corner's height and velocity while both boots are still moving. Test whether the swing can shed forward speed before contact without delaying the next input. Keep the existing grade and record per-foot solver impulses in an observer if available. Net body momentum cannot recover the force split across the two feet.

## Reproduction

From the repository root, use the historical Summit observer, CLI and TypeScript compiler in the [transfer report](../summit-transfer/README.md). Set EVIDENCE to this folder's absolute path and TMPDIR to an absolute scratch directory. The native observer matches each trial's whole-state digest and physical results against the archived row. Use --transfer to specify an alternate path to the companion transfer directory.

```bash
python3 -B "$EVIDENCE/check_transfer.py" span --verify-only
python3 -B "$EVIDENCE/check_transfer.py" impulse --verify-only
python3 -B "$EVIDENCE/check_transfer.py" span
python3 -B "$EVIDENCE/check_transfer.py" impulse
```

The two replay commands return one after all matched cases because some failed. Exceptions indicate a tooling problem or a mismatch.
