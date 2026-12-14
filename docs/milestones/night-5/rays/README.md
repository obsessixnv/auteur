# The Ten-Ten in two lights

[Watch PBR](../films/ten-ten-pbr.mp4) · [Watch ray lighting](../films/ten-ten-rays.mp4) · [Build the set](../../../../scenes/look/refuge/README.md)

PBR is on the left. Ray lighting is on the right. Compare the
brass rim on the chart, the cream wall beside the clock and the dark
recess under its ledge. Then watch the carriage pull into sunlight.

![Four pairs at ticks 60, 116, 296 and 391](compare.png)

| RTX 3060, 1280 × 720 | PBR | Rays |
|---|---:|---:|
| [Room at tick 296](changes.tsv) | [Picture](pbr/room.png) | [Picture](rays/room.png) |
| Mean and p95 in ms, [PBR first](profile.txt) | 13.011 / 26.811 | 17.940 / 36.031 |
| Mean and p95 in ms, [rays first](reverse.txt) | 12.793 / 16.483 | 16.935 / 30.728 |
| Mean ms in [film capture](gallery.txt), two runs | 65.4 / 65.5 | 72.8 / 74.3 |
| Measured match to the [scene brief](../../../../scenes/look/refuge/brief/look.md), out of 100 | 79.07 | 75.20 |
| With my written comparison, out of 100 | [78.45](pbr/report.md) | [76.64](rays/report.md) |

Use PBR when the clock face, map or frame rate matters most. I
prefer the warmer corners and the weight of the objects on the
desk with rays. I lose detail in the shade. The mean exposure
falls from −0.523 stops to −0.787. The latter falls just outside
the proposed band. These comparisons use a brief written for this
scene. They carry no director rating.

The warmed profiles use the first camera on a moving set with 120
evenly spaced draws and synchronous readbacks over 480 ticks.
Both orders cost an extra four to five milliseconds on average.
The film uses four moving shots, including startup, repeated
draws for exact stability and lossless PNG capture. **Both exceeded
the 40 ms capture budget** on every take. Playback is at 60 fps.

[All four films](gallery.txt) matched the game run without rendering
on all 481 states, including camera and input traces. Each of the
481 PNGs was different within a take. The two takes of each mode
matched byte for byte including the MP4. At 20 positions selected
by seed before drawing, between 419,870 and 871,604 pixels changed
by four or more channel levels. [Mara's 447 moving frames](actor.txt)
at First Lift also shared hashes and traces with PBR.

[Twenty scripted observations](window.txt) on the same route matched
the ray-lit film byte for byte in a separate window rehearsal. Each
differed from its PBR counterpart. Live listed all 20. This exercises
the window, primary camera, note capture, renderer identification and
replay. It compares the saved picture from the engine. There is no
desktop capture.

## Can an object entirely out of shot contribute light?

A red or blue floor sits below the frame. The camera points
straight at a neutral wall. Move an awning ten metres above the
floor to hide it from the sun while keeping the wall lit.

| Red floor | Blue floor | Red floor in shade |
|---|---|---|
| ![Red reflected light](72501-rays-red.png) | ![Blue reflected light](72501-rays-blue.png) | ![Dimmer red](72501-rays-shaded-red.png) |

[The probe](../../../../crates/render/examples/bounce.rs) alternates
sides, changes camera, distance, patch and wall, then uses six
controls on each of 20 seeds per mode. [All 20 held](noise.txt)
in 8.84 seconds under a 180 second budget. PBR was byte identical
for the different pigments. All 640 pixels per seed near the hidden
floor met the two colour tests. Minimum mean gains were 27.67 red
and 29.10 blue display levels. Removing the black floor lifted
green by at least 10.71. The awning cut the reflected colour by
more than a quarter on every seed. The far control never varied by
even one level.

The [adapter](vulkan.txt) and [Bevy device](device.txt) both support
hardware ray queries. The optional [Solari crate was unavailable
offline](offline.txt). This uses Bevy's experimental ray query
support directly. [Decision 0102](../../../decisions/0102-rays.md)
describes the shader. It traces **indirect diffuse light**. Primary
visibility uses rasterisation and the sun still has shadow maps.
There is one return per sampled direction, with a four metre range,
a mean colour per object and an approximation of the sky at a hit.
This will miss local differences across a large painted texture.
It does not provide sharp ray-traced reflections. The mountain peaks
outside the room are almost unchanged.

## Reproduce

Use the repository root, pinned build environment, an RTX-class
device with ray queries, Python and FFmpeg. Use fresh target folders.
The rehearsal also needs a display. It opens one muted game window
and writes only to the specified test project.

```sh
cargo build --locked -p cli --bin eng
cargo test --locked -p render --lib -- --include-ignored --nocapture
cargo run --locked -p render --example ray_device
cargo run --locked -p render --example bounce -- target/reflected
export ENG=target/debug/eng
p=docs/milestones/night-5/rays
s=scenes/look/refuge
d=target/ten-ten
python3 -B "$p/gallery.py" "$d" --size 1280x720 --repeat
python3 -B "$p/rehearsal.py" "$d" target/ten-ten-window
for mode in pbr rays rays pbr
do
  "$ENG" profile "$d/set/show.world" --rules "$s/rules" --inputs "$s/arrival.log" --ticks 480 --frames 120 --size 1280x720 --render "$mode"
done
for mode in pbr rays
do
  "$ENG" look "$d/$mode/film.mp4" --against "$s/brief" --out "$d/$mode-look" --review "$p/$mode/assessment.md"
done
```

[Build and focused checks](build.txt) · [All 63 renderer tests](render.txt) ·
[Camera and image checks](gallery.py) · [Window and notes](rehearsal.py).
The written reviews are bound to the films. A different encoder,
set or renderer can require a new comparison.
