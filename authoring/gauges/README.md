# Sun wheel gauges

Draw two enamel gauges in the upper left and give each opponent a named strip in the upper right. A shield covers the wheel while a character guards. Everything below the top 47 logical pixels stays clear in the default layout.

## Add a pair to a level

Run the authoring script with the engine checkout on Python's import path. The destination directory must already exist. Reserve `gauges.png` in it for generated artwork.

```python
from authoring.gauges import gauges

# Inside the world writer, before world.complete
rows += gauges(out)
```

This writes the sheet beside the world and returns `world.atlas` and three [native panels](../../docs/game-author.md#screen-artwork). If the level already has `life` and `breath` as fractions, the panels can use them directly. Otherwise declare two values and set them in the rule that knows the current amounts and capacities.

```text
value.life 1
value.breath 1
```

```ts
w.set("life", hero.health / hero.actor.health)
w.set("breath", hero.actor.stamina ? hero.stamina / hero.actor.stamina : 0)
```

Raw hit points saturate the native fill at one. Keep any raw readings other rules or tests already use and bind the gauges to new fractions with `life="life_bar", breath="breath_bar"`.

## Add guard and opponents

Use one call in place of the pair above. In this example the combat library already publishes the guard state of actor 100.

```python
rows += gauges(out, guard="cb100_guard", names={200: "The Salt Reeve", 300: "The Tallyman"})
```

```text
value.locked 0
value.threat 0
```

```ts
w.set("locked", foe && foe.health ? foe.actor.id : 0)
w.set("threat", foe ? foe.health / foe.actor.health : 0)
```

A matching `locked` value draws the name, rim and fill together. Zero or an unknown value hides all three. Each name uses its own plate of drawn capitals. The frame and enamel share their source pixels across names. The guard mark uses the current world value, so holding a button during a move that prevents guard leaves the wheel uncovered.

Remove any readout buttons these panels replace. Keep interactive controls and end screens. To hide the entire set, pass `opacity="hud"`, declare `value.hud 1` and set `hud` to zero on those screens. The panels never take input.

## Fit a different game

| Argument | Meaning |
| --- | --- |
| `life`, `breath`, `threat` | Names of horizontal fill values in 0–1. The native renderer clamps them. |
| `guard`, `opacity` | Optional names of a nonzero shield flag and a shared opacity value. |
| `names`, `locked` | Up to 32 names keyed by positive integers below 2⁵³. The selector defaults to `locked`. The lettering accepts A–Z, spaces, apostrophes and hyphens. Shorten a long inscription or widen its strip if it fails the fit check. |
| `origin=(10, 7)` | Upper left of the player plate including the feathered margin. |
| `bars=(100, 76)` | Length of each player fill on the 640 × 360 canvas. |
| `strip=(532, 32, 148)` | Centre x, centre y and length of the opponent fill. For a lower strip try `(320, 336, 200)`. |
| `colours` | Four six-digit RGB strings in order of metal, life, breath and threat. |
| `first=810` | First panel ID. Reserve three consecutive IDs, one more for guard and three per name. |
| `base` | Optional bytes of an existing still, non-interlaced RGBA8 PNG. |

Use whole logical units. Allow at least 24 units for each fill and room for the surrounds. Every generated panel must fit inside the canvas. Check placement against other controls in the actual game.

**Already using an atlas?** Keep the original PNG as an input. Pass `base=(out/"menu.png").read_bytes()` and keep the original crop records. Use the returned `world.atlas gauges.png` in place of the old `world.atlas` line. The sheet grows downwards and, if needed, to the right. Existing source pixels keep their coordinates. The combined sheet must fit the [native size limits](../../docs/decisions/0200-panel-resolution.md).

## Check a build

```sh
python3 -B -m unittest -v authoring.gauges.test_gauges
python3 -B scenes/gauges/check.py /path/to/new-lift-check
```

The [second example](../../scenes/gauges/check.py) copies First Lift into a new directory. Its two lower-left indicators track the gondola and the moving camera. It checks all 241 states against a version without panels, then measures ten native fill lengths within one pixel. It needs a built engine and a working graphics adapter. The generator itself uses only the Python standard library and the checkout.
