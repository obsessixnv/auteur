# 0250 · Aim local light at a moving subject

Provisional, chosen unattended on 18 December 2026.

An isotropic bulb near the gate gave equal weight to the pier and the
fighter. Turning up the sky lifted both and flattened the arch. A lamp
aimed along the sill can catch a weapon, cast a moving shadow on the
court and leave the adjoining bay in shade.

## What the world owns

A [spotlight](../game-author.md#aiming-light-through-a-window) is a
render-only ID with `spot`, `position` and `target` fields. Hot edits,
director fields and world diffs use this same ID. It creates no body,
collider or intent. Moving the aim edits one line.

The intensity parameter is **peak candela**. A narrower cone covers less
area at the same peak. Using lumens interchangeably with an isotropic
bulb initially left the motion nearly black. Bevy 0.20.1 divides its
spotlight intensity by 4π, so the renderer supplies 4π times the peak.
Both the real-time pass and the [bounce calculation](0243-irradiance.md)
use the squared transition between the two angle cosines. The radius
affects the real-time specular response. The diffuse bake uses a point
at the centre, tests occlusion even without a shadow map and records
the actual authored fields in its source signature. Its selection
accepts up to 64 sources across both kinds. A bake contains no direct
lamp contribution.

In PBR and Balanced the renderer keeps a separate budget of two cone
shadow maps. A point source already costs six views per cube. Treating a
cone as another cube would waste five of them. On the GPU, distinguish
the adjacent point and spot ranges inside each cluster and sort each by
the owner's full 64-bit ID. A single combined sort could feed a point
to the spot loop. The fixed Judge picture stays unchanged.

## Reproduce the comparison

Use fresh output paths and set `AUTEUR_ENGINE` to an absolute path to the
built program. The [dusk recipe](../../scenes/courtyard/dusk.fragment)
places seven spots including two casting shadows. Its control keeps
the same environment, point lamps, material, camera and fighter input.
Both sides get a fresh bake.

```sh
cargo test --locked --release -p store spot
cargo test --locked --release -p render --lib style::bounce
cargo test --locked --release -p render --test lighting spot -- --nocapture --test-threads=1
python3 -B -m authoring.architecture build scenes/architecture/gate.json /tmp/arch
python3 -B scenes/combat/make.py --gate /tmp/arch --impact /tmp/duel
python3 -B scenes/courtyard/light.py /tmp/duel /tmp/bulbs --no-spots
python3 -B scenes/courtyard/light.py /tmp/duel /tmp/beams
for side in bulbs beams
do
  (
    cd "/tmp/$side"
    "$AUTEUR_ENGINE" survey scene.world --levels game.levels --rules rules \
      --inputs drill.log --pictures 96,180,294,405,553,620 --render pbr \
      --size 1280x720 --step 3 --subjects '100:199/200:299/103/203/116/216/217' --out shots
    "$AUTEUR_ENGINE" profile scene.world --rules rules --inputs drill.log \
      --ticks 620 --frames 620 --render pbr --size 1920x1080
  )
done
cmp /tmp/bulbs/shots/states.log /tmp/beams/shots/states.log
python3 -B -m authoring.art_direction.pairs /tmp/compare --title "Courtyard light" \
  --labels "Sky and lamps" "Aimed light" --same-state \
  --pair "Light through the arcade" /tmp/bulbs/shots /tmp/beams/shots
```

On an RTX 3060, a post shaded 130 of 130 wall samples in both profiles.
The patch changed from red 235 to 0 at its centre. The mixed test uses
16 spots and 16 bulbs whose IDs differ in their high words. The centre
with both was RGB 87, 48, 91 compared with 29, 0, 28 and 68, 46, 74
separately. Reordering, removing, restoring and aiming the sources have
explicit picture checks. A wide cone and an isotropic source matched on
all six diffuse lobes at equal peak intensity within 0.01.

At the gate the 38,532 cells, 128 samples per cell and 485,028 static
triangles took 6.24 seconds to bake on six workers. A changed target
made the previous file stale. All 621 states matched between the two
surveys and the original duel. A checkpoint run restored the last 441
states from the parry and a relocated Linux package reproduced all 621,
including values and sound cues.

| Draw and synchronous readback at 1080p | p50 ms | p95 ms | p99 ms | Worst ms | Tick |
| --- | ---: | ---: | ---: | ---: | ---: |
| Balanced, original bulbs | 10.466 | 12.786 | 14.640 | 18.889 | 557 |
| Balanced, seven extra beams | 12.181 | 17.800 | 19.426 | 24.221 | 558 |
| PBR, original bulbs | 12.907 | 15.522 | 17.935 | 23.661 | 557 |
| PBR, seven extra beams | 15.812 | 19.548 | 25.040 | 28.094 | 1 |

Each row covers 620 frames after preparation. These are Vulkan measurements
on a shared development machine with other builds and disk activity. The two
lit cases miss a 16.7 ms p95 budget here. Check live pacing separately.
For a cheaper look, limit shadow maps to sources whose silhouettes matter.
These cones are fixed in the world. The fixture approximates window light
on surfaces. It does not simulate scattering in air or light through
coloured panes.
