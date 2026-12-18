# 0246 · Trace a coherent screen reflection at the current pose

Provisional, chosen unattended on 18 December 2026.

The brass gear in the [material study](0244-metric-swatches.md) and a wet floor
at the gate showed bright flecks when the sampled reflection pass was on. A
single randomly perturbed direction per pixel works better with temporal
accumulation. Auteur must also draw an isolated tick, a camera cut and a
backward seek exactly. Keeping a history of earlier images would change that
contract.

## Choice

Use `world.reflections stable` with `--render pbr` or `--render balanced`.
Omit the field for forward shading. The existing `on` path keeps its sampled
lobe on hardware. The choice lives with the other lighting fields. A director
can fix it, an agent can edit it and a package carries it. Changing it leaves
the physics and input log alone.

[The new pass](../../crates/render/src/style/mirror.rs) reads the current
HDR lighting, deferred material and depth after deferred lighting and before
the main opaque pass. It shares the corrected normals from [rain](0189-ripples.md).
The [shader](../../crates/render/src/style/mirror.wgsl) reconstructs the
reflecting point with the reverse-Z camera matrix, unpacks the normal from
the deferred surface and traces the mirror direction against this same frame.

- PBR tests up to 24 samples along a clipped ray out to 45 m. Balanced
  tests up to 12 out to 25 m. Refine the first depth crossing five times.
  Intersect the sampled plane within that bracket when the new texel
  confirms the depth. Reject a large mismatch at the silhouette.
- Maximum confidence is on a polished face with roughness up to 0.18.
  Fade to zero by 0.42, and towards screen edges and the trace limit.
  Preserve unlit surfaces. PBR spreads a hit over up to five colour samples
  according to the distance in the image and squared roughness. Balanced
  uses a single bilinear sample.
- Use the metal fraction, surface colour and Fresnel response to tint
  reflected light. Estimate the portion of the sky specular term that the
  hit replaces and limit the subtraction to 86% of the existing radiance.
  This estimate cannot separate all lighting contributions in an already
  shaded pixel. No additional frame history or persistent colour target
  is allocated.

## Checks and boundaries

```sh
cargo test --locked --release -p store a_stable_reflection_edit
cargo test --locked --release -p render --test lighting --test opacity --test ripples -- --test-threads=1 --nocapture
```

[The test](../../crates/render/tests/lighting/reflection.rs) puts a red panel
above a polished black floor in a room with no other light. Inspect the
interior of the reflected rectangle at 400 × 240. Require over 2,200 of
2,304 red pixels, at most five horizontal or vertical jumps above 16 code
values and fewer than five red pixels on rough or unlit stone, with the
reflection removed or after moving the source away. Restore the exact
picture after moving back, toggling rain, changing profiles and seeking.
The first Balanced implementation missed 896 pixels. Intersecting the plane
recovered 512 of them. Two more refinements removed the remaining stripes.
On the RTX 3060, PBR, Balanced and PBR without sky light or occlusion all
gave 2,304 red pixels and zero jumps.

The native viewer compared the gear and six frames of the courtyard.
The two court recordings agreed on all 621 states. The older Keeper run
reproduced its 18,621 states and five 1280 × 720 comparison PNGs byte for byte.
These comparisons cover one Vulkan adapter.

On the RTX 3060, 620 original courtyard frames per setting at 1920 × 1080
gave the following draw and synchronous readback times in milliseconds.
The host was also running other jobs. The slowest coherent PBR frame at
tick 3 is included. This measurement excludes preparation and display.

| Profile | Reflection | p95 | p99 | Worst |
| --- | --- | ---: | ---: | ---: |
| PBR | Off | 14.727 | 16.726 | 20.233 |
| PBR | Sampled | 16.539 | 17.962 | 23.274 |
| PBR | Stable | 14.607 | 19.905 | 53.257 |
| Balanced | Off | 11.542 | 12.930 | 15.782 |
| Balanced | Sampled | 14.886 | 17.237 | 18.202 |
| Balanced | Stable | 13.104 | 14.625 | 18.389 |

Only the visible depth layer participates. The reflection can recede at the
edge of the frame, miss thin objects and lose geometry hidden by a closer
surface. Transparent objects and off-camera actors cannot enter this image.
Diffuse light still comes from the environment, lamps and any
[authored light field](0243-irradiance.md). Inspect fast camera motion and
grazing surfaces on the intended graphics profile.
