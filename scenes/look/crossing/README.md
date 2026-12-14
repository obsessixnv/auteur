# Cima Alta

Watch carriage 07 climb an Alpine pass. The camera starts below the
lamps, draws alongside the ivory lettering and ends high enough to
look across the seams in the metal roofs. At midspan, look for the
1912 sunrise on the rear compartment, the turning wheels and the
changing reflections on the bowed blue panes.

## Film the six-second crossing

Run these commands from the repository root with a built `eng`. Use a
fresh directory for each film and report. The [brief](brief/look.md)
sets the intended palette and comparison bands.

```sh
s=scenes/look/crossing
e=target/debug/eng
"$e" film "$s/show.world" --rules "$s/rules" --render pbr --ticks 360 \
  --size 1280x720 --out target/cima-pbr --hashes target/cima-pbr.hashes
"$e" run "$s/show.world" --rules "$s/rules" --ticks 360 --hashes target/cima-run.hashes
cmp target/cima-run.hashes target/cima-pbr.hashes
"$e" look target/cima-pbr --against "$s/brief" --out target/cima-look
```

Open the film and compare it with the [brief](brief/look.md) alongside
`target/cima-look/report.md`. A state hash cannot tell you if the number
is readable or if the thin wires shimmer. For the other lighting setup,
repeat the film command with `--render judge` and fresh output paths.

## Try different takes

```sh
python3 -B "$s/variants.py" target/cima-drives
"$e" film "$s/show.world" --rules "$s/rules" --render pbr --ticks 360 \
  --inputs target/cima-drives/70213.log --size 1280x720 --out target/cima-70213
python3 -B "$s/framing.py" --eng "$e" --jobs 4
```

Without inputs the car advances 25.2 m horizontally and climbs 6.804 m
in 360 ticks. Each of the 22 input logs (seeds 70201–70222) changes
the camera path. Player 1 holds three signed offsets in millimetres,
`dolly` along X, `crane` along Y and `pullback` along Z. They ease in over
the first second. The `drive` input changes cable speed in parts per
thousand. Seed 70208 keeps the original speed. Seeds 70205 and 70220
share a speed. These let you compare different views of the same motion.

[The check](framing.py) follows all 361 camera samples in each take,
including the original. It projects bounds from every carriage mesh
and the swept wheels, requiring a 2% margin on all four sides at 16∶9.
It also queries the poses of all 552 moving parts through `eng live`
at ticks 72, 189 and 360 and compares those state hashes with `eng run`.
Travel and tyre height above the rails must agree within 0.5 mm and
rotation within 0.003 radians. The check covers framing and assembly.
A passing result can still hide a wheel behind a tree.

## Make the assets

The world includes 1,776 placed parts from 130 local glTF meshes,
74,944 unique triangles and 583,896 triangles before culling. Each
[model](models/) has a binary buffer and a recipe with provider
`fixture`, prompt, seed 51027 and cost zero. Rebuild them together with
`python3 -B "$s/build.py"` using the Python standard library. Add
`--geometry-only` to reuse the existing maps. No service is involved.

[The lettering](carriage.strings) supplies the carriage name, number
and year. To translate the enamel signs, edit that file and rebuild
the maps. The sign painter takes up to nine characters in the name,
two for the number and four for the year. It uses [capital letters,
digits and a few symbols](../realistic/printing.py). The spoken lines
and answers in the station game can change independently at play time.

- [The carriage](car.py) has three level compartments above a 27% grade.
  [The rule](rules/track.ts) moves static scenery pieces together and
  turns the eight wheels by distance along the rail divided by a 317 mm
  rolling radius. The shot freezes at six seconds. It stages the motion
  directly and does not simulate traction or carry passengers.
- [The trestle](bridge.py) has separate rails, sleepers, cable guides,
  riveted trusses and stone piers. [The valley](cirque.py) places firs
  and larches on folded terrain and uses altitude and slope to choose
  where the ice and snow lie.
- [The workshop](workshop.py) reuses the [mesh](../semi-realistic/forms.py),
  [PNG](../semi-realistic/paint.py) and [lettering](../realistic/printing.py)
  tools. [The finishes](coats.py) produce 51 maps for 17 surfaces.
  Each has sRGB colour, a tangent-space normal map (`-relief`) and a
  linear map with roughness in green and metalness in blue (`-finish`).
  The blue windows are opaque. The renderer supplies light, reflections,
  occlusion and haze.
