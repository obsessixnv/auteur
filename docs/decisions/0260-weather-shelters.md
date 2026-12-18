# 0260. Keep precipitation out of covered spaces

Provisional, chosen unattended.

An open doorway can show both a dry room and a wet courtyard. The room
should stay dry even with the camera outside. Give the room a centre and
three full spans in world metres. This example covers X from −4 to 0,
Y from −0.1 to 3.1 and Z from −3 to 3.

```text
world.weather rain .8 2 -.4
world.reflections stable
world.ripples 1.2 .34
702.shelter 4 3.2 6
702.position -2 1.5 0
```

Overlap boxes for an L-shaped space. Tuck the lower edge beneath the
visible floor, including seams and steps, and the upper edge into the
roof. Leave a walkable terrace on top exposed. A shelter hides
[falling rain and ash](0164-weather.md) and the [rain rings](0189-ripples.md)
on surfaces in the box. Existing gloss, reflections, puddles, lighting,
mist, sound and collisions are unchanged. Artists place the boxes by hand.
There is no roof detection, wind simulation around corners or water storage.

The [reader](../../crates/store/src/lighting/shelter.rs) accepts up to
32 axis-aligned shelters per world, each with its own ID. Every span
must be positive and at most 1,000,000 m. Centre coordinates are
required and may range from −1,000,000 to 1,000,000 m. Both lines
support live edits and director protection. A shelter adds no body,
rule dependency, tick state or history.

## Drawing

The [two passes](../../crates/render/src/style/weather/shelter.rs) share
the list in ascending ID order. Extract changes, including removal of the
last box. Subtract the eye position from the centres before testing.
The [shader](../../crates/render/src/style/weather/shelter.wgsl) includes
the boundary and ignores the repeating origins of the weather fields.
A shelter stays in one place when a pattern wraps or a camera cuts.

* [Weather](../../crates/render/src/style/weather.wgsl) rotates the expanded
  corners of the flakes and streaks back into world axes. Interpolating these
  positions cuts a slanting streak where it crosses the threshold.
* [Ripples](../../crates/render/src/style/ripples.wgsl) test the surface point
  reconstructed from depth when applying each surviving normal. Testing
  during slope calculation changed a handful of colour codes on uncovered
  floors through compiler rounding. The final pass preserves the exposed
  ripple field and skips the extra depth read when no shelter is nearby.

Each active pass uses 1,056 extra uniform bytes for two bounds, count
and 32 pairs of corners. Reject distant boxes during upload and skip
the loop outside their combined bounds. The worst case tests 32 boxes
per streak or flake fragment and per surviving ripple pixel. There is
no additional draw, history or image allocation.

## Checks

Run `cargo test --release --locked -p store --lib lighting`,
`cargo test --release --locked -p store --test shelters` and
`cargo test --release --locked -p render --test shelters --test weather --test ripples -- --nocapture`.
The [live edit check](../../crates/store/tests/shelters.rs) preserves the
running state through valid and refused edits. The [native comparison](../../crates/render/tests/shelters.rs)
looks across and through a doorway from both directions, closes the door,
then seeks back. A missing graphics adapter leaves the visual check open.

On the RTX 3060, both Balanced and PBR at 512 × 288 matched the
appropriate wet or dry control to within four colour codes outside a
24-pixel margin on each side of the threshold.
Lens filtering can cross that edge. With bloom and antialiasing disabled,
the rain and ash strips matched the separate dry and wet controls at every
pixel including the boundary. The last of 32 nearby boxes masked both rain
and rings at a cold seek. At 960 × 540 all 24 no-shelter PNGs of ash or rain
with ripples matched the preceding engine. Both modes also reproduced
the sheltered picture at tick 79 on a fresh process. Each run retained
all 146 hashes.

## Cost

These are p95 milliseconds from `eng profile` on Linux Vulkan, RTX 3060,
at 1280 × 720, including synchronous readback after warmup. Use the same
number of ticks and frames. Run in the listed order and then in reverse.
The short stress test used 320 frames across a divided glossy floor,
eight rigid boxes, two lamps, stable reflections, `world.weather rain 1 20 -4`
and `world.ripples 1.6 .36`. One shelter spans half the view. For the
larger lists place the extra boxes in range ahead of it in ID order.

| Boxes | PBR forward / reverse | Balanced forward / reverse |
|---|---|---|
| Old engine, 0 | 7.13 / 5.65 | 5.12 / 5.15 |
| 0 | 5.77 / 5.77 | 5.44 / 5.50 |
| 7 | 5.55 / 5.63 | 5.65 / 5.13 |
| 32 | 5.64 / 5.72 | 5.50 / 6.13 |

The [district](../../scenes/architecture/district.json) test used nine boxes,
stable reflections, `world.weather rain .95 1.31 -.63` and
`world.ripples 1.45 .42`. From view 9 the rain remained visible outside
the entrance. In views 10 and 11 the sheltered stair and crypt matched
the dry picture byte for byte in both modes. An earlier gap of 55 cm
between two boxes had admitted drops at the foot of the stairs.

Point the first camera at the view 9 entrance for profiling. Run the
144-frame pair without cover first, then with cover, and reverse.
The extra PBR runs used 220 frames and started with cover.

| District | No shelter | Nine shelters |
|---|---|---|
| Balanced | 9.89 / 9.17 | 8.88 / 9.52 |
| PBR | 10.62 / 9.65 | 13.09 / 10.22 |
| PBR repeat | 10.92 / 10.39 | 11.01 / 10.83 |

These are timings of the whole frame across separate processes. The
first covered PBR run was unusually slow. The longer repeats showed
0.09 and 0.44 ms of additional time. Check actual target hardware,
especially for many overlapping shelters or a wide view over water.
