# Add scenery to a recorded level

Use `scenery.attach` to add [architecture](../architecture/README.md) or
a [distant landscape](../skyline/README.md) to a world that already has a
stationary body. Each model gets its own [mount](../../docs/decisions/0153-mounted-models.md)
on that body. The engine receives the same bodies, colliders and values as
before. The art can still hide a landmark or affect shadows.

## Compose two fragments

Start with a working copy of the complete game. Here body 2 is the floor.
The skyline build supplies `skyline.fragment` and the `skyline` directory.
The architecture drawing is named `arcade`. Its assemblies have no `box`,
lamps, lighting settings or navigation.

```python
from pathlib import Path
import shutil
from authoring import scenery

stage = Path("target/working")
sky = Path("target/harbour")
near = Path("target/arcade-build")
world = stage / "scene.world"
text = scenery.attach(world, sky / "skyline.fragment", parent=2, replace_horizon=True)
text = scenery.attach(text, near / "arcade.fragment", parent=2)
shutil.copytree(sky / "skyline", stage / "skyline")
shutil.copytree(near / "arcade", stage / "arcade")
world.write_text(text, encoding="utf-8")
```

Either input can be text or a `pathlib.Path`. The helper returns complete
world text and never writes files. Model and image paths remain relative to
the world. Copy the full generated directories, including recipes and maps.
Build a new variant from the original world each time.

- By default the host keeps its sky, even when the fragment contains a
  panorama. With `replace_horizon=True`, [`skyline.merge`](../skyline/README.md)
  installs the fragment's single `world.horizon`. Use `skyline.merge` directly
  for a sky-only fragment.
- Pick a static parent near the scenery. Its own collision can stay on.
  Leave its pose fixed in the rules. Moving or removing that body moves
  or hides every attached part. Place the models at their intended world
  coordinates in the drawing. The helper computes the offsets.
- Every fragment root needs `body static`, a primitive `shape`,
  `collision off` and a `model`. Every existing mount needs a model and
  must refer directly to a root in the fragment. The parent and roots
  must be unrotated. An assembly's baked `rotate` is fine.
- `colour`, `light`, `emission`, `unlit`, `flow`, `relief` and `additive`
  travel with the model. The helper rejects driven parts, spans, values,
  colliders, `shape fit`, body-only fields such as `roughness` and other
  world settings. Build any gameplay geometry separately.
- For a model without a material, check its [mount defaults](../../docs/decisions/0271-mount-colour.md).
  An unpainted mount is white and its roughness is 1.
- IDs stay fixed. A repeated field or overlap with a host object fails.
  Check IDs against your director file too. Run the engine on the finished
  copy to check its assets, material combinations and director constraints.

Recheck [baked lighting](../../docs/decisions/0243-irradiance.md) after
changing the horizon or selected meshes. Rebuild any
[camera mask](../clearance/README.md) that should include the new art.
Changing camera logic or other rules can affect a replay. Check the original
inputs and look at the player's pictures.

## Try a complete example

From the repository root with a [release engine](../../BUILD.md), run the
first command for the source checks and windowless replay. The second also
requires Node and an offscreen graphics adapter. Give it a new directory.

```sh
python3 -B -m unittest authoring.scenery.test_scenery
python3 -B -m authoring.scenery.check target/scenery
```

Open `target/scenery/compare/index.html` to compare the original roll with
the mounted scenery. In `stage/`, `before.world` is the starting world,
`mounted.world` is the result and `bodies.world` loads both fragments as
generated. See [the decision and evidence](../../docs/decisions/0278-scenery.md)
for the checks, timings and limits.
