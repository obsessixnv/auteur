# Distant landscapes

Build a surrounding town or mountain range and a seamless sky for a stationary
play area. See [the decision and image checks](../../docs/decisions/0266-skyline.md).
Only the offline build needs Python and Node. The result uses the engine's
existing panorama, static body, mounted glTF models and local RGB8 textures.

## Put a skyline in a world

From the repository root, choose a fresh destination. The source supplies
the sun direction, fog colour and, for the matching district, roof references.

```sh
python3 -B scenes/skyline/make.py target/harbour --source target/district/scene.world --jobs 3
python3 -B scenes/skyline/make.py target/snow --place alpine --source target/observatory/scene.world --jobs 3
```

A Python scene builder can compose the same files directly.

```python
from pathlib import Path
import shutil
from authoring import skyline

# stage is the new working copy of the complete host, including its assets.
stage = Path("target/working")
world = stage / "scene.world"
text = world.read_text(encoding="utf-8")
payload = Path("target/harbour")
report = skyline.build(payload, source=text, place="port", jobs=3)
text = skyline.merge(text, payload / "skyline.fragment")
shutil.copytree(payload / "skyline", stage / "skyline")
world.write_text(text, encoding="utf-8")
```

If the CLI already produced `payload`, start at `skyline.merge` after loading
the host text. A fragment contains `world.horizon` and the model placements.
Merge requires a complete world and rejects an ID collision or multiple
horizons. It returns new text. The original lighting and camera lines stay in
place. The fragment and asset directory travel together. `report.json` lists
the bake settings, model centres, local bounds, source ranges and cost.

**Bake any diffuse field after the merge.** Changing the horizon pixels or
their projection invalidates [cached bounce light](../../docs/decisions/0243-irradiance.md).
Keep the host's selection, sampling and box unless the host itself changed.
Write a fresh field, point `world.irradiance` at that file, then run
`eng bounce path/to/scene.world`. A stale field can still produce pictures.

## Direct the image

- `source` accepts world text or a `Path`. Omit it for a cool harbour or warm
  alpine default. The keys are `world.sun` and `world.fog`. Keep the light
  direction at least 3° above the horizon. Colour temperature and intensity
  remain the host's responsibility.
- `cover` ranges from 0 to 1. More cover obscures more of the disc. `disk` is
  its apparent radius in degrees from 0 to 10. Set 0 to omit the disc.
  `seed` is a positive 32-bit integer. `jobs` is 1–8.
- `heading` turns the distant scene from −Z toward +X in degrees.
  `centre=(x,y,z)` translates the distant geometry in metres.
  The disc stays aligned with the actual light. The port uses three main
  ranges at about 59, 68 and 97 m. The alpine valley starts around 26 m.
  Stay near the centre. Leave wide-angle room for parallax, especially above
  roofs, and inspect turns behind the player.
- `draft=True` halves the sky's linear resolution and reduces the volume grid.
  Geometry stays the same. Use `landscape=False` or CLI `--sky-only` for a
  panorama alone. `skyline.panorama(...)` returns PNG bytes and bake parameters.
- `base` defaults to 23000 for the port and 23400 for the alpine drawing.
  The nine main IDs start at `base`. The first is a collision-free static
  anchor. All other surfaces are mounts. Additional neighbouring roof
  batches use `base + 100 + assembly index`, up to 512 assemblies.
  Introducing the anchor changes the state hash. Recheck saved routes.

For a new city, change one or more entries in the nine-sector chart.
Each `Reach` covers 40°, with local +X to the right and +Z toward the viewer.
Heights for both banks and the lateral cut are metres. The bridge crosses
that cut. `low` gives a lower outer ridge and one crossing. `berth` adds
spars behind it.

```python
from dataclasses import replace

chart = list(skyline.PORT)
chart[0] = replace(chart[0], left=5., right=7., cut=-3.,
                   landmarks=((-17., "crane"), (15., "spire", 12., 1.9)))
skyline.build(Path("target/basin"), source=text, heading=32, reaches=chart,
              drawing=False, jobs=3)
```

The landmark tuples contain X and the form. `spire`, `copper` and `tower`
also take the solid height and radius. `drum`, `crane` and `ships` take only
X and the form. Keep each footprint on a bank or put masts over water.
Check arrangements for interpenetration. This is a scenic shell with
simplified backs and foundations. It supplies no routes or collision.

For the original district the port recognises its roof models and follows
the [architectural drawing](../../scenes/architecture/district.json).
Pass `drawing=False` to omit these joins. When using the same definitions in
another plan, pass the new drawing as a dictionary or a `Path`. The supported
top-level `use` names are `lean_roof`, `half_house`, `mercantile`, `belfry`,
`pinnacle` and `chapel_spire` with ordinary step or turn repeats.
These joins follow their host poses, independent of `centre` and `heading`.
For different roof shapes, adapt [the fitting profiles](roof.py) or supply
the detailing in the host. Check the actual play camera before accepting
bright glazing, fine lines or a new outline.
