# Metric material swatches

Bake a repeatable PBR surface in a fresh directory. Supply the actual
length of one UV repeat in metres. Only the baked textures reach play.
Neither the world importer nor the renderer invokes this tool.

```sh
cargo build --release --locked -p store --example swatch
tool="${CARGO_TARGET_DIR:-target}/release/examples/swatch"
out=$(mktemp -d)
"$tool" authoring/swatch/bronze.json "$out/plate"
"$tool" authoring/swatch/scan.json "$out/cobbles" games/vesper/materials
```

The optional last argument is the local source directory for scans and
wear masks. It defaults to the recipe directory. Images must remain
inside that directory. The tool refuses to overwrite an existing output.

## Choose a surface

| Example | Useful controls | How it responds to contact |
| --- | --- | --- |
| [Stone](stone.json) | Set `bed_mm` for the interval between mineral layers, `vein` for the inclusion colour and `porosity` for the frequency of pits. | Polished high spots lose some fine relief. The cracks stay open. |
| [Oxidised bronze](bronze.json) | `hammer_mm` sets the spacing of shallow dents. `oxidation` controls the spread of tarnish and raised `patina`. | Handling exposes the conductor at the peaks. Recesses keep their oxide. |
| [Polished bronze](polished.json) | Compare the smaller hammer, warmer oxide and heavier use on a turning part. | The bright worn surface has a lower roughness. |
| [Leather](leather.json) | Set `grain_mm` for pebble spacing. `rub` is the lighter shade beneath the dye. | Pressure glazes and flattens the grain while creases retain their dye. |
| [Cloth](cloth.json) | Set the number of `threads` per repeat in both directions. Use `twill: true` for 2/2 twill or `false` for plain weave. | Fuzz on the exposed threads lightens and roughens the weave. |
| [Scan](scan.json) | Provide colour, positive-Z OpenGL normals, white-high displacement and an AO/roughness/metalness image. | Wear follows the supplied elevation and visibility. At zero wear and dampness the measurements stay intact, with normals scaled and normalised. |

Use six hexadecimal sRGB digits for colours. `tile_m` accepts 0.02 to 10,
and `pixels` accepts powers of two from 128 to 2048. A tile with length
0.16 and resolution 1024 has a pitch of 0.15625 mm. All scan and mask
inputs must match the requested square exactly. Choose `relief_mm` for
the difference between black and white heights. Its ratio to tile width
must lie in the engine's range of 0.0001 through 0.05.

Keep enough texels to resolve the structure. Use at least eight per bed,
six per hammer strike, four per leather grain and five per yarn.
`threads` must be a multiple of four with at least eight yarns in a tile.
Specify a 32-bit unsigned `seed` for generated surfaces. Use `detail`
between 0 and 1 to attenuate their fine layers at the same resolution.
Leave it at 1 for the complete treatment. The scan path has no generated
detail or seed. Its `normal_scale` multiplies tangent X and Y in 0.01–4.
The original [CC0 source and credit](../../games/vesper/ART.md#street-surface)
stay with the supplied example.

## Put wear where the object is used

Omitting `wear` leaves the surface untouched. All amounts, `dampness`,
`oxidation` and `porosity` are fractions from 0 to 1. Dampness darkens
absorbent material in linear light and sharpens highlights in the pores.
Cloth retains a broader highlight than hard material.

Choose one pattern in the recipe. A strip across U runs along V.
Its `centre` is a fraction of a repeat, and `width_mm` covers the full
pressure falloff. Keep the width between four texels and one repeat.
The band wraps, so centre zero wears both sides of the U seam.

```json
"wear": {"pattern": "band", "across": "u", "centre": 0.5, "width_mm": 80, "amount": 0.85}
```

Use `{"pattern":"exposed","amount":0.55}` for general handling.
For an author's own contact map choose
`{"pattern":"mask","file":"handle.png","amount":0.9}`. Supply a
matching 8- or 16-bit grayscale PNG, white at full pressure. A mask
for a tiled material must itself wrap. To place wear on one particular
edge use a dedicated UV island or material for that part.

## Bind to a model

Open `material.json` in the output directory. Merge its `gltf` object into
a single-material glTF with the PNGs alongside the model. Set the
primitive's material index to 0 and author UV0 in repeats. Leave the
sampler at its default for mips and use normal scale 1. Copy the
manifest's `relief` value to the optional body or mount field when
appropriate. Use geometry for silhouette and contact.

| Image | Encoding | Runtime use |
| --- | --- | --- |
| `base.png` | RGB8 sRGB | Colour |
| `normal.png` | RGB8 linear | Unit tangent normals, green up the image |
| `finish.png` | RGB8 linear | Depth below the surface, roughness, metallic |
| `occlusion.png` | Gray8 linear | White is open to diffuse indirect light |
| `height.png` | Gray16 linear | Authoring height with white at the top |
| `roughness.png` | Gray8 linear | Source of finish green |
| `metallic.png` | Gray8 linear | Source of finish blue |

The [fragment helper](fragment.py) adapts the same runtime images to
[architecture](../architecture/) materials. See [the decision and test
commands](../../docs/decisions/0244-metric-swatches.md) for close views,
paired coarse controls, seam and motion checks.
