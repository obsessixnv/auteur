# Static sight probes

A camera can hit an invisible wall and still pass through a decorative
arch. Bake the stationary art into a small set of surface cells. Use them
alongside the ordinary physics rays. No window is needed.

## Bake

Choose the walls, roofs, ornaments and fixed mounts by stable ID. A fixed
mount needs its own entry even when its parent is selected. Pick a volume
covering the path of the camera and its subjects. Use a new filename.

```sh
eng clearance scene.world --include 10000:18999 --min 10,-3.6,-14 \
  --max 23.8,1.9,4 --cell .065 --out rules/baked-clearance.ts
cp /path/to/auteur/authoring/clearance/clearance.ts rules/
```

The Python helper writes both files and will check them again after an
edit. Run from the repository with `AUTEUR_ENGINE` set to the launcher.

```python
from pathlib import Path
from authoring import clearance

game = Path("/path/to/game")
bounds = dict(include="10000:18999", minimum=(10,-3.6,-14),
              maximum=(23.8,1.9,4), cell=.065)
print(clearance.bake(game/"scene.world", game/"rules", **bounds))
print(clearance.bake(game/"scene.world", game/"rules", check=True, **bounds))
```

Keep these generated source files with the game. Reload an existing Python
`Project` after adding rules. The manual check replaces `--out` with
`--check` and uses the same bounds, cell width and selection. It regenerates
the field and compares every byte. Rebuild when coverage changes.
A paint edit with identical coverage needs no change. Standard `eng build`
includes the rules as written, so run this check in the game's build script.

## Use

Give the [follow camera](../followcam/README.md) an extra sight test.

```ts
const plan = followPlan(w, 1, hero, others, input, {
    framing: "shoulder",
    occluder: (a, b) => clearanceProbe(bakedClearance, a, b)
})
```

A direct `clearanceProbe(grid, from, to)` uses world metres. It returns
`undefined` for no intersection or a zero-length segment. A hit reports
`distance` and the entry face's unit `normal`. Starting inside a marked
cell gives zero distance and a zero normal. The normal belongs to the cell.
Use `w.raycast` for support, stable contact identity and physical impacts.

## Limits

- Include 1–128 increasing disjoint ID ranges. Each must include at least
  one eligible object. Animated, moving, show-controlled and opacity-driven
  art cannot be baked. Additive geometry contributes no cells.
- Use 0.01–2 m cells and at most 4,096 per axis. The positive boundary
  rounds outward to whole cells. Space beyond the field is clear.
- A cell touching any triangle is marked, including both neighbours of
  a surface exactly on a boundary. This can close thin gaps or shorten
  a view. Only the shell is recorded. Detailed geometry inside a hollow
  arch is preserved to grid resolution.
- The [budget and tests](../../docs/decisions/0267-clearance.md)
  bound memory and baking work. Camera framing can still be obscured by
  moving props, a character's own arm or a pose outside the sampled points.
  Inspect critical frames with `eng survey`.
