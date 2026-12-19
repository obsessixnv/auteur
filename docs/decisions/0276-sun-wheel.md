# 0276. Bake reusable gauges and a named opponent strip

Provisional, chosen unattended on 19 December 2026.

Harrow Saltern used three turquoise buttons to report life, wind and an
opponent's health. The bottom button drew across the combat floor. An
initial replacement kept a centred strip near the bottom. It still crossed
the player's foot on picture 242. The [new default](../../authoring/gauges/README.md)
puts the wheel and both player gauges in the upper left and the selected
name and its gauge in the upper right. Their panels stay inside the top
47 logical pixels. An inset brass shield changes the wheel's silhouette
when the character guards. The seven leaves echo the wheel on the gate.

## Contract

The authoring call writes one four-times-resolution RGBA8 sheet and returns
ordinary [panel records](0155-screen-artwork.md). It can append its plates
below an existing RGBA8 sheet, preserving the old crop coordinates.
The hand-drawn capitals, metalwork and enamel use Python's standard
library. An SVG converter or a machine-specific font would make another
installation a condition for rebuilding the artwork. At 640 × 360 the
first version lost the horizontal strokes of the letters. The capitals
now span eight logical units between their top and bottom strokes. Both
strokes sit on the centres of destination pixels at this resolution.

The level owns the fractions and selectors. Compute fractions from the
same capacity used in the corresponding rule. A raw count of 44 would
otherwise display as full. The guard flag can be the existing combat
state. Each known opponent has an exact `show` match on its lettering,
rim and fill. The last two share tiles across opponents. An absent or
unknown opponent draws no strip. The author chooses the IDs, placement,
lengths and colours. The panels receive no pointer input.

## Checks

```sh
python3 -B -m unittest -v authoring.gauges.test_gauges
python3 -B scenes/gauges/check.py /path/to/new-lift-check
```

Five offline checks cover repeated generation, sorting, margins, clipping,
shared plates, existing pixels, lettering and invalid requests. The
[First Lift check](../../scenes/gauges/check.py) changes the bindings,
dimensions, corner and palette. On the 640 × 360 native pictures at ticks
0, 60, 120, 180 and 240 all ten measured lengths agreed within one pixel.
With and without panels all 241 states matched.

A separate scratch copy of Harrow Saltern retained its existing telemetry
and bound the player bars to two new fractions. The opponent fraction
and overall opacity were also new. These four values change hashes at
tick zero relative to the original. All previously recorded values and
non-hash trace fields agreed through tick 3660. Both original takes passed.
The win still scored 44 at tick 3446. Removing only the sheet and panels
from the new version preserved all 3,661 hashes on the winning take.

On the RTX 3060 the 1280 × 720 PBR pictures at ticks 30, 242, 274, 376,
1965 and 2902 covered free movement, guard, damage and both opponents.
The 17 visible fill lengths were within 0.48 pixels of their requested
lengths against a one-pixel budget. The centre of the wheel had two
distinct, repeatable images according to the guard flag.

The first check requiring exact pixels below the panels failed once.
At (1271, 703) on picture 376 red was 40 without a visible panel and 41
with the artwork. Both results repeated. The sheet alone and hidden
panels gave 40. Drawing a single fully transparent texel gave 41, as did
drawing the player gauges alone. This isolates the difference to enabling
the [interface pass](../../crates/render/src/controls.rs). Against the
transparent-texel control all six pictures changed only in the two top
corners. Between 1.218% and 2.643% of each picture changed, below the
3% budget. No native renderer change is included here.
