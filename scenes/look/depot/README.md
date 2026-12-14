# The lost property counter

Thirty rigid props from a 1960s mountain station. The [30 second
catalogue](../../../docs/milestones/night-5/films/depot.mp4) gives
one second to every model, in [shelf order](set/shots.tsv). Each
entry in the [manifest](set/manifest.tsv) has the description,
triangle count, solid count, width, height and depth in metres,
finishes and digest of the vertex buffer.

![All thirty items, in shelf order](../../../docs/milestones/night-5/depot/display.jpg)

## Put a kettle in your game

From the repository root, copy these six files into a `models`
folder beside the world. The files are available immediately.

```sh
from=scenes/look/depot/set/models
mkdir -p target/kettle/models
cp "$from"/kettle.{gltf,bin,recipe} "$from"/station{,-finish,-relief}.png target/kettle/models/
```

Add the following to a world in `target/kettle` before its last
`world.complete` line. Choose a free number. The handle faces up.
Use a box if the broad collision fit would cover a gap you need.

```text
8.body dynamic
8.position 0 1 0
8.shape fit
8.model models/kettle.gltf
```

All other props use the same three maps. Copy only their glTF,
binary buffer and recipe into the same folder. The six `sample-*`
models are 72 by 48 cm test panels, each 4 cm thick. They give a
material to a shelf or deck. To use the finishes on other geometry,
pick a cell from this atlas and keep UV coordinates a few percent
inside its edges. The top of the image is V zero.

| Row | Left | Centre | Right |
| --- | --- | --- | --- |
| Top | Walnut | Cherry enamel | Blue paint |
| Bottom | Brass | Ivory cloth | Black rubber |

The [source](sources/01.recipe) came from one connected job. It
provides colour. The [local compiler](finish.mjs) uses small changes
in brightness to suggest relief and separate the six materials by
roughness and metalness. It does not infer a physically measured
height field. Ivory currently does double duty on cloth and ceramics.

## Build and film the collection

Use the repository's existing Node setup, Python 3, FFmpeg and
FFprobe. Pick fresh output folders. Everything runs locally.

```sh
kit=scenes/look/depot
python3 -B "$kit/build.py" --out target/new-counter
target/debug/eng film target/new-counter/show.world --timeline target/new-counter/show.timeline \
  --ticks 1799 --render pbr --size 1280x720 --out target/counter-film --hashes target/counter.hashes
```

The [source recipes](recipes/) give the local provider a catalogue
name, a texture placement seed, scale and maximum triangle count.
The [workshop](issue.py) looks up each name in the [trail equipment](outfit.py),
[station equipment](switchroom.py) or [pantry](pantry.py). It [joins](join.py)
parts where their surfaces cross, maps them into the atlas and writes
the data read by the standard [asset gate](../../../docs/game-author.md#textured-props-and-fitted-boxes).
The generated recipe also identifies the source texture job.
`build.py` is the author-side compiler for this collection. The engine
does not run it during a game or accept a script from the recipe.

The [style line](style.txt) must identify a saved local source.
Missing sources or changes to their recorded digest fail the build.
Only the local files copied into the game are needed for play.
