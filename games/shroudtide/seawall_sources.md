# Stone, rock and wreck surfaces

The sea fortress, its fittings, vessels, cliffs and paving were modelled for Shroudtide. The material workshop uses three newly sourced scans, retrieved on 17 December 2026. [Poly Haven's license](https://polyhaven.com/en/license) dedicates its public assets to [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The files can be transformed and redistributed in the game and its source.

| Scan and author | Use in Shroudtide |
| --- | --- |
| [Dark Rock](https://polyhaven.com/a/dark_rock) by Amal Kumar | The cold shale and quartz faces on the cliffs |
| [Mossy Sandstone](https://polyhaven.com/a/mossy_sandstone) by Dimitrios Savva | Bonded masonry and cut paving with lime deposits |
| [Old Planks 02](https://polyhaven.com/a/old_planks_02) by Rob Tuytel | Wreck timbers, strakes, spars, decks and cargo |

Each source supplies four 1K PNGs covering diffuse colour, OpenGL normal, displacement and packed surface properties. The offline bake checks the input bytes against [the recorded hashes](seawall_scans.sha256). It grades colour and contact shading, removes the average slope from the scanned normals and creates a correlated weathering field. Height, occlusion and local weather jointly affect salt crust, wet-film darkness, normal strength and roughness. The red finish channel carries depth below the surface. The green channel carries roughness and the blue channel carries the metallic mask. The timber sheet also carries eight original procedural swatches for the fittings, metals and roofs.

The [nine finished sheets](seawall_maps) are the entire texture dependency for the architecture. Building or playing the game requires no downloads. To reproduce them separately, work from this directory in a shell with Python 3, curl and sha256sum.

```sh
set -eu
work=$(mktemp -d)
mkdir "$work/inputs" "$work/maps"
for scan in dark_rock mossy_sandstone old_planks_02
do
    for layer in diff nor_gl disp arm
    do
        file="${scan}_${layer}_1k.png"
        curl -fLsS "https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/$scan/$file" \
            -o "$work/inputs/$file"
    done
done
manifest="$PWD/seawall_scans.sha256"
(cd "$work/inputs" && sha256sum -c "$manifest")
python3 -B seawall_bake.py "$work/inputs" "$work/maps"
for file in seawall_maps/sea_*.png
do
    cmp "$file" "$work/maps/${file##*/}"
done
```
