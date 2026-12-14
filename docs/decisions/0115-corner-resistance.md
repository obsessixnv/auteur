# 0115 · Apply corner resistance only when a pivot can carry the load over

**Provisional, chosen unattended.** The [Night 5 handover](../milestones/night-5-report.md#merge-handover--14-december-2026)
found that the wind replay first changed at tick 320. A single loaded
point can belong to a wider contact patch. The previous timer counted
load transfers between points as sustained rotation over a corner.

Keep the existing contact and duration tests. Start corner damping only
on a one-point manifold with enough rolling energy to lift the centre of
mass over that point. Compare rotational energy about the roll axis plus
the corresponding translation under no slip to the gravitational work.
Yaw and independent sliding cannot qualify a pivot. Once engaged, keep
damping through energy loss while the pivot conditions still hold. Leave
the separate resting-patch calculation in place.

Disabling resistance restored the old wind trace but would remove the
fix for unsettled landings. Regenerating the old hashes would hide the
regression. Both original tests remain unchanged.

The candidate matched all 601 reference states twice, all 30 original
drops and both 680-drop sets, including the held-out starts. The CLI M3
suite and kernel landing suite each passed all four cases. Reproduce the
committed regression tests with

```sh
cargo test --locked -p cli --test m3 -p kernel --test landings -- --test-threads=1
```
