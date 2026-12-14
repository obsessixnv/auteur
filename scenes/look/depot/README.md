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
cp "$from"/kettle.{gltf,bin,recipe} "$from"/ware{,-finish,-relief}.png target/kettle/models/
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

Check the `images` list in the model. The [hard goods](recipes/ware/finish.recipe)
use the three `ware` maps, the other models use the three `station`
maps. Copy each set just once. The six `sample-*`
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
height field. A [procedural finish](ware.mjs) samples the six mean
colours and makes a separate set of maps for enamelware, including
the dials and crockery. This keeps woven cloth off the clock face.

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

## Change the style

Replace the entire line in `style.txt` with the one from
[alternative.txt](alternative.txt) and run the same command with a
fresh directory. Or try that same line without editing the checkout.

```sh
kit=scenes/look/depot
python3 -B "$kit/build.py" --style "$kit/alternative.txt" --out target/moonline
```

[Moonline](sources/02.recipe) uses silver birch, mulberry, mint,
nickel, apricot and blueberry. The catalogue's slot IDs `wood`,
`red`, `blue`, `gold`, `cream` and `black` refer to the same six
positions in both collections. A prop keeps its dimensions, fit
and UVs across the change. The walls and lights in the display
room are part of the world.

An unrecognised sentence stops the build. For a third finish an
agent needs to supply a new source PNG and a corresponding receipt
with its original prompt, exact style and digest. Follow the
six-tile format in the two existing requests. This compiler never
sends the prompt. Keep notes on the source job in its recipe and
keep the generated maps in the game.
