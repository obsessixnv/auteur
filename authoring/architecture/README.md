# Architecture

Draw in metres, bake local glTF and PNG assets, and compare the same native PBR views at two levels of detail. A drawing is an ordinary JSON file or the equivalent Python dictionary. Most drawings need only Python 3.11 or later and the standard library. The optional [joint stain](#stain-sheltered-joints) also uses the release engine. The [release engine](../../BUILD.md) and a graphics device are required for pictures. Set `AUTEUR_ENGINE` to a release binary with `eng survey` and glTF occlusion support to use a different build.

## Start with a passage

Save this as `porch.json`. The opening is 2.2 m wide at spring height. The last two records deliberately require evidence on opposite sides of its boundary.

```json
{
  "version": 1, "name": "porch", "seed": 104, "budget": 24000,
  "materials": {
    "stone": {"slot": 0, "span": 1.5, "resolution": 256, "depth": 0.012, "relief": true},
    "copper": {"slot": 1, "span": 0.72, "kind": "metal", "base": "ad865d",
               "patina": "306565", "resolution": 256, "roughness": 0.39}
  },
  "definitions": {
    "pier": [
      {"name": "jamb", "op": "courses", "size": [1,2,0.8], "rows": 4, "columns": 1,
       "bevel": 0.028, "wear": 0.82, "bed": "stone"},
      {"name": "shaft", "op": "lathe", "material": "copper", "at": [0,-1,0.425],
       "profile": [[0.15,0],[0.12,0.09],[0.12,1.89],[0.16,2]], "sides": 24}
    ]
  },
  "assemblies": [
    {"name": "portal", "id": 600, "material": "stone", "at": [0,0,-3], "items": [
      {"name": "sides", "use": "pier", "at": [-1.6,1,0], "repeat": {"count": 2, "step": [3.2,0,0]}},
      {"name": "arch", "op": "arch", "at": [0,2,0], "span": 2.2, "rise": 1.5,
       "thickness": 0.35, "depth": 0.8, "stones": 6, "key": 0.03},
      {"name": "rib", "op": "arch_rail", "at": [0,2,0.42], "span": 2.2, "rise": 1.5,
       "offset": 0.16, "radius": 0.046, "material": "copper", "when": "finish"}
    ]}
  ],
  "lights": {"sun": [0.4,0.59,0.6,1,0.76,0.43,8700], "ambient": [0.55,0.71,1,320]},
  "views": [{"id": 1, "at": [1.73,1.23,1.9], "target": [0,1.88,-3], "fov": 51}],
  "probes": [
    {"name": "clearance", "from": [0,1.3,0], "to": [0,1.3,-5], "grid": [1.8,2,3,3], "expect": "clear"},
    {"name": "support", "from": [1.82,1.4,0], "to": [1.82,1.4,-5], "expect": "hit",
     "source": "portal/sides[1]/jamb", "distance": [2.59,2.7]}
  ]
}
```

Run from the repository root. Each output must be a new directory. A failed geometry or material check leaves the destination empty of partial results.

```sh
python3 -B -m authoring.architecture tools
python3 -B -m authoring.architecture build porch.json target/porch
python3 -B -m authoring.architecture compare porch.json target/porch-views --views 1 --step 3
```

`scene.world` is a complete still scene for the native engine. To integrate the art, copy the asset folder `porch/` beside your own world and insert `porch.fragment` before `world.complete`. The fragment includes any authored lighting and lamps, omits preview cameras and omits the completion marker. Keep each `world.*` field unique. The files are ordinary local models and images. A running game has no dependency on this compiler.

The same library accepts a document from another authoring program.

```python
from authoring.architecture import Material, bake, build, read

if __name__ == "__main__":
    doc = read("porch.json")
    doc["seed"] = 230
    report = build(doc, "target/porch-230", root=".", jobs=2, resolution=128)
    print(report["triangles"], report["probes"][-1]["hit"])
    pngs = bake(Material(slot=1, span=0.7, kind="metal", resolution=128), seed=230)
```

Keep the main guard for multiple workers. Use the default single worker for a notebook or standard input.

### Rebuild after a local change

Give successive builds a shared scratch directory and each result a new destination.

```sh
python3 -B -m authoring.architecture build porch.json target/porch-a --cache target/bakes
python3 -B -m authoring.architecture build porch.json target/porch-b --cache target/bakes
```

In Python pass `cache=Path("target/bakes")` to `build`. The [cache](../../docs/decisions/0279-architecture-cache.md)
stores generated maps and each assembly separately. A camera edit can reuse
both. [The assembly key](../../docs/decisions/0285-assembly-inputs.md) includes
definitions reached through `use` and the materials named in the assembly
or those definitions. Edits to unrelated entries can reuse the same
meshes. Changing the seed or resolution rebuilds all assemblies.
Each generated surface depends on its own settings. The [generator keys](../../docs/decisions/0302-generator-inputs.md) also distinguish changes to shape code from changes to the painter. Editing a solid can reuse unchanged textures.
Drawings with probes or navigation still inspect the geometry each time.
Supplied PNGs are read and validated on every build.

Use a private local folder, separate from the outputs. Delete it after a
session to reclaim space. Omit the option for an independent release build.

## Lay out the large forms first

Use +Y up, +Z toward the viewer, angles in degrees. Place the origin of each assembly near its geometry. Local coordinates must fit within ±100 m and the largest bounding-box dimension of a batch must be 0.01–100 m. Assembly world positions can reach ±10,000 m. Rotations apply X, Y, Z in that order, then translation in the parent frame. Distances use metres throughout.

* `version` is 1. Names use a lower-case letter followed by up to 47 lower-case letters, digits or underscores. `seed` is an unsigned 64-bit integer. `budget` caps exported triangles across the drawing, default 1,000,000 and maximum 5,000,000.
* An `assembly` has a unique `name`, positive integer `id`, default `material` and non-empty `items`. Optional `at` and `rotate` default to zero. A material slot reserves 16 consecutive static body IDs starting at `id + 16 * slot`. Batches hold at most 20,000 triangles, so an assembly can reserve 512 IDs. Leave those IDs free when combining worlds and keep lamps and views separate. Only emitted IDs are checked for collisions.
* Geometry is static with collision disabled. An optional `box` on the assembly gives the full XYZ dimensions of an axis-aligned collider centred at `at`. It belongs to the first model of the slot-zero default material. The authored visual rotation is baked into the mesh and leaves the box axis-aligned. Use separate gameplay shapes for complex returns.
* An item selects exactly one of `op`, `use` for a named definition, or `items` for a nested group. All accept `at`, `rotate`, `name`, `material`, `when` and `repeat`. A definition is a list of items. Naming an operation keeps its variations stable when other items are inserted. Unnamed siblings use `item_0`, `item_1` and so on. The compiler rejects recursion and expansion past 100,000 items.
* `repeat` takes `count` and optional XYZ `step` and `turn`. Copy `i` starts in a parent frame translated by `i * step` and rotated by `i * turn`, then applies the item's transform. Use `{"count":12,"turn":[0,30,0]}` with an off-axis `at` for a colonnade. Use an even count and `"arch":{"span":2.2,"rise":1.5,"offset":0.2}` in place of step and turn for paired ornaments along an opening, pointing local +Y outwards.
* `when` is `both` by default. Choose `finish` for a secondary detail or `blockout` for its simplified substitute. `--blockout` turns off bevels, lays continuous masses where possible and uses solid-colour maps. Keep the traversal space and the light sources intact in both passes. `--resolution 128` caps generated materials while retaining full geometry. `--jobs 3` parallelises independent textures, up to 8 workers.

For a smaller carving, try `{"use":"pier","at":[0,1.3,0],"scale":0.65}`.
A group of `items` can use the same uniform scale. It scales all geometry
and offsets inside the group around its anchor. The anchor, its repeat
spacing, normals and texture coordinates stay fixed. Scale a surrounding
group to change the spacing too. Each scale and the product down a
branch must stay between 0.01 and 100. Materials keep their authored
relief settings. Size any assembly collider separately.

## Shape the silhouette and the joints

Run `tools` for exact argument names and defaults. The function signatures define this list.

| Operations | Construction |
| --- | --- |
| `block`, `panel` | A centred solid or strictly convex XY outline extruded equally along ±Z. `bevel` cuts real edges. Raise `wear` to vary corner loss. At 0.3 and above, substantial bevels on thick blocks also lose material along the front edge. |
| `ashlar` | One [hewn stone](../../docs/decisions/0325-ashlar.md) with chips continuing across the edges. Give `size` in XYZ metres. For a coping try `{"op":"ashlar","size":[.74,.19,.56],"bevel":.034,"wear":.88,"pitch":.09}`. The centre of each face keeps its bearing. Use a bevel from 1 mm to 22% of the smallest dimension. Increase pitch to reduce the triangle count. |
| `glazing` | Fit a named [stained glass cartoon](#cut-stained-glass) to a centred XY opening, facing +Z. `width`, `height`, `depth` and the height of the raised lead `came` are in metres. |
| `courses` | A centred rectangle with rows numbered upwards from 0. Odd rows have an extra block for the stagger. `omit` lists [row, column] pairs. A named `bed` adds recessed mortar across the rectangle, including omitted blocks. Leave out the bed for a through hole. With a bed, `flush` true carries its edge to the nominal outline while retaining the recess below the stones. Rotate X by −90° for paving. |
| `arch`, `haunch`, `arch_rail` | Place the origin at the centre of the spring line. `span` is clear width, `rise` is half the span for a semicircle and up to twice the span for a pointed opening. `offset` grows both radii. `stones` counts each half. `key` projects the crown pair. Fill outside it with two haunches using the original span and rise and an offset equal to the arch's outside offset. |
| `vault` | Centre the opening at spring height. Use `span` on X, `depth` on Z and a `rise` from half the longer to twice the shorter dimension. The two barrels meet on both diagonals. `shell` adds vertical thickness, default 0.28 m. `segments` per half-arc defaults to 12. Optional `ribs` takes `material`, `radius` and optionally `sides`. |
| `rail`, `rim`, `foil` | Sweep a round `radius` or a convex [right, front] section along a polyline, an XY arc from +X toward +Y, or cusped tracery. A positive `cubic` subdivides every three control points after the first anchor. Use `end_radius` for taper on an open round rail. Keep the section smaller than the inside bend. |
| `ring` | Make separate radial blocks with physical joints in XY. Supply `inner`, `width`, `depth`, `stones` and optional angular limits. `omit` lists missing block indices. |
| `lathe`, `orb`, `blade` | Turn [radius, height] stations about Y. Use `flutes` and `groove` on shafts. A dome is an orb with `half` true. The optional orb `height` is the Y radius. A blade uses [half-width, height] stations with a raised keel and axial curl. |
| `chain`, `vine`, `scatter` | The two chain ends are at ±span/2 on X and at equal height. Alternate interlocking links along a catenary. Place vines along front-facing curves or scatter leaves and rubble over a local XZ rectangle at Y=0. |
| `outcrop` | Set a bottom-to-top [radius, height] profile with positive radii. `aspect` scales Z and `lean` displaces the summit in XZ. Fracture the sides with `relief`. Optional `coat` takes a second `material`, local `level` in metres and `slope` between 0 and 1. A continuous field of local elevation and normal Y splits the faces at the boundary. |

Use the [gatehouse](../../scenes/architecture/gate.json) for the pointed portal, broken masonry, side galleries, bronze ornament and chain. See the [observatory](../../scenes/architecture/observatory.json) for nested inclined hoops, calibrated instruments, radial paving, a telescope, domes, a cliff crossing and a snow line. The mechanism is static geometry.

## Choose a surface

Every named material has a unique integer `slot` in 0–31 and a `span` in metres per texture tile. `kind` defaults to `stone`. Choose `metal` for oxidation, `enamel` for glaze, `timber` for even grain or `heartwood` for knotty boards. `base` and `patina` are six-digit sRGB hex colours without a prefix. `wear`, `wet` and `roughness` each range from 0 to 1. `emission` takes three linear multipliers and defaults to zero. `resolution` defaults to 512 and must be a power of two from 16 to 2048.

The procedural maps share one periodic height field. `depth` is its height range in metres. Central differences in physical units give the tangent-space normal. Positive curvature at two scales approximates cavity darkening. The separate `_height.png` is an editing aid, white at the highest point. In a recipe with `relief` true, the engine receives `depth / span`, within 0.0001–0.05. See [relief](../../docs/decisions/0172-relief.md) and [occlusion](../../docs/decisions/0236-baked-occlusion.md).

For [heartwood](../../docs/decisions/0311-heartwood.md), run V along the length of the board. Set `base` to the cut wood and `patina` to the colour of the worn fibres. Raise `wear` to open splits along the grain and around knots. `wet` darkens the wood and lowers roughness in patches. For a heavy exterior door, try

```json
{
  "slot": 11, "kind": "heartwood", "span": 1.55, "resolution": 1024,
  "base": "563b2a", "patina": "aea295", "wear": 0.923, "wet": 0.323,
  "roughness": 0.583, "relief": true, "depth": 0.0085
}
```

For salt stains, add `"deposits": {"amount": 0.72, "colour": "c1bba8"}` to a `stone` or `flagstone` material. Specify a six-digit sRGB colour and an amount from zero to one. The dry crust adds height and roughness. The wet ring stains the stone underneath. At zero the original maps stay byte-identical. Inspect the result on a close walk with light grazing the stone. See [mineral deposits](../../docs/decisions/0291-mineral-deposits.md).

| Map | Colour space and channels |
| --- | --- |
| `base` | sRGB opaque base colour |
| `normal` | Linear tangent-space XYZ with positive Z |
| `finish` without relief | Linear R occlusion, G roughness, B metalness |
| `finish` with relief | Linear R depth with black high and white recessed, G roughness, B metalness |
| `occlusion` with relief | Linear R or grayscale, white open and black occluded |

Planar faces use local orthonormal charts. Rails carry UVs by distance along the curve and around the cross-section. Lathes develop tapered bands as cone sectors. For a continuous leather grip or painted stripe, set `turns` to a positive integer. UVs then repeat that many times around every station, with V tracking profile length. This trades uniform density on steep tapers for continuous grain. Orb charts stretch near the poles. Check the reported density range at the intended viewing distance.

To replace a generated material, keep its slot and span and supply local images of the specified square resolution. Filenames are relative to the JSON file, or to `root` when building a dictionary. Use ordinary non-interlaced RGB8 or RGBA8 PNGs up to 16 MiB each, with grayscale8 also supported for occlusion. The build checks containment, header, dimensions, chunk checksums and bounded raster expansion. The native importer checks the final assets. Remove the `occlusion` entry for a packed finish with `relief` false.

```json
{
  "slot": 0, "span": 1.5, "kind": "maps", "resolution": 512,
  "depth": 0.012, "relief": true,
  "maps": {
    "base": "maps/wall.png",
    "normal": "maps/slope.png",
    "finish": "maps/depth_roughness_metal.png",
    "occlusion": "maps/visibility.png"
  }
}
```

### Cut stained glass

Use a `stained` material with 1–32 named windows in `panes`. A `Cartoon` is a full-size drawing for a window. Paint from back to front in drawing units measured from its top left. Supply its `size`, its `box` as left, top, width and height in atlas fractions, a strictly convex clockwise `outline` on paper and a six-digit `ground` colour. Give each window a separate box and leave room around it for filtering.

```python
from authoring.architecture import Cartoon, build

c = Cartoon((100, 160), (.2, .02, .6, .96),
            [(50, 0), (100, 44), (100, 160), (0, 160), (0, 44)], "113c9c")
c.fill("aa1a33", [(50, 20), (89, 80), (50, 144), (11, 80)])
c.stroke("18121e", 4, [(50, 20), (89, 80), (50, 144), (11, 80), (50, 20)], raised=True)
c.score((0, 80), (100, 80), 3)
glass = dict(slot=0, kind="stained", panes={"east": c.data}, span=1.5,
             roughness=.23, depth=.003, emission=[1.29, 1.12, 1.24])
window = dict(op="glazing", pane="east", width=.9, height=1.44, depth=.022, came=.006)
doc = dict(version=1, name="tower", seed=7, materials={"glass": glass},
           assemblies=[dict(name="light", id=500, material="glass", items=[window])])
report = build(doc, "target/tower")
```

`fill` colours a polygon. `stroke` paints a path, adding raised lead when `raised=True`. A straight `score` adds lead and divides each piece where the line reaches both edges. A second score can stop against the first. The limits are 128 scores and 1,024 pieces per window, with 65,000 path points per atlas. Complete pieces have a front, back and returns. Arrange a dark support behind the joints.

The operation's `depth` measures the glass thickness. The material's `depth` controls surface texture. The `box` maps the full drawing onto the atlas. To keep the declared texel density, size the opening to `span` times the box width and height. The material uses opaque PBR maps. Colour and `emission` suggest backlighting. The panes block the view and cast opaque shadows. Rebuild any baked irradiance after a change.

An assembly can set `"finishes": {"glass": "stained"}` to select the material named `stained` locally for every use of `glass`, preserving the original slot. Keep changed materials within their current batch counts if body IDs must match. Build the [district triptych](../../scenes/architecture/glaze.py) over the weathered paving and inspect [seven matched views](../../docs/decisions/0272-glazing.md) from the quay to the chapel.

```sh
python3 -B scenes/architecture/pave.py scenes/architecture/district.json target/paved --jobs 3
python3 -B scenes/architecture/glaze.py scenes/architecture/district.json target/glazed --jobs 3
python3 -B scenes/architecture/check_glazing.py target/paved target/glazed --pictures target/glazing-pairs
```

### Paint a wash

Add `washes` to an assembly to stain a few stones while reusing the
same maps elsewhere. For example, put a mark near the base of a pier
and let the colour fade over the first metre.

```json
{
  "washes": [
    {
      "materials": ["limestone"],
      "at": [0, 0.1, 0],
      "radii": [0.8, 0.9, 0.8],
      "tint": [0.42, 0.49, 0.31],
      "strength": 0.7,
      "grain": 0.35
    }
  ]
}
```

Name one or more distinct materials as they appear after `finishes`.
The centre and three radii are in metres, after rotation and before
the assembly's `at` translation. Use radii from 0.001 to 100. Each
linear RGB component of `tint` multiplies the surface at full strength.
The optional `strength` defaults to 1. Increase `grain` from its default
of 0 for irregular vertical streaks. Both settings range from 0 to 1.
Up to 32 washes can overlap. Their colours multiply.

Paint is evaluated at vertices. A small wash in the middle of a large
triangle can miss all three corners. Use smaller faces for detail.
When any corner changes, the batch gets a glTF `COLOR_0` attribute
and its report gives the number of affected vertices in `painted`.
The geometry, UVs and shared maps stay intact. See
[the import and lighting checks](../../docs/decisions/0310-vertex-paint.md).

### Stain sheltered joints

Use an assembly's `recess` field for dirt along the joints between
different pieces. This example lets the ironwork and all the other
triangles of a door shelter the oak. Only the timber receives pigment.

```json
{
  "recess": {
    "materials": ["oak"],
    "radius": 0.065,
    "tint": [0.19, 0.13, 0.08],
    "samples": 32
  }
}
```

Name distinct materials after local finishes. The radius in metres
sets how far to look for shelter, from 0.005 to 2. Tint is linear RGB
from 0 to 1. A fully enclosed corner takes the full multiplier.
Exposed wood keeps its colour. A wash and a recess tint multiply.
`samples` defaults to 32. Use 8 to 256, checking thin fittings with a
higher count. The `recessed` count in a model report gives the number
of sampled vertices with some shelter. `painted` counts the vertices
whose final pigment changed.

This option uses the release engine via `AUTEUR_ENGINE` or the default
local build. It runs once per assembly during generation. A different
engine binary invalidates the cached result. Every face of this
assembly can shelter the surface, even the back of a separate material.
Other assemblies stay independent. Keep moving parts such as a door
and its fixed jamb in different assemblies. The pigment moves with the
finished surface.

The samples live at existing vertices. A huge uncut board may miss a
small clasp or carry a stain too far. Add geometry around a fitting
before increasing the sample count. Each assembly supports up to two
million vertices and two million triangles for this calculation, with
at most 128 million rays. See [the bake and exchange format](../../docs/decisions/0323-recess-wash.md).

### Lay weathered paving

Choose `kind: "flagstone"` for a surface with worn edges, chips, calcite streaks, tool marks and rain collected in depressions. Use it with `courses` to fit the wear to individual slabs. A material and a floor item for a 4 m by 6 m passage might look like this.

```json
{
  "flags": {
    "slot": 0, "kind": "flagstone", "span": 3.56, "resolution": 2048,
    "base": "655f56", "patina": "343b3c", "roughness": 0.568,
    "depth": 0.0078, "relief": true, "wet": 0.78, "wear": 0.81
  }
}
```

```json
{
  "name": "passage", "op": "courses", "material": "flags",
  "size": [4,6,0.24], "rotate": [-90,0,0], "rows": 8, "columns": 4,
  "joint": 0.007, "bevel": 0.012, "recess": 0.001, "wear": 0.81,
  "bed": "flags", "flush": true, "traffic": [[0,-3,0,3,1.3],[0,0,2,0,0.8]]
}
```

Each `traffic` record sweeps a strip `[x0,y0,x1,y1,radius]` across the unrotated course. In this example local +Y runs toward world −Z. A strip with coincident ends wears a round spot. The strongest overlapping strip wins. Leave the field out for a central path along Y or supply `[]` for low traffic. A course accepts up to 64 strips. Selection happens per stone, so use radii comparable to the pitch or larger. By default traffic changes the finish and leaves the geometry fixed.

Set `scour` on a flagstone course to wear down its leading edge. For a
flight of stairs, make each tread one course. Its local −Y edge faces
the climber at the rotation shown here.

```json
{
  "name": "step", "op": "courses", "material": "flags",
  "size": [4,0.46,0.06], "rotate": [-90,0,0], "rows": 1, "columns": 5,
  "joint": 0.012, "bevel": 0.017, "recess": 0.002, "wear": 0.88,
  "bed": "flags", "traffic": [[-0.7,-0.3,-0.6,0.3,1.3]], "scour": 0.007
}
```

The value is a maximum loss in metres. The limit is the smallest of
25 mm, 20% of the stone depth and 8% of one row's pitch. Mortar can
reduce the available depth further. Wear fades across the leading
62% of one pitch, up to 24 cm. The original deck collider and blockout
stay level. Inspect the foot gap at the worn edge. The generator samples
existing corners, so a narrow line of traffic between samples can be
missed. Empty traffic strips leave the edge intact.

The map has four rows of wear and four columns of water retention. Each slab uses one randomly oriented cell. Set `span` near four times the typical stone width and use 2048 for close shots. Texel density varies with slab size. The shoulders and mortar can have much lower density. Plain blocks retain the ordinary planar chart and show the whole repeating grid. Set the material's `wet` to zero for a dry surface. Water here is baked into the finish.

Allow at least 95 mm of pitch along both axes and a 0.5 mm bevel. For regular courses budget 96 triangles per stone, including extra half stones on staggered rows, and 12 for an optional bed. A navigation deck with `tiles` and this finish gets the central path automatically. See [the paving study](../../docs/decisions/0263-paving.md) for a district swap and close native views.

Add `"fracture": 0.55` to the `courses` item to split about 55% of eligible flags. The range is zero to one and the default is zero. A regular flag needs at least 190 mm on both axes after subtracting the joint. The two pieces share the grain of their original slab, with an irregular worn shoulder on either side of the break. Use a dark `bed` for the exposed gap. Budget 288 triangles per split flag. The support and contact surface stay continuous. See [broken paving](../../docs/decisions/0290-broken-paving.md).

For a path laid in fitted polygonal slabs, add `"irregular": true` to
the flagstone `courses` item. Start with `"variation": 0.38`.
`rows` and `columns` control the pitch. The joints follow the neighbouring
stones. The usual `omit`, `bed`, `traffic` and `fracture` fields still work.
An irregular slab needs a bounding rectangle of at least 310 mm along
both axes to receive a cut. Triangle counts vary with perimeter and
fractures. Check the assembly report before committing the drawing.
See [fitted paving](../../docs/decisions/0308-fitted-paving.md).

### Light a patch of air

Set `mist_volumes` on the drawing to place static, feathered ellipsoids in the world. The compiler reserves their IDs with those for lamps, cameras and bodies. For a world assembled by hand, `architecture.mist_volumes(banks)` returns the same native lines with a trailing newline.

```python
banks = [dict(id=77, at=(0, 0, -7.5), size=(5.4, 2.4, 4),
              colour=(1, .57, .29), density=.28, radiance=1.3)]
drawing["mist_volumes"] = banks
```

`at` is the centre and `size` gives the three full spans in metres. The sRGB colour and linear radiance describe the light emerging from the air. Density measures extinction per metre at the centre. Raise it to obscure distant objects. Start with the bank well behind the subject and check both sides of the doorway. Place up to 16 banks per drawing or call. The [assembled world](../../docs/decisions/0321-combined-mist.md) has room for 32 across all groups. Higher IDs [blend last](../../docs/decisions/0292-local-mist.md).

### Find floating ornaments

Use a top-level `attachments` array to check whether a group of rigid
features has a continuous path of contact. For a lantern with a bracket
and the wall carrying it, include both assemblies.

```json
"attachments": [
  {"name": "bracket", "assemblies": ["wall", "lantern"], "tolerance": 0.00015}
]
```

Give each independent piece a separate item. One source path is one part.
Each repeat produces its own path. Touching triangles can join two parts
across a material boundary. A detached part causes the build to fail
before publication, with example source paths and positions in metres.
The [attachment check](../../docs/decisions/0303-architecture-attachments.md)
runs on the exported rigid poses. Test moving objects separately.

Use a tolerance in metres from 0 to 0.01. This bounds the gap along
each separating axis. Include the support itself in the selection.
Each of up to 16 checks allows 400,000 triangles and two million
comparisons. Selected meshes rebuild for inspection even with a cache.
Inspect the counts in `report.json`.

## Verify geometry and pictures

1. **Check the physical opening.** A `probe` sends a world-space segment from `from` to `to` through the exported float32 triangles, including models with collision disabled. `expect` is `clear` or `hit`. A hit can require the nearest `source`, such as `portal/sides[1]`, and a `distance` interval in metres. `grid` is [width, height, columns, rows] perpendicular to the segment and centred on it. Width follows the cross product of the direction with +Y, switching to +X for near-vertical rays. A vertical grid therefore spans Z then X. The limit is 256 rays including grids. Samples check visible surfaces only. Openings between samples, an actor's swept volume and physics contacts need separate tests.
2. **Inspect the mesh report.** `report.json` lists assemblies, IDs, sources and triangle ranges, bounds, part counts, square metres, UV tile area, relative density extrema and probe results. A density of 1 matches the authored span. Bounds are local to the assembly's `at`. The compiler checks unit normals, XYZ and UV collapse, normals opposing the face and repeated directed edges. Part counts weld exact float32 positions within a batch. Intersections between independently authored solids can still occur.
3. **Light the scene.** `lights` accepts `sun`, `ambient`, `skylight`, `fog`, `mist`, `halos`, `clarity` and the boolean `reflections` in the [native units](../../docs/game-author.md). For example, `"clarity": [0.35, 0.2]` lifts fine details and adds a little contrast to the full frame. Both controls range from 0 to 1. `sky` requires a sun and four sRGB hex colours named `zenith`, `horizon`, `ground` and `cloud`. Optional `cover` is in 0–1. `width` is a multiple of four from 128 to 2048. Each `lamp` has `id`, `at`, sRGB `colour` in 0–1, `lumens` and `range`. Place it inside its luminous fixture. Each `view` specifies `id`, `at`, `target` and vertical `fov` in degrees.
4. **Compare at a useful distance.** Use `compare` with one to sixteen distinct camera IDs, or omit `--views` to use every authored view. The build runs `eng survey` with native PBR at tick 0. `comparison.json` binds the engine, drawing and each PNG by SHA-256, records state across views, lists nearest visible samples by assembly and counts changed luma samples. A camera with no visible model fails. `--step` is odd from 1 to 15. `--minimum` sets the fraction of all samples that must change by at least 8 encoded luma levels. The default is 0.01 and each view requires at least one changed sample. An unmet threshold returns failure and retains the evidence. This measures a visible change. Review both PNGs for continuity, glare, shadow, surface scale, silhouette and focal hierarchy before choosing the result.

For a set of fixed cameras, [survey several views together](../../docs/decisions/0315-survey-views.md). The following call loads the world once and creates `eyes/porch` and `eyes/exit`, each with the tick zero PNG, its visibility data and the shared state log. Use IDs from your drawing. All output names must be new.

```python
from authoring import architecture

architecture.survey_views("castle/scene.world", "eyes", {1: "porch", 7: "exit"})
```

### Find the piece behind a pixel

Ask the survey to record source faces and keep the drawing's `report.json`
beside its asset directory. Use the coordinates in the original PNG.
The top left pixel is (0, 0).

```sh
eng survey castle/scene.world --pictures 0 --out inspect --render pbr \
  --size 800x450 --step 1 --faces on
python3 -m authoring.architecture pick castle/report.json inspect/tick_000000.survey --pixel 411 230
```

In Python pass `faces=True` to `survey_views` and call
`architecture.pick(report, survey, x, y)`. Read `part.feature` for the
item path in the drawing and `part.material` for its finish. The report
also gives the camera, winning owner, zero-based triangle and depth along
the view axis. Background has a null part and triangle. At larger strides
check `sampled` against `requested` before changing anything. They can lie
on opposite sides of a seam.

The [lookup](../../docs/decisions/0318-survey-faces.md) follows opaque
geometry under effects and interface elements. It requires a full-detail
drawing mesh and the matching build. Rebuild older drawings once to add
the source keys. Name important parts to get useful paths in the output.

The [decision and reproduction commands](../../docs/decisions/0237-architecture.md) give the full two-scene comparison and a short native test. The tests for pictures are separate from routine CPU checks.

## Connect the levels

Add `navigation` to the top of a drawing to build walkable geometry, colliders and a route together. This example adds a tiled walk under the porch above. Keep the existing assemblies, views and probes.

```json
{
  "navigation": {
    "version": 1, "height": 2.15, "radius": 0.4, "step": 0.32,
    "surfaces": [
      {"name": "path", "body": 1700, "kind": "floor", "material": "stone",
       "start": [0,0,1], "end": [0,0,-6], "width": 1.88, "depth": 0.22, "tiles": [8,2]}
    ],
    "paths": [{"name": "walk", "points": [[0,0,0.5],[0,0,-5.5]], "views": [1]}],
    "landmarks": {"post": {"to": [-1.6,1,-3], "source": "portal/sides[0]/jamb"}},
    "sights": [{"name": "approach", "view": 1, "landmark": "post"}]
  }
}
```

* For a `floor`, `ramp` or `steps`, give the world XYZ midpoints of the start and end edges on top. Width runs across travel. Depth is thickness along the surface normal. For steps draw uphill, set `count` from 2 to 128 and allow at least 0.15 m horizontal run per tread. Optional `first` sets the first rise separately. The rest rise evenly. Each rise must fit `step`. Ramps can run either way. The upward component of a ramp or smoothed stair normal must exceed 0.55.
* Assign explicit body IDs. Steps occupy consecutive IDs from `body`. Each support or obstacle gets one visible mesh and one aligned native box on that same body. Optional `tiles` [rows, columns] lays bonded masonry with mortar. `bevel` and `wear` default to 0.009 and 0.27. `material` selects the drawing's finish. `contact` selects the combat surface, default `stone`. To keep an existing flat axis-aligned deck, set `existing` true, draw its centreline along Z and match its assembly name, body, default finish and box. Put the detailing on that assembly.
* Add `obstacles` for unscalable contacts such as jambs or railings. Each takes `name`, `body`, `material`, `at`, full XYZ `size` and optional `yaw` in degrees around Y. The same finish and contact options apply. Keep floors, treads and ramp supports out of this list. The drawing accepts up to 512 surfaces and 512 obstacles, with a combined limit of 1,024 boxes including treads.
* Give each path 2–256 world XYZ waypoints on the walk and a non-empty list of inspection view IDs. Path length is horizontal. Add waypoints at grade changes. Routes can traverse a staircase in either direction. A shared XYZ waypoint joins paths. Set `connected` true to reject disconnected sets. A bridge directly over another deck only creates a junction when their waypoints also agree in height. Up to 32 paths of 1,000 m each are supported.
* A sight aims from an authored view at a named landmark, or supplies `to` and `source` directly. The point must project inside a 16∶9 frame. Set `blocked` to a different source to require both the named obstruction in front and the target behind it. The limit is 64 sights.

Read `navigation.json` for explicit four-corner surface boundaries, tread heights and transforms, oriented obstacles, named paths, junctions, view records and sightline hits. In these records `finish` is the PBR material and `material` is the contact category. Each leg records the supporting surfaces and interval counts under the centre and two sides. A swept clearance test clips visible triangles against the route above step height, including headroom over the treads. The builder checks actual visible support every 0.12 m or closer, with a 0.01 m tolerance. The [route decision](../../docs/decisions/0247-district.md) explains what these tests cover.

### Use the generated rules

Copy `navigation.ts` into the consuming rules folder beside the [combat study](../../scenes/combat/README.md) or your own movement rules. Use the same build for the fragment, assets and navigation. The adapter defines no rule and requires no state. For example, inside a sparring rule with your own `control` callback use

```ts
const pose = sparring(w, control, {
    ground: architectureSlope,
    step: architectureStep,
    obstacles: architectureObstacles
})
```

`architectureGround(near: Vec3)` returns `{point: Vec3, normal: Vec3}` on the closest supported level within the allowed step, or `undefined` outside. Use foot positions. `architectureSlope` smooths the pitch across steps for hips or a lens. Keep the caller's movement within supported boundaries. `architectureNearby(positions: readonly Vec3[], reach = 4)` selects oriented blockers within horizontal reach and vertical reach of at least one actor. Provide both participants and include the maximum weapon extension. `architecturePaths` maps path names to arrays of world-space `Vec3` values.

### Inspect the district

From the repository root, build the [district](../../scenes/architecture/district.json) and run the [native check](../../scenes/architecture/check.py). Preview with `--blockout` on the build command. Use `--pictures` on the check command to add six 720p PBR views of the walk. The default check uses geometry projection on the CPU.

```sh
python3 -B -m authoring.architecture build scenes/architecture/district.json target/district --jobs 3
python3 -B scenes/architecture/check.py target/district target/district-check
python3 -B scenes/combat/make.py --gate target/district target/district-fight
```

The district uses the gate's integration name. Keep `gate.fragment` and `gate/` together. Its inspection world also has 29 authored views. `check.py` copies `navigation.ts` and [route.ts](../../scenes/architecture/route.ts) into an isolated `rules/` folder in the inspection output. It replays the minute-long walk twice with 3,600 native floor checks per run and saves `inspection.json` with the independent native observations. That particular lens uses the district's camera IDs and waypoints. Keep it out of gameplay rules.
