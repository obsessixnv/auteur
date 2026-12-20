# Tern

[![A torn red pennant in a squall](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/docs/showcase/tern.jpg)](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/docs/showcase/tern.mp4)

[Watch 12 seconds of engine footage](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/docs/showcase/tern.mp4) · [Binding and glTF format](../../docs/decisions/0232-deforming-mesh.md)

The pole holds six points of a red pennant. A gust catches the top corner and a fold runs through the embroidery. Each patch of cloth bends along two directions. Move the lens to see the light cross the weave.

## Reproduce the test

From the repository root, use a fresh output directory and a Linux release build with TypeScript and FFmpeg available.

```sh
python3 -B scenes/pennant/check.py target/release/eng /tmp/tern-proof
```

Open `/tmp/tern-proof/film/film.mp4` or run `/tmp/tern-proof/relocated/game`. Allow roughly 1 GB for the proof, including both PNG sequences. To generate only the editable inputs and play them, run

```sh
python3 -B scenes/pennant/make.py /tmp/tern
target/release/eng play /tmp/tern/game.world --rules /tmp/tern/rules --render pbr --size 1280x720
```

## What moves

[make.py](make.py) writes a flag with 13,720 triangles, its maps, a horizon and 48 pivots. It needs only the Python standard library. The six points on the pole are fixed in space. [wind.ts](wind.ts) advances the rest at 60 Hz with damped inertia, gravity and travelling gusts. Each of 36 passes corrects length, shear and bending. The two local tangents orient each pivot, including the fixed ones. The renderer blends up to four poses per vertex.

The rule stores the previous free points as world values. Those values, the current pivot poses and the tick determine the next step. The solver is an example of authored motion. It has no self-collision, body contact or tearing.

## Measurements

On the development PC, the first nine-pass version reached 10.3% absolute relative edge error. With 36 passes, the largest error on a 40 cm edge over 24 seconds was 1.3205%, about 5.3 mm. The lower and upper free corners travelled across Z ranges of 2.3434 m and 2.3293 m. The checker requires both ranges to reach 1.6 m and every measured error to stay within 2%.

Removing only the drawing left all 1,441 campaign states and corner observations unchanged. Moving the standalone game and restricting its program search path to FFmpeg gave 721 identical PBR pictures at 960×540 and 721 matching states. The final film state was `f3e0371a604ceab3`. These comparisons use the same local GPU and driver.

The small [ribbon.world](ribbon.world) fixture isolates joint numbering and the direction of a bend. It needs neither a rule nor generated inputs.

The [framing probe](../../docs/decisions/0234-posed-sightlines.md) looks at a point 1.45 m behind the flag's rest plane. The cloth crossed 17,034 of 21,615 rays and obscured the centre of the target on 1,424 of 1,441 poses. A second probe on the top corner excluded the flag itself. Removing the drawing freed every ray without changing the state hashes.
