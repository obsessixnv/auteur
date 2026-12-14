# Regatta

[![Balloons on the lake](judge.png)](../films/regatta.mp4)

[Watch 10 seconds at 1920 × 1080](../films/regatta.mp4) · [Full geometry](full.png) · [The same shot with physical lighting](lit.png)

156 balloons pass an Alpine village. A ten-second camera move visits
20 seeded viewpoints with different positions, elevations and lenses.
All the meshes and textures come from the [local scene builder](../../../../scenes/look/regatta/).
The fleet shares five liveries. The camera, all 156 positions and the
picture changed on **every tick**. This measures many instances of a
few assets. A city with 156 different materials may cost more.

## What reached the GPU

The [timing program](../../../../crates/cli/examples/regatta.rs) counts
one triangle per three indices in the actual mesh on each balloon.
Keep the 55 scenery bodies and extra shadow draws out of the count.
The 156 full meshes have 2,605,824 triangles. With `lod 6000 88`,
the fleet kept between 1,289,232 and 1,417,680 triangles. Twelve
balloons switched levels during the tour. Every rotating envelope
stayed inside the frame. The count is before facing and depth tests.
Several triangles can cover the same pixel.

A camera could still see a wall. Move all the balloons out of view
and the check fails on body 1. Put them back. At each of the 20
midpoints compare a 9 by 9 patch at every projected crown against
the same view with no balloons. Demand at least 41 pixels change
by eight levels or more in one channel. All 3,120 patches passed.
The weakest had 77. Adjacent baskets can cross, so the test makes
no claim about seeing every rope.

[All 20 comparisons](pictures.txt) with the full meshes found a change
in all channels. The largest mean absolute difference was 0.22989
levels out of 255, below the limit of three. I inspected both versions
at tick 375. The left tower, boats and the red balloon's woven basket
read clearly. Far gold stitching breaks into specks at **both**
resolutions of the mesh. The physical pass smooths it but its fog
washes out the mountains. I chose the more colourful judge take for
the film. Both use the built-in lighting for their respective modes.

## Timing on the RTX 3060, Vulkan 610.57.04

| Mode and log | Setup s | Mean ms | p95 ms | Slowest ms | Frames/s | Late / 600 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Judge 1](run-1.txt) | 1.990 | 7.376 | 7.773 | 9.535 | 135.57 | 0 |
| [Judge 2](run-2.txt) | 1.951 | 7.368 | 7.680 | 9.884 | 135.73 | 0 |
| [Judge 3](run-3.txt) | 1.875 | 7.473 | 7.910 | 9.334 | 133.81 | 0 |
| [Judge full](run-full.txt) | 1.658 | 7.676 | 7.845 | 11.614 | 130.28 | 0 |
| [PBR 1](lit-1.txt) | 3.247 | 9.724 | 10.816 | 15.471 | 102.84 | 0 |
| [PBR 2](lit-2.txt) | 2.522 | 9.594 | 10.556 | 14.608 | 104.23 | 0 |
| [PBR 3](lit-3.txt) | 2.433 | 9.693 | 10.797 | 15.701 | 103.16 | 0 |

Warm the renderer on tick zero. Count every elapsed interval from
one completed frame to the next, including the simulation step, the
view move, placement, rendering, readback of 8,294,400 bytes and
checks on geometry and colour. A late frame takes over 1/60 s.
No window compositor or display synchronisation. One expensive
setup includes loading, preparing a second mesh when requested,
and waiting for a settled picture. Full detail clears the target on
its own. Cutting the triangle count nearly in half saved only
0.20–0.31 ms per frame in judge mode.

The [separate film run](controls.txt) waits for matching draws and
writes lossless PNGs, costing 29.3 and 29.5 ms per judge picture,
37.1 ms at full detail and 35.4 ms in PBR. The two judge runs matched
on 601 PNGs and the original MP4 bytes. Every one of the 4,200 timed
frames matched a separately filmed frame and state, including full
detail and PBR. Headless hashes also matched through tick 600. The
committed MP4 is a smaller 60 fps encode of those PNGs, without the
empty audio track. Frame rows list tick, simulation hash, colour
digest, selected triangles, reduced models and elapsed milliseconds.

## Reproduce

Run from the root with a fresh directory, a graphics device,
Python 3 and FFmpeg. The [script](verify.sh) retains every picture
under the directory you supply. The [picture check](inspect_fleet.py)
uses only the standard library and FFmpeg. The first calculation
used the workstation's existing NumPy 2.5.3 (BSD-3-Clause). The
independent standard library version reproduced its entire table.

```sh
bash docs/milestones/night-5/regatta/verify.sh target/regatta
cargo test --locked --offline -p store --no-fail-fast -- --include-ignored --nocapture
cargo test --locked --offline -p render --lib -- --include-ignored --nocapture
```

[Early failures](early.txt) caught collider contact and then sleeping
bodies. The layout now reserves the swept width and the slowest spin
exceeds Avian's angular sleep threshold. The negative control also
needed to preserve blank lines. No change to a threshold, physics
setting or existing test. [Decision 0107](../../../decisions/0107-detail.md)
records the undo and the criteria chosen before timing.
