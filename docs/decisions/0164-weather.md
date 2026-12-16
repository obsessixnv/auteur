# 0164. Wind and precipitation

Provisional, chosen unattended.

Outdoor scenes need continuous weather through camera cuts. Deriving it directly from the current tick keeps long runs out of the launch history. The [world reader](../../crates/store/src/lighting.rs) accepts one optional line. These are separate examples.

```text
world.weather rain .56 2.4 -.8
```

```text
world.weather ash .56 .45 -.23
```

Intensity lies above zero through one. Wind along X and Z uses metres per second, from −20 to 20 on each axis. Omit the line to clear the sky. The field works with and without `world.particles soft`. It changes no kernel state, rule, recording, contact or effect budget.

## A volume shared by films and windows

The [weather pass](../../crates/render/src/style/weather.rs) draws after the scene's transparent geometry, before lens processing. The scene's own reverse-Z depth buffer occludes rain and flakes. Precipitation writes colour only. Opaque roofs hide the particles behind them. There is no shelter calculation, so a player walking under a roof can still see particles between the camera and the ground. Use dry weather for indoor levels.

Each instance in the [shader](../../crates/render/src/style/weather.wgsl) has a stable starting point in a repeating 32 m cube. The camera samples the nearest copy of each particle. The field fades out before the faces of the cube, and within arm's reach of the eye. The horizontal displacement is wind speed times local scene time. Vertical and tumbling motions complete a whole number of cycles in 128 seconds. Starting a film at an arbitrary tick, jumping back or turning the camera requires no particle history. Direct renderer calls without a tick see the initial field.

Rain projects its three-dimensional velocity over a short exposure. Distant droplets lose opacity as their width falls below a pixel. Ash tumbles as it drifts, with some particles retaining a small, glowing core. A single instanced strip draw covers up to 16,384 drops or 8,192 motes. No per-particle buffer is created. The first configured view builds a pipeline, a uniform buffer and a bind group. A changed picture updates the same uniform. A clear scene draws nothing and a game that never requests weather allocates none of these GPU objects.

A first version drew on both the perspective scene camera and the orthographic controls camera. The last uniform update collapsed the volume into a small patch at screen centre. The final pass checks the scene camera identity before updating its uniform. The regression exercises a subtitle to keep both cameras active.

## Checks

Run `cargo test --locked --release -p store --lib lighting` and `cargo test --locked --release -p render --test weather --test lighting -- --nocapture`. The [graphics check](../../crates/render/tests/weather.rs) compares both weather kinds under the judge and balanced presets at 384 × 216. It requires visible change in the upper third, movement over five ticks and a response to an eight-metre camera cut. Waiting a complete fall cycle while following the wind gives the original pixels. Putting an opaque wall in front of the field, seeking back to the initial frame and clearing the weather all require byte equality.

The RTX 3060 on Vulkan met the 1.7 ms p95 **increase** budget in four 1280 × 720 PBR comparisons. Each used the initial camera, bodies and world of a Vesper Keep district on a single warmed renderer. For 236 successive ticks, draw one dry and one configured frame at each tick with `Renderer::single_frame`, alternating the order. Recycle the pictures after synchronous readback. Discard the first twelve pairs and compare the two p95s over 224 pairs.

| Scene | Field | Dry p95 (ms) | With weather (ms) | Change (ms) |
| --- | --- | ---: | ---: | ---: |
| Ward | `rain .56 2.4 -.8` | 12.09 | 11.89 | −0.20 |
| Ward | `rain .93 3.5 .4` | 12.48 | 12.87 | +0.39 |
| Summit | `ash .56 .45 -.23` | 12.49 | 12.58 | +0.08 |
| Summit | `ash .95 .63 -.29` | 14.77 | 15.00 | +0.24 |

The same two worlds also ran their normal rules over a 265-tick input recording, with a skip, movement and combat. Rain and ash respectively kept all 266 states in each level identical to clear weather. Opening films exercised the independent cinematic camera. The complete gameplay runs measured separately with `eng profile` over 220 ticks and 128 samples gave 22.33 and 17.15 ms p95 in the Ward, 13.93 and 12.72 ms on the summit, dry first in each pair of numbers. The load varied between processes. Negative differences give no evidence of a speedup. These offscreen measurements exclude opening shader compilation and display presentation.
