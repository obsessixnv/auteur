# Cima Alta · C2

A carriage climbs 6.804 metres in six seconds. Watch the highlight
slide over the windows and the conifers fall behind the painted crest.
Both films show the same [scene and movement](../../../../scenes/look/crossing/README.md)
at 1920 × 1080. The comparison uses the [shot brief](../../../../scenes/look/crossing/brief/look.md)
written before filming. The director has yet to supply a reference.

| [Physical lighting](../films/cima-alta.mp4) | [Original judge lighting](../films/cima-alta-judge.mp4) |
| --- | --- |
| [![Physical lighting, tick 158](pbr/preview.png)](../films/cima-alta.mp4) | [![Judge lighting, tick 158](judge/preview.png)](../films/cima-alta-judge.mp4) |
| [Measured 74.94, written 8/10, combined 76.46](pbr/report.md) | [Measured 77.17, written 6/10, combined 72.02](judge/report.md) |

The old light gets closer to the bright paint chips. I prefer the new
image because the fog and softer edges hold the mountains behind the
coach. The windows are opaque and catch the sky alone. Thin cables
still shimmer and I lose some spokes in the deep shadow. This is a
staged model railway with moving wheels. It tests materials and camera
motion. The rule places its scenery directly. It models neither
passengers nor traction.

## What changed on screen

*A sceptic could say the new name and a colour wash explain everything.
How do we know any one of these effects actually works?*

[Remove one effect](../../../../crates/cli/examples/lighting.rs)
from [this view](sample/All.png) at a time. Repeat on 20 different
starts. Test a spatial or intensity prediction on the resulting
pixels. [All 120 comparisons held](lights.txt).

| Removed from full image | Checks across the seeds |
| --- | --- |
| [Sky light](sample/Sky.png) | 12,109–15,728 affected pixels. Independently integrate 65,536 directions at each of 24 sample orientations for five surface responses. [120/120 held](integrals.txt). |
| [Screen-space occlusion](sample/Contact.png) | At least 484 pixels under **each** ball darkened by 11 or more levels with occlusion. Zero background hits. |
| [Fog](sample/Fog.png) | 12,599–13,664 affected distant pixels. |
| [ACES tone curve](sample/Tone.png) | 3,371–5,502 affected pixels. |
| [Bloom](sample/Bloom.png) | 1,864–2,516 halo pixels outside the source. |
| [Edge smoothing](sample/Edges.png) | 1,245–1,657 strong edge pixels changed. The edge energy fell 43–50% without damage to flat areas. |

[The first edge test](fringe.txt) passed 2/20. Mixing two colours
of equal display brightness in linear RGB could put a bright line
between them. Interpolate the final edge coverage in display space.
Keep earlier light calculations linear and the original tests intact.

[Colour, normal and roughness controls](maps.txt) held 20/20 in the
physical mode and [20/20 in judge mode](maps-judge.txt). The
[compass film](baseline.txt) from round one reproduced all 241
pictures, the entire state trace and the encoded movie.

## Is the game the same?

- [Twenty falling flasks](views.txt) produced different frames between
  modes and identical frames on repeat within each mode. Every one of
  216 state rows matched the windowless game. Live, MCP and both sides
  of the review showed the same physical lighting as the CLI film.
- [Twenty two-player games](windows.txt) in real, muted windows used
  opposite modes on the host and guest, swapping after each seed.
  Host, guest, local play and replay agreed at the finish. All 1,140
  local state and input rows matched. With either driver's input
  removed, 0/40 won. Windows check game state. Films check pixels.
- [All 23 camera paths](framing.txt) kept the carriage on screen, with
  6.18% minimum margin. At 38,088 sampled poses the largest position
  error was 0.06512 mm. All live and windowless hashes agreed.
- [Two full films per mode](crossing.txt) gave the same 361 distinct
  PNGs, MP4 bytes and 361 state rows within each pair. The state
  rows also matched the run without a renderer through
  `360 a781e8063d6f3aa8`. [PBR digest](pbr/look.txt) and
  [judge digest](judge/look.txt) include the video stream details.

## Moving paint after review

A small camera shift made the signs flicker. [Compare the pairs](../round-2/maps/README.md).
A one-eighth pixel movement changed 1,186 of 319,402 pixels on the
two boards by at least 40 levels. With the new default filtering it
changed zero by that much. Every sign still had to resemble the
original and retain strong contrast. All 144 passed, with all 48
deliberately blurred titles rejected. The [material and light tests](../round-2/materials.txt)
held again on 40 flasks and 120 changes of lighting.

The films and assessment above now show the repair. The original
agent score against this brief was 76.54. The slight drop to 76.46
buys steadier lettering. The palette remains the largest difference
from the brief. The judge movie stayed identical. All 361 states in
each take still matched the original headless trace.

## Cost on the RTX 3060

[Profile](profile.txt) draws 120 evenly spaced frames after warm-up.
The draw includes reading the pixels back. Simulation and encoding
are separate. The [full film pass](crossing.txt) checks that the image
settles, saves pictures and includes the cold start. **All four film
runs exceed the existing 40 ms per picture budget.**

| Mode | Mean draw | p95 draw | Film means | Slowest film picture |
| --- | ---: | ---: | ---: | ---: |
| Physical | 10.633 ms | 11.967 ms | 100.6 and 119.5 ms | 1,649.5 ms |
| Judge | 7.847 ms | 8.504 ms | 106.1 and 117.5 ms | 990.4 ms |

The table above records the first version. During the repeat,
CPU compilation overlapped the [profile](../round-2/profile.txt)
and other film captures overlapped the [film measurements](../round-2/crossing.txt).
A process stopped during a second judge take, after picture 287.
The complete replacement matched all 361 frames and the encoded
movie. All four completed films still exceeded 40 ms per picture.
The two tables cannot isolate a change in performance due to filtering.

| Mode after review | Mean draw | p95 draw | Film means | Slowest film picture |
| --- | ---: | ---: | ---: | ---: |
| Physical | 15.160 ms | 17.035 ms | 102.3 and 155.6 ms | 2,573.7 ms |
| Judge | 9.475 ms | 13.678 ms | 148.5 and 143.7 ms | 4,070.7 ms |

This shot has 583,896 triangles before culling. C4 needs a million
triangles and its own timing run.

## Reproduce from the repository root

Use fresh output paths. The two film pairs need about 4 GB of free
space. The window check needs a display and uses only loopback.

```sh
cargo build --locked -p cli --bin eng
cargo test --locked --workspace --lib style:: -- --nocapture
cargo run --locked -p cli --example lighting
cargo run --locked -p cli --example compare_materials -- pbr
cargo run --locked -p cli --example compare_materials -- judge
d=docs/milestones/night-5/light
s=scenes/look/crossing
e=target/debug/eng
python3 -B "$d/views.py" --jobs 3
python3 -B "$d/windows.py" target/cima-windows
python3 -B "$s/framing.py" --eng "$e" --jobs 4
python3 -B "$d/crossing.py" target/cima-films
for mode in pbr judge; do
  "$e" profile "$s/show.world" --ticks 360 --frames 120 --size 1920x1080 --rules "$s/rules" --render "$mode"
  "$e" look "target/cima-films/$mode-a/film.mp4" --against "$s/brief" --out "target/cima-$mode-look"
done
```

Written assessments bind to a comparison digest. Inspect any new
film before supplying its own `--review`. [Decision 0098](../../../decisions/0098-light.md)
is provisional, chosen unattended. Undo by omitting `--render pbr`.
No new dependencies, generation jobs or required decisions.
