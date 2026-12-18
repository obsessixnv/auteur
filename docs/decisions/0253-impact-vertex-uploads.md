# 0253. Pack projected stains in vertex order

Provisional, chosen unattended.

The [material impact test](0239-material-impacts.md) at 64 launches
spent 20.97 ms at p95 for a frame with readback on the first implementation.
The target for that test is 16.67 ms. Keep full pigment presentation,
lighting, motion, drying, geometry limits and the set of contacts fixed.
The [local display choice](0248-local-blood-display.md) remains independent.

## What changes

In the gate test, settled deposits alone used 83,565 vertices at tick 240.
Their six attributes occupied 6,016,680 bytes before index data. A CPU
probe of the late frames found that cloning and interleaving those
attributes cost more time than generating their geometry. The generic
writer traversed the destination once per attribute.

* Each [impact mesh](../../crates/render/src/effects/impact/mesh.rs)
  is replaced in full. Move its vertex and index arrays to the render
  world during extraction. Keep the handle. Size new arrays from the
  previous frame with one eighth spare capacity. This is an allocation
  hint and can never change a vertex limit.
* Extend the [single-pass uploader](0204-vertex-rows.md) to position,
  normal, two UV channels, tangent and colour. Write the six byte spans
  in order at offsets 0, 12, 24, 32, 40 and 56 of each 72-byte vertex.
  Check all lengths before writing. Retain the same allocation order,
  metadata, fallback paths and index bytes.
* Offscreen PBR and Balanced draws select that uploader only when the
  extraction includes a render-only 72-byte vertex layout with final
  bounds. Play keeps its existing selection. The [assembly tests](../../crates/render/src/assembly.rs)
  compare every output byte with Bevy's general writer for rows up to
  65,537 vertices and reject malformed rows before the first write.
* After a patch finishes spreading, use its receiver polygon directly.
  Clip again during active growth, drips or expiry. Sample trajectory
  position and velocity from the same analytic travel distance. Reuse
  the two fixed unit circles for the cross-sections of beads and jets.

## Reproduction

Use the [gate fragment](../../scenes/architecture/gate.json) and its
asset directory from the [architecture builder](../../authoring/architecture/README.md).
The measured gate revision has 53 models and 270,196 triangles. Keep
`world.reflections on`, add `world.particles impacts` and finish the
fragment with the following lines to make `scene.world`.

```text
50.view 34
50.position 1.15 2.82 -3.72
50.target -2.52 .96 -7.01
world.complete
```

In a new rules directory write this rule. Replace 64 with 0, 1 or 16
for controls.

```ts
rule("pressure", w => {
  const i = (w.tick - 60) / 2;
  if (i < 0 || i >= 64 || i % 1 !== 0) return;
  const x = (7*i%17)/17;
  const z = (9*i%23)/23;
  w.effect("pigment", {x:-1.35-x, y:.61+z, z:-6.01-z},
    {x:-2.2-3*x, y:i%2 ? -7 : .57-1.6*x, z:-4.7-z});
});
```

Run the native checks from the engine repository.

```sh
cargo test --release --locked -p render --lib -- assembly effects
cargo test --release --locked -p render --test impacts -- --nocapture
```

From the fixture directory, compare a release control and trial using
the same four logical CPUs and a private 60 Hz display for play. Give
`play.keys` one line, `a noop`. Leave `quiet.log` empty.

```sh
eng profile scene.world --rules rules --ticks 240 --frames 240 --render pbr --size 1280x720
eng play scene.world --rules rules --keys play.keys --inputs quiet.log --for 240 --render pbr --size 1280x720 --audio off --pad off --pacing summary
```

## Equality and timings

The original implementation, the control with the local display choice
and the trial matched all 241 states and all six native 1280 × 720 PNGs
byte for byte at ticks 67, 113, 157, 187, 209 and 240. The replay used
one level with `scene.world`. Every profile had to match its own
undrawn replay. Every pair of play runs had to match its final hash.
All ten profiles and all five pairs passed these comparisons.

On Linux with an RTX 3060, Vulkan and four logical CPUs, each profile
read back 240 frames. Each separate muted play run used a private KWin
virtual display. The first pair used 64 launches. The next pairs used
0, 16 and 1, alternating which build ran first. The last pair reversed
the order of the 64-launch runs. Times below are in milliseconds.

| Launches | Control mean / p95 | Trial mean / p95 | Play p95, control / trial | Skipped poses, control / trial |
| ---: | ---: | ---: | ---: | ---: |
| 64 first | 14.418 / 23.192 | 10.879 / 14.236 | 18.797 / 18.391 | 0 / 0 |
| 0 | 7.182 / 8.348 | 6.921 / 7.489 | 18.707 / 18.591 | 3 / 1 |
| 16 | 10.055 / 11.888 | 8.534 / 10.398 | 19.181 / 18.973 | 2 / 2 |
| 1 | 7.310 / 8.191 | 7.262 / 8.185 | 18.333 / 18.789 | 0 / 3 |
| 64 repeat | 13.204 / 20.506 | 10.424 / 13.966 | 18.325 / 18.547 | 1 / 1 |

Both 64-launch readback p95s met the 16.67 ms target. They fell by
38.6% and 31.9%. On the first pair the worst frame rose from 30.571 ms
at tick 1 to 35.296 at tick 4, both before any launch. The repeat's
worst fell from 22.806 at tick 203 to 15.387 at tick 161. Window time
to ready was 10.38 / 10.25 seconds on the first pair and 2.68 / 2.80
seconds on the repeat. These runs include driver warmup and do not
isolate startup cost.

The virtual display exceeded the interval budget even with zero
launches. The one-launch trial skipped three poses, with the first
at tick 16 before the launch. The two 64-launch pairs had matching
skip counts and small p95 changes in opposite directions. The evidence
supports a lower cost for drawing many projected marks. It does not
establish a steady 60 Hz window.
