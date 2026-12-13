# First ascent

A four-second move across a surveyor’s kit at the fictional Col de Brume.
The [brief](brief/look.md) sets the intended appearance. The needle,
engraved dial, case, crown and suspension bow have separate geometry.
The paper bends up along its folds and settles flat beneath the compass.

Run from the repository root with the usual engine build and TypeScript
compiler. Only the first command regenerates the local assets.

```sh
python3 -B scenes/look/realistic/make.py
target/debug/eng film scenes/look/realistic/show.world --rules scenes/look/realistic/rules --out target/night5-codex/real/film --ticks 240 --size 960x540 --hashes target/night5-codex/real/film.hashes
```

All art is original. The Python standard library builds the meshes, UVs,
colour, normal and finish maps from fixed seeds. Each fixture recipe
records zero service cost. The drawing code in [printing.py](printing.py)
includes the lettering. [stage.py](stage.py) locates the props in
millimetres. [craft.py](craft.py) writes glTF and the world in metres.
The camera travels from tick 0 through tick 240.

This is a fixed still life. Soft contact shading and the band of window
light are baked into the surface colours. The window reflected in the
coffee is painted into its material. The engine draws the meshes,
directional shadows and moving specular highlights. Rebuild the materials
after changing the placement of an object that shades the paper or wood.
