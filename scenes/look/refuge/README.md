# The Ten-Ten

A mountain waiting room just before the train goes by. Follow the
[shot list](show.timeline) from the surveyor’s desk to the clock, then
watch the train cross the window. The [brief](brief/look.md) describes
the intended palette and motion. The camera moves and models are the
same in both lighting modes.

## Film and compare

From the repository root, use a built engine, the local TypeScript
compiler, Python 3 and FFmpeg. Use a fresh directory under `target`.
The ray pass requires a graphics adapter that supports hardware ray
queries. No connection or generation service is used.

```sh
ENG=target/debug/eng python3 -B docs/milestones/night-5/rays/gallery.py target/refuge --size 1280x720 --repeat
```

Open `target/refuge/pbr/film.mp4` and `target/refuge/rays/film.mp4`.
Compare the compass at tick 60, the pendulum at 116, the whole room
at 296 and the train between the window posts at 391. At 445 the ski
tips come into view. Check shiny objects for shimmer, the wall joints
for daylight and the underside of the desk for noisy shadows.

- The [harness](../../../docs/milestones/night-5/rays/gallery.py)
  first runs all eight seconds without drawing. Each take must match
  all 481 state hashes and every row of the trace, including camera
  and input. Each PNG in a take must be distinct. With `--repeat`
  both takes of a mode must also have identical PNG and MP4 digests.
- The four camera moves each have five sample intervals. Seeds
  53721–53740 choose one start in each interval before rendering.
  These are 20 different positions in one continuous replay. See
  `changes.tsv` for the exact ticks, views and pixel counts. At each
  start require at least 1% of the image and at least 16 pixels to
  change by four or more levels in any 8-bit RGB channel.
- Lighter and darker use a four-level change in display luma.
  Redder and bluer use the same threshold on the change in red
  minus blue. These counts can overlap. RGB mean absolute error
  includes every channel of every pixel. Visible differences alone
  cannot establish the cause. See the [separate coloured floor
  control](../../../docs/decisions/0102-rays.md).
- The headless run and set build have 180 seconds each, each film
  gets 600 seconds and each sampled PNG decode gets 60 seconds.
  Keep any reported 40 ms budget overrun in the record. To check
  just the set and the trace, use `--run-only` instead of `--repeat`.

## Film one view

This example starts with an empty folder and replays the prefix
without drawing it. To capture the whole film omit `--from` and set
`--ticks 480`.

```sh
s=scenes/look/refuge
python3 -B "$s/build.py" target/refuge-set
target/debug/eng film target/refuge-set/show.world --timeline "$s/show.timeline" \
  --rules "$s/rules" --inputs "$s/arrival.log" --from 445 --ticks 1 \
  --size 960x540 --render pbr --out target/refuge-preview
```

## How the set is made

The [builder](build.py) writes a complete world and places the meshes,
textures and recipes beneath it, leaving the source scenes untouched.
It uses the [crossing’s workshop](../crossing/workshop.py) for the
joinery and turned brass, the [lettering press](../realistic/printing.py)
for the enamel dial and a new bent profile for the skis. The clock
takes its station name and year from the [carriage signs](../crossing/carriage.strings).
The forest seed is 53718. The builder also stages a subset of the
[railway](../crossing/), the [surveyor’s kit](../realistic/) and the
[flask](../../enamel/flask.recipe).

The [rule](rules/arrival.ts) moves a miniature train and turns its
wheels according to travel along the grade. The [input](arrival.log)
sets horizontal speed in millimetres per second. The second hand and
pendulum use the simulation clock. These are posed scenery pieces.
The far side of the carriage is omitted and there is no traction or
clock mechanism simulation. The surveyor’s kit retains painted shading
and a window reflection in the coffee from its original materials.
