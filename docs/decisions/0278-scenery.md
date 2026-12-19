# 0278 · Mount a skyline and architecture without changing the replay

Provisional, chosen unattended on 19 December 2026.

The [skyline builder](0266-skyline.md) places its first sector on a new
static body. The [architecture builder](0237-architecture.md) normally
adds one body per material batch. Even with [collision off](0145-scenery-collision.md)
each body contributes a pose to the state hash. A developer dressing an
already recorded level needed a way to retain the original bodies.

The opt-in [Python helper](../../authoring/scenery/README.md) takes a
complete host world, a fragment and the ID of an existing stationary
body. It keeps stable IDs, checks for conflicts with the host and emits
only ordinary [mounts](0153-mounted-models.md). The host keeps its sky
unless the author requests the panorama supplied with the fragment.
Neither builder nor the native reader changes.

## Placement

Resolve each fragment root before placing its children, regardless of
record order. A root starts at its world position. A child starts at the
root plus its local offset. Subtract the chosen parent's position once
from each result. In the example the arcade is at (0.375, 0, −2.5) m,
the floor at (1.5, −0.25, 0.75) m and the resulting mount offset is
(−1.125, 0.25, −3.25) m. Check the reconstructed position at engine
precision. Reject an error over 1 mm on any axis and suggest a closer
parent.

A mount cannot parent another mount. Retaining a driven part or turning a
root by adding rule values would change the contract. Reject those cases,
fitted shapes that recenter their model, missing or active collision flags,
unmodelled geometry and any field outside the supported set. Choose a
parent that the rules leave alone. A later pose edit carries all the art
with it. Recheck irradiance and camera clearance after composing.

## Checks

Use the [build guide](../../BUILD.md) and a fresh destination. The second
command and profile require offscreen graphics.

```sh
python3 -B -m unittest -q authoring.scenery.test_scenery authoring.skyline.test_skyline authoring.test_architecture
python3 -B -m authoring.scenery.check target/scenery
for variant in before mounted bodies; do
    "${AUTEUR_ENGINE:-target/release/eng}" profile target/scenery/stage/"$variant".world \
        --inputs target/scenery/stage/roll.log --ticks 120 --frames 60 --size 960x540 --render pbr
done
```

All 23 tests passed on Linux. A collision ray through the new right pier
missed in both versions. A ray aimed down inside it still hit the floor
one metre below. The [offscreen check](../../authoring/scenery/check.py)
generates a two-material arcade and nine port sectors, 40,289 triangles
in total. It drives a ball across the floor, then reverses it. Allow 30
seconds per replay and 120 seconds per survey. All 121 states matched the
bare floor and ball through `18f46fe331b600e1`. Inserting the generated
fragments directly added three bodies and changed the opening hash.

Use those extra bodies as an independent control for placement and
appearance. Require identical PNGs and equal nearest IDs and depths at
every sample after mounting. Both frames passed. Against the bare host,
require a change of at least eight encoded luma levels in 1% of the
20,736 samples per frame, at least 100 hits each on the ball, arcade and
skyline, and zero missing ball samples.

| Tick | Changed | Ball retained | Arcade | Skyline |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 15,292 | 282 of 282 | 1,970 | 9,631 |
| 120 | 15,566 | 301 of 301 | 2,002 | 9,881 |

On a GeForce RTX 3060, Vulkan driver 610.57.04, the 60 synchronous
readbacks at 960 × 540 took 4.52 ms at p95 for the original, 6.09 ms for
the mounts and 4.18 ms for the direct insertion. All were below the
16.67 ms target in this short run. The profile reported two bodies,
two bodies and five bodies respectively. The comparison tests state
and placement. Measure draw cost again in the actual game.

## Recorded game trial

A separate local salt works trial placed 34 mounts and a replacement
panorama on a copy of the original level. Two earlier attempts during
high disk activity stopped in the script guards, first in the prelude
and then in a rule at tick 33. Serial runs under lighter load passed
with unchanged guards. The win and loss matched the original 3,661 and
2,161 state rows and all 572 sound events. Of six paired player views,
one exposed a sightline change. At tick 118 a new structure covered
five samples of a distant costume. At tick 1,966 the added models were
out of view but 738 samples changed by eight luma levels or more.
Inspect the pictures even when the replay matches.
